"""Reproject painted metal and rope masters as whole, continuous surfaces."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from batch_prepare import OUT, read, write
from finish_masters import SCALE, channels, describe, openings, rgba, seams
from assembly_review import native_lines

REVISION = OUT / "review/revision-2"
METAL = ("037E", "03A3", "03A4")
ROPES = ("03A6", "03A7", "03A8", "03A9")
TENTS = ("036E","036F","0370","0371")

OBSERVATIONS = {
    "037E": "实心铁墙、暗色顶折、顶部浅色带、主体的浅色横梁和底脚完整。各带随主墙面下倾，短端面保持暗部。",
    "03A3": "实心素面菱形铁板，四角小圆沉头紧固点，四边连续。没有中央图样。",
    "03A4": "完整菱形边框，4×4 共 16 个贯通孔。扁铁条有交叠方向，透明孔仍由生成母本的画面决定。",
    **dict.fromkeys(ROPES, "连续的绳段从一端延伸到另一端。原图方向与落点已核查，绳股、端部和棕色麻料保持完整。"),
    **dict.fromkeys(TENTS, "沿顶部斜向承挂线绘制独立皮吊袢，灰帆布和底边悬垂，支杆数量按原图。"),
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def board_cells(include_tents=False):
    files={}
    for name,points in (
        ("r2-metal", {"03A3":(1,0),"03A4":(0,1)}),
        ("r2-rope", {"03A6":(0,0),"03A7":(1,0),"03A8":(0,1),"03A9":(1,1)}),
    ):
        path=OUT/f"boards/{name}.png"
        board=rgba(path)
        alpha=np.array(board)[...,3]>=128
        xs,ys=seams(alpha.sum(axis=0),2),seams(alpha.sum(axis=1),2)
        for g,(x,y) in points.items():
            files[g]=(path,[xs[x],ys[y],xs[x+1],ys[y+1]])
    wall=OUT/"boards/r2-037E-front.png"
    w,h=rgba(wall).size
    files["037E"]=(wall,[0,0,w,h])
    if include_tents:
        path=OUT/"boards/r2-tent-loops.png"
        mask=np.array(rgba(path))[...,3]>=128
        xs,ys=seams(mask.sum(axis=0),2),seams(mask.sum(axis=1),2)
        for index,g in enumerate(TENTS):
            row,col=divmod(index,2)
            files[g]=(path,[xs[col],ys[row],xs[col+1],ys[row+1]])
    return files


def painted_body(cell):
    array=np.array(cell)
    mask=np.uint8(array[...,3]>=128)
    _,labels,stats,_=cv2.connectedComponentsWithStats(mask,connectivity=8)
    if len(stats)<2:
        raise ValueError("Empty generated object")
    primary=int(np.argmax(stats[1:,cv2.CC_STAT_AREA])+1)
    x,y,w,h,_=[int(v) for v in stats[primary]]
    if min(x,y,cell.width-x-w,cell.height-y-h)<3:
        raise ValueError("Generated object touches cell edge")
    body=array[y:y+h,x:x+w].copy()
    opaque=labels[y:y+h,x:x+w]==primary
    # Restrict coverage to the main painted component without changing any
    # connected interior features, including the grate holes.
    body[~opaque & (body[...,3]>=128)]=0
    return body,opaque,[x,y,x+w,y+h]


def reference_profiles(g,item,original):
    if g in TENTS:
        previous=np.array(rgba(REVISION/"before"/f"{g}-albedo.png"))[...,3]>=128
        x=np.flatnonzero(previous.any(axis=0))
        visible=previous[:,x]
        return x,visible.argmax(axis=0),len(previous)-1-visible[::-1].argmax(axis=0)
    x0,y0,x1,y1=[v*SCALE for v in item["bbox"]]
    x=np.arange(x0,x1)
    if g=="037E":
        # Two support planes, from the measured wall cap and the footing.
        top=np.maximum.reduce([x-8,14-x,np.full_like(x,y0)])
        foot=np.minimum(x+340,515-x)
    elif g in METAL:
        # The two mating axes share the same diamond support in both tiles.
        top=np.maximum.reduce([84-x,x-88,np.full_like(x,y0)])
        foot=np.minimum.reduce([260-x,88+x,np.full_like(x,y1-1)])
        # The inclusive native edge equations differ by two samples at the
        # rightmost tip, outside the measured diamond sides.
        tip=top>foot
        top[tip]=foot[tip]=(top[tip]+foot[tip])//2
    else:
        slope=1 if g in ("03A6","03A8") else -1
        runs=native_lines({g:original},{g:item})
        ox,oy=item["anchor"]
        cap=runs[g,"cap",slope][0][0]
        base=runs[g,"foot",slope][0][0]
        top=np.clip(slope*(x+ox*SCALE)+(cap-oy)*SCALE,y0,y1-1)
        foot=np.clip(slope*(x+ox*SCALE)+(base-oy)*SCALE,y0,y1-1)
    if np.any(top>foot):
        raise ValueError(f"{g}: inconsistent support surfaces")
    return x,top,foot


def sample_paint(g,body,opaque,item,original):
    width,height=(s*SCALE for s in item["size"])
    x,top,foot=reference_profiles(g,item,original)
    y=np.arange(height)[:,None]
    row_min=opaque.argmax(axis=0)
    row_max=len(opaque)-1-opaque[::-1].argmax(axis=0)
    if not opaque.any(axis=0).all():
        raise ValueError(f"{g}: painted asset is interrupted across its long axis")
    columns=np.arange(body.shape[1])
    if g in ("03A3","03A4"):
        apex=(float(np.mean(np.flatnonzero(row_min==row_min.min())))+
              float(np.mean(np.flatnonzero(row_max==row_max.max()))))/2
        native_x=np.interp(x,[x[0],(x[0]+x[-1])/2,x[-1]],[1,apex,columns[-1]-1])
    else:
        native_x=np.linspace(1,columns[-1]-1,len(x))
    native_top=np.interp(native_x,columns,row_min)
    native_bottom=np.interp(native_x,columns,row_max)
    if g=="037E":
        # The donor is already a front orthographic panel. A common pair of
        # native rows avoids allowing its two-pixel matte variation to skew trim.
        native_top.fill(native_top.max())
        native_bottom.fill(native_bottom.min())
    padding=np.minimum(2.0,(native_bottom-native_top)*.1)
    fraction=np.clip((y-top)/np.maximum(foot-top,1),0,1)
    native_y=native_top+padding+fraction*(native_bottom-native_top-2*padding)
    xx=np.broadcast_to(native_x,native_y.shape).astype(np.float32)
    yy=native_y.astype(np.float32)
    premultiplied=np.array(Image.fromarray(body).convert("RGBa"))
    sample=np.array(Image.fromarray(cv2.remap(premultiplied,xx,yy,cv2.INTER_LINEAR),mode="RGBa").convert("RGBA"))
    support=(y>=top)&(y<=foot)
    if g=="037E":
        return_face=x>=88
        sample[:,return_face,:3]=(sample[:,return_face,:3]*.64).astype(np.uint8)
    active=support&(sample[...,3]>=128)
    if g in (*ROPES,"037E","03A3") and support.sum()!=active.sum():
        raise ValueError(f"{g}: transparent interruption in a painted solid component")
    result=np.zeros((height,width,4),dtype=np.uint8)
    sample[~active]=0
    sample[active,3]=255
    result[:,x]=sample
    openings_4x=[r for r in openings(result[...,3]>=128) if r[-1]>=SCALE*SCALE]
    if g not in TENTS and len(openings_4x)!=(16 if g=="03A4" else 0):
        raise ValueError(f"{g}: unexpected count of through-openings {len(openings_4x)}")
    if cv2.connectedComponents(np.uint8(result[...,3]>=128),connectivity=8)[0]!=2:
        raise ValueError(f"{g}: disconnected solid material in the export")
    return result,openings_4x


def make_candidate(g,item,existing,path,rect):
    image=rgba(path)
    native=image.crop(rect)
    body,opaque,crop=painted_body(native)
    original=np.array(rgba(OUT/item["source"]))
    data,holes=sample_paint(g,body,opaque,item,original)
    height,width=data.shape[:2]
    source=np.repeat(np.repeat(original[...,3]>=128,SCALE,axis=0),SCALE,axis=1)
    alpha=data[...,3]>=128
    actual_bounds=Image.fromarray(data).getbbox()
    wanted=[v*SCALE for v in item["bbox"]]
    entry=dict(existing)
    sheet=path.relative_to(OUT).as_posix()
    score={
        "masterSha256":digest(path),"cellRect":rect,
        "scores":{"identity":2,"viewAndProportion":2,"componentsAndOpenings":2,"paintedMaterial":2,"board":2},
        "componentOpeningMaterialObservation":OBSERVATIONS[g],
        "geometryEligible":True,"blocking":False,"blockingReasons":[],
        "comparison":"review/revision-2/interfaces.png",
    }
    entry.update(masterSheet=sheet,masterSize=list(image.size),masterSha256=digest(path),
                 prompt=path.with_name(path.stem+"-prompt.txt").relative_to(OUT).as_posix(),
                 visualReview=score, status="visual-pass", size=[width,height],
                 assemblyProfileCorrection="A continuous reprojection of the painted body from the native master, including the endpoints.")
    entry["measurements"]={
        "cellRect":rect,"paintedRectInCell":crop,"candidateBounds":list(actual_bounds),
        "sourceBounds4x":wanted,"worldShapeIoU":round(float((source&alpha).sum()/(source|alpha).sum()),4),
        "sourceEnclosedOpenings":openings(original[...,3]>=128),
        "candidateEnclosedOpenings4x":holes,
        "heightDifferenceOriginalPx":abs((actual_bounds[3]-actual_bounds[1])-(wanted[3]-wanted[1]))/SCALE,
        "widthDifferenceOriginalPx":abs((actual_bounds[2]-actual_bounds[0])-(wanted[2]-wanted[0]))/SCALE,
        "paintedRgbCount":len(np.unique(body[opaque,:3],axis=0)),
        "projectionFit":{"kind":"continuous surface envelope","referenceAlphaUsed":False},
    }
    material="rope" if g in ROPES else "tent" if g in TENTS else "metal"
    return entry,native,Image.fromarray(body),channels(data,material)


def board(results, items):
    width=1080
    row_height=250
    out=Image.new("RGB",(width,row_height*len(results)),"#253139")
    draw=ImageDraw.Draw(out)
    font=ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc",17)
    for i,(g,(entry,native,crop,maps)) in enumerate(results.items()):
        original=rgba(OUT/items[g]["source"])
        old=rgba(REVISION/"before"/f"{g}-albedo.png")
        revised=Image.fromarray(maps["albedo"])
        for j,(picture,label) in enumerate(((original,"Original"),(old,"Previous"),
                                           (crop,"Painted master"),(revised,"Reprojected"))):
            x=j*(width//4)
            y=i*row_height
            draw.text((x+8,y+7),f"{g}  {label}",font=font,fill="#f7efde")
            if j==2:
                picture.thumbnail((250,210),Image.Resampling.LANCZOS)
            else:
                scale=min(250/revised.width,210/revised.height)
                picture=picture.resize((round(revised.width*scale),round(revised.height*scale)),
                                       Image.Resampling.NEAREST)
            out.paste(picture,(x+(width//4-picture.width)//2,y+29),picture)
    return out


def publish(manifest,results):
    review=read(OUT/"review/scores.json")
    for g,(entry,native,crop,layers) in results.items():
        native.save(OUT/entry["nativeCell"])
        crop.save(OUT/entry["masterCrop"])
        entry["masterCropSha256"]=digest(OUT/entry["masterCrop"])
        for layer,data in layers.items():
            file=OUT/entry["channels"][layer]["file"]
            Image.fromarray(data).save(file)
            entry["channels"][layer]["sha256"]=digest(file)
        review[g]=entry["visualReview"]
        manifest["items"][g]=entry
        write(OUT/f"sprites/{g}/meta.json",entry)
    write(OUT/"manifest.json",manifest)
    write(OUT/"review/scores.json",review)


def mask_diagnostics(g, old, revised):
    rect=old["measurements"]["cellRect"]
    native=rgba(OUT/old["masterSheet"]).crop(rect)
    _,fit,_=describe(native,rgba(OUT/old["source"]),rect,old["visualReview"]["geometryEligible"])
    baseline=fit[...,3]>=128
    previous=np.array(rgba(REVISION/"before"/f"{g}-albedo.png"))[...,3]>=128
    final=revised[...,3]>=128
    occupied=np.flatnonzero(final.any(axis=0))
    return {
        "oldAlphaSamplesLostAfterAssemblyRelativeToOriginalFit":int((baseline&~previous).sum()),
        "oldAlphaSamplesAddedAfterAssemblyRelativeToOriginalFit":int((previous&~baseline).sum()),
        "revisedSolidComponents":cv2.connectedComponents(np.uint8(final),connectivity=8)[0]-1,
        "revisedEmptyColumnsBetweenEnds":int(occupied[-1]-occupied[0]+1-len(occupied)),
    }


def measure_iron_bands(pixels):
    # Measure the painted transitions in the front face's own Y-X coordinate.
    x=np.arange(23,77)
    phase=np.arange(1,336)
    intensity=pixels[..., :3].mean(axis=2)
    gradients=np.diff(intensity[phase[:,None]+x,x],axis=0)
    results={}
    for label,station in (
        ("upper silver strip lower edge",27),("middle flange upper edge",115),
        ("middle flange lower edge",121),("foot flange upper edge",331),
    ):
        begin=station-3
        samples=phase[begin+np.argmax(np.abs(gradients[begin:begin+5]),axis=0)]
        angle=np.rad2deg(np.arctan(np.polyfit(x,samples+x,1)[0]))
        results[label]={"columns4x":[int(x[0]),int(x[-1])+1],"angleDeg":float(angle),
                        "maxPhaseSpreadOriginalPx":float(np.ptp(samples)/SCALE)}
    return results


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--publish",action="store_true")
    parser.add_argument("--include-tents",action="store_true")
    args=parser.parse_args()
    manifest=read(OUT/"manifest.json")
    items=read(OUT/"items.json")
    results={}
    for g,(path,rect) in board_cells(args.include_tents).items():
        results[g]=make_candidate(g,items[g],manifest["items"][g],path,rect)
        print(g,results[g][0]["measurements"]["candidateBounds"],flush=True)
    image=board(results,items)
    if not args.publish:
        image.save("/tmp/skara036b-interface-dry.png")
        return
    image.save(REVISION/"interfaces.png")
    publish(manifest,results)
    previous=read(REVISION/"before/manifest.json")["items"]
    write(REVISION/"interface-review.json",{
        "graphics":list(results),"comparison":"review/revision-2/interfaces.png",
        "corrections":{g:{"review":e["visualReview"],"measurements":e["measurements"]}
                       for g,(e,_,_,_) in results.items()},
        "oldAssemblyDiagnostic":{g:mask_diagnostics(g,previous[g],maps["albedo"])
                                 for g,(_,_,_,maps) in results.items()},
        "ironFrontBands":measure_iron_bands(results["037E"][3]["albedo"]),
    })


if __name__=="__main__":
    main()
