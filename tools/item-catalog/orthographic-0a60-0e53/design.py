"""Fit separate structural and material specifications for the next 1,000 ordinary Graphics."""
import json
from pathlib import Path
from importlib.util import spec_from_file_location, module_from_spec

from PIL import Image
import numpy as np

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[2]/'art/item/0a60-0e53-orthographic-v2'
loader=spec_from_file_location('photo_fit',HERE.parent/'orthographic-0652-0a5f/design.py')
previous=module_from_spec(loader)
loader.loader.exec_module(previous)

FURNITURE={'bed','ruined bed','bookcase','dusty bookcase','wooden shelf','display case','table','writing table',
           'bench','wooden bench','counter','chair','wooden chair','throne','foot stool','broken chair','broken armoire',
           'covered chair','broken clock','broken dresser','broken furniture','water trough'}
RUG_RANGES=[(0xAA9,0xAB2,'brick'),(0xAB3,0xABC,'olive'),(0xABD,0xAC5,'navy'),(0xAC6,0xAD0,'crimson'),
            (0xAD1,0xAD9,'violet'),(0xADA,0xAE2,'gold'),(0xAE3,0xAEA,'ochre'),
            (0xAEB,0xAF5,'floral'),(0xAF6,0xAFA,'marine')]
OVAL_VARIANTS={0xAFB,0xB95,0xBA3,0xBB1,0xBB3,0xBB5,0xBBB,0xBBF,0xBC3,0xBC5,0xBC9,0xBCD,0xC0B,0xC0D,0xC43}

def plant(n,name,h,w):
    if name in ('seaweed','reeds','water plants'):form='weed'
    elif name in ('fallen branch','fallen log','tree stump'):form='deadwood'
    elif 'lilly' in name or 'lily' in name:form='lily'
    elif name in ('mushrooms','mushroom'):form='mushroom'
    elif name in ('hedge','untrimmed hedge','juniper bush','bush','brambles','silverleaves'):form='hedge'
    elif name in ('small palm','coconut palm','date palm','ponytail palm','small banana tree','banana tree','fan plant','elephant ear plant'):
        form='palm'
    elif 'fern' in name:form='fern'
    elif 'cactus' in name:form='cactus'
    elif name in ('holiday tree','cedar tree','cedar needles','cypress tree','cypress leaves'):form='conifer'
    elif (name=='tree' or 'tree' in name or 'leaves' in name or name=='sapling') and name!='blade plant':
        form='treeSliver' if 0xD41<=n<=0xD93 and name=='tree' else 'crownSliver' if 0xD41<=n<=0xD93 else             'crown' if 'leaves' in name else 'tree'
    elif 'grapevines'==name:form='trellis'
    elif 'vine' in name or name=='morning glories':form='vine'
    elif any(x in name for x in ('flower','poppies','snowdrops','blossoms')):form='flower'
    elif name in ('wheat','corn stalk','cotton','cattails','pampas grass','rushes','bulrushes','grasses','reed','blade plant','snake plant','yucca','century plant','sprouts'):
        form='grass'
    else:form='produce'
    is_dry = name=='tree' and (0xCCA<=n<=0xCCD or n in (0xCD0,0xCD3,0xCD6,0xCD8,0xCDA,0xCDD,0xCE0,0xCE3,0xCE6,0xCF8,0xCFB,0xCFE,0xD01))
    skin='bark' if form in ('tree','treeSliver','deadwood','conifer','trellis','palm') else 'leaf'
    if form=='produce':skin='fruit'
    if form=='mushroom':skin='mushroom'
    return dict(form='plant',profile=form,skin=skin,dry=is_dry,phase=n,
        floating=0xC37<=n<=0xC38 or 0xC45<=n<=0xC4E or 0xD29<=n<=0xD2F and name=='flowers' or n==0xD36,
        sparse=w<25,kind='holiday' if name=='holiday tree' else name)


