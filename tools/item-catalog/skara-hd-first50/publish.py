"""Cut, export, and verify the first SkaraHD candidate batch without activating it."""
import argparse
import csv
import fcntl
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
ART=ROOT/'art/item'
BATCH=ART/'skara-hd-first50-v1'
DEST=ROOT/'src/ClassicUO.Client/Data/WorldMaterials/SkaraHD'
sys.path.insert(0,str(HERE.parent))
from model_registry import HD_QUEUE_FIELDS
spec=spec_from_file_location('hd_board_export',HERE.parent/'hd-v5-sprites/export.py')
export=module_from_spec(spec)
spec.loader.exec_module(export)

CHANNELS={'albedo':'RGBA','normal':'RGB','roughness':'L','ao':'L','faces':'L'}
CORNERS={'0006','0010','0014','001A','0024','002D'}
AXIS_POSTS={'0009','0013','0017','001D','0027','0030'}
LEFT_SLOPE={'0008','000B','000D','000F','0011','0015','0019','001B','001F','0020','0023','0026','002E'}
MARKERS={'0000':'UNUSED','0001':'NO DRAW'}
WINDOW_APERTURES={
    '000E':[(117,418),[(30,145),(49,159),(49,182),(30,167)],[(54,163),(72,176),(72,199),(54,185)],
            [(30,174),(49,189),(49,215),(30,201)],[(54,193),(71,205),(71,231),(54,218)]],
    '000F':[(118,418),[(44,168),(62,154),(62,178),(44,191)],[(67,151),(86,136),(86,161),(67,175)],
            [(44,198),(62,184),(62,213),(44,228)],[(67,181),(86,168),(86,194),(67,209)]],
    '0022':[(143,423),[(43,220),(43,153),(45,140),(50,135),(56,137),(62,148),(65,163),(65,230),(58,231)]],
    '0023':[(136,439),[(42,247),(42,164),(44,152),(49,145),(55,142),(59,144),(60,225),(56,235)]],
}


def read(path):
    return json.loads(path.read_text())


def select():
    with (ART/'pending.csv').open(encoding='utf-8-sig',newline='') as handle:
        rows=[r['key'] for r in csv.DictReader(handle) if r['key'].startswith('item:')][:50]
    with (ART/'items.json').open(encoding='utf-8') as handle:
        items=[json.loads(line) for _,line in zip(range(50),handle,strict=False)]
    references=read(BATCH/'selection.json')['items']
    assert len(rows)==50 and rows==[r['key'] for r in items]==[r['key'] for r in references]
    for item,record in zip(items,references,strict=True):
        source=BATCH/'source'/f'{item["graphic"]}.png'
        assert item['originalArt']==record['originalArt']
        assert export.digest(source)==record['referenceSha256']
    return references


def marker(graphic):
    im=Image.new('RGBA',(480,400))
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((22,30,458,370),radius=38,fill='#231f24',outline='#caaa6e',width=12)
    if graphic=='0001':
        d.ellipse((194,63,286,155),outline='#d08a74',width=9)
        d.line((213,82,267,136),fill='#d08a74',width=9)
    else:
        d.polygon([(240,62),(293,149),(187,149)],outline='#e2ba76',width=9)
        d.line((240,89,240,121),fill='#e2ba76',width=7)
        d.ellipse((236,130,244,138),fill='#e2ba76')
    font=ImageFont.load_default(size=57)
    d.text((240,246),MARKERS[graphic],fill='#f0d5a1',font=font,anchor='mm')
    d.line((68,305,412,305),fill='#8d6b55',width=5)
    return im.crop(im.getchannel('A').getbbox())


def masters():
    plan=read(BATCH/'board-plan.json')
    for graphic in MARKERS:
        yield graphic,marker(graphic),{'method':'new vector-like diagnostic badge','label':MARKERS[graphic]}
    selected=read(BATCH/'chosen-revisions.json') if (BATCH/'chosen-revisions.json').exists() else {}
    if selected:
        plan.update(read(BATCH/'revision-plan.json'))
    for board,graphics in plan.items():
        image=BATCH/'boards'/f'{board}.png'
        if not image.exists():
            continue
        for graphic,master,details in export.cut_board(image,graphics):
            if (board.startswith('redo-') and selected.get(graphic)!=board) or (
                    not board.startswith('redo-') and graphic in selected):
                continue
            yield graphic,master,{**details,'method':'ImageGen transparent board', 'board':f'boards/{board}.png',
                                  'boardSha256':export.digest(image)}


