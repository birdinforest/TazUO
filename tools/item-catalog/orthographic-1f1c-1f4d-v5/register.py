"""Validate and register the complete Three.js batch as review candidates."""
from collections import Counter
from pathlib import Path
from struct import unpack_from
import csv
import fcntl
import json
import sys

from PIL import Image

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[2]/'art/item'
VERSION='1f1c-1f4d-orthographic-v5'
PACKAGE=OUT/VERSION
sys.path.insert(0,str(HERE.parent))
from glb import checksum, describe, read_glb
from model_registry import json_out, queue, read_registry, register


def png_view(data, descriptor):
    offset=descriptor.get('byteOffset',0)
    assert descriptor['buffer']==0 and data[offset:offset+8]==b'\x89PNG\r\n\x1a\n'
    assert offset+descriptor['byteLength']<=len(data)
    return unpack_from('>II',data,offset+16)


def inspect(graphic, item, variant, source_geometry):
    path=PACKAGE/variant['file']
    doc,data=read_glb(path,binary=True)
    bounds=describe(doc)
    lod=variant['lod']
    structural=item['geometry'][lod]
    size=1024 if lod=='high' else 256
    lo,hi=structural['bounds']
    assert bounds['boundsM']=={'min':lo,'max':hi},path
    assert bounds['vertices']==structural['triangles']*3,path
    assert not doc.get('animations'),path
    assert len(doc['buffers'])==1 and 'uri' not in doc['buffers'][0],path
    assert doc['accessors']==source_geometry[0]['accessors'],path
    assert data.startswith(source_geometry[1]),path
    found=0
    for image in doc['images']:
        assert image.get('mimeType')=='image/png' and 'uri' not in image,path
        view=doc['bufferViews'][image['bufferView']]
        assert png_view(data,view)==(size,size),path
    for material in doc['materials']:
        extras=material.get('extras',{})
        if extras.get('atlas'):
            assert extras['condition']==variant['condition'] and extras['hueChannel']=='baseColor',path
            pbr=material['pbrMetallicRoughness']
            slots=(pbr['baseColorTexture']['index'],material['normalTexture']['index'],
                   pbr['metallicRoughnessTexture']['index'])
            assert len(set(slots))==3 and all(0<=slot<len(doc['textures']) for slot in slots),path
            assert tuple(doc['images'][doc['textures'][slot]['source']]['name'].rsplit('-',1)[-1]
                         for slot in slots)==('albedo','normal','orm'),path
            assert material['occlusionTexture']['index']==slots[2],path
            found+=1
    assert found and len(doc['images'])==variant['embeddedImages'], path
    node=next(node for node in doc['nodes'] if node.get('extras',{}).get('graphic')==graphic)
    assert node['extras']['lod']==lod and node['extras']['condition']==variant['condition'],path
    assert node['extras']['pivotM']==[0,0,0]
    assert len(set(node['extras']['fitScale']))==1,path
    form=node['extras']['form']
    required={
      'scroll':{'parchment','spindleWood'},'bonework':{'bone'},
      'bedroll':{'bedcloth','hem','stitch'},'sign':{'letteredWood','timber'},
      'pedestal':{'stoneFoot','skin','rimstone'},
      'brazier':{'burntIron','coal','ashCoal','emberVein','emberHot'},
      'tools':{'hideBag','bagInterior','bagTrim','spindleWood','feather'},
    }
    assert required[form]<={m['name'] for m in doc['materials']},path
    return path


def check_render(g, kind, file, image_qa):
    with Image.open(PACKAGE/file) as card:
        card.verify()
    for evidence in image_qa['evidence']:
        assert evidence['count'] and not evidence['borderContact'], (g,kind,evidence)
    return max(abs(edge) for evidence in image_qa['evidence'] for edge in evidence['edgeResidualPx'])


