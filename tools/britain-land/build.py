"""Bake and validate a staged SkaraHD v1 land pack for base Sosaria/Britain."""
import argparse
import hashlib
import json
import shutil
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from inputs import CORNER, FILL, INVENTORY, LEVELS, PREVIOUS, ROOT, SIDES, WORKSPACE, Inputs, level_file

from relief import bank_surface, slab_surface

VERSION = "britain-base-city-land-v2"
LAST = ROOT / "art/item/britain-base-city-land-v1"
REVISED = {0x02E6, 0x0436, 0x0437, 0x0438, 0x0439, 0x043E, 0x043F, 0x0440, 0x0441}
OUT = ROOT / "art/item" / VERSION
SAMPLES = {0x0003, 0x03E9, 0x067D, 0x0685, 0x007B, 0x0232, 0x01D4, 0x02E6, 0x02EE, 0x0436, 0x069D}
N = 504
LINEAR = Image.Resampling.BILINEAR
BOX = Image.Resampling.BOX
LANCZOS = Image.Resampling.LANCZOS
LUMA = np.array([.2126, .7152, .0722], dtype="float32")
MATERIAL_FIELDS = ("albedo", "farAlbedo", "normal", "roughness", "occlusion", "tintMask")
TRANSITIONS = ("transition", "slopeTransition")
DIRECTIONS = ("west", "east", "north", "south")


