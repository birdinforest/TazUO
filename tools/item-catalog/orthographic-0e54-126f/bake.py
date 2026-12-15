"""Generate new and aged surface maps for the workshop and dungeon Graphic batch."""
from concurrent.futures import ProcessPoolExecutor
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import json
import math

from PIL import Image, ImageDraw
import numpy as np

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[2]/'art/item/0e54-126f-orthographic-v2/textures'
loader=spec_from_file_location('base_baker',HERE.parent/'orthographic-0a60-0e53/bake.py')
base=module_from_spec(loader)
loader.loader.exec_module(base)
base.OUT=OUT
base.library.OUT=OUT
base.library.previous.OUT=OUT
profiles=base.profiles
profiles.update({
    'bone':('veins',.82,.00),'silver':('metal',.48,.68),'blood':('glass',.30,.00),
    'sail':('textile',.90,.00),'rugsilver':('textile',.95,.00),'rugloom':('textile',.88,.00),
    'target':('timber',.87,.00),'globe':('terracotta',.69,.00),
})
profiles.update({f'portrait{i}':('textile',.88,.00) for i in range(5)})


def motif(name):
    image=Image.new('RGB',(512,512),'#867b66')
    draw=ImageDraw.Draw(image)
    if name=='target':
        image.paste('#c6b88e',(0,0,512,512))
        for r,tint in [(201,'#862a22'),(157,'#cfbe93'),(114,'#882e27'),(69,'#cdbf9e'),(36,'#9b332c')]:
            draw.ellipse((256-r,256-r,256+r,256+r),fill=tint)
    elif name=='globe':
        image.paste('#344f5b',(0,0,512,512))
        for i in range(13):
            x=(73*i+38)%512;y=(89*i+17)%512
            poly=[(x+math.cos(a*math.pi/7)*(20+(a*19+i*15)%100),
                   y+math.sin(a*math.pi/7)*(19+(a*16+i*11)%70)) for a in range(14)]
            draw.polygon(poly,fill=['#9a9168','#64704e','#c6ab70'][i%3])
        for x in range(0,512,64):draw.line((x,0,x,512),fill='#aa9c78',width=1)
        for y in range(0,512,64):draw.line((0,y,512,y),fill='#a69a7c',width=1)
    elif name=='rugloom':
        image.paste('#253943',(0,0,512,512))
        draw.rectangle((15,15,496,495),outline='#a97941',width=11)
        draw.rectangle((35,33,472,477),outline='#615337',width=5)
        for cy in (124,255,385):
            for cx in (96,255,419):
                for i in range(5):
                    a=i*math.tau/5;c=math.cos(a);s=math.sin(a)
                    draw.polygon([(cx,cy),(cx+c*44-s*20,cy+s*44+c*20),(cx+c*67,cy+s*67),
                                  (cx+c*44+s*20,cy+s*44-c*20)],fill=['#526746','#9e7450','#a79254'][(cx+cy+i)%3])
                draw.ellipse((cx-9,cy-9,cx+9,cy+9),fill='#d1a14f')
    elif name.startswith('portrait'):
        i=int(name[-1])
        bg,layer,light,accent=[
          ('#322b29','#625042','#c9ac75','#805338'),('#2e3027','#435741','#c0a470','#536c56'),
          ('#38303b','#644953','#cfaf84','#624766'),('#332926','#584432','#b5aa8c','#815945'),
          ('#242c32','#374c5b','#ceb891','#5b647a')][i]
        image.paste(bg,(0,0,512,512))
        draw.rectangle((54,28,458,486),fill=layer,outline=accent,width=13)
        cx=226+(i%3)*24
        draw.ellipse((cx-85,82,cx+85,263),fill=bg)
        draw.polygon([(84,496),(115,369),(cx-77,296),(cx+57,299),(413,374),(437,496)],fill=accent)
        draw.polygon([(cx-50,271),(cx+48,270),(cx+70,327),(cx+27,373),(cx-49,331)],fill=light)
        draw.ellipse((cx-60,145,cx+66,304),fill=light)
        draw.polygon([(cx-68,157),(cx-40,119),(cx+31,118),(cx+70,166),(cx+59,205),(cx+16,168),(cx-49,190)],fill=bg)
        draw.line((cx-38,216,cx-22,212),fill=layer,width=4)
        draw.line((cx+24,215,cx+43,214),fill=layer,width=4)
        draw.line((cx-13,266,cx+24,266),fill=accent,width=3)
    else:return None
    return image


def bake(job):
    base.bake(job)
    name,lod,size=job
    artwork=motif(name)
    if artwork is None:return
    design=np.asarray(artwork.resize((size,size),Image.Resampling.LANCZOS),dtype=np.float32)/255
    for condition in ('new','aged'):
        path=OUT/lod/f'{name}-{condition}-albedo.png'
        grain=np.asarray(Image.open(path),dtype=np.float32)/255
        shade=np.clip(design*(.51+.59*grain),0,1)
        Image.fromarray(np.uint8(np.round(shade*255))).save(path,compress_level=4)


if __name__=='__main__':
    items=json.loads((HERE/'design.json').read_text())['items']
    accents={'iron','bronze','sand','limestone','oak','mortar','glass','canvas','rope','linen','wool','leather','redwood','ebony',
             'obsidian','paper','paint','water','crystal','portal','fish','charcoal','leaf','bark','thatch','petal','fruit','earth','hide',
             'cave','rattan','silver','blood','target','globe','bread','bone','ceramic'}
    names=sorted(accents|{i['skin'] for i in items.values()}|{f'portrait{i}' for i in range(5)})
    jobs=[(name,lod,size) for name in names for lod,size in (('high',1024),('low',256))]
    with ProcessPoolExecutor(max_workers=5) as pool:
        list(pool.map(bake,jobs))
