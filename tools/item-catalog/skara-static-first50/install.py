"""Export ImageGen art cells to versioned, per-Graphic SkaraHD candidate folders."""
from collections import Counter
from pathlib import Path
import argparse
import json
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from source import ROOT, WORK, sha, write_json

SKARA=ROOT/'src/ClassicUO.Client/Data/WorldMaterials/SkaraHD'
COLORS={'albedo':'RGBA','normal':'RGB','roughness':'L','faces':'L','ao':'L'}
CORNER={'0006','0010','0014','001A','0024','0028','002D'}
UP_RIGHT={'0008','000B','000D','000F','0011','0015','0019','001B','001F','0020','0023','0026','002A','002E'}
SPECIAL={'0000':'unused-debug-graphic','0001':'no-draw-marker'}


def boundaries(mask, count, axis):
    projection=mask.sum(axis=axis)
    size=len(projection)
    step=size/count
    return [0]+[
        min(range(round(i*step-step*.135),round(i*step+step*.135)+1),
            key=lambda x:(projection[x],abs(x-i*step)))
        for i in range(1,count)
    ]+[size]


def read_board(name,graphics):
    file=WORK/'boards'/f'{name}.png'
    board=Image.open(file).convert('RGBA')
    alpha=np.asarray(board)[...,3]
    if (alpha<8).mean()<.125:
        raise ValueError(f'{name} has no clear transparent separation')
    cols=3 if len(graphics)>4 else len(graphics)
    rows=(len(graphics)+cols-1)//cols
    xs,ys=boundaries(alpha>50,cols,0),boundaries(alpha>50,rows,1)
    digest=sha(file)
    for i,g in enumerate(graphics):
        x,y=i%cols,i//cols
        cell=[xs[x],ys[y],xs[x+1],ys[y+1]]
        sprite=board.crop(cell)
        mask=sprite.getchannel('A').point(lambda value:255 if value>=128 else 0)
        bbox=mask.getbbox()
        if not bbox:
            raise ValueError(f'{name} {g} has no isolated subject')
        # Retain the generated shape. Remove only tiny isolated flecks in the working mask
        # used for the crop bounds, so residual alpha cannot pull the scale away from the item.
        _,labels,stats,_=cv2.connectedComponentsWithStats(np.uint8(np.asarray(mask)>0),connectivity=8)
        if len(stats)>2:
            area=stats[:,cv2.CC_STAT_AREA]
            kept=[n for n in range(1,len(stats)) if area[n]>=max(5,max(area[1:])*.001)]
            bbox=Image.fromarray(np.uint8(np.isin(labels,kept))).getbbox() or bbox
        crop=sprite.crop(bbox)
        colors=np.asarray(crop)
        margin=min(bbox[0],bbox[1],sprite.width-bbox[2],sprite.height-bbox[3])
        yield g,crop,{'board':str(file.relative_to(WORK)),'boardSha256':digest,'boardSizePx':list(board.size),
                      'cellPx':cell,'cropPx':[cell[0]+bbox[0],cell[1]+bbox[1],cell[0]+bbox[2],cell[1]+bbox[3]],
                      'masterSizePx':list(crop.size),'cellMarginPx':margin,
                      'opaqueColorCount':len(np.unique(colors[colors[...,3]>200,:3],axis=0))}


