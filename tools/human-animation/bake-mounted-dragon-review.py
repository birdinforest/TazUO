"""Build the 0x0249 mounted-dragon review pack from painted pose boards."""

import argparse
from collections import Counter, defaultdict
import hashlib
from importlib import import_module
import json
from pathlib import Path
import shutil

import cv2
import numpy as np
from PIL import Image


full = import_module("bake-dragon-full-review")
viewer = import_module("make-dragon-full-review")
GRAPHIC = "0x0249"
VERSION = "4.0.0-review.1"
ACTIONS = {
    0: "骑乘移动", 1: "骑乘奔跑", 2: "骑乘待机",
    3: "动作 03 · 抬身", 4: "动作 04 · 展翼", 5: "动作 05 · 喷火",
    6: "动作 06 · 俯冲", 7: "动作 07 · 抬头", 8: "动作 08 · 倒地",
}
BOARD_KEYS = {"cruise": (0, 0), "wings-raised": (1, 4), "rest": (2, 0),
              "upright": (7, 2), "fallen": (8, 3)}


def frame_key(frame):
    return frame["group"], frame["direction"], frame["frame"]


def read_target(path):
    manifest = json.loads(path.read_text())
    return next(target for target in manifest["targets"] if target["graphic"] == GRAPHIC)


def prepare_anchors(source_dir, masters, frames, solver):
    anchors = defaultdict(dict)
    for pose, (group, frame) in BOARD_KEYS.items():
        art = full.split_board(masters / f"{pose}-board.png", masters, pose)
        for direction, path in enumerate(art):
            source = source_dir / frames[group, direction, frame]["file"]
            anchors[direction][pose] = full.fit_anchor(pose, source, path, solver)
    return anchors


