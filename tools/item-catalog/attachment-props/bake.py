"""Build material maps from only the three numbered reference PNGs."""
from pathlib import Path
import hashlib
import json

import cv2
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[3]/'art/item/attachment-props-v1'
# Pixel coordinates select visible surfaces in the attachments, before UV baking.
PATCHES={
 'ref-01':{
  'bone':((58,101,81,116),.72,0), 'recess':((54,120,61,129),.85,0),
  'chain':((79,10,87,52),.62,.76), 'boot':((38,250,51,275),.78,0),
  'bootBand':((38,241,48,252),.83,0), 'sole':((30,295,45,306),.84,0),
 },
 'ref-02':{
  'hide':((28,95,69,124),.76,0), 'lining':((35,79,68,87),.85,0),
  'rim':((29,84,62,94),.73,0), 'strap':((70,80,78,95),.75,0),
  'buckle':((72,96,84,111),.47,.72), 'thread':((64,113,68,121),.87,0),
  'shaft':((44,48,72,76),.62,0), 'binding':((49,65,53,79),.82,0),
  'feather':((32,32,53,46),.90,0), 'featherDark':((21,35,30,50),.90,0),
 },
 'ref-03':{
  'paper':((92,18,116,42),.81,0), 'paperEdge':((68,49,80,62),.81,0),
  'ribbon':((84,36,100,49),.81,0), 'wood':((62,61,76,71),.64,0),
  'collar':((75,61,85,71),.44,.65),
 },
}
TYPES={'chain':'metal','buckle':'metal','collar':'metal','ribbon':'cloth','thread':'cloth','bootBand':'leather',
       'boot':'leather','sole':'leather','hide':'leather','lining':'leather','rim':'leather','strap':'leather',
       'shaft':'wood','wood':'wood','paper':'paper','paperEdge':'paper','feather':'feather','featherDark':'feather'}


def sample(image,box,role):
    left,top,right,bottom=box
    patch=image[top:bottom,left:right]
    rgb=patch[...,:3].astype(np.float32)/255
    mask=patch[...,3]>170
    if not mask.any():
        raise ValueError(f'Empty reference region {role}')
    pixels=rgb[mask]
    hsv=cv2.cvtColor(pixels.reshape(-1,1,3),cv2.COLOR_RGB2HSV).reshape(-1,3)
    wanted=np.ones(len(pixels),dtype=bool)
    if role=='ribbon':
        wanted=(hsv[:,0]>170)&(hsv[:,0]<264)&(hsv[:,1]>.27)
    elif role in ('paper','paperEdge'):
        wanted=(hsv[:,0]>29)&(hsv[:,0]<63)&(hsv[:,2]>.63)&(hsv[:,1]<.57)
    elif role in ('buckle','collar','binding','thread'):
        wanted=(hsv[:,0]>24)&(hsv[:,0]<62)&(hsv[:,1]>.19)&(hsv[:,2]>.44)
    elif role.startswith('feather'):
        wanted=(hsv[:,2]>.53)&(hsv[:,1]<.43)
    if wanted.sum()>5:
        pixels=pixels[wanted]
    shade=np.median(pixels,axis=0)
    result=np.where(mask[...,None],rgb,shade)
    result=np.concatenate((result,result[:,::-1]),axis=1)
    result=np.concatenate((result,result[::-1]),axis=0)
    return result,shade


def material(paint,shade,size,role,roughness,metallic,aged):
    u,v=np.meshgrid((np.arange(size,dtype=np.float32)+.5)/size,(np.arange(size,dtype=np.float32)+.5)/size)
    seed=int(hashlib.sha256(role.encode()).hexdigest()[:8],16)
    rng=np.random.default_rng(seed)
    texture=cv2.resize(paint,(size,size),interpolation=cv2.INTER_CUBIC)
    grey=cv2.cvtColor(texture,cv2.COLOR_RGB2GRAY)
    light=cv2.resize(cv2.GaussianBlur(cv2.resize(grey,(64,64)),(0,0),5),(size,size))
    relief=grey-light
    noise=cv2.resize(rng.normal(0,.39,(99,99)).astype(np.float32),(size,size),interpolation=cv2.INTER_CUBIC)
    material_type=TYPES.get(role,'bone')
    if material_type=='cloth':
        grain=np.sin(2*np.pi*u*74)*np.sin(2*np.pi*v*63)*.047
    elif material_type=='wood':
        grain=np.sin(2*np.pi*(u*37+np.sin(v*7+u*2)*.17))*.044
    elif material_type=='feather':
        grain=np.sin(2*np.pi*(v*64-np.abs(u-.5)*32))*.037
    else:
        grain=noise*.064
    dirt=np.maximum(0,np.sin(u*14.3+np.sin(v*7))*np.cos(v*19+u*6))**2
    weather=(.096 if aged else .020)*dirt
    shade=np.clip(.026+shade*(1.01 if aged else 1.08),.025,.92)
    if role=='recess':
        shade*=.36
    if role=='lining':
        shade*=.61
    color=np.clip(shade+.30*(texture-np.mean(texture,axis=(0,1)))+
                  (.29*relief+grain*.48-weather)[...,None],.010,.96)
    height=.042*relief+.020*grain-.018*weather
    dy,dx=np.gradient(height)
    strength=10 if size==1024 else 6
    normal=np.stack((-dx*strength,dy*strength,np.ones_like(grey)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    orm=np.stack((.98-.23*np.maximum(-relief,0)-.6*weather,
                  roughness+.055*(aged)+.14*grain,
                  np.full_like(grey,metallic)),axis=-1)
    return dict(albedo=color,normal=normal*.5+.5,orm=orm)


if __name__=='__main__':
    sources={}
    for item,roles in PATCHES.items():
        file=ROOT/'references'/f'{item}.png'
        image=np.asarray(Image.open(file).convert('RGBA'))
        sources[item]={'reference':str(file.relative_to(ROOT)),
          'sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'patches':{}}
        for role,(box,roughness,metallic) in roles.items():
            paint,shade=sample(image,box,role)
            sources[item]['patches'][role]={'boundsPx':box,'medianRgb':np.round(shade*255).astype(int).tolist()}
            for lod,size in [('high',1024),('low',256)]:
                folder=ROOT/'textures'/item/lod
                folder.mkdir(parents=True,exist_ok=True)
                for state in ('new','aged'):
                    for name,pixels in material(paint,shade,size,role,roughness,metallic,state=='aged').items():
                        Image.fromarray(np.uint8(np.clip(pixels,0,1)*255+.5)).save(
                            folder/f'{role}-{state}-{name}.png',compress_level=3)
        print(item,'PBR textures baked',flush=True)
    (ROOT/'materials.json').write_text(json.dumps(sources,indent=2)+'\n')
