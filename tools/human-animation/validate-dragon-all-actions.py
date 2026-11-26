"""Validate the complete dragon review pack against the exported source frames."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def validate(workspace: Path, output: Path):
    source_root = workspace / "source"
    source_manifest = json.loads((source_root / "source-manifest.json").read_text())
    targets = {target["graphic"]: target for target in source_manifest["targets"]}
    plan = json.loads((output / "0x003D-board-plan.json").read_text())
    audit = json.loads((output / "0x003D-board-audit.json").read_text())
    assert plan["boardCount"] == 140 and plan["frameCount"] == 435
    assert audit["summary"]["paintedBoards"] == 140
    assert audit["summary"]["paintedCells"] == 435
    assert audit["summary"]["below85"] == 0
    provenance = json.loads((output / "board-prompt-provenance.json").read_text())
    assert len(provenance["boards"]) == 140
    for board in plan["boards"]:
        trace = provenance["boards"][board["boardId"]]
        assert trace["initialPrompt"] and trace["sourceBoard"] == board["sourceBoard"]
        assert digest((output / board["sourceBoard"]).read_bytes()) == trace["sourceBoardSha256"]
        assert digest((output / board["paintedBoard"]).read_bytes()) == trace["paintedBoardSha256"]
    source_pixels = {}
    output_pixels = {}
    report = {}
    for graphic in ("0x003D", "0x0249"):
        base = output / graphic
        manifest = json.loads((base / "manifest.json").read_text())
        expected = targets[graphic]["frames"]
        assert len(manifest["frames"]) == len(expected)
        assert manifest["graphic"] == graphic
        assert manifest["animationId"] == targets[graphic]["animationId"]
        assert (base / "review.html").is_file()
        page = (base / "review.html").read_text()
        sequences = json.loads(page.split("const data = ", 1)[1].split(";\nconst $", 1)[0])
        assert sum(len(sequence["frames"]) for sequence in sequences) == len(expected)
        for sequence in sequences:
            for entry in sequence["frames"]:
                assert all((base / path).is_file() for path in entry["images"])
                assert (base / entry["hueImage"]).is_file()
        counts = Counter()
        for frame, original in zip(manifest["frames"], expected, strict=True):
            identity = tuple(frame[field] for field in ("group", "direction", "frame"))
            assert identity == tuple(original[field] for field in ("group", "direction", "frame"))
            assert (frame["width"], frame["height"], frame["centerX"], frame["centerY"]) == (
                original["width"], original["height"], original["centerX"], original["centerY"])
            with Image.open(source_root / original["file"]) as file:
                source = np.asarray(file.convert("RGBA"))
            source_key = digest(source.tobytes())
            source_pixels[source_key] = (graphic, identity)
            with Image.open(base / frame["4x"]["file"]) as file:
                hd4 = np.asarray(file.convert("RGBA"))
            with Image.open(base / frame["2x"]["file"]) as file:
                hd2 = np.asarray(file.convert("RGBA"))
            expected4 = np.repeat(np.repeat(source[..., 3], 4, 0), 4, 1)
            exception = frame.get("maskException")
            if exception:
                mask_path = output / exception["file"]
                assert digest(mask_path.read_bytes()) == exception["sha256"]
                with Image.open(mask_path) as file:
                    assert file.mode == "L"
                    extra = np.asarray(file).copy()
                assert extra.shape == expected4.shape
                added = extra > 0
                assert not np.any(expected4[added])
                assert int(np.count_nonzero(added)) == exception["added4xPixels"]
                expected4[added] = extra[added]
                counts["local_mask_exception_frames"] += 1
                counts["local_mask_exception_pixels_4x"] += int(np.count_nonzero(added))
            expected2 = np.asarray(Image.fromarray(expected4).resize(
                (original["width"] * 2, original["height"] * 2), Image.Resampling.BOX))
            for density, hd in ((4, hd4), (2, hd2)):
                assert hd.shape == (original["height"]*density, original["width"]*density, 4)
                assert frame[f"{density}x"]["center"] == [original["centerX"]*density,
                                                             original["centerY"]*density]
                expected_alpha = expected4 if density == 4 else expected2
                if frame["boardSha256"]:
                    assert np.array_equal(hd[..., 3], expected_alpha), (graphic, identity, density)
                elif not np.array_equal(hd[..., 3], expected_alpha):
                    difference = float(np.mean((hd[..., 3] > 0) != (expected_alpha > 0)))
                    assert difference < .03, (graphic, identity, density, difference)
                    counts["legacy_alpha_exception"] += density == 2
                assert not hd[hd[..., 3] == 0, :3].any(), (graphic, identity, density)
            output_pixels[graphic, source_key] = digest(hd2.tobytes())
            assert (base / frame["preMask4x"]).is_file() if frame["preMask4x"] else True
            if frame["boardSha256"]:
                board = output / frame["board"]
                assert board.is_file() and digest(board.read_bytes()) == frame["boardSha256"]
                assert frame["directBoardCoverage"] >= .85
                counts["fresh_board"] += 1
            else:
                counts["approved_v1_reuse"] += 1
            counts["frames"] += 1
        assert len(list((base / "frames-4x").rglob("*.png"))) == len(expected)
        assert len(list((base / "frames-2x").rglob("*.png"))) == len(expected)
        assert len(list((base / "previews/hue-2944").glob("*.webp"))) == len(expected)
        report[graphic] = dict(counts)
    for source_key in {key for graphic, key in output_pixels if graphic == "0x0249"}:
        assert output_pixels["0x0249", source_key] == output_pixels["0x003D", source_key]
    report["boardAudit"] = audit["summary"]
    (output / "validation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    validate(args.workspace, args.output)
