"""Author repeatable albedo, tangent normal and ORM maps by physical material."""
from concurrent.futures import ProcessPoolExecutor
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / 'art/item/042c-0651-orthographic-v2/textures'
loader = spec_from_file_location('surfaces', HERE.parent / 'orthographic-00ec-01e5/bake.py')
shared = module_from_spec(loader)
loader.loader.exec_module(shared)

# Atlas palette is deliberately neutral. Per-Graphic sRGB baseColorFactor supplies the pigment.
PROFILES = {
    'oak': ('timber', .77, .00), 'greenlog': ('timber', .85, .00), 'greylog': ('timber', .84, .00),
    'beam': ('timber', .84, .00), 'shingle': ('timber', .88, .00),
    'frond': ('foliage', .84, .00), 'thatch': ('foliage', .91, .00),
    'canvas': ('textile', .89, .00), 'tattered': ('textile', .94, .00), 'velvet': ('textile', .85, .00),
    'marble': ('veins', .54, .00), 'limestone': ('stone', .82, .00),
    'sand': ('stone', .91, .00), 'cave': ('stone', .92, .00), 'slate': ('cleavage', .79, .00),
    'bluestone': ('cleavage', .82, .00), 'copperstone': ('stone', .86, .00),
    'brick': ('terracotta', .87, .00), 'terracotta': ('terracotta', .81, .00), 'obsidian': ('stone', .75, .00),
    'jade': ('veins', .42, .00), 'mortar': ('stone', .92, .00),
    'iron': ('metal', .55, .65), 'bronze': ('metal', .48, .67),
    'azure': ('glass', .23, .00), 'amethyst': ('glass', .26, .00), 'obscuration': ('flat', .81, .00),
}


def bake(task):
    name,lod,size=task
    family,base_rough,base_metal=PROFILES[name]
    seed=sum((i+9)*ord(ch) for i,ch in enumerate(name))
    rng=np.random.default_rng(seed)
    coords=(np.arange(size)+.5)/size
    u,v=np.meshgrid(coords,coords)
    def noise(x,y):
        return shared.masonry.timber.noise(u,v,x,y,rng)
    cloud,grain,detail,chips=noise(9,11),noise(44,54),noise(117,125),noise(22,24)
    perimeter=np.minimum(np.minimum(u,1-u),np.minimum(v,1-v))
    edge=np.exp(-perimeter*56)
    fine=(detail-.5)*.022
    relief=fine.copy()
    color=(cloud-.5)*.09+(grain-.5)*.085
    pit=np.maximum(0,.34-chips)
    if family=='timber':
        wood=noise(4,90)
        grainlines=np.sin((v*73+(cloud-.5)*.87+wood*.27)*2*np.pi)
        knot=np.exp(-((u-.44)**2*35+(v-.39)**2*260))
        split=np.exp(-np.abs(v-.43-.010*np.sin(u*24))*275)*knot
        color+=wood*.14+grainlines*.029-knot*.07-split*.16
        relief+=.047*wood+.022*grainlines-.10*split
    elif family=='foliage':
        stem=np.sin((v*31+.92*u+(cloud-.5)*.85)*2*np.pi)
        striae=np.sin((v*86-2.2*u+grain*.28)*2*np.pi)
        relief+=stem*.050+striae*.015
        color+=stem*.10+striae*.039
    elif family=='textile':
        weft=np.sin(u*91*2*np.pi)
        warp=np.sin(v*94*2*np.pi)
        weave=(weft+warp)*.5
        color+=weave*.048+cloud*.10
        relief+=weave*.031
    elif family=='veins':
        waves=np.abs(np.sin((u*2.7+v*2.1+cloud*.4+grain*.07)*np.pi))
        veins=np.exp(-waves*25)*(.35+.65*grain)
        color-=veins*.17
        relief-=veins*.009
    elif family=='cleavage':
        wave=np.cos((v*15+u*3.8+cloud*.72)*2*np.pi)
        layers=np.exp(-np.abs(wave)*13)
        color+=wave*.038-layers*.05
        relief+=.032*cloud+.020*wave-layers*.026
    elif family in ('stone','terracotta'):
        color+=.11*(detail-.5)+.11*grain-.16*pit
        relief+=.066*grain+.026*cloud-.13*pit
    elif family=='metal':
        scratches=noise(7,111)
        color+=.17*scratches-.19*pit
        relief+=.029*scratches-.09*pit
    elif family=='glass':
        color=cloud*.024
        relief*=.09

    dst=OUT/lod
    dst.mkdir(parents=True,exist_ok=True)
    for condition in ('new','aged'):
        aged=condition=='aged'
        wear=(edge*(.55*detail+.45*chips)+pit*.80)*(.90 if aged else .22)
        if family in ('flat','glass'): wear*=.16
        base=np.clip(.89+color-(.064 if aged else 0)+wear*.11-(.13 if aged else .042)*pit,0,1)
        # A cool oxidation tint for iron and a warmer rim polish for bronze.
        tint=[.992,.997,1.0] if name=='iron' else [1.0,.995,.975] if name=='bronze' else [1,1,1]
        albedo=base[...,None]*np.array(tint)
        if family=='metal' and aged:
            oxidation=np.maximum(0,.42-cloud)*.33
            albedo-=oxidation[...,None]*np.array([1.0,.77,.61] if name=='bronze' else [.74,.93,1.0])
        height=relief-wear*.051
        dy,dx=np.gradient(height.astype(np.float32))
        dx*=size*.063
        dy*=size*.063
        inv=(1+dx*dx+dy*dy)**-.5
        normal=(np.stack((-dx*inv,dy*inv,inv),axis=-1)+1)*.5
        rough=np.clip(base_rough+(.07 if aged else 0)+.18*(grain-.5)-wear*.11,.11,.98)
        orm=np.stack((np.clip(.99-.44*pit-wear*.10,0,1),rough,np.maximum(0,base_metal-wear*(.23 if aged else 0))),axis=-1)
        for channel,array in zip(('albedo','normal','orm'), (albedo,normal,orm)):
            image=np.uint8(np.clip(array*255,0,255).round())
            Image.fromarray(image).save(dst/f'{name}-{condition}-{channel}.png',compress_level=4)


if __name__=='__main__':
    jobs=[(key,lod,size) for key in PROFILES for lod,size in (('high',1024),('low',256))]
    with ProcessPoolExecutor(max_workers=5) as pool:
        list(pool.map(bake,jobs))
