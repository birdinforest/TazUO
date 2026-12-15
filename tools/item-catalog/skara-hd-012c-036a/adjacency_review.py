"""Review the remaining 181 observed neighbors without inferring a joint from adjacency."""
from argparse import ArgumentParser
from collections import Counter, defaultdict, deque
import csv
import fcntl
from hashlib import sha256
import html
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import assemblies
import map_top_edges as prior
from batch_prepare import CATALOG, OUT, ROOT, read, write
from render import check_maps

SCALE = 4
LIMIT = .03
REVISION = OUT / "review/revision-2"
REPORT = REVISION / "assembly-measurements.json"
BOARDS = REVISION / "assembly-boards"
NOTE_PREFIX = "012c-036a-r2-"


def image(path):
    with Image.open(path) as file:
        return np.array(file.convert("RGBA"))


def edge(mask, name):
    if name == "cap":
        return mask.argmax(axis=0)
    return len(mask) - 1 - mask[::-1].argmax(axis=0)


def original_runs(items, originals):
    runs = defaultdict(list)
    for graphic, source in originals.items():
        mask = source[..., 3] >= 128
        x = np.arange(mask.shape[1])
        ox, oy = items[graphic]["anchor"]
        supported = mask.any(axis=0)
        for name in ("cap", "foot"):
            y = edge(mask, name)
            for direction in (1, -1):
                phase = y + oy - direction * (x + ox)
                phase[~supported] = 999
                changes = [0, *np.flatnonzero(np.diff(phase) != 0).tolist(), len(x)-1]
                ends = [i+1 for i in changes[1:]]
                starts = [0, *ends[:-1]]
                for start, stop in zip(starts, ends):
                    if stop-start >= 5 and phase[start] != 999:
                        runs[graphic, direction, name].append((start, stop, int(phase[start]), 0))
                # Some hand-drawn source lines alternate by one native pixel.
                # Require a dominant phase and a full continuous sample.
                for start in range(len(x)-5):
                    for stop in range(start+6,min(start+13,len(x)+1)):
                        window=phase[start:stop]
                        if not supported[start:stop].all() or np.ptp(window)!=1:
                            continue
                        nominal=int(np.median(window))
                        if np.count_nonzero(window==nominal)<.7*len(window):
                            continue
                        runs[graphic,direction,name].append((start,stop,nominal,1))
    return runs


def common_edges(pair, items, runs):
    a, b = pair["graphics"]
    dx, dy, _ = pair["tileOffset"]
    direction = 1 if dx else -1
    ax, _ = assemblies.position((a, 0, 0), items)
    bx, _ = assemblies.position((b, dx, dy), items)
    wx, wy = 22*(dx-dy), 22*(dx+dy)
    results = []
    for edge_name in ("cap", "foot"):
        choices = []
        for lo, hi, phase, spread in runs[a, direction, edge_name]:
            for next_lo, next_hi, next_phase, next_spread in runs[b, direction, edge_name]:
                # One native map step is parallel to this screen line, so its
                # translation does not alter the world phase.
                if phase != next_phase:
                    continue
                gap = next_lo+bx-hi-ax if direction == 1 else lo+ax-next_hi-bx
                # Restrict support to the mating ends. Large overlaps can be
                # a separate face rather than a continued edge.
                if -12 <= gap <= 1:
                    score = (spread+next_spread,abs(gap),-min(hi-lo,next_hi-next_lo))
                    choices.append((score,lo,hi,next_lo,next_hi,phase,gap,[spread,next_spread]))
        if choices:
            _, lo, hi, lb, hb, phase, gap, source_spread = min(choices)
            results.append({
                "feature": edge_name, "slope": direction, "worldPhase": phase,
                "sourceRangesOriginalPx": [[lo, hi], [lb, hb]],
                "sourceRangeGapOriginalPx": gap,
                "sourcePhaseSpreadOriginalPx":source_spread,
            })
            continue
        # A corner can link different screen axes. Require the original line
        # intersection to lie next to the visible end of both face segments.
        if a==b or pair["names"][0]!=pair["names"][1] or pair["instances"]<2:
            continue
        corners=[]
        for m in (1,-1):
            n=-m
            for lo,hi,p,spread in runs[a,m,edge_name]:
                if hi-lo<7 or spread:
                    continue
                for lb,hb,q,next_spread in runs[b,n,edge_name]:
                    if hb-lb<7 or next_spread:
                        continue
                    q+=wy-n*wx
                    x=(q-p)/(m-n)
                    left=[lo+ax,hi-1+ax]
                    right=[lb+bx,hb-1+bx]
                    ends=[min(abs(x-v) for v in segment) for segment in (left,right)]
                    opposite=(sum(left)*.5-x)*(sum(right)*.5-x)<0
                    if max(ends)<=2 and opposite:
                        corners.append((sum(ends),-(hi-lo+hb-lb),lo,hi,lb,hb,m,n,p,q,x))
        if corners:
            _,_,lo,hi,lb,hb,m,n,p,q,x=min(corners)
            results.append({
                "feature":edge_name,"memberSlopes":[m,n],"memberWorldPhases":[p,q],
                "sourceRangesOriginalPx":[[lo,hi],[lb,hb]],
                "originalCornerOriginalPx":[x,m*x+p],
                "sourcePhaseSpreadOriginalPx":[0,0],
            })
    return results


