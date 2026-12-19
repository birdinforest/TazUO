"""Offline, phone-width audit with direct links to pairs, grids and receipts."""

import argparse
from html import escape
from pathlib import Path

from uo_sheets import read


def fmt(n):
    return format(n, ",")


def write_page(root):
    d = root / "benchmark"
    metrics = read(d / "metrics.json")
    actual, control = [metrics["cases"][k] for k in ("real", "swapped")]
    bindings = read(d / "control-bindings.json")
    tech = read(root / "sprites/report.json")
    local = read(root / "sprites-semantic-windows-v3/report.json")
    sheets = read(root / "sheets/index.json")["sheets"]
    page = """<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>其他静态 · 10 件独立验收对照</title><style>
body{background:#121a20;color:#edf0ed;font:16px/1.6 system-ui;max-width:1024px;margin:auto;padding:14px}h1{font-size:1.55rem}h2{font-size:1.25rem;margin-top:32px}
a,summary{color:#83e5cd;cursor:pointer}p{overflow-wrap:anywhere}small{color:#b8c9d0}section,article{padding:14px;margin:12px 0;background:#1c2932;border-radius:12px}
table{width:100%;font-size:.92rem;border-collapse:collapse}td,th{text-align:right;border-bottom:1px solid #43535b;padding:6px 0}td:first-child,th:first-child{text-align:left}
img{max-width:100%;display:block;margin:8px auto}button{padding:9px;border-radius:6px;border:1px solid #5c7481;background:#1c2932;color:inherit;margin:3px 4px 3px 0}button[aria-pressed=true]{background:#325e5c}
.wrap{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,360px),1fr));gap:10px}article{margin:0}strong{color:#edcc82}</style>
<small>BRITAIN　/　其他静态　/　未登记</small><h1>逐件与网格验收对照</h1>
<a href="../sprites/review.html">4× 五通道</a>　<a href="../sprites-semantic-windows-v3/review.html">本地语义复核</a>　<a href="metrics.json">Token 明细</a>"""
    page += f"<p>{escape(metrics['model'])} · 真实成品与错配对照各 10 件。逐件和网格使用相同卡片，提交前逐像素检查一致性。</p>"
    if (d / "excluded-probe.json").is_file():
        usage = read(d / "excluded-probe.json")["usage"]
        page += f"<p>另有一次连通性测试，用量 {fmt(usage['input_tokens'] + usage['output_tokens'])} Token，未计入正式对照。</p>"
    for label, res in [("真实成品", actual), ("错配对照", control)]:
        page += f"<section><h2>{label}</h2><table><tr><th>计量项</th><th>逐件</th><th>网格</th></tr>"
        for title, key in [
            ("请求", "requests"),
            ("输入", "input_tokens"),
            ("其中缓存命中", "cached_input_tokens"),
            ("未命中输入", "uncachedInputs"),
            ("输出", "output_tokens"),
            ("总 Token", "total"),
        ]:
            page += f"<tr><td>{title}</td><td>{fmt(res['single'][key])}</td><td>{fmt(res['grid'][key])}</td></tr>"
        page += f"</table><p>网格减少 {res['totalSavingsFraction']:.1%} 总 Token。</p>"
        if res is control:
            page += "<p>5 件同类换件，5 件跨类换件。没有具体预警或仅回答不确定，均按漏报计。任何具体预警都算拦截，未必找对换件原因。</p>"
            for key, t in [("single", "逐件"), ("grid", "网格")]:
                v = res[key]
                page += f"<p>{t}漏报 {len(v['missed'])}/10（{v['missRate']:.0%}）　{'、'.join(v['missed']) or '无'}</p>"
        else:
            page += "<p>成品缺少独立人工标注，未报告自然缺陷漏检率。输入包含 Codex 固定上下文和图片，输出包含推理。缓存命中计入输入一次。未换算账单金额。</p>"
        page += "</section>"
    page += '<h2>真实成品逐项复核</h2><p>左图是原图，右图是 4× 成品。点击图片查看原尺寸。</p><button data-key="all" aria-pressed="true">全部</button><button data-key="diff">两种方式意见不同</button><button data-key="miss">错配漏报</button><div class="wrap">'
    for c in tech["ids"]:

        def note(res, mode, code=c):
            f = res[mode]["flags"].get(code)
            return escape(f["reason"]) if f else "未报警"

        single, grid = [
            actual[k]["flags"].get(c, {}).get("issue") for k in ("single", "grid")
        ]
        diff = int(single != grid)
        miss = int(any(c in control[k]["missed"] for k in ("single", "grid")))
        g = next(x["file"] for x in sheets if c in x["ids"])
        tech_notes = "、".join(tech["checks"][c]["warnings"]) or "无技术预警"
        page += f"""<article data-diff="{diff}" data-miss="{miss}"><b>{c}　{escape(local["items"][c]["name"])}</b>
<a href="../sheets/{c}.png"><img loading="lazy" alt="{c} 原图与成品" src="../sheets/{c}.png"></a>
<p><small>逐件</small>　{note(actual, "single")}</p><p><small>网格</small>　{note(actual, "grid")}</p>
<strong>{escape(tech_notes)}</strong><p><a href="../sheets/{g}">查看网格</a>　<a href="real/single/{c}.json">逐件回执</a>　<a href="real/grid/{Path(g).stem}.json">网格回执</a></p>
<details><summary>隔离对照 · 右图换成 {bindings[c]}</summary><a href="controls/{c}.png"><img loading="lazy" alt="错配对照" src="controls/{c}.png"></a>
<p>逐件　{note(control, "single")}</p><p>网格　{note(control, "grid")}</p></details></article>"""
    page += """</div><p id="empty" hidden>本次没有符合该筛选条件的物品。</p><script>for(let b of document.querySelectorAll('button'))b.onclick=()=>{for(let t of document.querySelectorAll('button'))t.setAttribute('aria-pressed',String(t===b)); for(let a of document.querySelectorAll('article'))a.hidden=b.dataset.key!=='all'&&a.dataset[b.dataset.key]!=='1';document.querySelector('#empty').hidden=!!document.querySelector('article:not([hidden])')}</script></html>"""
    (d / "review.html").write_text(page, encoding="utf8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("root", type=Path)
    write_page(cli.parse_args().root)
