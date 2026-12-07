"""Align and remeasure common lines on the persisted 4× comparison cases."""

from dataclasses import dataclass
from hashlib import sha256
import csv
import fcntl
import json
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from batch_prepare import CATALOG, OUT, ROOT, read, write
from render import check_maps, normal_channels

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model_registry import HD_ASSEMBLY_NOTES

LIMIT = .03
SCALE = 4
RAMP = np.array([-10,-9,-6,-3,3,6,9,10],dtype="i2")


@dataclass(frozen=True)
class JoinFace:
    graphic: str
    slope: int
    low: int
    high: int


@dataclass(frozen=True)
class JoinLine:
    name: str
    world_phase: float
    direction: int
    faces: tuple


SCENES = {
    "plaster-window": (
        (("0152",0,0),("0154",1,0),("0152",2,0)),
        (
            JoinLine("cap outer edge",-66,0,(JoinFace("0152",1,8,23),JoinFace("0154",1,8,23))),
            JoinLine("timber header", -57, -1,(JoinFace("0152",1,8,23),JoinFace("0154",1,8,23))),
            JoinLine("plinth moulding",18,-1,(JoinFace("0152",1,8,23),JoinFace("0154",1,8,23))),
        ),
    ),
    "granite-corner": (
        (("01CF",0,0),("01D0",-1,0),("01D1",0,-1)),
        (
            JoinLine("left cap outer edge",-78,0,(JoinFace("01D0",1,15,27),JoinFace("01CF",1,13,20))),
            JoinLine("right cap outer edge",-35,0,(JoinFace("01CF",-1,23,31),JoinFace("01D1",-1,16,30))),
            JoinLine("left lower masonry course",9,-1,(JoinFace("01D0",1,15,27),JoinFace("01CF",1,13,20))),
            JoinLine("right lower masonry course",52,-1,(JoinFace("01CF",-1,23,31),JoinFace("01D1",-1,16,30))),
        ),
    ),
    "tent-roof": (
        (("0368",0,0),("0369",-1,0),("036A",0,-1)),
        (
            JoinLine("left eave", -97,0,(JoinFace("0369",1,25,39),)),
            JoinLine("right eave", -54,0,(JoinFace("036A",-1,5,19),)),
            JoinLine("left binding", -93,-1,(JoinFace("0369",1,25,39),)),
            JoinLine("right binding", -50,-1,(JoinFace("036A",-1,5,19),)),
        ),
    ),
}


def sprite(g, side):
    if side == "candidate":
        return np.array(Image.open(OUT/f"sprites/{g}/{g}-albedo.png").convert("RGBA"))
    if side == "before":
        return np.array(Image.open(OUT/f"review/assembly-before/{g}.png").convert("RGBA"))
    reference = Image.open(OUT/f"source/{g}.png").convert("RGBA")
    return np.array(reference.resize((reference.width*SCALE,reference.height*SCALE), Image.Resampling.NEAREST))


def position(position, items):
    g,tile_x,tile_y = position
    ax,ay = items[g]["anchor"]
    return ax+22*(tile_x-tile_y),ay+22*(tile_x+tile_y)


def phase_in_canvas(scene, line, face, items):
    p = next(p for p in scene if p[0]==face.graphic)
    ox,oy = position(p, items)
    return round(SCALE*(line.world_phase-oy+face.slope*ox))


def keep_outer_edge(image, line, face, phase):
    # Remap only rows near the painted top. The rest of the tile, including its
    # open panes, opacity and footprint, remains independent of this edge fit.
    w = image.shape[1]
    lo,hi = face.low*SCALE,face.high*SCALE
    cols = np.arange(max(0,lo-5),min(w,hi+5))
    desired = phase + face.slope*cols
    amount = np.minimum(np.clip((cols-lo+5)/5,0,1),np.clip((hi+5-cols)/5,0,1))
    move_upper_columns(image,cols,desired,amount)


