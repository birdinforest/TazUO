"""Create a pinned review on the household PC15 service, using its existing decision protocol."""

import argparse
import fcntl
import html
import json
import shutil

import numpy as np
from city import CITY, INV, g, read
from native_color import validate
from PIL import Image

# isort: split
# Import after city initializes the repository tool path.
import uo_pc15 as pc

TITLE = "不列颠城 · 原画去光重建 v3 · 原生锁色"
HEADER = """<!doctype html><html lang=zh><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>不列颠 · 原画去光重建</title><style>
body{font:16px/1.55 system-ui;margin:auto;padding:18px;max-width:1060px;background:#111b23;color:#ece7d9}figure{margin:0}figcaption,p{color:#c0ced2}figure,section{padding:10px}img{width:100%;object-fit:contain;max-height:460px;background:#283640}main{display:grid;grid-template-columns:1fr 1fr;gap:8px}a,h2{color:#edcf89}h1{font-size:1.55rem}h2{font-size:1.15rem}a{overflow-wrap:anywhere}section{margin:12px 0;background:#192931;border-radius:12px}a img{display:block}small{color:#bed2d5}
@media(max-width:600px){main{grid-template-columns:1fr}body{padding:10px}img{max-height:340px}}
</style>"""
NOTES = {
    "17F3": "透明光源。原图完全透明，逐像素保留无色覆盖，预览空白正常。",
    "3400": "魔法暗区遮罩，保留原生覆盖与染色。",
    "576F": "暗区遮罩，保留原生菱形和暗色值。",
    "6519": "刷怪标记，保留技术标记，不绘制可见装饰。",
}


def encoded(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True).encode()


def figure(label, url):
    return f'<figure><figcaption>{html.escape(label)}</figcaption><a href="{url}"><img loading="lazy" alt="{html.escape(label)}" src="{url}"></a></figure>'


def copy(source, dest):
    if dest.exists():
        if pc.digest(dest.read_bytes()) != pc.digest(source.read_bytes()):
            raise ValueError(f"Changed: {dest}")
        return
    shutil.copyfile(source, dest)


def prepare(record, *, city=CITY, verify=validate):
    # The PC15 registrar only accepts frozen local receipts under its own T5 root.
    root = g.ensure_art_dir(pc.OUT / ("relight-" + record["assetsSHA"][:16]))
    sprites = root / "sprites"
    for sub in ["input", "4x"]:
        (sprites / sub).mkdir(parents=True, exist_ok=True)
    checks = {}
    metadata = {}
    rows = {
        r["graphic"]: r
        for r in read(INV)["scans"]["base"]["city"]["rows"]
        if r["kind"] == "static"
    }
    for item in record["items"]:
        c = item["id"]
        tile = item["tile"]
        copy(city / (c + ".png"), sprites / "input" / (c + ".png"))
        meta = metadata[c] = {
            "name": rows[c]["name"],
            "sourceSize": [tile["width"], tile["height"]],
        }
        assert list(Image.open(city / (c + ".png")).size) == meta["sourceSize"]
        hashes = {}
        for role in pc.CHANNELS:
            name = f"{c}-{role}.png"
            src = city / "candidate" / name
            hashes[role] = item["sha256"][name]
            if pc.digest(src.read_bytes()) != hashes[role]:
                raise ValueError(name)
            copy(src, sprites / "4x" / ((c + ".png") if role == "albedo" else name))
        metrics, color = verify(
            np.asarray(Image.open(sprites / "input" / (c + ".png"))),
            np.asarray(Image.open(sprites / "4x" / (c + ".png"))),
        )
        assert color == item["nativeColor"]
        assert (
            metrics == item["edgeChecks"]
            and not metrics["isolated"]
            and not metrics["magenta"]
        )
        flags = []
        if c in NOTES:
            flags.append(NOTES[c])
        elif item.get("projectionIoU", color.get("iou", 1)) < 0.8:
            flags.append("母图与原生投影差异较大，重点核对形体。")
        if c in ("1564", "1E79"):
            flags.append("已登记邻件仅用于原生定位，未替换。")
        if metrics["suspects"]:
            flags.append(
                f"有 {metrics['suspects']} 个连续亮部候选像素，请核对材质反光。"
            )
        checks[c] = {
            "sha256": hashes.pop("albedo"),
            "material": tile["material"],
            "channels": hashes,
            "archiveFaceNormals": tile["faceNormals"],
            "warnings": flags,
        }
    pc.write(sprites / "input/metadata.json", metadata)
    pc.write(sprites / "report.json", {"checks": checks})
    return root


