"""Build a registered 2x comparison set from exported UO source frames.

This is a resolution and sampling baseline. It does not invent HD artwork.
"""

import argparse
import json
from pathlib import Path

from PIL import Image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_dir", type=Path)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    source = json.loads((args.source_dir / "source-manifest.json").read_text())
    args.output_dir.mkdir(parents=True, exist_ok=True)
    result = {"scope": "2x registered sampling comparison; not finished HD redraw.",
              "sourceManifest": "../source/source-manifest.json", "density": 2,
              "resampling": "Pillow Lanczos in premultiplied RGBA; source timing and anchors unchanged.",
              "targets": []}
    for target in source["targets"]:
        entry = {key: target[key] for key in ("label", "graphic", "animationId", "frameCount")}
        entry["frames"] = []
        for frame in target["frames"]:
            path = Path(frame["file"])
            with Image.open(args.source_dir / path) as original:
                original = original.convert("RGBA")
                if original.getchannel("A").getbbox():
                    # Resizing the premultiplied form prevents dark transparent pixels
                    # from bleeding into the edge of equipment and dragon wings.
                    hd = original.convert("RGBa").resize(
                        (original.width * 2, original.height * 2), Image.Resampling.LANCZOS
                    ).convert("RGBA")
                else:
                    hd = Image.new("RGBA", (original.width * 2, original.height * 2))
            destination = args.output_dir / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            hd.save(destination, optimize=True)
            entry["frames"].append({"file": str(path), "centerX2x": frame["centerX"] * 2,
                                    "centerY2x": frame["centerY"] * 2,
                                    "size2x": [hd.width, hd.height]})
        result["targets"].append(entry)
        print(entry["label"], len(entry["frames"]))
    (args.output_dir / "review-manifest.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
