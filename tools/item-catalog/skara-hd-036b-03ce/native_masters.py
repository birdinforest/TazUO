"""Draw projection guides and check untouched ImageGen mother cells at 4×."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from html import escape
from shutil import copy2

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import assembly_review as assembly
import audit_r3_joins as audit
from batch_prepare import OUT, ROOT, read, write
from finish_masters import SCALE, channels
from rebuild_r4 import CATEGORIES, GROUPS
from review_walls_r3 import arch_crown, cell_art
from test_native_projection import export, join_test, measures

WORK = OUT / "review/native-masters"
FONT = "/System/Library/Fonts/Helvetica.ttc"
ALTERNATE_GROUPS = {
    "native-038a":["038A"],
    "native-arches-retry":GROUPS["r4-arches"].split(),
    "native-geometry-retry":["038A","038D","0399"],
    "native-aged-corners":["0383","038A","038D","0392"],
    "native-aged-retry":["0383","038A","03CC"],
    "native-aged-stone":["03CC"],
    "native-aged-0380-cap":["0380"],
}
CORNERS = {"037F","0383","038A","038D","0392","0397","03A0"}
POST = {"037F","0380","0381","0383","0384","0385","038A","038B","038C","03A0"}
BRACES_UP = {"037F","0380","0385","0386","0389"}
BRACES_DOWN = {"0381","0383","0384","0387","0388"}
STONE = "03CC"


def walls(variant,source,mode):
    """Build a diagram from structural dimensions, independently of sprite pixels."""
    left,top,right,bottom=source.getbbox()
    x,y=np.meshgrid(np.arange(source.width*10)/10,np.arange(source.height*10)/10)
    corner=variant in CORNERS
    two_sides=corner or mode=="down"
    east=(x<22) if two_sides else np.zeros_like(x,dtype=bool)
    cap=np.where(east,np.maximum(x-4,7-x),np.maximum(39-x,x-37))
    foot=np.minimum(x+84,127-x)
    if variant in {"0397","0398","0399","039A","039B","03A0"}:
        cap,foot=arch_crown(x,variant)
        if variant=="0399":
            foot=np.where(x<8,52-x,foot)
    elif variant==STONE:
        cap=np.maximum(6-x,x-5)
        foot=np.minimum(x+85,128-x)
    else:
        cap=np.where(x<right,np.maximum(cap,top),cap)
        if mode=="down":
            cap=np.maximum(x-4,7-x)
    shape=(x>=left)&(x<right)&(y>=np.maximum(top,cap))&(y<np.minimum(bottom,foot)+.2)
    ceiling=y-cap
    floor=foot-y
    wood=np.full(shape.shape+(4,),[0,0,0,0],np.uint8)
    if variant==STONE:
        colors=[(shape,[157,143,113,255]),(shape&(x>=22),[111,101,81,255]),
                (shape&(ceiling<7),[210,194,156,255])]
    else:
        short=(x>=22) if mode=="down" else (x<22)
        if corner:
            short=np.zeros_like(shape)
        colors=[(shape&(x<22),[214,201,176,255]),(shape&(x>=22),[181,167,144,255])]
        if not corner:
            colors.append((shape&short,[136,124,111,255]))
        if variant in POST:
            if corner:
                post=(abs(x-22)<2.6)
            elif mode=="down":
                post=(x>=18)
            else:
                post=(x<=26)
            colors.append((shape&post,[125,84,53,255]))
            colors.append((shape&post&short,[72,48,34,255]))
        if variant in BRACES_UP|BRACES_DOWN:
            rise=variant in BRACES_UP
            inside=(x>=left+2)&(x<right-3)
            if corner:
                horizontal=np.where(x<22,x,44-x)
                inside=(horizontal>=2)&(horizontal<21)
            else:
                horizontal=(x-left) if mode=="down" else (right-x)
                rise=rise if mode=="down" else not rise
            axis=75-3.5*(horizontal-3) if rise else 24+3.3*(horizontal-3)
            if corner:
                axis+=np.where(x<22,horizontal*.85,horizontal*.85)
            colors.append((shape&inside&(abs(y-axis)<5),[130,87,57,255]))
        colors.append((shape&(foot>75)&(floor<8)&(ceiling>24),[87,53,34,255]))
        if corner:
            # The two top planes meet at the real center. Each fascia has
            # its own straight guide, independent of the outline at its end.
            front=np.minimum(x,44-x)+6
            fascia=shape&(y>=front)&(y<front+9)
            top_face=shape&(y<front)
            colors.extend([(top_face&(x<22),[168,140,106,255]),
                           (top_face&(x>=22),[137,111,86,255]),
                           (fascia&(x<22),[117,86,65,255]),
                           (fascia&(x>=22),[91,70,54,255])])
        elif mode in ("down","up"):
            # The rear corner is part of the top outline only. Facade and
            # return meet at the forward corner regardless of orientation.
            local_x=x if mode=="down" else 44-x
            front=local_x+6
            end=50-local_x
            colors.extend([
                (shape&(((local_x<22)&(y<front))|((local_x>=22)&(y<end))),[169,138,102,255]),
                (shape&(local_x<22)&(y>=front)&(y<front+9),[103,73,50,255]),
                (shape&(local_x>=22)&(y>=end)&(y<end+9),[72,52,39,255]),
            ])
        else:
            colors.extend([(shape&(ceiling<15),[104,64,41,255]),(shape&(ceiling<5),[173,124,79,255])])
    for paint,color in colors:
        wood[paint]=color
    return Image.fromarray(wood)


def guide_board(graphics,items,plan,canvas,grid=None):
    cols,rows=grid or ((1,1) if len(graphics)==1 else (3,2))
    piece_width,piece_height=canvas[0]//cols,canvas[1]//rows
    board=Image.new("RGBA",canvas)
    for index,g in enumerate(graphics):
        with Image.open(OUT/items[g]["source"]) as original:
            shape=walls(g,original.convert("RGBA"),plan.get(g,{}).get("mode"))
        shape=shape.crop(shape.getbbox())
        factor=min(.8*piece_width/shape.width,.83*piece_height/shape.height)
        shape=shape.resize((round(shape.width*factor),round(shape.height*factor)),Image.Resampling.NEAREST)
        y,x=divmod(index,cols)
        board.alpha_composite(shape,(x*piece_width+(piece_width-shape.width)//2,
                                     y*piece_height+(piece_height-shape.height)//2))
    return board


def make_guides(items):
    plan=read(OUT/"review/revision-3/plaster-rubble-plan.json")
    WORK.mkdir(parents=True,exist_ok=True)
    groups={}
    for old,text in GROUPS.items():
        name=old.replace("r4-","native-")
        graphics=text.split()
        path=WORK/f"{name}-guide.png"
        guide_board(graphics,items,plan,(1536,1536) if len(graphics)>1 else (768,1536)).save(path)
        groups[name]=graphics
    write(WORK/"groups.json",groups)


def check_entry(g,candidate,source,item):
    metric=measures(source,candidate,item,graphic=g)
    m=metric["bboxDeltaOriginalPx"]
    checks=[abs(m[j])<=1.5 for j in (1,3)]
    checks.append(abs(m[3]-m[1])<=1.5)
    for edge in metric["edges"]:
        lo,hi=edge["spanOriginalPx"]
        checks.append(edge["covered"]==1 and (edge["angleDifferenceDeg"]<=5 if hi-lo>=11 else edge["maxYDifferenceOriginalPx"]<=1.25))
    return metric,all(checks)


def comparison(title,graphics,items,entries,results,previous=None):
    font=ImageFont.truetype(FONT,15)
    tile_w,tile_h=480,245
    board=Image.new("RGBA",(2*tile_w,30+tile_h*((len(graphics)+1)//2)),"#253139")
    draw=ImageDraw.Draw(board)
    draw.text((12,7),title,font=font,fill="#f2efe6")
    for index,g in enumerate(graphics):
        y,x=divmod(index,2); y=y*tile_h+29;x*=tile_w
        result=results.get(g)
        draw.text((x+8,y+3),g,font=font,fill="#f2efe6")
        origin=Image.open(OUT/items[g]["source"]).convert("RGBA")
        prior=previous/f"{g}/{g}-albedo.png" if previous else OUT/entries[g]["channels"]["albedo"]["file"]
        old=Image.open(prior).convert("RGBA")
        shades=[("Original",origin),("Prior HD",old)]
        if result:
            shades.extend((("Painted",Image.open(WORK/result["masterCrop"]).convert("RGBA")),
                           ("4× export",Image.open(WORK/result["albedo"]).convert("RGBA"))))
        for j,(label,image) in enumerate(shades):
            multiplier=(200/origin.height) / (1 if j==0 else 4)
            if label=="Painted":
                multiplier *= result["transform"]["scaleX"]
            w,h=round(image.width*multiplier),round(image.height*multiplier)
            image=image.resize((w,h),Image.Resampling.NEAREST if j==0 else Image.Resampling.LANCZOS)
            left=x+j*120
            board.alpha_composite(image,(left+(120-w)//2,y+30))
            draw.text((left+10,y+19),label,font=font,fill="#c8d4d5")
    return board


def convert(items,entries,previous=None):
    photos={g:assembly.rgba(OUT/e["channels"]["albedo"]["file"]) for g,e in entries.items()}
    originals={g:assembly.rgba(OUT/u["source"]) for g,u in items.items()}
    fixtures,adjacency=audit.fixtures_for(originals,items)
    groups=read(WORK/"groups.json")
    selection=read(WORK/"cell-overrides.json") if (WORK/"cell-overrides.json").is_file() else {}
    results,errors={},{}
    for group,ids in groups.items():
        for i,g in enumerate(ids):
            source=Image.fromarray(originals[g])
            selected=selection.get(g,{})
            painted=WORK/selected.get("file",f"{group}-master.png")
            if not painted.is_file():
                errors[g]=f"Missing board {painted.name}"
                continue
            try:
                _,frame,master,_=cell_art(painted,{"grid":selected.get("grid",[1,1] if len(ids)==1 else [3,2]),
                                                  "slot":selected.get("slot",i)})
                crop,render,transform=export(master,items[g],align_height=True,
                    registration_offset=selected.get("registrationOffset4x",(0,0)))
                visible=np.asarray(crop)[...,3]>=128
                _,_,areas,_=cv2.connectedComponentsWithStats(visible.astype(np.uint8))
                proportions=sorted((float(n)/float(visible.sum()) for n in areas[1:,4]),reverse=True)
                target=WORK/g;target.mkdir(exist_ok=True)
                crop.save(target/f"{g}-master.png")
                for kind,data in channels(render,"rough" if g==STONE else "plaster").items():
                    Image.fromarray(data).save(target/f"{g}-{kind}.png")
                metric,passed=check_entry(g,render,source,items[g])
                results[g]={"masterSheet":painted.name,"masterCrop":f"{g}/{g}-master.png",
                            "albedo":f"{g}/{g}-albedo.png","sourceGuide":selected.get("guide",f"{group}-guide.png"),
                            "frameOnSheet":frame,"transform":transform,"measurement":metric,
                            "projectionPass":passed,"connectedAreaFractions":proportions,"trials":[],
                            "source":u_source(items,g),"channels":{
                                kind:{"path":str(path.relative_to(WORK)),"sha256":sha256(path.read_bytes()).hexdigest()}
                                for kind in ("albedo","normal","ao","roughness","faces")
                                if (path:=target/f"{g}-{kind}.png").is_file()},
                            "motherSheetSha256":sha256(painted.read_bytes()).hexdigest()}
            except (ValueError,IndexError) as exc:
                errors[g]=str(exc)
    revised={**photos,**{g:assembly.rgba(WORK/e["albedo"]) for g,e in results.items()}}
    affected=[]
    for row in fixtures:
        group=set(row["graphics"])&results.keys()
        if not group:continue
        before=audit.measure(row,photos,originals,items)
        after=audit.measure(row,revised,originals,items)
        row.update(before=before,after=after)
        affected.append(row)
        for g in group:
            results[g]["trials"].append(row["id"])
    audit.REVIEW=WORK
    boards=audit.write_boards(affected,originals,photos,revised,items)
    for family,graphics in CATEGORIES.items():
        comparison(f"{family.title()} / native mother comparison",graphics,items,entries,results,previous).save(WORK/f"{family}.png")
    report={"items":results,"errors":errors,"fixtures":affected,"boards":boards,
            "assemblyThresholdOriginalPx":audit.LIMIT,"assemblyThresholdOperator":"<",
            "trialCounts":dict(Counter(r["after"]["status"] for r in affected)),
            "unmeasuredMapAdjacencyCount":sum(bool(set(r["graphics"])&results.keys()) for r in adjacency)}
    if "0380" in results and previous:
        g="0380"
        report["controlledAssembly0380"]=join_test(items[g],Image.fromarray(originals[g]),
            Image.fromarray(photos[g]),revised[g],entries,items,WORK/g)
    write(WORK/"measurement.json",report)
    print("Candidates",len(results),"outer projection passed",sum(r["projectionPass"] for r in results.values()),
          "trials",report["trialCounts"],"extraction errors",errors)


def u_source(items,g):
    return {field:items[g][field] for field in ("source","anchor","size","sourceSha256")}


def write_gallery(report):
    assessments=read(WORK/"visual-observations.json")
    intro="""<!doctype html><html lang="zh"><meta charset="utf-8">
    <title>按目标投影绘制母本 / 037F–03CC</title>
    <style>body{background:#253139;color:#f1eee3;font:16px system-ui;max-width:1050px;margin:35px auto;padding:0 14px}a{color:#a9defa}img{max-width:100%;height:auto}details{margin:14px 0}</style>
    <h1>按目标投影绘制母本</h1>
    <p>对照按原图、前版、独立新母本和一次等比缩小的 4× 候选排列。母本使用对应格的自身透明边缘和比例。</p>
    <p><a href="measurement.json">量测与接合记录</a> · <a href="visual-observations.json">逐件看图记录</a> · <a href="0380/assembly-001.png">0380 控制试拼</a></p>
    """
    review=[]
    for category,label in (("plaster","木撑与灰泥墙"),("arch","灰泥拱件"),("stone","03CC 石墙")):
        review.append(f'<details open><summary>{label}</summary><img src="{category}.png" alt="{label} 对照"></details>')
    review.append("<h2>逐件五通道</h2><ul>")
    for g,e in report["items"].items():
        channels=" · ".join(f'<a href="{v["path"]}">{k}</a>' for k,v in e["channels"].items())
        review.append(f'<li>{g} · <a href="{e["masterCrop"]}">独立母本</a> · {channels}<br>{escape(assessments[g])}</li>')
    review.append("</ul><h2>地图试拼</h2>")
    for board in report["boards"]:
        caption=escape(" / ".join(board["fixtures"]))
        file=escape(board["file"].rsplit("/",1)[-1])
        review.append(f'<details><summary>{caption}</summary><img src="{file}" alt="{caption}"></details>')
    (WORK/"index.html").write_text(intro+"\n".join(review)+"\n</html>\n",encoding="utf-8")


def archive(report, aged=False):
    groups=read(WORK/"groups.json")
    batch="037F-03CC"
    archive_root=ROOT/read(ROOT/"workspace.json")["paths"]["itemHdPrototypes"]/batch
    index_path=archive_root/"画板索引.json"
    revision="aged" if aged else "initial"
    previous=read(index_path).get("boards",[]) if index_path.is_file() else []
    index=[row for row in previous if row.get("revision","initial")!=revision]
    def save(number,tag,original,graphics):
        number+=100 if aged else 0
        ids=sorted(graphics)
        span=ids[0] if len(ids)==1 else f"{ids[0]}-{ids[-1]}"
        source=WORK/original
        destination=archive_root/span/f"{number:03d}_{span}_{tag}.png"
        destination.parent.mkdir(parents=True,exist_ok=True)
        copy2(source,destination)
        index.append({"boardNumber":f"{number:03d}","graphics":ids,"revision":revision,
            "source":str(source.relative_to(ROOT)),"path":str(destination.relative_to(archive_root)),
            "sha256":sha256(destination.read_bytes()).hexdigest(),"bytes":destination.stat().st_size})
        return index[-1]
    for i,(name,ids) in enumerate(groups.items(),1):
        save(i,"投影样板",f"{name}-guide.png",ids)
        master=save(i,"生成01",f"{name}-master.png",ids)
        master["prompt"]={"file":str((WORK/f"{name}-prompt.txt").relative_to(ROOT)),"key":master["boardNumber"]}
        master["selectedFor"]=[g for g,e in report["items"].items() if e["masterSheet"]==f"{name}-master.png"]
    for i,(group,ids) in enumerate(ALTERNATE_GROUPS.items(),20):
        file=f"{group}-master.png"
        if not (WORK/file).is_file():
            continue
        selected=[g for g,e in report["items"].items() if e["masterSheet"]==file]
        save(i,"投影样板",f"{group}-guide.png",ids)
        row=save(i,"生成补板",file,ids)
        row["selectedFor"]=selected
        row["prompt"]={"file":str((WORK/(file.removesuffix("-master.png")+"-prompt.txt")).relative_to(ROOT)),
                       "key":row["boardNumber"]}
    for i, (category,ids) in enumerate(CATEGORIES.items(),51):
        save(i,"审核对照",f"{category}.png",ids)
    for i,board in enumerate(report["boards"],61):
        save(i,"试拼对照",board["file"].rsplit("/",1)[-1],board["graphics"])
    write(index_path,{"schemaVersion":1,"batch":batch,
                                    "graphicCount":len(report["items"]),"boards":index})


def main():
    global WORK
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--guides",action="store_true")
    parser.add_argument("--archive",action="store_true")
    parser.add_argument("--aged",action="store_true",help="Rebuild the aged-material revision in its own directory.")
    args=parser.parse_args()
    previous=WORK if args.aged else None
    if args.aged:
        WORK=WORK.with_name("native-masters-aged")
    items=read(OUT/"items.json")
    if args.guides:
        make_guides(items)
    elif args.archive:
        report=read(WORK/"measurement.json")
        write_gallery(report)
        archive(report,aged=args.aged)
    else:
        convert(items,read(OUT/"manifest.json")["items"],previous)


if __name__=="__main__":
    main()
