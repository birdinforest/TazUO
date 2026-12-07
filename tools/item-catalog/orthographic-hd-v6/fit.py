"""Fit an intact 3D pose to both numbered sprites using the UO projection."""
from importlib.util import module_from_spec, spec_from_file_location
import math

import cv2
import numpy as np

from prepare import OUT, V5, write

old_script = OUT.parents[2] / 'tools/item-catalog/orthographic-1f1c-1f4d-v5/fit.py'
spec = spec_from_file_location('v5_fit', old_script)
v5_fit = module_from_spec(spec)
spec.loader.exec_module(v5_fit)

PX, PZ, SUB, PAD = v5_fit.PX, v5_fit.PZ, v5_fit.SUB, v5_fit.PAD


def hd_mask(path):
    rgba = v5_fit.Image.open(path).convert('RGBA')
    # HD albedo shares the original logical canvas and already equals SUB×.
    return np.pad(np.uint8(np.asarray(rgba)[...,3]>=128), SUB * PAD)


def fit(graphic, item):
    raw = v5_fit.mesh_triangles(OUT/'geometry-raw'/f'{graphic}.glb')
    ref, bounds = v5_fit.raster_reference(OUT/'source'/f'{graphic}.png')
    hd = hd_mask(OUT/'hd'/f'{graphic}.png')
    assert ref.shape==hd.shape,graphic
    before = [v5_fit.existing(item,graphic,mask,V5/'geometry') for mask in (ref,hd)]
    pose = (0,1.,np.zeros(3))
    if item['form']!='bedroll':
        bound = {'scroll':16,'sign':12,'pedestal':20,'brazier':18,'tools':18,'bonework':42}[item['form']]
        if item.get('partGuide') or item.get('hdBoneParts'):
            bound = 12
        best = None
        def evaluate(angle, scales=None):
            nonlocal best
            shape, corner = v5_fit.silhouette(raw,math.radians(angle))
            ratios = np.asarray(bounds[2:])/np.asarray(shape.shape[::-1])
            base = math.sqrt(np.prod(ratios))
            if scales is None:
                scales = [*np.linspace(base*.73,base*1.24,12),*ratios]
            for scale in scales:
                if not .15<=scale<=3.4:
                    continue
                proposed=v5_fit.candidate(ref,bounds,shape,corner,scale)
                if not proposed:
                    continue
                score,pixel=proposed
                n=np.maximum(1,np.rint(np.asarray(shape.shape[::-1])*scale).astype(int))
                resized=cv2.resize(shape,tuple(n),interpolation=cv2.INTER_NEAREST)
                xy=np.rint((pixel+PAD+corner*scale)*SUB).astype(int)
                hd_score=v5_fit.float_iou(hd,resized,xy)
                merit=score*.82+hd_score*.18-.00014*abs(angle)-.005*abs(math.log(scale/base))
                if best is None or merit>best[0]:
                    best=merit,angle,float(scale),pixel
        for angle in np.linspace(-bound,bound,13):
            evaluate(float(angle))
        _,angle,scale,_=best
        for a in np.clip([angle-bound/16,angle,angle+bound/16],-bound,bound):
            evaluate(float(a),np.linspace(scale*.94,scale*1.06,11))
        _,angle,scale,pixel=best
        sx,sy=pixel-np.asarray(item['foot'])
        hanging=item['form']=='sign' or (item['form']=='bonework' and item['spriteHeightPx']>50)
        if hanging:
            offset=[sx/(2*PX),-sy/PZ,-sx/(2*PX)]
        else:
            y=-float(raw[:,:,1].min())*scale
            ground=(sy+y*PZ)/PX
            offset=[(ground+sx/PX)/2,y,(ground-sx/PX)/2]
        pose=math.radians(angle),scale,np.asarray(offset)

    yaw,scale,offset=pose
    moved=raw.copy()
    c,s=math.cos(yaw),math.sin(yaw)
    moved[...,0]=c*raw[...,0]+s*raw[...,2]
    moved[...,2]=-s*raw[...,0]+c*raw[...,2]
    moved=moved*scale+offset
    fitted,corner=v5_fit.silhouette(moved)
    xy=np.rint((corner+np.asarray(item['foot'])+PAD)*SUB)
    after=[v5_fit.float_iou(mask,fitted,xy) for mask in (ref,hd)]
    result={'policy':'fixed map join planes' if item['form']=='bedroll' else 'yaw, uniform scale and attachment translation',
            'yawRad':round(yaw,8),'uniformScale':round(scale,8),'offsetM':[round(float(x),8) for x in offset],
            'rasterSamplesPerSourcePx':SUB,'v5IoU':[round(n,5) for n in before],
            'v6IoU':[round(n,5) for n in after],'referenceOrder':['UO original','HD']}
    return result


if __name__=='__main__':
    import json
    import sys
    design=json.loads((OUT/'design.json').read_text())
    for graphic in sys.argv[1:] or design['items']:
        item=design['items'][graphic]
        result=fit(graphic,item)
        item['poseFit']=result
        item['silhouetteCheck']=result
        print(graphic, result['v5IoU'], result['v6IoU'], flush=True)
    write(OUT/'design.json',design)
