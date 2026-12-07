"""Fit and remeasure witnessed alpha interfaces on the ImageGen candidates."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import csv
import fcntl
from hashlib import sha256
from html import escape
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from batch_prepare import CATALOG, OUT, ROOT, read, write
from finish_masters import openings

SCALE = 4
LIMIT = 0.03
SHIFT_LIMIT = 4 * SCALE + 1
PREFIX = "036b-03ce-"
EXTERIOR = {"albedo":0,"faces":0,"normal":(128,128,255),"roughness":255,"ao":255}
OBSERVED_FAMILIES = {"metal wall","stone wall","plaster wall","archway","wooden beam","wooden fence","tent wall","rope"}
FLOORS = {"03A3","03A4"}
REPORT = OUT/"assembly-verification.json"


def rgba(path):
    with Image.open(path) as im:
        return np.array(im.convert("RGBA"))


def profile(mask, edge):
    if edge=="foot":
        return len(mask)-1-mask[::-1].argmax(axis=0)
    return mask.argmax(axis=0)


def native_lines(originals, items):
    lines=defaultdict(list)
    for g,pixels in originals.items():
        alpha=pixels[...,3]>=128
        x=np.arange(alpha.shape[1])
        ox,oy=items[g]["anchor"]
        present=alpha.any(axis=0)
        for edge in ("cap","foot"):
            y=profile(alpha,edge)
            for slope in (1,-1):
                phase=y+oy-slope*(x+ox)
                phase[~present]=999
                cuts=[0,*(np.flatnonzero(np.diff(phase)!=0)+1).tolist(),len(x)]
                for lo,hi in zip(cuts,cuts[1:]):
                    if hi-lo>=7 and phase[lo]!=999:
                        lines[g,edge,slope].append((int(phase[lo]),lo,hi))
    return lines


def pos(graphic, dx, dy, items):
    x,y=items[graphic]["anchor"]
    return x+22*(dx-dy),y+22*(dx+dy)


def get_pair_features(row, lines, items):
    a,b=row["graphics"]
    dx,dy,_=row["tileOffset"]
    if a==b and a in FLOORS:
        slope=-1 if dx else 1
        # The tile step is normal to the mating diamond side.
        ox,oy=pos(a,0,0,items)
        px,py=pos(b,dx,dy,items)
        for pa,la,ha in lines[a,"foot",slope]:
            for pb,lb,hb in lines[b,"cap",slope]:
                pb+=py-oy-slope*(px-ox)
                if pa==pb and la+ox==lb+px and ha+ox==hb+px:
                    return [{"label":"diamond contact","slope":slope,"phase":pa,
                             "members":[["foot",la,ha],["cap",lb,hb]]}]
        return []
    if (a,b,dx,dy)==("037E","03A3",0,1):
        ox,_=pos(a,0,0,items)
        px,_=pos(b,dx,dy,items)
        for pa,la,ha in lines[a,"foot",1]:
            for pb,lb,hb in lines[b,"cap",1]:
                if pa==pb+44 and (la+ox,ha+ox)==(lb+px,hb+px):
                    return [{"label":"wall footing to deck","slope":1,"phase":pa,
                             "members":[["foot",la,ha],["cap",lb,hb]]}]
        return []
    if row["names"][0]!=row["names"][1] or row["names"][0] not in OBSERVED_FAMILIES:
        return []
    slope=1 if dx else -1
    ox,_=pos(a,0,0,items)
    px,_=pos(b,dx,dy,items)
    features=[]
    for edge in ("cap","foot"):
        choices=[]
        for p,x0,x1 in lines[a,edge,slope]:
            for q,y0,y1 in lines[b,edge,slope]:
                gap=y0+px-x1-ox if slope==1 else x0+ox-y1-px
                if p==q and -10<=gap<=1:
                    choices.append((abs(gap),-min(x1-x0,y1-y0),p,x0,x1,y0,y1))
        if choices:
            _,_,p,x0,x1,y0,y1=min(choices)
            features.append({"label":edge,"slope":slope,"phase":p,
                             "members":[[edge,x0,x1],[edge,y0,y1]]})
    return features


def fixtures_for(originals,items):
    leads=read(OUT/"map-join-leads.json")["pairs"]
    lines=native_lines(originals,items)
    proposed=[]
    extras={
        ("037E","037E",(1,0,0)),("037E","03A3",(0,1,0)),
        ("03A7","03AA",(0,1,0)),("03A8","03AA",(1,0,0)),
        ("03C8","03C7",(1,0,0)),("03C9","03C7",(0,1,0)),
        ("03C0","03BE",(1,0,0)),("03C1","03BE",(0,1,0)),
    }
    for row in leads:
        a,b=row["graphics"]
        offset=tuple(row["tileOffset"])
        features=get_pair_features(row,lines,items)
        if features or (a,b,offset) in extras:
            direction="x" if offset[0] else "y"
            proposed.append(dict(row, id=f"{a}-{b}-{direction}", features=features,
                                 preferred=(a,b,offset) in extras or a==b and a in FLOORS))
    proposed.sort(key=lambda r:(r["preferred"],bool(r["features"]),r["instances"]),reverse=True)
    keep=[]
    covered=set()
    for row in proposed:
        g=set(row["graphics"])
        if row["preferred"] or g-covered:
            keep.append(row)
            if row["features"]:
                covered.update(g)
    return keep


def samples(row,feature,index,items):
    graphic=row["graphics"][index]
    dx,dy,_=row["tileOffset"] if index else (0,0,0)
    ox,oy=pos(graphic,dx,dy,items)
    side,lo,hi=feature["members"][index]
    margin=6 if hi-lo>=12 else 3
    x=np.arange(lo*SCALE+margin,hi*SCALE-margin)
    y=(feature["phase"]-oy+feature["slope"]*ox)*SCALE+feature["slope"]*x
    valid=(y>=0)&(y<items[graphic]["size"][1]*SCALE)
    return side,x[valid],y[valid]


def measure(row,photos,items):
    if not row["features"]:
        return {"status":"review","reason":"Map placement is verified; a common contour or attachment line has not been established."}
    details={}
    for feature in row["features"]:
        measurements=[]
        for i,g in enumerate(row["graphics"]):
            side,x,y=samples(row,feature,i,items)
            alpha=photos[g][:,x,3]>=128
            if not alpha.any(axis=0).all():
                return {"status":"review","reason":"Eligible original border is absent in one exported candidate.","edges":details}
            offset=(profile(alpha,side)-y)/SCALE
            measurements.append({"graphic":g,"edge":side,"sampleColumns4x":[int(x[0]),int(x[-1])+1],
                                 "deviation":[float(offset.min()),float(offset.max())],"sampleCount":len(offset)})
        errors=[0.0,*[v for step in measurements for v in step["deviation"]]]
        details[feature["label"]]={"maxDeviationOriginalPx":max(errors)-min(errors),"samples":measurements}
    error=max(d["maxDeviationOriginalPx"] for d in details.values())
    return {"status":"profile-edge-pass" if error<LIMIT else "review","maxDeviationOriginalPx":error,"edges":details}


def edge_remaps(fixtures,photos,items):
    targets=defaultdict(lambda: defaultdict(lambda: defaultdict(set)))
    for row in fixtures:
        if not all(g in photos for g in row["graphics"]):
            continue
        for feature in row["features"]:
            for index,g in enumerate(row["graphics"]):
                side,xx,yy=samples(row,feature,index,items)
                for x,y in zip(xx,yy):
                    targets[g][side][int(x)].add(int(y))
    result={}
    for g,ends in targets.items():
        mask=photos[g][...,3]>0
        columns=mask.any(axis=0)
        y=np.arange(mask.shape[0])[:,None]
        # The plain iron panel has a single ruled face with both cap and foot
        # visible. Rectify that face between the measured rails as a unit.
        limit=7*SCALE if g=="037E" else SHIFT_LIMIT
        edges={side:profile(mask,side) for side in ("cap","foot")}
        deltas={side:np.zeros(mask.shape[1],dtype=np.int16) for side in edges}
        for side,points in ends.items():
            for x,options in points.items():
                if len(options)!=1 or not columns[x]:
                    continue
                wanted=next(iter(options))
                delta=wanted-edges[side][x]
                if abs(delta)>limit:
                    continue
                deltas[side][x]=delta
        new_top=edges["cap"]+deltas["cap"]
        new_bottom=edges["foot"]+deltas["foot"]
        valid=(new_bottom>new_top)&columns
        half=np.clip((new_bottom-new_top)/2,1,20)
        top_weight=np.clip(1-(y-new_top)/half,0,1)
        bottom_weight=np.clip(1-(new_bottom-y)/half,0,1)
        shift=np.rint(top_weight*deltas["cap"]+bottom_weight*deltas["foot"]).astype(np.int16)
        if g=="037E":
            face_columns=np.array(sorted(ends["cap"].keys() & ends["foot"].keys()),dtype=int)
            span=np.maximum(new_bottom[face_columns]-new_top[face_columns],1)
            fraction=np.clip((y-new_top[face_columns])/span,0,1)
            shift[:,face_columns]=np.rint(
                deltas["cap"][face_columns]*(1-fraction)+deltas["foot"][face_columns]*fraction
            ).astype(np.int16)
        shift[:,~valid]=0
        if shift.any():
            result[g]=y-shift
    return result


def remap(name,pixels,mapping):
    x=np.arange(mapping.shape[1])
    result=pixels[np.clip(mapping,0,len(pixels)-1),x]
    result[(mapping<0)|(mapping>=len(pixels))]=EXTERIOR[name]
    return result


def significant_openings(pixels):
    return [r for r in openings(pixels[...,3]>=128) if r[-1]>=SCALE*SCALE]


def preserves_visible_edges(before, after):
    source=before[...,3]>=128
    candidate=after[...,3]>=128
    columns=source.any(axis=0)
    if np.any(columns & ~candidate.any(axis=0)):
        return False
    adjacent=columns[1:] & columns[:-1]
    for side in ("cap","foot"):
        shift=profile(candidate,side)-profile(source,side)
        if np.any(np.abs(np.diff(shift)[adjacent])>=SCALE):
            return False
    return len(significant_openings(after))==len(significant_openings(before))


def update(g,entry,mapping,after):
    for layer, record in entry["channels"].items():
        path=OUT/record["file"]
        with Image.open(path) as im:
            value=remap(layer,np.array(im),mapping)
        if layer=="albedo":
            np.testing.assert_array_equal(value,after)
        tmp=path.with_suffix(".png.tmp")
        Image.fromarray(value).save(tmp,format="PNG")
        tmp.replace(path)
        record["sha256"]=sha256(path.read_bytes()).hexdigest()
    bounds=Image.fromarray(after).getbbox()
    entry["measurements"]["candidateBounds"]=list(bounds)
    source=entry["measurements"]["sourceBounds4x"]
    entry["measurements"]["heightDifferenceOriginalPx"]=abs((bounds[3]-bounds[1])-(source[3]-source[1]))/SCALE
    entry["measurements"]["widthDifferenceOriginalPx"]=abs((bounds[2]-bounds[0])-(source[2]-source[0]))/SCALE
    entry["measurements"]["candidateEnclosedOpenings4x"]=significant_openings(after)
    original=rgba(OUT/entry["source"])[...,3]>=128
    original=np.repeat(np.repeat(original,SCALE,axis=0),SCALE,axis=1)
    alpha=after[...,3]>=128
    entry["measurements"]["worldShapeIoU"]=round(float((original&alpha).sum()/(original|alpha).sum()),4)
    entry["assemblyProfileCorrection"]="Local cap/foot projection correction after the painted mother was fitted; the native cell is unchanged."
    write(OUT/f"sprites/{g}/meta.json",entry)


def note_pending(fixtures):
    queue=CATALOG/"pending.csv"
    updates=defaultdict(list)
    for row in fixtures:
        result=row["after"]
        if result["status"]!="profile-edge-pass":
            continue
        entry={"id":PREFIX+row["id"],"graphics":row["graphics"],"tileOffset":row["tileOffset"],
               "deviationOriginalPx":{k:v["maxDeviationOriginalPx"] for k,v in result["edges"].items()},
               "thresholdOriginalPx":LIMIT,"status":"profile-edge-pass","report":REPORT.relative_to(ROOT).as_posix()}
        for g in set(row["graphics"]):
            updates[g].append(entry)
    with (CATALOG/".catalog.lock").open("a") as hold:
        fcntl.flock(hold,fcntl.LOCK_EX)
        temp=queue.with_suffix(".csv.036b-tmp")
        with queue.open(encoding="utf-8-sig",newline="") as source,temp.open("w",encoding="utf-8-sig",newline="") as target:
            reader=csv.DictReader(source)
            writer=csv.DictWriter(target,fieldnames=reader.fieldnames)
            writer.writeheader()
            keys=set()
            for row in reader:
                if row["key"].startswith("item:"):
                    g=row["key"][5:]
                    old=json.loads(row.get("hdAssemblyNotes") or "[]")
                    if g in updates or any(n["id"].startswith(PREFIX) for n in old):
                        kept=[n for n in old if not n["id"].startswith(PREFIX)]
                        row["hdAssemblyNotes"]=json.dumps(kept+updates.get(g,[]),ensure_ascii=False,separators=(",",":"))
                        keys.add(g)
                writer.writerow(row)
        assert set(updates)<=keys
        temp.replace(queue)


def boards(fixtures,originals,after,items):
    source4={g:np.repeat(np.repeat(im,SCALE,axis=0),SCALE,axis=1) for g,im in originals.items()}
    font=ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc",16)
    outputs=[]
    for page,start in enumerate(range(0,len(fixtures),6),1):
        chunk=fixtures[start:start+6]
        rows=[]
        for group in chunk:
            a,b=group["graphics"]
            dx,dy,_=group["tileOffset"]
            offsets=[pos(a,0,0,items),pos(b,dx,dy,items)]
            lo=np.min(offsets,axis=0)
            hi=np.max([np.asarray(p)+items[g]["size"] for g,p in zip((a,b),offsets)],axis=0)
            w,h=((hi-lo)*SCALE).tolist()
            card=Image.new("RGBA",(max(690,w*2+28),h+62),"#242e34")
            drawing=ImageDraw.Draw(card)
            error=group["after"].get("maxDeviationOriginalPx")
            label=(f"{group['after']['status']}   {error:.3f} original px" if error is not None else group["after"]["status"])
            drawing.text((8,7),f"{group['id']} · map {group['example']['map']} · {label}",font=font,fill="#f6edda")
            for index,(caption,photos) in enumerate((("UO original",source4),("HD candidate",after))):
                left=index*(max(w+14,345))
                drawing.text((left+8,29),caption,font=font,fill="#f6edda")
                for g,p in zip((a,b),offsets):
                    if g not in photos:
                        continue
                    x,y=((p-lo)*SCALE).tolist()
                    card.alpha_composite(Image.fromarray(photos[g]),(left+8+x,53+y))
            rows.append(card)
        full=Image.new("RGBA",(max(r.width for r in rows),sum(r.height for r in rows)),"#242e34")
        y=0
        for card in rows:
            full.alpha_composite(card,(0,y))
            y+=card.height
        out=OUT/f"review/assembly-{page:03d}.png"
        full.save(out)
        outputs.append({"file":out.relative_to(OUT).as_posix(),"graphics":sorted({g for r in chunk for g in r['graphics']})})
    return outputs


def write_index(pages,counts):
    body=[
        '<!doctype html><html lang="zh"><meta charset="utf-8"><title>036B–03CE 试拼</title>',
        '<style>body{background:#162026;color:#eee7db;font:16px system-ui;max-width:1040px;margin:28px auto;padding:0 16px}a{color:#b7dcf7}img{max-width:100%}details{margin:12px 0}</style>',
        '<h1>0x036B–0x03CE 地图试拼</h1>',
        f'<p>{sum(counts.values())} 组。已量测的共用边通过 {counts["profile-edge-pass"]} 组，其他组合仍待审。门槛为严格小于 0.03 个原图像素。</p>',
        '<p><a href="../index.html">批次总览</a> · <a href="../assembly-verification.json">逐组坐标、量测与待审原因</a></p>',
    ]
    for page in pages:
        name=escape(Path(page["file"]).name)
        caption=escape(" / ".join(page["graphics"]))
        body.append(f'<details><summary>{caption}</summary><img src="{name}" alt="{caption}" loading="lazy"></details>')
    (OUT/"review/assembly.html").write_text("\n".join(body)+"\n",encoding="utf-8")


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--publish",action="store_true")
    parser.add_argument("--measure-only",action="store_true",
                        help="Recheck the final candidates without transforming any pixels.")
    parser.add_argument("--before",type=Path,
                        help="Snapshot directory containing the earlier <Graphic>-albedo.png files.")
    args=parser.parse_args()
    items=read(OUT/"items.json")
    manifest=read(OUT/"manifest.json")
    all_fixtures=fixtures_for({g:rgba(OUT/r["source"]) for g,r in items.items()},items)
    entries=manifest["items"]
    wanted={g for r in all_fixtures for g in r["graphics"]}
    photos={
        g:rgba(OUT/entries[g]["channels"]["albedo"]["file"])
        for g in wanted if entries.get(g,{}).get("channels")
    }
    originals={g:rgba(OUT/items[g]["source"]) for g in wanted}
    available=[row for row in all_fixtures if all(g in photos for g in row["graphics"])]
    eligible=[row for row in available if all(entries[g]["status"]=="visual-pass" for g in row["graphics"])]
    mapping={} if args.measure_only else edge_remaps(eligible,photos,items)
    baseline=(
        {g:rgba(args.before/f"{g}-albedo.png") for g in photos}
        if args.before else photos
    )
    after=dict(photos)
    for g,mapped in list(mapping.items()):
        candidate=remap("albedo",photos[g],mapped)
        bounds=Image.fromarray(candidate).getbbox()
        original=items[g]["bbox"]
        height_error=abs((bounds[3]-bounds[1])/SCALE-(original[3]-original[1]))
        if height_error>1.25 or not preserves_visible_edges(photos[g],candidate):
            del mapping[g]
            continue
        after[g]=candidate
    for row in all_fixtures:
        if all(g in after for g in row["graphics"]):
            row["before"]=measure(row,baseline,items)
            row["after"]=measure(row,after,items)
            if row not in eligible:
                row["after"]["numericStatus"]=row["after"]["status"]
                row["after"]["status"]="review"
                row["after"]["reason"]="At least one candidate is awaiting visual acceptance."
        else:
            row["after"]={"status":"review","reason":"One or more painted candidates are pending."}
    counts=Counter(row["after"]["status"] for row in all_fixtures)
    print("fixtures",len(all_fixtures),"available",len(available),"visual-pass",len(eligible),
          "adjusted",len(mapping),dict(counts),flush=True)
    if not args.publish:
        write(Path("/tmp/tazuo-036b-assembly-dry.json"),all_fixtures)
        return
    for g,adjustment in mapping.items():
        update(g,entries[g],adjustment,after[g])
        persisted=rgba(OUT/entries[g]["channels"]["albedo"]["file"])
        np.testing.assert_array_equal(persisted,after[g])
    write(OUT/"manifest.json",manifest)
    pages=boards(all_fixtures,originals,after,items)
    previous=read(REPORT) if REPORT.is_file() else {"fixtures":[],"changedGraphics":[]}
    old={r["id"]:r for r in previous["fixtures"]}
    for row in all_fixtures:
        recorded=old.get(row["id"])
        if not args.before and recorded and recorded["features"]==row["features"] and "before" in recorded:
            row["before"]=recorded["before"]
    write(REPORT,{"thresholdOriginalPx":LIMIT,"operator":"<","scope":"Deposited alpha edges only; internal trim or rope fittings need separate proof.",
                  "fixtures":all_fixtures,"boards":pages,"changedGraphics":sorted(set(mapping)|set(previous["changedGraphics"])),
                  "counts":dict(counts)})
    note_pending(all_fixtures)
    write_index(pages,counts)


if __name__=="__main__":
    main()
