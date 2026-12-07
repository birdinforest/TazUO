"""Project the newly painted masonry into the established assembly dimensions."""
from argparse import ArgumentParser
from hashlib import sha256

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from assembly_review import profile, rgba, samples
from audit_r3_joins import fixtures_for
from batch_prepare import OUT, read, write
from finish_masters import SCALE, channels, openings
from review_walls import audit, describe_cell, sample_master

REVISION = OUT/"review/revision-3"
BEFORE = REVISION/"before"
GROUPS = {
    "r3-stone-low": ("03C0","03C1","03C2"),
    "r3-stone-tall": ("03C7","03C8","03C9","03CA"),
    "r3-stone-lime": ("03CB","03CC","03CD","03CE"),
    "r3-stone-lime-fine": ("03CB","03CC","03CD","03CE"),
}
RETAINED = {
    "03C3":"低石墙断面保留独立塌石和顶部落差，朝向与原图一致。原样保留。",
    "03C4":"右侧低翼、断口和较高转角分开可读，砌缝粗而不齐。原样保留。",
    "03C5":"沿斜向保持逐级退低的破墙和天然石缝，未把断口画成砌砖。原样保留。",
    "03C6":"以本件的粗粝不规则石块、宽深灰缝和连续碎断顶面为石材参照。原样保留。",
}
SHORT_FACE_ON_RIGHT = {"03C0","03C8","03CC"}
SHORT_FACE_ON_LEFT = {"03C1","03C9","03CD"}
FONT = "/System/Library/Fonts/Helvetica.ttc"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def front_corner(foot, left, right, g):
    span=right-left
    if g in SHORT_FACE_ON_RIGHT:
        start,stop=.50,.94
    elif g in SHORT_FACE_ON_LEFT:
        start,stop=.06,.50
    else:
        start,stop=.24,.76
    low=max(left+1,round(left+span*start))
    high=min(right-1,round(left+span*stop))
    smoothed=cv2.GaussianBlur(foot.astype(np.float32)[None,:],(5,1),0)[0]
    return low+int(np.argmax(smoothed[low:high]))


def join_supports(originals):
    native={g:rgba(OUT/item["source"]) for g,item in originals.items()}
    fixtures,_=fixtures_for(native,originals)
    supports={}
    for row in fixtures:
        if row["extent"]!="interface":
            continue
        for feature in row["features"]:
            if feature["label"] not in ("cap","foot"):
                continue
            for index,g in enumerate(row["graphics"]):
                side,x,y=samples(row,feature,index,originals)
                rail=supports.setdefault(g,{}).setdefault(side,{})
                for column,value in zip(x,y):
                    assert column not in rail or rail[column]==value, (g,side,column)
                    rail[column]=value
    return supports


def projected_edge(old, side, columns, support):
    old_edge=profile(old,side)[columns]
    if not support:
        return old_edge
    x=np.array(sorted(support))
    if not np.isin(x,columns).all():
        raise ValueError(f"Measured {side} departs from the old coloured width")
    y=np.array([support[i] for i in x])
    shift=y-profile(old,side)[x]
    # Fix the full middle of each witnessed linear interface. At the unmeasured
    # ends ease into the neighbouring rock silhouette over two source pixels.
    nearest=np.min(np.abs(columns[:,None]-x),axis=1)
    ease=np.clip(1-nearest/(2*SCALE+1),0,1)
    blended=np.rint(np.interp(columns,x,shift)*ease).astype(int)
    return old_edge+blended


