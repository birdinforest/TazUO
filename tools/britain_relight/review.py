"""Draw QA callouts around visible pixels, using independent probe captures for localization."""

import cv2 as cv
import numpy as np
from export import OUT, ROOT, ensure_art_dir, load, sha, write
from PIL import Image, ImageDraw, ImageFont
from probe import cams, colors

qa = ensure_art_dir(OUT / "qa")
# Region of interest deliberately isolates one placement or a connected group.
entries = {
    "0E77": (
        "码头木桶",
        "dock",
        (804, 210, 988, 383),
        "看桶口、箍带和左侧轮廓。右上方相邻木桶是另一个 ID。",
    ),
    "3A97": (
        "广场手推车",
        "plaza",
        (559, 277, 790, 474),
        "看轮辐镂空、把手与地面的位置，以及绿布是否抢眼。",
    ),
    "0862": (
        "围栏转角",
        "yard",
        (972, 319, 1091, 495),
        "兵器架后方的转角。检查斜撑和横杆是否断开。",
    ),
    "0863": (
        "围栏横段",
        "yard",
        (1110, 57, 1280, 237),
        "相同 ID 在上段重复。检查横杆共边。",
    ),
    "0864": (
        "围栏侧段",
        "yard",
        (1159, 139, 1309, 324),
        "检查转向后的高度、底部接地及缝隙。",
    ),
    "0865": (
        "围栏立柱",
        "yard",
        (1087, 50, 1234, 209),
        "只看最左侧细柱，旁边的横段属于另一 ID。",
    ),
    "0597": (
        "蓝灰屋瓦",
        "plaza",
        (1230, 29, 2160, 735),
        "只替换左坡的一部分。检查与原瓦的接缝、重复纹理和染色。",
    ),
    "0064": (
        "石砌基座",
        "house",
        (774, 603, 1334, 898),
        "检查水池边及墙根的重复石缝、转角和石面明暗。",
    ),
}


def font(size):
    return ImageFont.truetype("/System/Library/Fonts/STHeiti Medium.ttc", size)


def path(tag, scene, time="day"):
    return qa / f"{tag}-{scene}-{time}.png"


def mask(code, scene, box):
    def read(tag):
        return np.array(Image.open(path(tag, scene)).crop(box), np.int16)

    delta = read("hue" if code == "0597" else "mask") - read("dark")
    if code == "0597":
        visible = (delta.max(2) > 42) & (delta[:, :, 2] > 20)
    else:
        visible = np.where(
            np.array(colors[code]) > 0, delta > 80, np.abs(delta) < 42
        ).all(2)
    _n, labels, stats, _ = cv.connectedComponentsWithStats(visible.astype("uint8"))
    filtered = np.flatnonzero(stats[1:, 4] > 20) + 1
    return np.isin(labels, filtered).astype("uint8")


