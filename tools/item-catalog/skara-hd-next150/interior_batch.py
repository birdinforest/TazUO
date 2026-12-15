"""Audit and revise the built SkaraHD image candidates without altering their alpha."""
import argparse
from collections import Counter
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw,ImageFont

from detail_projection import correct,status
from finish import ROOT, OUT, DEST, export, gallery, load, read, verify, queue, layers

ART=ROOT/'art/item'
CURRENT=[ART/'skara-hd-first50-projection-v2',OUT]
EXTRA=ART/'hd-v5-sprites-v1'
GAME=ROOT.parent/'UO-Memento/Client/Data Files'
VISUAL_CHECKS={
    '0024':'Stone courses across both sides of the corner.',
    '005D':'Masonry courses and the open lancet; compare trim and sill.',
    '0072':'Both wall axes and the shared corner; some coping silhouette differences remain.',
    '0073':'Both wall axes and continuous courses at the corner.',
    '0074':'Both wall axes; the curved coping silhouette needs separate review.',
    '0075':'Both wall axes; verify the coping has a different direction from the courses.',
    '0076':'Both wall axes; verify the coping has a different direction from the courses.',
    '009A':'Log gaps on the two wings, each terminating at the separate round corner post.',
    '00AC':'Cross braces follow the front plane rather than their former shallow angle.',
    '00B6':'Banner and its support bar on the left wing and trim across the corner; right side has insufficient line support.',
    '00C4':'Natural cave entrance, rock face and floor; no structural course line.',
    '00C5':'Same-height courses join at the corner; the top face is independent.',
    '1F23':'Roll axes at both ends and markings on the parchment plane.',
    '1F28':'Lettering and frame lie on the sign face.',
    '1F29':'Check the corresponding opposite-facing sign and lettering.',
}


def sources(extra=False):
    manifests=CURRENT+[EXTRA] if extra else CURRENT
    spec=spec_from_file_location('extract_map_art',ROOT/'tools/house-3d/extract-map-building.py')
    module=module_from_spec(spec)
    spec.loader.exec_module(module)
    with (GAME/'artidx.mul').open('rb') as idx,(GAME/'art.mul').open('rb') as art:
        for batch in manifests:
            manifest=read(batch/'manifest.json')
            for graphic,meta in manifest['items'].items():
                is_extra=batch==EXTRA
                ref_path=(batch if is_extra else ROOT)/meta['original']
                if ref_path.is_file():
                    source=load(ref_path)
                else:
                    source=module.image_for(idx,art,int(graphic,16),0,b'',False).convert('RGBA')
                    assert list(source.size)==meta['sourceArt']['sizePx'],graphic
                    assert list(source.getchannel('A').getbbox())==meta['sourceArt']['bboxPx'],graphic
                old_path=DEST/graphic/f'{graphic}-albedo.png' if is_extra else ROOT/meta['channels']['albedo']['file']
                with Image.open(old_path) as f:
                    current=np.asarray(f.convert('RGBA'))
                original=np.asarray(source.resize((current.shape[1],current.shape[0]),Image.Resampling.NEAREST))
                yield batch,manifest,graphic,meta,original,current


