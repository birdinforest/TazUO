"""Bake UV-space PBR from selected HD surface regions and independent relief."""
from collections import defaultdict
from pathlib import Path
from shutil import copy2
import argparse
import json

import cv2
import numpy as np
from PIL import Image

from prepare import OUT, V5, flat_patch, foreground

REGIONS = {
    'lettered': {
        '1F28': [(.10,.477),(.949,.124),(.949,.498),(.10,.918)],
        '1F29': [(.037,.115),(.848,.476),(.848,.880),(.037,.498)],
    },
    'writing': {'1F23': [(.482,.213),(.785,.464),(.544,.744),(.242,.487)]},
    'stoneCap': {'1F2A': [(.514,.022),(.958,.165),(.503,.249),(.050,.154)]},
}
SURFACES = {
    'bonework': ('bone',),
    'scroll': ('paper','ribbon'),
    'bedroll': ('cloth',),
    'sign': ('lettered',),
    'pedestal': ('stone','stoneCap'),
    'brazier': ('coal','ember'),
    'tools': ('leather',),
}
ROUGHNESS = {'bone':.71,'paper':.86,'ribbon':.88,'cloth':.90,'lettered':.78,
             'writing':.86,'stone':.82,'stoneCap':.84,'coal':.87,'ember':.86,'leather':.67}


def copy_shared():
    for lod in ('high','low'):
        dest=OUT/'textures'/lod
        for file in (V5/'textures'/lod).glob('*.png'):
            target=dest/file.name
            if not target.exists():
                copy2(file,target)


def uv_sample(rgba, item, role):
    graphic=item['graphic']
    h,w=rgba.shape[:2]
    mask=rgba[...,3]>224
    rgb=rgba[...,:3]
    hsv=cv2.cvtColor(rgb,cv2.COLOR_RGB2HSV)
    saturation,value=hsv[...,1],hsv[...,2]
    yy,xx=np.indices((h,w),dtype=np.float32)
    if role in REGIONS:
        return flat_patch(rgba,REGIONS[role][graphic],384), 'rectified front plane'
    if role=='cloth':
        corners=([(.49,.04),(.94,.49),(.51,.95),(.06,.52)] if item['bridgeAxis']=='z' else
                 [(.51,.95),(.06,.52),(.49,.04),(.94,.49)])
        return flat_patch(rgba,corners,384), 'rectified fabric and seam'
    if role=='paper':
        mask &= (value>135)&(saturation<152)&(hsv[...,0]>12)&(hsv[...,0]<37)
    elif role=='ribbon':
        swatch=np.uint8([[item['band']]])
        hue=int(cv2.cvtColor(swatch,cv2.COLOR_RGB2HSV)[0,0,0])
        distance=np.abs(hsv[...,0].astype(int)-hue)
        mask &= (np.minimum(distance,180-distance)<17)&(saturation>70)&(value>85)
    elif role=='bone':
        mask &= (value>135)&(saturation<133)
    elif role=='coal':
        mask &= (value<151)&(saturation<145)&(yy>h*.18)&(yy<h*.83)
    elif role=='ember':
        mask &= (hsv[...,0]<46)&(value>151)&(saturation>155)&(yy>h*.16)&(yy<h*.82)
    elif role=='leather':
        mask &= (yy>h*.59)&(yy<h*.93)&(xx>w*.21)&(xx<w*.78)&(value>49)
    distance=cv2.distanceTransform(np.uint8(mask),cv2.DIST_L2,5)
    if distance.max()<3:
        distance=cv2.distanceTransform(np.uint8(rgba[...,3]>224),cv2.DIST_L2,5)
    y,x=np.unravel_index(np.argmax(distance),distance.shape)
    r=max(2,min(round(w*.18),round(h*.18),int(distance[y,x]*.68)))
    patch=rgba[max(0,y-r):y+r+1,max(0,x-r):x+r+1]
    horizontal=np.concatenate((patch,patch[:,::-1]),axis=1)
    detail=np.concatenate((horizontal,horizontal[::-1]),axis=0)
    return detail, [int(x-r),int(y-r),int(x+r+1),int(y+r+1)]


