"""Register the authored frames and compare against a read-only local MUL baseline."""
import json
import math
from pathlib import Path
import struct
import sys

from PIL import Image, ImageDraw, ImageFont

RAW, DATA, OUT = map(Path, sys.argv[1:])
ATLAS_SIZE = (240, 184)
PIVOT = (112, 150)
CELL_COLUMNS = 7
DENSITY = 2
LAYERS = ("body", "armor", "boots", "cloak", "sword", "shield")
ACTIONS = {"stand": (4, 1), "walk": (1, 10), "run": (3, 10)}
ANIMS = (400, 476, 527, 643, 468, 582)
DIRECTION = 2
FRAMES = [
    (action, group, i, f"{action}-{i:02}")
    for action, (group, count) in ACTIONS.items() for i in range(count)
]
INDEX = (DATA / "anim.idx").read_bytes()
OUT.mkdir(parents=True, exist_ok=True)

def unpack(fmt, buf, offset=0):
    return struct.unpack_from("<" + fmt, buf, offset)

def load_mul_frames(file, anim_id, group):
    slot = 35000 + (anim_id - 400) * 175 + group * 5 + DIRECTION
    offset, length, _ = unpack("iii", INDEX, slot * 12)
    assert offset >= 0 and length > 0, (anim_id, group)
    file.seek(offset)
    block = file.read(length)
    palette = [tuple(((v >> shift) & 31) * 255 // 31 for shift in (10,5,0)) + (255,)
               for v in unpack("256H", block)]
    count, = unpack("I", block, 512)
    frames = []
    for offset in unpack(f"{count}I", block, 516):
        pos = offset + 512
        cx, cy, w, h = unpack("hhhh", block, pos)
        pos += 8
        img = Image.new("RGBA", (w, h))
        while True:
            code, = unpack("I", block, pos)
            pos += 4
            if code == 0x7FFF7FFF:
                break
            run = code & 0xFFF
            x = code >> 22
            y = (code >> 12) & 1023
            x += cx - (1024 if x >= 512 else 0)
            y += h + cy - (1024 if y >= 512 else 0)
            assert x >= 0 and x + run <= w and 0 <= y < h
            for i, pixel in enumerate(block[pos:pos+run]):
                img.putpixel((x+i, y), palette[pixel])
            pos += run
        frames.append((img, (-cx, -h-cy)))
    return frames

reference = {}
with (DATA / "anim.mul").open("rb") as mul:
    for action, (group, count) in ACTIONS.items():
        layers = [load_mul_frames(mul, anim_id, group) for anim_id in ANIMS]
        assert all(len(layer) == count for layer in layers)
        for i in range(count):
            img = Image.new("RGBA", (ATLAS_SIZE[0]//2, ATLAS_SIZE[1]//2))
            for layer in layers:
                sprite, (x, y) = layer[i]
                place = (x+PIVOT[0]//2, y+PIVOT[1]//2)
                bounds = sprite.getchannel("A").getbbox()
                if bounds:
                    assert all(0 <= place[axis]+bounds[axis] and
                               place[axis]+bounds[axis+2] <= img.size[axis] for axis in (0,1)), (action,i,bounds,place)
                img.alpha_composite(sprite, place)
            reference[f"{action}-{i:02}"] = img

anchors = json.loads((RAW / "anchors.json").read_text())

def bbox(img):
    bounds = img.getchannel("A").point(lambda a: 255 if a >= 128 else 0).getbbox()
    assert bounds
    return bounds

def load(name):
    with Image.open(RAW / (name+".png")) as img:
        return img.convert("RGBA")

# Set scale once from the reference standing height. Keep the projected root
# fixed on every frame and share the same resampling between all channels.
ref_stand = bbox(reference["stand-00"])
raw_stand = bbox(load("stand-00"))
scale = 2*(ref_stand[3]-ref_stand[1])/(raw_stand[3]-raw_stand[1])
raw_size = (224, 288)
resized_size = tuple(round(n * scale) for n in raw_size)
ratio = tuple(new / old for new, old in zip(resized_size,raw_size))

def register(img, key):
    origin = anchors[key]["root"]
    assert img.size == raw_size
    original_bounds = img.getchannel("A").getbbox()
    assert original_bounds and all(0 < original_bounds[axis] and
                                   original_bounds[axis+2] < raw_size[axis] for axis in (0,1)), key
    shift = tuple(round(target - source * factor) for target, source, factor in zip(PIVOT,origin,ratio))
    rgba = img.resize(resized_size, Image.Resampling.LANCZOS)
    bounds = rgba.getchannel("A").getbbox()
    assert bounds and all(bounds[axis]+shift[axis] >= 0 and
                          bounds[axis+2]+shift[axis] <= ATLAS_SIZE[axis] for axis in (0,1)), key
    out = Image.new("RGBA", ATLAS_SIZE)
    out.paste(rgba, shift)
    assert out.getchannel("A").getextrema() == (0,255)
    return out, shift

registered = {}
sheet_size = (ATLAS_SIZE[0]*CELL_COLUMNS, ATLAS_SIZE[1]*math.ceil(len(FRAMES)/CELL_COLUMNS))
sheets = {layer: Image.new("RGBA", sheet_size) for layer in ("composite",*LAYERS)}
metadata = []
for index, (action, group, i, key) in enumerate(FRAMES):
    offset = (index % CELL_COLUMNS * ATLAS_SIZE[0], index // CELL_COLUMNS * ATLAS_SIZE[1])
    positions = {}
    for layer, sheet in sheets.items():
        img, shift = register(load(key if layer == "composite" else f"{key}-{layer}"), key)
        sheet.paste(img, offset)
        if layer == "composite":
            registered[key] = img
            positions = {
                label: [round((v*factor+shift[axis])/2,2) for axis,(v,factor) in enumerate(zip(point,ratio))]
                for label, point in anchors[key].items()
            }
    positions["root"] = [v//2 for v in PIVOT]
    metadata.append({
        "referenceActionGroup": group, "frame": i, "action": action,
        "atlasRect": [*offset,*ATLAS_SIZE], "anchorsLogicalPixels": positions,
        "legacyAlphaBoundsLogical": bbox(reference[key]),
        "authoredAlphaBounds2x": bbox(registered[key]),
    })

atlas_dir = OUT/"atlases"
atlas_dir.mkdir(exist_ok=True)
for layer, sheet in sheets.items():
    sheet.save(atlas_dir/f"{layer}.png", optimize=True)
assert len(metadata) == 21 and len(sheets) == 7
manifest = {
    "scope": "Offline original outfit review, single facing. Not a TazUO runtime manifest.",
    "reference": {"legacyBody": 400, "legacyEquipmentAnimationIdsInDrawOrder": list(ANIMS[1:]),
                  "sourceDirectionSlot": DIRECTION, "displayDirection": 5, "mirrored": False},
    "density": DENSITY, "cellSizeLogical": [v//2 for v in ATLAS_SIZE],
    "pivotLogical": [v//2 for v in PIVOT],
    "atlasSizePixels": sheet_size,
    "atlasSampling": "Review grid only. No per-cell extrusion mipmaps or runtime blending guarantees.",
    "artwork": "Original patrol outfit. Composite and independent isolation renders generated from shared poses.",
    "previewFrameHoldMs": {"walk": 100, "run": 70},
    "layers": {layer: f"atlases/{layer}.png" for layer in sheets},
    "frames": metadata,
}
(OUT/"review-manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")

BG, PANEL, LINE, MAIN, MUTED, ACCENT = "#151e24","#222e35","#45565c","#edf0ea","#bfcdd0","#e7c891"
fonts = Path("/System/Library/Fonts")
def label(size):
    return ImageFont.truetype(str(fonts/"HelveticaNeue.ttc"), size, index=0)

def panel(sheet, box, img, pivot, scale, caption=None):
    draw = ImageDraw.Draw(sheet)
    draw.rounded_rectangle(box, radius=10, fill=PANEL)
    x, y, x2, y2 = box
    root = ((x+x2)//2, y2-46)
    draw.line((x+18,root[1],x2-18,root[1]),fill=LINE,width=1)
    draw.line((root[0],root[1]+3,root[0],root[1]+10),fill=LINE,width=1)
    ref = img.resize((round(img.width*scale),round(img.height*scale)), Image.Resampling.NEAREST)
    sheet.alpha_composite(ref,(root[0]-round(pivot[0]*scale),root[1]-round(pivot[1]*scale)))
    if caption:
        draw.text(((x+x2)//2,y2-20),caption,font=label(15),fill=MUTED,anchor="mm")

def options(key):
    hd = registered[key]
    lo = hd.resize(reference[key].size, Image.Resampling.LANCZOS)
    return ((reference[key],2),(lo,2),(hd,1))

TITLE = ("Classic reference","Patrol outfit · 1×","Patrol outfit · 2×")
img = Image.new("RGBA",(1080,1085),BG)
d = ImageDraw.Draw(img)
d.text((32,22),"Skara patrol outfit",font=label(40),fill=MAIN)
d.text((34,72),"Standing pose and armed stride comparisons · identical logical anchor",font=label(19),fill=MUTED)
for column, title in enumerate(TITLE):
    d.text((32+344*column,113),title,font=label(23),fill=ACCENT)
for row,(key,caption) in enumerate((("stand-00","Stand · enlarged 4×"),
                                     ("walk-03","Walk · frame 4"),
                                     ("run-06","Run · frame 7"),("stand-00","Stand · logical 1×"))):
    y=(148,466,679,892)[row]
    for column,(sprite, ratio_to_hd) in enumerate(options(key)):
        x=32+344*column
        logical_magnification=(4,2,2,1)[row]
        panel(img,(x,y,x+326,y+(300,195,195,153)[row]),sprite,tuple(v/ratio_to_hd for v in PIVOT),
              logical_magnification*ratio_to_hd/2,caption)
d.text((32,1061),"Offline sprite review · one facing · no game lighting or hue applied",
       font=label(15),fill=MUTED)
img.convert("RGB").save(OUT/"sprite-comparison.png",optimize=True)

def movie_tile(walk_index, run_index):
    sheet=Image.new("RGBA",(660,472),BG)
    draw=ImageDraw.Draw(sheet)
    draw.text((18,12),"Armed walk & run · same frame counts",font=label(24),fill=MAIN)
    for column,title in enumerate(TITLE):
        x=16+212*column
        draw.text((x+100,54),title,font=label(16),fill=ACCENT,anchor="mm")
        for r,(action,index) in enumerate((("walk",walk_index),("run",run_index))):
            sprite, ratio = options(f"{action}-{index:02}")[column]
            y=74+r*185
            panel(sheet,(x,y,x+200,y+177),sprite,tuple(v/ratio for v in PIVOT),ratio,
                  f"{action.title()} · {index+1:02}/10")
    draw.text((18,451),"Preview timing · walk 100 ms and run 70 ms per frame",font=label(13),fill=MUTED)
    return sheet.convert("RGB")

# Each pair of current poses persists until one of the two preview clocks advances.
# The least common multiple of their cycle lengths is seven seconds.
boundaries = sorted(set(range(0,7001,100)) | set(range(0,7001,70)))
movie = [movie_tile((t//100)%10,(t//70)%10) for t in boundaries[:-1]]
holds = [end-begin for begin,end in zip(boundaries,boundaries[1:])]
movie[0].save(OUT/"motion-comparison.gif",save_all=True,append_images=movie[1:],duration=holds,
              loop=0,optimize=True,disposal=2)
print(f"Verified {len(metadata)} poses, {len(sheets)} RGBA atlases, {sheet_size}, 2×, root {PIVOT}.")
print("Standing visible bounds:", ref_stand, bbox(registered["stand-00"]))