def checksum(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def save_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def u8(values):
    return np.uint8(np.clip(values + .5, 0, 255))


def smoothstep(values):
    t = np.clip(values, 0, 1)
    return t*t*(3-2*t)


def blur(values, radius):
    return np.asarray(Image.fromarray(u8(values)).filter(ImageFilter.GaussianBlur(radius)), dtype="float32")


@cache
def square_uv(n):
    v, u = np.indices((n, n), dtype="float32")
    return (u + .5) / n, (v + .5) / n


@cache
def flat_indices(n):
    y, x = np.indices((n, n), dtype="int32")
    u, v = x + y + 1 - n//2, y - x + n//2
    inside = (0 <= u) & (u < n) & (0 <= v) & (v < n)
    return u.clip(0, n-1), v.clip(0, n-1), inside


def flat_source(image, n=N):
    """Invert the original diamond into map UV, with the edge pixels extended."""
    pixels = np.asarray(image)
    u, v = square_uv(n)
    w = len(pixels)
    x, y = (u-v+1)*w/2, (u+v)*w/2
    x, y = x.astype(int).clip(0,w-1), y.astype(int).clip(0,w-1)
    invalid = pixels[y, x, 3] == 0
    x += invalid * np.sign(w//2 - x)
    y += invalid * np.sign(w//2 - y)
    return pixels[y, x, :3]


def pixels(im, n):
    return np.asarray(im.convert("RGB").resize((n, n), LANCZOS), dtype="float32")


def plant_coverage(rgb, floor=1.8, spread=9):
    r, g, b = np.moveaxis(rgb.astype("float32"), -1, 0)
    return smoothstep((g - r - floor) / spread) * smoothstep((g - b - 5) / 17)


def recipe(g):
    if g <= 6:
        return "草地", ("grass",)
    if 0x0079 <= g <= 0x0096:
        return "草土", ("britain-path-earth", "grass")
    if 0x00D8 <= g <= 0x00DB:
        return "草地", ("grass", "britain-dry-turf")
    if 0x01D3 <= g <= 0x01D9:
        return "岩坡截面", ("britain-rock", "britain-void")
    if 0x022C <= g <= 0x022F:
        return "岩坡", ("britain-rock",)
    if 0x0231 <= g <= 0x0240:
        return "草岩", ("britain-rock", "grass")
    if 0x02E6 <= g <= 0x0304:
        return "草土岸坡", ("britain-bank", "britain-bank-turf")
    if 0x0436 <= g <= 0x0441:
        return "单格石板", (f"britain-slab-{g:04X}",)
    if 0x067D <= g <= 0x0680:
        return "草石直边", ("grass", "road")
    if 0x0685 <= g <= 0x0688:
        return "草石转角", ("grass", "road")
    if 0x069D <= g <= 0x069F:
        return "石路", ("road", "grass")
    return "石路", ("road",)


def texture_weights(g, rgb):
    family, names = recipe(g)
    p = plant_coverage(rgb)
    r, green, b = np.moveaxis(rgb.astype("float32"), -1, 0)
    if family == "岩坡截面":
        return 1 - smoothstep((np.maximum.reduce([r, green, b]) - 2) / 20)
    if family == "草土岸坡":
        # Olive turf in these TexMaps is ochre as often as it is green.
        return np.maximum(plant_coverage(rgb, -.2, 8),
                          smoothstep((green - b - 12) / 22) * smoothstep((green - r + 9) / 13))
    if names[-1] == "britain-dry-turf":
        return smoothstep((r - .69*green - 4) / 18) * smoothstep((green - b - 4) / 15)
    if family == "草岩":
        return plant_coverage(rgb, .3, 9)
    if 0x069D <= g <= 0x069F:
        return p*.60
    return p


def contrast_weight(weights, radius):
    return smoothstep((blur(weights*255, radius)/255 - .18) / .64)


def edge_lines(values):
    return values[:, 0], values[:, -1], values[0, :], values[-1, :]


def ease_to_edges(weight, edges, band=.13):
    """Constrain a narrow boundary strip, retaining the painted interior."""
    u, v = square_uv(len(weight))
    distances = (u, 1-u, v, 1-v)
    lines = (edges[0][:, None], edges[1][:, None], edges[2][None, :], edges[3][None, :])
    falloff = np.array([1-smoothstep((d-.015)/(band-.015)) for d in distances])
    # At corners average the two incident edges; otherwise use the nearest edge.
    total = falloff.sum(axis=0)
    edge = sum(line*f for line, f in zip(lines, falloff))
    return (weight*np.maximum(1-total, 0) + edge) / np.maximum(total, 1)


def wrap_resize(im, n, resample):
    a = np.asarray(im)
    padding = ((8,8),(8,8)) + (((0,0),) if a.ndim == 3 else ())
    return Image.fromarray(np.pad(a, padding, mode="wrap")).resize(
        (n,n), resample, box=(8,8,len(a)+8,len(a)+8))


def mix(a, b, w):
    return a*(1-w[...,None]) + b*w[...,None]


def normal_image(height, strength):
    dx = (np.roll(height, 1, axis=1) - np.roll(height, -1, axis=1)) * strength
    dy = (np.roll(height, 1, axis=0) - np.roll(height, -1, axis=0)) * strength
    a = np.stack((dx, dy, np.ones_like(height)), axis=-1)
    a /= np.linalg.norm(a, axis=-1, keepdims=True)
    return Image.fromarray(u8((a*.5+.5)*255))


def normal_resize(image, n, periodic=True):
    a = np.asarray(wrap_resize(image, n, BOX) if periodic else image.resize((n,n), BOX),
                   dtype="float32") / 127.5 - 1
    a /= np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), .001)
    return Image.fromarray(u8((a*.5+.5)*255))


class Bake:
    def __init__(self, inputs, out):
        self.i = inputs
        self.out = out
        self.pack = out / "SkaraHD"
        self.masters = out / "masters"
        self.originals = out / "originals"
        self.records = out / "land"
        for path in (self.pack, self.masters, self.originals, self.records):
            path.mkdir(parents=True, exist_ok=True)
        self.previous = json.loads((PREVIOUS / "manifest.json").read_text())
        self.prev = {t["graphic"]:t for t in self.previous["tiles"] if t["kind"] == "land"}
        self.materials = {}
        self.tiles = {}
        self.adjacency = {}
        self.representatives = {}
        self.files_by_material = defaultdict(set)

    def output_png(self, name, im):
        im.save(self.pack / name)
        return name

    def previous_material(self, name):
        if name in self.materials:
            return
        fields = self.previous["materials"][name]
        self.materials[name] = fields
        for field in MATERIAL_FIELDS:
            if field not in fields:
                continue
            for p in LEVELS:
                filename = level_file(fields[field], p)
                source = PREVIOUS / filename
                if not source.is_file():
                    # Existing shader path wraps and scales base auxiliary maps.
                    assert field in ("normal","roughness","occlusion"), filename
                    continue
                assert Image.open(source).size == (p*4,p*4), filename
                shutil.copyfile(source, self.pack / filename)
                self.files_by_material[name].add(filename)

    def shared_masters(self):
        n = 1008
        grass = pixels(Image.open(PREVIOUS/"grass-252.png"),n)
        grassy_far = pixels(Image.open(PREVIOUS/"grass-far-252.png"),n)
        dirt = pixels(Image.open(PREVIOUS/"dirt.png"),n)
        source_rock = self.native_period((0x022C,0x022D,0x022E,0x022F), n)
        source_earth = self.native_period((0x0071,0x0072,0x0073,0x0074), n)
        source_bank = self.native_period((0x02ED,0x0304,0x0304,0x02ED), n)
        # Source relief is low-passed independently of fine mineral grain.
        stone = pixels(Image.open(PREVIOUS/"road-252.png"),n)
        rock_luma = source_rock @ LUMA
        rock_main = blur(rock_luma, 4.5)
        rock_grain = np.clip(stone @ LUMA - blur(stone @ LUMA, 3.5), -19, 19)
        rock = source_rock + rock_grain[...,None]*.52
        rock_far = mix(source_rock, np.repeat(rock_main[...,None],3,axis=-1), np.full((n,n),.22))
        rock_h = np.clip((rock_main-33)/120,0,1)*.57
        bank_luma = source_bank @ LUMA
        bank_grain = np.clip(dirt @ LUMA - blur(dirt @ LUMA, 4), -25, 25)
        bank = source_bank + bank_grain[...,None]*.37
        bank_far = source_bank*.55 + np.stack([blur(c,4.5) for c in np.moveaxis(source_bank,-1,0)],axis=-1)*.45
        bank_h = np.clip((blur(bank_luma, 5)-13)/85,0,1)*.44
        earth_luma = source_earth @ LUMA
        earth_main = blur(earth_luma, 4)
        grains = stone @ LUMA - blur(stone @ LUMA, 5)
        # Gravel sits in the same ground plane as the darker compacted ruts.
        # Use the confirmed stone master only as high-frequency mineral detail.
        earth = source_earth*.70 + dirt*.30 + np.clip(grains, -24, 31)[...,None]*.45
        earth_far = np.stack([blur(c, 4) for c in np.moveaxis(earth,-1,0)],axis=-1)*.61 + earth*.39
        earth_h = np.clip((earth_main-12)/68,0,1)*.49 + np.clip(grains,-20,25)*.0019
        variants = {
            "britain-path-earth": (earth,earth_far,earth_h,.93-earth_h*.17,.85+earth_h*.26),
            "britain-rock": (rock, rock_far, rock_h, .82-rock_h*.24, .84+rock_h*.24),
            "britain-bank": (bank,bank_far,bank_h,.92-bank_h*.12,.85+bank_h*.22),
            "britain-void": (np.zeros_like(rock),np.zeros_like(rock),np.zeros_like(rock_h),np.ones_like(rock_h),np.ones_like(rock_h)),
        }
        turf_h = np.asarray(Image.open(PREVIOUS/"grass-ao.png").resize((n,n),LINEAR),dtype="float32")/255
        turf_aux = (turf_h*.29, .91-turf_h*.03, .88+turf_h*.1)
        variants["britain-dry-turf"] = (
            grass*[1.13,1.02,.85]+[5,1,-2], grassy_far*[1.13,1.02,.85]+[5,1,-2], *turf_aux)
        # Shore turf in the TexMaps has ochre leaf tips. Shift the lit blades
        # without lifting the root cavities or changing the grass cluster phase.
        def bank_turf(source):
            leaf = smoothstep((source[...,1]-22)/45)
            return source*[1.15,.93,.72]+[3,0,-1] + leaf[...,None]*[32,27,0]
        variants["britain-bank-turf"] = (bank_turf(grass),bank_turf(grassy_far),*turf_aux)
        return variants

    def native_period(self, ids, n):
        """Lay out the native faces in a four-cell period and soften just the joins."""
        assert n % 4 == 0
        p = n//4
        fields = [pixels(self.i.texture(self.i.meta(g)[0]), p) for g in ids]
        block = np.concatenate([np.concatenate([fields[(i+j*3)%4] for i in range(4)],axis=1)
                                for j in range(4)],axis=0)
        lines = np.arange(n) % p
        dist = np.minimum(lines,p-1-lines)
        margin = np.minimum(dist[:,None],dist[None,:])
        fade = 1-smoothstep(margin/12)
        blurred = np.stack([blur(c,6) for c in np.moveaxis(np.pad(block,((24,24),(24,24),(0,0)),mode="wrap"),-1,0)],axis=-1)[24:-24,24:-24]
        return mix(block, blurred, fade*.84)

    def slab(self, g):
        rgb = flat_source(self.i.art(g),252).astype("float32")
        tex = pixels(self.i.texture(self.i.meta(g)[0]),252)
        u,v = square_uv(252)
        base = np.stack([blur(channel,3.5) for channel in np.moveaxis(rgb,-1,0)],axis=-1)
        return slab_surface(rgb,tex,u,v,g,base)

    def write_material(self, name, near, far, height, rough, ao, one_cell=False):
        fields = dict(albedo=f"{name}-albedo.png", farAlbedo=f"{name}-far.png",
                      normal=f"{name}-normal.png", roughness=f"{name}-roughness.png",
                      occlusion=f"{name}-ao.png")
        self.materials[name] = fields
        maps = (Image.fromarray(u8(near)),Image.fromarray(u8(far)),
                normal_image(height, 7.5 if one_cell else 4.7),
                Image.fromarray(u8(rough*255)), Image.fromarray(u8(ao*255)))
        for (role, file), im in zip(fields.items(), maps):
            im.save(self.masters/file)
            for p in LEVELS:
                n = p if one_cell else p*4
                if role == "normal":
                    resized = normal_resize(im,n,periodic=not one_cell)
                elif one_cell:
                    resized = im.resize((n,n),LANCZOS if role in ("albedo","farAlbedo") else BOX)
                else:
                    resized = wrap_resize(im,n,LANCZOS if role in ("albedo","farAlbedo") else BOX)
                if one_cell:
                    array = np.asarray(resized)
                    resized = Image.fromarray(np.tile(array,(4,4) if array.ndim==2 else (4,4,1)))
                target = self.output_png(level_file(file,p),resized)
                self.files_by_material[name].add(target)

    @cache
    def raw_weight(self,g,slope):
        art = self.i.art(g)
        tex = self.i.texture(self.i.meta(g)[0]) if slope else None
        native = pixels(tex,N) if tex is not None else flat_source(art)
        w = texture_weights(g, native)
        if recipe(g)[0] == "岩坡截面":
            return contrast_weight(w,N*.012)
        if 0x069D <= g <= 0x069F:
            return smoothstep((blur(w*255,N*.013)/255-.12)/.45)*.60
        return contrast_weight(w, N*.016)

    def fit(self,g,lookup,slope):
        w = self.raw_weight(g,slope)
        family, mats = recipe(g)
        if family == "岩坡截面":
            return w
        natural_edges = edge_lines(w)
        constraints=[]
        for side, dxdy in enumerate(SIDES):
            opp=side^1
            own=natural_edges[side]
            total=np.zeros_like(own)
            supports=0
            for other,count in lookup[side].items():
                if other in FILL:
                    continue
                if other in self.i.rows:
                    _, names = recipe(other)
                else:
                    texid,name = self.i.meta(other)
                    name=name.lower()
                    names = {"grass":("grass",), "forest":("grass",), "dirt":("britain-path-earth",),
                             "rock":("britain-rock",), "cobblestones":("road",)}.get(name, ())
                if len(names)==1 and names[0] in mats:
                    neighbor = np.full_like(own,float(names[0]==mats[1]))
                elif 0x069D <= g <= 0x069F and (other in self.prev and self.prev[other].get("secondary")=="road"):
                    neighbor = np.zeros_like(own)
                elif names==mats:
                    neighbor = edge_lines(self.raw_weight(other,slope))[opp]
                    neighbor = (own+neighbor)*.5
                else:
                    continue
                supports += count
                total += neighbor*count
            constraints.append(total/supports if supports else own)
        return ease_to_edges(w,constraints,.12 if family=="草土岸坡" else .15)

    def mask(self,g, tile,lookup):
        for role in TRANSITIONS:
            form="slope" if role=="slopeTransition" else "flat"
            weight=self.fit(g,lookup,form=="slope")
            rgb=np.stack((weight, np.zeros_like(weight), np.zeros_like(weight)),axis=-1)
            if form=="flat":
                u,v,_=flat_indices(N)
                rgb=rgb[v,u]
            master=Image.fromarray(u8(rgb*255))
            file=f"land-{g:04X}-{form}-blend.png"
            master.save(self.masters/file)
            tile[role]=file
            for p in LEVELS:
                self.output_png(level_file(file,p),master.resize((p,p),BOX))

    def describe_map(self,g):
        results=[]
        lookup=[Counter() for _ in SIDES]
        for x,y,z in self.i.placements(g):
            neighbors=[]
            for which,(dx,dy) in enumerate(SIDES):
                other,zz=self.i.cell(x+dx,y+dy)
                lookup[which][other]+=1
                neighbors.append([f"land:{other:04X}",zz])
            results.append([x,y,z,self.i.corners(x,y),self.i.is_slope(x,y,g),neighbors])
        self.adjacency[g]=results
        self.representatives[g]=max(results,key=lambda a: self.representative_score(a,g))
        return lookup

    def representative_score(self, a,g):
        x,y,_,corners,slope,_=a
        family = "填充" if g in FILL else recipe(g)[0]
        required_slope = family in ("岩坡截面","岩坡","草岩","草土岸坡")
        nearby = [self.i.cell(x+dx,y+dy)[0] for dx,dy in SIDES]
        return (int(slope == required_slope), sum(j in self.i.rows and j not in FILL for j in nearby),
                min(max(corners)-min(corners),12) if required_slope else 0,-abs(x-2999)-abs(y-1044))

    def build(self,requested):
        needs = {m for g in requested-FILL if g not in self.prev for m in recipe(g)[1]}
        made = self.shared_masters() if any(m.startswith("britain-") for m in needs) else {}
        if 0x02E6 in requested:
            name = "britain-bank-02E6"
            made[name] = bank_surface(made["britain-bank"])
            needs.add(name)
            if not any(g != 0x02E6 and g not in FILL and recipe(g)[1][0]=="britain-bank" for g in requested):
                needs.remove("britain-bank")
        for m in sorted(needs):
            if m in self.previous["materials"]:
                self.previous_material(m)
            elif m.startswith("britain-slab-"):
                self.write_material(m,*self.slab(int(m.rsplit("-",1)[1],16)),one_cell=True)
            else:
                self.write_material(m,*made[m])
        for g in sorted(requested):
            lookup=self.describe_map(g)
            art=self.i.art(g)
            texid,name=self.i.meta(g)
            tex=self.i.texture(texid)
            art.save(self.originals/f"land-{g:04X}-art.png")
            assert tex is not None, (g, texid)
            tex.save(self.originals/f"land-{g:04X}-texmap-{texid:04X}.png")
            if g in FILL:
                continue
            if g in self.prev:
                tile=dict(self.prev[g])
                for role in ("material","secondary","transitionSoil"):
                    if role in tile:
                        self.previous_material(tile[role])
                for role in TRANSITIONS:
                    if role in tile:
                        for p in LEVELS:
                            f=level_file(tile[role],p)
                            shutil.copyfile(PREVIOUS/f,self.pack/f)
            else:
                family,mats=recipe(g)
                tile=dict(kind="land",graphic=g,width=44,height=44,anchor=[0,0],scale=4,
                          material="britain-bank-02E6" if g==0x02E6 else mats[0],texId=texid)
                if len(mats)>1:
                    tile["secondary"]=mats[1]
                    self.mask(g,tile,lookup)
            self.tiles[g]=tile
        save_json(self.pack/"manifest.json",dict(version=1,map=0,bounds=self.previous["bounds"],
                  period=4,groundVariant=self.previous["groundVariant"],landLevels=LEVELS,
                  materials=self.materials,tiles=list(self.tiles.values()),emitters=[]))
        self.register(requested)

    def register(self,requested):
        files={p.name:checksum(p) for p in sorted(self.pack.glob("*.png"))}
        refs={}
        for g in sorted(requested):
            rec=self.adjacency[g]
            texid,name=self.i.meta(g)
            tile=self.tiles.get(g)
            entry=f"land:{g:04X}"
            report=dict(id=entry,graphic=f"{g:04X}",kind="land",tileDataName=name,texId=f"{texid:04X}",
                status="verifying" if tile else "original-fill",
                recipe=recipe(g)[0] if tile else "纯色填充",
                disposition=("previous-hd-retained" if g in self.prev else "new-candidate") if tile else "original-only",
                inventoryStatus=self.i.rows[g]["status"],instances=len(rec),slopeInstances=sum(x[4] for x in rec),
                example=self.representatives[g], instanceFields=["x","y","z","cornerZ_00_10_01_11","useTexMap","neighbors_W_E_N_S"],
                placements=rec, scaleLevels=LEVELS, runtimeTile=tile,
                originalArt=f"originals/land-{g:04X}-art.png",originalTexMap=f"originals/land-{g:04X}-texmap-{texid:04X}.png",
                fallback={"missingLevel":176,"missing176":"original art or original TexMap","missingFar":"near"},
                files={})
            if g in REVISED:
                report["revision"] = 2
                report["previousCandidate"] = f"{LAST.name}/land/{g:04X}.json"
            if tile:
                for role in ("material","secondary","transitionSoil"):
                    if role in tile:
                        report["files"].update({f:files[f] for f in sorted(self.files_by_material[tile[role]])})
                for role in TRANSITIONS:
                    if role in tile:
                        report["files"].update({level_file(tile[role],p):files[level_file(tile[role],p)] for p in LEVELS})
            path=self.records/f"{g:04X}.json"
            save_json(path,report)
            refs[entry]=dict(path=str(path.relative_to(self.out)),sha256=checksum(path),status=report["status"])
        inputs = [self.i.data/f for f in ("map1.mul","artidx.mul","art.mul","texidx.mul","texmaps.mul","tiledata.mul")]
        master_paths = sorted(self.masters.glob("*.png"))
        original_paths = sorted(self.originals.glob("*.png"))
        save_json(self.out/"registry.json",dict(assetId=VERSION,assetVersion=2,status="verifying",
                  target="base map1.mul, inventory scans.base.city.rows",bounds=self.i.bounds,
                  runtimePath=str(PREVIOUS.relative_to(ROOT)), runtimeManifest="SkaraHD/manifest.json",
                  runtimeManifestSha256=checksum(self.pack/"manifest.json"), sourceManifestSha256=checksum(PREVIOUS/"manifest.json"),
                  originalInputs={p.name:checksum(p) for p in inputs},inventorySha256=checksum(INVENTORY),
                  sourcePython={p.name:checksum(p) for p in sorted(Path(__file__).parent.glob("*.py"))},
                  sourceMothers={str(p.relative_to(ROOT)):checksum(p) for p in
                                 (ROOT/"tools/skara-sources/grass.png",ROOT/"tools/skara-sources/road.png",ROOT/"tools/skara-hd.py")},
                  masters={str(p.relative_to(self.out)):checksum(p) for p in master_paths},
                  originals={str(p.relative_to(self.out)):checksum(p) for p in original_paths}, assets=refs,files=files))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path)
    parser.add_argument("--output",type=Path,default=OUT)
    parser.add_argument("--samples",action="store_true")
    args=parser.parse_args()
    source=Inputs(args.data)
    assert args.output.resolve()!=PREVIOUS.resolve()
    Bake(source,args.output).build((SAMPLES | FILL) if args.samples else set(source.rows))
