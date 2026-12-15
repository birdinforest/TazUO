"""Rebuild the user's selected wall, arch and stone sprites from fresh painted cells."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
from shutil import copy2

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import audit_r3_joins as assembly
from batch_prepare import OUT, read, write
from finish_masters import SCALE, channels
from package_review import validate
import review_walls
from review_walls import digest, horizontal_profile, rgba
from review_walls_r3 import arch_fill, cell_art, join_constraints, plaster_fill, staged_record
from revise_stone_r3 import fit_faces, join_supports

REV = OUT / "review/revision-4"
REL = REV.relative_to(OUT).as_posix()
SNAP = REV / "before"
STAGE = REV / "staged"
BASELINE = OUT / "review/revision-3/assembly-audit.json"
GROUPS = {
    "r4-braces-a": "037F 0380 0381 0383 0384 0385",
    "r4-braces-b": "0386 0387 0388 0389 038A 038B",
    "r4-plaster-a": "038C 038D 038E 038F 0390 0391",
    "r4-plaster-b": "0392 0393 0394 0395 0396",
    "r4-arches": "0397 0398 0399 039A 039B 03A0",
    "r4-03cc": "03CC",
}
CATEGORIES = {
    "plaster": [g for k, ids in GROUPS.items() if k.startswith(("r4-braces", "r4-plaster")) for g in ids.split()],
    "arch": GROUPS["r4-arches"].split(),
    "stone": ["03CC"],
}


def snapshot(entries):
    SNAP.mkdir(parents=True, exist_ok=True)
    if (SNAP/"manifest.json").is_file():
        return
    for g, entry in entries.items():
        copy2(OUT/entry["channels"]["albedo"]["file"], SNAP/f"{g}-albedo.png")
    write(SNAP/"manifest.json", {"items":entries})


def reference_board(ids, items, path):
    board = Image.new("RGBA", (230*len(ids), 372), "#253139")
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc",18)
    for index,g in enumerate(ids):
        raw=rgba(OUT/items[g]["source"])
        scale=min(208/raw.width,320/raw.height,4)
        size=(round(raw.width*scale),round(raw.height*scale))
        board.alpha_composite(raw.resize(size,Image.Resampling.NEAREST),
                              (230*index+(230-size[0])//2,36))
        draw.text((230*index+10,10),g,font=font,fill="white")
    board.save(path)


def painted_slope(im):
    solid=np.asarray(im)[...,3]>=128
    x=np.flatnonzero(solid.any(axis=0))
    middle=x[len(x)//4:len(x)-len(x)//4]
    return np.polyfit(middle,horizontal_profile(solid,"upper")[middle],1)[0]


def stone_envelope(source):
    # Model the limestone slab, front wall, and short return as intersecting
    # planes using their measured widths and projected native-pixel slopes.
    y4,x4=np.indices((source.height*SCALE,source.width*SCALE))
    x=x4/SCALE
    top=np.maximum(6-x,x-5)
    bottom=np.minimum(x+85,128-x)
    left,_,right,_=source.getbbox()
    rgba=np.zeros((*x.shape,4),np.uint8)
    rgba[...,3]=255*((x>=left)&(x<right)&(y4>=top*SCALE)&(y4<=bottom*SCALE))
    return rgba


def exterior_projection(graphic, item, source, output):
    native=assembly.prior.native_lines({graphic:np.asarray(source)},{graphic:item})
    shape=output[...,3]>=128
    origin_x,origin_y=item["anchor"]
    edges=[]
    for (_,edge,slope),runs in native.items():
        for phase,lo,hi in runs:
            x=np.arange(lo*SCALE+SCALE,hi*SCALE-SCALE)
            opaque=shape[:,x]
            if not opaque.any(axis=0).all():
                raise ValueError(f"Missing material on measured {edge} span {lo}–{hi}")
            y=assembly.prior.profile(opaque,edge)
            reference=(phase-origin_y+slope*origin_x)*SCALE+slope*x
            angle=abs(np.degrees(np.arctan(np.polyfit(x,y,1)[0]))-45*slope)
            residual=np.abs(y-reference)/SCALE
            edges.append({"edge":edge,"spanOriginalPx":[lo,hi],"slope":slope,
                          "angleDifferenceDeg":round(float(angle),5),
                          "maxYDifferenceOriginalPx":float(residual.max())})
    return edges


def stage_all(items, entries):
    plan=read(OUT/"review/revision-3/plaster-rubble-plan.json")
    overrides=read(REV/"overrides.json") if (REV/"overrides.json").is_file() else {}
    constraints=join_constraints(items,read(BASELINE))
    stone_support=join_supports(items)["03CC"]
    revised, pictures, errors, masters = {}, {}, {}, []
    for name, ids_text in GROUPS.items():
        ids=ids_text.split()
        board=OUT/f"boards/{name}.png"
        if not board.is_file():
            errors.update({g:"New mother sheet unavailable" for g in ids})
            continue
        ref=f"{REL}/{name}-source.png"
        reference_board(ids,items,OUT/ref)
        masters.append({"file":board.relative_to(OUT).as_posix(),"prompt":f"boards/{name}-prompt.txt",
                        "graphics":ids,"reference":ref})
        for slot,g in enumerate(ids):
            family=next(f for f,group in CATEGORIES.items() if g in group)
            source=rgba(OUT/items[g]["source"])
            spec={**plan.get(g,{"notes":"高石墙的主面、小端面和浅石压顶分别重绘。"}),
                  "grid":[1,1] if len(ids)==1 else [3,2],"slot":slot,"planarFacade":True,"category":family}
            spec.pop("flip",None)
            spec.update(overrides.get(g,{}))
            selected=OUT/f"boards/{spec.get('r4Board',name)}.png"
            try:
                cell,frame,master,crop=cell_art(selected,spec)
                if family=="stone":
                    if painted_slope(master)<0:
                        master=master.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                    output,fit=fit_faces(g,master,stone_envelope(source),stone_support)
                    fit["sceneSupport"]="measured wall, slab and end planes rebuilt for this revision"
                else:
                    if spec["mode"]!="corner":
                        spec.setdefault("flip",(painted_slope(master)>0)!=(spec["mode"]=="down"))
                    if family=="plaster":
                        output,fit=plaster_fill(source,master,spec,constraints[g])
                    else:
                        output,fit=arch_fill(source,master,g,flip=spec.get("flip",False),separate_planes=True)
                if not np.any(output[...,3]>=128):
                    raise ValueError("No visible painted pixels after projection")
                target=STAGE/g
                target.mkdir(parents=True,exist_ok=True)
                cell.save(target/f"{g}-native-cell.png")
                master.save(target/f"{g}-master.png")
                record=staged_record(entries[g],selected,target,frame,crop,source,output,fit,{},spec)
                record["measurements"]["externalProjection"]=exterior_projection(g,items[g],source,output)
                record.pop("stoneRevision",None)
                record["referenceBoard"]=ref
                record["wallRevision"]["revision"]=4
                record["visualReview"]["comparison"]=f"{REL}/{family}.png"
                for kind,values in channels(output,"rough" if family=="stone" else "plaster").items():
                    texture=target/f"{g}-{kind}.png"
                    Image.fromarray(values).save(texture)
                    record["channels"][kind]["sha256"]=digest(texture)
                revised[g]=record
                pictures[g]=output
            except (ValueError, IndexError) as error:
                errors[g]=str(error)
    review_walls.REVIEW=REV
    for family,ids in CATEGORIES.items():
        path=REV/f"{family}.png"
        review_walls.inspect_panels(f"R4 {family} / original, previous HD, new drawing",ids,entries,pictures,path)
        if len(ids)==1:
            with Image.open(path) as board:
                cropped=board.crop((0,0,340,board.height))
            cropped.save(path)
    write(REV/"staged.json",revised)
    write(REV/"masters.json",masters)
    write(REV/"stage-errors.json",errors)
    print("Staged",len(revised),"errors",errors)


def trials(items, entries, staged, *, rendering=False):
    originals={g:assembly.prior.rgba(OUT/v["source"]) for g,v in items.items()}
    old=read(SNAP/"manifest.json")["items"]
    before,before_hashes=assembly.measured_candidates(old,lambda g,e:SNAP/f"{g}-albedo.png")
    combined={**entries,**staged}
    images,hashes=assembly.measured_candidates(combined,lambda g,e:STAGE/g/f"{g}-albedo.png"
                                               if g in staged else OUT/e["channels"]["albedo"]["file"])
    fixtures,adjacency=assembly.fixtures_for(originals,items)
    for row in fixtures:
        row["before"]=assembly.apply_visual_status(row,assembly.measure(row,before,originals,items),old,before_hashes)
        row["after"]=assembly.apply_visual_status(row,assembly.measure(row,images,originals,items),combined,hashes)
        row["albedoSha256"]={g:hashes[g] for g in row["graphics"]}
        row["previousAlbedoSha256"]={g:before_hashes[g] for g in row["graphics"]}
    report={
        "thresholdOriginalPx":assembly.LIMIT,"operator":"<","resolutionScale":SCALE,
        "scope":"Measure the deposited 4× sprites at the same original anchors and documented map coordinates.",
        "fixtures":fixtures,"adjacencyWithoutMeasuredMatingFeatures":adjacency,
        "changedGraphics":sorted(g for g in hashes if hashes[g]!=before_hashes[g]),
        "counts":dict(assembly.Counter(row["after"]["status"] for row in fixtures)),
        "beforeCounts":dict(assembly.Counter(row["before"]["status"] for row in fixtures)),
    }
    if rendering:
        assembly.REVIEW=REV
        report["boards"]=assembly.write_boards(fixtures,originals,before,images,items)
        assembly.write_index(report)
    return report


def select(staged, approvals):
    output={}
    for g,notes in approvals.items():
        entry=deepcopy(staged[g])
        entry["status"]="visual-pass"
        entry["visualReview"].update(blocking=False,blockingReasons=[],geometryEligible=True,
            componentOpeningMaterialObservation=notes,scores={
                "identity":2,"viewAndProportion":2,"componentsAndOpenings":2,"paintedMaterial":1,"board":2})
        entry["wallRevision"]["observation"]=notes
        output[g]=entry
    return output


def publish(items, entries, staged, manifest):
    selected=select(staged,read(REV/"visual-decisions.json"))
    if set(selected)!=set(staged) or len(selected)!=30:
        raise SystemExit("Each of the 30 rebuilt sprites requires a visual decision.")
    previous=read(SNAP/"manifest.json")["items"]
    for g,entry in selected.items():
        if entry["masterSha256"]==previous[g]["masterSha256"]:
            raise SystemExit(f"{g} still points to the prior painting")
        m=entry["measurements"]
        vertically_aligned=(m["heightDifferenceOriginalPx"]<=1.5 and all(
            abs(m["candidateBounds"][i]-m["sourceBounds4x"][i])/SCALE<=1.5 for i in (1,3)))
        def edge_passes(edge):
            lo,hi=edge["spanOriginalPx"]
            return (edge["angleDifferenceDeg"]<=5 if hi-lo>=11
                    else edge["maxYDifferenceOriginalPx"]<=1.25)
        if not vertically_aligned or not all(map(edge_passes,m["externalProjection"])):
            raise SystemExit(f"{g} did not meet the exterior projection gate.")
    measurements=trials(items,entries,selected)
    regressions=[(r["id"],r["graphics"],r["after"]["status"],r["after"].get("maxDeviationOriginalPx"))
                 for r in measurements["fixtures"] if r["before"]["status"]=="profile-edge-pass"
                 and r["after"]["status"]!="profile-edge-pass"]
    if regressions:
        raise SystemExit(f"Previously passing interfaces regressed: {regressions}")
    scores=read(OUT/"review/scores.json")
    for g,new in selected.items():
        for relative in (new["nativeCell"],new["masterCrop"],*(v["file"] for v in new["channels"].values())):
            dest=OUT/relative
            tmp=dest.with_suffix(".r4-tmp")
            copy2(STAGE/g/dest.name,tmp)
            tmp.replace(dest)
        write(OUT/f"sprites/{g}/meta.json",new)
        entries[g]=new
        scores[g]=new["visualReview"]
    validate(entries,items)
    write(OUT/"manifest.json",manifest)
    write(OUT/"review/scores.json",scores)
    result=trials(items,entries,{},rendering=True)
    report=REV/"assembly-audit.json"
    write(report,result)
    assembly.prior.REPORT=report
    assembly.prior.note_pending(result["fixtures"])
    write(REV/"review.json",{
        "graphics":sorted(staged.keys()|set(read(REV/"stage-errors.json"))),"published":sorted(selected),
        "masters":read(REV/"masters.json"),"comparisonBoards":[f"{REL}/{family}.png" for family in CATEGORIES],
        "observations":read(REV/"visual-decisions.json"),"stageErrors":read(REV/"stage-errors.json"),
        "measurements":{g:entry["measurements"] for g,entry in selected.items()},
    })
    print("Published",len(selected),result["counts"])


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--publish",action="store_true")
    args=parser.parse_args()
    items=read(OUT/"items.json")
    manifest=read(OUT/"manifest.json")
    entries=manifest["items"]
    snapshot(entries)
    if args.publish:
        publish(items,entries,read(REV/"staged.json"),manifest)
    else:
        stage_all(items,entries)
        staged=read(REV/"staged.json")
        measurement=trials(items,entries,select(staged,{g:"Awaiting manual review" for g in staged}))
        write(REV/"staged-assembly.json",measurement)
        for r in measurement["fixtures"]:
            if r["before"]["status"]=="profile-edge-pass" and r["after"]["status"]!="profile-edge-pass":
                print(r["id"],r["after"]["status"],r["after"].get("maxDeviationOriginalPx"))


if __name__=="__main__":
    main()
