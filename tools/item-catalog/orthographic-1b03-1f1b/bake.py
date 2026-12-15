"""Reuse authored surface families and bake the new woven material in both LODs."""
from pathlib import Path
import shutil

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parents[3] / 'art/item/1b03-1f1b-orthographic-v2/textures'
SOURCE = OUT.parents[1] / '16ff-1b02-orthographic-v2/textures'


def save(path, pixels):
    Image.fromarray(np.round(np.clip(pixels,0,1)*255).astype(np.uint8)).save(path,compress_level=4)


for lod,size in [('high',1024),('low',256)]:
    dest=OUT/lod
    dest.mkdir(parents=True,exist_ok=True)
    for atlas in (SOURCE/lod).glob('*.png'):
        target=dest/atlas.name
        if not target.exists() or target.stat().st_ino==atlas.stat().st_ino:
            temporary=target.with_suffix('.incoming')
            shutil.copyfile(atlas,temporary)
            temporary.replace(target)
    coords=(np.arange(size)+.5)/size
    u,v=np.meshgrid(coords,coords)
    fibre=np.cos(u*np.pi*176)*np.cos(v*np.pi*176)
    lozenge=np.cos((u+v)*np.pi*12)*np.cos((u-v)*np.pi*12)
    border=np.exp(-((np.minimum.reduce([u,v,1-u,1-v])-.062)*65)**2)
    for state in ('new','aged'):
        aged=state=='aged'
        stain=(np.sin(u*21+v*13)*np.sin(v*27-u*12))**2 if aged else 0
        relief=.012*fibre+.026*lozenge+.029*border
        dy,dx=np.gradient(relief)
        normal=np.stack((-dx*9,dy*9,np.ones_like(u)),axis=-1)
        normal=normal/np.linalg.norm(normal,axis=-1,keepdims=True)
        neutral=.64+.10*lozenge+.159*border+.065*fibre-.18*stain
        orm=np.stack((.88+.06*fibre+.022*border-.095*stain, .71+.08*fibre+(.12 if aged else 0)+.043*stain,
                      np.zeros_like(u)),axis=-1)
        save(dest/f'wovenfield-{state}-albedo.png',np.stack((neutral*1.08,neutral,neutral*.88),axis=-1))
        save(dest/f'wovenfield-{state}-normal.png',normal*.5+.5)
        save(dest/f'wovenfield-{state}-orm.png',orm)