def figure(rows,path):
    width=1200
    out=Image.new('RGBA',(width,238*((len(rows)+2)//3)),'#eee8dc')
    d=ImageDraw.Draw(out)
    font=ImageFont.load_default(size=13)
    for i,(g,name,original,before,after,details) in enumerate(rows):
        x=i%3*400;y=i//3*238
        heading=f'{g}  {name}'
        d.text((x+10,y+9),heading,font=font,fill='#302b22')
        for j,(label,rgba) in enumerate([('UO',original),('Before',before),('After',after)]):
            mark=x+j*131
            im=Image.fromarray(rgba)
            factor=min(120/im.width,176/im.height)
            size=tuple(max(1,round(v*factor)) for v in im.size)
            origin=(mark+(131-size[0])//2,y+30)
            out.alpha_composite(im.resize(size,Image.Resampling.NEAREST if j==0 else Image.Resampling.LANCZOS),origin)
            report=details['after'] if j==2 else details['before']
            for face in report['faces']:
                datum=face.get('candidate' if j else 'reference')
                for coords in (datum or {}).get('basis',[]):
                    pairs=[(origin[0]+coords[k]*factor,origin[1]+coords[k+1]*factor) for k in (0,2)]
                    d.line(pairs,fill='#d7a445' if j==1 else '#42a18d',width=1)
            d.text((mark+7,y+214),label,fill='#302b22',font=font)
    out.convert('RGB').save(path)


def persist(record):
    batch,_,g,meta,original,current,new,details=record
    changed=not np.array_equal(current,new)
    if changed:
        if batch==EXTRA:
            maps={'albedo':new,**export.plausible_maps(new,meta['family'])}
        else:
            maps,unused=layers(new,{'graphic':g},{'edgePlan':'','edges':[]})
        maps.pop('faces',None)
        for name,pixels in maps.items():
            relative=meta['channels'][name]['file']
            path=(batch if batch==EXTRA else ROOT)/relative
            tmp=path.with_suffix('.tmp')
            Image.fromarray(pixels).save(tmp,format='PNG')
            tmp.replace(path)
            if batch==EXTRA:
                (DEST/g/f'{g}-{name}.png').write_bytes(path.read_bytes())
            meta['channels'][name]['sha256']=export.digest(path)
    meta['detailProjection']=details
    path=DEST/g/'meta.json'
    if batch!=EXTRA:
        verify(meta)
        export.write_json(path,meta)
    else:
        old=read(path)
        old['detailProjection']=details
        for name in meta['channels']:
            old['channels'][name]['sha256']=meta['channels'][name]['sha256']
        export.write_json(path,old)
        export.write_json(batch/'sprites'/g/'meta.json',meta)


def run(args):
    batches={}
    all_rows=[]
    samples=[]
    for batch,manifest,g,meta,original,current in sources(args.include_earlier):
        if batch not in batches:batches[batch]=manifest
        else:manifest=batches[batch];meta=manifest['items'][g]
        prior=meta.get('detailProjection',{})
        if (prior.get('method') in {'shared wall planes','wall-local raster with separately shaded planar coping'}
                and prior.get('status')=='pass'):
            all_rows.append((batch,manifest,g,meta,original,current,current,prior))
            continue
        if prior.get('authoredCourseAngleDeg') and prior.get('status')=='pass':
            new,details=current,prior
        else:
            new,details=correct(original,current,g,meta.get('name') or '')
        if not np.array_equal(current[...,3],new[...,3]):
            raise AssertionError(f'silhouette changed for {g}')
        classification=status(details['after'])
        details['status']=classification
        if g in VISUAL_CHECKS:
            details['visualReview']=VISUAL_CHECKS[g]
        all_rows.append((batch,manifest,g,meta,original,current,new,details))
        if not np.array_equal(current,new) or classification=='redo':
            samples.append((g,meta.get('name') or '',original,current,new,details))
    counts=Counter(r[-1]['status'] for r in all_rows)
    failed=[r[2] for r in all_rows if r[-1]['status']=='redo']
    modified=[r[2] for r in all_rows if not np.array_equal(r[5],r[6])]
    result={'counts':dict(counts),'changed':len(modified),'modifiedGraphics':modified,
            'redo':failed,'items':{r[2]:r[-1] for r in all_rows}}
    p=OUT/'detail-projection-check.json'
    export.write_json(p,result)
    if samples:
        for start in range(0,len(samples),12):
            page=OUT/'review'/f'detail-projection-{start//12+1:02}.png'
            figure(samples[start:start+12],page)
    print(dict(counts),'changed',result['changed'],'redo',failed,flush=True)
    if not args.publish:
        return
    if failed:
        raise SystemExit(f'Correct remaining detail projection issues first: {", ".join(failed)}')
    for row in all_rows:
        persist(row)
    for batch,manifest in batches.items():
        manifest['detailProjectionAudit']=p.relative_to(ROOT).as_posix()
        export.write_json(batch/'manifest.json',manifest)
        if batch==EXTRA:
            (batch/'gallery-data.js').write_text('window.hdItems='+__import__('json').dumps(manifest,ensure_ascii=True,separators=(',',':'))+';\n')
    queue({r[2]:r[3] for r in all_rows if r[0]!=EXTRA})
    gallery({g:({'name':meta['name']},new,meta['projectionCheck'],None,None)
             for batch,_,g,meta,_,_,new,_ in all_rows if batch==OUT})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--include-earlier',action='store_true')
    parser.add_argument('--publish',action='store_true')
    run(parser.parse_args())