def original_contact(pair, items, originals):
    a, b = pair["graphics"]
    dx, dy, _ = pair["tileOffset"]
    coords = [assemblies.position((a, 0, 0), items), assemblies.position((b, dx, dy), items)]
    lo = np.min(coords, axis=0)
    hi = np.max([np.array(p) + items[g]["size"] for p, g in zip(coords, (a, b))], axis=0)
    masks = []
    for g, p in zip((a, b),coords):
        tile = originals[g][...,3]>=128
        x,y = np.array(p)-lo
        plane = np.zeros(tuple((hi-lo)[::-1]), dtype=bool)
        plane[y:y+tile.shape[0], x:x+tile.shape[1]] = tile
        masks.append(plane)
    contact = int(np.count_nonzero(masks[0] & masks[1]))
    buffered = cv2.dilate(masks[0].astype(np.uint8),np.ones((3,3),dtype=np.uint8))
    touches = bool((buffered & masks[1]).any())
    return contact,touches


def overlapping_profiles(row, items, originals):
    a,b=row["graphics"]
    if a==b or row["names"][0]!=row["names"][1] or row["instances"]<2:
        return []
    dx,dy,_=row["tileOffset"]
    ox,oy=assemblies.position((a,0,0),items)
    px,py=assemblies.position((b,dx,dy),items)
    left=originals[a][...,3]>=128
    right=originals[b][...,3]>=128
    x=np.arange(max(ox,px),min(ox+left.shape[1],px+right.shape[1]))
    if len(x)<3:
        return []
    both=left[:,x-ox].any(axis=0)&right[:,x-px].any(axis=0)
    accepted=[]
    for kind in ("cap","foot"):
        y1=edge(left,kind)[x-ox]+oy
        y2=edge(right,kind)[x-px]+py
        matches=np.flatnonzero(both&(np.abs(y1-y2)<=1))
        runs=np.split(matches,np.flatnonzero(np.diff(matches)>1)+1)
        longest=max(runs,key=len)
        if len(longest)<3:
            continue
        xx=x[longest]
        yy=(y1[longest]+y2[longest])/2
        accepted.append({
            "feature":kind,"sourceOverlapSamplesOriginalPx":[[int(k),float(v)] for k,v in zip(xx,yy)],
            "sourceMaxVerticalDifferenceOriginalPx":int(np.abs(y1[longest]-y2[longest]).max()),
        })
    return accepted


def choose_fixtures(items, originals, target):
    lookup = read(OUT/"map-join-leads.json")["pairs"]
    runs = original_runs(items, originals)
    candidates = defaultdict(list)
    for row in lookup:
        a, b = row["graphics"]
        if not target.intersection((a,b)):
            continue
        contact,touches = original_contact(row, items, originals)
        features = common_edges(row, items, runs) if touches else []
        if touches and not features:
            features=overlapping_profiles(row,items,originals)
        fitting = dict(row, features=features, projectedSourceOverlapOriginalPx=contact,
                       projectedSourceContactWithinOnePixel=touches)
        priority = (
            int(bool(features)), len(features), int(a != b),
            int(row["names"][0] == row["names"][1]), int(contact>0), row["instances"],
        )
        for g in target.intersection((a,b)):
            candidates[g].append((priority, fitting))
    chosen = {}
    for g in sorted(target):
        _, row = max(candidates[g],key=lambda entry: entry[0])
        a,b=row["graphics"]
        direction = "x" if row["tileOffset"][0] else "y"
        key = f"{a}-{b}-{direction}"
        chosen.setdefault(key, dict(row, id=key, requestedGraphics=[]))["requestedGraphics"].append(g)
    return list(chosen.values())


