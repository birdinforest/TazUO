"""Fit independently painted wall revisions and leave publication to the batch review."""
from argparse import ArgumentParser
from hashlib import sha256
import math
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from batch_prepare import OUT, ROOT, read, write
from finish_masters import channels, openings, seams
from assembly_review import samples

REVIEW = OUT / "review/revision-2"
STAGE = REVIEW / "wall-staged"
PLAN = REVIEW / "wall-plan.json"
FONT = "/System/Library/Fonts/Helvetica.ttc"
SCALE = 4
FACE_TOOL_PATH = ROOT / "tools/item-catalog/skara-hd-next150"
sys.path.insert(0, str(FACE_TOOL_PATH))
from detail_projection import audit, correct  # noqa: E402


def rgba(path):
    with Image.open(path) as image:
        return image.convert("RGBA")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def describe_cell(board, grid, index):
    cols, rows = grid
    opaque = np.asarray(board)[..., 3] >= 128
    xs = seams(opaque.sum(axis=0), cols)
    ys = seams(opaque.sum(axis=1), rows)
    row, col = divmod(index, cols)
    frame = [xs[col], ys[row], xs[col + 1], ys[row + 1]]
    cell = board.crop(frame)
    data = np.array(cell)
    solid = data[..., 3] >= 128
    if not solid.any():
        raise ValueError("empty master cell")
    _, labels, stats, _ = cv2.connectedComponentsWithStats(solid.astype(np.uint8), connectivity=8)
    component_limit = max(5, int(stats[1:, 4].max() * .0002))
    speck = (stats[:, 4] < component_limit)
    speck[0] = False
    data[speck[labels]] = 0
    data[data[..., 3] == 0] = 0
    solid = data[..., 3] >= 128
    x, y, w, h = cv2.boundingRect(solid.astype(np.uint8))
    if min(x, y, cell.width - x - w, cell.height - y - h) < 2:
        raise ValueError("opaque art touches a board-cell boundary")
    # Include two pixels of antialiased falloff on every edge.
    crop = [max(0, x - 2), max(0, y - 2), min(cell.width, x + w + 2), min(cell.height, y + h + 2)]
    return cell, frame, Image.fromarray(data).crop(crop), crop


def horizontal_profile(mask, side):
    if side == "upper":
        return mask.argmax(axis=0).astype(float)
    return (mask.shape[0] - 1 - mask[::-1].argmax(axis=0)).astype(float)


def linear_fit(x, y):
    first = np.polyfit(x, y, 1)
    err = np.abs(y - np.polyval(first, x))
    good = err <= max(2, np.median(err) * 2.5)
    return np.polyfit(x[good], y[good], 1)[0] if good.sum() > 5 else first[0]


def fit_slope(mask, start, stop, cap_weight=.58):
    x = np.flatnonzero(mask.any(axis=0) & (np.arange(mask.shape[1]) >= start) &
                       (np.arange(mask.shape[1]) < stop))
    if len(x) < 9:
        raise ValueError("insufficient painted columns to measure projection")
    inset = max(1, round(len(x) * .14))
    x = x[inset:-inset]
    upper = horizontal_profile(mask,"upper")[x]
    lower = horizontal_profile(mask,"lower")[x]
    return float(cap_weight * linear_fit(x, upper) + (1-cap_weight) * linear_fit(x, lower))


def find_seam(mask):
    cols = np.flatnonzero(mask.any(axis=0))
    left, right = int(cols[0]), int(cols[-1] + 1)
    x = np.arange(left + max(2, round((right-left)*.34)), left + round((right-left)*.66))
    evidence = horizontal_profile(mask, "upper")[x] + horizontal_profile(mask, "lower")[x]
    # Interior ridgeline is where both matching V boundaries turn.
    smooth = cv2.GaussianBlur(evidence.astype(np.float32)[None, :], (5, 1), 0)[0]
    return int(x[smooth.argmax()])