def fit_faces(g, donor, previous, support):
    painted=np.array(donor)
    solid=painted[...,3]>=128
    old=previous[...,3]>=128
    source_range=np.flatnonzero(solid.any(axis=0))
    target_range=np.flatnonzero(old.any(axis=0))
    if not np.array_equal(source_range,np.arange(source_range[0],source_range[-1]+1)):
        raise ValueError(f"{g} has a gap across the painted shape")
    if not np.array_equal(target_range,np.arange(target_range[0],target_range[-1]+1)):
        raise ValueError(f"{g} needs a new assembly contour")
    s0,s1=int(source_range[0]),int(source_range[-1])
    t0,t1=int(target_range[0]),int(target_range[-1])
    painted_top,painted_bottom=profile(solid,"cap"),profile(solid,"foot")
    target_top=projected_edge(old,"cap",target_range,support.get("cap"))
    target_bottom=projected_edge(old,"foot",target_range,support.get("foot"))
    source_corner=front_corner(painted_bottom,s0,s1,g)
    target_corner=front_corner(profile(old,"foot"),t0,t1,g)
    donor_x=np.interp(target_range,[t0,target_corner,t1],[s0+1,source_corner,s1-1])
    donor_top=np.interp(donor_x,np.arange(painted.shape[1]),painted_top)
    donor_bottom=np.interp(donor_x,np.arange(painted.shape[1]),painted_bottom)
    y=np.arange(old.shape[0])[:,None]
    fraction=np.clip((y-target_top)/np.maximum(target_bottom-target_top,1),0,1)
    # Map the complete painted object between both supports rather than
    # moving a strip of output pixels around each sample column.
    pad=np.minimum(2.,(donor_bottom-donor_top)*.08)
    if g in ("03C2","03CA","03CE"):
        # Map the top of the terminal pier separately from its vertical shaft.
        # The two sides preserve the front corner on the same vertical axis.
        old_front_top=target_top+2*(min(target_corner-t0,t1-target_corner)-
            np.abs(target_range-target_corner)).clip(0)
        old_front_top=np.minimum(old_front_top,target_bottom)
        original_cap_depth=np.maximum(old_front_top-target_top,1)
        donor_cap_depth=np.maximum(2*(min(source_corner-s0,s1-source_corner)-
            np.abs(donor_x-source_corner)).clip(0),1)
        donor_front=np.minimum(donor_top+donor_cap_depth,donor_bottom-pad)
        cap_v=np.clip((y-target_top)/original_cap_depth,0,1)
        shaft_v=np.clip((y-old_front_top)/np.maximum(target_bottom-old_front_top,1),0,1)
        donor_y=np.where(y<=old_front_top,donor_top+pad+cap_v*(donor_cap_depth-pad),
                         donor_front+shaft_v*(donor_bottom-pad-donor_front))
    else:
        donor_y=donor_top+pad+fraction*(donor_bottom-donor_top-2*pad)
    donor_grid=np.broadcast_to(donor_x,donor_y.shape)
    local=sample_master(painted,donor_grid,donor_y)
    within=(y>=target_top)&(y<=target_bottom)
    if g=="03CE":
        # The thin pier has inset edge chips between its cap and footing.
        # Preserve that cut profile rather than filling the entire envelope.
        old_top=profile(old,"cap")[target_range]
        old_bottom=profile(old,"foot")[target_range]
        chipped=(y>=old_top)&(y<=old_bottom)&~old[:,target_range]
        within &= ~chipped
    local[~within]=0
    missing=within & (local[...,3]<128)
    missing_count=int(missing.sum())
    if missing_count:
        # Small bevel undercuts on the native painting can place an inverse
        # sample just outside the painted edge. Extend only that painted
        # object, and check the distance so a real hole cannot be patched.
        if missing_count>.075*within.sum():
            raise ValueError(f"{g} does not cover its solid mounting geometry")
        distance,labels=cv2.distanceTransformWithLabels(np.uint8(~solid),cv2.DIST_L2,5,
                                                        labelType=cv2.DIST_LABEL_PIXEL)
        source_y=np.clip(np.rint(donor_y[missing]).astype(int),0,solid.shape[0]-1)
        source_x=np.clip(np.rint(donor_grid[missing]).astype(int),0,solid.shape[1]-1)
        max_distance=float(distance[source_y,source_x].max())
        if max_distance>.12*(s1-s0):
            raise ValueError(f"{g} has a large gap {max_distance:.1f} pixels from the native wall")
        colors=np.zeros((int(labels.max())+1,3),dtype=np.uint8)
        colors[labels[solid]]=painted[solid,:3]
        local[missing,:3]=colors[labels[source_y,source_x]]
        local[missing,3]=255
    result=np.zeros_like(previous)
    result[:,target_range]=local
    return result,{
        "kind":"continuous sampling of two sides and measured matching cap and foot lines",
        "nativeFrontCornerX":source_corner,"sceneFrontCornerX4x":target_corner,
        "sceneSupport":"measured original line geometry at adjoining surfaces; prior generated mounting geometry elsewhere",
        "referenceAlphaUsed":False,
        "insetEdgeChipsRetained":g=="03CE",
        "measuredColumns4x":{side:len(rail) for side,rail in support.items()},
        "nativeEdgeExtensionSamples":missing_count,
    }


