"""Interpret the reference geometry in object coordinates and save review parameters."""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / 'art/item/042c-0651-orthographic-v2'

# Indexed sequences read by family; these are model profiles in the tile's x/z axes.
ROOF_FORMS = ['x+', 'z+', 'x-', 'z-', 'saddle', 'hipIn', 'hipOut', 'hipOut',
              'hipOut', 'hipOut', 'hipIn', 'hipIn', 'hipIn', 'x+', 'x-']
CLOTH_FORMS = ['x-', 'z-', 'x+', 'z+', 'ridge', 'ridge', 'quarter', 'hipOut',
               'quarter', 'pyramid', 'gable', 'gable', 'z-', 'x-', 'z+', 'x+',
               'ridge', 'quarter', 'hipOut', 'quarter', 'pyramid', 'gable', 'gable']


def roof(n, name):
    if 0x586 <= n <= 0x594:
        start, skin = 0x586, 'frond'
    elif 0x595 <= n <= 0x5A3:
        start, skin = 0x595, 'slate'
    elif 0x5A4 <= n <= 0x5B2:
        start, skin = 0x5A4, 'thatch'
    elif 0x5B3 <= n <= 0x5C1:
        start, skin = 0x5B3, 'terracotta'
    elif 0x5C2 <= n <= 0x5D0:
        start, skin = 0x5C2, 'shingle'
    elif 0x5F0 <= n <= 0x5FE:
        start, skin = 0x5F0, 'beam'
    elif name == 'tent roof':
        start = 0x5FF if n < 0x616 else 0x616
        if n >= 0x648:
            code = ['ridge', 'pyramid', 'gable', 'x+', 'ridge', 'pyramid', 'gable', 'ridge', 'pyramid', 'gable'][n-0x648]
        elif n >= 0x633:
            code = ['z+', 'x-', 'z+', 'x-'][n-0x633]
        else:
            code = CLOTH_FORMS[(n-start) % len(CLOTH_FORMS)]
        return dict(form='roof', skin='canvas', roof=code, turn=(n-start) % 4, pitch=.55)
    elif name == 'palm frond roof':
        return dict(form='roof', skin='frond', roof='flat' if 0x5E4 <= n <= 0x5EA else 'x+',
                    turn=n % 4, pitch=.52, patch=True, hanging=n in range(0x5D1,0x5D5))
    else:
        skin = ('copperstone' if 0x554 <= n <= 0x557 or 0x55C <= n <= 0x569 or 0x62F <= n <= 0x632
                else 'slate' if 0x57F <= n <= 0x585 or 0x63B <= n <= 0x63E else 'limestone')
        trim = (n - 0x565) % 4 if 0x565 <= n <= 0x569 else (n-0x62B) % 4 if 0x62B <= n <= 0x632 else None
        patch = n in (0x550, 0x56A, 0x5EF)
        return dict(form='flatRoof', skin=skin, trim=trim, patch=patch)
    i = n-start
    return dict(form='roof', skin=skin, roof=ROOF_FORMS[i], turn=i % 4,
                pitch=.60 if skin in ('beam','slate','shingle','terracotta') else .51)