def move_upper_columns(image,cols,desired,amount):
    before = np.argmax(image[:,cols,3]>=128,axis=0)
    shift = np.rint((desired-before)*amount).astype(int)
    yy = np.arange(len(image))[:,None]
    fade = np.clip(1-np.maximum(yy-desired[None,:]-9,0)/14,0,1)
    y = np.clip(yy-np.rint(fade*shift).astype(int),0,len(image)-1)
    image[:,cols] = image[y,cols]


def tent_apex(image, scene, lines, items, repair=False):
    """Measure the central silhouette peak against the two fitted eave lines."""
    left,right = (line.world_phase for line in lines if line.direction==0)
    x,y = (right-left)/2,(left+right)/2
    ox,oy = position(scene[0],items)
    cx,cy = round((x-ox)*SCALE),round((y-oy)*SCALE)
    if repair:
        columns = np.arange(cx-6,cx+7)
        distances = np.abs(columns-cx)
        desired = cy+8*distances
        in_taper = np.clip((7-distances)/2,0,1)
        move_upper_columns(image,columns,desired,in_taper)
    solid = image[...,3]>=128
    ys,xs = np.nonzero(solid)
    top = int(ys.min())
    top_columns = xs[ys==top]
    horizontal = float(np.mean(top_columns))/SCALE+ox
    vertical = top/SCALE+oy
    return {"maxDeviationOriginalPx":float(np.hypot(horizontal-x,vertical-y)),
            "lineIntersectionOriginalPx":[x,y],"measuredApexOriginalPx":[horizontal,vertical]}


def paint_line(image, line, face, phase):
    """Paint a bevel into the actual albedo, retaining the material per column."""
    cols = np.arange(face.low*SCALE,face.high*SCALE)
    yy = phase+face.slope*cols
    rows = np.arange(-3,5)[:,None]+yy
    colors = image[rows,cols]
    support = (colors[...,3]>=128).all(axis=0)
    if support.mean()<.72:
        raise ValueError(f"{face.graphic} {line.name}: only {support.mean():.1%} solid samples")
    color = np.clip(np.median(colors[..., :3],axis=0),26,225).astype("i2")
    # An actual locally shaded, subpixel-measurable step. Its transition has
    # symmetric shoulders, so interpolation is independent of local base value.
    value = color[None]+RAMP[:,None,None]*line.direction
    image[rows[:,support],cols[support],:3] = np.uint8(value[:,support])


def measure(image,line,face,phase):
    cols = np.arange(face.low*SCALE,face.high*SCALE)
    xx = phase+face.slope*cols
    if not line.direction:
        opacity = image[:,cols,3]>=128
        assert opacity.any(axis=0).all(),"Missing outer edge coverage"
        error = np.argmax(opacity,axis=0)-xx
    else:
        offsets = np.arange(-4,6)
        pixels = image[xx+offsets[:,None],cols]
        solid = (pixels[...,3]>=128).all(axis=0)
        assert solid.mean()>=.70
        luma = pixels[:,solid,:3].mean(axis=2)
        gradient = np.diff(luma,axis=0)*line.direction
        pick = 1+np.argmax(gradient[1:-1],axis=0)
        j=np.arange(len(pick))
        prev,v,nxt=gradient[pick-1,j],gradient[pick,j],gradient[pick+1,j]
        denom = prev-2*v+nxt
        sub = np.divide(.5*(prev-nxt),denom,out=np.zeros_like(v),where=denom<-1e-6)
        error = offsets[pick] + sub
    return {"graphic":face.graphic,"slope":face.slope,
            "columnsOriginalPx":[face.low,face.high],
            "minOriginalPx":float(error.min()/SCALE),"maxOriginalPx":float(error.max()/SCALE),
            "count":len(error)}


def assess(footages,scene,lines,items):
    checks = {}
    for line in lines:
        samples = [measure(footages[f.graphic],line,f,phase_in_canvas(scene,line,f,items)) for f in line.faces]
        lower = min(0,min(s["minOriginalPx"] for s in samples))
        upper = max(0,max(s["maxOriginalPx"] for s in samples))
        checks[line.name] = {"maxDeviationOriginalPx":upper-lower,"worldPhase":line.world_phase,"samples":samples}
    return checks


