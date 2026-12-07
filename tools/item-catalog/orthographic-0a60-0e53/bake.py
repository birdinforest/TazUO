"""Author wood, textile, garden, glass and painted atlas variants for this batch."""
from concurrent.futures import ProcessPoolExecutor
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import json

import numpy as np
from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[2]/'art/item/0a60-0e53-orthographic-v2/textures'
loader=spec_from_file_location('surface_library',HERE.parent/'orthographic-0652-0a5f/bake.py')
library=module_from_spec(loader)
loader.loader.exec_module(library)

library.OUT=OUT
library.previous.OUT=OUT
profiles=library.previous.PROFILES
profiles.update({
    'bark':('timber',.92,.00), 'leaf':('foliage',.78,.00), 'mushroom':('veins',.67,.00),
    'wool':('textile',.94,.00), 'linen':('textile',.85,.00), 'leather':('stone',.82,.00),
    'hair':('timber',.84,.00), 'feather':('textile',.90,.00), 'obsidian':('cleavage',.61,.00),
    'paint':('textile',.72,.00), 'paper':('veins',.92,.00), 'picture':('textile',.89,.00),
    'petal':('textile',.78,.00), 'charcoal':('stone',.94,.00), 'portal':('glass',.35,.00),
})
RUGS={
    'brick':('#623b37','#9d694d','#4b3032'), 'olive':('#4d5334','#8f8146','#373620'),
    'navy':('#213953','#cf9c64','#2a6579'), 'crimson':('#671e1d','#d59243','#9a2c21'),
    'violet':('#302a4f','#cca54a','#403c81'), 'gold':('#5f421f','#c69e3b','#74652d'),
    'ochre':('#633329','#bd8052','#91562a'), 'floral':('#4f3347','#c38961','#52507e'),
    'marine':('#1d4350','#7db2bb','#295d76'),
}
profiles.update({f'rug_{n}':('textile',.92,.00) for n in RUGS})
MEDALLIONS=['violet','gold','floral','marine']
profiles.update({f'rug_{n}_med':('textile',.90,.00) for n in MEDALLIONS})


def rug_pattern(name):
    key,mode=(name.split('_')+[''])[:2]
    a,b,c=RUGS[key]
    image=Image.new('RGB',(512,512),a);draw=ImageDraw.Draw(image)
    if mode=='med':
        draw.ellipse((58,58,454,454),outline=c,width=5)
        draw.ellipse((74,74,438,438),outline=b,width=3)
        for j in range(8):
            t=j*np.pi/4
            points=[]
            for i in range(90):
                s=i*2*np.pi/90
                x=154+43*np.cos(s)
                y=28*np.sin(s)+13*np.sin(s*3)
                points.append((256+x*np.cos(t)-y*np.sin(t),256+x*np.sin(t)+y*np.cos(t)))
            draw.polygon(points,fill=c,outline=b,width=4)
            draw.line([(256+22*np.cos(t),256+22*np.sin(t)),(256+122*np.cos(t),256+122*np.sin(t))],fill=b,width=4)
        draw.ellipse((213,213,299,299),fill=c,outline=b,width=5)
        for x,y in [(226,255),(256,225),(286,255),(256,285)]:
            draw.ellipse((x-8,y-8,x+8,y+8),fill=b)
        return image
    if name in ('brick','olive'):
        for i in range(9,512,18):
            for j in range(9,512,18):
                u=i+9*(j//18%2)
                draw.line((u-2,j,u,j+3,u+3,j),fill=c,width=1)
                draw.point((u,j-3),fill=b)
        return image
    draw.rectangle((21,21,490,490),outline=c,width=11)
    draw.rectangle((35,35,476,476),outline=b,width=2)
    draw.rectangle((42,42,470,470),outline=c,width=3)
    for i in range(30,483,12):
        for x,y in [(i,27),(i,484),(27,i),(484,i)]:
            draw.line((x-2,y-2,x+2,y+2),fill=b,width=2)
    sites=(134,378) if name=='crimson' else (96,256,416) if name=='navy' else (107,210,312,411)
    for cx in sites:
        for cy in sites:
            for dx,dy in [(0,-17),(0,17),(-17,0),(17,0)]:
                draw.polygon([(cx,cy),(cx+dx-dy*.26,cy+dy+dx*.26),(cx+dx*1.23,cy+dy*1.23),
                              (cx+dx+dy*.26,cy+dy-dx*.26)],fill=b)
            draw.ellipse((cx-3,cy-3,cx+3,cy+3),fill=c)
    return image


def painting():
    # A newly drawn landscape on canvas.
    image=Image.new('RGB',(512,512),'#2d2e26')
    draw=ImageDraw.Draw(image)
    draw.polygon([(0,284),(170,211),(270,258),(512,180),(512,0),(0,0)],fill='#6c6252')
    draw.ellipse((346,60,409,123),fill='#cfb47b')
    draw.polygon([(0,271),(93,191),(215,260),(342,196),(512,261),(512,398),(0,380)],fill='#3e5043')
    draw.polygon([(0,364),(166,304),(259,341),(433,287),(512,324),(512,512),(0,512)],fill='#4d5536')
    draw.polygon([(260,512),(227,445),(293,398),(329,371),(291,343),(369,384),(322,444),(365,512)],fill='#938066')
    for x,y,h in [(58,349,144),(93,374,103),(143,376,84),(466,363,111),(437,382,99)]:
        draw.polygon([(x,y-h),(x-23,y-26),(x-34,y),(x+28,y),(x+17,y-26)],fill='#272f24')
    return image


def bake(job):
    library.bake(job)
    name,lod,size=job
    pattern=rug_pattern(name[4:]) if name.startswith('rug_') else painting() if name=='picture' else None
    if pattern is None:return
    pattern=np.asarray(pattern.resize((size,size),Image.Resampling.LANCZOS),dtype=np.float32)/255
    for condition in ('new','aged'):
        path=OUT/lod/f'{name}-{condition}-albedo.png'
        grain=np.asarray(Image.open(path),dtype=np.float32)/255
        blend=np.clip(pattern*(.63+grain*.49),0,1)
        Image.fromarray(np.uint8(np.round(blend*255))).save(path,compress_level=4)


if __name__=='__main__':
    design=json.loads((HERE/'design.json').read_text())['items']
    accents={'iron','bronze','sand','limestone','oak','mortar','glass','canvas','rope','linen','wool','leather',
             'redwood','ebony','obsidian','paper','picture','paint','water','crystal','portal','fish','charcoal',
             'leaf','bark','thatch','petal','fruit'}
    names=sorted(accents|{v['skin'] for v in design.values()})
    import sys
    names=sys.argv[1:] or names
    jobs=[(name,lod,size) for name in names for lod,size in (('high',1024),('low',256))]
    with ProcessPoolExecutor(max_workers=5) as pool:
        list(pool.map(bake,jobs))
