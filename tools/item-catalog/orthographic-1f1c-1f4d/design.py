"""Measure each Graphic and assign object-space parameters for the 50-item batch."""
from pathlib import Path
import json

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parents[3] / 'art/item/1f1c-1f4d-orthographic-v2'
FORMS = {
    'magical crystal': ('crystal', 'crystal'), 'head': ('skull', 'limestone'),
    'scroll': ('scroll', 'paper'), 'bedroll': ('bedroll', 'linen'),
    'sign': ('sign', 'oak'), 'pedestal': ('pedestal', 'limestone'),
    'brazier': ('brazier', 'iron'), 'bowyer tools': ('tools', 'iron'),
}
BEDROLL = {'1F24': ('x','positive'), '1F25': ('x','negative'),
           '1F26': ('z','positive'), '1F27': ('z','negative')}
FORMS_EVIDENCE = {
    'crystal':'Pointed stone, collar and plinth; unseen facets are inferred.',
    'skull':'Ornamental skull shape with brow, recessed eyes and jaw. Roll follows the static sprite pose.',
    'scroll':'Paper roll, rib of the spiral at each end and colored tie; the open piece has curled edges.',
    'bedroll':'Same-height alternating half tiles. Seam is based on neighboring map statics.',
    'sign':'Wood backplate, frame and wall fasteners. Graphic layout redrawn as simple ornament.',
    'pedestal':'Top plate, upper trim, fluted shaft and stepped foot; rear profile inferred.',
    'brazier':'Open bowl, inset embers and separate raised fire; inferred bowl wall thickness.',
    'tools':'Standing shafts, metal block and hand-tool cluster. Attachment details are inferred.',
}


def read_design(id, row):
    n = int(id,16)
    a = row['originalArt']
    x0,y0,x1,y1 = a['bboxPx']
    w,h = x1-x0,y1-y0
    image = np.array(Image.open(OUT/row['referencePng']['file']).convert('RGBA'))[y0:y1,x0:x1]
    ys,xs=np.nonzero(image[...,3])
    pixels=image[ys,xs,:3].astype(float)
    axis='x' if np.cov(xs,ys)[0,1]>=0 else 'z'
    profile=row['name']
    form,skin=FORMS[profile]
    palette=np.clip(np.quantile(pixels,.69,axis=0)*1.14,24,247).astype(int).tolist()
    band=None
    if form=='scroll':
        xp,yp=xs-(w-1)*.5,ys-(h-1)*.5
        ribbon=pixels[(np.abs(xp+(yp if axis=='x' else -yp)*.77)<w*.28)&(np.ptp(pixels,axis=1)>38)]
        if n!=0x1F23:
            # The six pairs repeat by visible tie color. Estimate the color within the central band.
            phase=((n-0x1F2D)//2)%6
            choices=np.array([[154,53,42],[62,74,158],[65,107,58],[53,126,150],[168,99,39],[112,65,145]])
            base=choices[phase]
            similar=ribbon[np.argmin(np.linalg.norm(ribbon[:,None,:]-choices[None,:,:],axis=2),axis=1)==phase]
            if len(similar)>=4:
                base=.68*base+.32*np.quantile(similar,.65,axis=0)
            band=np.clip(base,24,230).astype(int).tolist()
    seam=None
    if id in BEDROLL: axis,seam=BEDROLL[id]
    if form=='sign': axis='z' if n==0x1F28 else 'x'
    if form=='brazier':
        palette=[94,92,87]
    if form=='crystal':
        jewel=pixels[(pixels[:,2]>pixels[:,0]*1.04)&(pixels[:,2]>pixels[:,1]*1.52)]
        if len(jewel)>5:palette=np.clip(np.quantile(jewel,.69,axis=0)*1.2,22,250).astype(int).tolist()
    height=(row['tiledata'] or {}).get('heightZ',0)
    return dict(name=profile,profile=profile,form=form,skin=skin,phase=n,axes=[axis],
                blank=False, widthPx=w,spriteHeightPx=h,spriteBox=a['bboxPx'],foot=a['worldAnchorPx'],
                palette=palette,band=band or palette,accent=palette,woodTint=[121,80,53],
                clothTint=palette,leafTint=palette,heightZ=height,height=height*.126,seam=seam,
                bridgeAxis=axis if seam else None,rolled=form=='scroll' and n!=0x1F23,
                sourceCoverage=round(len(pixels)/(w*h),4),
                sourceAnimation=row['animation'],
                evidence={'construction':FORMS_EVIDENCE[form],
                          'axis': 'Verified paired map placement' if seam else 'Sprite proportions and product-axis estimate',
                          'mapStaticCounts':row['usage']['mapStaticCounts'],
                          'multiPlacements':row['multiPlacements']})


refs=json.loads((OUT/'references.json').read_text())
items={id:read_design(id,row) for id,row in refs.items()}
(OUT/'design.json').write_text(json.dumps({
    'version':'1f1c-1f4d-orthographic-v2','tileM':1.16,'zUnitM':.126,'items':items
},indent=2)+'\n')