def picture(name, scene, items):
    xy = [position(p,items) for p in scene]
    lo = np.min(xy,axis=0)
    hi = np.max([np.asarray(pos)+items[g]["size"] for pos,(g,*_) in zip(xy,scene)],axis=0)
    width,height = ((hi-lo)*SCALE).tolist()
    board = Image.new("RGBA",(3*(width+34),height+87),"#222a30")
    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc",16)
    draw = ImageDraw.Draw(board)
    draw.text((12,10),name+" · "+" / ".join(x[0] for x in scene),font=font,fill="#f9f0e0")
    for k, (side,label) in enumerate((("source","UO original"),("before","HD before alignment"),("candidate","HD revised"))):
        offset = k*(width+34)
        draw.text((offset+12,35),label,font=font,fill="#f9f0e0")
        for index in sorted(range(len(scene)),key=lambda i:scene[i][1]+scene[i][2]):
            g = scene[index][0]
            x,y = ((np.asarray(xy[index])-lo)*SCALE).tolist()
            board.alpha_composite(Image.fromarray(sprite(g,side)),(offset+17+x,63+y))
    target = OUT/f"review/assembly-{name}.png"
    board.save(target)
    return target,board


def update_rgba(g, rgba, manifest, items):
    entry = manifest[g]
    roof = entry["design"]["faceSplitPx"] if "faceSplitPx" in entry["design"] else None
    if roof is not None:
        right = np.broadcast_to(np.arange(rgba.shape[1])>=round(roof*4),rgba.shape[:2])
    else:
        right = np.zeros(rgba.shape[:2],dtype=bool)
    luma = cv2.cvtColor(rgba[..., :3], cv2.COLOR_RGB2GRAY).astype("f")/22
    layers = normal_channels(rgba,luma,entry["material"],right)
    check_maps(layers,items[g]["size"])
    for channel,layer in layers.items():
        record = entry["channels"][channel]
        path = OUT/record["file"]
        Image.fromarray(layer).save(path)
        record["sha256"] = sha256(path.read_bytes()).hexdigest()
    yy,xx = np.nonzero(rgba[...,3])
    box = [int(xx.min()),int(yy.min()),int(xx.max())+1,int(yy.max())+1]
    original = items[g]["bbox"]
    entry["design"]["bbox4x"] = box
    entry["design"]["visibleHeightDeviationOriginalPx"] = abs((box[3]-box[1])/4-(original[3]-original[1]))
    write(OUT/f"sprites/{g}/meta.json",entry)


