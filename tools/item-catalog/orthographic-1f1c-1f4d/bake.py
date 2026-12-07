"""Produce original parchment and woven fabric PBR and copy reusable material families."""
from pathlib import Path
import shutil

import numpy as np
from PIL import Image

OUT=Path(__file__).resolve().parents[3]/'art/item/1f1c-1f4d-orthographic-v2/textures'
SOURCE=OUT.parents[1]/'1b03-1f1b-orthographic-v2/textures'
REUSED={'paper','linen','paint','basalt','bronze','crystal','graystone','obsidian','bone','oak',
        'iron','limestone','molten','charcoal','flame'}


def save(file, pixels):
    temp=file.with_suffix('.tmp')
    Image.fromarray(np.round(np.clip(pixels,0,1)*255).astype(np.uint8)).save(temp,format='PNG',compress_level=4)
    temp.replace(file)


for lod,size in (('high',1024),('low',256)):
    dest=OUT/lod
    dest.mkdir(parents=True,exist_ok=True)
    for material in sorted(REUSED):
        for file in (SOURCE/lod).glob(f'{material}-*.png'):
            shutil.copy2(file,dest/file.name)
    u,v=np.meshgrid((np.arange(size)+.5)/size,(np.arange(size)+.5)/size)
    edge=np.exp(-np.minimum.reduce([u,v,1-u,1-v])*22)
    soft=np.sin(39*u+15*v)*np.sin(37*v-u*13)
    stain=(np.sin(u*18+v*21)**2*np.cos(v*11-u*21)**4)
    for family in ('parchment','bedcloth'):
        paper=family=='parchment'
        grain=np.cos(278*u+11*soft)*np.sin(279*v) if paper else np.sin(u*np.pi*124)*np.cos(v*np.pi*124)
        pattern=np.sin(u*np.pi*6+v*np.pi*6)*np.sin(u*np.pi*6-v*np.pi*6)
        for condition in ('new','aged'):
            aged=condition=='aged'
            shade=.81+.027*grain+.037*soft+(.025*pattern if not paper else 0)-(.087 if aged else .034)*edge-(.117 if aged else .028)*stain
            albedo=np.stack((shade*1.07,shade,shade*(.85 if paper else .92)),axis=-1)
            relief=.016*grain+.008*soft+(.025*pattern if not paper else 0)-(.010 if aged else .004)*stain
            dy,dx=np.gradient(relief)
            normal=np.stack((-dx*10,dy*10,np.ones_like(u)),axis=-1)
            normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
            rough=.74+(0 if paper else .06)+(.08 if aged else 0)+.04*grain
            orm=np.stack((.96-.044*edge-(.07 if aged else .02)*stain,rough,np.zeros_like(rough)),axis=-1)
            for name,data in [('albedo',albedo),('normal',normal*.5+.5),('orm',orm)]:
                save(dest/f'{family}-{condition}-{name}.png',data)
