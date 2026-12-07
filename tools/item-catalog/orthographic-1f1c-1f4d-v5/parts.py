"""Record pose and relative size guides for source sprites with separate bone pieces."""
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

PACK=Path(__file__).resolve().parents[3]/'art/item/1f1c-1f4d-orthographic-v5'
GRAPHICS=('1B19','1B1A','1D8E','1D90')
TILE=22/1.16
doc=json.loads((PACK/'design.json').read_text())
for g in GRAPHICS:
    item=doc['items'][g]
    alpha=np.asarray(Image.open(PACK/'source'/f'{g}.png').convert('RGBA'))[...,3]
    count,labels,stats,_=cv2.connectedComponentsWithStats(np.uint8(alpha>=128),connectivity=8)
    box=item['spriteBox']
    center=np.array([(box[0]+box[2])/2,(box[1]+box[3])/2])
    pieces=[]
    for i in sorted(range(1,count),key=lambda i:-stats[i,cv2.CC_STAT_AREA]):
        ys,xs=np.nonzero(labels==i)
        if len(xs)<12:
            continue
        xy=np.column_stack((xs+.5,ys+.5))
        median=xy.mean(axis=0)
        eig,vectors=np.linalg.eigh(np.cov(xy.T))
        major=vectors[:,1]
        direction=major if major[1]>=0 else -major
        axis=(xy-median)@direction
        q=np.quantile(axis,[.052,.948])
        if g in ('1B19','1B1A'):
            # Taper a gently curved shaft instead of extruding the fragment mask.
            bend=(1 if g=='1B19' else -1)*[.28,.8,.25][len(pieces)]
            middle=median+np.array([direction[1],-direction[0]])*bend
        else:
            middle=median
        screen=[median+direction*q[0],middle,median+direction*q[1]]
        ys_world=[.036,.044,.036] if g<'1C00' else [.043,.055,.043]
        points=[]
        for point,y in zip(screen,ys_world,strict=True):
            x,z=point-center
            v=(z+y*4/.126)/TILE
            u=x/TILE
            points.append([round((v+u)/2,5),y,round((v-u)/2,5)])
        rad=min(.048,max(.015,float(np.sqrt(eig[0]))*.032))
        pieces.append({'pointsM':points,'shaftRadius':round(rad,5),'sourceAreaPx':len(xs)})
    assert len(pieces)==(3 if g<'1C00' else 2)
    item['partGuide']=pieces
    item['partGuideEvidence']='Distinct source components constrain the relative centers, length and orientation of rounded 3D shafts.'
(PACK/'design.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
