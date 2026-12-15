"""Read the 1,000 Graphic records and assign forms in object coordinates."""
import json
from pathlib import Path
from importlib.util import spec_from_file_location, module_from_spec

from PIL import Image
import numpy as np

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[2]/'art/item/0e54-126f-orthographic-v2'
loader=spec_from_file_location('asset_fit',HERE.parent/'orthographic-0a60-0e53/design.py')
earlier=module_from_spec(loader)
loader.loader.exec_module(earlier)

GEMS={'gemstone','gemstones','jewel','jewels','star sapphire','sapphire','emerald','ruby','citrine','amber','amethyst','tourmaline','diamond'}
INSTRUMENTS={'drum','tambourine','harp','standing harp','lute','music stand','sheet music'}
POTTERY={'basin','water tub','empty tub','mortar and pestle','bottle','empty bottle','glass pitcher','pitcher of water','bucket of water',
         'skull mug','pewter mug','spittoon','empty jar','full jar','half empty jar','wash basin','bottled world','flask','jar','dyeing tub','alchemy tub'}
BAGS={'bag','pouch','picnic basket','sack of flour','open sack of flour','giant sack'}
CHESTS={'metal chest','wooden box','crate','strong box','metal crate','barrel','keg','apple bobbing barrel','barrel hoops','barrel tap'}
INK={'pen and ink','paints and brush','feather','feathers','sewing kit','scissors','spool of thread'}
GAMES={'playing cards','checkers','game board','dice and cup','chess pieces','mahjong game','backgammon game'}
TOOLS={'broken knife','horse shoes','forged metal','tongs','chisels','dovetail saw','moulding planes','nails','jointing plane',
       'smoothing plane','saw','draw knife','froe','inshave','scorp','small wooden spoon','large wooden spoon','rolling pin','flour sifter'}
GEARS={'clock parts','axle with gears','gears','hinge','sextant','sextant parts','axle','springs','lever','switch','fitting','trigger'}
FABRIC={'tapestry','bolt of cloth','carpet','clean bandage','grass mat','woven mat','straw pillow','hammock','fur','cut up leather','pileof hides','stretched hide'}
GRAVES={'grave','gravestone','memorial to Gwenno','bones','skeleton','statue','altar','wall carving','pedestal','stone chair'}
EFFECTS={'fireball','moongate','fire pit','fire trap','gas trap','magical sparkles','magical lava rock','blood','blood smear'}
MACHINES={'spinning wheel','upright loom','globe','clock','clock frame','anvil','forge','loom bench','dress form','training dummy'}
WOODWORK={'bed','bamboo table','log table','bamboo stool','cot','stone table','stone bench','table','rack','block','archery butte','dungeon ramp','crumbling floor','fireplace'}
HANGING={'easel','easel with canvas','rack of canvases','hanging pole','cannon','cannon ball','cannon balls','arrow','arrows','arrow fletching',
         'arrow shafts','throwing star','throwing axe','throwing dart','throwing dagger','Guillotine','guillotine','iron maiden','shackles'}
SCENERY={'stump','twig','hay','sheaf of hay','horse dung','strange tree','strange leaves','hay sheave','wood curls','bush',
         'hanging plant','flower in vase','flower pot','flowerpot','potted tree','mushroom','garbage','pile of garbage','boulder','stone'}
FOOD={'bread loaf','dough','cookie mix','pizza','baked pie','unbaked pie','spam','uncooked pizza','dough bowl'}
JEWELRY={'bracelet','earrings','necklace','ring','copper key','gold key','iron key','rusty iron key','key ring','magic key',
         'copper coin','copper coins','gold coin','gold coins','string of shells','nautilus','conch shell','shells','shell'}


