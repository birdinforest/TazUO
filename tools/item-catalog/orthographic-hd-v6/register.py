"""Verify the exported V6 GLBs and preserve every earlier candidate."""
from collections import Counter
from pathlib import Path
from statistics import mean
from struct import unpack_from
import csv
import fcntl
import json
import sys

from PIL import Image

from prepare import ART, OUT, VERSION, write

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE.parent))
from glb import checksum, describe, read_glb
from model_registry import json_out, queue, read_registry, register

STATES=('aged','new')
LODS=('high','low')
PNG=b'\x89PNG\r\n\x1a\n'


def read(path):
    return json.loads((OUT/path).read_text())


def mesh_data(doc, data):
    for mesh in doc['meshes']:
        for primitive in mesh['primitives']:
            assert 'indices' not in primitive
            for name,number in sorted(primitive['attributes'].items()):
                accessor=doc['accessors'][number]
                view=doc['bufferViews'][accessor['bufferView']]
                size={'VEC2':8,'VEC3':12}[accessor['type']]
                assert accessor['componentType']==5126 and view.get('byteStride',size)==size
                offset=view.get('byteOffset',0)+accessor.get('byteOffset',0)
                yield name,accessor['count'],data[offset:offset+accessor['count']*size]


def check_glb(path, graphic, variant, structure, geo, raw):
    doc,data=read_glb(path,binary=True)
    meta=next(node['extras'] for node in doc['nodes'] if node.get('extras',{}).get('graphic')==graphic)
    assert meta['assetVersion']==VERSION and meta['pivotM']==[0,0,0],path
    assert meta['lod']==variant['lod'] and meta['condition']==variant['condition'],path
    assert len(set(meta['fitScale']))==1,path
    model=describe(doc)
    assert model['boundsM']==dict(zip(('min','max'),structure['bounds'])),path
    assert model['vertices']==structure['triangles']*3,path
    assert len(doc['buffers'])==1 and 'uri' not in doc['buffers'][0],path
    assert list(mesh_data(doc,data))==list(mesh_data(geo,raw)),path
    assert 'GLTFExporter' in doc['asset']['generator'],path
    assert not doc.get('animations'),path
    for image in doc['images']:
        assert image['mimeType']=='image/png' and 'uri' not in image,path
        view=doc['bufferViews'][image['bufferView']]
        offset=view.get('byteOffset',0)
        assert view['buffer']==0 and offset+view['byteLength']<=len(data),path
        assert data[offset:offset+8]==PNG,path
        size=variant['texturePx']
        assert unpack_from('>II',data,offset+16)==(size,size),path
    dyeable=0
    has_hd_atlas=False
    for material in doc['materials']:
        extras=material['extras']
        assert extras['condition']==variant['condition'],path
        if extras['hueChannel']=='baseColor':
            dyeable+=1
        has_hd_atlas|=extras['atlas'].startswith('hd-')
        pbr=material['pbrMetallicRoughness']
        slots=(pbr['baseColorTexture']['index'],material['normalTexture']['index'],
               pbr['metallicRoughnessTexture']['index'])
        assert len(set(slots))==3,path
        assert all(0<=slot<len(doc['textures']) for slot in slots),path
        assert material['occlusionTexture']['index']==slots[2],path
    assert dyeable and has_hd_atlas,path
    variant.update(embeddedImages=len(doc['images']),triangles=structure['triangles'])


