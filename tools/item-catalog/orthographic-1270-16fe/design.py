"""Choose object-space geometry, pigment families and tile connectors for this Graphic batch."""
import json
from pathlib import Path
from importlib.util import spec_from_file_location, module_from_spec

from PIL import Image
import numpy as np

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[2]/'art/item/1270-16fe-orthographic-v2'
loader=spec_from_file_location('reference_fit',HERE.parent/'orthographic-0a60-0e53/design.py')
previous=module_from_spec(loader)
loader.loader.exec_module(previous)

VIRTUES=('honesty','compassion','justice','valor','spirituality','honor','humility','sacrifice','chaos','pirate symbol')
SIEGE_GROUPS=((0x1648,0x1666),(0x1672,0x1690),(0x1694,0x16b4),(0x16b9,0x16d9))

def heraldry(n,im):
    if n in range(0x160F,0x1634):
        n=0x1586+(n-0x160F+26)%0x70
    if 0x1594<=n<=0x1597 or 0x15E6<=n<=0x15ED:return 'checks'
    if 0x15B2<=n<=0x15B5 or 0x15CE<=n<=0x15D5 or 0x15DE<=n<=0x15E5:return 'pennon'
    if 0x15C2<=n<=0x15C9 or 0x15D6<=n<=0x15DD:return 'quartered'
    if 0x1598<=n<=0x159D or 0x15EE<=n<=0x15F5:return 'border'
    if 0x15A0<=n<=0x15A5 or 0x15BE<=n<=0x15C1:return 'scroll'
    if 0x1586<=n<=0x158F or 0x15A6<=n<=0x15AD or 0x15B6<=n<=0x15BD:return 'lozenges'
    return 'crest'