def classify(n,name,h,w):
    if name in FURNITURE:
        item=dict(form='furniture',profile=name,skin='oak',phase=n,damaged=name.startswith(('broken','dusty','ruined')))
        if name=='bed' or name=='ruined bed':
            item.update(quarter=0xA70<=n<=0xA91 or 0xDB0<=n<=0xDB5 or name=='ruined bed',
                        cloth='linen' if n in range(0xA60,0xA62) or 0xA70<=n<=0xA77 or 0xA84<=n<=0xA8B or name=='ruined bed' else
                        'wool' if n>=0xDB0 or 0xA78<=n<=0xA83 or 0xA8C<=n<=0xA91 or n in (0xA62,0xA63,0xA68,0xA6B) else 'sail',
                        drape=n in (0xA66,0xA68,0xA6B) or n>=0xDB0)
        if name=='display case':
            item.update(glass=n in (0xA9F,0xAA0,0xAA1,0xAA2,0xAA3,0xAA4,0xAA5,0xAFD,0xAFE,0xAFF,0xB03,0xB04,0xB05,0xB0B,0xB0C,0xB18),
                        partial=w<31)
        return item
    if name in ('sheets','folded blanket','folded sheet'):
        return dict(form='linen',skin='wool' if name=='folded blanket' else 'linen',profile=name,phase=n)
    if name in ('rug','carpet'):
        a,b,code=next(g for g in RUG_RANGES if g[0]<=n<=g[1])
        return dict(form='carpet',skin='rug_'+code+('_med' if n in (0xAD1,0xADA,0xAEB,0xAEC,0xAED,0xAFA) else ''),profile='rug' if n<=0xABC else 'carpet',phase=n-a,series=b-a+1)
    if n in (0xAFB,0xAFC,0xC43,0xC44) or 0xB95<=n<=0xC0E:
        if 'signpost' in name:return dict(form='bracket',skin='iron' if name.startswith('metal') else 'oak',phase=n)
        base=n-((n-0xB95)%2)
        if 0xBA3<=n:base=n-((n-0xBA3)%2)
        if n<0xB95:base=0xAFB
        return dict(form='sign',skin='oak',oval=base in OVAL_VARIANTS,phase=base,guild='Guild' in name,profile=name)
    if name in ('cargo','cauldron','candelabra','goblet','bottle','metal chest','wooden chest','book','damaged books',
                'large vase','vase','lamp post','logs','stones','sand','debris','peg board'):
        return dict(form='sceneProp',skin={'cauldron':'iron','candelabra':'bronze','goblet':'bronze','bottle':'glass',
              'stones':'limestone','sand':'sand','lamp post':'iron','metal chest':'iron','vase':'ceramic','large vase':'ceramic'}.get(name,'oak'),profile=name,phase=n)
    if name in ('painting','ruined painting','wanted poster'):
        return dict(form='frame',skin='paper' if name=='wanted poster' else 'oak',profile=name,phase=n)
    if name in ('dried flowers','dried onions','dried herbs'):
        return dict(form='plant',profile='bundle',skin='leaf',phase=n,kind=name,sparse=True)
    if 0xC37<=n<=0xDBF and n not in (0xDB6,):
        return plant(n,name,h,w)
    if name in ('water lilly','bush','tomato plant','seaweed','mushroom'):
        return plant(n,name,h,w)
    skin={'small fish':'fish','red moongate':'crystal','stone':'limestone','sword in a stone':'limestone','fishing weight':'bronze',
      'fishing net':'rope','campfire':'bark','kindling':'bark','embers':'charcoal','burned wood':'charcoal','knitting':'wool','cut hair':'hair',
      'wig':'hair','wig stand':'paleoak','scissors':'iron','feathers':'feather','chessmen':'ebony','cards':'paper','checkers':'redwood',
      'backgammon board':'oak','ball of yarn':'wool','bloody bandage':'linen','clean bandage':'linen','bloody water':'ceramic',
      'empty vial':'glass','crystal ball':'crystal','brazier':'iron','blank scroll':'paper','scroll':'paper','crate':'oak',
      'empty jars':'ceramic','full jars':'ceramic','jars':'ceramic','barrel of bones':'oak'}.get(name,'wool')
    return dict(form='smallProp',skin=skin,profile=name,phase=n)


