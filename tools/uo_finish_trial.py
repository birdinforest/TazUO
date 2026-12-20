"""Frozen C inputs, ComfyUI palette/edge regression, no registration."""
from uo_strength_trial import ROOT, SOURCE, batch, edit, read, write, ensure_art_dir, TYPES
from PIL import Image
import shutil

dest = batch.OUT / "blind-eed38abf-finish-v5"
ids = ["1097","0B58"]+[c for c in TYPES if "wood" in TYPES[c] and c not in ("1097","0B58")]


def run():
    ensure_art_dir(dest)
    flags=read(batch.OUT/"review-rework/edges/astra.json")["flags"]
    write(dest/"protocol.json",dict(source=SOURCE.name,ids=ids,feedback=flags))
    engine,_,evaluator=batch.engine()
    for c in ids:
        old=ROOT/"80"/c
        m=read(old/"metrics.json")
        src=ROOT/(c+".png")
        assert edit.sha(src)==m["original"]
        original=Image.open(src).convert("RGBA")
        out=dest/"fixed"/c
        stage=out/"attempt-1"
        cfg=m["settings"]
        name=m["name"]
        mat=batch.material_for(name)
        if c in flags:
            batch.apply_feedback(cfg,name,mat,{c:flags[c]})
            assert cfg["repairInstructions"]
        batch.preserve_finish(cfg,name,mat)
        patch=original.crop(cfg["box"])
        print(c,cfg["finishProfile"],flush=True)
        batch.generate(engine,patch,name,stage,mat,False,cfg)
        batch.restore_patch(out,stage,original,patch,cfg["box"])
        batch.detail.check_edge(patch,Image.open(stage/"albedo.png"))
        scores=batch.evaluate(evaluator,src,out/"albedo.png",out/"overlay.png")
        for p,to in [(src,dest/src.name),(old/"albedo.png",dest/"old"/c/"albedo.png")]:
            to.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(p,to)
        checks=[batch.detail.fidelity(original,Image.open(p/"albedo.png")) for p in [old,out]]
        print(checks,flush=True)
        write(out/"metrics.json",dict(before=checks[0],after=checks[1],settings=cfg,scores=scores,
              files={k:edit.sha(out/(k+".png")) for k in edit.MAPS},promptId=read(stage/"receipt.json")["prompt_id"]))


if __name__=="__main__":
    run()


def review():
    from uo_sheets import make_card
    from uo_astra_review import inspect_image
    cards=[]
    for c in ids:
        d=dest/"fixed"/c
        name=read(ROOT/"80"/c/"metrics.json")["name"]
        cards.append(make_card(dest/(c+".png"),d/"albedo.png",c+"   "+name,(270,280)))
    w,h=cards[0].size
    grid=Image.new("RGB",(w*2,h*4),"#18222a")
    for j,card in enumerate(cards):
        grid.paste(card,(j%2*w,j//2*h))
    grid.save(dest/"review.png")
    write(dest/"repair-targets.json",read(dest/"protocol.json")["feedback"])
    return inspect_image(dest/"review.png",ids,dest/"review.json")


def semantic():
    from uo_comfy_vision import ComfyJudge
    folder=dest/"semantic"
    folder.mkdir(exist_ok=True)
    judge=ComfyJudge(folder,batch.URL)
    for c in ("1097","0B58","1019"):
        for arm in ("old","fixed"):
            key=arm+"-"+c
            row=judge.compare(key,read(ROOT/"80"/c/"metrics.json")["name"],dest/(c+".png"),dest/arm/c/"albedo.png")
            write(folder/(key+".json"),row)
            print(key,row["comparison"]["color"],row["comparison"]["contour"],flush=True)


def report():
    import html
    from datetime import datetime, timezone
    from uo_strength_report import sheet
    rows = {r["id"]:r for r in read(dest/"review.json")["checks"]}
    cards=[]
    for c in ids:
        m=read(dest/"fixed"/c/"metrics.json")
        b,a=m["before"],m["after"]
        row=rows[c]
        date=datetime.fromtimestamp(read(dest/"fixed"/c/"attempt-1/receipt.json")["completedAtMs"]/1000,timezone.utc)
        pics="".join(f'<figure><img src="{f}"><figcaption>{title}</figcaption></figure>'
            for title,f in [("原图",c+".png"),("修正前",f"old/{c}/albedo.png"),("修正后",f"fixed/{c}/albedo.png")])
        notes=[]
        for arm in ["old","fixed"]:
            path=dest/"semantic"/(arm+"-"+c+".json")
            if path.exists():
                r=read(path)["comparison"]
                notes.append(f'<p>PC26 语义 · {arm} · 色彩 {r["color"]} · 轮廓 {r["contour"]}<br>{html.escape(r["evidence"])}</p>')
        cards.append(f'''<article><h2>{c} · {row["issue"]}</h2><small>Palette V5 · {date:%Y-%m-%d %H%M} UTC</small>
        <section>{pics}</section><p>亮度 {a["originalLuma"]:.1f} / {b["finalLuma"]:.1f} / {a["finalLuma"]:.1f}
        <br>斜边方向误差 {b["edgeDirectionError"]:.3f} → {a["edgeDirectionError"]:.3f} · {", ".join(a["issues"])}</p>
        <p>Astra · {html.escape(row["reason"])}</p><details><summary>修复建议与语义复查</summary>
        <p>{html.escape(row["repair"])}</p>{"".join(notes)}</details></article>''')
    (dest/"comparison.html").write_text("""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1">
<title>木色与桶沿复验</title><style>body{max-width:840px;margin:auto;padding:14px;background:#172329;color:#f0f3f4;font:16px/1.6 system-ui}
section{display:grid;grid-template-columns:repeat(3,1fr);gap:3px}figure{margin:0;min-width:0;text-align:center}
img{width:100%;height:clamp(140px,40vw,300px);object-fit:contain;background:#46515a}figure:first-child img{image-rendering:pixelated}
article{padding:12px 0;border-top:1px solid #46515a}summary,small{color:#9dd8dc}</style>
<h1>木色与桶沿复验</h1><p>C 组 4/5 · 仅作对照，保留原审核决定。亮度取可见主体灰度均值，按原图、旧图、新图排列。斜边误差是不同尺度下轮廓方向差的正弦绝对值均值。它也会响应真实缺口。</p>"""+"".join(cards))
    sheet(dest,["1097","0B58","0B5A"],[("Original",""),("Before","old"),("After","fixed")],"mobile",320)
