"""Evaluate projection, render comparison pages and publish the next HD candidate batch."""
import argparse
import json
import math
from pathlib import Path
import sys
from statistics import mean

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

from detail_projection import correct as correct_details, status as detail_status
from prepare import OUT, ROOT, export, selection

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'skara-hd-first50'))
import projection
from publish import CHANNELS, DEST, hole_count, queue, verify

FINAL_SIZE=4
COMPARE_NAMES=('Original','HD 4x')
SOLID_REDRAWS={'0035','0037','004B','004C','004D','0067','0072','0073','0074','0075','0076',
               '007A','007B','007C','007D','007E','007F','0083','0085','0086','0087','008A',
               '008B','008D','008F','00B7','00B8','00C4'}


def load(file):
    with Image.open(file) as i:
        return i.convert('RGBA')


def read(file):
    return json.loads(file.read_text())


def cut(name,layout,folder='boards'):
    path=OUT/folder/f'{name}.png'
    if not path.exists():
        return {}
    im=load(path)
    opacity=np.asarray(im)[...,3]
    if (opacity<10).mean()<.12:
        raise ValueError(f'{name}: transparency channel missing')
    cols,rows=layout['columns'],layout['rows']
    xs,ys=export.partitions(opacity,cols,rows)
    ys=[0,im.height] if rows==1 else ys
    result={}
    for i,g in enumerate(layout['graphics']):
        cell=[xs[i%cols],ys[i//cols],xs[i%cols+1],ys[i//cols+1]]
        panel=im.crop(cell)
        pixels=np.asarray(panel)
        a=pixels[...,3]
        count,labels,regions,_=cv2.connectedComponentsWithStats(np.uint8(a>=100),connectivity=8)
        if count<2:
            raise ValueError(f'{name}: blank expected cell {g}')
        main=int(np.argmax(regions[1:,4]))+1
        ignored=0
        alpha=np.array(a)
        for j,(x,y,w,h,area) in enumerate(regions):
            if j in (0,main):
                continue
            if area<regions[main,4]*.025 or min(x,y,panel.width-x-w,panel.height-y-h)<3:
                alpha[labels==j]=0
                ignored+=int(area)
        near_edge=cv2.distanceTransform(np.uint8(alpha>=100),cv2.DIST_L2,3)<4.1
        r,gc,b=[pixels[...,i].astype(np.int16) for i in range(3)]
        chroma_spill=((r>201)&(gc<52)&(b<52))|((gc>190)&(r<50)&(b<50))|((r>215)&(gc>216)&(b<44))
        alpha[near_edge&chroma_spill]=0
        panel.putalpha(Image.fromarray(alpha))
        bbox=export.mask_trim(panel)
        if bbox is None:
            raise ValueError(f'{name}: empty cropped candidate for {g}')
        evidence={'board':path.relative_to(OUT).as_posix(),'boardSha256':export.digest(path),
                  'cellPx':cell,'cropPx':[cell[0]+bbox[0],cell[1]+bbox[1],cell[0]+bbox[2],cell[1]+bbox[3]],
                  'marginPx':min(bbox[0],bbox[1],panel.width-bbox[2],panel.height-bbox[3]),
                  'isolatedAlphaPixelsRemoved':ignored}
        result[g]=(panel.crop(bbox),evidence)
    return result


def edge_plan(reference,graphic,name):
    box=projection.bounds(reference)
    ratio=(box[2]-box[0])/(box[3]-box[1])
    if any(part in name.split() for part in ('post','pillar','column')) or ratio<.21:
        projection.POSTS.add(graphic)
        return 'narrow upright'
    left,right=projection.profiles(reference,box,[.13,.33,.67,.87])[0].reshape(2,2)
    if left[1]-left[0]>3 and right[0]-right[1]>3:
        projection.CORNERS.add(graphic)
        return 'two descending wings'
    if any(word in name for word in ('arch','cave','battlement')):
        # Pick the longest straight section of the projected arch shoulder or parapet.
        candidates=[]
        for boundary in (0,1):
            for lo,hi in [(.14,.44),(.30,.65),(.55,.85),(.18,.82)]:
                run=np.linspace(lo,hi,13)
                edge=projection.profiles(reference,box,run)[boundary]
                coeff=np.polyfit(run,edge,1)
                residual=float(np.median(np.abs(edge-np.polyval(coeff,run))))
                candidates.append((residual+.9/(hi-lo),boundary,lo,hi))
        _,boundary,lo,hi=min(candidates)
        projection.FREEFORM.add(graphic)
        projection.PART_EDGES[graphic]=[('shoulder' if 'arch' in name else 'structural edge',boundary,lo,hi)]
        return 'measurable structural segment'
    return 'single upper and lower edges'


def voids(mask,min_area):
    h,w=mask.shape
    _,labels,regions,_=cv2.connectedComponentsWithStats(np.uint8(~mask),connectivity=4)
    return [(x,y,ww,hh,int(area)) for x,y,ww,hh,area in regions[1:]
            if x>0 and y>0 and x+ww<w and y+hh<h and area>=min_area]


def reference_body(original):
    logical=np.uint8(np.asarray(original)[...,3]>=128)
    _,labels,components,_=cv2.connectedComponentsWithStats(logical,connectivity=8)
    largest=int(components[1:,4].max())
    specks=[i for i,row in enumerate(components[1:],1) if 0<row[4]<=largest*.01]
    for index in specks:
        logical[labels==index]=0
    reference=logical.repeat(FINAL_SIZE,axis=0).repeat(FINAL_SIZE,axis=1)>0
    return reference,sum(int(components[i,4]) for i in specks)


def repair_glazing(master,reference,graphic):
    # The source supplies opening dimensions and centers. A simplified polygon is cut
    # into the newly painted interior to give closed/dark window glass an actual opening.
    rb=projection.bounds(reference)
    a=np.array(master.getchannel('A'))
    painted=a>=128
    mb=projection.bounds(painted)
    target=voids(reference,42)
    existing=voids(painted,max(8,round(painted.sum()*.0012)))
    if not target or len(existing)>=len(target):
        return master,0,len(target)
    im=master.copy()
    alpha=im.getchannel('A')
    pen=ImageDraw.Draw(alpha)
    sx=(mb[2]-mb[0])/(rb[2]-rb[0]);sy=(mb[3]-mb[1])/(rb[3]-rb[1])
    holes=0
    for x,y,w,h,area in target:
        if w<3 or h<3:
            continue
        left=mb[0]+(x-rb[0])*sx;top=mb[1]+(y-rb[1])*sy
        right=left+w*sx;bottom=top+h*sy
        if any(l<=((left+right)/2)<=l+ww and t<=((top+bottom)/2)<=t+hh for l,t,ww,hh,_ in existing):
            continue
        if not (0<=left<right<a.shape[1] and 0<=top<bottom<a.shape[0]):
            continue
        shrink=.11
        xx=(right-left)*shrink; yy=(bottom-top)*shrink
        L,T,R,B=left+xx,top+yy,right-xx,bottom-yy
        poly=[(L,(T+B)/2),(L+(R-L)*.10,T+(B-T)*.21),
              (L+(R-L)*.37,T),(L+(R-L)*.65,T),(R,T+(B-T)*.23),
              (R,B-(B-T)*.17),(R-(R-L)*.16,B),(L+(R-L)*.13,B)]
        if any(not painted[min(a.shape[0]-1,int(v)),min(a.shape[1]-1,int(u))] for u,v in poly):
            continue
        pen.polygon(poly,fill=0)
        holes+=1
    im.putalpha(alpha)
    return im,holes,len(target)


def rank(candidate,check,reference):
    new=candidate[...,3]>=128
    overlap=np.count_nonzero(new&reference)/np.count_nonzero(new|reference)
    penalty=.012*abs(check['heightDeltaPx'])
    return check['passed'],overlap-penalty


def evaluate(row,master,evidence):
    g=row['graphic']
    original=load(OUT/'source'/f'{g}.png')
    reference,ignored=reference_body(original)
    kind=edge_plan(reference,g,row.get('name') or '')
    master,vents,openings=repair_glazing(master,reference,g)
    candidate,check=projection.fit(master,reference,g,refine=True)
    reverse=ImageOps.mirror(master)
    alt,other=projection.fit(reverse,reference,g)
    mirrored=rank(alt,other,reference)>(rank(candidate,check,reference)[0],rank(candidate,check,reference)[1]+.075)
    if mirrored:
        master,candidate,check=reverse,alt,other
    # Keep the actual drawn opening count separate from the angle and height gate.
    projected_holes=hole_count(candidate[...,3]>=128)
    check.update(edgePlan=kind,mirrored=mirrored,addedOpenings=vents,sourceOpeningCount=openings,
                 renderedOpeningCount=projected_holes,ignoredDetachedSourcePixels=ignored)
    if g in SOLID_REDRAWS and projected_holes>openings:
        check['structuralIssue']='unexpected transparent interior'
    target=np.asarray(original.resize((candidate.shape[1],candidate.shape[0]),Image.Resampling.NEAREST))
    candidate,details=correct_details(target,candidate,g,row.get('name') or '')
    details['status']=detail_status(details['after'])
    check['detailProjection']=details
    check['passed']=check['passed'] and details['status']!='redo'
    return candidate,check,master


def collect():
    plan=read(OUT/'board-plan.json')
    items=read(OUT/'selection.json')
    assert [r['key'] for r in items]==[r['key'] for r in selection()]
    by_graphic={}; errors={}
    for board,layout in plan.items():
        try:
            by_graphic.update(cut(board,layout))
        except ValueError as e:
            errors[board]=str(e)
    revision_file=OUT/'revision-plan.json'
    revisions=read(revision_file) if revision_file.exists() else {}
    required={g for layout in revisions.values() for g in layout['graphics']}
    if revisions:
        for board,layout in revisions.items():
            try:
                candidate=cut(board,layout)
                if not candidate:
                    continue
                for g,payload in candidate.items():
                    by_graphic.setdefault(g,[])
                    if not isinstance(by_graphic[g],list):
                        by_graphic[g]=[by_graphic[g]]
                    by_graphic[g].append(payload)
            except ValueError as e:
                errors[board]=str(e)
    data={}
    for row in items:
        g=row['graphic']
        choices=by_graphic.get(g,[])
        if not choices: continue
        if not isinstance(choices,list):
            choices=[choices]
        result=[]
        for master,evidence in choices:
            rgba,check,clipped=evaluate(row,master,evidence)
            # Prefer the higher overlap only after passing projection and height.
            redrawn=Path(evidence['board']).stem in revisions
            check['redrawRequired']=g in required
            check['redrawn']=redrawn
            if g in required:
                check['passed']=check['passed'] and redrawn and not check.get('structuralIssue')
            result.append(((check['passed'],redrawn,check['maskIoU'],evidence['marginPx']>=2),
                           rgba,check,clipped,evidence))
        _,rgba,check,master,evidence=max(result,key=lambda result:result[0])
        data[g]=(row,rgba,check,master,evidence)
    return items,data,errors


def classify(row):
    g=int(row['graphic'],16)
    if 0x90<=g<=0xC2:return 'wood'
    return 'metal' if g==0xC3 else 'stone'


def layers(rgba,row,check):
    from publish import textures
    g=row['graphic']
    item_material=row.get('surfaceMaterial',classify(row))
    colors,face_normals=textures(rgba,g,item_material)
    mask=rgba[...,3]>0
    yy,xx=np.nonzero(mask)
    axes=sorted(row.get('referenceAxes',[]),key=lambda axis:axis['startX'])
    if len(axes)==2 and axes[0]['slope']>0>axes[1]['slope']:
        split=(axes[0]['endX']+axes[1]['startX'])//2
        colors['faces']=np.uint8(np.where(np.arange(mask.shape[1])[None,:]<split,85,170)*mask)
        face_normals=[[1,0,0],[0,1,0]]
    elif check['edgePlan'] in ('two descending wings','narrow upright'):
        split=int((xx.min()+xx.max()+1)/2)
        colors['faces']=np.uint8(np.where(np.arange(mask.shape[1])[None,:]<split,85,170)*mask)
        face_normals=[[1,0,0],[0,1,0]]
    elif check['edges']:
        face_normals=[[0,1,0] if check['edges'][0]['referenceDeg']<0 else [1,0,0]]
    return colors,face_normals


def write_assets(data):
    assets={}
    for g,(row,rgba,check,master,evidence) in data.items():
        folder=DEST/g
        if (folder/'meta.json').exists() and read(folder/'meta.json').get('batch')!=OUT.name:
            raise ValueError(f'Conflict with existing Graphic pack {folder}')
        if folder.exists() and not (folder/'meta.json').is_file() and any(folder.iterdir()):
            raise ValueError(f'Unexpected files in {folder}')
    for g,(row,rgba,check,master,evidence) in data.items():
        folder=DEST/g
        folder.mkdir(parents=True,exist_ok=True)
        colors,face_normals=layers(rgba,row,check)
        channels={}
        for channel,pixels in colors.items():
            file=folder/f'{g}-{channel}.png'
            temp=file.with_suffix('.png.tmp')
            Image.fromarray(pixels).save(temp,format='PNG')
            temp.replace(file)
            channels[channel]={'file':file.relative_to(ROOT).as_posix(),'sha256':export.digest(file)}
        w,h=row['originalArt']['sizePx']
        anchor=[22-w//2,44-h]
        source=OUT/'source'/f'{g}.png'
        path=(OUT/'masters'/f'{g}.png')
        path.parent.mkdir(exist_ok=True)
        master.save(path)
        meta={'batch':OUT.name,'key':row['key'],'graphic':g,'name':row['name'],'activation':'candidate-only',
              'status':'verifying','scale':4,'sizePx':[w*4,h*4],'anchorPx':anchor,'anchor4xPx':[p*4 for p in anchor],
              'sourceArt':row['originalArt'],'original':source.relative_to(ROOT).as_posix(),
              'originalSha256':export.digest(source),'tiledata':row['tiledata'],'animation':row['animation'],
              'material':classify(row),'faceNormals':face_normals,'channels':channels,
              'master':path.relative_to(ROOT).as_posix(),'masterSha256':export.digest(path),'masterEvidence':evidence,
              'projectionCheck':check,'metaPath':(folder/'meta.json').relative_to(ROOT).as_posix()}
        verify(meta)
        export.write_json(folder/'meta.json',meta)
        assets[g]=meta
    queue(assets)
    return assets


def gallery(data):
    pages=[]
    ids=list(data)
    font=ImageFont.load_default(size=14)
    for i in range(0,len(ids),10):
        batch=ids[i:i+10]
        for tone,bg,fg in [('light','#eee8dc','#22211b'),('dark','#242921','#f4ecdb')]:
            rows=math.ceil(len(batch)/5)
            out=Image.new('RGBA',(1150,rows*263),bg)
            d=ImageDraw.Draw(out)
            for j,g in enumerate(batch):
                x=(j%5)*230;y=(j//5)*263
                row,rgba,check,_,_=data[g]
                old=load(OUT/'source'/f'{g}.png')
                new=Image.fromarray(rgba)
                k=min(105/old.width,185/old.height,4)
                size=(max(1,round(old.width*k)),max(1,round(old.height*k)))
                d.text((x+8,y+8),f'0x{g} {row["name"] or ""}',fill=fg,font=font)
                for col,im in enumerate([old,new]):
                    left=x+col*112
                    out.alpha_composite(im.resize(size,Image.Resampling.NEAREST if not col else Image.Resampling.LANCZOS),
                        (left+(112-size[0])//2,y+32))
                    d.text((left+8,y+221),COMPARE_NAMES[col],fill=fg,font=font)
                d.text((x+8,y+242),f'Y {check["heightDeltaPx"]:+.2f}px   {"Pass" if check["passed"] else "Redo"}',fill=fg,font=font)
            file=OUT/'review'/f'{tone}-{batch[0]}-{batch[-1]}.png'
            out.convert('RGB').save(file)
            pages.append(file.relative_to(OUT).as_posix())
    html=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>SkaraHD 0x0032–0x00C7</title>',
          '<style>body{margin:24px auto;padding:0 12px;max-width:1160px;background:#242921;color:#f3ecdd;font:16px system-ui}a{color:#dfbc7a}img{display:block;width:100%;margin:1rem 0}</style>',
          '<h1>SkaraHD 原图与高清素材</h1><p>左侧为原图，右侧为 4× 高清图。Y 为可见高度差，单位是原版像素。</p>']
    for page in pages:
        if page.startswith('review/dark'):
            continue
        alternate=page.replace('light-','dark-')
        label=Path(page).stem.removeprefix('light-')
        html.append(f'<h2>{label}</h2><a href="{alternate}">深底对照</a><a href="{page}"><img loading="lazy" alt="{label} 逐件对照" src="{page}"></a>')
    html.append('</html>')
    (OUT/'index.html').write_text('\n'.join(html))
    return pages


def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--publish',action='store_true')
    ns=arg.parse_args()
    items,data,errors=collect()
    pages=gallery(data)
    redo=[g for g,(_,_,check,_,_) in data.items() if not check['passed']]
    missing=[r['graphic'] for r in items if r['graphic'] not in data]
    results={g:{**a[2],'board':a[4]['board'],'marginPx':a[4]['marginPx']} for g,a in data.items()}
    angles=[edge for r in results.values() for edge in r['edges']]
    heights=[abs(r['heightDeltaPx']) for r in results.values()]
    summary={'angleEdges':len(angles),'angleEdgesPassing':sum(e['passed'] for e in angles),
             'meanAbsHeightDeltaPx':round(mean(heights),4) if heights else None,
             'maxAbsHeightDeltaPx':max(heights,default=None),
             'redrawn':sum(r['redrawn'] for r in results.values())}
    report={'count':len(data),'redo':redo,'missing':missing,'boardErrors':errors,'summary':summary,
            'reviewPages':pages,'items':results}
    export.write_json(OUT/'projection-check.json',report)
    print(f'{len(data)}/150, projection redo {redo}, missing {missing}, board errors {errors}',flush=True)
    if ns.publish:
        if redo or missing:
            raise SystemExit('Projection gate blocked publication')
        assets=write_assets(data)
        report.update(count=len(assets),pngs=len(assets)*len(CHANNELS),items=assets,first=min(assets),last=max(assets))
        export.write_json(OUT/'manifest.json',report)
        print(f'Published {len(assets)} items and {report["pngs"]} PNGs as verifying')


if __name__=='__main__':
    main()