def classify(n,name,bbox,im):
    p=name.casefold()
    w=bbox[2]-bbox[0] if bbox else im.width
    h=bbox[3]-bbox[1] if bbox else im.height
    def row(form,skin,**kw):return dict(form=form,skin=skin,profile=p,phase=n,**kw)
    if bbox is None:return row('marker','obsidian')
    if not name:return row('trim','obsidian',style='inset')
    if p in VIRTUES:return row('tile','virtue' if p not in ('chaos','pirate symbol') else 'obsidian',style='insignia')
    if p in ('lava','sandstone','metal floor','water'):return row('tile',{'lava':'basalt','water':'water','sandstone':'sand','metal floor':'iron'}[p],style=p)
    if p=='blood':return row('tile','blood',style=p)
    if p in ('banner','necromancer banner','curtain','curtains','curtain sash','banner hanger'):
        return row('hanging','bannercloth' if 'banner' in p and p!='banner hanger' else 'linen',style=heraldry(n,im) if p=='banner' else p,
                   hanger=p=='banner hanger' or n in (0x158f,0x1626),narrow=w<=13)
    if p in ('decorative shield','decorative shields','serpent crest'):
        return row('shield','bronze' if n in range(0x1570,0x1572) or n in range(0x1574,0x1576) or n in range(0x1578,0x157A) or n in range(0x157C,0x157E) or n in range(0x1580,0x1582) else 'iron',
                   shape='heater' if n in (0x156e,0x156f,0x1570,0x1571,0x1576,0x1577,0x1578,0x1579) or p=='decorative shields' else 'oval',
                   style='crossed' if p=='decorative shields' else 'serpent' if p=='serpent crest' else 'swept' if n%8 in (2,3,4,5) else 'quartered')
    if p in ('mounted sword','decorative weapons','decorative armor','horse barding','bridle'):
        return row('display','iron' if p!='bridle' else 'leather')
    if p in ('metal wall','metal arch','metal stairs','vent','wall vent','pipe','light bulb','shackles','shackle'):
        return row('ironwork','glass' if p=='light bulb' else 'iron',partial=w<24)
    if p in ('catapult','ballista'):
        start,end=next(((a,b) for a,b in SIEGE_GROUPS if a<=n<=b),(0x16F8,0x16FE))
        i=n-start
        if p=='ballista':style=['joint','tiller','rail','deck','brace','wheel','rail'][i]
        elif 0x1648<=n<=0x1690:
            offsets=(0,1,10,15,21,27)
            style=['rail','brace','wheel','frame','platform','arm'][next(j for j in range(5,-1,-1) if i>=offsets[j])]
            if i==30:style='joint'
        else:
            offsets=(0,1,6,12,18,25)
            style=['brace','tiller','joint','wheel','frame','arm'][next(j for j in range(5,-1,-1) if i>=offsets[j])]
        return row('scenery','oak',style=style,turn=int(start in (0x1672,0x16B9)),sequence=i,
                   pale=i in (27,28,29,30) or 0x16b1<=n<=0x16b4 or 0x16d6<=n<=0x16d9)
    if p in ('telescope','spyglass'):
        style='tube' if 0x1494<=n<=0x1497 or p=='spyglass' else 'foundation' if 0x1459<=n<=0x147E else 'instrument'
        return row('optics','bronze' if style!='foundation' else 'sand',style=style,sliver=w<=23)
    if p in ('vat','vat with ladder','vat ladder','bucket','water barrel','water tub','burning barrel','toxic barrel','metal barrel'):
        if p=='vat':
            variant='wall' if n in (0x14D7,0x14D8,0x14DA,0x14DB,0x14DE,0x14DF,0x151e,0x151f,0x1524,0x1550,0x1556,0x1558) else 'bottom'
        else:variant='ladder' if p=='vat ladder' else 'vessel'
        return row('vessel','iron' if p=='metal barrel' else 'oak',style=variant)
    if p in ('redwood tree','redwood leaves','boulder','rock','rocks','stuffed bear'):
        return row('natural','bark' if p=='redwood tree' else 'leaf' if p=='redwood leaves' else 'fur' if p=='stuffed bear' else 'graystone',
                   sliver=p.startswith('redwood') or w<h*.39 or 0x134F<=n<=0x1362 and w<43)
    if p in ('wall carving','gravestone','statue','bust'):
        return row('stonework','graystone' if p=='gravestone' else 'marble',sliver=w<h*.42,style=(
                   'base' if n==0x12D5 else 'sliver' if n in (0x12A0,0x12A1,0x139F,0x13A0,0x144B,0x144C,0x144D,0x1458) else
                   'wing' if n in (0x13A3,0x139D) else 'figure'))
    if p in ('pillory','post','sign','scaffold','block','hitching post','throne','table','necromancer table','moulding board','magical sign'):
        return row('woodwork','oak',style='plank' if p=='pillory' and n not in (0x1286,0x1292) else p)
    if p in ('pillow','pilllow'):return row('soft','velvet' if 0x13A4<=n<=0x13AE else 'linen',style='tufted' if n in (0x1397,0x13a6,0x13ab,0x13ac,0x163a,0x163c) else 'plain')
    if p in ('tarot','deck of tarot','books','map','rolled map','deed','ship plans','message in a bottle'):
        return row('paper','leather' if p=='books' else 'paper')
    if p in ('ship model','anchor','rope','lockpick','lockpicks','seive','plough','harrow','brush','ornate box','roll of string',
             'beeswax','dipping stick','pot of wax','candle','glowing crystal','loose grain','gold belt'):
        return row('prop',{'anchor':'iron','lockpick':'steel','lockpicks':'steel','rope':'rope','roll of string':'rope',
                'beeswax':'wax','pot of wax':'iron','candle':'wax','glowing crystal':'crystal','loose grain':'thatch','gold belt':'bronze'}.get(p,'oak'))
    if p.startswith(('bowl','pan','plate','chicken','raw','leg of','tomato','wooden bowl','large','pewter','loaf','grapes')):
        return row('food','pewter' if 'pewter' in p or 0x15FD<=n<=0x1603 else 'oak',
                   food='carrot' if 'carrot' in p else 'corn' if 'corn' in p else 'greens' if 'lettuce' in p or 'peas' in p else
                   'potato' if 'potatoes' in p else 'soup' if 'stew' in p or 'soup' in p else 'cookie' if 'cookies' in p else 'plain')
    raise ValueError((hex(n),name))


