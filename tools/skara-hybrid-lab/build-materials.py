"""Build the lab's small PBR inputs from the local Skara material sources."""
from pathlib import Path

from PIL import Image

root = Path(__file__).resolve().parents[2]
output = root / 'src/ClassicUO.Client/Data/SkaraHybridLab'
components = root / 'tools/house-3d/assets/components'
skara = root / 'src/ClassicUO.Client/Data/WorldMaterials/SkaraHD'

def load(path, mode):
    with Image.open(path) as image:
        return image.convert(mode).resize((256, 256), Image.Resampling.LANCZOS)

for source, dest in [('oak', 'wood'), ('stone', 'stone')]:
    for channel in ('color', 'normal', 'orm'):
        load(components / f'{source}-{channel}.png', 'RGB').save(output / f'{dest}-{channel}.png', optimize=True)

load(skara / 'grass.png', 'RGB').save(output / 'grass-color.png', optimize=True)
load(skara / 'grass-normal.png', 'RGB').save(output / 'grass-normal.png', optimize=True)
Image.merge('RGB', (
    load(skara / 'grass-ao.png', 'L'),
    load(skara / 'grass-roughness.png', 'L'),
    Image.new('L', (256, 256)),
)).save(output / 'grass-orm.png', optimize=True)
