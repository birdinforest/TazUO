"""Revise the first batch in versioned Graphic subfolders, with an explicit projection gate."""
import argparse
from statistics import mean

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

import projection
from publish import BATCH, DEST, MARKERS, ROOT, WINDOW_APERTURES, export, hole_count
from publish import open_ankh_seam, open_windows, queue, read, select, textures, verify

VERSION='projection-v2'
OUT=BATCH.with_name('skara-hd-first50-'+VERSION)


def image(path):
    with Image.open(path) as f:
        return f.convert('RGBA')


def silhouette(img):
    return np.asarray(img)[...,3]>=128


def candidates():
    baseline=read(BATCH/'manifest.json')['items']
    assert [row['graphic'] for row in select()]==list(baseline)
    result={}
    for g,record in baseline.items():
        original=image(ROOT/record['original'])
        old=image(ROOT/record['channels']['albedo']['file'])
        if g in MARKERS:
            result[g]=(record,original,old,np.asarray(old),{'status':'not-applicable','reason':'diagnostic marker'})
            continue
        source=image(ROOT/record['master'])
        master=open_ankh_seam(open_windows(source,g),g)
        if record['mirroredForHandedness']:
            master=ImageOps.mirror(master)
        reference=silhouette(original.resize(old.size,Image.Resampling.NEAREST))
        old_stats=projection.evaluate(reference,silhouette(old),g)
        rgba,new=projection.fit(master,reference,g)
        if g in WINDOW_APERTURES:
            new['windowApertures']=hole_count(rgba[...,3]>=128)
            new['passed']&=new['windowApertures']>=len(WINDOW_APERTURES[g])-1
        result[g]=(record,original,old,rgba,{'status':'passed' if new['passed'] else 'redo','v1':old_stats,'v2':new})
    return result


def assemble(data):
    root=OUT/'review'
    root.mkdir(parents=True,exist_ok=True)
    font=ImageFont.load_default(size=14)
    ids=list(data)
    pages=[]
    for start in range(0,len(ids),10):
        group=ids[start:start+10]
        sheet=Image.new('RGBA',(1160,1050),'#eee8db')
        d=ImageDraw.Draw(sheet)
        panelw=116
        for n,g in enumerate(group):
            record,original,old,rgba,stats=data[g]
            x=(n%3)*386;y=(n//3)*258
            values=stats.get('v2',{})
            delta=values.get('heightDeltaPx')
            label=f'0x{g}  {record["name"] or "diagnostic"}'+(f'  Y {delta:+.2f}px' if delta is not None else '')
            d.text((x+12,y+9),label,fill='#2b251d',font=font)
            factor=min(108/original.width,178/original.height,4)
            size=tuple(max(1,round(value*factor)) for value in original.size)
            final=Image.fromarray(rgba)
            for col,(name,im) in enumerate((('UO',original),('V1',old),('V2',final))):
                left=x+10+col*panelw
                d.rectangle((left-2,y+27,left+panelw-5,y+224),fill='#ddd6c7')
                if values:
                    top=values['originalBox4x'][1]/4*factor
                    bottom=values['originalBox4x'][3]/4*factor
                    for guide in (top,bottom):
                        d.line((left+2,y+34+guide,left+panelw-8,y+34+guide),fill='#ad9c85')
                normal=im.resize(size,Image.Resampling.NEAREST if name=='UO' else Image.Resampling.LANCZOS)
                sheet.alpha_composite(normal,(left+(panelw-normal.width)//2,y+34))
                d.text((left+4,y+229),name,fill='#312820',font=font)
        used=((len(group)+2)//3)*258
        file=root/f'{group[0]}-{group[-1]}.png'
        sheet.crop((0,0,1160,used)).convert('RGB').save(file)
        pages.append(file.relative_to(OUT).as_posix())
    return pages


def publish(data,promoted):
    assets={}
    for g,(record,_,_,rgba,stats) in data.items():
        if stats['status']=='redo':
            continue
        if g in WINDOW_APERTURES:
            assert hole_count(rgba[...,3]>=128)>=len(WINDOW_APERTURES[g])-1,g
        folder=DEST/g if promoted else DEST/g/VERSION
        if folder.exists() and not (folder/'meta.json').is_file():
            raise ValueError(f'Unexpected existing directory {folder}')
        if (folder/'meta.json').is_file():
            assert read(folder/'meta.json')['batch']==OUT.name,folder
        folder.mkdir(parents=True,exist_ok=True)
        channels,normals=textures(rgba,g,record['material'])
        files={}
        for channel,pixels in channels.items():
            target=folder/f'{g}-{channel}.png'
            tmp=target.with_suffix('.tmp')
            Image.fromarray(pixels).save(tmp,format='PNG')
            tmp.replace(target)
            files[channel]={'file':target.relative_to(ROOT).as_posix(),'sha256':export.digest(target)}
        meta={**record,'batch':OUT.name,'channels':files,'faceNormals':normals,
              'version':VERSION,'previousCandidate':record['metaPath'],
              'projectionCheckPath':(OUT/'projection-check.json').relative_to(ROOT).as_posix(),
              'alphaBBoxPx':list(Image.fromarray(rgba[...,3]).getbbox()),
              'referenceMaskIoU':stats.get('v2',{}).get('maskIoU'),
              'enclosedOpeningCount':hole_count(rgba[...,3]>=128),'projectionCheck':stats}
        meta['metaPath']=(folder/'meta.json').relative_to(ROOT).as_posix()
        verify(meta)
        export.write_json(folder/'meta.json',meta)
        assets[g]=meta
    queue(assets)
    return assets


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--publish',action='store_true')
    args=parser.parse_args(argv)
    data=candidates()
    pages=assemble(data)
    audit={g:row[4] for g,row in data.items()}
    failures=[g for g,a in audit.items() if a['status']=='redo']
    comparable=[a for a in audit.values() if 'v2' in a]
    summaries={}
    for version in ('v1','v2'):
        valid=[a[version] for a in comparable]
        d=[abs(a['heightDeltaPx']) for a in valid]
        edges=[e for a in valid for e in a['edges']]
        summaries[version]={'meanAbsoluteHeightDeltaPx':round(mean(d),4),'maxAbsoluteHeightDeltaPx':max(d),
                            'meanAbsoluteEdgeAngleDeltaDeg':round(mean(e['deltaDeg'] for e in edges),4),
                            'edges':len(edges),'edgesPassing':sum(e['passed'] for e in edges)}
    report={'batch':OUT.name,'count':len(data),'compared':len(comparable),'redoRequired':failures,
            'projectionSummary':summaries,'reviewPages':pages,'checks':audit}
    export.write_json(OUT/'projection-check.json',report)
    print('Gate:',len(data),'candidates;',len(failures),'need revision',failures)
    if args.publish:
        if failures:
            raise SystemExit('Projection gate blocked publication')
        manifest=OUT/'manifest.json'
        promoted=manifest.exists() and read(manifest).get('layout')=='promoted'
        assets=publish(data,promoted)
        export.write_json(OUT/'manifest.json',{'batch':OUT.name,'count':len(assets),'pngs':len(assets)*5,
              'reviewPages':pages,'items':assets,'layout':'promoted' if promoted else 'version-subfolder'})
        print('Published and verified:',len(assets),len(assets)*5)


if __name__=='__main__':
    main()