def form(n, name):
    if 0x42C <= n <= 0x42F or n in (0x432,0x435):
        return dict(form='banner', k=n-0x42C, skin='tattered' if n<=0x42F else 'velvet')
    if n in (0x430,0x431): return dict(form='stakeFence', skin='oak', k=n-0x430)
    if n in (0x433,0x434): return dict(form='rod', skin='bronze' if n==0x434 else 'oak', k=n-0x433)
    if n in (0x436,0x437): return dict(form='safe', skin='iron', k=n-0x436)
    if 0x438 <= n <= 0x453:
        k=(n-0x438)%14
        return dict(form='arch', skin='marble' if n<0x446 else 'limestone', k=k,
                    ends=['corner','x','x','z','z','corner','x','x','z','z','corner','x','z','post'][k],
                    through=k in (2,4,7,9))
    if n in range(0x454,0x459) or n in (0x467,0x470,0x471,0x472,0x473,0x474):
        mode={0x454:'side',0x455:'quarter',0x456:'inside',0x457:'side',0x458:'round',
              0x467:'side',0x470:'straight',0x471:'well',0x472:'straight',0x473:'side',0x474:'quarter'}[n]
        return dict(form='stair', skin='bluestone', k=n-0x454, stair=mode, turn=n%4)
    if 0x459<=n<=0x45C: return dict(form='bench', skin='marble' if n<0x45B else 'sand', k=n-0x459)
    if n==0x468: return dict(form='surface', skin='bluestone', layout='single')
    if n==0x469: return dict(form='basin', skin='limestone')
    if n in (0x481,0x488): return dict(form='lamp', skin='bronze' if n==0x481 else 'iron', k=n-0x481)
    if n==0x48F: return dict(form='brazier', skin='iron')
    if n <= 0x48E:
        return dict(form='hearth', skin='sand', turn=1 if n in (0x460,0x46A,0x46F,0x461) or 0x475<=n<=0x47A else 0,
                    half=n in (0x45E,0x460,0x462,0x463,0x464,0x465,0x466,0x46A,0x46B,0x46C,0x46D,0x46E) or n>=0x482,
                    active=0x475<=n<=0x480, oven=0x475<=n<=0x480 or 0x482<=n<=0x487,
                    phase=(n-0x475)%6, narrow=n in (0x45D,0x45E,0x45F,0x460,0x466,0x46A) or n>=0x482)
    if n==0x490: return dict(form='surface', skin='obscuration', layout='single')
    if 0x491<=n<=0x494: return dict(form='surface', skin='bluestone', layout='flags', patch=True)
    if n in (0x499,0x49A): return dict(form='cat', skin='bronze', k=n-0x499)
    if n in (0x52D,0x52E): return dict(form='candelabra', skin='iron', k=n-0x52D)
    if 0x53B<=n<=0x553: return dict(form='surface', skin='cave', layout='single', patch=n>=0x53F)
    if n==0x56A: return dict(form='surface', skin='cave', layout='single', patch=True)
    if n==0x5D5: return dict(form='cube', skin='obscuration')
    if n in (0x5ED,0x5EE): return dict(form='lens', skin='azure' if n==0x5ED else 'amethyst', k=n-0x5ED)
    if name=='pentagram': return dict(form='inlay', skin='obsidian', k=n-0x63F)
    if 'roof' in name or name in ('palm fronds','wooden shingles'): return roof(n,name)
    if 'wooden' in name:
        return dict(form='surface', skin='greenlog' if 'logs' in name and n<0x50B else 'greylog' if 'logs' in name else 'oak',
                    layout='logs' if 'logs' in name else 'boards' if 'boards' in name else 'planks')
    if 'marble' in name: return dict(form='surface', skin='jade' if n in (0x50F,0x510) else 'marble',layout='four' if n>=0x50D else 'single')
    if name in ('blue tiles','red tiles'): return dict(form='surface', skin='bluestone' if 'blue' in name else 'terracotta',layout='four',border=(n-(0x4EA if 'blue' in name else 0x4F3))%9)
    if name in ('bricks','flagstones','cobblestones'):
        return dict(form='surface', skin='brick' if name=='bricks' else 'obsidian' if name=='cobblestones' else 'sand' if n>=0x500 else 'slate',
                    layout={'bricks':'brick','flagstones':'flags','cobblestones':'cobbles'}[name])
    return dict(form='surface', skin='sand' if 'sandstone' in name else 'slate' if 'slate' in name or 0x519<=n<=0x524 else 'bluestone',
                layout='brick' if n>=0x525 else 'single' if 0x49D<=n<=0x4A0 or 0x519<=n<=0x524 else 'four')


def planar_measurement(im, art):
    """Estimate occupied area and dominant joint axis with a coarse sampling grid."""
    ax, ay=art['worldAnchorPx']
    image=np.array(im)
    side=24
    u,v=np.meshgrid((np.arange(side)+.5)/side, (np.arange(side)+.5)/side)
    x=np.clip(np.round(ax+22*(u-v)),0,im.width-1).astype(int)
    y=np.clip(np.round(ay+22*(u+v-1)),0,im.height-1).astype(int)
    rgba=image[y,x]
    mask=rgba[:,:,3]>0
    luma=rgba[:,:,:3].mean(2)
    energies=[np.abs(np.diff(luma,axis=a))[np.diff(mask.astype(int),axis=a)==0].mean() for a in (0,1)]
    axis='x' if energies[0]>energies[1] else 'z'
    return axis, luma if axis=='x' else luma.T


def silhouette_grid(im, art, stable_anchor=True):
    # Sample broad missing portions for the broken-floor and edge pieces.
    ax, ay=art['worldAnchorPx']
    if not stable_anchor: ax,ay=im.width/2,im.height/2
    air=np.array(im)[:,:,3]
    cells=[]
    for i in range(8):
        for j in range(8):
            u,v=(i+.5)/8-.5,(j+.5)/8-.5
            x,y=round(ax+22*(u-v)),round(ay+22*(u+v))
            if 0<=x<im.width and 0<=y<im.height and air[y,x]>=128: cells.append([i,j])
    return cells


