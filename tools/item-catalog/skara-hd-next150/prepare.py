"""Select the next 150 ordinary Graphics and build per-Graphic ImageGen references."""
import csv
from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'skara-hd-first50'))
from publish import ART, ROOT, export

OUT=ART/'skara-hd-next150-v1'
SOURCE_GROUPS=[ART/'0024-0055-orthographic-v2',ART/'0056-00eb-orthographic-v2']


def selection():
    rows=[]
    with (ART/'pending.csv').open(encoding='utf-8-sig',newline='') as f:
        ordinary=(r for r in csv.DictReader(f) if r['key'].startswith('item:') and r.get('catalogKind','item')=='item')
        for r in ordinary:
            if r['key']=='item:0031':
                rows=[next(ordinary) for _ in range(150)]
                break
    catalog={}
    keys={r['key'] for r in rows}
    with (ART/'items.json').open(encoding='utf-8') as f:
        for line in f:
            r=json.loads(line)
            if r['key'] in keys:
                catalog[r['key']]=r
    assert len(rows)==len(catalog)==150
    return [catalog[r['key']] for r in rows]


def main():
    for d in ('source','reference-boards','boards','masters','review'):
        (OUT/d).mkdir(parents=True,exist_ok=True)
    items=selection()
    plan={}
    prompts={}
    for r in items:
        g=r['graphic']
        candidates=[p/'source'/f'{g}.png' for p in SOURCE_GROUPS]
        source=next(p for p in candidates if p.exists())
        data=source.read_bytes()
        path=OUT/'source'/f'{g}.png'
        if not path.exists() or path.read_bytes()!=data:
            path.write_bytes(data)
        with Image.open(path) as i:
            assert list(i.size)==r['originalArt']['sizePx'],g
            box=i.convert('RGBA').getchannel('A').getbbox()
            assert (list(box) if box else None)==r['originalArt']['bboxPx'],g
        r['referenceSha256']=export.digest(path)
    visible=[r for r in items if r['originalArt']['bboxPx']]
    for start in range(0,len(visible),8):
        group=visible[start:start+8]
        cols=4 if len(group)==8 else 3
        rows=2
        assert len(group)==cols*rows
        name=f'board-{start//8+1:02}'
        plan[name]={'columns':cols,'rows':rows,'graphics':[r['graphic'] for r in group]}
        layout=Image.new('RGBA',(cols*320,960))
        directions=[]
        for n,r in enumerate(group):
            g=r['graphic']; box=r['originalArt']['bboxPx']
            with Image.open(OUT/'source'/f'{g}.png') as i:
                im=i.convert('RGBA').crop(box)
            factor=min(248/im.width,386/im.height)
            dim=(round(im.width*factor),round(im.height*factor))
            layout.alpha_composite(im.resize(dim,Image.Resampling.NEAREST),
                (n%cols*320+(320-dim[0])//2,n//cols*480+(480-dim[1])//2))
            a=np.asarray(im)[...,3]>0
            bands=np.linspace(.10,.90,5)
            columns=np.minimum((bands*im.width).astype(int),im.width-1)
            top=[]; bottom=[]
            for col in columns:
                y=np.flatnonzero(a[:,col])
                top.append(int(round(y[0]*100/im.height)) if len(y) else '-')
                bottom.append(int(round((y[-1]+1)*100/im.height)) if len(y) else '-')
            directions.append(f'Cell {n+1}, row {n//cols+1}, column {n%cols+1}: {r["name"] or "architectural element"}. '
                              f'Overall width/height {im.width/im.height:.2f}. Left-to-right outer top landmarks {top}, bottom landmarks {bottom} (percent of visible height).')
        layout.save(OUT/'reference-boards'/f'{name}.png')
        prompts[name]=(f'Paint {len(group)} new distinct medieval architectural sprites as ONE transparent PNG artwork board. '
          f'Exactly {cols} equally wide columns and 2 equally tall rows, one object centered in each cell described, in row-major order. '
          'Use the attached layout sheet only to identify each object category, handedness, where structural junctions and openings are, and projected proportions. '
          'Render fresh original stonework, wood grain, wear, ornamental details, and lighting; never use or upscale any source RGB pixels. '
          'Match the orthographic projection indicated by each shape, with vertical world uprights and original screen slopes of the upper and lower edges. '
          'Corners retain both wings with their valley, arches retain negative space, and windows, slits and open doorways have entirely transparent apertures. '
          'Very narrow posts must stay very narrow. Preserve each asset’s tall Y silhouette. Never add foundations, floor planes, outlines, text, borders, shadows, labels, haze or props. '
          'Use genuine alpha zero around each piece, generous empty gutters. The board must look like a single cohesive hand-painted game asset set with matched stone and timber lighting.\n'
          +'\n'.join(directions))
    for file,value in [('selection.json',items),('board-plan.json',plan),('prompts.json',prompts)]:
        export.write_json(OUT/file,value)
    print(items[0]['graphic'], items[-1]['graphic'],len(items),'visible',len(visible),'boards',len(plan))


if __name__=='__main__':
    main()
