"""Contact sheets and a read-only report for the frozen C comparisons."""
import html
import shutil
from PIL import Image, ImageFont, ImageDraw
from uo_strength_trial import ROOT, MATERIAL_ROOT, STEPS, TYPES, base, read, edit, batch


def sheet(root, rows, columns, name, size=270):
    # Place existing files in comparison cells, without painting or modifying any source.
    high = size + 30
    wide = size
    canvas = Image.new("RGB", (wide * len(columns), high * len(rows) + 50), "#19232d")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf", round(size * 0.092)
    )
    for i, (label, arm) in enumerate(columns):
        draw.text((wide * (i + 0.5), 24), label, "#f1f6fb", font=font, anchor="mm")
        for j, code in enumerate(rows):
            im = Image.open(
                root / arm / code / "albedo.png" if arm else root / (code + ".png")
            ).convert("RGBA")
            ratio = min((wide - 20) / im.width, (high - 44) / im.height)
            im = im.resize(
                (round(im.width * ratio), round(im.height * ratio)),
                Image.Resampling.LANCZOS if arm else Image.Resampling.NEAREST,
            )
            x, y = i * wide, 50 + j * high
            draw.rectangle((x + 3, y + 3, x + wide - 3, y + high - 3), fill="#44515f")
            canvas.paste(
                im,
                (x + (wide - im.width) // 2, y + 24 + (high - 24 - im.height) // 2),
                im,
            )
            if i == 0:
                draw.text((x + 9, y + 6), code, "#e1ecfa", font=font)
    path = root / (name + ".png")
    canvas.save(path)
    return path


def previous():
    return sheet(
        base.ROOT,
        ["0B58", "09A9"],
        [("Original", ""), ("A", "A"), ("B", "B"), ("C", "C")],
        "abc-phone",
    )


def report(root):
    special = root == MATERIAL_ROOT
    labels = (
        {"control": "原四图", "special": "专用图"}
        if special
        else {k: f"4/{v}" for k, v in STEPS.items()}
    )
    summary = read(root / "summary.json")
    results = read(root / "results.json")
    sealed = read(root / "blind/sealed.json")
    assert len(sealed) == len(labels)
    for stem, h in sealed.items():
        assert edit.sha(root / "blind" / (stem + ".json")) == h
    page = [
        """<!doctype html><html lang="zh"><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>C 方案 · 同源盲评</title><style>body{font:16px/1.65 system-ui;background:#14202a;color:#e5ecf5;margin:16px auto;max-width:1000px;padding:0 12px}a{color:#9ae3d6}
h1{font-size:24px}h2{font-size:19px;margin-top:28px}table{width:100%;border-collapse:collapse}td,th{border-bottom:1px solid #506071;text-align:center;padding:5px 1px}
section{border-top:1px solid #405157;margin:20px 0}div{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:4px}
figure{margin:0;text-align:center}img{background:#455360;width:100%;height:220px;object-fit:contain}.raw img{image-rendering:pixelated}summary{cursor:pointer}details{padding:6px 0}
@media(max-width:540px){div{grid-template-columns:repeat(2,minmax(0,1fr))}img{height:170px}table{font-size:13px}}</style>"""
    ]

    def figure(src, label, raw=False):
        return f'<figure class="{"raw" if raw else "hd"}"><a href="{src}"><img src="{src}" alt="{label}"></a><figcaption>{label}</figcaption></figure>'

    if special:
        refs = read(root / "references.json")
        page.append(
            f'<h1>C 方案 · 材质参考复验</h1><p>固定 4/{STEPS[refs["strength"]]} 调度，每组均用四张参考图。原组为剑、矛、锤、拉杆。专用组按材质替换前一张或两张，评审看见的标准图仍为原四张。黄铜招牌两次提交同一成品。实验当时三张均未确认。2026-12-20 Derek 单独确认 0993 与 103A 两个版本。木凳 0B2D 素材错误，已撤下。</p><div>'
        )
        for kind, s in refs["manifest"].items():
            src = root / (kind + ".png")
            assert edit.sha(src) == s["sha256"]
            page.append(figure(kind + ".png", s["graphic"] + " · " + kind))
        page.append("</div>")
    else:
        page.append(
            "<h1>C 方案 · 重绘强度盲评</h1><p>固定原图超分、提示词、种子、四张参考和材质处理。每件只取首稿。分母是调度总步数，实际只采样最后四步。4/8 最弱，4/4 最强。4/6 复用上轮 C 原文件，重新混排盲评。按通过数、结构类主问题少、风格符合数、平均轮廓 IoU 排序，选择下一轮试验参数。</p>"
        )
    page.append(
        "<p>每组 10 件，初筛通过需风格符合且无其他问题。结构列为身份、结构或投影主问题。透明度约束会抬高 IoU。本页仅供比较，不会登记进游戏。</p><table><tr><th>方案</th><th>通过</th><th>风格符合</th><th>结构</th><th>IoU</th></tr>"
    )
    for arm, t in summary["totals"].items():
        page.append(
            f'<tr><td>{labels[arm]}</td><td>{t["clear"]}</td><td>{t["style"]}</td><td>{t["structure"]}</td><td>{t["iou"]:.2f}%</td></tr>'
        )
    page.append("</table><p>")
    for i in range(1, len(labels) + 1):
        page.append(
            f'<a href="blind/sheet-{i}.png">盲评图 {i}</a> · <a href="blind/sheet-{i}.json">回执 {i}</a>　'
        )
    page.append("</p>")
    for code in TYPES:
        src = base.ROOT / (code + ".png")
        shutil.copyfile(src, root / src.name)
        name = read(root / next(iter(labels)) / code / "metrics.json")["name"]
        page.append(f"<section><h2>{code}　{html.escape(name)}</h2>")
        if special:
            page.append("<p>参考替换　" + (" + ".join(TYPES[code]) or "无，重复对照") + "</p>")
        page.append("<div>" + figure(src.name, "原图", True))
        for arm, label in labels.items():
            page.append(figure(f"{arm}/{code}/albedo.png", label))
        page.append("</div>")
        for arm, label in labels.items():
            r = results[arm][code]
            style = {"match": "符合", "mismatch": "不符", "uncertain": "不确定"}[r["style"]]
            m = read(root / arm / code / "metrics.json")
            assert edit.sha(root / arm / code / "albedo.png") == m["files"]["albedo"]
            page.append(
                f'<details><summary>{label} · {"初筛通过" if r["passed"] else "需复核"} · 风格{style} · 图 {r["sheet"]}</summary>{html.escape(r["reason"])}<p>IoU {100*m["scores"]["iou"]:.2f}%</p></details>'
            )
        page.append("</section>")
    (root / "comparison.html").write_text("".join(page) + "</html>", encoding="utf-8")
    print(summary)


if __name__ == "__main__":
    previous()
    report(ROOT)
    report(MATERIAL_ROOT)
    sheet(
        ROOT,
        ["09A9", "0B58", "0B5A"],
        [(f"4 / {v}", k) for k, v in STEPS.items()],
        "strength-phone",
    )
    sheet(
        MATERIAL_ROOT,
        ["0B58", "0B5A", "1046"],
        [("Original", ""), ("Control", "control"), ("Special", "special")],
        "sample-phone",
        320,
    )