def material(rgba, role, item, size, state):
    sample=cv2.resize(rgba,(size,size),interpolation=cv2.INTER_CUBIC).astype(np.float32)/255
    op=sample[...,3]>.66
    rgb=sample[...,:3]
    lum=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
    target=np.asarray(item['hdPalette'],np.float32)/255
    if role=='ribbon':
        target=np.asarray(item['band'],np.float32)/255
    if role=='ember':
        target=np.array([.88,.29,.057],np.float32)
    if role=='coal':
        target=np.array([.34,.307,.278],np.float32)
    if role=='paper':
        target=np.maximum(target,[.68,.55,.37]).astype(np.float32)
    if role=='bone':
        target=np.clip(target*1.13,[.65,.55,.44],[.94,.89,.79]).astype(np.float32)
    if role=='leather':
        target=(.48*target+.52*np.array([.54,.46,.38])).astype(np.float32)
    if role=='stone':
        target=(.43*target+.57*np.array([.66,.64,.59])).astype(np.float32)

    # Flatten broad lighting for UV use, keeping selected paint marks, grain and texture chroma.
    default=np.median(rgb[op],axis=0) if op.any() else target
    rgb=np.where(op[...,None],rgb,default)
    lum=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
    broad=cv2.resize(
        cv2.GaussianBlur(cv2.resize(lum,(128,128),interpolation=cv2.INTER_AREA),(0,0),10),(size,size))
    detail=lum-broad
    if role=='writing':
        grain=np.clip(detail,-.34,.21)
        color=np.array([.76,.644,.46])+.90*grain[...,None]
    elif role in ('lettered','cloth','stoneCap'):
        color=rgb*.90+.13-.42*(broad-np.mean(broad))[...,None]
    else:
        sample_chroma=rgb-lum[...,None]
        color=target+.58*detail[...,None]+.26*(sample_chroma-np.median(sample_chroma,axis=(0,1)))
    uv=(np.arange(size,dtype=np.float32)+.5)/size
    u,v=np.meshgrid(uv,uv)
    noise=np.random.default_rng(int(item['hdMasterGraphic'],16)+len(role)*91).random((size,size),dtype=np.float32)-.5
    grain=noise*.034+.012*np.sin(66*u+4*np.sin(v*19))*np.cos(53*v+3*u)
    weave=np.sin(u*2*np.pi*62)*np.sin(v*2*np.pi*78) if role in ('ribbon','cloth') else noise*.36
    patina=np.maximum(0,.52*np.sin(21*u+7*v)+.41*np.sin(23*v-16*u))**2
    weather=.18 if state=='aged' else .024
    color=np.clip(color+(grain + .018*weave - weather*patina)[...,None],.01,.98)
    relief=.032*detail+.012*weave+.014*noise
    if role in ('lettered','cloth','writing','stoneCap'):
        relief+=.046*detail
    if state=='aged':
        relief-=.012*patina
    dy,dx=np.gradient(relief)
    strength=9 if size==1024 else 5
    normal=np.stack((-dx*strength,-dy*strength,np.ones_like(lum)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    rough=np.clip(ROUGHNESS[role]+.07*patina+.028*weave+.032*(state=='aged'),.1,1.)
    occlusion=np.clip(.98-.42*np.maximum(0,-detail)-.073*patina,.56,1.)
    metal=np.zeros_like(occlusion)
    return {'albedo':color,'normal':normal*.5+.5,'orm':np.stack((occlusion,rough,metal),axis=-1)}


def bake():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('graphics',nargs='*')
    args=parser.parse_args()
    design=json.loads((OUT/'design.json').read_text())['items']
    copy_shared()
    refs=defaultdict(dict)
    seen=set()
    for graphic in args.graphics or design:
        item=design[graphic]
        prefix=item['materialPrefix']
        if prefix in seen:
            continue
        master=item['hdMasterGraphic']
        item=design[master]
        seen.add(prefix)
        rgba=foreground(OUT/'masters'/f'{master}.png')
        roles=SURFACES[item['form']]
        if item['form']=='scroll' and not item['rolled']:
            roles=('paper','writing')
        for role in roles:
            patch,evidence=uv_sample(rgba,item,role)
            refs[master][role]=evidence
            for lod,size in (('high',1024),('low',256)):
                for condition in ('new','aged'):
                    for channel,data in material(patch,role,item,size,condition).items():
                        file=OUT/'textures'/lod/f'{prefix}-{role}-{condition}-{channel}.png'
                        pixels=np.uint8(np.clip(data,0,1)*255+.5)
                        Image.fromarray(pixels).save(file,compress_level=3)
        print('HD texture',master,','.join(roles),flush=True)
    report=OUT/'hd-uv-sources.json'
    current=json.loads(report.read_text()) if report.exists() and args.graphics else {}
    current.update(refs)
    report.write_text(json.dumps(current,indent=2)+'\n')


if __name__=='__main__':
    bake()
