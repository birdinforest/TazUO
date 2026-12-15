"""Describe new object-space replacement designs from the selected UO references."""
from pathlib import Path
import json
from itertools import groupby
import numpy as np
from PIL import Image

TOOL = Path(__file__).resolve().parent
OUT = TOOL.parents[2] / 'art/item/1b03-1f1b-orthographic-v2'
REFS = json.loads((OUT/'references.json').read_text())


def identify(n, name):
    if 0x1D13 <= n <= 0x1D89:
        return 'burial', 'oak' if n in range(0x1D13,0x1D21) or n in range(0x1D4C,0x1D5A) else 'limestone'
    if 0x1C22 <= n <= 0x1CBF:
        return 'burial', 'oak' if n < 0x1C60 else 'graystone'
    if name in {'floor cracks','wall cracks','target tile','hole','dirt','mud','footprints','stain','rug','bearskin rug','blood'}:
        if name=='blood' and 0x1D92 <= n <= 0x1D96:
            return 'patch', 'blood'
        return 'patch', {'rug':'linen','bearskin rug':'fur','footprints':'earth','stain':'earth','blood':'blood'}.get(name,'graystone' if name in {'wall cracks','hole','target tile'} else 'earth')
    if name in {'leaves','wood','twigs','refuse','gold nuggets','treasure','dropping coins'}:
        return 'scatter', {'leaves':'leaf','gold nuggets':'bronze','treasure':'bronze','dropping coins':'bronze'}.get(name,'oak')
    if 'bone' in name or 'skeleton' in name or name in {'spine','rib cage','body'}:
        return 'remains','bone' if ('bone' in name or 'skeleton' in name or name=='spine' or name=='rib cage') else 'linen'
    if name in {'arm','leg','legs','torso','head','heart','liver','entrails','brain','body part','left arm','right arm','left leg','right leg'}:
        return 'remains','freshfood'
    if name=='planet':
        return 'orb','globe'
    if name in {'stone gate','stone trigger','pylon','ankh','spike trap','statue'} or name.startswith('mounted '):
        return 'ornament','oak' if name.startswith('mounted ') else 'limestone'
    if any(t in name for t in ('ingot','board','shaft','feather','bolt','log','oar','barrel','barrle')) and name not in {'bulletin board','dartboard'}:
        return 'stock','bronze' if 'gold' in name or 'copper' in name else 'silver' if 'silver' in name else 'iron' if 'iron' in name or 'hoops' in name else 'oak'
    if name in {'book','books','book of truth','bell of courage','candle of love','candelabra','oil flask','ornate coffer','large bag'}:
        return 'vessel', {'oil flask':'glass','large bag':'linen','candelabra':'iron','bell of courage':'bronze','candle of love':'wax'}.get(name,'leather')
    if name in {'tuscany pine','potted cactus','morning glory','wheat sprouts','wheat sheaf'}:
        return 'plant','leaf'
    if any(t in name for t in ('fish','ham','bird','chicken','rabbit','goat','deer','pig','lard','food','spit')) and not name.startswith('mounted'):
        return 'food','roast' if any(t in name for t in ('cook','spit','burned','ham')) else 'freshfood'
    if any(t in name for t in ('table','bench','chair','drawer','shelves','stool','box','lathe','target','dartboard','scarecrow','bulletin','pickpocket','tool kit','tinker')):
        return 'fixture','sand' if 'sandstone' in name else 'marble' if 'marble' in name else 'oak'
    if name in {'hook','pullies','pulley','rope','net','winch'}:
        return 'rigging','rope'
    if name in {'gem','light','magical door','worldgem bit','recall rune','magical crystal'}:
        return 'magic','crystal'
    raise ValueError((hex(n),name))


def components(mask):
    open_pixels={(int(x),int(y)) for y,x in zip(*np.nonzero(mask))}
    result=[]
    while open_pixels:
        p=open_pixels.pop()
        cluster=[p]
        for x,y in cluster:
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1)):
                q=x+dx,y+dy
                if q in open_pixels:
                    open_pixels.remove(q)
                    cluster.append(q)
        result.append(cluster)
    return sorted(result,key=lambda c:(-len(c),min(c)))


def measure(graphic, row, sequence, span):
    n=int(graphic,16)
    a=row['originalArt']
    name=row['name'].lower()
    form,skin=identify(n,name)
    pixels=np.array(Image.open(OUT/row['referencePng']['file']).convert('RGBA'))
    left,top,right,bottom=a['bboxPx']
    w,h=right-left,bottom-top
    mask=pixels[top:bottom,left:right,3]>0
    visible=pixels[top:bottom,left:right,:3][mask]
    ys,xs=np.nonzero(mask)
    covariance=np.cov(xs,ys)[0,1] if len(xs)>1 else 0
    axis='x' if covariance>=0 else 'z'
    if name=='ankh':axis='x' if n>=0x1E5C else 'z'
    chunks=components(mask)
    sites=[[round(float(np.mean([x for x,y in chunk]))/w,3),round(float(np.mean([y for x,y in chunk]))/h,3),
            len(chunk)] for chunk in chunks[:22]]
    palette=np.clip(np.quantile(visible,.66,axis=0)*1.19,18,248).astype(int).tolist()
    chroma=np.ptp(visible.astype(float),axis=1)
    colorful=visible[chroma>=np.quantile(chroma,.79)]
    accent=np.clip(np.quantile(colorful,.71,axis=0)*1.15,18,255).astype(int).tolist()
    if name=='potted cactus':
        green=visible[(visible[:,1]>visible[:,0]*1.12)&(visible[:,1]>visible[:,2]*1.12)]
        if len(green)>4:palette=np.clip(np.quantile(green,.69,axis=0)*1.21,18,248).astype(int).tolist()
    tile=row['tiledata'] or {}
    return dict(name=row['name'],profile=name,form=form,skin=skin,phase=n,sequence=sequence,groupSize=span,
                widthPx=w,spriteHeightPx=h,spriteBox=a['bboxPx'],foot=a['worldAnchorPx'],
                axes=[axis],palette=palette,accent=accent,woodTint=palette,leafTint=palette,clothTint=palette,
                heightZ=tile.get('heightZ',0),height=round(tile.get('heightZ',0)*.126,4),
                coverage=round(float(mask.mean()),3),sites=sites,blank=False,
                animated='worldSprite' in row['animation'],
                evidence={'orientation':('Axis between paired map-static Graphics' if name=='ankh' else
                                         'Measured projected diagonal, cross-checked on selected parts'),
                          'height':'TileData collision height and visible projection are stored separately',
                          'rearAndDepth':'Proposed construction from the visible parts, neighboring Graphics and tile pitch',
                          'componentPlacementCount':len(row['multiPlacements']),
                          'mapStaticCounts':row['usage']['mapStaticCounts']})


items={}
for name, records in groupby(REFS.items(),key=lambda pair:pair[1]['name']):
    group=list(records)
    for sequence,(id,row) in enumerate(group):
        items[id]=measure(id,row,sequence,len(group))
doc=dict(version='1b03-1f1b-orthographic-v2',tileM=1.16,zUnitM=.126,items=items)
(OUT/'design.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
