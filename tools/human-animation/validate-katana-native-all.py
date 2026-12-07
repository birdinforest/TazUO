"""Validate 0x13FF native-board export provenance, geometry and alpha."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "art/human-animation/equipment-0x13FF-native-4x-v2"
SOURCE = ROOT / "art/human-animation/equipment-0x201D-0x1718-0x13FF-v1/source"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def components(alpha: np.ndarray, threshold: int, minimum: int) -> int:
    count, _, stats, _ = cv2.connectedComponentsWithStats(
        (alpha > threshold).astype(np.uint8), 8)
    return sum(stats[index, cv2.CC_STAT_AREA] >= minimum
               for index in range(1, count))


def center(alpha: np.ndarray, threshold: int) -> np.ndarray:
    yy, xx = np.where(alpha > threshold)
    return np.array([(xx.min() + xx.max() + 1) / 2,
                     (yy.min() + yy.max() + 1) / 2])


def main() -> None:
    manifest_path = WORK / "0x13FF/manifest.json"
    manifest = json.loads(manifest_path.read_text())
    frames = manifest["frames"]
    assert manifest["graphic"] == "0x13FF"
    assert manifest["runtimeGraphic"] == "0x0273"
    assert manifest["preferredDensity"] == 4
    assert manifest["frameCount"] == len(frames) == 1050
    keys = {(frame["group"], frame["direction"], frame["frame"]) for frame in frames}
    assert len(keys) == 1050
    known_board_hashes = {}
    multipart_source = multipart_painted = 0
    offsets = []
    soft_alpha_frames = 0
    for frame in frames:
        source_path = SOURCE / frame["source"]
        assert digest(source_path) == frame["sourceSha256"], source_path
        old = np.array(Image.open(source_path).convert("RGBA"))[:, :, 3]
        for density in (2, 4):
            variant = frame[f"{density}x"]
            path = WORK / "0x13FF" / variant["file"]
            assert path.name == f"0x13FF-g{frame['group']:02d}-d{frame['direction']}-f{frame['frame']:02d}.png"
            assert digest(path) == variant["sha256"], path
            image = Image.open(path)
            assert image.mode == "RGBA" and list(image.size) == variant["size"], path
            if density == 4:
                rgba = np.array(image)
                assert np.count_nonzero(rgba[:, :, :3][rgba[:, :, 3] == 0]) == 0, path
                if np.any((rgba[:, :, 3] > 0) & (rgba[:, :, 3] < 255)):
                    soft_alpha_frames += 1
        if not frame["board"]:
            assert not old.any()
            assert not np.array(Image.open(WORK / "0x13FF" / frame["4x"]["file"]))[:, :, 3].any()
            continue
        board = WORK / frame["board"]
        sha = known_board_hashes.setdefault(board, digest(board))
        assert sha == frame["boardSha256"], board
        native = WORK / frame["nativeFile"]
        assert digest(native) == frame["nativeSha256"], native
        new = np.array(Image.open(native).convert("RGBA"))[:, :, 3]
        if components(old, 0, 2) >= 2:
            multipart_source += 1
            assert components(new, 8, 50) >= 2, (frame["group"], frame["direction"], frame["frame"])
            multipart_painted += 1
        hd = np.array(Image.open(WORK / "0x13FF" / frame["4x"]["file"]))[:, :, 3]
        if not hd.any():
            raise AssertionError(f"Empty painted frame: {frame}")
        old_center = center(old, 0) * 4 - np.array([frame["centerX"] * 4,
                                                   (frame["height"] + frame["centerY"]) * 4])
        hd_center = center(hd, 8) - np.array([frame["4x"]["center"][0],
                                             frame["4x"]["size"][1] + frame["4x"]["center"][1]])
        offset = float(np.linalg.norm(old_center - hd_center))
        offsets.append(offset)
        assert offset <= 2.0, (frame["group"], frame["direction"], frame["frame"], offset)
    assert len(known_board_hashes) == 116
    result = {
        "status": "pass", "graphic": "0x13FF", "runtimeGraphic": "0x0273",
        "frameCount": len(frames), "paintedFrames": len(offsets),
        "transparentPlaceholders": len(frames) - len(offsets),
        "nativePaintedBoards": len(known_board_hashes),
        "sourceMultipartFrames": multipart_source,
        "paintedMultipartFrames": multipart_painted,
        "softAlpha4xFrames": soft_alpha_frames,
        "centroidOffset4xPxMedian": float(np.median(offsets)),
        "centroidOffset4xPxMaximum": float(max(offsets)),
        "manifestSha256": digest(manifest_path),
    }
    (WORK / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