def iou(a,b):
    return float(np.count_nonzero(a&b)/np.count_nonzero(a|b))


def open_windows(master,graphic):
    path=WINDOW_APERTURES.get(graphic)
    if path is None:
        return master
    size,*polygons=path
    alpha=master.getchannel('A')
    d=ImageDraw.Draw(alpha)
    for polygon in polygons:
        d.polygon([(round(x*master.width/size[0]),round(y*master.height/size[1])) for x,y in polygon],fill=0)
    result=master.copy()
    result.putalpha(alpha)
    return result


def open_ankh_seam(master,graphic):
    if graphic not in {'0002','0003','0004','0005'}:
        return master
    alpha=np.array(master.getchannel('A'))
    w=master.width
    h=master.height
    _,labels,regions,_=cv2.connectedComponentsWithStats(np.uint8(alpha<128),connectivity=4)
    enclosed=[i for i,(x,y,rw,rh,count) in enumerate(regions) if i and x>0 and y>0 and
              x+rw<w and y+rh<h and y<h*.55 and count>90]
    if not enclosed:
        return master
    pocket=max(enclosed,key=lambda i:regions[i,4])
    yc,xc=np.nonzero(labels==pocket)
    right=graphic in {'0002','0004'}
    for y in range(int(yc.min()),int(yc.max())+1):
        edge=xc[yc==y]
        if not len(edge):
            continue
        if right and edge.max()>w*.63:
            alpha[y,edge.max():]=0
        if not right and edge.min()<w*.37:
            alpha[y,:edge.min()+1]=0
    adjusted=master.copy()
    adjusted.putalpha(Image.fromarray(alpha))
    return adjusted


def hole_count(mask):
    h,w=mask.shape
    _,_,rows,_=cv2.connectedComponentsWithStats(np.uint8(~mask),connectivity=4)
    return sum(1 for x,y,rw,rh,pixels in rows[1:] if x>0 and y>0 and x+rw<w and y+rh<h and pixels>=8)


def candidate(master,baseline,bbox,graphic):
    rgba=export.downscale(master,baseline.size,bbox)
    ref=np.asarray(baseline.getchannel('A').resize((4*baseline.width,4*baseline.height),Image.Resampling.NEAREST))>=128
    native=iou(rgba[...,3]>0,ref)
    mirror=export.downscale(ImageOps.mirror(master),baseline.size,bbox)
    flipped=iou(mirror[...,3]>0,ref)
    # These graphics are handed sections. Correct entire painted orientation when strongly supported.
    if graphic not in MARKERS and graphic not in CORNERS|AXIS_POSTS and flipped-native>.085:
        return mirror,flipped,True
    return rgba,native,False


