"""Read Graphic references and fit reusable object-space profiles."""
import json
from pathlib import Path
from importlib.util import spec_from_file_location, module_from_spec

from PIL import Image
import numpy as np

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[2]/'art/item/0652-0a5f-orthographic-v2'
loader=spec_from_file_location('roof_profile',HERE.parent/'orthographic-042c-0651/design.py')
previous=module_from_spec(loader)
loader.loader.exec_module(previous)

# The stair sets use the same connector grid. Each list entry represents a
# different run, turnout, or corner module, in the original graphic order.
STAIR_FORMS=['run','run','run','run','cap','pyramid','wing','wing','fan','round',
             'arc','arc','inside','turn','turn','turn','inside','well','return','return']


def form(n,name,h):
    if n<=0x65D:
        return dict(form='flatRoof',skin='limestone' if n in (0x652,0x653,0x65a,0x65b,0x65c,0x65d) else
             'slate' if n in (0x658,0x659) else 'brick' if n in (0x656,0x657) else 'cave',
             patch=n<=0x65B)
    if n<=0x674:
        i=n-0x65e
        return dict(form='roof',skin='canvas',roof=previous.CLOTH_FORMS[i],turn=i%4,pitch=.52)
    if 0x675<=n<=0x6F6:
        start=0x675+(n-0x675)//16*16 if n<=0x6F4 else 0x6F5
        design=(start-0x675)//16
        section=n-start
        return dict(form='door',skin=('iron','iron','rattan','oak','oak','iron','paleoak','oak','iron')[design],
             style=('forged','lattice','wicker','braced','planked','forged','braceLight','blueBound','dropGrille')[design],
             swing=section%2==1 and n<=0x6F4, hinge=-1 if section//4%2==0 else 1,
             sequence=section,aperture=design in (1,8))
    if n<=0x6FC: return dict(form='armorStand',skin='iron',phase=n-0x6F7)
    if n<=0x700:
        return dict(form='roof',skin='terracotta',roof=['x-','z-','x+','z+'][n-0x6FD],pitch=.60,turn=0)
    if n==0x701:return dict(form='straw',skin='thatch')
    if n==0x702:return dict(form='inertRing',skin='iron')
    if 0x703<=n<=0x706:return dict(form='crystals',skin='crystal',phase=n-0x703)
    if n in (0x707,0x708):return dict(form='log',skin='oak')
    if 0x709<=n<=0x7BC:
        skin=('marble' if n<=0x71D else 'redcloth' if n>=0x7BA else 'paleoak' if 0x720<=n<=0x735 else
              'oak' if 'wood' in name else 'sand' if 0x769<=n<=0x781 else 'moss' if 0x7A3<=n<=0x7AF else
              'limestone' if 0x750<=n<=0x768 else 'cave' if 'cave steps'==name or 0x784<=n<=0x79C else 'slate')
        runs=[0x70a,0x722,0x739,0x751,0x76d,0x789]
        match=next((start for start in runs if 0<=n-start<(16 if start==0x739 else 20)),None)
        if 'cave steps'==name:
            shape='rockRun' if n not in (0x79F,0x7B0,0x7B8,0x7B9) else 'rockSide'
            return dict(form='steps',skin=skin,profile=shape,turn=n%4)
        if not name.endswith(('stairs','stair')):
            return dict(form='steps',skin=skin,profile='block',turn=n%2,
                        sloped=n in (0x7B3,0x7B4))
        if match:
            i=n-match
            return dict(form='steps',skin=skin,profile=STAIR_FORMS[i],turn=[0,3,2,1,0,0,0,1,1,0,0,1,2,0,1,2,3,0,0,1][i])
        shape={0x71F:'run',0x736:'run',0x737:'run',0x749:'cap',0x74A:'cap',0x74B:'pyramid',
               0x74C:'run',0x74D:'run',0x74E:'fan',0x74F:'round',0x782:'arc',0x783:'arc'}.get(n,'run')
        return dict(form='steps',skin=skin,profile=shape,turn=n%4)
    if n in (0x7C7,0x7C8):
        return dict(form='steps',skin='redcloth',profile='round' if n==0x7C7 else 'arc',turn=0)
    if 0x7BD<=n<=0x7D0:
        return dict(form='deck',skin='paleoak' if n<=0x7c6 else 'oak',
            profile='rect' if n<=0x7BE or n>=0x7C9 else 'roundCut',trim=n%4,phase=n-0x7bd)
    if name=='eyes':return dict(form='eyes',skin='obsidian',phase=n%4)
    if name in ('power core','gear','power generator'):
        return dict(form='device',skin='iron',profile=name,phase=0 if n<=0x7d5 else n-0x8A7)
    if name in ('stone post','stone column','railing','stone rail','sandstone rail'):
        return dict(form='rail',skin='sand' if 'sandstone' in name else 'limestone' if n<0x7DA or n>=0x8f7 else 'cave',
            profile='column' if n in (0x7D6,0x7D9) else 'post' if n in (0x8EB,0x8EC,0x8EF,0x8F0,0x8F3,0x8F4,0x8F7,0x8F8) else
            'railsOnly' if n in (0x8FB,0x8FC) else 'onePost',phase=n)
    if name=='stone stairs':
        return dict(form='steps',skin='slate',profile='run',turn=n%4)
    if name=='suspension bridge':
        pole=n in [0x7E2,0x7E3,0x7E4,0x7E5,0x7FE,0x7FF,0x800,0x802]
        return dict(form='bridge',skin='rope',pole=pole,phase=0 if pole else (n-(0x801 if n>=0x801 else 0x7E6))%24)
    if name=='sandstone floor':return dict(form='surface',skin='sand',layout='brick')
    if name=='lava fire':return dict(form='lava',skin='obsidian',phase=n-0x81E)
    if name=='iron gate' or name=='wooden gate':
        return dict(form='gate',skin='iron' if 'iron' in name else 'oak',style='iron' if 'iron' in name else 'wood',
              hinge=-1 if n%4<2 else 1,swing=n%2==1,phase=n)
    if 'fence' in name or name in ('wooden post','wooden rail','wooden banister','edging'):
        corner=n in (0x822,0x835,0x84A,0x85C,0x862,0x8B6,0x8CD)
        profile='post' if n in (0x838,0x85F,0x865,0x8B9,0x8C0) else 'corner' if corner else 'span'
        slope=n in range(0x87E,0x882) or n in range(0x884,0x888) or n in range(0x8B2,0x8C7)
        return dict(form='fence',skin='iron' if 'iron' in name else 'oak',
            style='iron' if 'iron' in name else 'banister' if name in ('wooden rail','wooden banister') else 'edging' if name=='edging' else
            'split' if 0x85C<=n<=0x865 else 'standard',profile=profile,slope=slope,phase=n)
    if name=='wooden ramp':return dict(form='steps',skin='oak',profile='ramp',turn=(n-0x87A)%4)
    if name=='treasure pile':return dict(form='treasure',skin='bronze',phase=n%2)
    if name=='piano':return dict(form='instrument',skin='ebony',phase=n-0x88D)
    if name=='cart':return dict(form='cart',skin='oak',phase=n-0x891)
    if name=='anchor':return dict(form='anchor',skin='iron')
    if name.endswith('ladder'):
        return dict(form='ladder',skin='rope' if name=='rope ladder' else 'paleoak',hanging=name=='rope ladder',phase=n-0x899)
    if name in ('fireplace','oven','chimney'):
        half=n in [0x8D0,0x8D1,0x8D3,0x8D6,0x8D9,0x8DB,0x8DC,0x8DF] or (
            n>=0x92B and (n in range(0x92C,0x930) or n in range(0x931,0x935) or n==0x936 or
                          n in range(0x93D,0x943) or n==0x944 or n in range(0x94B,0x951) or n==0x952 or
                          n in range(0x959,0x95F) or n==0x960 or n in range(0x967,0x96D)))
        return dict(form='hearth',skin='limestone' if n<0x951 else 'cave',half=half,turn=int(n%4>=2),
                    active=name=='fireplace' and n>=0x935,oven=name=='oven' or n>=0x935,
                    phase=n%6,narrow=n<0x92B or half,chimney=name=='chimney')
    if name in ('stalagmites','flowstone'):
        return dict(form='cave',skin='brick' if n==0x8E7 else 'cave',profile=name,phase=n-0x8E0)
    if name=='fountain':return dict(form='fountain',skin='marble',phase=n-0x90D)
    if name=='dirt patch':return dict(form='ground',skin='earth',phase=n-0x911)
    if name=='stone step':return dict(form='steps',skin='limestone',profile='landing',turn=n%4)
    if name=='troll head':return dict(form='headProp',skin='hide')
    if name=='beehive':return dict(form='hive',skin='thatch')
    if name=='bees':return dict(form='bees',skin='insect',phase=n-0x91B)
    if name=='cargo':return dict(form='cargo',skin='oak',phase=n-0x96D)
    if n==0x96F:return dict(form='crystalCapsule',skin='crystal')
    if name=='curtains':return dict(form='curtain',skin='redcloth',phase=n-0x980,swag=n in (0x980,0x986))
    if any(w in name for w in ('torch','sconce','lantern','candelabra')):
        return dict(form='lighting',skin='bronze' if 'candelabra' in name else 'iron',profile=name,
                    lit=n not in (0x9FC,0x9FF,0xA02,0xA06,0xA0C,0xA0D),phase=n)
    if name in ('stool','chest of drawers','drawer','dresser','armoire','bedroll','bed'):
        skin='redwood' if n in (0xA30,0xA31,0xA32,0xA33,0xA38,0xA39,0xA3A,0xA3B,0xA4C,0xA4D,0xA50,0xA51) else 'oak'
        return dict(form='furniture',skin=skin,profile=name,phase=n,open=n in (0xA4C,0xA4E,0xA50,0xA52))
    if any(word in name for word in ('bacon','bird','sausage','fish','ham','ribs','roast pig')):
        skin='roast' if n in (0x97B,0x9B7,0x9B8,0x9BB,0x9BC,0x9F2) or 'ham' in name else 'fish' if name=='fish' else 'freshfood'
    elif any(word in name for word in ('cake','muffin','cheese','bread')):
        skin='cheese' if 'cheese' in name else 'bread'
    elif any(word in name for word in ('water','pouch')):skin='hide'
    elif any(word in name for word in ('plate','cider','mug','pitcher','pot','bowl')):
        skin='glass' if 'glass' in name else 'iron' if 'pot' in name else 'ceramic'
    elif any(word in name for word in ('metal','pan','cauldron','kettle','silver','fork','knife','spoon')):skin='iron'
    elif any(word in name for word in ('goblet','stew')):skin='bronze' if name=='goblet' else 'roast'
    elif 'bottle' in name:skin='glass'
    elif any(word in name for word in ('basket','bushel')):skin='rattan'
    elif name in ('pear','apple','grapes','peach','acorn'):skin='fruit'
    else:skin='oak'
    return dict(form='household',skin=skin,profile=name,phase=n)