def samples(row, feature, index, items):
    a,b = row["graphics"]
    item = row["graphics"][index]
    dx,dy,_=row["tileOffset"] if index else (0,0,0)
    ox,oy = assemblies.position((item, dx, dy),items)
    if "sourceOverlapSamplesOriginalPx" in feature:
        xx,yy=np.array(feature["sourceOverlapSamplesOriginalPx"]).T*SCALE
        x=np.arange(int(xx[0]),int(xx[-1])+1)
        fitted=feature.get("fittedWorldRows4x")
        world=np.array(fitted) if fitted is not None else np.rint(np.interp(x,xx,yy)).astype(int)
        y=world-oy*SCALE
        xs=x-ox*SCALE
        valid=(y>=0)&(y<items[item]["size"][1]*SCALE)
        return xs[valid],y[valid]
    lo,hi=feature["sourceRangesOriginalPx"][index]
    if "memberSlopes" in feature:
        slope=feature["memberSlopes"][index]
        phase=feature["memberWorldPhases"][index]
    else:
        slope=feature["slope"]
        phase=feature["worldPhase"]
    # Leave the ambiguous native silhouette extrema at the ends outside the fit.
    xs=np.arange(lo*SCALE+2, hi*SCALE-2)
    y=(phase-oy+slope*ox)*SCALE+slope*xs
    valid=(y>=0)&(y<items[item]["size"][1]*SCALE)
    return xs[valid], y[valid]


def unify_overlapping_edges(fixtures,items):
    # A curved connector can mate with several pieces. Solve equal projected
    # contact rows together so fitting one neighbor cannot pull another away.
    solid=defaultdict(set)
    votes=defaultdict(list)
    graph=defaultdict(list)
    curves=[]
    for row in fixtures:
        positions=[assemblies.position((row["graphics"][0],0,0),items),
                   assemblies.position((row["graphics"][1],*row["tileOffset"][:2]),items)]
        for feature in row["features"]:
            kind=feature["feature"]
            if "sourceOverlapSamplesOriginalPx" not in feature:
                for i,g in enumerate(row["graphics"]):
                    xx,yy=samples(row,feature,i,items)
                    for x,y in zip(xx,yy):
                        solid[g,kind,int(x)].add(int(y))
                continue
            curves.append((row,feature,positions))
            source=np.array(feature["sourceOverlapSamplesOriginalPx"]).T*SCALE
            xx=np.arange(int(source[0,0]),int(source[0,-1])+1)
            yy=np.rint(np.interp(xx,*source)).astype(int)
            for x,y in zip(xx,yy):
                a,b=[(g,kind,int(x-ox*SCALE)) for g,(ox,_) in zip(row["graphics"],positions)]
                wa,wb=[pos[1]*SCALE for pos in positions]
                graph[a].append((b,wa-wb))
                graph[b].append((a,wb-wa))
                votes[a].append(int(y-wa))
                votes[b].append(int(y-wb))
    for prior_row in read(OUT/"map-top-edge-verification.json")["groups"]:
        for g in prior_row["graphics"]:
            xx,yy=prior.span(prior_row,g,items)
            for x,y in zip(xx,yy):
                node=(g,"cap",int(x))
                if node in graph:
                    solid[node].add(int(y))
    fitted={}
    for node in graph:
        if node in fitted:
            continue
        component={node:0}
        todo=deque([node])
        while todo:
            key=todo.popleft()
            for neighbor,delta in graph[key]:
                if neighbor not in component:
                    component[neighbor]=component[key]+delta
                    todo.append(neighbor)
        forced={y-d for n,d in component.items() for y in solid[n]}
        proposals=[y-d for n,d in component.items() for y in votes[n]]
        base=next(iter(forced)) if len(forced)==1 else int(np.rint(np.median(proposals)))
        fitted.update((n,base+d) for n,d in component.items())
    for row,feature,positions in curves:
        xa,ya=positions[0]
        g=row["graphics"][0]
        ref=feature["sourceOverlapSamplesOriginalPx"]
        kind=feature["feature"]
        feature["fittedWorldRows4x"]=[
            fitted[g,kind,x-xa*SCALE]+ya*SCALE
            for x in range(int(ref[0][0]*SCALE),int(ref[-1][0]*SCALE)+1)
        ]


