#!/usr/bin/env python3
"""Bake compact reusable material atlases for the architectural batch."""
from concurrent.futures import ProcessPoolExecutor
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[2]/"art/item/0056-00eb-orthographic-v2/textures"
SOURCE=spec_from_file_location("masonry",HERE.parent/"orthographic-001a-0023/bake.py")
masonry=module_from_spec(SOURCE)
SOURCE.loader.exec_module(masonry)
RECIPES={
 "brick":("0056","stone",[138,122,111],.91), "ashlar":("0058","stone",[150,146,126],1.04),
 "granite":("0080","stone",[133,134,124],1.11), "ironstone":("00C5","stone",[104,119,119],1.23),
 "rubble":("00C4","stone",[129,117,107],1.17), "trim":("0078","dressing",[155,149,134],1.0),
 "log":("0090","oak",[136,86,43],1.15), "plank":("00A6","oak",[153,120,86],1.0),
 "oak":("00AE","oak",[153,126,89],1.10), "metal":("00C3","metal",[138,145,154],.85),
 "cut":("0093","cut",[162,112,66],1.0)
}

def tailored(role,size,aged,base):
 rng=np.random.default_rng(205)
 u,v=np.meshgrid((np.arange(size)+.5)/size,(np.arange(size)+.5)/size)
 wear=masonry.timber.noise(u,v,29,43,rng)
 fine=masonry.timber.noise(u,v,63,79,rng)
 if role=='metal':
  brush=masonry.timber.noise(u,v,83,6,rng)
  field=.94+wear*(.16 if aged else .07)+brush*.13
  h=wear*.027+brush*.029
  orm=np.stack([1-wear*.12,.44+wear*.17+(.08 if aged else 0),.70-wear*.13],axis=-1)
 else:
  rad=np.hypot(u-.46,v-.52)
  rings=np.cos(rad*138+2.85*wear)
  field=.98+rings*.11+wear*.12+(fine-.5)*.089
  h=rings*.043+wear*.044
  orm=np.stack([1-wear*.18,.69+wear*.17+(.05 if aged else 0),np.zeros_like(u)],axis=-1)
 dy,dx=np.gradient(h)
 dx*=size*.061;dy*=size*.057
 norm=np.sqrt(1+dx*dx+dy*dy)
 normal=(np.stack([-dx/norm,dy/norm,1/norm],axis=-1)+1)*127.5
 rgb=field[...,None]*np.array(base)*(1 if aged else 1.08)
 return [np.uint8(np.clip(image,0,255).round()) for image in [rgb,normal,orm*255]]

def save(job):
 key,lod,size=job
 gid,role,base,wear=RECIPES[key]
 folder=OUT/lod
 folder.mkdir(parents=True,exist_ok=True)
 for condition in ("new","aged"):
  aged=condition=="aged"
  imgs=tailored(role,size,aged,base) if role in ("metal","cut") else masonry.maps(gid,{role:base,"wear":wear},role,size,aged)
  for channel,image in zip(("albedo","normal","orm"),imgs):
   Image.fromarray(image).save(folder/f"{key}-{condition}-{channel}.png",compress_level=3)

if __name__=="__main__":
 jobs=[(key,lod,size) for key in RECIPES for lod,size in (("high",1024),("low",256))]
 with ProcessPoolExecutor(max_workers=4) as pool:list(pool.map(save,jobs))
