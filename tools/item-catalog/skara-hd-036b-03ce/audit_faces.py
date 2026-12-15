"""Review the final hundred graphics and export corrected mother cells for comparison."""
from collections import Counter
from hashlib import sha256
from html import escape
from shutil import copy2

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import assembly_review as assembly
import audit_r3_joins as joins
from batch_prepare import OUT, ROOT, read, write
from finish_masters import channels
from native_masters import FONT, check_entry
from review_walls_r3 import cell_art
from test_native_projection import export

WORK = OUT/"review/face-audit"
AGED = OUT/"review/native-masters-aged"
CAP_REVIEW = "037F 0383 038A 038D 0392 0397 03A0 037E".split()
EXTRA = {"face-hem": "0378 0379 037A 037B 037C 037D".split(),
         "face-hardware": "03B1 03B2 03C9".split()}
GRIDS = {"face-braces":[3,3],"face-plain":[3,3],"face-arch":[2,2],
         "face-hem":[3,2],"face-hardware":[3,1],
         "face-corners-v2":[2,2],"face-crowns-v2":[2,2]}


def compare(graphics, items, images, revised, page):
    board=Image.new("RGBA",(1150,38+243*((len(graphics)+4)//5)),"#253139")
    draw=ImageDraw.Draw(board)
    font=ImageFont.truetype(FONT,14)
    draw.text((8,7),"Graphic / original / previous candidate / revised candidate (where available)",font=font,fill="white")
    for i,g in enumerate(graphics):
        x,y=(i%5)*230,(i//5)*243+33
        draw.text((x+5,y+2),f"{g}  {items[g]['name']}",font=font,fill="white")
        source=images[g]
        h,w=source.shape[:2]
        boxes=[]
        for image in revised[g]:
            if image is not None:
                image_scale=image.shape[1]/w
                yy,xx=np.where(image[...,3]>=128)
                boxes.append(tuple(p/image_scale for p in (xx.min(),yy.min(),xx.max()+1,yy.max()+1)))
        l,t,r,b=(min(s[0] for s in boxes),min(s[1] for s in boxes),
                   max(s[2] for s in boxes),max(s[3] for s in boxes))
        factor=min(67/(r-l),193/(b-t))
        for j,im in enumerate(revised[g]):
            if im is None:continue
            im=Image.fromarray(im)
            scale=im.width/w
            box=tuple(round(v*scale) for v in (l-1,t-1,r+1,b+1))
            view=im.crop(box)
            dims=(max(1,round(view.width*factor/scale)),max(1,round(view.height*factor/scale)))
            view=view.resize(dims,Image.Resampling.NEAREST if j==0 else Image.Resampling.LANCZOS)
            board.alpha_composite(view,(x+76*j+(76-view.width)//2,y+27+(193-view.height)//2))
    file=f"review-{page:02d}.png" if isinstance(page,int) else f"{page}.png"
    board.save(WORK/file)
    return file


def archive(groups, proposals, selected, pages, trial_boards):
    destination=ROOT/read(ROOT/"workspace.json")["paths"]["itemHdPrototypes"]/"036B-03CE"
    index=destination/"画板索引.json"
    catalog=read(index)
    catalog["boards"]=[b for b in catalog["boards"] if b.get("revision")!="face-audit"]
    def copy(number, filename, graphics, purpose):
        ids=sorted(graphics)
        span=ids[0] if len(ids)==1 else f"{ids[0]}-{ids[-1]}"
        path=destination/span/f"{number:03d}_{span}_{purpose}.png"
        path.parent.mkdir(exist_ok=True)
        original=WORK/filename
        copy2(original,path)
        row={"boardNumber":f"{number:03d}","graphics":ids,"revision":"face-audit",
             "path":str(path.relative_to(destination)),"source":str(original.relative_to(ROOT)),
             "sha256":sha256(path.read_bytes()).hexdigest(),"bytes":path.stat().st_size}
        catalog["boards"].append(row)
        return row
    attempts={**groups,"face-hem-retry":EXTRA["face-hem"],
              "face-hardware-retry":EXTRA["face-hardware"],"face-slab":EXTRA["face-hardware"],
              "face-03c9":["03C9"],
              "face-corners-v2-retry":groups.get("face-corners-v2",[]),
              "face-crowns-v2-retry":groups.get("face-crowns-v2",[]),
              "face-0392-cap":["0392"]}
    for number,(name,ids) in enumerate(attempts.items(),701):
        style=f"{name}-guide.png"
        if (WORK/style).is_file():
            copy(number,style,ids,"投影样板")
        file=f"{name}-master.png"
        if not (WORK/file).is_file():
            continue
        row=copy(number,file,ids,"生成01")
        row["prompt"]={"file":str((WORK/f"{name}-prompt.txt").relative_to(ROOT)),"key":row["boardNumber"]}
        row["selectedFor"]=[g for g,v in proposals.items() if g in selected and v["sheet"]==file]
    for number,(page,ids) in enumerate(pages,721):
        copy(number,page,ids,"审核对照")
    for number,board in enumerate(trial_boards,751):
        copy(number,board["file"].rsplit("/",1)[-1],board["graphics"],"试拼对照")
    catalog["rangeFolders"]=len({b["path"].split("/")[0] for b in catalog["boards"]})
    write(index,catalog)


def main():
    items=read(OUT/"items.json")
    manifest=read(OUT/"manifest.json")["items"]
    aged=read(AGED/"measurement.json")["items"]
    specified=read(WORK/"groups.json")
    groups={**{k:v for k,v in specified.items() if not k.endswith("-v2")},**EXTRA,
            **{k:v for k,v in specified.items() if k.endswith("-v2")}}
    notes=read(WORK/"observations.json")
    restored=set(read(WORK/"restore.json")) if (WORK/"restore.json").is_file() else set()
    source={g:assembly.rgba(OUT/items[g]["source"]) for g in items}
    active={g:assembly.rgba(OUT/e["channels"]["albedo"]["file"]) for g,e in manifest.items()}
    baseline={**active,**{g:assembly.rgba(AGED/e["albedo"]) for g,e in aged.items()}}
    proposals,errors={},{}
    overrides=read(WORK/"overrides.json") if (WORK/"overrides.json").is_file() else {}
    for name,ids in groups.items():
        for i,g in enumerate(ids):
            spec=overrides.get(g,{})
            sheet=WORK/spec.get("file",f"{name}-master.png")
            try:
                _,frame,master,_=cell_art(sheet,{"grid":spec.get("grid",GRIDS[name]),"slot":spec.get("slot",i)})
                crop,rgba,transform=export(master,items[g],align_height=True,
                    registration_offset=spec.get("registrationOffset4x",(0,0)))
                metrics,passed=check_entry(g,rgba,Image.fromarray(source[g]),items[g])
                if metrics["silhouetteIoU"]<.60:
                    passed=False
                target=WORK/g
                target.mkdir(exist_ok=True)
                crop.save(target/"master.png")
                assets={}
                material="rough" if g=="03C9" else "metal" if g=="037E" else "plaster"
                for kind,data in channels(rgba,material).items():
                    path=target/f"{kind}.png"
                    Image.fromarray(data).save(path)
                    assets[kind]={"path":str(path.relative_to(WORK)),"sha256":sha256(path.read_bytes()).hexdigest()}
                proposals[g]={"sheet":sheet.name,"frame":frame,"transform":transform,"metrics":metrics,
                              "exteriorPass":passed,"assets":assets}
            except (FileNotFoundError,ValueError,IndexError) as e:
                errors[g]=str(e)
    if (WORK/"selection.json").is_file():
        approved=set(read(WORK/"selection.json"))
    else:
        approved=set(proposals)
    approved-=restored
    candidate={**baseline,**{g:assembly.rgba(WORK/e["assets"]["albedo"]["path"])
                      for g,e in proposals.items() if g in approved}}
    display_before={**baseline,**{g:assembly.rgba(WORK/proposals[g]["assets"]["albedo"]["path"])
                                   for g in restored}}
    all_rows,_=joins.fixtures_for(source,items)
    counts,base_counts=Counter(),Counter()
    affected=[]
    for row in all_rows:
        before=joins.measure(row,display_before,source,items)
        after=joins.measure(row,candidate,source,items)
        counts[after["status"]]+=1
        base_counts[before["status"]]+=1
        if set(row["graphics"])&(approved|restored):
            row.update(before=before,after=after)
            affected.append(row)
    joins.REVIEW=WORK
    boards=joins.write_boards(affected,source,display_before,candidate,items)
    pages=[]
    for page in range(5):
        group=sorted(items)[20*page:20*(page+1)]
        arrays={g:(source[g],display_before[g],candidate[g] if g in (approved|restored) else None) for g in group}
        pages.append((compare(group,items,source,arrays,page+1),group))
    report={"scope":list(items),"observations":notes,"generated":proposals,"approvedForReview":sorted(approved),
            "restoredBefore":{g:manifest[g]["channels"] for g in sorted(restored)},
            "errors":errors,"trialCountsAll":dict(counts),"previousTrialCountsAll":dict(base_counts),
            "thresholdOriginalPx":joins.LIMIT,"affected":affected,"assemblyBoards":boards}
    write(WORK/"measurement.json",report)
    content=["<!doctype html><html lang='zh'><meta charset='utf-8'><title>100 件结构复核</title>",
             "<style>body{background:#253139;color:#eee;font:16px system-ui;margin:2rem auto;max-width:1150px}a{color:#b5ddf3}img{max-width:100%}</style>",
             "<h1>036B–03CE 结构复核</h1><p>每组从左至右为原图、复核前和复核后候选。</p>",
             "<p><a href='measurement.json'>逐件结论与试拼量测</a></p>"]
    if restored and set(CAP_REVIEW)<=set(proposals):
        focus=CAP_REVIEW+sorted(restored)
        arrays={g:(source[g],display_before[g],candidate[g]) for g in focus}
        highlight=compare(focus,items,source,arrays,"cap-follow-up")
        content.append(f"<details open><summary>折角件、037E 上截面与恢复的金属门</summary><img src='{highlight}'></details>")
    for i,(p,_) in enumerate(pages,1):
        content.append(f"<details><summary>逐件对照 {i}</summary><img src='{p}'></details>")
    for g, note in notes.items():
        urls=""
        if g in restored:
            urls=" · "+" · ".join(f"<a href='../../{v['file']}'>{k}</a>" for k,v in manifest[g]["channels"].items())
        elif g in proposals:
            result="外轮廓检查通过" if proposals[g]["exteriorPass"] else "外轮廓仍需返工"
            urls=f" · {result}"
            urls+=" · "+" · ".join(f"<a href='{v['path']}'>{k}</a>" for k,v in proposals[g]["assets"].items())
        content.append(f"<div><b>{g}</b> {escape(note)}{urls}</div>")
    for page in boards:
        path=page["file"].rsplit("/",1)[-1]
        content.append(f"<details><summary>{escape(' / '.join(page['fixtures']))}</summary><img src='{path}'></details>")
    (WORK/"index.html").write_text("\n".join(content),encoding="utf-8")
    if not errors:
        if restored and set(CAP_REVIEW)<=set(proposals):
            pages.append((highlight,focus))
        archive(groups,proposals,approved,pages,boards)
    print(len(items),"reviewed",len(proposals),"new candidates",len(approved),"selected",
          sum(e["exteriorPass"] for e in proposals.values()),"outer projection passed",dict(counts))
    print("Errors",errors)


if __name__=="__main__":
    main()
