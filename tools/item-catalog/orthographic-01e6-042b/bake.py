#!/usr/bin/env python3
"""Locally authored material atlases and small original framed illustrations."""
from concurrent.futures import ProcessPoolExecutor
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[2]/"art/item/01e6-042b-orthographic-v2/textures"
loader=spec_from_file_location("surface",HERE.parent/"orthographic-00ec-01e5/bake.py")
shared=module_from_spec(loader)
loader.loader.exec_module(shared)

RECIPES={
 "rubble":("01E8","rubble",[115,108,96]),"ivory":("03C7","sand",[164,133,94]),
 "moss":("0241","rubble",[97,100,73]),"block":("02CB","ironstone",[132,133,128]),
 "cave":("025C","ironstone",[112,109,91]),"earth":("040B","hide",[109,98,79]),
 "marble":("0291","marble",[173,173,164]),"trim":("029D","trim",[191,188,168]),
 "sand":("024F","sand",[186,142,95]),"plaster":("0201","plaster",[191,170,138]),
 "worn":("0390","plaster",[152,133,111]),"quoin":("01FF","sand",[158,121,81]),
 "oak":("0380","oak",[128,86,55]),"log":("0229","log",[131,88,56]),"cut":("0229","cut",[169,132,86]),
 "bamboo":("0210","bamboo",[143,137,80]),"cloth":("01F0","hide",[178,171,156]),
 "hide":("022C","hide",[138,105,53]),"ivory-bone":("0224","trim",[174,158,119]),
 "metal":("03A3","plaster",[158,166,173]),"rope":("03A6","bamboo",[149,105,61]),
 "carpet":("03E3","rattan",[181,157,147]),"paper":("02DD","marble",[193,170,125]),
 "engraved":("0259","frieze",[167,121,78]),"glass":("0240","marble",[216,220,222]),
}
ART=[
 ("#312116","#391e16","#657239","#c19748"),
 ("#30261e","#81442a","#829344","#d8b357"),
 ("#313727","#42745a","#85983d","#d9ae49"),
 ("#30241d","#703324","#bf7c44","#e3bd68"),
 ("#252719","#255d3f","#78943e","#e3c96d"),
 ("#2a253e","#493e57","#754a44","#b48651"),
 ("#241a2d","#45314c","#794257","#d3a464"),
]


def painting(size,index,aged):
    S=512
    bg,mid,kin,hi=ART[index]
    image=Image.new("RGB",(S,S),bg)
    draw=ImageDraw.Draw(image)
    rng=np.random.default_rng(index+313)
    for k in range(33):
        y=int(rng.integers(35,474))
        x=int(rng.integers(-60,480))
        draw.ellipse((x,y,x+int(rng.integers(72,390)),y+int(rng.integers(22,146))),fill=(mid,kin,bg)[k%3])
    cx=248+(index%3-1)*34
    draw.polygon([(cx-124,467),(cx-63,288),(cx-32,241),(cx+31,242),(cx+90,476)],fill=kin)
    draw.ellipse((cx-39,158,cx+43,270),fill=hi)
    draw.polygon([(cx-34,190),(cx-42,159),(cx+5,130),(cx+41,151),(cx+47,198)],fill=bg)
    draw.polygon([(cx+44,278),(cx+107,303),(cx+183,213),(cx+162,205),(cx+99,270)],fill=hi)
    if index==0:
        for points in [[(290,0),(338,0),(218,180),(154,353)],[(432,512),(391,512),(348,289),(297,219)]]:
            draw.polygon(points,fill='#4c3625')
    paint=np.array(image.filter(ImageFilter.GaussianBlur(3.3)).resize((size,size)),dtype=float)
    paint*= (1+(rng.random((size,size,1))-.5)*(.27 if aged else .15))
    paint=np.uint8(np.clip(paint*(.92 if aged else 1),0,255))
    normal=np.zeros_like(paint);normal[:]=[127,127,255]
    orm=np.zeros_like(paint);orm[:]=[246,231 if aged else 207,0]
    return [paint,normal,orm]


def save(job):
    key,lod,size=job
    dst=OUT/lod
    dst.mkdir(parents=True,exist_ok=True)
    for condition in ("aged","new"):
        if key.startswith("art"):
            images=painting(size,int(key[3:]),condition=="aged")
        else:
            gid,formula,palette=RECIPES[key]
            images=shared.art_map(formula,size,condition,gid,palette)
            if key in {"metal","glass"}:
                images[2][:,:,1]=146 if key=="metal" and condition=="aged" else 98 if key=="metal" else 65
                images[2][:,:,2]=172 if key=="metal" else 55
        for channel,img in zip(("albedo","normal","orm"),images):
            Image.fromarray(img).save(dst/f"{key}-{condition}-{channel}.png",compress_level=3)


if __name__=="__main__":
    jobs=[(key,lod,size) for key in [*RECIPES,*(f"art{i}" for i in range(7))]
          for lod,size in (("high",1024),("low",256))]
    with ProcessPoolExecutor(max_workers=4) as pool:list(pool.map(save,jobs))