def textures(rgba,graphic,kind):
    mask=rgba[...,3]>0
    rgb=rgba[...,:3]
    light=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY).astype(np.float32)/255
    kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5))
    expanded=np.float32(cv2.dilate(np.uint8(mask),kernel))
    near=cv2.GaussianBlur(light,(0,0),1.6)
    guard=cv2.GaussianBlur(mask.astype(np.float32),(0,0),1.6)
    detail=np.where(mask,light-near/np.maximum(guard,.04),0)
    edge=np.minimum(cv2.distanceTransform(np.uint8(mask),cv2.DIST_L2,5)/4,1)
    height=(.27*edge+.23*cv2.GaussianBlur(detail,(0,0),.57))*expanded
    dy,dx=np.gradient(height)
    normal=np.stack((-1.35*dx,1.35*dy,np.ones_like(dx)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    normal=np.uint8(np.rint(np.clip(normal*.5+.5,0,1)*255))
    normal[~mask]=(128,128,255)
    base_roughness={'wood':.8,'marble':.66,'plaster':.9}.get(kind,.86)
    rough=np.clip(base_roughness-detail*.19,.55,.97)
    ao=np.clip(.98-.13*np.maximum(-detail*3,0)-.06*(1-edge),.69,1.)
    rough[~mask]=ao[~mask]=1
    if graphic in CORNERS or graphic in AXIS_POSTS:
        yy,xx=np.nonzero(mask)
        split=int((xx.min()+xx.max()+1)/2)
        faces=np.where(np.arange(mask.shape[1])[None,:]<split,85,170)*mask
        normals=[[1,0,0],[0,1,0]]
    else:
        faces=mask*85
        normals=[[0,0,1]] if graphic in MARKERS else [[0,1,0] if graphic in LEFT_SLOPE else [1,0,0]]
    return {'albedo':rgba,'normal':normal,'roughness':np.uint8(np.rint(255*rough)),
            'ao':np.uint8(np.rint(255*ao)),'faces':np.uint8(faces)},normals


def generate():
    descriptions=read(BATCH/'descriptions.json')
    items=select()
    by_graphic={g:(im,info) for g,im,info in masters()}
    data={}
    for row in items:
        g=row['graphic']
        if g not in by_graphic:
            continue
        master,details=by_graphic[g]
        master_path=BATCH/'masters'/f'{g}.png'
        master.save(master_path)
        path=BATCH/'source'/f'{g}.png'
        with Image.open(path) as src:
            original=src.convert('RGBA')
        bbox=original.getchannel('A').getbbox()
        source=row['originalArt']
        assert source['sizePx']==list(original.size) and source['bboxPx']==list(bbox),g
        prepared=open_ankh_seam(open_windows(master,g),g)
        rgba,overlap,mirrored=candidate(prepared,original,bbox,g)
        role=descriptions.get(g,{}).get('material','diagnostic')
        maps,normals=textures(rgba,g,role)
        folder=BATCH/'staged'/g
        folder.mkdir(parents=True,exist_ok=True)
        files={}
        for channel,pixels in maps.items():
            file=folder/f'{g}-{channel}.png'
            tmp=file.with_suffix('.tmp')
            Image.fromarray(pixels).save(tmp,format='PNG')
            tmp.replace(file)
            files[channel]={'file':file.relative_to(ROOT).as_posix(),'sha256':export.digest(file)}
        w,h=original.size
        width,height=4*w,4*h
        anchor=[22-w//2,44-h]
        ratio_error=abs((master.width/master.height)/((bbox[2]-bbox[0])/(bbox[3]-bbox[1]))-1)
        notes=[]
        if g not in MARKERS:
            if overlap<.65: notes.append('原图与成品轮廓重合度低于 0.65')
            if ratio_error>.18: notes.append('母稿宽高比偏差超过 18%')
            if details['cellMarginPx']<5: notes.append('需复核画板切格边缘')
        alpha=Image.fromarray(rgba[...,3])
        openings=hole_count(rgba[...,3]>=128)
        if g in WINDOW_APERTURES:
            assert openings>=len(WINDOW_APERTURES[g])-1,(g,openings)
            notes.append('按母稿画出的窗框和内沿修出真实透明开口')
        if g in {'0002','0003','0004','0005'}:
            notes.append('半件的开口和接合边仍需在地图配对确认')
        judgement=None
        if g not in MARKERS:
            score=[2,2 if ratio_error<=.18 else 1 if ratio_error<=.35 else 0,
                   1 if g in {'0002','0003','0004','0005','0026','0028','0029','002A','002B','002C'} else 2,
                   2 if details['colors']>=2000 else 1,2 if details['cellMarginPx']>=5 else 1]
            judgement={'criteria':['subject','viewAndRatio','partsAndOpenings','painting','isolation'],
                       'scores':score,'total':sum(score),'meetsThreshold':min(score)>=1 and sum(score)>=8}
        meta={'batch':BATCH.name,'key':row['key'],'graphic':g,'name':row['name'],'status':'verifying',
              'activation':'candidate-only','diagnosticOnly':g in MARKERS,
              'original':path.relative_to(ROOT).as_posix(),'originalSha256':row['referenceSha256'],
              'sourceArt':source,'sizePx':[width,height],'scale':4,'anchorPx':anchor,'anchor4xPx':[x*4 for x in anchor],
              'alphaBBoxPx':list(alpha.getbbox()), 'material':role,'faceNormals':normals,'channels':files,
              'master':master_path.relative_to(ROOT).as_posix(),'masterSha256':export.digest(master_path),
              'masterEvidence':details,'mirroredForHandedness':mirrored,
              'enclosedOpeningCount':openings,
              'qualityReview':judgement,
              'referenceMaskIoU':round(overlap,4),'masterAspectDeltaPercent':round(100*ratio_error,2),'reviewNotes':notes}
        export.write_json(folder/'meta.json',meta)
        meta['metaPath']=(folder/'meta.json').relative_to(ROOT).as_posix()
        verify(meta)
        data[g]=meta
    return data


def verify(meta):
    readback={}
    for k,v in meta['channels'].items():
        f=ROOT/v['file']
        assert export.digest(f)==v['sha256'],f
        with Image.open(f) as im:
            assert im.size==tuple(meta['sizePx']) and im.mode==CHANNELS[k],f
            readback[k]=np.asarray(im)
    rgba=readback['albedo']
    assert set(np.unique(rgba[...,3]))=={0,255},meta['graphic']
    mask=rgba[...,3]>0
    assert not rgba[~mask,:3].any()
    assert (readback['normal'][~mask]==(128,128,255)).all()
    assert (readback['faces'][~mask]==0).all()
    assert set(np.unique(readback['faces'][mask]))<=set(np.arange(1,len(meta['faceNormals'])+1)*85)
    assert (readback['roughness'][~mask]==255).all() and (readback['ao'][~mask]==255).all()


def queue(data):
    destination=ART/'pending.csv'
    tmp=destination.with_suffix('.hd.csv.tmp')
    updates={}
    for g,meta in data.items():
        color=meta['channels']['albedo']
        updates['item:'+g]=dict(zip(HD_QUEUE_FIELDS,[color['file'],*meta['sizePx'],4,'verifying',meta['metaPath'],color['sha256']],strict=True))
    with (ART/'.catalog.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        with destination.open(encoding='utf-8-sig',newline='') as src, tmp.open('w',encoding='utf-8-sig',newline='') as dst:
            reader=csv.DictReader(src)
            base=list(reader.fieldnames)
            fields=base+[k for k in HD_QUEUE_FIELDS if k not in base]
            writer=csv.DictWriter(dst,fieldnames=fields)
            writer.writeheader()
            pending=set(updates)
            for row in reader:
                if row['key'] in updates:
                    row.update(updates[row['key']])
                    pending.remove(row['key'])
                writer.writerow(row)
            if pending:
                raise ValueError(f'Queue missing: {sorted(pending)}')
        tmp.replace(destination)
        with destination.open(encoding='utf-8-sig',newline='') as file:
            for row in csv.DictReader(file):
                if row['key'] in updates:
                    assert all(row[k]==str(v) for k,v in updates[row['key']].items())


def review(data):
    output=BATCH/'review'
    font=ImageFont.load_default(size=13)
    pages=[]
    entries=list(data.values())
    for i in range(0,len(entries),10):
        group=entries[i:i+10]
        for tone,bg,fg in [('dark','#262a23','#efe7d5'),('light','#eee9de','#3b3129')]:
            im=Image.new('RGBA',(1150,((len(group)+4)//5)*265),bg)
            draw=ImageDraw.Draw(im)
            for j,row in enumerate(group):
                x=j%5*230
                y=j//5*265
                g=row['graphic']
                a=Image.open(ROOT/row['original']).convert('RGBA')
                b=Image.open(ROOT/row['channels']['albedo']['file']).convert('RGBA')
                draw.text((x+8,y+8),f'0x{g}  {row["name"] or "diagnostic"}',fill=fg,font=font)
                factor=min(104/a.width,188/a.height,4)
                common=tuple(max(1,round(v*factor)) for v in a.size)
                originals=[a.resize(common,Image.Resampling.NEAREST),b.resize(common,Image.Resampling.LANCZOS)]
                small=[a,b.resize(a.size,Image.Resampling.LANCZOS)]
                for k in (0,1):
                    left=x+k*112
                    im.alpha_composite(originals[k],(left+(112-common[0])//2,y+28))
                    thumbnail=ImageOps.contain(small[k],(94,48))
                    im.alpha_composite(thumbnail,(left+(112-thumbnail.width)//2,y+214))
                draw.text((x+8,y+198),'UO',fill=fg,font=font)
                draw.text((x+121,y+198),'4x HD',fill=fg,font=font)
            path=output/f'{tone}-{group[0]["graphic"]}-{group[-1]["graphic"]}.png'
            im.convert('RGB').save(path)
            pages.append(path.relative_to(BATCH).as_posix())
    return pages


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--publish',action='store_true',help='verify projection and publish the current revision')
    args=parser.parse_args()
    if args.publish:
        from projection_batch import main as publish_projection
        publish_projection(['--publish'])
        return
    assets=generate()
    pages=review(assets)
    report={'batch':BATCH.name,'published':False,'count':len(assets),'scale':4,'pngs':5*len(assets),
            'reviewPages':pages,'promptRecord':'prompts.json','items':assets}
    export.write_json(BATCH/'staged.json',report)
    print(f'{len(assets)} Graphics, {5*len(assets)} PNGs verified in staging')


if __name__=='__main__':
    main()
