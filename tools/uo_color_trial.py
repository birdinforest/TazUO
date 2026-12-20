"""Evaluate the latest ten frozen C candidates and repair only color failures via ComfyUI."""
import html
import shutil
from PIL import Image
from uo_finish_trial import ROOT, SOURCE, TYPES, batch, dest as previous, edit, ensure_art_dir, read, write
from uo_production import surface_flags, plan
from uo_detail_check import color_shift, color_label, COLOR_LIMITS
from uo_astra_review import inspect_image
from uo_sheets import make_card

dest = batch.OUT / "blind-eed38abf-color-v1"


def run():
    ensure_art_dir(dest)
    report = dict(ids=list(TYPES), checks={},groups={})
    write(dest/"protocol.json",dict(source=SOURCE.name,limits=COLOR_LIMITS,ids=list(TYPES)))
    for code in TYPES:
        folder=previous/"fixed"/code
        if not folder.exists():
            folder=ROOT/"80"/code
        src=ROOT/(code+".png")
        old=folder/"albedo.png"
        meta=read(folder/"metrics.json")
        assert edit.sha(src)==read(ROOT/"80"/code/"metrics.json")["original"]
        assert edit.sha(old)==meta["files"]["albedo"]
        shutil.copyfile(src,dest/src.name)
        shutil.copyfile(old,dest/(code+"-before.png"))
        report["checks"][code]=dict(color=color_shift(Image.open(src),Image.open(old)),stage=folder.parent.name)
    flags=surface_flags(report)
    jobs=plan(report,flags)["jobs"]
    write(dest/"repair-targets.json",flags)
    write(dest/"initial.json",report)
    print("Color retries",list(jobs),flush=True)
    paint(dest,jobs)
    if jobs:
        second=dest/"repair-2"
        second.mkdir(exist_ok=True)
        next_jobs={}
        prior=read(dest/"review.json")["flags"]
        for c in jobs:
            color=read(dest/c/"metrics.json")["color"]
            local=surface_flags({"checks":{c:{"color":color}}})
            flag=prior.get(c,local.get(c))
            if flag and flag["issue"]!="uncertain":
                next_jobs[c]={c:dict(flag,colorIssues=flags[c]["colorIssues"])}
        if next_jobs:
            write(second/"repair-targets.json",{c:j[c] for c,j in next_jobs.items()})
            paint(second,next_jobs)


def paint(folder,jobs):
    engine,_,_=batch.engine()
    cards=[]
    for code,feedback in jobs.items():
        src=dest/(code+".png")
        original=Image.open(src).convert("RGBA")
        m=read(ROOT/"80"/code/"metrics.json")
        name=m["name"]
        mat=batch.material_for(name)
        cfg=m["settings"]
        batch.apply_feedback(cfg,name,mat,feedback)
        if folder!=dest:
            batch.lock_finish(cfg,name,feedback,None,True)
        batch.preserve_finish(cfg,name,mat)
        assert cfg["colorRetry"] and cfg["repairInstructions"]
        patch=original.crop(cfg["box"])
        out=folder/code
        stage=out/"attempt-1"
        batch.generate(engine,patch,name,stage,mat,False,cfg)
        batch.restore_patch(out,stage,original,patch,cfg["box"])
        final=Image.open(out/"albedo.png")
        batch.detail.check_edge(original,final)
        color=color_shift(original,final)
        write(out/"metrics.json",dict(settings=cfg,color=color,promptId=read(stage/"receipt.json")["prompt_id"],
              files={k:edit.sha(out/(k+".png")) for k in edit.MAPS}))
        print(code,color_label(color),color["colorIssues"],flush=True)
        cards.append(make_card(src,out/"albedo.png",code+" "+name,(288,294)))
    if cards:
        w,h=cards[0].size
        grid=Image.new("RGB",(w,h*len(cards)))
        for i,card in enumerate(cards):
            grid.paste(card,(0,i*h))
        grid.save(folder/"review.png")
        inspect_image(folder/"review.png",list(jobs),folder/"review.json")


if __name__=="__main__":
    run()


def report_page():
    initial=read(dest/"initial.json")["checks"]
    records={}
    cards=[]
    for code,row in initial.items():
        stages=[("检查前",code+"-before.png",row["color"],"")]
        for i,folder in enumerate((dest,dest/"repair-2"),1):
            d=folder/code
            if not d.exists():
                continue
            m=read(d/"metrics.json")
            for k,sha in m["files"].items():
                assert edit.sha(d/(k+".png"))==sha
            r=next(j for j in read(folder/"review.json")["checks"] if j["id"]==code)
            stages.append((f"返工 {i}",str((d/"albedo.png").relative_to(dest)),m["color"],r["reason"]))
        records[code]=stages
        pics=f'<figure><img src="{code}.png"><figcaption>原图</figcaption></figure>'
        lines=[]
        for label,path,metric,reason in stages:
            pics+=f'<figure><img src="{path}"><figcaption>{label}</figcaption></figure>'
            result="超限" if metric["colorIssues"] else "阈值内"
            lines.append(f'<p><strong>{label} · {result}</strong><br>{color_label(metric)}</p>')
            if reason:
                lines.append(f'<details><summary>Astra 复验</summary>{html.escape(reason)}</details>')
        cards.append(f'<article><h2>{code} · {html.escape(read(ROOT/"80"/code/"metrics.json")["name"])}</h2><section>{pics}</section>{"".join(lines)}</article>')
    write(dest/"color-results.json",records)
    (dest/"comparison.html").write_text("""<!doctype html><html lang="zh"><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>逐件颜色偏移复验</title><style>body{max-width:840px;margin:auto;padding:14px;background:#172329;color:#f0f3f4;font:16px/1.6 system-ui}
section{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:5px}figure{margin:0;text-align:center}
img{width:100%;height:clamp(160px,45vw,300px);object-fit:contain;background:#46515a}figure:first-child img{image-rendering:pixelated}
article{padding:12px 0;border-top:1px solid #46515a}summary,strong{color:#9dd8dc}</style>
<h1>逐件颜色偏移复验</h1><p>2026-12-20 · C 组 4/5，8 件取木色复验，另 2 件取强度实验。10 件中 2 件触发返工，仍需人工复核。此页不改变审核决定。</p>
<p>色相平均绝对偏移上限 12°，亮度有符号差的绝对值上限 12，色度差上限 20。亮度和色度均为 0–255 标度。排除透明背景。色相按对应区域的最短角距统计，近灰区域由色度差检测。</p>
<a style="color:#9dd8dc" href="color-results.json">下载逐件数值和意见</a>"""+"".join(cards)+"</html>",encoding="utf-8")