def measure(row, photos, items):
    features = {}
    for feature in row["features"]:
        at = []
        for index, graphic in enumerate(row["graphics"]):
            opacity=photos[graphic][...,3]>=128
            xs, expected=samples(row,feature,index,items)
            run=opacity[:,xs]
            if not run.any(axis=0).all():
                break
            residual=(edge(run,feature["feature"])-expected)/SCALE
            at.append({
                "graphic":graphic,"columns4x":[int(xs[0]),int(xs[-1])+1],
                "count":len(xs),"residualOriginalPx":[float(residual.min()),float(residual.max())],
            })
        if len(at)==2:
            extent=[0.0,*[v for sample in at for v in sample["residualOriginalPx"]]]
            features[feature["feature"]]={"maxDeviationOriginalPx":max(extent)-min(extent),"samples":at}
    if not row["features"]:
        return {"status":"review", "reason":"Observed neighbor; no supported common cap or footing in the original at this placement."}
    if len(features)!=len(row["features"]):
        return {"status":"review", "reason":"Missing visible alpha support on a measured edge.", "edges":features}
    deviation=max(x["maxDeviationOriginalPx"] for x in features.values())
    return {"status":"profile-edge-pass" if deviation<LIMIT else "review",
            "maxDeviationOriginalPx":deviation, "edges":features}


def plan(rows, photos, items):
    targets=defaultdict(lambda: defaultdict(lambda: defaultdict(set)))
    for row in rows:
        for feature in row["features"]:
            for index,g in enumerate(row["graphics"]):
                xs,ys=samples(row,feature,index,items)
                for x,y in zip(xs,ys):
                    targets[g][feature["feature"]][int(x)].add(int(y))
    maps={}
    for g, features in targets.items():
        mask=photos[g][...,3]>=128
        supported=mask.any(axis=0)
        y=np.arange(len(mask))[:,None]
        offsets=np.zeros(mask.shape,dtype=np.int16)
        for name,values in features.items():
            start=edge(mask,name)
            direction=1 if name=="cap" else -1
            for x,ys in values.items():
                if not supported[x] or len(ys)!=1:
                    continue
                wanted=next(iter(ys))
                delta=wanted-start[x]
                if not 0<=wanted<len(mask) or abs(delta)>3*SCALE:
                    continue
                distance=(y[:,0]-wanted)*direction
                fade=np.clip(1-np.maximum(distance-6,0)/20,0,1)
                offsets[:,x]+=np.rint(fade*delta).astype(np.int16)
        if offsets.any():
            maps[g]=y-offsets
    return maps


def update(entry, sample, graphic, item):
    maps=prior.load_maps(entry)
    new={name:prior.resample(name,pixels,sample) for name,pixels in maps.items()}
    check_maps(new,item["size"])
    paths={}
    for name,pixels in new.items():
        record=entry["channels"][name]
        path=OUT/record["file"]
        temp=path.with_suffix(".png.tmp")
        Image.fromarray(pixels).save(temp,format="PNG")
        paths[name]=(path,temp,sha256(temp.read_bytes()).hexdigest())
    for name,(path,temp,digest) in paths.items():
        temp.replace(path)
        entry["channels"][name]["sha256"]=digest
    y,x=np.nonzero(new["albedo"][...,3])
    bbox=[int(x.min()),int(y.min()),int(x.max())+1,int(y.max())+1]
    entry["design"]["bbox4x"]=bbox
    entry["design"]["visibleHeightDeviationOriginalPx"]=abs((bbox[3]-bbox[1])/SCALE-(item["bbox"][3]-item["bbox"][1]))
    write(OUT/f"sprites/{graphic}/meta.json",entry)


def protect_existing(photos, after, adjusted, items):
    """Roll back any local edit that would invalidate an earlier passing seam."""
    old=read(OUT/"map-top-edge-verification.json")["groups"]
    while True:
        conflicting=set()
        for row in old:
            if not set(row["graphics"]).intersection(adjusted):
                continue
            result=prior.measure(row, after, items)
            if result["status"]!="top-edge-pass":
                conflicting.update(set(row["graphics"]).intersection(adjusted))
        for name,(scene,lines) in assemblies.SCENES.items():
            touched={g for g,*_ in scene}.intersection(adjusted)
            if not touched:
                continue
            proof=assemblies.assess(after,scene,lines,items)
            failure=any(x["maxDeviationOriginalPx"]>=LIMIT for x in proof.values())
            if name=="tent-roof":
                failure=failure or assemblies.tent_apex(after["0368"],scene,lines,items)["maxDeviationOriginalPx"]>=LIMIT
            if failure:
                conflicting.update(touched)
        if not conflicting:
            return
        for g in conflicting:
            after[g]=photos[g]
            del adjusted[g]


