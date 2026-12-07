"""Bake authored mineral, textile, metal and emissive PBR maps for this batch."""
from concurrent.futures import ProcessPoolExecutor
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import json
import math

from PIL import Image, ImageDraw
import numpy as np

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[2]/'art/item/1270-16fe-orthographic-v2/textures'
loader=spec_from_file_location('surface_recipes',HERE.parent/'orthographic-0e54-126f/bake.py')
batch=module_from_spec(loader)
loader.loader.exec_module(batch)
batch.OUT=OUT
batch.base.OUT=OUT
batch.base.library.OUT=OUT
batch.base.library.previous.OUT=OUT
profiles=batch.profiles
profiles.update({
    'basalt':('stone',.94,.00), 'graystone':('stone',.87,.00), 'virtue':('veins',.77,.00),
    'pewter':('metal',.65,.62), 'wax':('veins',.68,.00), 'steel':('metal',.47,.68),
    'fur':('textile',.93,.00), 'molten':('stone',.47,.00), 'luminous':('glass',.29,.06), 'bannercloth':('textile',.90,.00),
})
BANNERS=('checks','pennon','quartered','border','scroll','lozenges','crest')
profiles.update({f'banner_{name}':('textile',.89,.00) for name in BANNERS})


def banner(name):
    dark='#4b4940'; pale='#b5b6ac'; gold='#be9741'; ivory='#e5ddbb'
    img=Image.new('RGB',(512,512),dark); d=ImageDraw.Draw(img)
    d.rectangle((17,18,494,493),outline=gold,width=5)
    d.rectangle((30,31,483,482),outline=pale,width=2)
    if name=='checks':
        for j in range(7):
            for i in range(4):
                if (i+j)%2==0:
                    x=35+i*111;y=35+j*63
                    d.polygon([(x+8,y),(x+106,y),(x+98,y+62),(x,y+62)],fill=pale)
    elif name=='lozenges':
        for j in range(7):
            for i in range(5):
                x=57+i*98+(j%2)*49;y=52+j*69
                if x>480:continue
                d.polygon([(x,y-30),(x+34,y),(x,y+31),(x-35,y)],fill=gold if (i+j)%3==0 else pale)
    elif name=='quartered':
        d.rectangle((40,38,254,257),fill='black')
        d.rectangle((256,259,472,472),fill='black')
        d.rectangle((254,38,472,257),fill=pale)
        d.rectangle((40,259,254,472),fill=pale)
        d.line((38,38,474,473),fill=gold,width=15)
        d.line((474,38,38,473),fill=ivory,width=11)
    elif name=='pennon':
        d.rectangle((222,32,290,482),fill=gold)
        d.rectangle((297,32,317,482),fill=pale)
        d.rectangle((194,32,216,482),fill=pale)
    elif name=='border':
        d.rounded_rectangle((104,46,407,461),radius=80,outline=gold,width=21)
        d.rounded_rectangle((129,74,382,438),radius=59,outline=pale,width=7)
        d.rectangle((120,55,383,82),fill=gold)
        for y in (174,245,316):d.polygon([(256,y-22),(281,y),(256,y+22),(231,y)],fill=ivory)
    elif name=='scroll':
        for i in range(4):
            cy=104+i*102
            points=[]
            for j in range(57):
                a=j/56*math.tau*1.5;r=8+52*j/56
                points.append((256+math.cos(a)*r,cy+math.sin(a)*r*.68))
            d.line(points,fill=gold,width=7,joint='curve')
    else:
        d.polygon([(133,125),(382,125),(364,300),(256,395),(151,302)],fill=pale,outline=gold,width=8)
        d.polygon([(255,155),(327,251),(255,343),(186,252)],fill=dark,outline=ivory,width=6)
        for x in [-1,1]:d.line((256-62*x,312,256+59*x,186),fill=gold,width=7)
    return img


def molten(size):
    u,v=np.meshgrid((np.arange(size)+.5)/size,(np.arange(size)+.5)/size)
    rng=np.random.default_rng(2429)
    centers=rng.uniform(0,1,(15,2))
    deformation=.031*np.sin(v*math.tau*4)+.018*np.sin((u+v)*math.tau*6)
    power=np.stack([np.minimum(np.abs((u+deformation-x+.5)%1-.5),.51)**2+
                    np.minimum(np.abs((v-deformation-y+.5)%1-.5),.51)**2 for x,y in centers],axis=0)
    a,b=np.partition(power,1,axis=0)[:2]**.5
    seam=b-a
    heat=np.clip(np.exp(-seam*34)*(.72+.28*np.sin((u-v)*math.tau*6)**2),0,1)
    rock=.30+.63*heat
    color=np.stack((.44+.56*heat,.018+.68*heat**1.9,.012+.28*heat**3.2),axis=2)
    return color,rock


def bake(job):
    batch.bake(job)
    name,lod,size=job
    if name.startswith('banner_'):
        pattern=np.asarray(banner(name[7:]).resize((size,size),Image.Resampling.LANCZOS),dtype=np.float32)/255
    elif name=='molten':
        pattern,_=molten(size)
    elif name=='luminous':
        y=np.linspace(0,1,size)[:,None,None]
        lower=np.array([.64,.17,.62])[None,None,:]; top=np.array([.27,.78,1.0])[None,None,:]
        pattern=np.repeat(lower*(1-y)+top*y,size,axis=1)
    else:return
    for condition in ('new','aged'):
        file=OUT/lod/f'{name}-{condition}-albedo.png'
        grain=np.asarray(Image.open(file),dtype=np.float32)/255
        blend=np.clip(pattern*(.58+.49*grain),0,1)
        Image.fromarray(np.uint8(np.round(blend*255))).save(file,compress_level=4)


if __name__=='__main__':
    design=json.loads((HERE/'design.json').read_text())['items']
    accents={'iron','bronze','sand','limestone','oak','mortar','glass','canvas','rope','linen','wool','leather','redwood','ebony',
             'obsidian','paper','paint','water','crystal','portal','fish','charcoal','leaf','bark','thatch','petal','fruit','earth','hide',
             'cave','rattan','silver','blood','target','globe','bread','bone','ceramic','pewter','freshfood','roast',
             'molten','luminous','wax','fur','graystone'}
    names=sorted(accents|{i['skin'] for i in design.values()}|{f'banner_{p}' for p in BANNERS})
    jobs=[(key,lod,n) for key in names for lod,n in (('high',1024),('low',256))]
    with ProcessPoolExecutor(max_workers=5) as pool:
        list(pool.map(bake,jobs))