def grid_data(im,art,style):
    # Broad occupancy and material observations. The cells guide 3D regions,
    # while the triangulation and texture are generated independently.
    ax,ay=art['worldAnchorPx']; img=np.asarray(im)
    cell=[]
    for j in range(8):
        for i in range(8):
            u,v=(i+.5)/8-.5,(j+.5)/8-.5
            sx=round(ax+22*(u-v))
            sy=round(ay+22*(u+v))
            if sx<0 or sx>=im.width or sy<0 or sy>=im.height:continue
            r,g,b,a=(int(c) for c in img[sy,sx])
            if a<70:continue
            z=1
            if style=='lava':z=2 if r>g*1.27+13 and r>b*1.42+14 else 1
            if style=='insignia':z=2 if ((r>110 and g>75 and b<r*.68) or (r>90 and g<r*.56) or (min(r,g,b)>147)) else 1
            if style=='foundation':z=2 if ((r>155 and g>115 and b<g*.82) or (min(r,g,b)>157)) else 1
            cell.append([i,j,z])
    return cell


def main():
    refs=json.loads((OUT/'references.json').read_text());items={}
    for g,r in refs.items():
        n=int(g,16);a=r['originalArt'];im=Image.open(OUT/'source'/f'{g}.png').convert('RGBA');ar=np.array(im)
        bbox=a['bboxPx'];x0,y0,x1,y1=bbox or [0,0,im.width,im.height]
        text=r['name'] or ''
        d=classify(n,text,bbox,im)
        pixels=ar[ar[:,:,3]>55,:3].astype(float)
        p=pixels if len(pixels) else np.array([[69,66,63]])
        gold=p[(p[:,0]>p[:,1]*1.02)&(p[:,1]>p[:,2]*1.33)&(p[:,0]>150)]
        timber=p[(p[:,0]>p[:,1]*1.15)&(p[:,1]>p[:,2]*1.10)]
        green=p[(p[:,1]>p[:,0]*1.08)&(p[:,1]>p[:,2]*1.13)]
        clear=p[np.ptp(p,axis=1)<33]
        light=p[np.mean(p,axis=1)>105]
        shade=previous.rgb(p,.64,1.20)
        if d['form']=='hanging' and d['style'] not in ('curtain','curtains','curtain sash','banner hanger'):
            areas=ar[y0:y1,x0:x1,:]
            body=areas[int((y1-y0)*.26):,:,:]
            ranked=body[body[:,:,3]>90,:3].astype(float)
            if len(ranked)>8:
                v=np.mean(ranked,axis=1)
                shade=previous.rgb(ranked[v<=np.quantile(v,.64)],.66,1.31)
        az,diag=previous.previous.axes_for(ar[:,:,3]) if bbox else ('x',1)
        h=(r['tiledata'] or {}).get('heightZ',0)
        d.update(name=text or '未命名构件',blank=bbox is None,heightZ=h,height=h*.126,widthPx=x1-x0,spriteHeightPx=y1-y0,spriteBox=[x0,y0,x1,y1],
                 foot=a['worldAnchorPx'],axes=[az],diagonal=diag,palette=shade,woodTint=previous.rgb(timber,.68,1.20) if len(timber)>5 else [115,76,45],
                 leafTint=previous.rgb(green,.63,1.32) if len(green)>4 else [65,93,51],clothTint=previous.rgb(clear,.63,1.21) if len(clear)>5 else [196,167,127],
                 accent=previous.rgb(gold,.61,1.08) if len(gold)>4 else previous.rgb(light,.59,1.07) if len(light)>7 else [187,157,105],
                 density=round(len(pixels)/((x1-x0)*(y1-y0)),3),animated=bool(r['animation'].get('hasAnimation')))
        if bbox and d['form'] in ('tile','optics','scenery','vessel'):
            style=d.get('style','')
            case=grid_data(im,a,style)
            d['cells']=case
        if bbox and d['form']=='natural' and text.startswith('redwood'):
            d['bands']=previous.shapes(ar)
        items[g]=d
    (HERE/'design.json').write_text(json.dumps(dict(version='1270-16fe-orthographic-v2',tileM=1.16,zUnitM=.126,items=items),indent=2)+'\n')

if __name__=='__main__':main()