def prepare():
    design=json.loads((PACKAGE/'design.json').read_text())['items']
    refs=json.loads((PACKAGE/'references.json').read_text())
    packed=json.loads((PACKAGE/'packed.json').read_text())
    assembly=json.loads((PACKAGE/'assembly.json').read_text())
    browser=json.loads((PACKAGE/'browser-qa.json').read_text())
    assert browser['loadedRealGlb'] and browser['conditions'] and browser['hueDownload']
    concept=json.loads((PACKAGE/'concept-provenance.json').read_text())
    assert checksum(PACKAGE/concept['concept'])==concept['sha256']
    assert (PACKAGE/'form-studies.svg').is_file()
    assert len(design)==73 and design.keys()==refs.keys()==packed.keys()
    latest={g for g in design if 0x1F1C<=int(g,16)<=0x1F4D}
    assert len(latest)==43
    assert all(design[g].get('revisionGroup')=='earlierBoneProps' for g in set(design)-latest)
    assert sum(1 for _ in (PACKAGE/'models').glob('*.glb'))==4*len(design)
    assert sum(1 for _ in (PACKAGE/'geometry').glob('*.glb'))==2*len(design)
    geometry_counts=Counter()
    records={}
    max_lod=0
    residuals=[]
    silhouettes=[]
    for g,item in packed.items():
        new=json.loads((PACKAGE/'finished-qa'/f'{g}.json').read_text())
        bare=json.loads((PACKAGE/'bare-qa'/f'{g}.json').read_text())
        assert new['hue']['preservesNormalAndORM'] and new['hue']['scopes']
        assert len(new['evidence'])==2 and len(bare['evidence'])==1
        assert new['frame']==bare['frame'],g
        links={'comparison':f'comparisons/{g}.png','bare':f'bare/{g}.png','fourViews':f'views/{g}.png'}
        residual=check_render(g,'finished',links['comparison'],new)
        check_render(g,'bare',links['bare'],bare)
        row=bare['evidence'][0]
        assert 0<=row['maskIoU']<=1 and 0<=row['v4MaskIoU']<=1
        assert 'silhouetteCheck' in design[g]
        silhouettes.append((g,row['v4MaskIoU'],row['maskIoU']))
        with Image.open(PACKAGE/links['fourViews']) as view:
            assert view.size==(290,456),g
            view.verify()
        assert design[g]['heightZ']==(refs[g]['tiledata'] or {}).get('heightZ',0)
        assert item['geometry']['lodEdgeDeviationM']<=.0201,g
        assert item['geometry']['high']['triangles']>item['geometry']['low']['triangles'],g
        max_lod=max(max_lod,item['geometry']['lodEdgeDeviationM'])
        expected={(lod,state) for lod in ('high','low') for state in ('aged','new')}
        assert {(part['lod'],part['condition']) for part in item['variants']}==expected
        assert len(item['variants'])==4
        for lod in ('high','low'):
            geo=read_glb(PACKAGE/'geometry'/f'{g}-{lod}.glb',binary=True)
            for variant in item['variants']:
                if variant['lod']==lod:inspect(g,item,variant,geo)
            geometry_counts[lod]+=1
        source=refs[g]['referencePng']
        assert checksum(PACKAGE/source['file'])==source['sha256'],g
        residuals.append((residual,g))
        records[g]={**item,**links,'oldModel':(refs[g]['oldCandidate'] or {}).get('path'),
                    'hue':new['hue'],'comparisonFrame':new['frame'],
                    'bareProjection':bare['evidence'],'finishedProjection':new['evidence']}
    checks={'graphics':len(records),'geometry':dict(geometry_counts),'glbs':4*len(records),
            'pngCases':{'source':len(records),'comparison':len(records),'bare':len(records),'fourViews':len(records)},
            'lodMaxEdgeDeviationMm':round(max_lod*1000,3),
            'distinctLodGeometry':len(records),'texturePx':{'high':1024,'low':256},
            'transparencyMissing':0,'borderContacts':0,'hueNormalAndOrmStable':len(records),
            'maxProjectionEdgeDeltaPx':round(max(residuals)[0],2),
            'projectionEdgeDeltaAbove12Px':sum(value>12 for value,g in residuals),
            'largestProjectionDeltas':sorted(residuals,reverse=True)[:20],
            'assembly':{'scenarios':len(assembly),'record':'assembly.json'},'browser':browser,
            'concept':concept,
            'silhouette':{
                'meanV4IoU':round(sum(b for g,b,a in silhouettes)/len(silhouettes),5),
                'meanV5IoU':round(sum(a for g,b,a in silhouettes)/len(silhouettes),5),
                'meaningfullyImproved':sum(a-b>.006 for g,b,a in silhouettes),
                'withinMargin':sum(abs(a-b)<=.006 for g,b,a in silhouettes),
                'meaningfullyWorse':sum(a-b<-.006 for g,b,a in silhouettes),
                'smallestChanges':sorted(([g,b,a] for g,b,a in silhouettes),key=lambda row:row[2]-row[1])[:12],
                'method':'Alpha IoU from the common-camera, full-resolution comparison of V4 and V5 against source.',
             },
            'manualReview':json.loads((PACKAGE/'visual-review.json').read_text()),'items':records}
    return refs,design,checks