def fit_details(g,item,data,old):
    original=rgba(OUT/item["source"])
    original=np.repeat(np.repeat(original,SCALE,axis=0),SCALE,axis=1)
    have,ref=data[...,3]>=128,original[...,3]>=128
    previous=old[...,3]>=128
    assert np.count_nonzero(have ^ previous)<=.055*previous.sum(),g
    assert cv2.connectedComponents(np.uint8(have),connectivity=8)[0]==2,g
    hole_list=[r for r in openings(have) if r[-1]>=SCALE*SCALE]
    assert not hole_list,g
    return {
        "section":"terminal pier with separate top and two side faces"
            if g in ("03C2","03CA","03CE") else
            "L-corner with two connected wings" if g in ("03C7","03CB") else
            "main wall face and short end face",
        "openings":hole_list,
        "worldShapeIoU":round(float((have&ref).sum()/(have|ref).sum()),4),
        "internalBefore":audit(original,old,g,item["name"]),
        "internalAfter":audit(original,data,g,item["name"]),
    }


def build_entries():
    original=read(OUT/"items.json")
    supports=join_supports(original)
    prior=read(BEFORE/"manifest.json")["items"]
    staged={}
    problems={}
    for name,ids in GROUPS.items():
        path=OUT/f"boards/{name}.png"
        if not path.is_file():
            continue
        with Image.open(path) as raw:
            board=raw.convert("RGBA")
        for index,g in enumerate(ids):
            try:
                cell,rect,crop,native_crop=describe_cell(board,[2,2],index)
                old=rgba(BEFORE/f"{g}-albedo.png")
                data,fit=fit_faces(g,crop,old,supports.get(g,{}))
                details=fit_details(g,original[g],data,old)
                staged[g]=(path,rect,cell,crop,native_crop,data,fit,details)
                problems.pop(g,None)
            except (ValueError,AssertionError) as error:
                problems[g]=str(error)
    return staged,problems,original,prior


