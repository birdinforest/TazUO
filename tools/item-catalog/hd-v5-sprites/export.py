"""Cut transparent review boards, fit each master once, and bake preview material maps."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import argparse
import json

import cv2
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'art/item/hd-v5-sprites-v1'
V5=OUT.with_name('1f1c-1f4d-orthographic-v5')
SCALE=4


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write_json(path,value):
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
    temp.replace(path)


def mask_trim(im):
    return im.getchannel('A').point(lambda value:255 if value>=28 else 0).getbbox()


def source_shape(path):
    im=Image.open(path).convert('RGBA')
    bbox=im.getchannel('A').getbbox()
    crop=im.crop(bbox)
    return im.size,bbox,(crop.size,sha256(crop.tobytes()).hexdigest())


def partitions(alpha,cols,rows):
    h,w=alpha.shape
    occupancy=alpha>=44

    def cuts(count,size,axis):
        activity=occupancy.sum(axis=axis)
        points=[0]
        for i in range(1,count):
            target=round(i*size/count)
            radius=max(6,round(size/count*.13))
            cut=min(range(target-radius,target+radius+1),key=lambda j:(activity[j],abs(j-target)))
            points.append(cut)
        return points+[size]
    return cuts(cols,w,0),cuts(rows,h,1)


def cut_board(path,ids):
    with Image.open(path) as src:
        board=src.convert('RGBA')
    alpha=np.array(board.getchannel('A'))
    if not (alpha<10).any() or (alpha<10).mean()<.13:
        raise ValueError(f'{path.name} lacks enough transparent canvas for a clean board')
    cols={1:1,4:2,6:3}[len(ids)]
    rows=len(ids)//cols
    xs,ys=partitions(alpha,cols,rows)
    for i,g in enumerate(ids):
        cell=[xs[i%cols],ys[i//cols],xs[i%cols+1],ys[i//cols+1]]
        source=board.crop(cell)
        bbox=mask_trim(source)
        if bbox is None:
            raise ValueError(f'{path.name} has no prop in the {g} cell')
        fitted=source.crop(bbox)
        occupied=np.asarray(fitted.getchannel('A'))>=128
        rgb=np.asarray(fitted)[...,:3][occupied]
        colors=len(np.unique(rgb,axis=0))
        edge=min(bbox[0],bbox[1],source.width-bbox[2],source.height-bbox[3])
        yield g,fitted,{'boardPx':list(board.size),'cellPx':cell,'masterCropPx':[
            cell[0]+bbox[0],cell[1]+bbox[1],cell[0]+bbox[2],cell[1]+bbox[3]],
            'nativeSizePx':list(fitted.size),'colors':colors,'cellMarginPx':edge}


def downscale(master,canvas_size,bbox):
    x0,y0,x1,y1=[value*SCALE for value in bbox]
    factor=min((x1-x0)/master.width,(y1-y0)/master.height)
    size=(max(1,round(master.width*factor)),max(1,round(master.height*factor)))
    content=master.convert('RGBa').resize(size,Image.Resampling.LANCZOS).convert('RGBA')
    result=Image.new('RGBA',(canvas_size[0]*SCALE,canvas_size[1]*SCALE))
    result.paste(content,(x0+(x1-x0-size[0])//2,y0+(y1-y0-size[1])//2))
    rgba=np.array(result)
    visible=rgba[...,3]>=128
    rgba[...,3]=np.where(visible,255,0)
    rgba[~visible]=0
    return rgba


def plausible_maps(rgba,form):
    """Generate aligned, provisional small-scale relief and material proposals."""
    mask=rgba[...,3]>0
    y,x=np.indices(mask.shape,dtype=np.float32)
    hsv=cv2.cvtColor(rgba[...,:3],cv2.COLOR_RGB2HSV)
    hue,saturation,light=[hsv[...,i] for i in range(3)]
    limb=cv2.distanceTransform(mask.astype(np.uint8),cv2.DIST_L2,5)
    bevel=np.minimum(limb/3.2,1)
    height=.43*bevel
    rough=np.full(mask.shape,.81,dtype=np.float32)
    contrast=np.zeros(mask.shape,dtype=np.float32)
    fine=np.sin(x*1.53+y*.37)*np.cos(y*1.65-x*.22)
    if form=='bedroll':
        fibers=np.sin(x*1.35+.28*np.sin(y*.13))*np.cos(y*1.42)
        height+=.046*fibers
        rough[:]=.89
    elif form=='scroll':
        band=(saturation>88)&((hue>34)|(light<151))
        caps=(light<119)&(hue<31)&(saturation>60)
        rough[caps]=.72
        rough[band]=.88
        height+=.029*fine+.058*band
        contrast=.105*cv2.GaussianBlur(band.astype(np.float32),(0,0),1.0)
    elif form=='brazier':
        warm=(hue<42)&(saturation>130)
        dark=light<116
        rough[dark]=.88
        rough[~dark&~warm]=.61
        rough[warm]=.93
        height+=np.where(dark,.078*fine,.030*fine)
        contrast=.09*dark
    elif form=='sign':
        height+=.044*np.sin(y*1.44+.38*np.sin(x*.11))
        rough[:]=.79
    elif form=='tools':
        feather=(light>159)&(saturation<78)
        metal=(hue<42)&(saturation>107)&(light>149)
        rough[feather]=.94
        rough[metal]=.57
        height+=.034*fine
    elif form=='bonework':
        pock=np.maximum(0,fine-.33)**2
        height-=.12*pock
        rough-=.051*np.clip(limb/5.0,0,1)
        contrast=.11*pock
    else:
        height+=.048*fine
        rough[:]=.82
    height=cv2.GaussianBlur(height*mask,(0,0),.51)
    dy,dx=np.gradient(height)
    normal=np.stack((-dx*1.45,dy*1.45,np.ones_like(dx)),axis=-1)
    normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    normal=np.uint8(np.round(np.clip(normal*.5+.5,0,1)*255))
    normal[~mask]=(128,128,255)
    rough=np.uint8(np.round(np.clip(rough,0,1)*255))
    rough[~mask]=255
    ao=np.uint8(np.round(np.clip(1-.12*(1-bevel)-contrast,0,1)*255))
    ao[~mask]=255
    return {'normal':normal,'roughness':rough,'ao':ao,'faces':np.uint8(mask)*85}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--require-all',action='store_true')
    args=parser.parse_args()
    plan=json.loads((OUT/'board-plan.json').read_text())
    revision_file=OUT/'selected-revisions.json'
    revisions=json.loads(revision_file.read_text()) if revision_file.exists() else []
    design=json.loads((V5/'design.json').read_text())['items']
    refs=json.loads((V5/'references.json').read_text())
    sprites=OUT/'sprites'
    masters=OUT/'masters'
    for d in (sprites,masters):
        d.mkdir(exist_ok=True)
    shapes={}
    shape_to_ids=defaultdict(list)
    for g,item in design.items():
        path=V5/'source'/f'{g}.png'
        if digest(path)!=refs[g]['referencePng']['sha256']:
            raise AssertionError(f'Original changed for {g}')
        size,bbox,key=source_shape(path)
        shapes[g]=(size,bbox,key)
        shape_to_ids[key].append(g)
    allocated={}
    projects={}
    absent=[]
    for name,ids in plan.items():
        image=OUT/'boards'/f'{name}.png'
        if not image.exists():
            absent.append(name)
            continue
        for g,im,evidence in cut_board(image,ids):
            path=masters/f'{g}.png'
            im.save(path)
            shape=shapes[g][2]
            if shape in allocated:
                raise ValueError(f'{g} duplicates an already allocated cell')
            allocated[shape]=(g,path)
            projects[g]={'board':image.relative_to(OUT).as_posix(),
                         'boardSha256':digest(image),'nativeMaster':path.relative_to(OUT).as_posix(),
                         **evidence}
    for revision in revisions:
        image=OUT/'boards'/revision['board']
        directory=OUT/'revision-masters'
        directory.mkdir(exist_ok=True)
        for g,im,evidence in cut_board(image,revision['graphics']):
            path=directory/f'{g}.png'
            im.save(path)
            if g in revision['selected']:
                allocated[shapes[g][2]]=(g,path)
                projects[g]={'board':image.relative_to(OUT).as_posix(),
                             'boardSha256':digest(image),'nativeMaster':path.relative_to(OUT).as_posix(),
                             'priorMaster':f'masters/{g}.png',**evidence}
    result={}
    for g,item in design.items():
        size,bbox,shape=shapes[g]
        if shape not in allocated:
            continue
        ref,path=allocated[shape]
        master=Image.open(path).convert('RGBA')
        rgba=downscale(master,size,bbox)
        output=sprites/g
        output.mkdir(exist_ok=True)
        paths={}
        for suffix,data in {'albedo':rgba,**plausible_maps(rgba,item['form'])}.items():
            file=output/f'{g}-{suffix}.png'
            Image.fromarray(data).save(file)
            with Image.open(file) as readback:
                if readback.size!=(size[0]*4,size[1]*4):
                    raise AssertionError(file)
                readback.verify()
            paths[suffix]={'file':file.relative_to(OUT).as_posix(),'sha256':digest(file)}
        visible=rgba[...,3]!=0
        assert np.any(visible),g
        ys,xs=np.nonzero(visible)
        delta=abs((master.width/master.height)/((bbox[2]-bbox[0])/(bbox[3]-bbox[1]))-1)
        quality=[]
        evidence=projects[ref]
        if delta>.18:
            quality.append('母稿比例与原图偏差超过 18%')
        if evidence['cellMarginPx']<5:
            quality.append('母稿切格靠近边缘')
        if evidence['colors']<2000:
            quality.append('需要看图检查母稿细节密度')
        art=refs[g]['originalArt']
        result[g]={'graphic':g,'name':item['name'],'family':item['form'],'masterGraphic':ref,
                   'original':f'../{V5.name}/source/{g}.png','sourceSizePx':list(size),'sourceAlphaBBoxPx':list(bbox),
                   'sourceSha256':refs[g]['referencePng']['sha256'],
                   'sourceArt':{key:art[key] for key in ('file','indexFile','index','offset')},
                   'worldAnchorPx':art['worldAnchorPx'],'anchor4xPx':[x*4 for x in art['worldAnchorPx']],
                   'drawOffsetPx':[22-size[0]//2,44-size[1]],
                   'size4xPx':[size[0]*4,size[1]*4],
                   'alphaBBox4xPx':[int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)],
                   'masterAspectDeltaPercent':round(delta*100,2),'nativeMaster':evidence['nativeMaster'],
                   'channels':paths,'reviewStatus':'待审核','automatedNotes':quality}
        write_json(output/'meta.json',{**result[g],'masterCrop':evidence})
    data={'catalog':'V5 preview revision','scopeGraphics':len(design),'reviewCandidates':len(result),
          'uniqueSourceShapes':len(shape_to_ids),'masterCount':len(allocated),'missingBoards':absent,
          'bakeNotes':'Normal, roughness, AO and single-face maps are aligned review proposals; surface interpretation still requires visual review.',
          'channelFiles':sum(len(r['channels']) for r in result.values()),'masters':projects,'items':result}
    write_json(OUT/'manifest.json',data)
    (OUT/'gallery-data.js').write_text('window.hdItems='+json.dumps(data,ensure_ascii=True,separators=(',',':'))+';\n')
    print(f"{len(result)} of {len(design)} Graphics; {len(allocated)} native masters; {data['channelFiles']} channels")
    if args.require_all and (absent or len(result)!=len(design)):
        raise SystemExit(f'Incomplete board coverage: {absent}')

if __name__=='__main__':
    main()
