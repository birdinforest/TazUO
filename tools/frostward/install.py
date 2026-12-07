"""Build a separate MUL client directory and install the Frostward effect data."""
import argparse
import hashlib
import json
import shutil
import struct
from pathlib import Path

from PIL import Image

GRAPHICS = (0x7818, 0x7819)
MEDALLION_CANVAS = (44, 56)
MEDALLION_ANCHOR = (22, 44)
LAND_BYTES = 512 * (4 + 32 * 30)
STATIC_ROW_BYTES = 41


def encode_static(image):
    image = image.convert("RGBA")
    width, height = image.size
    offsets = []
    body = bytearray()
    for y in range(height):
        offsets.append(len(body) // 2)
        cursor = 0
        x = 0
        while x < width:
            if image.getpixel((x, y))[3] < 96:
                x += 1
                continue
            start = x
            colors = []
            while x < width:
                r, g, b, alpha = image.getpixel((x, y))
                if alpha < 96:
                    break
                colors.append(max(1, (r >> 3) << 10 | (g >> 3) << 5 | (b >> 3)))
                x += 1
            body += struct.pack(f"<HH{len(colors)}H", start - cursor, len(colors), *colors)
            cursor = x
        body += b"\x00" * 4
    return struct.pack(f"<IHH{height}H", 0, width, height, *offsets) + body


def merge_tile_patch(base, output, raw_tiledata, group, block):
    patch = (base / "fe-verdata.mul").read_bytes()
    expected = (base / "fe-tiledata-base.sha256").read_text().strip()
    if hashlib.sha256(raw_tiledata).hexdigest().lower() != expected.lower():
        raise ValueError("Frost and Ember source tiledata SHA-256 mismatch.")
    count, = struct.unpack_from("<I", patch)
    if not 1 <= count < 128:
        raise ValueError("Unexpected Frost and Ember patch size.")
    groups = []
    for i in range(count):
        file_id, block_id, offset, size, extra = struct.unpack_from("<5I", patch, 4 + i * 20)
        if file_id != 30 or block_id == group or size != len(block) or extra or offset + size > len(patch):
            raise ValueError("Invalid or overlapping Frost and Ember patch block.")
        groups.append((block_id, patch[offset:offset + size]))
    groups.append((group, block))
    start = 4 + 20 * len(groups)
    header = b"".join(
        struct.pack("<5I", 30, block_id, start + i * len(data), len(data), 0)
        for i, (block_id, data) in enumerate(groups)
    )
    (output / "fe-verdata.mul").write_bytes(
        struct.pack("<I", len(groups)) + header + b"".join(data for _, data in groups)
    )


def prepare_art(base, output, medallion):
    art_idx = bytearray((base / "artidx.mul").read_bytes())
    raw_tiledata = (base / "tiledata.mul").read_bytes()
    tile_data = bytearray(raw_tiledata)
    if len(tile_data) != LAND_BYTES + 2048 * (4 + 32 * STATIC_ROW_BYTES):
        raise ValueError("The source must use the 64-bit-flag MUL tiledata format.")
    if (base / "artLegacyMUL.uop").exists():
        raise ValueError("The source has an art UOP that would override the patched MUL.")
    sprites = []
    for orientation, graphic in zip(("a", "b"), GRAPHICS):
        index = (graphic + 0x4000) * 12
        data = LAND_BYTES + graphic // 32 * (4 + 32 * STATIC_ROW_BYTES) + 4 + graphic % 32 * STATIC_ROW_BYTES
        if struct.unpack_from("<i", art_idx, index)[0] != -1 or any(tile_data[data:data + STATIC_ROW_BYTES]):
            raise ValueError(f"Graphic 0x{graphic:04X} is already allocated in the source.")
        with Image.open(medallion / f"orientation-{orientation}" / "far-2x/medallion-albedo.png") as image:
            width, height = MEDALLION_CANVAS
            anchor_x, anchor_y = MEDALLION_ANCHOR
            if image.size != (2 * width, 2 * height):
                raise ValueError("Unexpected 2× medal sprite size.")
            # Use the 2× artwork at full size. Align its doubled anchor to the
            # original anchor within the same logical MUL canvas.
            crop = (anchor_x, anchor_y, anchor_x + width, anchor_y + height)
            bounds = image.getchannel("A").getbbox()
            if bounds is None or any(bounds[i] < crop[i] or bounds[i + 2] > crop[i + 2] for i in (0, 1)):
                raise ValueError("The enlarged medal does not fit around its registered anchor.")
            sprites.append((index, encode_static(image.crop(crop))))
        name = b"crown lantern medal"
        tile_data[data:data + STATIC_ROW_BYTES] = struct.pack("<QB11xB20s", 0, 1, 0, name)

    output.mkdir(parents=True, exist_ok=False)
    has_fe_patch = (base / "fe-verdata.mul").exists()
    if has_fe_patch:
        group = GRAPHICS[0] // 32
        start = LAND_BYTES + group * (4 + 32 * STATIC_ROW_BYTES)
        merge_tile_patch(base, output, raw_tiledata, 0x200 + group, tile_data[start:start + 1316])
    for source in base.iterdir():
        if source.name in {"art.mul", "artidx.mul", "tiledata.mul", "fe-verdata.mul"}:
            continue
        (output / source.name).symlink_to(source.resolve(), target_is_directory=source.is_dir())

    with (output / "art.mul").open("xb") as file, (base / "art.mul").open("rb") as original:
        shutil.copyfileobj(original, file)
        for index, sprite in sprites:
            struct.pack_into("<iii", art_idx, index, file.tell(), len(sprite), 0)
            file.write(sprite)
    (output / "artidx.mul").write_bytes(art_idx)
    (output / "tiledata.mul").write_bytes(raw_tiledata if has_fe_patch else tile_data)


def install_effects(source, client):
    if not client.is_dir():
        raise ValueError("The client application directory does not exist.")
    pixelfx = source / "pixelfx"
    atlas = pixelfx / "ice/snowflake-burst"
    metadata = json.loads((atlas / "snowflake-burst.json").read_text())["meta"]["pixelfx"]
    layout = (metadata["frameSize"], metadata["pivot"], metadata["columns"], metadata["frames"], metadata["fps"])
    if layout != ([140, 120], [70, 106], 10, 97, 30):
        raise ValueError("PixelFX atlas size, anchor or timing does not match the runtime registration.")
    destination = client / "Data/Frostward"
    destination.mkdir(parents=True, exist_ok=True)
    for path in (atlas / "snowflake-burst.png", pixelfx / "LICENSE", pixelfx / "NOTICE.md", source / "frostward.mesh"):
        shutil.copy2(path, destination / path.name)


def install_world_art(medallion, effects, client):
    folder = client / "Data/WorldMaterials/SkaraHD"
    folder.mkdir(parents=True, exist_ok=True)

    # The runtime atlas expects 4× texels around the fixed MUL origin.
    atlas_scale = 4
    width, height = MEDALLION_CANVAS
    anchor_x, anchor_y = MEDALLION_ANCHOR
    crop = tuple(n * atlas_scale for n in (anchor_x, anchor_y, anchor_x + width, anchor_y + height))
    tiles = []
    for orientation, graphic in zip(("a", "b"), GRAPHICS):
        source = medallion / f"orientation-{orientation}"
        near = source / "near-4x"
        far = source / "far-2x"
        metadata = json.loads((near / "manifest.json").read_bytes())
        prefix = f"{graphic:04X}-world"
        tile = {
            "kind": "static", "graphic": graphic, "material": "medallion",
            "width": width, "height": height, "scale": atlas_scale,
            "anchor": [22 - width // 2, 44 - height],
            "faceNormals": metadata["faceNormals"],
        }
        inputs = [
            ("albedo", source / "projected-master.png", True, Image.Resampling.LANCZOS),
            ("farAlbedo", far / "medallion-albedo.png", True, Image.Resampling.NEAREST),
            ("normal", near / "medallion-normal.png", False, Image.Resampling.BILINEAR),
            ("roughness", near / "medallion-roughness.png", False, Image.Resampling.BILINEAR),
            ("occlusion", near / "medallion-ao.png", False, Image.Resampling.BILINEAR),
            ("faces", near / "medallion-faces.png", False, Image.Resampling.NEAREST),
        ]
        for name, filename, albedo, sampling in inputs:
            with Image.open(filename) as image:
                scale_size = (width * atlas_scale * 2, height * atlas_scale * 2)
                if albedo:
                    enlarged = image.convert("RGBA").convert("RGBa").resize(scale_size, sampling).convert("RGBA")
                else:
                    enlarged = image.resize(scale_size, sampling)
                path = f"{prefix}-{name}.png"
                enlarged.crop(crop).save(folder / path)
            tile[name] = path
        tiles.append(tile)

    registry = folder / "world-statics.json"
    previous = json.loads(registry.read_bytes()) if registry.exists() else {"version": 1, "tiles": []}
    if previous["version"] != 1:
        raise ValueError("Unsupported installed HD world statics manifest.")
    previous["tiles"] = [tile for tile in previous["tiles"] if tile["graphic"] not in GRAPHICS] + tiles
    registry.write_text(json.dumps(previous, indent=2) + "\n")

    model_source = effects / "static-models"
    model_dest = client / "Data/WorldModels/Statics"
    model_dest.mkdir(parents=True, exist_ok=True)
    exported = json.loads((model_source / "manifest.json").read_bytes())
    registry = model_dest / "manifest.json"
    installed = json.loads(registry.read_bytes()) if registry.exists() else {"version": 1, "models": []}
    if installed["version"] != 1 or exported["version"] != 1:
        raise ValueError("Unsupported world model manifest.")
    models = exported["models"]
    if {model["graphic"] for model in models} != set(GRAPHICS):
        raise ValueError("The static world model export must cover both medallion graphics.")
    for filename in {part[key] for model in models for part in model["parts"] for key in ("mesh", "albedo")}:
        shutil.copy2(model_source / filename, model_dest / filename)
    installed["models"] = [model for model in installed["models"] if model["graphic"] not in GRAPHICS] + models
    registry.write_text(json.dumps(installed, indent=2) + "\n")


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("base_mul", type=Path)
parser.add_argument("patched_mul", type=Path)
parser.add_argument("client", type=Path)
args = parser.parse_args()
assets = Path(__file__).resolve().parents[2] / "art/item"
medallion = assets / "frost-and-ember-dual-route-medallion-v2"
effects = assets / "frost-and-ember-dual-route-medallion-effects-v1"
prepare_art(args.base_mul, args.patched_mul, medallion)
install_effects(effects, args.client)
install_world_art(medallion, effects, args.client)