def scenes(files):
    scene = CITY / "scenes"
    stats = read(scene / "coverage.json")
    title = (
        HEADER
        + "<h1>城内实机抽查</h1><p>离线 TazUO · Map 1 · 2304 × 960 · 0.50 倍。对照原生与本批候选，周围物件保留原生。金线依据独立黑白探针帧标出候选响应区域，动态物也可能影响范围。地图遮挡、服务器物件与透明光源均可能使目标不可见。机位抽查不代表逐件实机验收。</p>"
    )
    for i, s in enumerate(stats):
        title += f"<section><h2>{i + 1:02}　机位 {s['position']}</h2><main>"
        for tag, name in [
            ("before", "原生 · 正午"),
            ("after", "本批 · 正午"),
            ("marked", "探针标注"),
            ("midnight", "本批 · 午夜"),
        ]:
            file = f"{tag}-{i}.jpg"
            files[".reports/" + file] = scene / file
            title += figure(name, file)
        title += "</main></section>"
    files[".reports/scenes.html"] = (title + "</html>").encode()


def page(k, group, files):
    imgs = []
    if k in NOTES:
        imgs = [
            ("原生功能图", CITY / (k + ".png")),
            ("4× 保真覆盖", CITY / "candidate" / f"{k}-albedo.png"),
        ]
        detail = NOTES[k]
    else:
        folder = CITY / k
        imgs = [
            ("原生摆位", folder / "native.png"),
            ("落盘复拼", folder / "reassembled.png"),
            ("参考切片", folder / "region.png"),
            ("去光灰度纹理", folder / "reflectance.png"),
            ("PC26 母图 · 色键底", folder / group[0]["variant"] / "master.png"),
            ("中间稿 · 去底，未锁色", folder / "unlit-4x.png"),
        ]
        detail = (
            "颜色和轮廓取自原生 MUL。可见区域每种原生 RGB 的使用次数都为原图的 16 倍，保持灰度染色区，原画只提供灰度纹理参考。光照贴图为估算。母图原始轮廓与原生占位重合度 %.1f%%，此值用于辅助定位，不是画质评分。"
            % (100 * group[0]["projectionIoU"])
        )
    title = HEADER + f"<h1>制作记录　{k}</h1><p>{html.escape(detail)}</p><main>"
    for label, src in imgs:
        dest = k + "-" + src.name
        files[".reports/" + dest] = src
        title += figure(label, dest)
    title += "</main>"
    for r in group:
        title += f"<section><h2>0x{r['id']}</h2>摆位与 Hue {r['sample']['xyzHue']} · 原生调色板 {r['nativeColor']['paletteSize']} 色 · 颜色占比一致 · 边界孤立亮点 {r['edgeChecks']['isolated']} · 色键残留 {r['edgeChecks']['magenta']}</section>"
    file = k + ".html"
    files[".reports/" + file] = (title + "</html>").encode()
    return file


def colors(files, record):
    # Older HD files are only read here, after the new pack has been sealed.
    older = CITY.with_name("relight-city")
    previous = {i["id"]: i for i in read(older / "record.json")["items"]}
    rows = []
    for r in record["items"]:
        code = r["id"]
        src = CITY / (code + ".png")
        name = code + "-albedo.png"
        old = older / "candidate" / name
        new = CITY / "candidate" / name
        if g.sha(old.read_bytes()) != previous[code]["sha256"][name]:
            raise ValueError("Changed comparison " + code)
        if g.sha(src.read_bytes()) != g.sha((older / src.name).read_bytes()):
            raise ValueError("Different original " + code)
        native = np.array(Image.open(src))
        v = np.array(Image.open(old))

        def mean(im):
            mask = im[:, :, 3].astype(float)
            return (im[:, :, :3] * mask[:, :, None]).sum((0, 1)) / max(1, mask.sum())

        a, b = mean(native), mean(v)
        change = float(abs(a - b).max())
        group = r["group"]
        section = f'<section id="g{code}"><h2><a href="{group}.html">0x{code} · 制作记录</a></h2><div class="trio">'
        for key, label, path, avg in [
            ("mul", "原图", src, a),
            ("old", "上版", old, b),
            ("locked", "本版", new, mean(np.array(Image.open(new)))),
        ]:
            file = code + "-" + key + ".png"
            files[".reports/" + file] = path
            value = (
                " ".join(str(round(c)) for c in avg)
                if native[:, :, 3].any()
                else "透明"
            )
            section += f'<figure><figcaption>{label}<br><small>{value}</small></figcaption><a href="{file}"><img loading="lazy" alt="{label} {code}" src="{file}"></a></figure>'
        section += "</div></section>"
        rows.append((-change, code, section))
    title = (
        HEADER
        + """<style>.trio{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:4px}.trio figure{padding:0}.trio img{height:clamp(150px,44vw,350px)}.trio figure:first-child img{image-rendering:pixelated}small{font-size:clamp(10px,3vw,15px)}section:target{outline:1px solid}</style>
    <h1>不列颠城 · 原生锁色</h1><p>先看上一版偏色最大的素材。数字为透明度加权的平均 RGB，点图看原尺寸。新版保留原图每种颜色的比例，允许同色区内的明暗细节移动。染色和场景光照请看<a href="scenes.html">实机对比</a>。可用浏览器在页面中查找 ID。</p>"""
    )
    files[".reports/colors.html"] = (
        title + "".join(row[2] for row in sorted(rows)) + "</html>"
    ).encode()