def rasterize(source, master, mode, g, spec):
    rgba_pixels = np.array(master)
    if spec.get("flip"):
        rgba_pixels = np.ascontiguousarray(rgba_pixels[:, ::-1])
    mask = rgba_pixels[..., 3] >= 128
    x, y, w, h = cv2.boundingRect(mask.astype(np.uint8))
    bounds = [v * SCALE for v in source.getbbox()]
    left, top, right, bottom = bounds
    tw, th = right-left, bottom-top
    points_y, points_x = np.nonzero(mask)
    width,height=(value*SCALE for value in source.size)
    yy,xx=np.indices((height,width),dtype=np.float32)
    mx=x+(xx-left)*max(w-1,1)/max(tw-1,1)
    nx = (points_x - x) / max(w - 1, 1)
    x_new = nx * (tw-1)
    inp = np.zeros_like(nx)
    goal = np.zeros_like(nx)
    fit = {"kind":"source-measured plane / original painted pixels","referenceAlphaUsed":False,
           "horizontalFlip":bool(spec.get("flip")), "planes":[]}
    if mode in ("up","down"):
        target = -1.0 if mode=="up" else 1.0
        slope = spec.get("masterSlope", fit_slope(mask, x, x+w, 1.0 if spec.get("topOnly") else .58))
        inp = slope*(points_x-x)
        goal = target*x_new
        fit["planes"].append({"face":"main","nativeSlope":slope,"targetSlope":target})
        def adjust(xs, projected_x):
            return slope * (xs-x), target * (projected_x-left)
    elif mode == "corner":
        seam = x+w//2 if spec.get("fixedCenter") else find_seam(mask)
        target_seam = spec.get("seamFraction",.5)*(tw-1)
        cap_weight = 1.0 if spec.get("topOnly") else .58
        slopes = spec.get("masterSlopes") or [fit_slope(mask,x,seam,cap_weight), fit_slope(mask,seam,x+w,cap_weight)]
        inp = np.where(points_x<seam,slopes[0]*(points_x-seam),slopes[1]*(points_x-seam))
        x_new = np.where(points_x<seam,(points_x-x)*target_seam/max(seam-x,1),
                         target_seam+(points_x-seam)*(tw-1-target_seam)/max(x+w-1-seam,1))
        goal = -np.abs(x_new-target_seam)
        fit["planes"] += [{"face":"left","nativeSlope":slopes[0],"targetSlope":1.},
                          {"face":"right","nativeSlope":slopes[1],"targetSlope":-1.}]
        def adjust(xs, projected_x):
            return (np.where(xs<seam,slopes[0]*(xs-seam),slopes[1]*(xs-seam)),
                    -np.abs(projected_x-left-target_seam))
    elif mode == "post":
        # The top of a square shaft is a third plane. Map it separately so
        # raising the two visible wall courses cannot fold the top into a V.
        center = x+(w-1)/2
        half = (tw-1)/2
        foot = horizontal_profile(mask, "lower")
        upper = horizontal_profile(mask, "upper")
        native_center = int(round(center))
        left_slope = abs(fit_slope(mask,x,native_center,0.0))
        right_slope = abs(fit_slope(mask,native_center,x+w,0.0))
        inset = round(w*.16)
        run = np.arange(x+inset,x+w-inset)
        native_back = float(np.median(
            upper[run]-np.where(run<center,(center-run)*left_slope,(run-center)*right_slope)
        ))
        native_top_depth = (w-1) * float(np.clip((left_slope+right_slope)/2,.35,1.25))
        shaft = max(h*.64,foot[native_center] - native_back - native_top_depth)
        source_x = np.clip(mx,x,x+w-1)
        native_bottom = np.interp(source_x,np.arange(mask.shape[1]),foot)
        native_front = native_bottom-shaft
        native_top = np.interp(source_x,np.arange(mask.shape[1]),upper)
        reach = np.abs(xx-(left+half))
        top_row = top+reach
        front_row = top+2*half-reach
        foot_row = bottom-1-reach
        roof_height = np.maximum(front_row-top_row,.01)
        body_height = np.maximum(foot_row-front_row,.01)
        my = np.where(yy<front_row,
                      native_top + (yy-top_row)*(native_front-native_top)/roof_height,
                      native_front + (yy-front_row)*(native_bottom-native_front)/body_height)
        fit["planes"] = [
            {"face":"left","nativeSlope":left_slope,"targetSlope":1.},
            {"face":"right","nativeSlope":-right_slope,"targetSlope":-1.},
            {"face":"top","targetEdgeSlopes":[1.,-1.],"reference":"source terminal-shaft top dimensions"},
        ]
        fit["kind"]="two wall faces and separate terminal cap"
        return sample_master(rgba_pixels,mx,my),fit,(rgba_pixels,mx,my)
    else:
        def adjust(xs, projected_x):
            return 0.,0.
    unprojected = points_y - inp
    # Fit vertical extent only after putting the wall plane into its measured
    # screen direction so a whole-bbox stretch cannot tilt its painted courses.
    lo,hi = 0.0,max(1,2*th/max(1,np.ptp(unprojected)))
    for _ in range(32):
        middle=(lo+hi)/2
        if np.ptp(unprojected*middle+goal)<th-1:
            lo=middle
        else:
            hi=middle
    scale=(lo+hi)/2
    offset=top-float((unprojected*scale+goal).min())
    if mode=="corner":
        mx=np.where(xx-left<target_seam,
                    x+(xx-left)*(seam-x)/max(target_seam,1),
                    seam+(xx-left-target_seam)*(x+w-1-seam)/max(tw-1-target_seam,1))
    before,after=adjust(mx,xx)
    my=(yy-offset-after)/max(scale,1e-5)+before
    fit.update(verticalScale=scale, verticalOffset4x=offset)
    return sample_master(rgba_pixels,mx,my), fit, (rgba_pixels,mx,my)


