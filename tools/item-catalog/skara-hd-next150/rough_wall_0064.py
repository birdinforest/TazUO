"""Export and register the rough-hewn Three.js wall with versioned PBR."""
import argparse
from functools import lru_cache
from importlib.util import module_from_spec, spec_from_file_location
import fcntl
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import cv2
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ART = ROOT/'art/item'
VERSION = '0064-rough-masonry-v1'
PACKAGE = ART/VERSION
OLD = ART/'0056-00eb-orthographic-v2'
sys.path.insert(0,str(HERE.parent))
from glb import checksum, describe, read_glb, write_glb
from model_registry import json_out, queue, read_registry, register

spec = spec_from_file_location('masonry_pack',HERE.parent/'orthographic-0056-00eb/pack.py')
pack = module_from_spec(spec)
spec.loader.exec_module(pack)


@lru_cache(maxsize=4)
def images(lod,source,condition):
    assert source=='rough-ashlar'
    size = 1024 if lod=='high' else 256
    aged = condition=='aged'
    rng = np.random.default_rng(64017)
    rgb,old_normal,orm = [np.asarray(Image.open(OLD/'textures'/lod/f'ashlar-{condition}-{c}.png')).astype('f')
                          for c in ('albedo','normal','orm')]
    # A stone occupies one fourth of the atlas width. Match sample density
    # inside each band so surface grain reads as pits, rather than striations.
    height = np.zeros((size,size),'f')
    for cells,amplitude in [(19,1.2),(48,.48),(123,.20),(256,.067)]:
        texture = rng.normal(0,1,(cells,cells*4)).astype('f')
        height += amplitude*cv2.resize(texture,(size,size),interpolation=cv2.INTER_CUBIC)
    cavity = np.clip(-height-.32,0,1.8)
    protrusion = np.clip(height,0,1.8)
    rgb = .38*rgb+.62*np.array([144,143,129] if aged else [158,155,139])
    rgb += protrusion[...,None]*[24,22,17]-cavity[...,None]*[29,27,24]
    norm = old_normal/127.5-1
    dy,dx = np.gradient(height)
    norm[...,:2] *= .40
    norm[...,0] -= dx*(1.05*size/1024)
    norm[...,1] += dy*(3.25*size/1024)
    norm /= np.linalg.norm(norm,axis=-1,keepdims=True)
    orm[...,0] -= cavity*19
    orm[...,1] = np.maximum(orm[...,1],(211 if aged else 198)+cavity*9)
    result = {}
    for name,data in [('albedo',rgb),('normal',(norm*.5+.5)*255),('orm',orm)]:
        b = io.BytesIO()
        Image.fromarray(np.uint8(np.clip(np.rint(data),0,255))).save(b,format='PNG')
        result[name]=b.getvalue()
    return result


def picture(lod,source,condition,channel):
    return images(lod,source,condition)[channel]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--register',action='store_true')
    args=parser.parse_args()
    (PACKAGE/'models').mkdir(parents=True,exist_ok=True)
    records=[]
    with TemporaryDirectory() as scratch:
        subprocess.run(['node',str(HERE/'rough_wall_0064.mjs'),scratch],check=True)
        for lod in ('high','low'):
            doc,raw=read_glb(Path(scratch)/f'0064-{lod}.glb',binary=True)
            for condition in ('new','aged'):
                path=PACKAGE/'models'/f'0064-rough-masonry-{lod}-{condition}.glb'
                result,payload=pack.stamp(doc,raw,lod,condition,image_for=picture,normal_strength=.92 if condition=='aged' else .77)
                write_glb(path,result,payload)
                baked=read_glb(path)
                info=describe(baked)
                assert info['boundsM']=={'min':[.4065,0.,-.58],'max':[.7535,.89,.58]}, info
                assert len(baked['images'])==3 and all('bufferView' in img for img in baked['images'])
                stone=next(m for m in baked['materials'] if m['name']=='Rough-hewn stone')
                assert stone['extras']['hueChannel']=='baseColor'
                assert stone['normalTexture'] and stone['occlusionTexture']
                records.append({'file':path.relative_to(PACKAGE).as_posix(),'lod':lod,'condition':condition,
                                'sha256':checksum(path),'texturePx':1024 if lod=='high' else 256,**info})
    if args.register:
        with (ART/'.catalog.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            registry=read_registry(ART)
            for item in records:
                provenance={'graphic':'0064','assetVersion':VERSION,'lod':item['lod'],
                            'condition':item['condition'],'generator':HERE.relative_to(ROOT).as_posix()}
                registered=next((entry for entry in registry['items']['item:0064']
                                 if entry['source'].get('assetVersion')==VERSION
                                 and entry['source'].get('lod')==item['lod']
                                 and entry['source'].get('condition')==item['condition']),None)
                if registered is None:
                    registered=register(ART,registry,'item:0064',PACKAGE/item['file'],provenance,'threejs')
                else:
                    target=ART/registered['path']
                    assert checksum(target)==registered['sha256']
                    tmp=target.with_suffix('.tmp')
                    shutil.copy2(PACKAGE/item['file'],tmp)
                    tmp.replace(target)
                    registered.update(describe(read_glb(target)),sha256=item['sha256'],bytes=target.stat().st_size)
                item['registeredPath']=registered['path']
            json_out(ART/'models.json',registry)
            totals=queue(ART,registry)
            manifest=json.loads((ART/'manifest.json').read_text())
            manifest['counts']['modelFiles']=sum(map(len,registry['items'].values()))
            manifest['queues']=totals
            json_out(ART/'manifest.json',manifest)
    json_out(PACKAGE/'manifest.json',{'graphic':'0064','version':VERSION,'source':(OLD/'models').relative_to(ROOT).as_posix(),
                                    'registered':args.register,'variants':records})
    print([(v['lod'],v['condition'],v['vertices']) for v in records])


if __name__=='__main__':
    main()
