"""Extract native painted cells for an offline 0x1718 side-walk review page."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw


GRAPHIC = "0x1718"
BOARD_ID = "0x1718-paint-001"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rounded(value: float) -> int:
    return math.floor(value + .5)


def build(root: Path) -> None:
    plan = json.loads((root / "board-plan.json").read_text())
    board = next(entry for entry in plan["boards"] if entry["boardId"] == BOARD_ID)
    log = json.loads((root / "generation-log.json").read_text())
    record = next(entry for entry in log["boards"] if entry["boardId"] == BOARD_ID)
    board_path = root / board["paintedBoard"]
    if sha(board_path) != record["paintedSha256"]:
        raise ValueError("Painted board differs from its generation record")
    with Image.open(board_path) as source:
        painted = source.convert("RGBA")
    if painted.width != painted.height:
        raise ValueError("Painted board is not square")
    scale = painted.width / 1024
    density = 9 * scale
    four_from_native = 4 / density
    cells = sorted((cell for cell in board["cells"]
                    if cell["group"] == 0 and cell["direction"] == 2),
                   key=lambda cell: cell["frame"])
    if [cell["frame"] for cell in cells] != list(range(10)):
        raise ValueError("Expected all ten side-walk poses on the painted board")
    out = root / "review/direct-board-test"
    frames = out / "frames"
    frames.mkdir(parents=True, exist_ok=True)
    rows = []
    board_pixels = np.asarray(painted)
    for cell in cells:
        x, y, width, height = cell["crop"]
        if width != cell["width"] * 9 or height != cell["height"] * 9:
            raise ValueError(f"Painted crop geometry changed: {cell['frame']}")
        # The old source-sized plan crop clips the newly painted brim and
        # crown. Locate the whole hat inside its 256x256 board slot, then crop
        # original RGBA bytes without changing any pixels or alpha values.
        slot_x, slot_y = x // 256, y // 256
        slot_left, slot_top = rounded(slot_x * 256 * scale), rounded(slot_y * 256 * scale)
        slot_right = rounded((slot_x + 1) * 256 * scale)
        slot_bottom = rounded((slot_y + 1) * 256 * scale)
        alpha = board_pixels[slot_top:slot_bottom, slot_left:slot_right, 3]
        count, _, stats, _ = cv2.connectedComponentsWithStats((alpha > 32).astype(np.uint8), 8)
        if count < 2:
            raise ValueError(f"No painted hat in slot for frame {cell['frame']}")
        hat = stats[1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))]
        if hat[cv2.CC_STAT_AREA] < 1000:
            raise ValueError(f"Painted hat is unexpectedly small: {cell['frame']}")
        padding = 6
        left = max(slot_left, slot_left + int(hat[cv2.CC_STAT_LEFT]) - padding)
        top = max(slot_top, slot_top + int(hat[cv2.CC_STAT_TOP]) - padding)
        right = min(slot_right, slot_left + int(hat[cv2.CC_STAT_LEFT] + hat[cv2.CC_STAT_WIDTH]) + padding)
        bottom = min(slot_bottom, slot_top + int(hat[cv2.CC_STAT_TOP] + hat[cv2.CC_STAT_HEIGHT]) + padding)
        name = f"{GRAPHIC}-g00-d2-f{cell['frame']:02d}-paint-native.png"
        dest = frames / name
        native = painted.crop((left, top, right, bottom))
        native.save(dest, optimize=True)
        four_name = f"{GRAPHIC}-g00-d2-f{cell['frame']:02d}-paint-4x-lanczos.png"
        four_dest = out / "frames-4x-lanczos" / four_name
        four_dest.parent.mkdir(exist_ok=True)
        four = native.resize((rounded(native.width * four_from_native),
                              rounded(native.height * four_from_native)),
                             Image.Resampling.LANCZOS)
        four.save(four_dest, optimize=True)
        rows.append({
            "group": 0, "direction": 2, "frame": cell["frame"],
            "file": f"frames/{name}", "sha256": sha(dest),
            "nativeCrop": [left, top, right - left, bottom - top],
            "lanczos4x": {"file": f"frames-4x-lanczos/{four_name}",
                          "size": list(four.size), "sha256": sha(four_dest)},
            "planCrop": cell["crop"],
            "sourceSize": [cell["width"], cell["height"]],
            "centerX": cell["centerX"], "centerY": cell["centerY"],
            "position": [left - x * scale - cell["centerX"] * density,
                         top - y * scale - (cell["height"] + cell["centerY"]) * density],
            "legacy2x": f"../../0x1718/frames-2x/group-00/direction-2/"
                         f"{GRAPHIC}-g00-d2-f{cell['frame']:02d}.png",
        })

    min_x = min(row["position"][0] for row in rows)
    min_y = min(row["position"][1] for row in rows)
    max_x = max(row["position"][0] + row["nativeCrop"][2] for row in rows)
    max_y = max(row["position"][1] + row["nativeCrop"][3] for row in rows)
    padding = 18
    stage = [math.ceil(max_x - min_x) + 2 * padding,
             math.ceil(max_y - min_y) + 2 * padding]
    for row in rows:
        row["stagePosition"] = [rounded(row["position"][0] - min_x) + padding,
                                rounded(row["position"][1] - min_y) + padding]
        row["legacyStagePosition"] = [rounded(-row["centerX"] * density - min_x) + padding,
                                      rounded(-(row["sourceSize"][1] + row["centerY"]) * density - min_y) + padding]
        row["legacyScale"] = density / 2

    manifest = {
        "graphic": GRAPHIC, "animation": "group-00/direction-2", "frameCount": 10,
        "board": board["paintedBoard"], "boardSha256": sha(board_path),
        "boardSize": list(painted.size), "planSize": [1024, 1024],
        "sourcePixelToBoardPixel": density, "stageSize": stage,
        "lanczos4xScaleFromNative": four_from_native,
        "extraction": "largest painted component locates a padded native crop within each board slot; original RGBA cropped unchanged, with no resize, source mask, or frame synthesis",
        "fourXDerivation": "direct alpha-aware Lanczos resize from each native RGBA crop to four pixels per source logical pixel; full painted silhouette retained",
        "destination": "offline review only; not installed into game assets",
        "review": {"still": "frame-00-native-4x-2x.png",
                   "animation": "walk-native-4x-2x.apng"},
        "frames": rows,
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    template = Path(__file__).with_name("hat-direct-board-test-template.html").read_text()
    (out / "index.html").write_text(template.replace("__INLINE_MANIFEST__", json.dumps(manifest)))

    # One lossless static index makes all ten unmodified board crops inspectable.
    sheet = Image.new("RGB", (stage[0] * 5, (stage[1] + 24) * 2), (35, 45, 56))
    draw = ImageDraw.Draw(sheet)
    for row in rows:
        index = row["frame"]
        image = Image.open(out / row["file"]).convert("RGBA")
        tile = Image.new("RGBA", tuple(stage), (35, 45, 56, 255))
        tile.alpha_composite(image, tuple(row["stagePosition"]))
        sheet.paste(tile.convert("RGB"), ((index % 5) * stage[0], (index // 5) * (stage[1] + 24) + 24))
        draw.text(((index % 5) * stage[0] + 8,
                   (index // 5) * (stage[1] + 24) + 5), f"frame {index:02d}", fill="white")
    sheet.save(out / "ten-native-cells.png", optimize=True)

    # Lossless offline playback mirrors the page's default 55% transition.
    # It is a review preview; every extracted source PNG remains untouched.
    aligned = []
    for row in rows:
        tile = Image.new("RGBA", tuple(stage))
        tile.alpha_composite(Image.open(out / row["file"]).convert("RGBA"),
                             tuple(row["stagePosition"]))
        aligned.append(np.asarray(tile).astype(np.float32) / 255)
    preview = []
    background = np.array([37, 47, 58], np.float32) / 255
    for index in range(len(rows)):
        for step in range(6):
            phase = step / 6
            position = np.clip((phase - .45) / .55, 0, 1)
            weight = position * position * (3 - 2 * position)
            first, second = aligned[index], aligned[(index + 1) % len(rows)]
            coverage = (1 - weight) * first[..., 3:] + weight * second[..., 3:]
            premultiplied = ((1 - weight) * first[..., :3] * first[..., 3:] +
                             weight * second[..., :3] * second[..., 3:])
            rgb = premultiplied + (1 - coverage) * background
            preview.append(Image.fromarray(np.clip(rgb * 255, 0, 255).astype(np.uint8), "RGB"))
    preview[0].save(out / "walk-native-smooth.apng", format="PNG", save_all=True,
                    append_images=preview[1:], duration=17, loop=0, disposal=0, blend=0)

    # Compare at an equal displayed size. Upscaling happens only in review
    # canvases; the 4x PNGs on disk remain their native Lanczos output.
    variants = {"Native board": aligned, "Lanczos 4x": [], "Current 2x": []}
    for row in rows:
        native_size = tuple(row["nativeCrop"][2:])
        four = Image.open(out / row["lanczos4x"]["file"]).convert("RGBA")
        four = four.resize(native_size, Image.Resampling.LANCZOS)
        tile = Image.new("RGBA", tuple(stage))
        tile.alpha_composite(four, tuple(row["stagePosition"]))
        variants["Lanczos 4x"].append(np.asarray(tile).astype(np.float32) / 255)
        legacy = Image.open(out / row["legacy2x"]).convert("RGBA")
        legacy = legacy.resize((rounded(legacy.width * row["legacyScale"]),
                                rounded(legacy.height * row["legacyScale"])),
                               Image.Resampling.LANCZOS)
        tile = Image.new("RGBA", tuple(stage))
        tile.alpha_composite(legacy, tuple(row["legacyStagePosition"]))
        variants["Current 2x"].append(np.asarray(tile).astype(np.float32) / 255)

    def display(first: np.ndarray, second: np.ndarray, weight: float,
                background_rgb: np.ndarray) -> Image.Image:
        coverage = (1 - weight) * first[..., 3:] + weight * second[..., 3:]
        premultiplied = ((1 - weight) * first[..., :3] * first[..., 3:] +
                         weight * second[..., :3] * second[..., 3:])
        rgb = premultiplied + (1 - coverage) * background_rgb
        return Image.fromarray(np.clip(rgb * 255, 0, 255).astype(np.uint8), "RGB")

    labels = tuple(variants)
    deviations = {}
    for label in ("Lanczos 4x", "Current 2x"):
        per_frame = []
        for index in range(len(rows)):
            visible = variants["Native board"][index][..., 3] > 32 / 255
            original = np.asarray(display(variants["Native board"][index],
                                          variants["Native board"][index], 0, background),
                                  dtype=np.float32)
            candidate = np.asarray(display(variants[label][index], variants[label][index],
                                           0, background), dtype=np.float32)
            per_frame.append(float(np.abs(candidate - original)[visible].mean()))
        deviations[label] = {"meanRgbDifference": float(np.mean(per_frame)),
                             "perFrame": per_frame}
    (out / "quality-audit.json").write_text(json.dumps({
        "method": "mean absolute RGB difference against native painted board over pixels with original alpha > 32, after all variants are displayed at the same native-size footprint on a dark background; lower is closer to board, not a gameplay quality score",
        "frames": len(rows), "variants": deviations,
    }, indent=2) + "\n")

    still = Image.new("RGB", (stage[0] * 3, (stage[1] + 24) * 2))
    still_draw = ImageDraw.Draw(still)
    for row_index, bg in enumerate((background, np.array([235, 235, 235], np.float32) / 255)):
        for col, label in enumerate(labels):
            still.paste(display(variants[label][0], variants[label][0], 0, bg),
                        (col * stage[0], row_index * (stage[1] + 24) + 24))
            still_draw.text((col * stage[0] + 8, row_index * (stage[1] + 24) + 5),
                            label, fill="white" if row_index == 0 else (20, 20, 20))
    still.save(out / "frame-00-native-4x-2x.png", optimize=True)

    comparison = []
    for index in range(len(rows)):
        for step in range(6):
            phase = step / 6
            position = np.clip((phase - .45) / .55, 0, 1)
            weight = position * position * (3 - 2 * position)
            panel = Image.new("RGB", (stage[0] * 3, stage[1] + 24), (37, 47, 58))
            panel_draw = ImageDraw.Draw(panel)
            for col, label in enumerate(labels):
                panel.paste(display(variants[label][index],
                                    variants[label][(index + 1) % len(rows)],
                                    weight, background), (col * stage[0], 24))
                panel_draw.text((col * stage[0] + 8, 5), label, fill="white")
            comparison.append(panel)
    comparison[0].save(out / "walk-native-4x-2x.apng", format="PNG", save_all=True,
                       append_images=comparison[1:], duration=17, loop=0, disposal=0, blend=0)
    print(f"Wrote {len(rows)} native painted frames and review page: {out / 'index.html'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    build(parser.parse_args().workspace)
