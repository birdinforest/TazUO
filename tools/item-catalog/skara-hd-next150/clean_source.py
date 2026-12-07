"""Prepare the clean SkaraHD rebuild from local UO original art and catalog metadata."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import hashlib
import json

import numpy as np
from PIL import Image

from detail_projection import outline_axes

ROOT=Path(__file__).resolve().parents[3]
ART=ROOT/'art/item'
OUT=ART/'skara-hd-clean-rebuild-v1'
GAME=ROOT.parent/'UO-Memento/Client/Data Files'
V5=ART/'hd-v5-sprites-v1'/'manifest.json'
SPEC=spec_from_file_location('extract_uo',ROOT/'tools/house-3d/extract-map-building.py')
extract=module_from_spec(SPEC)
SPEC.loader.exec_module(extract)

FEATURES={
    'wooden wall':'Draw the boards, panel joins and braces in their own face. Preserve visible frame thickness and board directions.',
    'wooden post':'Keep the original slender upright and the indicated plan of its end cap; preserve the support end.',
    'stone wall':'Build separate irregular stones wherever visible; vary chips, shoulders and block facets. Preserve course count, the footprint and all joining levels. Keep the surface treatment plain where no decoration is visible.',
    'brick wall':'Read the scale and count of visible brick courses. Stagger joints within that count. Match surface finish, with brick boundaries legible beneath modest edge weathering.',
    'window':'Keep the original aperture shape and frame depth. Follow the original face with the sill, ornament and surrounding courses.',
    'stone arch':'Keep the stone span, opening, shaft and springing point. Shape the individual voussoirs in the plane of the original arch.',
    'brick arch':'Keep the original span opening, shaft and spring point, with separately shaped voussoirs and correct mortar direction.',
    'log wall':'Show individual round logs with grain along their shafts, joins along the correct projected axes and separately treated end grain.',
    'log post':'Draw a round timber upright with vertical grain and the original top end ellipse; keep its footprint and cap height.',
    'battlement':'Respect the original stepped or sloped coping silhouette and independently project the masonry courses from the wall-foot axes.',
    'bone':'Preserve the shaft direction and bulky joint ends, build a rounded anatomical shaft with small pits and mineral variation.',
    'skeleton':'Use separately shaped skull, rib, limb and joint volumes in the source pose. Retain visible chain, attachment and stance indicated by the reference.',
    'bone pile':'Preserve the footprint and arrangement of visible skull, ribs, long bones and fragments. Show three-dimensional volumes and ground contacts.',
    'scroll':'Keep the individual rolled ends, wood rods and binding in the original direction. Preserve the distinct orientations and binding colors seen in the tiles.',
    'bedroll':'Draw cloth from the resting corners, with hem, seams and folds in the floor plane. Keep texture smaller than folded structure.',
    'sign':'Keep a single solid signboard and place lettering on the plane indicated by the sign face and frame.',
    'pedestal':'Preserve the independent base, shaft and capital proportions and their actual projections.',
    'brazier':'Preserve the mouth plane and supporting vessel. Confine charcoal and glow to the bowl.',
    'bowyer tools':'Draw an arrow-filled leather bag with visible fletching, parallel shafts seated in it, straps and a readable opening.',
    'cave':'Keep the position and size of the dark recess, the floor plane and the debris suggested by the source. Shape the wall with continuous irregular stone facets.',
}


def write_json(path,data):
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')


def main():
    for name in ('source','reference-boards','boards','sprites','review'):
        (OUT/name).mkdir(parents=True,exist_ok=True)
    ids=[f'{n:04X}' for n in range(200)]+list(json.loads(V5.read_text())['items'])
    assert len(set(ids))==273
    selected=set(ids)
    with (ART/'items.json').open(encoding='utf-8') as file:
        table={}
        for line in file:
            item=json.loads(line)
            if item['graphic'] in selected:
                table[item['graphic']]=item
    items={}
    with (GAME/'artidx.mul').open('rb') as idx,(GAME/'art.mul').open('rb') as art:
        for g in ids:
            source=extract.image_for(idx,art,int(g,16),0,b'',False).convert('RGBA')
            box=source.getchannel('A').getbbox()
            source.save(OUT/'source'/f'{g}.png')
            item=table[g]
            assert list(source.size)==item['originalArt']['sizePx'],g
            assert list(box)==item['originalArt']['bboxPx'],g
            rgba=np.asarray(source.resize((4*source.width,4*source.height),Image.Resampling.NEAREST))
            name=item.get('name') or 'non-spatial catalogue marker'
            if g=='0001':
                name='non-spatial no-draw catalogue marker'
            measure=g<'0100' and name in FEATURES and name not in {'cave','log post','wooden post'}
            axes=outline_axes(rgba) if measure else []
            mask=np.asarray(source)[...,3]>127
            xs=np.linspace(box[0],box[2]-1,5).astype(int)
            vertical=[[int(y[0]),int(y[-1])] if (y:=np.flatnonzero(mask[:,x])).size else None
                      for x in xs]
            items[g]={'name':name,'graphic':g,'size':list(source.size),'bbox':list(box),
                      'anchor':[22-source.width//2,44-source.height],
                      'originalArt':item['originalArt'],'tiledata':item['tiledata'],
                      'source':f'source/{g}.png','sha256':hashlib.sha256((OUT/'source'/f'{g}.png').read_bytes()).hexdigest(),
                      'referenceAxes':axes,'verticalSamples':vertical,
                      'design':FEATURES.get(name,'Use the source to preserve the exact pose, articulated parts and material cues.')}
    batches=[[f'{n:04X}' for n in range(0,10)]]
    rest=ids[10:200]
    batches.extend(rest[n:n+10] for n in range(0,len(rest),10))
    props=ids[200:]
    batches.extend(props[n:n+9] for n in range(0,len(props),9))
    board_plan={}
    prompts={}
    for number,group in enumerate(batches,1):
        board=f'board-{number:02}'
        cols=5 if len(group)==10 else 3 if len(group)>1 else 1
        rows=(len(group)+cols-1)//cols
        tile_w,tile_h=240,352 if number<=20 else 240
        canvas=Image.new('RGBA',(cols*tile_w,rows*tile_h))
        lines=[]
        for i,g in enumerate(group):
            item=items[g]
            with Image.open(OUT/item['source']) as source:
                crop=source.crop(item['bbox'])
                factor=min((tile_w-55)/crop.width,(tile_h-67)/crop.height)
                shape=tuple(max(1,round(v*factor)) for v in crop.size)
                crop=crop.resize(shape,Image.Resampling.NEAREST)
            x=i%cols*tile_w+(tile_w-shape[0])//2
            y=i//cols*tile_h+(tile_h-shape[1])//2
            canvas.alpha_composite(crop,(x,y))
            axes=[round(np.degrees(np.arctan(a['slope']))) for a in item['referenceAxes']]
            lines.append(f'Row {1+i//cols}, column {1+i%cols}, Graphic {g}: {item["name"]}. '
                         f'Visible source {item["bbox"][2]-item["bbox"][0]} by {item["bbox"][3]-item["bbox"][1]} pixels; wall-foot axes if available {axes}. '
                         +item['design'])
        canvas.save(OUT/'reference-boards'/f'{board}.png')
        board_plan[board]={'graphics':group,'cols':cols,'rows':rows}
        prompts[board]=(
            f'Use case: stylized-concept. Paint {len(group)} new medieval HD game sprites in a wide transparent production contact sheet. '
            f'Exact {cols} columns by {rows} rows, each centered in the cell of the reference board with wide transparent gutters. '
            'The attached sheet contains only small original source references for object identity, physical construction, silhouette proportions, orientation, attachments and lighting cues. '
            'Create new original painted stone, wood, pale bone, cloth, metal and paper treatment using the surfaces in each cell. '
            'Follow each matched face with its courses, rails and other details. Distinguish the large readable forms from tiny surface details. '
            'Keep proportions, empty apertures and orientation; keep every individual part separate from neighboring cells. '
            'Isolated objects on genuine alpha transparency, no baseline, cast shadow, frame, neighboring props, grid marks or cell labels. '
            'Do not upscale, paste or reproduce pixel color patterns from the reference. Use new color, material and lighting decisions.\n'
            +'\n'.join(lines))
    write_json(OUT/'items.json',items)
    write_json(OUT/'board-plan.json',board_plan)
    write_json(OUT/'prompts.json',prompts)
    print(len(items),'source sprites',len(board_plan),'reference boards')


if __name__=='__main__':
    main()