def bundle(record, root, *, title=TITLE, custom_reports=None):
    files = {}
    items = {}
    local = {}
    generation = {}
    groups = {}
    for r in record["items"]:
        groups.setdefault(r.get("group", r["id"]), []).append(r)
    if custom_reports:
        pages, intro = custom_reports(files, record)
    else:
        scenes(files)
        pages = ["colors.html", "scenes.html"]
        colors(files, record)
    for k, group in groups.items():
        report = k + ".html" if custom_reports else page(k, group, files)
        pages.append(report)
        for r in group:
            c = r["id"]
            item, paths, hashes, revision, warnings = pc.candidate(root, c, {})
            images = [{"label": "原图", "file": "original.png", "pixelated": True}]
            images.extend(
                {"label": label, "file": f"{c}-{role}.png"}
                for role, label in pc.CHANNELS.items()
            )
            meta = dict(
                item,
                id=c,
                status="pending",
                note=" · ".join([record["workflow"], *warnings]),
                images=images,
            )
            files[f"statics/{c}/meta.json"] = encoded(meta)
            for name, src in paths.items():
                files[f"statics/{c}/{name}"] = src
            links = [
                {
                    "label": "深浅底对照" if custom_reports else "制作与复拼",
                    "path": report,
                }
            ]
            items[c] = {"revision": revision, "hashes": hashes, "reports": links}
            local[c] = {"revision": revision, "folder": "."}
            generation[c] = {
                "stage": "功能图保真"
                if c in NOTES
                else ("母图轮廓重建" if custom_reports else "独立重绘"),
                "profile": title,
                "promptId": r.get("pc26"),
                "fileTime": pc.melbourne_time(
                    paths[f"{c}-albedo.png"].stat().st_mtime_ns // 1000000
                ),
            }
    pid = "uo-hd-" + pc.digest(encoded([title, items]))[:16]
    count = len(items)
    files[".reports/index.html"] = pc.index(
        pages,
        [],
        intro
        if custom_reports
        else f"本批 {count} 件，含 4 张功能图。点 colors.html 比较原图、上一版和本版。点 scenes.html 查看 16 个实机机位，点各组编号查看母图、原生摆位与分切结果。",
    )
    files[".uo.json"] = encoded(
        {
            "items": items,
            "pages": len(pages),
            "source": root.name,
            "workflow": title,
            "generation": generation,
        }
    )
    return pid, files, {"root": str(root), "items": local, "pages": len(pages)}


def publish(pid, files, receipt, *, city=CITY, title=TITLE):
    g.ensure_art_dir(pc.LOCAL)
    target = pc.LOCAL / (pid + ".json")
    if not target.exists():
        count = len(receipt["items"])
        result = pc.upload(files, pid, title + f" · {count} 件")
        if result != {"count": count, "pages": receipt["pages"]}:
            raise ValueError(result)
        with (pc.LOCAL / ".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if not target.exists():
                pc.write(target, receipt)
    elif read(target)["items"] != receipt["items"]:
        raise ValueError("Changed project receipt")
    url = pc.HOME + "/p/" + pid
    pc.write(
        city / "publication.json",
        {
            "id": pid,
            "url": url,
            "count": len(receipt["items"]),
            "pages": receipt["pages"],
        },
    )
    print(url, flush=True)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--publish", action="store_true")
    a.add_argument("--prepare", action="store_true")
    args = a.parse_args()
    rec = read(CITY / "record.json")
    assert sorted(r["id"] for r in rec["items"]) == read(CITY / "plan.json")["ids"]
    target = prepare(rec)
    print("pinned", target, flush=True)
    if not args.prepare:
        pid, files, receipt = bundle(rec, target)
        print(pid, len(files), len(receipt["items"]), receipt["pages"], flush=True)
        if args.publish:
            publish(pid, files, receipt)