def classify(n,name,blank):
    def row(form,skin,**kw):return dict(form=form,skin=skin,profile=name,phase=n,**kw)
    if blank:return row('marker','obsidian')
    if name in ('portrait','painting'):return row('frame','oak',picture=(n//2)%5)
    if name in ('holy symbol','rune','ankh symbol','pentagram'):return row('symbol','silver',shape='planar' if name=='pentagram' else 'upright')
    if name in FABRIC:
        code='rugsilver' if name=='carpet' else 'rugloom' if name=='tapestry' else 'sail' if name in ('hammock','bolt of cloth')             else 'linen' if name=='clean bandage' else 'hide' if name in ('fur','cut up leather','pileof hides','stretched hide') else 'wool'
        return row('fabric',code)
    if name in GEMS:return row('gem','crystal')
    if name in INSTRUMENTS:return row('music','oak')
    if name in POTTERY or name.endswith('potion'):
        return row('vessel','glass' if 'bottle' in name or 'potion' in name or name in ('flask','glass pitcher','bottled world') else
            'iron' if 'pewter' in name or name=='spittoon' else 'oak' if 'tub' in name or 'bucket' in name else 'ceramic')
    if name in BAGS:return row('bag','rattan' if 'basket' in name else 'wool' if name.endswith('flour') or name=='giant sack' else 'leather')
    if name in CHESTS:return row('chest','iron' if name in ('metal chest','metal crate','barrel hoops') else 'oak')
    if name in INK:return row('ink','paper' if name=='feather' else 'iron' if name=='scissors' else 'oak')
    if name in GAMES:return row('game','oak')
    if name in TOOLS:return row('handtool','oak' if 'wooden' in name or 'plane' in name else 'iron')
    if name in GEARS:return row('hardware','bronze' if 'sextant' in name else 'iron')
    if name in GRAVES:
        return row('monument','earth' if name=='grave' else 'bone' if name in ('bones','skeleton') else 'limestone')
    if name in EFFECTS:return row('effect','portal' if name=='moongate' else 'obsidian' if 'fire' in name else 'leaf' if name=='gas trap'
                         else 'iron' if 'lava' in name else 'crystal' if 'sparkles' in name else 'blood')
    if name in MACHINES:return row('fixture','iron' if name in ('anvil','forge') else 'oak')
    if name in WOODWORK:return row('furniture','limestone' if name.startswith('stone') or name=='fireplace' else
            'cave' if name in ('dungeon ramp','crumbling floor') else 'oak')
    if name in HANGING:return row('scenery','iron' if 'cannon' in name or 'throwing' in name or name in ('iron maiden','shackles') else 'oak')
    if name in SCENERY:return row('natural','leaf' if name in ('strange leaves','bush','hanging plant','flower in vase','flowerpot','potted tree') else
            'bark' if name in ('strange tree','stump','twig') else 'mushroom' if name=='mushroom' else 'thatch' if 'hay' in name else
            'limestone' if name in ('boulder','stone') else 'earth')
    if name in FOOD:return row('food','bread')
    if name in JEWELRY:return row('jewelry','bronze' if 'gold' in name or 'copper' in name or 'key' in name else
            'linen' if 'shell' in name or name=='nautilus' else 'silver')
    if 'web' in name or name in ('egg case','cocoon'):return row('web','linen')
    if any(t in name for t in ('trap','floor saw','floor spikes','stone face')):
        return row('dungeon','limestone' if name=='stone face' or name=='boulder trap' else 'iron')
    if name in ('blank scroll','scroll','book'):return row('paperwork','paper' if 'scroll' in name else 'leather')
    if name=='dragon lamp':return row('lamp','iron')
    if name in ('dyes','pile of wool','saddle') or 0xF78<=n<=0xF91:
        return row('reagent','wool' if name=='pile of wool' else 'hide' if name=='saddle' else 'crystal' if name in ('Black Pearl','Nox Crystal') else 'earth')
    raise ValueError((hex(n),name))


def main():
    refs=json.loads((OUT/'references.json').read_text());items={}
    for g,r in refs.items():
        im=Image.open(OUT/'source'/f'{g}.png').convert('RGBA')
        a=r['originalArt'];n=int(g,16);bbox=a['bboxPx'];blank=bbox is None
        x0,y0,x1,y1=bbox or [0,0,im.width,im.height]
        ar=np.array(im);p=ar[ar[:,:,3]>25,:3].astype(float)
        q=np.array([[120,111,95]]) if not len(p) else p
        warm=q[(q[:,0]>q[:,1]*1.18)&(q[:,1]>q[:,2]*1.13)]
        greens=q[(q[:,1]>q[:,0]*1.09)&(q[:,1]>q[:,2]*1.15)]
        neut=q[np.ptp(q,axis=1)<43];bright=q[np.ptp(q,axis=1)>58]
        name=r['name'] or 'empty tile'
        item=classify(n,name,blank)
        axis,diag=earlier.previous.axes_for(ar[:,:,3]) if not blank else ('x',1)
        h=(r['tiledata'] or {}).get('heightZ',0)
        item.update(name=name,blank=blank,palette=earlier.rgb(q,.67,1.16),woodTint=earlier.rgb(warm,.69,1.22) if len(warm)>6 else [129,84,48],
           leafTint=earlier.rgb(greens,.70,1.30) if len(greens)>4 else [68,97,50],clothTint=earlier.rgb(neut,.70,1.19) if len(neut)>5 else [181,174,151],
           accent=earlier.rgb(bright,.66,1.16) if len(bright)>4 else [172,137,81],heightZ=h,height=h*.126,axes=[axis],diagonal=diag,
           widthPx=x1-x0,spriteHeightPx=y1-y0,foot=a['worldAnchorPx'],spriteBox=[x0,y0,x1,y1],
           density=round(len(p)/((x1-x0)*(y1-y0)),3),animated=bool(r['animation'].get('hasAnimation')))
        if item['form']=='monument' and name=='gravestone':
            item['round']=n in range(0x1165,0x116D) or n in (0xED7,0xED8,0xED9,0xEDA,0x1177,0x1178,0x1179,0x117A,0x117B)
            item['obelisks']=n in range(0xED4,0xED7) or n in (0xEDD,0xEDE,0x1171,0x1172,0x1173,0x1174,0x1186,0x1189)
            item['double']=n in (0x1175,0x1176,0x117D,0x117E)
        if item['form']=='natural' and name in ('strange tree','potted tree'):item['bands']=earlier.shapes(ar)
        if item['profile'] in ('crumbling floor','pentagram','altar','carpet'):
            item['cells']=earlier.previous.previous.silhouette_grid(im,a)
        items[g]=item
    (HERE/'design.json').write_text(json.dumps(dict(version='0e54-126f-orthographic-v2',tileM=1.16,zUnitM=.126,items=items),indent=2)+'\n')

if __name__=='__main__':main()
