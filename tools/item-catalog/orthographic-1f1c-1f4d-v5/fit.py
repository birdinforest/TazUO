"""Fit projected 3D silhouettes using only a yaw, one scale and a translation."""
from pathlib import Path
import argparse
import json
import math
import sys

import cv2
import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
PACKAGE=HERE.parents[2]/'art/item/1f1c-1f4d-orthographic-v5'
OLD=PACKAGE.with_name('1f1c-1f4d-orthographic-v4')
sys.path.insert(0,str(HERE.parent))
from glb import checksum, read_glb

cv2.setNumThreads(1)
PX=22/1.16
PZ=4/.126
SUB=4
PAD=22


def mesh_triangles(file):
    doc,data=read_glb(file,binary=True)
    triangles=[]
    for mesh in doc['meshes']:
        for primitive in mesh['primitives']:
            assert primitive.get('mode',4)==4 and 'indices' not in primitive,file
            accessor=doc['accessors'][primitive['attributes']['POSITION']]
            view=doc['bufferViews'][accessor['bufferView']]
            assert accessor['type']=='VEC3' and accessor['componentType']==5126
            assert view.get('byteStride',12)==12
            offset=view.get('byteOffset',0)+accessor.get('byteOffset',0)
            triangles.append(np.frombuffer(data,dtype='<f4',count=3*accessor['count'],offset=offset).reshape(-1,3,3))
    return np.concatenate(triangles)


def silhouette(triangles,yaw=0):
    x,y,z=triangles.transpose(2,0,1)
    c,s=math.cos(yaw),math.sin(yaw)
    xr,zr=c*x+s*z,-s*x+c*z
    points=np.stack(((xr-zr)*PX,(xr+zr)*PX-y*PZ),axis=-1)*SUB
    origin=np.floor(points.min(axis=(0,1))).astype(int)-2
    right=np.ceil(points.max(axis=(0,1))).astype(int)+3
    points=np.round(points-origin).astype(np.int32)
    a,b=points[:,1,:]-points[:,0,:],points[:,2,:]-points[:,0,:]
    segments=a[:,0]*b[:,1]-a[:,1]*b[:,0]
    shape=np.zeros((right[1]-origin[1],right[0]-origin[0]),dtype=np.uint8)
    for tri in points[segments!=0]:
        cv2.fillConvexPoly(shape,tri,1)
    px,py,w,h=cv2.boundingRect(shape)
    return shape[py:py+h,px:px+w],(origin+[px,py])/SUB


def raster_reference(file):
    data=np.asarray(Image.open(file).convert('RGBA'))
    mask=np.uint8(data[...,3]>=128)
    up=cv2.resize(mask,None,fx=SUB,fy=SUB,interpolation=cv2.INTER_NEAREST)
    return np.pad(up,SUB*PAD),cv2.boundingRect(np.pad(up,SUB*PAD))


def float_iou(ref,binmask,at):
    x,y=map(int,at)
    h,w=binmask.shape
    assert 0<=x<=ref.shape[1]-w and 0<=y<=ref.shape[0]-h,(binmask.shape,at,ref.shape)
    overlap=int(np.logical_and(ref[y:y+h,x:x+w],binmask).sum())
    return overlap/(int(ref.sum())+int(binmask.sum())-overlap)


def existing(item,graphic,ref,folder):
    triangles=mesh_triangles(folder/f'{graphic}-low.glb')
    mask,corner=silhouette(triangles)
    at=np.rint((np.asarray(item['foot'])+corner+PAD)*SUB)
    return float_iou(ref,mask,at)


def candidate(ref,bounds,shape,corner,scale):
    x,y,w,h=bounds
    n=np.maximum(1,np.rint(np.asarray(shape.shape[::-1])*scale).astype(int))
    if np.any(n>=np.asarray(ref.shape[::-1])):
        return None
    mask=cv2.resize(shape,tuple(n),interpolation=cv2.INTER_NEAREST)
    centered=np.rint(np.array([x+w*.5,y+h*.5])-n*.5).astype(int)
    lo=np.maximum(0,centered-3*SUB)
    hi=np.minimum(np.asarray(ref.shape[::-1])-n,centered+3*SUB)
    if np.any(hi<lo):
        return None
    m=ref[lo[1]:hi[1]+n[1],lo[0]:hi[0]+n[0]]
    scores=cv2.matchTemplate(m,mask,cv2.TM_CCORR)
    yy,xx=np.indices(scores.shape)
    # Among equal overlaps favor the bounding-box center, thereby reducing anchor drift.
    dist=(xx+lo[0]-centered[0])**2+(yy+lo[1]-centered[1])**2
    j,i=np.unravel_index(np.argmax(scores-dist*.012),scores.shape)
    at=lo+[i,j]
    return float_iou(ref,mask,at),at/SUB-PAD-corner*scale