def pending(reports):
    queue = CATALOG/"pending.csv"
    additions = {}
    for key,info in reports.items():
        if info["status"] != "pass":
            continue
        record = {
            "id":f"012c-036a-{key}","graphics":info["graphics"],
            "deviationOriginalPx":{k:v["maxDeviationOriginalPx"] for k,v in info["after"].items()},
            "thresholdOriginalPx":LIMIT,
            "report":(OUT/"assembly-verification.json").relative_to(ROOT).as_posix(),
            "status":"pass",
        }
        for g in info["graphics"]:
            additions.setdefault(g,[]).append(record)
    extended = OUT/"map-top-edge-verification.json"
    if extended.is_file():
        for row in read(extended)["groups"]:
            result = row["after"]
            if result["status"] != "top-edge-pass":
                continue
            record = {
                "id":f"012c-036a-top-{row['id']}","graphics":row["graphics"],
                "deviationOriginalPx":{"outer top edge":result["maxDeviationOriginalPx"]},
                "thresholdOriginalPx":LIMIT,"tileOffset":row["tileOffset"],
                "report":extended.relative_to(ROOT).as_posix(),
                "status":"top-edge-pass",
            }
            for g in row["graphics"]:
                additions.setdefault(g,[]).append(record)
    with (CATALOG/".catalog.lock").open("a") as handle:
        fcntl.flock(handle,fcntl.LOCK_EX)
        temp = queue.with_suffix(".csv.hd-assembly.tmp")
        with queue.open(encoding="utf-8-sig",newline="") as file,temp.open("w",encoding="utf-8-sig",newline="") as target:
            rows = csv.DictReader(file)
            fields = rows.fieldnames.copy()
            if HD_ASSEMBLY_NOTES not in fields:
                fields.append(HD_ASSEMBLY_NOTES)
            writer = csv.DictWriter(target, fieldnames=fields)
            writer.writeheader()
            found = set()
            for row in rows:
                g = row["key"].removeprefix("item:")
                if g in additions:
                    found.add(g)
                    new = additions[g]
                    ids = {x["id"] for x in new}
                    existing = json.loads(row.get(HD_ASSEMBLY_NOTES) or "[]")
                    row[HD_ASSEMBLY_NOTES] = json.dumps([
                        *[x for x in existing if x["id"] not in ids],*new
                    ],ensure_ascii=False,separators=(",",":"))
                writer.writerow(row)
        assert found==set(additions),set(additions)-found
        temp.replace(queue)


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only",choices=tuple(SCENES))
    parser.add_argument("--record-pending", action="store_true")
    parser.add_argument("--record-pending-only", action="store_true")
    args = parser.parse_args()
    if args.record_pending_only:
        pending(read(OUT/"assembly-verification.json")["groups"])
        return
    items = read(OUT/"items.json")
    manifest_file = OUT/"manifest.json"
    manifest = read(manifest_file)
    candidates = manifest["items"]
    proof_file = OUT/"assembly-verification.json"
    proofs = read(proof_file)["groups"] if args.only else {}
    for name,(scene,lines) in SCENES.items():
        if args.only and name!=args.only:
            continue
        graphics = list(dict.fromkeys(x[0] for x in scene))
        after = {g:sprite(g,"candidate") for g in graphics}
        before = {g:sprite(g,"before") for g in graphics}
        initial = {}
        for line in lines:
            try:
                initial.update(assess(before,scene,(line,),items))
            except (AssertionError,IndexError) as exc:
                initial[line.name] = {"status":"not measurable","reason":str(exc)}
        for line in lines:
            for face in line.faces:
                phase = phase_in_canvas(scene,line,face,items)
                operation = keep_outer_edge if line.direction==0 else paint_line
                operation(after[face.graphic],line,face,phase)
        check = assess(after,scene,lines,items)
        if name=="tent-roof":
            initial["central peak at eave intersection"] = tent_apex(before["0368"],scene,lines,items)
            check["central peak at eave intersection"] = tent_apex(after["0368"],scene,lines,items,repair=True)
        maximum = max(x["maxDeviationOriginalPx"] for x in check.values())
        report = {
            "graphics":graphics,
            "tilePlacements":scene,"before":initial,"after":check,
            "maxDeviationOriginalPx":maximum,
            "status":"pass" if maximum<LIMIT else "review",
        }
        for g in graphics:
            update_rgba(g,after[g],candidates,items)
        persisted = {g:sprite(g,"candidate") for g in graphics}
        persisted_check = assess(persisted,scene,lines,items)
        if name=="tent-roof":
            persisted_check["central peak at eave intersection"] = tent_apex(persisted["0368"],scene,lines,items)
        assert persisted_check==check
        path,_ = picture(name,scene,items)
        report["comparison"] = path.relative_to(OUT).as_posix()
        proofs[name] = report
        print(name,maximum,report["status"])
    boards = [Image.open(OUT/x["comparison"]).convert("RGBA") for x in proofs.values()]
    combined = Image.new("RGBA",(max(b.width for b in boards),sum(b.height for b in boards)),"#222a30")
    y = 0
    for board in boards:
        combined.alpha_composite(board,(0,y))
        y += board.height
    combined.save(OUT/"review/assembly.png")
    write(manifest_file,manifest)
    write(proof_file,{
        "comparison":"review/assembly.png","threshold":LIMIT,"operator":"<",
        "units":"original sprite pixels","groups":proofs,"evidence":"map-join-leads.json",
    })
    if args.record_pending:
        pending(proofs)


if __name__=="__main__":
    main()