def record(refs,design,checks):
    with (OUT/'.catalog.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        registry=read_registry(OUT)
        keys={'item:'+g for g in checks['items']}
        earlier={key:rows for key,rows in registry['items'].items() if key not in keys}
        previous={}
        for g in checks['items']:
            rows=registry['items'].get('item:'+g,[])
            before=[row for row in rows if row['source'].get('assetVersion')!=VERSION]
            assert len(before)==12,(g,'expected twelve earlier candidates')
            assert all(base in before for base in refs[g]['oldByCondition'].values()),g
            previous[g]=list(before)
        assets={}
        for g,item in checks['items'].items():
            entry={k:item[k] for k in ('comparison','bare','fourViews','oldModel','geometry','hue')}
            entry.update(source=refs[g],design=design[g],variants=[])
            for part in item['variants']:
                source={'graphic':g,'assetVersion':VERSION,
                        'file':(PACKAGE/part['file']).relative_to(HERE.parents[2]).as_posix(),
                        'lod':part['lod'],'condition':part['condition'],
                        'generator':HERE.relative_to(HERE.parents[2]).as_posix()}
                target=register(OUT,registry,'item:'+g,PACKAGE/part['file'],source,'threejs')
                entry['variants'].append({**part,'registeredPath':target['path'],'sha256':target['sha256']})
            assert len(registry['items']['item:'+g])==16
            assert registry['items']['item:'+g][:12]==previous[g]
            assets[g]=entry
        assert all(registry['items'][key]==value for key,value in earlier.items())
        json_out(PACKAGE/'manifest.json',{'schemaVersion':1,'assetVersion':VERSION,
                 'firstGraphic':next(iter(assets)),'lastGraphic':next(reversed(assets)),
                 'assemblyCheck':'assembly.json','formStudies':'form-studies.svg','concept':'concept-board.png','items':assets})
        json_out(OUT/'models.json',registry)
        queues=queue(OUT,registry)
        manifest=json.loads((OUT/'manifest.json').read_text())
        manifest['queues']=queues
        manifest['counts'].update(verifying=len(registry['items']),pending=sum(q['pending'] for q in queues.values()),
                                  modelFiles=sum(map(len,registry['items'].values())))
        json_out(OUT/'manifest.json',manifest)
        with (OUT/'pending.csv').open(encoding='utf-8-sig',newline='') as file:
            state={row['key']:(row['status'],int(row['modelCount'])) for row in csv.DictReader(file) if row['key'] in keys}
        assert state==dict.fromkeys(keys,('verifying',16))
        checks['registration']={'graphics':len(keys),'variants':4*len(keys),'priorKeysPreserved':len(earlier),'priorVariantsOnRevisedKeysPreserved':12*len(keys)}
        json_out(PACKAGE/'verification.json',checks)
        print(f'{len(keys)} items and {4*len(keys)} models registered as verifying')


if __name__=='__main__':
    refs,design,checks=prepare()
    record(refs,design,checks)
