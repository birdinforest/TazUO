"""Bake the material families used by the Graphic-keyed architectural and prop models."""
from concurrent.futures import ProcessPoolExecutor
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import json

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / 'art/item/0652-0a5f-orthographic-v2/textures'
loader = spec_from_file_location('previous_surface_baker', HERE.parent / 'orthographic-042c-0651/bake.py')
previous = module_from_spec(loader)
loader.loader.exec_module(previous)

previous.OUT=OUT
previous.PROFILES.update({
    'paleoak':('timber',.78,.00), 'redwood':('timber',.76,.00), 'ebony':('timber',.67,.00),
    'rattan':('foliage',.85,.00), 'rope':('textile',.92,.00), 'hide':('stone',.83,.00),
    'redcloth':('textile',.90,.00), 'moss':('stone',.93,.00), 'earth':('stone',.96,.00),
    'glass':('glass',.185,.00), 'water':('glass',.21,.00), 'crystal':('glass',.24,.05),
    'ceramic':('veins',.53,.00), 'bread':('terracotta',.92,.00), 'cheese':('veins',.65,.00),
    'freshfood':('veins',.52,.00), 'roast':('terracotta',.76,.00), 'fish':('cleavage',.55,.00),
    'fruit':('terracotta',.61,.00), 'insect':('cleavage',.69,.00),
})

def bake(job):
    previous.bake(job)
    name,lod,size=job
    surface,_,_=previous.PROFILES[name]
    px=(np.arange(size)+.5)/size
    u,v=np.meshgrid(px,px)
    rng=np.random.default_rng(sum((i+7)*ord(ch) for i,ch in enumerate(name)))
    def sample(nx,ny):
        return previous.shared.masonry.timber.noise(u,v,nx,ny,rng)
    pale=sample(9,11)
    fine=sample(92,86)
    details=sample(29,27)
    valley=np.maximum(.42-details,0)
    edge=np.exp(-np.minimum(np.minimum(u,1-u),np.minimum(v,1-v))*37)
    if name=='rattan':
        over=np.sin(u*32*np.pi)*np.sin(v*30*np.pi)
        relief=over*.092+fine*.017
        shade=.23*over-.082*valley
    elif surface=='metal':
        hammered=np.sin((u*18+v*9+details*.93)*np.pi)*np.sin((v*9+pale*.41)*np.pi)
        relief=hammered*.040+fine*.030-valley*.18
        shade=hammered*.12+fine*.14-valley*.31
    elif surface in ('stone','cleavage'):
        chips=np.maximum(.34-pale,0)*(.73+.27*fine)
        relief=.045*details+.046*fine-chips*.22-valley*.14
        shade=.24*(pale-.5)+.21*(fine-.5)-.56*chips-.27*valley
    elif surface=='timber':
        line=np.sin((v*54+details*.55+pale*.77)*2*np.pi)
        cracks=np.maximum(.19-np.abs(np.sin((v*12+pale*.12)*np.pi)),0)
        relief=details*.036+line*.027-cracks*.086
        shade=line*.09+.19*(pale-.5)-cracks*.59
    elif surface=='textile':
        weave=np.sin(u*54*2*np.pi)*np.sin(v*59*2*np.pi)
        relief=weave*.011+details*.014
        shade=.061*weave+.16*(pale-.5)
    else:
        relief=fine*.005
        shade=(pale-.5)*.057
    dy,dx=np.gradient(relief.astype(np.float32))
    for condition in ('new','aged'):
        aged=condition=='aged'
        strength=1 if aged else .63
        stem=OUT/lod/f'{name}-{condition}'
        albedo,normal,orm=(np.asarray(Image.open(f'{stem}-{ch}.png'),dtype=np.float32)/255 for ch in ('albedo','normal','orm'))
        wear=edge*(.42+.58*details)*strength
        albedo*=np.clip(1+shade*strength+(.29 if surface=='metal' else .13)*wear,.46,1.29)[...,None]
        normal=normal*2-1
        normal[:,:,0]-=dx*size*.064*strength
        normal[:,:,1]+=dy*size*.064*strength
        normal/=np.maximum(.01,np.linalg.norm(normal,axis=2,keepdims=True))
        orm[:,:,0]-=valley*.24*strength
        orm[:,:,1]+=valley*.15*strength-wear*.073
        if surface=='metal':
            orm[:,:,2]*=.82+.15*wear
        for channel,arr in (('albedo',albedo),('normal',(normal+1)*.5),('orm',orm)):
            Image.fromarray(np.uint8(np.clip(arr*255,0,255).round())).save(f'{stem}-{channel}.png',compress_level=4)

if __name__=='__main__':
    design=json.loads((HERE/'design.json').read_text())['items']
    accent={'iron','bronze','sand','limestone','oak','mortar','glass','canvas','rope','redcloth','paleoak',
            'ebony','cave','crystal','water','fruit','fish','ceramic','bread','roast','freshfood','hide'}
    names=sorted(accent|{item['skin'] for item in design.values()})
    jobs=[(name,lod,size) for name in names for lod,size in (('high',1024),('low',256))]
    with ProcessPoolExecutor(max_workers=5) as pool:
        list(pool.map(bake,jobs))