def keep_measured_surface_details(adjusted, items):
    for scene,lines in assemblies.SCENES.values():
        for line in lines:
            if not line.direction:
                continue
            for face in line.faces:
                sample=adjusted.get(face.graphic)
                if sample is None:
                    continue
                phase=assemblies.phase_in_canvas(scene,line,face,items)
                x=np.arange(face.low*SCALE,face.high*SCALE)
                y=phase+face.slope*x+np.arange(-4,6)[:,None]
                valid=(y>=0)&(y<sample.shape[0])
                cols=np.broadcast_to(x,y.shape)
                sample[y[valid],cols[valid]]=y[valid]


def note_pending(rows):
    queue=CATALOG/"pending.csv"
    notes=defaultdict(list)
    for row in rows:
        result=row["after"]
        entry={
            "id":NOTE_PREFIX+row["id"],"graphics":row["graphics"],"tileOffset":row["tileOffset"],
            "deviationOriginalPx":{k:v["maxDeviationOriginalPx"] for k,v in result.get("edges",{}).items()},
            "thresholdOriginalPx":LIMIT,"status":result["status"],
            "report":REPORT.relative_to(ROOT).as_posix(),
        }
        if result["status"]=="review":
            entry["reason"]=result.get("reason","A measured edge is still above the limit.")
        for g in set(row["graphics"]):
            notes[g].append(entry)
    with (CATALOG/".catalog.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        temp=queue.with_suffix(".csv.adjacency.tmp")
        seen=set()
        with queue.open(encoding="utf-8-sig",newline="") as source,temp.open("w",encoding="utf-8-sig",newline="") as output:
            reader=csv.DictReader(source)
            fields=list(reader.fieldnames)
            if "hdAssemblyNotes" not in fields:
                fields.append("hdAssemblyNotes")
            writer=csv.DictWriter(output,fieldnames=fields)
            writer.writeheader()
            for row in reader:
                key=row["key"]
                if key.startswith("item:"):
                    g=key[5:]
                    existing=json.loads(row.get("hdAssemblyNotes") or "[]")
                    if g in notes or any(n["id"].startswith(NOTE_PREFIX) for n in existing):
                        kept=[n for n in existing if not n["id"].startswith(NOTE_PREFIX)]
                        row["hdAssemblyNotes"]=json.dumps(kept+notes[g],ensure_ascii=False,separators=(",",":"))
                        if g in notes:
                            seen.add(g)
                writer.writerow(row)
        assert seen==set(notes)
        temp.replace(queue)


def composition(row, photos, items):
    a,b=row["graphics"]
    dx,dy,_=row["tileOffset"]
    places=[(a,0,0),(b,dx,dy)]
    xy=[assemblies.position(place,items) for place in places]
    lo=np.min(xy,axis=0)
    hi=np.max([np.asarray(p)+items[g]["size"] for (g,*_),p in zip(places,xy)],axis=0)
    canvas=Image.new("RGBA",tuple(((hi-lo)*SCALE).tolist()))
    for (g,*_),p in zip(places,xy):
        x,y=((p-lo)*SCALE).tolist()
        canvas.alpha_composite(Image.fromarray(photos[g]),(x,y))
    return canvas


def gallery(rows, originals, before, after, items):
    BOARDS.mkdir(parents=True,exist_ok=True)
    font=ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc",16)
    original4x={g:np.repeat(np.repeat(value,SCALE,axis=0),SCALE,axis=1) for g,value in originals.items()}
    entries=[]
    for page,start in enumerate(range(0,len(rows),6),1):
        chunk=rows[start:start+6]
        cards=[]
        for row in chunk:
            pics=[composition(row,data,items) for data in (original4x,before,after)]
            w,h=pics[0].size
            size=(max(1,w//2),max(1,h//2))
            card=Image.new("RGBA",(max(670,3*(size[0]+20)),size[1]+67),"#232c32")
            draw=ImageDraw.Draw(card)
            value=row["after"].get("maxDeviationOriginalPx")
            label="review: joint evidence unresolved" if value is None else f"{row['after']['status']}    {value:.3f} original px"
            draw.text((10,7),f"{row['id']}   map {row['example']['map']}   {label}",font=font,fill="#f8efdf")
            for index,(pic,title) in enumerate(zip(pics,("UO original","Before review","Revised HD"))):
                x=index*(card.width//3)
                draw.text((x+10,31),title,font=font,fill="#f8efdf")
                card.alpha_composite(pic.resize(size,Image.Resampling.LANCZOS),(x+10,54))
            cards.append(card)
        board=Image.new("RGBA",(max(x.width for x in cards),sum(x.height for x in cards)),"#232c32")
        y=0
        for card in cards:
            board.alpha_composite(card,(0,y))
            y+=card.height
        file=BOARDS/f"{page:03d}.png"
        board.save(file)
        entries.append({"file":file.relative_to(REVISION).as_posix(),"graphics":sorted({g for r in chunk for g in r["graphics"]}),"scenes":[r["id"] for r in chunk]})
    return entries


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--publish",action="store_true")
    args=parser.parse_args()
    items=read(OUT/"items.json")
    catalog=OUT/"manifest.json"
    manifest=read(catalog)
    entries=manifest["items"]
    target=set(read(REVISION/"before/verification.json")["assemblyCoverage"]["graphicsWithUnmeasuredMapAdjacency"])
    originals={g:image(OUT/v["source"]) for g,v in items.items()}
    fixtures=choose_fixtures(items,originals,target)
    assert {g for r in fixtures for g in r["requestedGraphics"]}==target
    unify_overlapping_edges(fixtures,items)
    photo={g:image(OUT/entry["channels"]["albedo"]["file"]) for g,entry in entries.items()}
    adjusted=plan(fixtures,photo,items)
    keep_measured_surface_details(adjusted,items)
    after=dict(photo)
    for g,sample in list(adjusted.items()):
        value=prior.resample("albedo",photo[g],sample)
        y,_=np.nonzero(value[...,3])
        baseline=items[g]["bbox"]
        height_delta=abs((np.ptp(y)+1)/SCALE-(baseline[3]-baseline[1])) if len(y) else float("inf")
        if prior.interior_openings(value)!=prior.interior_openings(photo[g]) or height_delta>1.25:
            del adjusted[g]
            continue
        after[g]=value
    protect_existing(photo,after,adjusted,items)
    snapshot={g:image(REVISION/"before"/f"{g}.png") for g in {g for row in fixtures for g in row["graphics"]}}
    for row in fixtures:
        row["before"]=measure(row,snapshot,items)
        row["after"]=measure(row,after,items)
    passed=[r for r in fixtures if r["after"]["status"]=="profile-edge-pass"]
    covered={g for r in passed for g in r["graphics"]}&target
    print(len(fixtures),"fixtures for",len(target),"targets;",len(passed),"passing fixtures covering",len(covered),";",len(adjusted),"adjusted Graphics",flush=True)
    print("review reasons",dict(Counter(r["after"].get("reason","above limit") for r in fixtures if r not in passed)),flush=True)
    if not args.publish:
        write(Path("/tmp/tazuo-rev2-assembly-dry.json"),fixtures)
        return
    for g,sample in adjusted.items():
        update(entries[g],sample,g,items[g])
    write(catalog,manifest)
    for g in adjusted:
        persisted=image(OUT/entries[g]["channels"]["albedo"]["file"])
        np.testing.assert_array_equal(persisted,after[g])
    boards=gallery(fixtures,originals,snapshot,after,items)
    write(REPORT,{
        "thresholdOriginalPx":LIMIT,"operator":"<","scope":"Observed placement and supported alpha cap or footing, including local curved overlap; interior decoration and other joint features are unverified.",
        "targetGraphics":sorted(target),"passingTargetGraphics":sorted(covered),"reviewTargetGraphics":sorted(target-covered),
        "changedGraphics":sorted(adjusted),"fixtures":fixtures,"boards":boards,
    })
    note_pending(fixtures)
    lines=[
        '<!doctype html><meta charset="utf-8"><title>地图邻接复核</title>',
        '<style>body{background:#20282c;color:#eee;font:17px system-ui;max-width:1000px;margin:32px auto}a{color:#aad7ff}img{max-width:100%}</style>',
        '<h1>0x012C–0x036A · 地图邻接复核</h1>',
        f'<p>{len(target)} 个目标 Graphic，{len(fixtures)} 个地图组合，{len(covered)} 件有达到门槛的可辨认轮廓线。</p>',
        '<p><a href="assembly-measurements.json">逐组依据、测量与待审理由</a></p>',
    ]
    for board in boards:
        member=", ".join(board["scenes"])
        lines.append(f'<details><summary>{html.escape(member)}</summary><p><img loading="lazy" src="{board["file"]}" alt="{html.escape(member)}"></p></details>')
    (REVISION/"assembly.html").write_text("\n".join(lines)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
