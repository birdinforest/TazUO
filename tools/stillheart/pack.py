"""Build standalone Stillheart MUL art and merge the FE tile patch."""
import hashlib
import shutil
import struct
from pathlib import Path

from PIL import Image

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


def install(base, output):
    art = bytearray((base/'artidx.mul').read_bytes())
    tile = (base/'tiledata.mul').read_bytes()
    group = 0x7820 // 32
    start = LAND_BYTES + group*1316
    block = bytearray(tile[start:start+1316])
    output.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(base/'art.mul',output/'art.mul')
    with (output/'art.mul').open('ab') as stream:
        for i, (template, name) in enumerate(zip([0x27A2,0x2B02,0xEFA,0x2F58,0x2F58,0xFBF],
                ['Oathsunder','Ember Quiver','Stillheart Codex','Beast Chime','Vanguard Oath','Forge Seal'])):
            graphic=0x7820+i
            pos=(graphic+0x4000)*12
            row=4+i*41
            if struct.unpack_from('<i',art,pos)[0]!=-1 or any(block[row:row+41]):
                raise ValueError(hex(graphic))
            source=LAND_BYTES+template//32*1316+4+template%32*41
            block[row:row+21]=tile[source:source+21]
            block[row+21:row+41]=struct.pack('<20s',name.encode())
            data=encode_static(Image.open(f'art/item/stillheart/{graphic}.png'))
            struct.pack_into('<iii',art,pos,stream.tell(),len(data),0)
            stream.write(data)
    (output/'artidx.mul').write_bytes(art)
    merge_tile_patch(base,output,tile,0x200+group,block)
    for src in base.iterdir():
        if src.is_file() and not (output/src.name).exists():
            shutil.copyfile(src,output/src.name)
if __name__=='__main__':
    import sys
    install(Path(sys.argv[1]), Path(sys.argv[2]))
