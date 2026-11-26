"""Install one registered dragon review package into the local animation pack."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

from PIL import Image


def install(workspace, mounted=False):
    label = "dragon-mounted" if mounted else "dragon-unmounted"
    graphic = "0x0249" if mounted else "0x003D"
    review = workspace / ("dragon-0249-mounted-review" if mounted else "dragon-003d-full-review")
    pack = workspace / "hd-2x"
    backup = workspace / "versions/v3-material-detail/hd-2x"
    raw_manifest = (review / "manifest.json").read_bytes()
    candidate = json.loads(raw_manifest)
    metadata = json.loads((review / "meta.json").read_text(encoding="utf-8"))
    if hashlib.sha256(raw_manifest).hexdigest() != metadata["frameManifest"]["sha256"]:
        raise ValueError("Review manifest checksum mismatch")
    if candidate["graphic"] != graphic or candidate["assetVersion"] != metadata["assetVersion"]:
        raise ValueError(f"Expected the {graphic} review package and matching version")
    manifest = json.loads((pack / "manifest.json").read_text())
    target = next(t for t in manifest["targets"] if t["label"] == label)
    original = next(t for t in json.loads((backup / "manifest.json").read_text())["targets"]
                    if t["label"] == label)
    standard = [{k: v for k, v in row.items() if k != "4x"} for row in target["frames"]]
    if target["graphic"] != graphic or standard != original["frames"]:
        raise ValueError("Runtime and archived dragon frame keys or geometry differ")

    rows = candidate["frames"]
    if len(rows) != target["frameCount"] or len(rows) != len(target["frames"]):
        raise ValueError("Review must cover all existing dragon frames")

    replacements = []
    for candidate_frame, runtime_frame in zip(rows, standard, strict=True):
        key = tuple(runtime_frame[k] for k in ("group", "direction", "frame"))
        path = Path(runtime_frame["file"])
        if tuple(candidate_frame[k] for k in ("group", "direction", "frame")) != key:
            raise ValueError(f"Frame ID mismatch at {key}")
        if path.is_absolute() or ".." in path.parts or path.parts[0] != label:
            raise ValueError(f"Unexpected runtime frame path: {path}")
        if not (backup / path).is_file():
            raise ValueError(f"Missing rollback frame: {path}")
        for density in (2, 4) if mounted else (2,):
            frame = candidate_frame[f"{density}x"]
            ratio = density // 2
            width, height, x, y = (runtime_frame[k] * ratio for k in ("width", "height", "centerX", "centerY"))
            if frame["size"] != [width, height] or frame["center"] != [x, y]:
                raise ValueError(f"Crop or anchor mismatch at {key}, density {density}")
            source = review / frame["file"]
            if not source.resolve().is_relative_to((review / f"frames-{density}x").resolve()):
                raise ValueError(f"Outside the {density}x review directory: {source}")
            with Image.open(source) as image:
                if image.mode != "RGBA" or image.size != (width, height):
                    raise ValueError(f"Invalid PNG: {source}")
                image.verify()
            if density == 4:
                path = Path(f"{label}-4x", *path.parts[1:])
                runtime_frame["4x"] = {"file": path.as_posix(), "width": width, "height": height,
                                       "centerX": x, "centerY": y}
            replacements.append((source, path))

    target["frames"] = standard
    target["revision"] = metadata["revision"]
    target["assetVersion"] = metadata["assetVersion"]
    target["reviewManifestSha256"] = metadata["frameManifest"]["sha256"]
    with tempfile.TemporaryDirectory(prefix=".dragon-install-", dir=workspace) as temp:
        stage = Path(temp) / "staged"
        old = Path(temp) / "previous"
        shutil.copytree(pack, stage)
        for source, relative in replacements:
            # A fresh timestamp makes the standard build refresh copied assets.
            (stage / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, stage / relative)
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
        pack.rename(old)
        try:
            stage.rename(pack)
        except BaseException:
            old.rename(pack)
            raise
    print(f"Installed {len(replacements)} dragon frames from {target['assetVersion']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("--mounted", action="store_true")
    args = parser.parse_args()
    install(args.workspace, args.mounted)