def fit_roof(im,item):
    """Select a pitched primitive by reprojecting candidate joints and slope directions."""
    if item.get('patch'):
        return
    size=64
    bbox=im.getbbox()
    target=Image.new('L',(size,size))
    cut=im.getchannel('A').crop(bbox)
    target.paste(cut,(int((size-cut.width)/2),int((size-cut.height)/2)))
    mask=np.array(target)>127
    simple=['x+','x-','z+','z-','flat']
    kind=item['roof']
    families=simple if kind in simple else {
        'ridge':['ridge','gable'],'saddle':['saddle','hipIn','hipOut'],
        'hipIn':['hipIn','hipOut','saddle','ridge'],'hipOut':['hipOut','hipIn','quarter','pyramid'],
        'pyramid':['pyramid','quarter','gable'], 'quarter':['quarter','gable','hipOut'],
        'gable':['gable','quarter','pyramid','ridge']
    }[kind]
    if item['skin']=='canvas' and kind in ('ridge','gable'): families=['ridge','gable','quarter']
    best=None
    grid=5
    for code in families:
        for turn in range(2 if code=='ridge' else 4 if code not in simple else 1):
            for rise in (.18,.30,.42,.55,.68,.84,1.02):
                if code=='flat' and rise!=.18: continue
                points={}
                for j in range(grid+1):
                    for i in range(grid+1):
                        u,v=i/grid,j/grid
                        h={'x+':u,'x-':1-u,'z+':v,'z-':1-v,'flat':0,
                           'ridge':1-abs((u if turn%2==0 else v)*2-1),'hipOut':min(u,v),
                           'hipIn':max(u,v),'quarter':min(u,v),'saddle':abs(u-v),
                           'pyramid':1-2*max(abs(u-.5),abs(v-.5)),
                           'gable':max(0,min(1-2*abs(u-.5),v*2))}[code]
                        x,z=u-.5,v-.5
                        if code not in simple+['ridge','pyramid']:
                            for _ in range(turn):x,z=z,-x
                        points[i,j]=(22*(x-z),22*(x+z)-h*rise*4/.126)
                xs,ys=zip(*points.values())
                dx=(size-min(xs)-max(xs))/2
                dy=(size-min(ys)-max(ys))/2
                candidate=Image.new('L',(size,size)); draw=ImageDraw.Draw(candidate)
                for i in range(grid):
                    for j in range(grid):
                        footprint=[points[k] for k in ((i,j),(i+1,j),(i+1,j+1),(i,j+1))]
                        draw.polygon([(x+dx,y+dy) for x,y in footprint],fill=255)
                screen=np.array(candidate)>127
                score=(screen&mask).sum()/(screen|mask).sum()-(code!=kind)*.025
                if best is None or score>best[0]:best=(score,code,turn,rise)
    _,item['roof'],item['turn'],item['pitch']=best


def write_design():
    refs=json.loads((OUT/'references.json').read_text())
    items={}
    for gid,ref in refs.items():
        n=int(gid,16)
        art=ref['originalArt']
        im=Image.open(OUT/'source'/f'{gid}.png').convert('RGBA')
        pixels=np.array(im); visible=pixels[pixels[:,:,3]>127,:3]
        palette=np.clip(np.quantile(visible,.64,axis=0)*1.18,4,244).astype(int).tolist()
        item=form(n,ref['name'])
        z=ref['tiledata']['heightZ']
        # Fitted bounds include the reduction for visibly incomplete parts.
        item.update(name=ref['name'], heightZ=z, height=z*.126, axes=['x'],
                    palette=palette, widthPx=art['bboxPx'][2]-art['bboxPx'][0],
                    foot=art['worldAnchorPx'], spriteBox=art['bboxPx'])
        if item['form']=='roof':
            fit_roof(im,item)
        if item['form']=='banner':
            item['visualHeight']=max(1.06,(art['bboxPx'][3]-art['bboxPx'][1]-8)*.126/4)
        if item.get('layout') in ('boards','logs','planks'):
            axis,lines=planar_measurement(im,art)
            item['axes']=[axis]
            rows=6 if item['layout'] in ('boards','logs') else 3
            joints=[]
            for row in range(rows):
                rowPixels=lines[max(1,int((row+.20)*24/rows)):int((row+.80)*24/rows),4:21]
                contrast=np.median(rowPixels,axis=0)
                seam=int(np.argmin(contrast))
                offset=(4+seam+.5)/24
                joints.append(round(offset,3) if np.median(contrast)-contrast[seam]>8 else None)
            item['joints']=joints
        if item.get('patch'):
            cells=silhouette_grid(im,art)
            if len(cells)<3:cells=silhouette_grid(im,art,False)
            item['cells']=cells or [[3,3],[3,4],[4,3]]
        items[gid]=item
    (HERE/'design.json').write_text(json.dumps(dict(version='042c-0651-orthographic-v2',
        tileM=1.16,zUnitM=.126,items=items),indent=2)+'\n')


if __name__=='__main__':
    write_design()
