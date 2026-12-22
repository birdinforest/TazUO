"""Phone-readable v4 comparison pages attached to the ordinary PC15 review."""

import argparse

from city_review import HEADER, bundle, figure, prepare, publish
from contours import PILOT, ROOT, TEST, TITLE, read, validate
from PIL import Image

LABELS = [
    "天平",
    "双刃斧",
    "手推车",
    "骑士盔甲架",
    "木桶盖",
    "船桨",
    "工匠工具",
    "鲁特琴",
    "工具桶",
    "鱼桶",
    "柠檬箱",
    "灯笼",
    "板甲头盔",
]
TOP = (
    HEADER
    + """<style>figure{padding:0}img{max-height:none;display:block;margin:8px auto}summary{cursor:pointer;color:#edcf89}nav{display:flex;flex-wrap:wrap;gap:12px}section:target{outline:1px solid #edcf89}section{scroll-margin-top:12px}small{font-variant-numeric:tabular-nums}</style><nav><a href="edges.html">深浅底</a><a href="edges.html#test">另测 10 件</a><a href="scenes.html">客户端陈列与原地图</a></nav>"""
)


def reports(files, record):
    items = record["items"]
    assert [r["id"] for r in items] == PILOT + TEST
    out = ROOT / "display"
    proof = read(out / "verification.json")
    assert (
        set(proof["responses"]) == set(PILOT + TEST)
        and min(proof["responses"].values()) > 0
    )
    scenes = (
        TOP
        + """<h1>不列颠 · 客户端实拍</h1><p>独立离线客户端，地图 1，缩放 0.50。陈列区临时移除遮挡物并放置 13 件，关闭染色。灯笼仅展示 5778 静帧，手推车与盔甲架略抬高以避开地块遮挡。金线来自黑白探针。图像可点开看原尺寸。</p>"""
    )
    for name, label in [
        ("marked", "v4 · 编号标记"),
        ("live", "v4 · 正午"),
        ("v3", "v3 · 正午"),
        ("base", "原生 · 正午"),
        ("night", "v4 · 午夜"),
    ]:
        path = out / f"{name}-clip.png"
        Image.open(out / f"{name}.png").crop((560, 56, 1744, 944)).save(path)
        files[".reports/" + path.name] = path
        scenes += figure(label, path.name)
    scenes += "<h2>原地图抽查</h2><p>以下为未改动地图的自然摆位。原生与 v4 同机位局部，保留原有染色与遮挡。鱼桶为服务端摆放，离线不可见。灯笼正常切帧时未验证其余两帧。</p>"
    edges = (
        TOP
        + """<h1>v4 · 轮廓与配色</h1><p>左列 v3，右列 v4。上排深底，下排浅底。点图查看原尺寸。颜色仅取原生 MUL，母图提供覆盖率和纹理。误差按可见面积加权，取 RGB 三通道均值差的最大值，范围 0 至 255。</p><h2>先行实验 · 3 件</h2>"""
    )
    pages = ["edges.html", "scenes.html"]
    for i, (item, label) in enumerate(zip(items, LABELS, strict=True)):
        code = item["id"]
        if i == 3:
            edges += '<h2 id="test">扩展测试 · 10 件</h2>'
        name = code + "-proof.png"
        files[".reports/" + name] = ROOT / code / "proof.png"
        stats = item["nativeColor"]
        note = {
            "5778": "仅核验 0x5778 静帧，不含 5779、577A。",
            "4CCF": "离线陈列摆放，未连接服务器。",
            "1EBC": "重点检查工具间隙和细杆。",
            "13FB": "使用 b 轮高清母图，避开 c 轮自带的阶梯形黑底。",
        }.get(code, "")
        card = f'<section id="g{code}"><h2>{code}　{label}</h2>{figure("v3　／　v4", name)}<p>{note}</p><small>原色 {stats["colors"]} / {stats["originalColors"]}　均值差 {stats["maxMeanDelta"]:.4f}<br>半透明像素 {stats["soft"]}　孤立亮点 {item["edgeChecks"]["isolated"]}</small></section>'
        edges += card
        pages.append(code + ".html")
        files[".reports/" + code + ".html"] = (TOP + card + "</html>").encode()
        if code in ("4CCF", "5778"):
            continue
        d = ROOT / "scenes"
        a, b = [read(d / f"{tag}-{i}.json") for tag in ("base", "live")]
        assert a["pose"] == b["pose"] and a["graphic"] == b["graphic"] == code
        scenes += f"<section><h2>{code}　{label}</h2><main>"
        for tag, t in (("base", "原生"), ("live", "v4")):
            path = d / f"{code}-{tag}.png"
            Image.open(d / f"{tag}-{i}.png").crop((940, 50, 1364, 510)).save(path)
            files[".reports/" + path.name] = path
            scenes += figure(t, path.name)
        scenes += "</main></section>"
    files[".reports/edges.html"] = (edges + "</html>").encode()
    files[".reports/scenes.html"] = (scenes + "</html>").encode()
    return (
        pages,
        "点 edges.html 查看 3 件先行实验及 10 件扩展测试，scenes.html 查看原生、v3 和 v4 实机陈列。",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--publish", action="store_true")
    args = p.parse_args()
    record = read(ROOT / "record.json")
    root = prepare(record, city=ROOT, verify=validate)
    pid, files, receipt = bundle(record, root, title=TITLE, custom_reports=reports)
    print(pid, len(files), len(receipt["items"]))
    if args.publish:
        publish(pid, files, receipt, city=ROOT, title=TITLE)