def export_albedo(master, art):
    w,h=art['sizePx']
    result=Image.new('RGBA',(w*4,h*4))
    if master is None:
        return np.array(result)
    left,top,right,bottom=[x*4 for x in art['bboxPx']]
    ratio=min((right-left)/master.width,(bottom-top)/master.height)
    size=round(ratio*master.width),round(ratio*master.height)
    resized=master.convert('RGBa').resize(size,Image.Resampling.LANCZOS).convert('RGBA')
    result.paste(resized,(left+(right-left-size[0])//2,top+(bottom-top-size[1])//2))
    rgba=np.array(result)
    opaque=rgba[...,3]>=128
    rgba[...,3]=np.where(opaque,255,0)
    rgba[~opaque]=0
    return rgba


def surface_maps(albedo, graphic, materials):
    opaque=albedo[...,3]>0
    h,w=opaque.shape
    faces=np.uint8(opaque)*85
    face_normals=[[1,0,0] if graphic in UP_RIGHT else [0,1,0]]
    if graphic in CORNER and opaque.any():
        xx=np.indices((h,w))[1]
        xs=np.flatnonzero(opaque.any(axis=0))
        faces=np.uint8(opaque)*np.uint8(np.where(xx<(xs[0]+xs[-1]+1)/2,85,170))
        face_normals=[[0,1,0],[1,0,0]]
    if graphic in SPECIAL:
        face_normals=[]
    rgb=albedo[...,:3].astype(np.float32)/255
    gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
    samples=gray[opaque]
    gray[~opaque]=np.median(samples) if samples.size else .5
    # Separate broad baked light from short-scale seams and pitting.
    edge=cv2.distanceTransform(np.uint8(opaque),cv2.DIST_L2,5)
    micro=cv2.GaussianBlur(gray,(0,0),.65)-cv2.GaussianBlur(gray,(0,0),2.4 if materials=='wood' else 3.4)
    seams=np.clip(-micro*1.85,0,.36)
    relief=.20*np.minimum(edge/2.8,1)+.72*micro
    dy,dx=np.gradient(relief)
    normal=np.stack((-dx*1.9,dy*1.9,np.ones_like(gray)),axis=-1)
    normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    normal=np.uint8((normal*.5+.5)*255+.5)
    normal[~opaque]=(128,128,255)
    roughness=np.uint8(np.clip((.78 if materials=='wood' else .88)+seams*.16,.1,1)*255+.5)
    roughness[~opaque]=255
    ao=np.uint8(np.clip(.987-seams*.41-.055*np.maximum(0,1-edge/3),0,1)*255+.5)
    ao[~opaque]=255
    return {'albedo':albedo,'normal':normal,'roughness':roughness,'ao':ao,'faces':faces},face_normals


def check_images(folder,graphic,maps,size):
    hashes={}
    for name,mode in COLORS.items():
        path=folder/f'{graphic}-{name}.png'
        with Image.open(path) as image:
            assert image.mode==mode and image.size==tuple(size),path
            assert np.array_equal(np.array(image),maps[name]),path
        hashes[name]={'file':path.name,'sha256':sha(path),'mode':mode}
    alpha=maps['albedo'][...,3]
    clear=alpha==0
    assert set(np.unique(alpha))<={0,255} and not maps['albedo'][clear,:3].any(),graphic
    assert np.all(maps['normal'][clear]==[128,128,255]),graphic
    assert np.all(maps['roughness'][clear]==255) and np.all(maps['ao'][clear]==255),graphic
    assert np.array_equal(maps['faces']==0,clear),graphic
    return hashes


def atomic_png(path,matrix):
    temp=path.with_suffix('.tmp')
    Image.fromarray(matrix).save(temp,format='PNG')
    os.replace(temp,path)


def fit_notes(crop,source,evidence):
    bounds=source.getbbox()
    native=(bounds[2]-bounds[0])/(bounds[3]-bounds[1])
    delta=abs((crop.width/crop.height)/native-1)
    notes=[]
    if delta>.18:
        notes.append('母稿长宽比偏离原物超过 18%')
    if evidence['cellMarginPx']<8:
        notes.append('画板切格边缘空间过小，需复核邻格或裁边')
    if evidence['opaqueColorCount']<1800:
        notes.append('母稿颜色数量低，需逐件看图')
    return round(delta*100,2),notes


def sheet(entries,theme,scale,page):
    col_w=222
    row_h=184 if scale==4 else 132
    bg,ink=('#242920','#f2e7ce') if theme=='dark' else ('#eee8db','#28271f')
    image=Image.new('RGB',(col_w*4,row_h*((len(entries)+3)//4)),bg)
    text=ImageDraw.Draw(image)
    font=ImageFont.load_default(size=13)
    for n,entry in enumerate(entries):
        g=entry['graphic']
        x,y=n%4*col_w,n//4*row_h
        text.text((x+7,y+5),f'{g}  {entry["name"]}'[:29],font=font,fill=ink)
        a=Image.open(WORK/'source'/f'{g}.png').convert('RGBA')
        b=Image.open(SKARA/g/entry['channels']['albedo']['file']).convert('RGBA')
        ratio=min((col_w/2-9)/a.width,(row_h-48)/a.height,4) if scale==4 else 1
        size=tuple(max(1,round(v*ratio)) for v in a.size)
        versions=[a.resize(size,Image.Resampling.NEAREST),b.convert('RGBa').resize(size,Image.Resampling.LANCZOS).convert('RGBA')]
        for i,im in enumerate(versions):
            px=x+(col_w//2)*i
            image.paste(im,(px+(col_w//2-im.width)//2,y+23+(row_h-46-im.height)//2),im)
            text.text((px+7,y+row_h-21),'UO' if i==0 else f'HD {scale}x',font=font,fill=ink)
    path=WORK/'review'/f'{theme}-{scale}x-{page:02}.png'
    image.save(path)
    return str(path.relative_to(WORK))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--require-all',action='store_true')
    args=parser.parse_args()
    selection=json.loads((WORK/'selection.json').read_text())
    plan=json.loads((WORK/'board-plan.json').read_text())
    descriptions=json.loads((WORK/'descriptions.json').read_text())
    active=SKARA/'manifest.json'
    active_manifest=sha(active)
    current={entry['graphic']:entry for entry in json.loads(active.read_text())['tiles'] if entry['kind']=='static'}
    crops={}
    missing=[]
    for name,graphics in plan.items():
        if not (WORK/'boards'/f'{name}.png').exists():
            missing.append(name)
            continue
        for g,crop,evidence in read_board(name,graphics):
            assert g not in crops,g
            crops[g]=crop,evidence
    records=[]
    for row in selection['items']:
        g=row['graphic']
        is_special=g in SPECIAL or not row['originalArt']['bboxPx']
        if not is_special and g not in crops:
            continue
        dst=SKARA/g
        manifest_path=dst/'manifest.json'
        if dst.exists():
            if not manifest_path.exists() or json.loads(manifest_path.read_text()).get('batch')!=WORK.name:
                raise FileExistsError(f'Existing folder belongs to another batch: {dst}')
        dst.mkdir(exist_ok=True)
        art=row['originalArt']
        art_ref=WORK/'source'/f'{g}.png'
        assert sha(art_ref)==row['referenceSha256']
        source=Image.open(art_ref).convert('RGBA')
        notes=[]
        evidence=None
        aspect_delta=None
        if is_special:
            crop=None
            family='utility'
            construction='保留占位或不绘制语义，输出透明五通道供核对。'
            status='non-rendering'
        else:
            crop,evidence=crops[g]
            aspect_delta,notes=fit_notes(crop,source,evidence)
            out=WORK/'masters'/f'{g}.png'
            crop.save(out)
            evidence.update(nativeFile=str(out.relative_to(WORK)),nativeSha256=sha(out))
            guide=descriptions[g]
            family=guide['material']
            construction=guide['description']
            status='pending-review'
        maps,normals=surface_maps(export_albedo(crop,art),g,family)
        for ch,data in maps.items():
            atomic_png(dst/f'{g}-{ch}.png',data)
        sw,sh=art['sizePx']
        size=[sw*4,sh*4]
        hashes=check_images(dst,g,maps,size)
        asset={
            'schemaVersion':1,'batch':WORK.name,'order':row['order'],'graphic':g,'graphicId':row['id'],
            'name':row['name'] or ('unused' if g=='0000' else f'unnamed static {g}'),
            'material':{'family':family,'catalog':row['material'],'basis':'object structure','construction':construction},
            'source':{'catalogKey':row['key'],'art':art,'rgbaSha256':row['referenceSha256'],
                      'rleSha256':row['sourceRleSha256']},
            'dimensions':{'originalPx':[sw,sh],'hdPx':size,'scale':4,'sourceBBoxPx':art['bboxPx'],
                          'hdBBoxPx':Image.fromarray(maps['albedo']).getbbox(),
                          'drawOffsetPx':[22-sw//2,44-sh],'worldAnchorPx':art['worldAnchorPx'],
                          'worldAnchor4xPx':[v*4 for v in art['worldAnchorPx']]},
            'uo':{'tiledata':row['tiledata'],'animation':row['animation'],'usage':row['usage']},
            'channels':hashes,'surface':{'faceNormals':normals,'normalEncoding':'RGB tangent-space',
                          'roughnessEncoding':'linear grayscale','aoEncoding':'linear grayscale',
                          'basisStatus':'offline candidate'},
            'generation':evidence,'visualReview':{'status':status,'aspectDeltaPercent':aspect_delta,'automatedNotes':notes},
            'runtime':{'active':False,'existingRootAlbedo':current.get(row['id'],{}).get('albedo'),
                       'purpose':SPECIAL.get(g)},
        }
        write_json(manifest_path,asset)
        records.append(asset)
    assert sha(active)==active_manifest,'Active runtime index changed during export'
    pages=[]
    for i in range(0,len(records),12):
        for theme in ('dark','light'):
            for scale in (4,1):
                pages.append(sheet(records[i:i+12],theme,scale,i//12+1))
    status=Counter(entry['visualReview']['status'] for entry in records)
    index={'batch':WORK.name,'scope':selection['scope'],'selected':len(selection['items']),
           'written':len(records),'status':dict(status),'pngsVerified':5*len(records),'rootManifestSha256':active_manifest,
           'missingBoards':missing,'reviewSheets':pages,
           'items':[{'graphic':r['graphic'],'name':r['name'],'status':r['visualReview']['status'],
                     'directory':str((SKARA/r['graphic']).relative_to(ROOT)),
                     'material':r['material']['family'],'automatedNotes':r['visualReview']['automatedNotes']} for r in records]}
    write_json(WORK/'batch.json',index)
    if args.require_all and (missing or len(records)!=len(selection['items'])):
        raise SystemExit(f'Selected {len(selection["items"])} items, only {len(records)} complete. Missing {missing}')
    print(f'{len(records)} item manifests, {index["pngsVerified"]} PNGs, {dict(status)}')


if __name__=='__main__':
    main()