def fit(item,graphic):
    raw=mesh_triangles(PACKAGE/'geometry-raw'/f'{graphic}.glb')
    ref,bounds=raster_reference(PACKAGE/'source'/f'{graphic}.png')
    before=existing(item,graphic,ref,OLD/'geometry')
    if item['form']=='bedroll':
        mask,corner=silhouette(raw)
        at=np.rint((np.asarray(item['foot'])+corner+PAD)*SUB)
        return {'policy':'fixed map tile','v4IoU':round(before,5),
                'fittedIoU':round(float_iou(ref,mask,at),5)}
    allowed={'scroll':14,'sign':10,'pedestal':13,'brazier':13,'tools':16,'bonework':38}[item['form']]
    if item.get('partGuide'):
        allowed=10
    best=None
    def evaluate(angle,scales=None):
        nonlocal best
        yaw=math.radians(angle)
        mask,corner=silhouette(raw,yaw)
        ratios=np.asarray(bounds[2:])/np.asarray(mask.shape[::-1])
        base=math.sqrt(np.prod(ratios))
        if scales is None:
            scales=np.concatenate((np.linspace(base*.74,base*1.22,10),ratios))
        for scale in scales:
            if not .15<=scale<=3.2:
                continue
            result=candidate(ref,bounds,mask,corner,scale)
            if result is None:
                continue
            iou,pivot=result
            score=iou-.00013*abs(angle)-.003*abs(math.log(scale/base))
            if best is None or score>best[0]:
                best=(score,angle,float(scale),iou,pivot)
    for angle in np.linspace(-allowed,allowed,9):
        evaluate(float(angle))
    _,a,s,_,_=best
    for angle in np.clip([a-allowed/10,a,a+allowed/10],-allowed,allowed):
        evaluate(float(angle),np.linspace(s*.95,s*1.05,7))
    _,angle,scale,iou,pivot=best
    sx,sy=pivot-np.asarray(item['foot'])
    resting=item['form']=='bonework' and item['spriteHeightPx']<=50
    if resting:
        y=-float(raw[:,:,1].min())*scale
        h=(sy+y*PZ)/PX
        offset=[(h+sx/PX)/2,y,(h-sx/PX)/2]
    else:
        offset=[sx/(2*PX),-sy/PZ,-sx/(2*PX)]
    return {'policy':'rigid yaw plus uniform scale and attachment translation',
            'yawRad':round(math.radians(angle),8),'uniformScale':round(scale,8),
            'offsetM':[round(x,8) for x in offset],'v4IoU':round(before,5),'fittedIoU':round(iou,5),
            'yawLimitDeg':allowed,'rasterSamplesPerSourcePx':SUB}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('graphics',nargs='*')
    args=parser.parse_args()
    doc=json.loads((PACKAGE/'design.json').read_text())
    records=doc['items']
    refinement_file=PACKAGE/'projection-refinements.json'
    refinements=json.loads(refinement_file.read_text()) if refinement_file.exists() else {}
    for graphic in args.graphics or list(records):
        item=records[graphic]
        value=fit(item,graphic)
        item['silhouetteCheck']=value
        if 'yawRad' in value:
            item['poseFit']=dict(value)
        refinement=refinements.get(graphic)
        if (refinement and 'poseFit' in item
                and checksum(PACKAGE/'geometry-raw'/f'{graphic}.glb')==refinement['rawGeometrySha256']
                and checksum(PACKAGE/'source'/f'{graphic}.png')==refinement['sourceSha256']):
            item['poseFit'].update(refinement['pose'])
            item['silhouetteCheck']['webglRefinement']=refinement['webglRefinement']
        print(graphic,value['v4IoU'],value['fittedIoU'],flush=True)
    out=PACKAGE/'design.json'
    temp=out.with_suffix('.tmp')
    temp.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
    temp.replace(out)

if __name__=='__main__':
    main()
