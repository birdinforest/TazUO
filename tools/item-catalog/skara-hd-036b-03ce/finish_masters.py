"""Crop, verify and export the individual ImageGen master cells."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from batch_prepare import OUT, read, write

SCALE = 4
FONT = "/System/Library/Fonts/Helvetica.ttc"
ROUGHNESS = {"tent": 215, "patch": 225, "dagges": 140, "plaster": 209, "timber": 196,
             "metal": 135, "console": 126, "rope": 207, "rubble": 215, "rough": 214}
REVIEW_PATH = OUT / "review" / "scores.json"


def rgba(file):
    with Image.open(file) as image:
        return image.convert("RGBA")


def seams(counts, number):
    if number == 1:
        return [0, len(counts)]
    valleys = cv2.blur(counts.astype("f").reshape(1, -1), (25, 1)).flatten()
    size = len(counts) / number
    boundaries = [0]
    for i in range(1, number):
        middle = i * size
        radius = size * 0.24
        scores = [
            (valleys[x] * 10 + abs(x - middle) / (radius * 10), x)
            for x in range(max(1, int(middle - radius)), min(len(counts), round(middle + radius)))
        ]
        boundaries.append(min(scores)[1])
    return boundaries + [len(counts)]


def openings(alpha):
    height, width = alpha.shape
    _, _, stats, _ = cv2.connectedComponentsWithStats(np.uint8(~alpha), connectivity=4)
    return [[int(x), int(y), int(w), int(h), int(a)] for x,y,w,h,a in stats[1:]
            if x>0 and y>0 and x+w<width and y+h<height and a>=1]


def describe(cell, source, rect, allow_affine=False):
    array = np.asarray(cell).copy()
    alpha = array[:, :, 3]
    body = alpha >= 128
    if not body.any():
        raise ValueError("Empty master cell.")
    _, labels, stats, _ = cv2.connectedComponentsWithStats(np.uint8(body), connectivity=8)
    largest = int(stats[1:, cv2.CC_STAT_AREA].max())
    # Discard only isolated specks too small to be meaningful brush strokes.
    stray = (stats[:, cv2.CC_STAT_AREA] < max(4, largest * 0.0002))
    stray[0] = False
    array[stray[labels]] = 0
    alpha = array[:, :, 3]
    body = alpha >= 128
    x,y,w,h = cv2.boundingRect(np.uint8(body))
    if min(x,y,cell.width-x-w,cell.height-y-h) < 3:
        raise ValueError("Master touches a cell edge, risking cropping or a neighboring product.")
    box = (x,y,x+w,y+h)
    # Keep the selected native cell unresized on disk, and fit its painted pixels once.
    mask = np.asarray(source)[:,:,3] >= 128
    x0,y0,x1,y1 = source.getbbox()
    expected_ratio = (x1-x0)/(y1-y0)
    expected = [x0*SCALE,y0*SCALE,x1*SCALE,y1*SCALE]
    master = Image.fromarray(array).crop(box)
    scale = min((expected[2]-expected[0])/w, (expected[3]-expected[1])/h)
    ratio_delta = abs(w / h / expected_ratio - 1)
    aligned = allow_affine and ratio_delta <= .18
    fit_size = ((expected[2]-expected[0], expected[3]-expected[1]) if aligned
                else (max(1,round(w*scale)), max(1,round(h*scale))))
    painted = master.convert("RGBa").resize(fit_size,Image.Resampling.LANCZOS).convert("RGBA")
    px = round((expected[0]+expected[2]-painted.width)/2)
    py = expected[3]-painted.height
    final = Image.new("RGBA", (source.width*SCALE,source.height*SCALE))
    final.paste(painted,(px,py))
    data = np.array(final)
    data[data[:, :, 3] < 128] = 0
    data[data[:, :, 3] >= 128,3] = 255
    final = Image.fromarray(data)
    bounds = final.getbbox()
    source_filled = np.repeat(np.repeat(mask, SCALE, axis=0), SCALE, axis=1)
    generated = data[:, :, 3] > 0
    intersection = np.count_nonzero(source_filled & generated)
    union = np.count_nonzero(source_filled | generated)
    source_open = openings(mask)
    candidate_open = [hole for hole in openings(generated) if hole[4]>=SCALE*SCALE]
    source_colors = np.unique(np.asarray(master)[:,:,:3][np.asarray(master)[:,:,3] >= 128], axis=0)
    return master, data, {
         "cellRect":rect, "paintedRectInCell":list(box),
         "candidateBounds":list(bounds), "sourceBounds4x":expected,
         "worldShapeIoU":round(intersection/union,4),
         "aspectDeviation":round(ratio_delta,4),
         "projectionFit":{
            "kind":"bbox-affine" if aligned else "uniform",
            "nativeMasterTo4xScale":[fit_size[0]/w,fit_size[1]/h],
            "position4x":[px,py],
            "referenceAlphaUsed":False,
         },
         "paintedRgbCount":len(source_colors),
         "sourceEnclosedOpenings":source_open, "candidateEnclosedOpenings4x":candidate_open,
         "heightDifferenceOriginalPx":abs((bounds[3]-bounds[1])-(expected[3]-expected[1]))/SCALE,
         "widthDifferenceOriginalPx":abs((bounds[2]-bounds[0])-(expected[2]-expected[0]))/SCALE,
    }


def channels(array, name):
    alpha = array[:,:,3] > 0
    stone = name.startswith(("rough","rubble"))
    wood = name.startswith(("timber","rope","plaster"))
    luminance = cv2.cvtColor(array[:,:,:3],cv2.COLOR_RGB2GRAY).astype("f")/255
    distance = cv2.distanceTransform(np.uint8(alpha),cv2.DIST_L2,3)
    shade = cv2.GaussianBlur(luminance,(0,0),1.15)
    surface = np.clip((luminance-shade) * (1.7 if stone else .7) + np.minimum(distance,2)*.12,0,1)
    dy,dx = np.gradient(cv2.GaussianBlur(surface,(0,0),.55))
    n = np.stack((-dx*.8,-dy*.8,np.ones_like(dx)),axis=2)
    normal = np.uint8(np.clip((n/np.linalg.norm(n,axis=2,keepdims=True)*.5+.5)*255+.5,0,255))
    normal[~alpha] = [128,128,255]
    ao = np.uint8(np.clip(255-22*np.maximum(0,2-distance)/2-20*np.maximum(0,shade-luminance),200,255))
    rough_entry = ROUGHNESS[name.split("-")[0]]
    rough = np.uint8(np.clip(rough_entry+(shade-.5)*(28 if wood else 14),0,255))
    ao[~alpha] = rough[~alpha] = 255
    faces = np.where(alpha,85,0).astype("uint8")
    return {"albedo":array,"normal":normal,"ao":ao,"roughness":rough,"faces":faces}


def draw_compare(group, entries, items, path, light=False):
    panelw, panelh = 235, 180
    canvas = Image.new("RGB",(panelw*4,panelh*len(group["graphics"])), "#eee9dc" if light else "#202930")
    foreground = "#272c30" if light else "#f3f5eb"
    font = ImageFont.truetype(FONT, 13)
    board = ImageDraw.Draw(canvas)
    for i,g in enumerate(group["graphics"]):
        row = i*panelh
        records = [("Source",rgba(OUT/items[g]["source"]))]
        entry = entries[g]
        if "masterCrop" in entry:
            records.extend((
               ("ImageGen master",rgba(OUT/entry["masterCrop"])),
               ("HD 4×",rgba(OUT/entry["channels"]["albedo"]["file"])),
               ("Game 1×",rgba(OUT/entry["channels"]["albedo"]["file"]).resize(items[g]["size"],Image.Resampling.LANCZOS)),
            ))
        source_width,source_height = items[g]["size"]
        source_factor = min((panelw-24)/source_width,(panelh-40)/source_height)
        same_scale = max(1,round(source_width*source_factor)),max(1,round(source_height*source_factor))
        for c,(name,image) in enumerate(records):
            x = panelw*c
            if c == 1:
                image = image.crop(image.getbbox())
                factor = min((panelw-24)/image.width,(panelh-40)/image.height)
                image = image.resize((max(1,round(image.width*factor)),max(1,round(image.height*factor))),Image.Resampling.LANCZOS)
            elif c < 3:
                image = image.resize(same_scale,Image.Resampling.NEAREST if c == 0 else Image.Resampling.LANCZOS)
            canvas.paste(image,(x+(panelw-image.width)//2,row+27+(panelh-32-image.height)//2),image)
            board.text((x+9,row+7),f"{g} · {name}",font=font,fill=foreground)
        if "error" in entry:
            board.text((panelw+9,row+12),entry["error"],font=font,fill="#ffcc88")
    canvas.save(path)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("boards",nargs="*")
    parser.add_argument("--refresh-review",action="store_true",help="Draw boards without overwriting candidates.")
    args = parser.parse_args()
    items = read(OUT / "items.json")
    plan = read(OUT / "master-plan.json")
    overrides = read(OUT / "native-crop-overrides.json") if (OUT / "native-crop-overrides.json").exists() else {}
    manual = read(REVIEW_PATH) if REVIEW_PATH.exists() else {}
    manifest = OUT / "manifest.json"
    entries = read(manifest)["items"] if manifest.exists() else {}
    for key in args.boards or plan.keys():
        group = plan[key]
        if args.refresh_review:
            draw_compare(group,entries,items,OUT/f"review/{key}-compare.png")
            draw_compare(group,entries,items,OUT/f"review/{key}-compare-light.png",light=True)
            continue
        if not (OUT / group["master"]).exists():
            print(key,"awaiting generation")
            continue
        base = rgba(OUT / group["master"])
        opaque = np.asarray(base)[:,:,3] >= 128
        if opaque.mean() > .88:
            print(key,"alpha missing or backdrop fills the sheet")
            continue
        cols,rows = group["grid"]
        xs,ys = seams(opaque.sum(axis=0),cols),seams(opaque.sum(axis=1),rows)
        for g in group["graphics"]:
            spec = group["cells"][g]
            col,row = spec["column"]-1,spec["row"]-1
            override = overrides.get(g,{})
            rect = override.get("rect",[xs[col],ys[row],xs[col+1],ys[row+1]])
            file = override.get("file",group["master"])
            if file != group["master"]:
                source_board = rgba(OUT/file)
                if "grid" in override:
                    new_cols,new_rows = override["grid"]
                    nx,ny = override["cell"]
                    new_opaque = np.asarray(source_board)[:,:,3] >= 128
                    cuts_x = seams(new_opaque.sum(axis=0),new_cols)
                    cuts_y = seams(new_opaque.sum(axis=1),new_rows)
                    rect = [cuts_x[nx],cuts_y[ny],cuts_x[nx+1],cuts_y[ny+1]]
                elif "rect" not in override:
                    rect = [0,0,source_board.width,source_board.height]
            else:
                source_board = base
            cell = source_board.crop(rect)
            folder = OUT / "sprites" / g
            folder.mkdir(exist_ok=True)
            entry = {"graphic":g, "board":key, "masterSheet":file, "masterSize":list(source_board.size),
                     "masterSha256":sha256((OUT/file).read_bytes()).hexdigest(),
                     "referenceBoard": override.get("reference",group["reference"]),"source":items[g]["source"],
                     "sourceSha256": items[g]["sourceSha256"], "anchor":items[g]["anchor"],
                     "nativeCell":f"sprites/{g}/{g}-native-cell.png",
                     "material":group["material"], "structure":spec["structure"],
                     "prompt":override.get("prompt",group["prompt"]), "status":"needs-review"}
            cell.save(OUT / entry["nativeCell"])
            outcome = manual.get(g,{})
            current = outcome.get("masterSha256") == entry["masterSha256"] and outcome.get("cellRect") == rect
            try:
                master, data, evidence = describe(cell,rgba(OUT / items[g]["source"]),rect,
                                                   current and outcome.get("geometryEligible",False))
            except ValueError as exc:
                entries[g] = {**entry,"status":"needs-new-master","error":str(exc)}
                continue
            entry["masterCrop"] = f"sprites/{g}/{g}-master.png"
            master.save(OUT / entry["masterCrop"])
            entry["masterCropSha256"] = sha256((OUT / entry["masterCrop"]).read_bytes()).hexdigest()
            entry["size"] = [data.shape[1],data.shape[0]]
            entry["measurements"] = evidence
            entry["channels"] = {}
            for kind, layer in channels(data,group["name"]).items():
                path = folder / f"{g}-{kind}.png"
                Image.fromarray(layer).save(path)
                entry["channels"][kind] = {"file":str(path.relative_to(OUT)), "sha256":sha256(path.read_bytes()).hexdigest()}
            if current:
                entry["visualReview"] = outcome
                score = outcome["scores"]
                entry["status"] = ("visual-pass" if all(n >= 1 for n in score.values()) and sum(score.values()) >= 8
                                   and not outcome["blocking"] else "needs-rework")
            entries[g] = entry
            write(folder / "meta.json",entry)
        draw_compare(group,entries,items,OUT/f"review/{key}-compare.png")
        print(key,"crop and channel checks",sum("channels" in entries[g] for g in group["graphics"]),"/",len(group["graphics"]))
    if not args.refresh_review:
        write(manifest, {"items": {g:entries[g] for g in items if g in entries},
                         "size":SCALE,"source":"individual generated object master cells only"})
    
if __name__ == "__main__":
    main()