def inspect():
    design=read('design.json')['items']
    refs=read('references.json')
    packed={g:{'variants':read(f'exported/{g}.json'),'geometry':read(f'structural/{g}.json')} for g in design}
    assembly=read('assembly.json')
    browser=read('browser-qa.json')
    look=read('visual-review.json')
    assert browser['loadedRealGlb'] and browser['loadedUoHue'] and browser['hueDownload']
    assert len(design)==73 and design.keys()==refs.keys()==packed.keys()
    assert len(list((OUT/'models').glob('*.glb')))==4*len(design)
    assert len(list((OUT/'geometry').glob('*.glb')))==2*len(design)
    joins=[join for group in assembly.values() for join in group['joins']]
    assert len(joins)==4 and max(abs(j['signedBoundsGapMm']) for j in joins)<=2
    assert max(j['maxFabricEdgeHeightDeltaMm'] for j in joins)<=2
    geometric=Counter()
    records={}
    scores=[]
    for g, item in packed.items():
        ref=refs[g]
        assert set(item['variants'][i]['lod'] for i in range(4))==set(LODS),g
        assert {(v['lod'],v['condition']) for v in item['variants']}=={(l,s) for l in LODS for s in STATES},g
        assert item['geometry']['high']['triangles']>item['geometry']['low']['triangles'],g
        assert item['geometry']['lodEdgeDeviationM']<=.0201,g
        for key in ('referencePng','hdReference'):
            path=OUT/ref[key]['file']
            assert checksum(path)==ref[key]['sha256'],g
        assert checksum(OUT/ref['hdReference']['master'])==ref['hdReference']['masterSha256'],g
        with Image.open(OUT/ref['hdReference']['file']) as hd:
            assert tuple(hd.size)==tuple(n*4 for n in ref['originalArt']['sizePx']),g
            hd.verify()
        assert ref['hdReference']['hdAnchorPx']==[x*4 for x in ref['originalArt']['worldAnchorPx']],g
        assert design[g]['heightZ']==ref['tiledata']['heightZ'],g
        for lod in LODS:
            geo,raw=read_glb(OUT/'geometry'/f'{g}-{lod}.glb',binary=True)
            for v in item['variants']:
                if v['lod']==lod:
                    check_glb(OUT/v['file'],g,v,item['geometry'][lod],geo,raw)
            geometric[lod]+=1

        finished=read(f'finished-qa/{g}.json')
        bare=read(f'bare-qa/{g}.json')
        assert finished['hue']['scopes'] and finished['hue']['preservesNormalAndORM'],g
        assert finished['frame']==bare['frame'] and len(finished['evidence'])==2 and len(bare['evidence'])==1,g
        for result in (finished,bare):
            for sample in result['evidence']:
                for version in ('v5','v6'):
                    assert sample[version]['count']>0 and not sample[version]['borderContact'],(g,version,sample)
        paths={'comparison':f'comparisons/{g}.png','bare':f'bare/{g}.png','fourViews':f'views/{g}.png'}
        for path in paths.values():
            with Image.open(OUT/path) as png:
                png.verify()
        row=bare['evidence'][0]
        scores.append({'graphic':g,'v5':row['v5']['iou'],'v6':row['v6']['iou']})
        records[g]={**item,**paths,'hue':finished['hue'],'frame':finished['frame'],'bareProjection':bare['evidence'],
                    'finishedProjection':finished['evidence'],'original':ref['referencePng'],'hd':ref['hdReference'],
                    'v5':ref['oldByCondition']}
    measures=[{'reference':label,'v5Mean':round(mean(s['v5'][i] for s in scores),5),
               'v6Mean':round(mean(s['v6'][i] for s in scores),5),
               'improved':sum(s['v6'][i]-s['v5'][i]>.01 for s in scores),
               'withinOnePoint':sum(abs(s['v6'][i]-s['v5'][i])<=.01 for s in scores),
               'lower':sum(s['v5'][i]-s['v6'][i]>.01 for s in scores)}
              for i,label in enumerate(('UO original','HD'))]
    return {'assetVersion':VERSION,'graphics':len(records),'glbs':4*len(records),'geometry':dict(geometric),
            'texturePx':{'high':1024,'low':256},'hueNormalAndORMStable':len(records),
            'maxLodEdgeDifferenceMm':round(1000*max(row['geometry']['lodEdgeDeviationM'] for row in records.values()),3),
            'projection':{'method':'Same camera alpha IoU of high LOD V5 and V6 clay models',
                          'summary':measures,'perGraphic':scores},
            'assembly':assembly,'browser':browser,'visualReview':look,'items':records}


def commit(checks):
    with (ART/'.catalog.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        registry=read_registry(ART)
        assets={}
        previous_count=0
        for g,entry in checks['items'].items():
            key='item:'+g
            before=list(registry['items'][key])
            previous=[v for v in before if v['source'].get('assetVersion')!=VERSION]
            assert all(ref in previous for ref in entry['v5'].values()),g
            previous_count+=len(previous)
            variants=[]
            for v in entry['variants']:
                source=OUT/v['file']
                details={'graphic':g,'assetVersion':VERSION,'file':source.relative_to(ROOT).as_posix(),
                         'hdSource':(OUT/entry['hd']['file']).relative_to(ROOT).as_posix(),
                         'lod':v['lod'],'condition':v['condition'],'generator':HERE.relative_to(ROOT).as_posix()}
                target=register(ART,registry,key,source,details,'threejs')
                assert target['source']['assetVersion']==VERSION,g
                variants.append({**v,'registeredPath':target['path'],'sha256':target['sha256']})
            assert all(v in registry['items'][key] for v in previous),g
            assets[g]={**entry,'variants':variants,'status':'verifying'}
        index=json.loads((ART/'manifest.json').read_text())
        json_out(ART/'models.json',registry)
        index['queues']=queue(ART,registry)
        index['counts'].update(verifying=len(registry['items']),pending=sum(v['pending'] for v in index['queues'].values()),
                               modelFiles=sum(len(v) for v in registry['items'].values()))
        json_out(ART/'manifest.json',index)
        with (ART/'pending.csv').open(encoding='utf-8-sig',newline='') as handle:
            pending={r['key']:r for r in csv.DictReader(handle)}
        for g,asset in assets.items():
            row=pending[f'item:{g}']
            assert row['status']=='verifying' and int(row['modelCount'])==len(registry['items'][f'item:{g}']),g
            assert all(checksum(ART/v['registeredPath'])==v['sha256'] for v in asset['variants']),g
        checks['registration']={'graphics':len(assets),'variants':4*len(assets),'earlierCandidatesPreserved':previous_count}
        del checks['items']
        json_out(OUT/'manifest.json',{'schemaVersion':1,'assetVersion':VERSION,'firstGraphic':min(assets),
                     'lastGraphic':max(assets),'items':assets})
        json_out(OUT/'verification.json',checks)
        print(f'{len(assets)} Graphics and {4*len(assets)} GLBs registered as verifying')


if __name__=='__main__':
    commit(inspect())