def seed_tracks(group, signals, rects, anchors, solver):
    count = len(signals)
    if group == 0:
        choices = {0: ("cruise",), 2: ("wings-raised", "rest"),
                   4: ("wings-raised",), 6: ("rest",), 8: ("cruise", "rest")}
    elif group == 2:
        choices = {0: ("rest",)}
    elif group == 8:
        choices = {0: ("upright", "fallen"), count // 2: ("fallen",), count - 1: ("fallen",)}
    else:
        options = ("upright", "rest", "wings-raised") if group in (4, 5) else ("upright", "cruise")
        choices = {index: options for index in {0, count // 2, count - 1}}
    seeds = []
    for index, options in sorted(choices.items()):
        candidates = []
        for name in options:
            anchor = anchors[name]
            coords, trust, score = full.bind_pose(anchor, signals[index], rects[index], solver)
            candidates.append((score, anchor, coords, trust))
        _, anchor, coords, trust = max(candidates, key=lambda candidate: candidate[0])
        lookup = full.review.remap(anchor.lookup, coords, border=cv2.BORDER_REPLICATE)
        trust *= np.sqrt(full.review.remap(anchor.confidence, coords))
        seeds.append((index, anchor, lookup, trust))
    return seeds


def flame_mask(image):
    # Retain the highlights and adjacent smoke of the original fire effect.
    red, green, blue, alpha = np.moveaxis(image, 2, 0)
    hot = ((red >= 198) & (green >= 149) & (blue <= 164) & (alpha >= 128))
    near = cv2.dilate(hot.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    smoke = near & (red < 88) & (green < 83) & (blue < 83) & (alpha >= 128)
    return cv2.GaussianBlur((hot | smoke).astype(np.float32), (0, 0), .48)


def same_source(first, second, source_dir):
    geometry = ("centerX", "centerY", "width", "height")
    return (
        all(first[field] == second[field] for field in geometry)
        and (source_dir / first["file"]).read_bytes() == (source_dir / second["file"]).read_bytes()
    )


def bake(workspace, output):
    source_dir = workspace / "source"
    baseline = workspace / "versions/v3-material-detail/hd-2x"
    original = read_target(source_dir / "source-manifest.json")
    frames = {frame_key(frame): frame for frame in original["frames"]}
    groups = defaultdict(list)
    for (group, direction, _), frame in frames.items():
        groups[group, direction].append(frame)
    if original["animationId"] != "0x00DD" or len(frames) != original["frameCount"]:
        raise ValueError("Unexpected source animation or a duplicate frame key")
    if set(groups) != {(group, direction) for group in ACTIONS for direction in range(5)}:
        raise ValueError("The mounted animation should contain nine groups and five directions")

    cv2.setNumThreads(1)
    solver = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    anchors = prepare_anchors(source_dir, output / "masters", frames, solver)
    swatches = full.approved_swatches(workspace / "dragon-walk-review/reference-master.png")
    result, sequences = {}, []
    for (group, direction), entries in sorted(groups.items()):
        entries.sort(key=lambda frame: frame["frame"])
        images, signals, rects = full.place(entries, source_dir)
        shared = group == 1
        cyclic = group == 0
        if not shared:
            seeds = seed_tracks(group, signals, rects, anchors[direction], solver)
            motion = full.motion_maps(signals, solver, cyclic)

        previews = []
        for index, (frame, image, rect) in enumerate(zip(entries, images, rects, strict=True)):
            key = frame_key(frame)
            entry = {field: frame[field] for field in ("group", "direction", "frame")}
            if shared:
                walk_key = (0, direction, key[2])
                if not same_source(frame, frames[walk_key], source_dir):
                    raise ValueError(f"Run source differs from the walk animation at {key}")
                walk = result[walk_key]
                entry["masters"] = walk["masters"]
            else:
                old = full.read_rgba(baseline / frame["file"])
                tracks = full.selected_tracks(seeds, index, len(entries), motion, cyclic)
                entry["masters"] = list(dict.fromkeys(track[0].family for track in tracks))
                effect = flame_mask(image) if group == 5 else None

            for density in (4, 2):
                variant = f"{density}x"
                path = Path(f"frames-{variant}", f"group-{group:02d}", f"direction-{direction}", f"frame-{key[2]:02d}.png")
                destination = output / path
                destination.parent.mkdir(parents=True, exist_ok=True)
                if shared:
                    previous = walk[variant]
                    shutil.copyfile(output / previous["file"], destination)
                    pixels = full.read_rgba(destination)
                    weight = previous["meanMasterWeight"]
                else:
                    pixels, weight = full.bake_frame(image, old, rect, tracks, swatches, density, group,
                                                     preserve_source=effect)
                    Image.fromarray(pixels).save(destination, compress_level=3)
                entry[variant] = full.save_frame(frame, path, density, pixels, image, weight)
            result[key] = entry
            previews.append(full.preview_data(frame, entry["2x"]["file"]))

        sequences.append({"group": group, "name": ACTIONS[group], "direction": direction, "frames": previews})
        avg = np.mean([result[frame_key(frame)]["2x"]["meanMasterWeight"] for frame in entries])
        print(f"{group:02d}/{direction}: {len(entries):2d} frames, mean paint weight {avg:.2f}", flush=True)

    save_manifests(workspace, output, original, [result[key] for key in frames])
    return sequences


def save_manifests(workspace, output, source, frames):
    manifest = {
        "graphic": GRAPHIC, "animationId": source["animationId"], "assetVersion": VERSION,
        "scope": "Offline review only", "frameCount": len(frames), "densityVariants": [4, 2],
        "metadata": "meta.json", "frames": frames,
    }
    content = (json.dumps(manifest, indent=2) + "\n").encode("utf-8")
    (output / "manifest.json").write_bytes(content)
    runtime = json.loads((workspace / "hd-2x/manifest.json").read_text())
    runtime_target = next(target for target in runtime["targets"] if target["graphic"] == GRAPHIC)
    imported = (runtime_target.get("assetVersion") == VERSION
                and runtime_target.get("reviewManifestSha256") == hashlib.sha256(content).hexdigest())
    per_sequence = Counter((frame["group"], frame["direction"]) for frame in frames)
    meta = {
        "schemaVersion": 1, "assetId": "dragon-mounted-0249", "assetVersion": VERSION,
        "versionDate": "2026-11-24", "revision": 4,
        "status": "local-client-test" if imported else "offline-review",
        "review": {
            "fullPackApproval": "pending", "viewer": "review.html",
            "previewHue": 2944, "defaultPalette": "base", "previewFrameMilliseconds": 100,
        },
        "runtime": {
            "imported": imported, "currentPack": "../hd-2x",
            "currentDragonRevision": runtime_target.get("revision", runtime["revision"]),
            "currentDragonVersion": runtime_target.get("assetVersion"),
        },
        "source": {
            "graphic": GRAPHIC, "animationId": source["animationId"], "container": source["source"] + ".mul",
            "layout": source["layout"], "frameManifest": "../source/source-manifest.json",
        },
        "baseline": {"revision": 3, "manifest": "../versions/v3-material-detail/hd-2x/manifest.json"},
        "coverage": {
            "logicalFrames": len(frames), "pngFiles": len(frames) * 2,
            "actionGroups": len(ACTIONS), "storedDirections": list(range(5)), "sequences": len(per_sequence),
            "actions": [{"group": g, "name": name, "framesByDirection": {d: per_sequence[g, d] for d in range(5)}}
                        for g, name in ACTIONS.items()],
        },
        "frameFormat": {
            "densities": [4, 2], "channels": "RGBA", "alpha": "straight", "transparentRgb": [0, 0, 0],
            "frameKey": ["group", "direction", "frame"], "dimensionsAndCenterUnits": "texture pixels at the declared density",
            "logicalSilhouetteAlphaThreshold": 128,
        },
        "improvements": [
            "按骑乘源图的俯视投影和五个方向补绘鳞片、翼骨、翼膜、角与趾爪。",
            "按原锚点跟踪同一动作中的材质，移动和奔跑共用源姿势一致的输出。",
            "保留源透明覆盖率、骑手独立绘制所需的位置，以及动作 05 的原喷火效果。",
            "提供 4× 母稿、2× 候选及同屏动态对照。",
        ],
        "provenance": {
            "approvedMaterialMaster": "../dragon-walk-review/reference-master.png",
            "masterBoardPrompts": "masters/prompts.json",
            "generator": "../../../../tools/human-animation/bake-mounted-dragon-review.py",
        },
        "frameManifest": {"file": "manifest.json", "sha256": hashlib.sha256(content).hexdigest()},
    }
    (output / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("hues", type=Path)
    args = parser.parse_args()
    sequences = bake(args.workspace, args.output)
    viewer.write_previews(args.output, sequences, args.hues, title="0x0249 骑乘龙 · 动画评审",
                          representatives={(0, 0): "flight-front", (0, 1): "flight-front-quarter",
                                           (0, 2): "flight-side", (0, 3): "flight-rear-quarter", (0, 4): "flight-back",
                                           (2, 1): "glide", (5, 2): "fire-side", (8, 2): "fall-side"},
                          gif_hue=False, default_direction=1)
