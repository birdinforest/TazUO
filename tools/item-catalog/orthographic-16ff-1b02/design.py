"""Measure original sprites and assign per-Graphic forms in the model's object space."""
import json
from pathlib import Path
from importlib.util import spec_from_file_location, module_from_spec

from PIL import Image
import numpy as np

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[2]/'art/item/16ff-1b02-orthographic-v2'
loader=spec_from_file_location('graphic_fit',HERE.parent/'orthographic-1270-16fe/design.py')
prior=module_from_spec(loader)
loader.loader.exec_module(prior)
stats=prior.previous

FRUIT={'banana','bananas','coconut','bunch of dates','lemon','lemons','lime','limes','peach','pear','donuts'}
VIAL={'potion','flask','empty vials','full vials','hourglass','glass mugs','goblets','tankards','clay urn','cauldron','flask stand','heating stand','scales','skull with candle'}
BOTANICAL={'rose','mandrake root','mandrake','garlic','garlic bulb','nightshade','ginseng','ginseng root','hay','flax','flax bundle','hops','hops cones','spilled flour','winnoning basket','nest with eggs','nest','mushroom','hollow stump'}
MASONRY={'statue','mongbat','sarcophagus','skeleton','pile of skulls','skull','dragon skull','serpent statue','plaque','serpent crest','sword in the stone','obelisk tip'}
WORKSHOP={'bar door','bar','towel','pillow','massage table','flour mill','crank','dishing stump','golden throne','woodworker\'s bench','vise',
          'cooper\'s bench','old book shelf','wooden wall','ruined bed','partition','display case'}
MATERIAL={'breath of air','tongue of flame','heart of earth','tear of the seas','virtue stone','void crystal','crystals','emerald gate','ruby gate','obsidian gate','quest egg','planet'}
MISC={'key ring','iron wire','silver wire','gold wire','copper wire','cart','ore cart','millstone','millstones','wand','keg','flute','basket','bell',
      'chains','treasure chest','book','beef carcass','sheep carcass','fur'}

def form(g,name,bbox):
    n=int(g,16);p=name.casefold();w=bbox[2]-bbox[0] if bbox else 1;h=bbox[3]-bbox[1] if bbox else 1
    def row(kind,skin,**extras):return dict(form=kind,profile=p,phase=n,skin=skin,**extras)
    if bbox is None:return row('marker','obsidian')
    if not name:
        return row('labels' if n>=0x196A else 'fixture','panel' if n>=0x196A else 'iron',style='unlabelled')
    if p in ('regions','map icon 1','map icon 2','map icon 3','map icon 4'):
        return row('labels','panel')
    if p=='ballista':
        if n==0x16FF:return row('scenery','oak',style='trim',turn=0,sequence=0,pale=True)
        if n<=0x1708:i=n-0x16FF;style='rail' if i==0 else 'joint' if i==1 else 'wheel'
        else:
            i=(n-0x189F if n<=0x18B5 else n-0x18F0)
            style='rail' if i in (0,3,4,5,9,11,13,14,18,19) else 'platform' if i in (2,6,10,12,16) else                   'joint' if w<18 or h<16 else 'brace' if i in (7,8,15,21) else 'wheel'
        return row('scenery','oak',style=style,turn=int(n>=0x18F0),sequence=i,pale=n%4==0)
    if p in ('grass','snow','water','teleporter','alchemical symbol','roof tile','floor cracks','lava','track','lighthouse'):
        if p=='lava':
            i=(n-0x1A19)%46 if n<0x1A75 else 46+n-0x1A75
            style='lip' if i<5 else 'fall' if i<33 else 'splash' if i<41 else 'lava' if i<49 else 'flecks'
            return row('tile','basalt',style=style,variant=i,sliver=w<23)
        if p=='lighthouse':
            i=n-0x1AA4
            style='beacon' if i>=44 else 'cap' if i>=38 else 'lantern' if 9<=i<=20 or 26<=i<=37 else 'quoin'
            return row('tile','limestone',style=style,variant=i,sliver=w<26)
        return row('tile',{'grass':'grass','snow':'snow','water':'water','teleporter':'mosaic','alchemical symbol':'sand','roof tile':'slate',
                    'floor cracks':'earth','track':'oak'}[p],style=p,variant=n)
    if p in ('fountain','pool'):
        i=n-(0x1731 if n<0x1800 else 0x19C3)
        style='pool' if p=='pool' else 'lip' if i in range(0,12) or i in range(34,42) else 'bowl' if i in (13,15) else 'spray'
        return row('waterwork','marble' if n<0x1800 else 'sand',style=style,variant=i,sliver=w<23)
    if p in ('rock','vein of gems'):return row('natural','graystone',style='ore' if p=='vein of gems' else 'stone',sliver=w<h*.43)
    if p in WORKSHOP:
        return row('fixture','graystone' if p in ('vise','crank') else 'linen' if p in ('towel','pillow') else 'oak',
                   style='end' if n in (0x188B,0x1893,0x1920,0x1921,0x1925,0x192C,0x192D,0x1931) else 'normal')
    if p in ('forge','bellows','brazier','fire','iron ore'):
        return row('firework','graystone' if p in ('forge','iron ore') else 'iron' if p=='brazier' else 'oak',
            style='return' if n in range(0x197E,0x1986) or n in range(0x1996,0x199E) else 'front')
    if p in VIAL:return row('laboratory','glass' if p not in ('heating stand','scales','clay urn','skull with candle','cauldron') else
                             'ceramic' if p=='clay urn' else 'bone' if p=='skull with candle' else 'iron',
                             style='retort' if n in range(0x1832,0x1838) else 'short' if 0x182E<=n<=0x1831 or n in (0x1847,0x1848) else
                                   'beaded' if n in (0x1838,0x1839,0x183A,0x183E,0x183F,0x1840) else 'upright')
    if p in MASONRY:return row('monument','bone' if p in ('skull','dragon skull','skeleton','pile of skulls') else 'limestone')
    if p in MATERIAL or p in ('moongate','magic splash','light bulb'):
        return row('magic','luminous' if ('gate' in p or p=='crystals' or p in ('planet','light bulb')) else 'crystal')
    if p in BOTANICAL:return row('botanical','oak' if p=='hollow stump' else 'rattan' if p in ('nest with eggs','nest','winnoning basket') else
                                 'thatch' if 'flax' in p or 'hay' in p else 'linen' if p=='spilled flour' else 'leaf')
    if p in FRUIT:return row('fruit','bread' if p=='donuts' else 'fruit')
    if p in ('tapestry of virtue','folded cloth','cloth','cut cloth'):
        return row('textile','bannercloth' if p=='tapestry of virtue' else 'linen',style='hanging' if p=='tapestry of virtue' else
                   'cut' if p=='cut cloth' else 'folded')
    if p=='armor':return row('display','iron')
    if p in MISC:return row('prop',{'chains':'iron','iron wire':'iron','copper wire':'bronze','silver wire':'silver','gold wire':'bronze','key ring':'bronze',
        'millstone':'graystone','millstones':'graystone','basket':'rattan','bell':'silver','beef carcass':'leather','sheep carcass':'leather','fur':'fur',
        'flute':'brass'}.get(p,'oak'))
    raise ValueError((g,name))