def make_board(staged, originals, output):
    draw_font=ImageFont.truetype(FONT,16)
    small=ImageFont.truetype(FONT,13)
    width,height=320,217
    graphics=[f"{g:04X}" for g in range(0x3c0,0x3cf)]
    canvas=Image.new("RGBA",(3*width,5*height+40),"#253036")
    draw=ImageDraw.Draw(canvas)
    draw.text((12,10),"Limestone faces and cut ends  ·  UO source, prior candidate, current candidate",
              font=draw_font,fill="#f2ece1")
    for idx,g in enumerate(graphics):
        x,y=(idx%3)*width,(idx//3)*height+38
        draw.text((x+9,y+7),g+("  material reference" if g=="03C6" else ""),font=draw_font,fill="#f2ece1")
        source=OUT/originals[g]["source"]
        prev=BEFORE/f"{g}-albedo.png"
        old=rgba(prev)
        new=staged[g][5] if g in staged else old
        w,h=originals[g]["size"]
        scale=min(92/w,162/h,3)
        size=round(w*scale),round(h*scale)
        versions=(rgba(source),old,new)
        for j,(pic,label) in enumerate(zip(versions,("Original","Before","Revised" if g in staged else "Retained"))):
            xj=x+j*106
            draw.text((xj+9,y+28),label,font=small,fill="#d1dcda")
            display=Image.fromarray(pic).resize(size,Image.Resampling.NEAREST if j==0 else Image.Resampling.LANCZOS)
            canvas.alpha_composite(display,(xj+(106-size[0])//2,y+46))
    canvas.save(output)


def write_candidate(g, result, entry, score):
    path,rect,cell,crop,native_crop,data,fit,details=result
    cell.save(OUT/entry["nativeCell"])
    crop.save(OUT/entry["masterCrop"])
    entry.update(
        masterSheet=path.relative_to(OUT).as_posix(),masterSize=list(Image.open(path).size),
        masterSha256=digest(path),masterCropSha256=digest(OUT/entry["masterCrop"]),
        referenceBoard=f"reference-boards/{path.stem.removesuffix('-fine')}.png",
        prompt=f"boards/{path.stem}-prompt.txt",status="visual-pass",
    )
    bounds=Image.fromarray(data).getbbox()
    source_bounds=entry["measurements"]["sourceBounds4x"]
    entry["measurements"].update(
        cellRect=rect,paintedRectInCell=native_crop,projectionFit=fit,
        paintedRgbCount=len(np.unique(np.array(crop)[np.array(crop)[...,3]>=128,:3],axis=0)),
        candidateEnclosedOpenings4x=details["openings"],worldShapeIoU=details["worldShapeIoU"],
        candidateBounds=list(bounds),
        heightDifferenceOriginalPx=abs((bounds[3]-bounds[1])-(source_bounds[3]-source_bounds[1]))/SCALE,
        widthDifferenceOriginalPx=abs((bounds[2]-bounds[0])-(source_bounds[2]-source_bounds[0]))/SCALE,
    )
    entry["stoneRevision"]=details
    entry["visualReview"]={
        "masterSha256":entry["masterSha256"],"cellRect":rect,
        "scores":{"identity":2,"viewAndProportion":2,"componentsAndOpenings":2,"paintedMaterial":2,"board":2},
        "componentOpeningMaterialObservation":score,"geometryEligible":True,
        "blocking":False,"blockingReasons":[],"comparison":"review/revision-3/stone.png",
    }
    for name,pixels in channels(data,"rough").items():
        out=OUT/entry["channels"][name]["file"]
        Image.fromarray(pixels).save(out)
        entry["channels"][name]["sha256"]=digest(out)
    write(OUT/f"sprites/{g}/meta.json",entry)


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--publish",action="store_true")
    args=parser.parse_args()
    staged,problems,originals,before=build_entries()
    for g,values in staged.items():
        print(g,values[-2]["nativeFrontCornerX"],values[-2]["sceneFrontCornerX4x"],
              [p.get("deltaDeg") for p in values[-1]["internalAfter"]["faces"]],flush=True)
    print("Unusable cells",problems,flush=True)
    make_board(staged,originals,REVISION/"stone-preview.png")
    if not args.publish:
        return
    decided=read(REVISION/"stone-visual-decisions.json")
    assert set(decided)<=set(staged)
    rows={}
    manifest=read(OUT/"manifest.json")
    scores=read(OUT/"review/scores.json")
    for g,result in staged.items():
        if g not in decided:
            continue
        entry=manifest["items"][g]
        write_candidate(g,result,entry,decided[g])
        scores[g]=entry["visualReview"]
        rows[g]={"status":"visual-pass","observation":decided[g],"measurements":result[-1]}
    rows.update({g:{"status":"retained","observation":v} for g,v in RETAINED.items()})
    for g,record in before.items():
        if 0x3c0<=int(g,16)<=0x3ce and g not in rows:
            rows[g]={"status":record["status"],"observation":problems.get(g,"The replacement was not selected.")}
    write(OUT/"manifest.json",manifest)
    write(OUT/"review/scores.json",scores)
    make_board({g:staged[g] for g in decided},originals,REVISION/"stone.png")
    write(REVISION/"stone-report.json",{
        "graphics":sorted(rows),"rows":rows,"comparison":"review/revision-3/stone.png",
        "revised":sorted(decided),
        "masters":[{"file":f"boards/{file}.png","prompt":f"boards/{file}-prompt.txt","graphics":list(graphics),
                    "reference":f"reference-boards/{file.removesuffix('-fine')}.png",
                    "selectedFor":[g for g in graphics if g in decided and staged[g][0].stem==file]}
                   for file,graphics in GROUPS.items()],
    })


if __name__=="__main__":
    main()