def axes_for(alpha):
    yy,xx=np.nonzero(alpha>50)
    if np.unique(xx).size<4:return 'x',1
    top=np.full(alpha.shape[1],alpha.shape[0],dtype=int);np.minimum.at(top,xx,yy)
    valid=np.flatnonzero(top<alpha.shape[0]);section=valid[len(valid)//6:len(valid)-len(valid)//6 or None]
    slope=np.polyfit(section,top[section],1)[0]
    overall=np.cov(xx,yy)[0,1]
    return ('x' if slope>=0 else 'z'),(1 if overall>=0 else -1)


def main():
    records=json.loads((OUT/'references.json').read_text());items={}
    for g,r in records.items():
        n=int(g,16); name=r['name']; a=r['originalArt']; h=r['tiledata']['heightZ']
        item=form(n,name,h)
        im=Image.open(OUT/'source'/f'{g}.png').convert('RGBA')
        xy=np.array(im); alpha=xy[:,:,3]; cols=xy[alpha>40,:3]
        palette=np.clip(np.quantile(cols,.68,axis=0)*1.17,12,239).astype(int).tolist()
        axis,diagonal=axes_for(alpha)
        if item['form'] in ('door','bridge','gate','fence','hearth','curtain','ladder'):
            diagonal=1 if axis=='x' else -1
        if item['form']=='steps' and item['profile'] in ('run','rockRun','rockSide','ramp'):
            # Long tread edges dominate the covariance where tile variants turn the run.
            item['treadAxis']=axis
        if item['form']=='roof':previous.fit_roof(im,item)
        if item.get('patch'):
            item['cells']=previous.silhouette_grid(im,a) or previous.silhouette_grid(im,a,False) or [[2,4],[3,4],[3,5]]
        if item['form']=='hearth':
            item['turn']=1 if axis=='z' else 0
            if item['chimney']:item['oven']=False
        item.update(name=name,heightZ=h,height=h*.126,palette=palette,axes=[axis],diagonal=diagonal,
                    widthPx=a['bboxPx'][2]-a['bboxPx'][0],spriteHeightPx=a['bboxPx'][3]-a['bboxPx'][1],
                    foot=a['worldAnchorPx'],spriteBox=a['bboxPx'])
        items[g]=item
    (HERE/'design.json').write_text(json.dumps(dict(version='0652-0a5f-orthographic-v2',tileM=1.16,zUnitM=.126,items=items),indent=2)+'\n')


if __name__=='__main__':main()
