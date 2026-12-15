#!/usr/bin/env python3
"""Rebuild the original per-material PBR atlases for architectural parts."""
from concurrent.futures import ProcessPoolExecutor
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[2]/"art/item/00ec-01e5-orthographic-v2/textures"
SOURCE=spec_from_file_location("masonry",HERE.parent/"orthographic-001a-0023/bake.py")
masonry=module_from_spec(SOURCE)
SOURCE.loader.exec_module(masonry)
RECIPES={
 "ironstone":("00EC",[105,123,120]), "rubble":("01CF",[128,110,99]),
 "marble":("00F8",[192,181,158]), "sand":("0158",[181,136,84]),
 "plaster":("0127",[183,166,137]), "trim":("00F8",[198,184,157]),
 "frieze":("0158",[174,128,73]), "oak":("0138",[114,77,52]),
 "log":("0145",[121,84,55]), "bamboo":("01A8",[142,130,84]),
 "rattan":("01A7",[143,125,75]), "hide":("01B8",[114,88,54]),
 "cut":("0145",[153,114,71])
}


def art_map(atlas, size, condition, gid, base):
    aged=condition=="aged"
    if atlas in {"ironstone","rubble","sand"}:
        return masonry.maps(gid,{"stone":base,"wear":1.15 if atlas!="sand" else .88},"stone",size,aged)
    if atlas in {"oak","log"}:
        return masonry.maps(gid,{"oak":base,"wear":1.05},"oak",size,aged)
    rng=np.random.default_rng(int(gid,16)+len(atlas)*827)
    u,v=np.meshgrid((np.arange(size)+.5)/size,(np.arange(size)+.5)/size)
    noise=lambda nx,ny:masonry.timber.noise(u,v,nx,ny,rng)
    wide=noise(11,15)
    fine=noise(102,116)
    grit=noise(49,58)
    marks=noise(21,29)
    height=(fine-.5)*.057
    val=1+(wide-.5)*.16+(fine-.5)*.14
    rough=.78+(grit-.5)*.10
    ao=1-np.maximum(.45-marks,0)*.24
    contrast=1 if aged else .57

    if atlas in {"marble","trim"}:
        wav=np.abs(np.sin((u*2.7+v*3.9+wide*.57+marks*.12)*np.pi))
        vein=np.exp(-wav*17)*(.52+.48*grit)
        val+=(marks-.5)*.079-vein*.11*contrast
        height-=vein*.021
        rough=.52+vein*.074+(grit-.5)*.082
    elif atlas=="plaster":
        erosion=np.maximum(.42-marks,0)*(.51+grit*.49)*contrast
        val+=(grit-.5)*.21-erosion*.31
        height+=grit*.079-erosion*.23
        rough=.91+(fine-.5)*.09
        ao-=erosion*.19
    elif atlas=="frieze":
        wave=np.abs((u*3.0)%1-.5)
        fleur=np.exp(-np.abs(v-.32-wave*.64)*31)+np.exp(-np.abs(v-.70+wave*.49)*34)
        border=np.exp(-np.abs(v-.12)*65)+np.exp(-np.abs(v-.88)*65)
        etch=np.clip(fleur+border,0,1)
        val-=etch*.46
        height-=etch*.22
        ao-=etch*.27
    elif atlas=="rattan":
        row=(np.floor(v*10)%2)
        along=np.cos((u*23+row*.50)*2*np.pi)
        cross=np.cos(v*10*2*np.pi)
        val+=along*.115+cross*.105+(grit-.5)*.11
        height+=along*.135+cross*.088
    elif atlas=="bamboo":
        joints=np.exp(-np.abs(np.sin(v*7*np.pi))*15)
        bamboo=np.cos((u*26+wide*.38)*2*np.pi)
        val+=bamboo*.071+joints*.17
        height+=joints*.105+bamboo*.016
        rough=.79-joints*.12
    elif atlas=="hide":
        val+=(marks-.5)*.27+(grit-.5)*.24
        height+=grit*.047+marks*.08
        rough=.83+(fine-.5)*.12
    elif atlas=="cut":
        radial=np.hypot(u-.43,v-.52)
        rings=np.cos(radial*165+2.5*marks)
        val+=rings*.095
        height+=rings*.032

    rgb=val[...,None]*np.array(base)*(1 if aged else 1.075)
    orm=np.stack([ao,np.broadcast_to(np.clip(rough,.25,.98),u.shape),np.zeros_like(u)],axis=-1)
    dy,dx=np.gradient(height.astype(np.float32))
    dx*=size*.052;dy*=size*.052
    norm=np.sqrt(1+dx*dx+dy*dy)
    normal=(np.stack([-dx/norm,dy/norm,1/norm],axis=-1)+1)*127.5
    return [np.uint8(np.clip(im,0,255).round()) for im in (rgb,normal,orm*255)]


def bake(job):
    atlas,lod,size=job
    gid,base=RECIPES[atlas]
    dst=OUT/lod
    dst.mkdir(parents=True,exist_ok=True)
    for condition in ("aged","new"):
        for channel,im in zip(("albedo","normal","orm"),art_map(atlas,size,condition,gid,base)):
            Image.fromarray(im).save(dst/f"{atlas}-{condition}-{channel}.png",compress_level=3)


if __name__=="__main__":
    jobs=[(atlas,lod,size) for atlas in RECIPES for lod,size in (("high",1024),("low",256))]
    with ProcessPoolExecutor(max_workers=4) as pool:list(pool.map(bake,jobs))
