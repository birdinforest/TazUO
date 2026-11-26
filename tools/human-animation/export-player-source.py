"""Extract the requested UO animation frames without changing timing or anchors.

The exported PNGs are source frames for HD art production, not finished HD art.
"""

import argparse
import json
import struct
from pathlib import Path

from PIL import Image


TARGETS = (
    # label, item/body Graphic, effective animation ID, MUL file, group layout
    ("dragon-unmounted", 0x003D, 0x003D, "anim", "high"),
    ("dragon-mounted", 0x0249, 0x00DD, "anim5", "low"),
    ("player-male", 0x0190, 0x0190, "anim", "people"),
    ("dragon-robe", 0x201B, 0x01A5, "anim", "people"),
    ("leather-cap", 0x1DB9, 0x0230, "anim", "people"),
    ("katana", 0x13FF, 0x0273, "anim", "people"),
    ("scaled-gorget", 0x660D, 0x0250, "anim5", "people"),
    # Separate reference only: leather gorget has complete poses but is not 0x660D art.
    ("gorget-pose-donor", 0x13C7, 0x0222, "anim", "people"),
)
GROUPS = {"high": 22, "low": 13, "people": 35}


def group_start(animation_id, layout):
    if layout == "high":
        return animation_id * 110
    if layout == "low":
        return 22000 + (animation_id - 200) * 65
    return 35000 + (animation_id - 400) * 175


def decode(block):
    if len(block) < 516:
        raise ValueError("truncated animation block")
    palette = []
    for (value,) in struct.iter_unpack("<H", block[:512]):
        palette.append(tuple(((value >> shift) & 31) * 255 // 31 for shift in (10, 5, 0)) + (255,))
    count = struct.unpack_from("<I", block, 512)[0]
    if count > 100:
        raise ValueError(f"implausible frame count {count}")
    offsets = struct.unpack_from(f"<{count}I", block, 516)
    result = []
    for frame_offset in offsets:
        position = 512 + frame_offset
        center_x, center_y, width, height = struct.unpack_from("<hhhh", block, position)
        if not 0 <= width <= 1000 or not 0 <= height <= 1000:
            raise ValueError(f"invalid frame dimensions {width}x{height}")
        if width == 0 or height == 0:
            # Some equipment animations contain an intentional empty layer.
            result.append((Image.new("RGBA", (1, 1)), center_x, center_y))
            continue
        position += 8
        image = Image.new("RGBA", (width, height))
        pixels = image.load()
        while True:
            command = struct.unpack_from("<I", block, position)[0]
            position += 4
            if command == 0x7FFF7FFF:
                break
            run = command & 0xFFF
            x = command >> 22
            y = (command >> 12) & 1023
            x += center_x - (1024 if x >= 512 else 0)
            y += height + center_y - (1024 if y >= 512 else 0)
            if not 0 <= x <= width - run or not 0 <= y < height or position + run > len(block):
                raise ValueError("animation run outside frame")
            for offset, index in enumerate(block[position:position + run]):
                pixels[x + offset, y] = palette[index]
            position += run
        result.append((image, center_x, center_y))
    return result


def export_target(data_dir, output_dir, target):
    label, graphic, animation_id, file_base, layout = target
    index = (data_dir / f"{file_base}.idx").read_bytes()
    rows = []
    count = 0
    with (data_dir / f"{file_base}.mul").open("rb") as source:
        for group in range(GROUPS[layout]):
            for direction in range(5):
                slot = group_start(animation_id, layout) + group * 5 + direction
                if (slot + 1) * 12 > len(index):
                    continue
                offset, length, _ = struct.unpack_from("<iii", index, slot * 12)
                if offset < 0 or length <= 0:
                    continue
                source.seek(offset)
                try:
                    frames = decode(source.read(length))
                except ValueError as error:
                    raise ValueError(f"{label} group={group} direction={direction}: {error}") from error
                for number, (image, center_x, center_y) in enumerate(frames):
                    relative = Path(label) / f"group-{group:02}" / f"direction-{direction}" / f"frame-{number:02}.png"
                    destination = output_dir / relative
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    image.save(destination, optimize=True)
                    rows.append({"group": group, "direction": direction, "frame": number,
                                 "file": str(relative), "width": image.width, "height": image.height,
                                 "centerX": center_x, "centerY": center_y})
                    count += 1
    return {"label": label, "graphic": f"0x{graphic:04X}",
            "animationId": f"0x{animation_id:04X}", "source": file_base,
            "layout": layout, "frameCount": count, "frames": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_dir", type=Path)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    result = [export_target(args.data_dir, args.output_dir, target) for target in TARGETS]
    (args.output_dir / "source-manifest.json").write_text(
        json.dumps({"scope": "Decoded source frames; no HD artwork or runtime integration.",
                    "targets": result}, ensure_ascii=False, indent=2) + "\n")
    for target in result:
        print(target["label"], target["frameCount"])


if __name__ == "__main__":
    main()