def make():
    rec = load(OUT / "record.json")
    rows = {r["id"]: r for r in rec["items"]}
    install = ROOT / "bin/relight-qa/p48art-bin"
    dest = install / "Data/WorldMaterials/SkaraHD"
    assert sha((dest / "world-statics.json").read_bytes()) == rec["manifestSHA"]
    for row in rows.values():
        for name, digest in row["sha256"].items():
            assert sha((dest / name).read_bytes()) == digest
    details = {}
    for code, (name, scene, box, tip) in entries.items():
        m = mask(code, scene, box)
        count = int(m.sum())
        print(code, count, cv.boundingRect(m))
        assert count > 50
        x, y, w, h = cv.boundingRect(m)
        details[code] = {
            "scene": scene,
            "box": box,
            "probePixels": count,
            "visibleBounds": [x + box[0], y + box[1], w, h],
            "note": tip,
        }
        for time in ["day", "night"]:
            im = Image.open(path("live", scene, time)).crop(box).convert("RGB")
            orig = Image.open(path("base2", scene, time)).crop(box).convert("RGB")
            previous = (
                Image.open(
                    OUT.with_name("relight-pilot") / "qa" / f"live-{scene}-{time}.png"
                )
                .crop(box)
                .convert("RGB")
            )
            previous.save(qa / f"{code}-previous-{time}.png")
            k = max(2, round(im.width / 160))
            ring = cv.dilate(m, np.ones((2 * k + 3, 2 * k + 3), np.uint8)) - cv.dilate(
                m, np.ones((k + 1, k + 1), np.uint8)
            )
            marked = im.copy()
            marked.paste((255, 211, 82), mask=Image.fromarray(ring * 255))
            for key, img in [("mark", marked), ("before", orig), ("after", im)]:
                img.save(qa / f"{code}-{key}-{time}.png")
    # Leave the actual edge pixels unobstructed on the comparison sheet.
    for time in ("day", "night"):
        sheet = Image.new("RGB", (820, 1270), "#10191e")
        pen = ImageDraw.Draw(sheet)
        pen.text(
            (22, 16),
            "原画去光重建    /    " + ("正午" if time == "day" else "午夜"),
            font=font(33),
            fill="#fff3d4",
        )
        pen.text(
            (22, 68),
            "上批实机                                   重新生成后",
            font=font(26),
            fill="#edcf8a",
        )
        for code, box, top in [
            ("0E77", (859, 241, 936, 353), 118),
            ("3A97", (589, 303, 765, 449), 499),
            ("0863", (1132, 73, 1271, 230), 879),
        ]:
            title, scene, _, _ = entries[code]
            pen.text(
                (22, top), "0x" + code + "   " + title, font=font(26), fill="#b6cfd3"
            )
            for i, folder in enumerate([OUT.with_name("relight-pilot"), OUT]):
                frame = Image.open(folder / "qa" / f"live-{scene}-{time}.png").crop(box)
                scale = min(383 // frame.width, 330 // frame.height)
                frame = frame.resize(
                    (frame.width * scale, frame.height * scale),
                    Image.Resampling.NEAREST,
                )
                sheet.paste(
                    frame,
                    (207 + 403 * i - frame.width // 2, top + 206 - frame.height // 2),
                )
        sheet.save(qa / f"edge-{time}.png")
    rec["visibility"] = details
    rec["camera"] = cams
    rec["build"] = {
        s: sha((install / s).read_bytes())
        for s in ["TazUO.dll", "ClassicUO.Renderer.dll"]
    }
    rec["captures"] = {
        p.name: sha(p.read_bytes())
        for p in qa.glob("*.png")
        if p.name.split("-")[0] in ["base2", "live", "mask", "dark", "hue"]
    }
    write(OUT / "record.json", rec)
    for time in ("day", "night"):
        for num, codes in enumerate(
            [["0E77", "3A97", "0597", "0064"], ["0862", "0863", "0864", "0865"]]
        ):
            board = Image.new("RGB", (800, 1400), "#111920")
            dr = ImageDraw.Draw(board)
            dr.text(
                (25, 18),
                ("广场与码头" if num == 0 else "铁匠铺围栏")
                + "   /   "
                + ("正午" if time == "day" else "午夜"),
                font=font(36),
                fill="#fff3d4",
            )
            dr.text(
                (26, 75),
                "左  原生实机                 右  新素材实机 · 金线标出可见区",
                font=font(24),
                fill="#c0ced2",
            )
            for ix, code in enumerate(codes):
                y = 127 + ix * 318
                dr.text(
                    (26, y),
                    "0x" + code + "   " + entries[code][0],
                    font=font(29),
                    fill="#f2ce7c",
                )
                for col, kind in enumerate(("before", "mark")):
                    image = Image.open(qa / f"{code}-{kind}-{time}.png")
                    scale = min(372 / image.width, 251 / image.height)
                    image = image.resize(
                        (round(image.width * scale), round(image.height * scale)),
                        Image.Resampling.LANCZOS,
                    )
                    board.paste(
                        image,
                        (
                            205 + 390 * col - image.width // 2,
                            y + 171 - image.height // 2,
                        ),
                    )
            board.save(qa / f"board-{num}-{time}.jpg", quality=96, subsampling=0)


if __name__ == "__main__":
    make()