def rgb(points,rank,lift=1):
    return np.clip(np.quantile(points,rank,axis=0)*lift,9,246).astype(int).tolist()


def shapes(array):
    alpha=array[:,:,3]>70;yy,xx=np.nonzero(alpha)
    x0,x1=xx.min(),xx.max()+1;y0,y1=yy.min(),yy.max()+1
    h=y1-y0;w=x1-x0;bands=[]
    for i in range(8):
        row=alpha[y0+int(i*h/8):y0+max(int((i+1)*h/8),int(i*h/8)+1),:]
        x=np.nonzero(row)[1]
        if len(x):lo,mid,hi=np.quantile(x,(.08,.5,.92))
        else:lo=mid=hi=(x0+x1)/2
        bands.append([round((p-x0)/w,3) for p in (lo,mid,hi)])
    return bands


def main():
    refs=json.loads((OUT/'references.json').read_text()); items={}
    for g,r in refs.items():
        n=int(g,16);a=r['originalArt'];x0,y0,x1,y1=a['bboxPx']
        im=Image.open(OUT/'source'/f'{g}.png').convert('RGBA'); ar=np.array(im)
        pixels=ar[ar[:,:,3]>80,:3].astype(float)
        if not len(pixels):pixels=ar[ar[:,:,3]>0,:3].astype(float)
        brown=pixels[(pixels[:,0]>pixels[:,1]*1.18)&(pixels[:,1]>pixels[:,2]*1.14)]
        greens=pixels[(pixels[:,1]>pixels[:,0]*1.10)&(pixels[:,1]>pixels[:,2]*1.12)]
        neutral=pixels[np.max(pixels,axis=1)-np.min(pixels,axis=1)<38]
        colorful=pixels[np.max(pixels,axis=1)-np.min(pixels,axis=1)>55]
        h=r['tiledata']['heightZ'];name=r['name']
        item=classify(n,name,h,x1-x0)
        axis,diagonal=previous.axes_for(ar[:,:,3])
        palette=rgb(pixels,.69,1.17)
        leaf=rgb(greens,.66,1.28) if len(greens)>7 else rgb(brown,.69,1.21) if len(brown)>7 else palette
        if item['form']=='sign':
            # Dominant pigment is sampled from the board's interior, excluding its gold moulding.
            hsv=np.asarray(im.convert('HSV'))[ar[:,:,3]>80]
            hist=np.bincount((hsv[:,0]//16),weights=(hsv[:,1]>.42*255)*(~((hsv[:,0]>18)&(hsv[:,0]<43))),minlength=16)
            pigment=pixels[(hsv[:,0]//16==hist.argmax())&(hsv[:,1]>60)]
            if len(pigment)<5:pigment=brown if len(brown)>4 else pixels
            palette=rgb(pigment,.57,1.36)
        item.update(name=name,palette=palette,leafTint=leaf,woodTint=rgb(brown,.77,1.21) if len(brown)>7 else [127,81,46],
                    clothTint=rgb(neutral,.68,1.20) if len(neutral)>6 else [171,158,136],
                    accent=rgb(colorful,.73,1.12) if len(colorful)>8 else [200,172,110],heightZ=h,height=h*.126,
                    axes=[axis],diagonal=diagonal,widthPx=x1-x0,spriteHeightPx=y1-y0,foot=a['worldAnchorPx'],spriteBox=a['bboxPx'])
        if item['form']=='plant' and item['profile'] in ('tree','crown','crownSliver','treeSliver','flower','vine','hedge'):
            item['bands']=shapes(ar)
        if item['form']=='carpet':
            item['cells']=previous.previous.silhouette_grid(im,a)
        items[g]=item
    (HERE/'design.json').write_text(json.dumps(dict(version='0a60-0e53-orthographic-v2',
        tileM=1.16,zUnitM=.126,items=items),indent=2)+'\n')


if __name__=='__main__':main()