def appearance(im,art,style,grid=8):
    ar=np.array(im);ax,ay=art['worldAnchorPx']
    if ay>=im.height or ay<0:ay=int(im.height/2)
    sites=[]
    for j in range(grid):
        for i in range(grid):
            u,v=(i+.5)/grid-.5,(j+.5)/grid-.5
            px=round(ax+22*(u-v));py=round(ay+22*(u+v))
            if not (0<=px<im.width and 0<=py<im.height):continue
            r,g,b,a=(int(c) for c in ar[py,px])
            if a<70:continue
            tip=1
            if style=='lava':tip=2 if r>=g*1.27+13 and r>b*1.41+14 else 1
            if style=='teleporter':tip=2 if min(r,g,b)>112 or r>125 and g>112 else 1
            sites.append([i,j,tip])
    return sites

def main():
    refs=json.loads((OUT/'references.json').read_text());items={}
    for g,r in refs.items():
        im=Image.open(OUT/'source'/f'{g}.png').convert('RGBA');ar=np.array(im)
        a=r['originalArt'];bbox=a['bboxPx'];x0,y0,x1,y1=bbox or [0,0,im.width,im.height]
        raw=r['name'] or ''
        h=(r['tiledata'] or {}).get('heightZ',0)
        d=form(g,raw,bbox);q=ar[ar[:,:,3]>55,:3].astype(float)
        p=q if len(q) else np.array([[68,66,64]])
        warm=p[(p[:,0]>p[:,1]*1.17)&(p[:,1]>p[:,2]*1.10)]
        green=p[(p[:,1]>p[:,0]*1.09)&(p[:,1]>p[:,2]*1.11)]
        stone=p[np.ptp(p,axis=1)<33]
        sat=p[np.ptp(p,axis=1)>65];sat=sat[np.max(sat,axis=1)>89]
        q0=stats.rgb(p,.69,1.17)
        az,diag=stats.previous.axes_for(ar[:,:,3]) if bbox else ('x',1)
        d.update(name=raw or '未命名图形',blank=bbox is None,heightZ=h,height=h*.126,widthPx=x1-x0,spriteHeightPx=y1-y0,
                 spriteBox=[x0,y0,x1,y1],foot=a['worldAnchorPx'],axes=[az],diagonal=diag,palette=q0,
                 woodTint=stats.rgb(warm,.64,1.24) if len(warm)>6 else [127,88,57],
                 leafTint=stats.rgb(green,.65,1.25) if len(green)>6 else [71,94,49],
                 clothTint=stats.rgb(stone,.69,1.17) if len(stone)>6 else [201,186,163],
                 accent=stats.rgb(sat,.69,1.16) if len(sat)>6 else [187,151,83],
                 density=round(len(q)/((x1-x0)*(y1-y0)),3),animated=bool(r['animation'].get('hasAnimation')))
        if bbox and d['form'] in ('tile','waterwork','labels'):d['cells']=appearance(im,a,d.get('style',''))
        if d['profile']=='teleporter':d['mosaicCells']=[cell[:2] for cell in appearance(im,a,'teleporter',16) if cell[2]==2]
        items[g]=d
    (HERE/'design.json').write_text(json.dumps(dict(version='16ff-1b02-orthographic-v2',tileM=1.16,zUnitM=.126,items=items),indent=2)+'\n')

if __name__=='__main__':main()