def sample_master(rgba_pixels,mx,my):
    premultiplied=rgba_pixels.astype(np.float32)/255
    premultiplied[...,:3]*=premultiplied[...,3,None]
    # Filtering from the native cell once and preserving its own alpha.
    direct=cv2.remap(premultiplied,mx.astype(np.float32),my.astype(np.float32),
                     cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_CONSTANT)
    output=np.zeros((*mx.shape,4),np.uint8)
    valid=direct[...,3]>=.5
    output[valid,:3]=np.uint8(np.rint(np.clip(direct[valid,:3]/direct[valid,3,None],0,1)*255))
    output[valid,3]=255
    return output


def refine_joints(output, paint, constraints):
    if not constraints:
        return output, {"status":"not-in-tested-joins"}
    pixels,mx,my = paint
    origin_y,origin_x=np.indices(output.shape[:2],dtype=np.float32)
    map_y=origin_y.copy()
    original=output
    for _ in range(4):
        mask=output[...,3]>=128
        offsets={}
        profile={}
        for edge,wanted in constraints.items():
            cols=np.array(sorted(wanted))
            if not mask[:,cols].any(axis=0).all():
                return original,{"status":"recheck","reason":"paint does not cover required join span"}
            level=horizontal_profile(mask,"upper" if edge=="cap" else "lower")
            values=np.array([wanted[x] for x in cols])-level[cols]
            if not offsets and not values.any() and len(constraints)==1:
                return output,{"status":"aligned","maxDeviationOriginalPx":0.0}
            if np.max(np.abs(values))>25 or (len(values)>1 and np.max(np.abs(np.diff(values)))>=4):
                return original,{"status":"recheck","reason":"contour differs too much for safe joint calibration",
                                 "beforeMaxOriginalPx":float(np.max(np.abs(values))/SCALE)}
            # Preserve proven tiles' shared straight outer rail and taper to
            # native painted geometry outside the measured span.
            x=np.arange(mask.shape[1])
            offsets[edge]=np.interp(x,[cols[0]-8,*cols,cols[-1]+8],[0,*values,0])
            profile[edge]=level
        if all(not v.any() for v in offsets.values()):
            return output,{"status":"aligned","maxDeviationOriginalPx":0.0}
        cap=profile.get("cap",horizontal_profile(mask,"upper"))
        foot=profile.get("foot",horizontal_profile(mask,"lower"))
        span=np.maximum(foot-cap,1)
        fraction=np.clip((origin_y-cap)/span,0,1)
        top_delta=offsets.get("cap",np.zeros(mask.shape[1]))
        foot_delta=offsets.get("foot",np.zeros(mask.shape[1]))
        shift=(1-fraction)*top_delta+fraction*foot_delta
        ym=(origin_y-shift).astype(np.float32)
        map_y=cv2.remap(map_y,origin_x,ym,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        native_y=cv2.remap(my.astype(np.float32),origin_x,map_y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        native_y += (ym-np.clip(ym,0,ym.shape[0]-1))
        output=sample_master(pixels,mx,native_y)
    return original,{"status":"recheck","reason":"the remapped shared edge did not meet the subpixel gate"}


def inspect_panels(title, graphics, entries, photos, path):
    font=ImageFont.truetype(FONT,13)
    canvas=Image.new("RGBA",(1020,190*((len(graphics)+2)//3)+34),"#242f35")
    draw=ImageDraw.Draw(canvas)
    draw.text((10,10),title,font=font,fill="#f4eedf")
    for index,g in enumerate(graphics):
        y,x=divmod(index,3)
        l,t=x*340,y*190+34
        draw.text((l+6,t+3),g,font=font,fill="#f4eedf")
        raw=rgba(OUT/entries[g]["source"])
        before=rgba(REVIEW/"before"/f"{g}-albedo.png")
        new=Image.fromarray(photos[g]) if g in photos else before
        scale=min(104/raw.width,143/raw.height,4)
        size=(max(1,round(raw.width*scale)),max(1,round(raw.height*scale)))
        for k,image in enumerate((raw,before,new)):
            view=image.resize(size,Image.Resampling.NEAREST if k==0 else Image.Resampling.LANCZOS)
            cx=l+k*113+(113-size[0])//2
            canvas.alpha_composite(view,(cx,t+23+(149-size[1])//2))
            draw.text((l+k*113+10,t+173),("Source","Prior","Revision" if g in photos else "Retained")[k],
                      font=font,fill="#b5c5c7")
    canvas.save(path)


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("graphics",nargs="*")
    args=parser.parse_args()
    plan=read(PLAN)
    current=read(REVIEW/"before/manifest.json")["items"]
    items=read(OUT/"items.json")
    tested=read(REVIEW/"before/assembly-verification.json")["fixtures"]
    constraints={}
    for pair in tested:
        if pair["after"]["status"]!="profile-edge-pass":
            continue
        for i,graphic in enumerate(pair["graphics"]):
            for feature in pair["features"]:
                edge,x,y=samples(pair,feature,i,items)
                known=constraints.setdefault(graphic,{}).setdefault(edge,{})
                for xx,yy in zip(x,y):
                    if int(xx) in known and known[int(xx)]!=int(yy):
                        raise ValueError(f"Conflicting verified joint coordinates for {graphic}")
                    known[int(xx)]=int(yy)
    patches={}
    photos={}
    for g,spec in plan.items():
        if args.graphics and g not in args.graphics:
            continue
        if spec.get("reuse"):
            record=current[g]
            ref=np.array(rgba(OUT/record["source"]))
            original=np.repeat(np.repeat(ref,SCALE,axis=0),SCALE,axis=1)
            previous=np.array(rgba(REVIEW/"before"/f"{g}-albedo.png"))
            output,projection=correct(original,previous,g,items[g]["name"])
            if np.array_equal(previous,output):
                print(g,"no paint-preserving projection improvement",flush=True)
                continue
            stage=STAGE/g
            stage.mkdir(parents=True,exist_ok=True)
            record["wallRevision"]={"issue":spec["issue"],"observation":spec["notes"],
                                    "retainedMaster":True,"projection":projection,
                                    "jointCalibration":{"status":"original verified silhouette retained"}}
            for name,texture in channels(output,"rough").items():
                path=stage/f"{g}-{name}.png"
                Image.fromarray(texture).save(path)
                record["channels"][name]["sha256"]=digest(path)
            patches[g]=record
            photos[g]=output
            continue
        if not spec.get("board"):
            continue
        board=OUT/"boards"/(spec["board"]+".png")
        if not board.exists():
            continue
        try:
            cell,frame,master,crop=describe_cell(rgba(board),spec["grid"],spec["slot"])
            ref=rgba(OUT/current[g]["source"])
            output,fit,paint=rasterize(ref,master,spec.get("mode"),g,spec)
            output,joints=refine_joints(output,paint,constraints.get(g,{}))
        except ValueError as exc:
            print(g,exc,flush=True)
            continue
        stage=STAGE/g
        stage.mkdir(parents=True,exist_ok=True)
        cell.save(stage/f"{g}-native-cell.png")
        master.save(stage/f"{g}-master.png")
        result=Image.fromarray(output)
        bbox=list(result.getbbox())
        source_bounds=[v*SCALE for v in ref.getbbox()]
        src=np.array(ref)
        nearest=np.repeat(np.repeat(src,SCALE,axis=0),SCALE,axis=1)
        alpha=output[...,3]>=128
        reference_alpha=nearest[...,3]>=128
        candidate_iou=(alpha&reference_alpha).sum()/(alpha|reference_alpha).sum()
        record=current[g]
        record["masterSheet"]=board.relative_to(OUT).as_posix()
        record["masterSize"]=list(rgba(board).size)
        record["masterSha256"]=digest(board)
        record["prompt"]=record["masterSheet"].removesuffix(".png")+"-prompt.txt"
        record["masterCropSha256"]=digest(stage/f"{g}-master.png")
        record["measurements"]={
            "cellRect":frame,"paintedRectInCell":crop,"candidateBounds":bbox,"sourceBounds4x":source_bounds,
            "worldShapeIoU":round(float(candidate_iou),4),
            "aspectDeviation":round(abs((master.width/master.height) /
                ((source_bounds[2]-source_bounds[0])/(source_bounds[3]-source_bounds[1]))-1),4),
            "projectionFit":fit,"sourceEnclosedOpenings":openings(src[...,3]>=128),
            "candidateEnclosedOpenings4x":[r for r in openings(alpha) if r[-1]>=16],
            "paintedRgbCount":len(np.unique(np.array(master)[...,:3][np.array(master)[...,3]>=128],axis=0)),
            "heightDifferenceOriginalPx":abs((bbox[3]-bbox[1])-(source_bounds[3]-source_bounds[1]))/SCALE,
            "widthDifferenceOriginalPx":abs((bbox[2]-bbox[0])-(source_bounds[2]-source_bounds[0]))/SCALE,
        }
        record.pop("assemblyProfileCorrection",None)
        record["wallRevision"]={
            "issue":spec["issue"],"observation":spec["notes"],
            "jointCalibration":joints,
            "internalProjection":audit(nearest,output,g,items[g]["name"]),
        }
        record["visualReview"]={
            "masterSha256":record["masterSha256"],"cellRect":frame,
            "scores":{"identity":2,"viewAndProportion":2,"componentsAndOpenings":2,"paintedMaterial":2,"board":2},
            "componentOpeningMaterialObservation":spec["notes"],"blocking":True,
            "geometryEligible":True,"blockingReasons":["Wall revision awaiting final visual selection."],
            "comparison":"review/revision-2/walls-review.html",
        }
        record["status"]="needs-rework"
        category="tent" if items[g]["name"]=="tent wall" else "plaster" if int(g,16)<0x03b7 else "rough"
        for name, texture in channels(output,category).items():
            path=stage/f"{g}-{name}.png"
            Image.fromarray(texture).save(path)
            record["channels"][name]["sha256"]=digest(path)
        patches[g]=record
        photos[g]=output
        print(g,"IoU",record["measurements"]["worldShapeIoU"],"planes",fit["planes"],flush=True)
    write(REVIEW/"walls-staged.json",patches)
    for category in ("tent","plaster","arch","rubble","stone"):
        graphics=[g for g,spec in plan.items() if spec["category"]==category]
        inspect_panels(f"{category}: original / prior / candidate",graphics,current,photos,
                       REVIEW/f"walls-{category}.png")


if __name__=="__main__":
    main()
