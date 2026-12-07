"""Align the shared marble and timber edges and read their phase from final pixels."""
from argparse import ArgumentParser
from dataclasses import dataclass
import csv
import fcntl
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from finish import ROOT, edge_plan, export, layers, load, projection, read, reference_body
import clean_finish
from clean_finish import check_maps, comparison
from model_registry import HD_ASSEMBLY_NOTES

OUT = ROOT / 'art/item/skara-hd-00c8-012b-v1'
QUEUE = ROOT / 'art/item/pending.csv'
SCALE = 4
LIMIT = .03
RAMP = np.array([-9, -8, -6, -3, 3, 6, 8, 9])


@dataclass(frozen=True)
class Feature:
    name: str
    row: int
    direction: int


@dataclass(frozen=True)
class Face:
    graphic: str
    slope: int
    start: int
    stop: int
    sample: tuple
    features: tuple

    def axis(self, x):
        return self.slope*x+(172 if self.slope<0 else 0)


marble_features = (Feature('top',-10,0), Feature('upperMoulding',77,-1), Feature('lowerMoulding',281,-1))
left_features = (Feature('top',-17,0), Feature('beamFront',21,-1), Feature('beamUnder',54,1))
right_features = (Feature('top',-14,0), Feature('beamFront',19,-1), Feature('beamUnder',56,1))
MARBLE = tuple(Face(g,1,14,99,(18,94),marble_features) for g in ('00FC','00FF','0102'))
LEFT = (Face('0127',1,20,88,(24,84),left_features), Face('0128',1,20,102,(24,94),left_features))
RIGHT = (Face('0127',-1,88,156,(91,152),right_features), Face('0129',-1,76,156,(82,152),right_features))
FACES = (*MARBLE,*LEFT,*RIGHT)
JOINTS = {'marble':MARBLE, 'plasterLeft':LEFT, 'plasterRight':RIGHT}
IDS = tuple(dict.fromkeys(f.graphic for f in FACES))
SCENES = (
    ('00FF / 00FC / 0102',(('00FF',-22,-22),('00FC',0,0),('0102',22,22))),
    ('0128 / 0127 / 0129',(('0128',-22,-22),('0127',0,0),('0129',22,-22))),
)


def phase(image,face,feature):
    """Fit the actual final image transition, with the same detector on every tile."""
    cols=np.arange(*face.sample)
    coordinate=face.axis(cols)
    if feature.direction==0:
        top=np.argmax(image[:,cols,3]>127,axis=0)
        values=top-coordinate
    else:
        r=np.arange(feature.row-4,feature.row+6)
        area=image[coordinate[None,:]+r[:,None],cols]
        good=(area[...,3]==255).all(axis=0)
        assert good.sum()>=len(cols)*.7,(face.graphic,feature.name,good.sum())
        light=area[:,good,:3].mean(axis=2)
        grad=np.diff(light,axis=0)*feature.direction
        idx=np.argmax(grad[1:-1],axis=0)+1
        j=np.arange(len(idx))
        left,v,right=grad[idx-1,j],grad[idx,j],grad[idx+1,j]
        curve=left-2*v+right
        sub=np.divide(.5*(left-right),curve,out=np.zeros_like(v),where=curve < -1e-6)
        values=r[idx]+.5+sub
    return {'median4x':float(np.median(values)),'min4x':float(values.min()),'max4x':float(values.max()),
            'sampleCount':len(values)}


def measure(images):
    return {group:{f.graphic:{item.name:phase(images[f.graphic],f,item) for item in f.features}
                   for f in faces} for group,faces in JOINTS.items()}


def join_errors(measurements):
    errors={}
    for group,faces in measurements.items():
        errors[group]={}
        for feature in next(iter(faces.values())):
            # Include the spread of the full measured line, not just its midpoint.
            extrema=[x[feature] for x in faces.values()]
            errors[group][feature]=(max(x['max4x'] for x in extrema)-min(x['min4x'] for x in extrema))/SCALE
    return errors


def lock_top(image,face,feature):
    cols=np.arange(face.start,face.stop)
    original=image[:,cols].copy()
    target=face.axis(cols)+feature.row
    old=np.argmax(original[...,3]>127,axis=0)
    y=np.arange(image.shape[0])[:,None]
    fade=np.clip((target[None,:]+16-y)/12,0,1)
    # Keep the measured seam flat through its supported span and taper into
    # the end cap over a few pixels outside that span.
    edge=np.minimum(np.clip((cols-face.start)/4,0,1),np.clip((face.stop-1-cols)/4,0,1))
    edge[(cols>=face.sample[0])&(cols<face.sample[1])]=1
    yy=np.rint(y+fade*edge[None,:]*(old-target)[None,:]).astype(int)
    inside=(yy>=0)&(yy<image.shape[0])
    rows=np.clip(yy,0,image.shape[0]-1)
    image[:,cols]=np.where(inside[...,None],original[rows,np.arange(len(cols))],0)


def lock_moulding(image,face,feature):
    cols=np.arange(face.start,face.stop)
    center=face.axis(cols)+feature.row
    r=center[None,:]+np.arange(-3,5)[:,None]
    valid=(image[r,cols,3]==255).all(axis=0)
    r,cols=r[:,valid],cols[valid]
    base=image[r,cols,:3].astype('f')
    shades=base[[0,1,-2,-1]].mean(axis=0)
    # Material variation along the wall is retained by column. The symmetric
    # gradient fixes the geometric edge phase even after 8-bit quantization.
    delta=feature.direction*(base[-2:].mean(axis=(0,2))-base[:2].mean(axis=(0,2)))
    strength=np.clip(delta/14,.65,2.15)
    profile=np.rint(RAMP[:,None]*strength[None,:])*feature.direction
    limit=np.max(np.abs(profile),axis=0)[:,None]
    shades=np.clip(np.rint(shades),limit,255-limit)
    image[r,cols,:3]=np.uint8(shades[None,:,:]+profile[...,None])


def repair(images):
    out={g:a.copy() for g,a in images.items()}
    for face in FACES:
        for feature in face.features:
            paint=lock_top if feature.direction==0 else lock_moulding
            paint(out[face.graphic],face,feature)
    return out


def render(original,before,after,reports,path):
    width,height=460,282
    canvas=Image.new('RGBA',(width*2,height*3+51),'#252722')
    pen=ImageDraw.Draw(canvas)
    font=ImageFont.load_default(size=17)
    small=ImageFont.load_default(size=14)
    for i,(label,parts) in enumerate(SCENES):
        for j,(name,images) in enumerate(zip(('UO original','Previous HD','Revised HD'),(original,before,after))):
            x,y=i*width,j*height
            pen.text((x+10,y+6),f'{name}   {label}',fill='white',font=font)
            slot=Image.new('RGBA',(width-12,height-28),'#333731')
            for g,dx,dy in sorted(parts,key=lambda q:q[2]):
                im=Image.fromarray(images[g])
                im=im.resize(tuple(round(v*.375) for v in im.size),
                             Image.Resampling.NEAREST if j==0 else Image.Resampling.LANCZOS)
                ax,ay=reports[g]['anchorPx']
                slot.alpha_composite(im,(round(width/2-18+1.5*(dx+ax)),round(127+1.5*(dy+ay))))
            canvas.alpha_composite(slot,(x+6,y+28))
    pen.text((10,3*height+12),'Fixed placement and draw anchors at the same scale',fill='white',font=small)
    canvas.convert('RGB').save(path)


def scale_comparison(graphics,items,current,board):
    for scale in (1,4):
        width=max(items[g]['size'][0]*scale for g in graphics)
        height=max(items[g]['size'][1]*scale for g in graphics)
        slot_w,slot_h=width*2+16,height+36
        rows=(len(graphics)+4)//5
        canvas=Image.new('RGBA',(slot_w*5,slot_h*rows),'#272a28')
        labels=ImageDraw.Draw(canvas)
        font=ImageFont.load_default(size=15)
        for i,g in enumerate(graphics):
            x,y=(i%5)*slot_w,(i//5)*slot_h
            labels.text((x+5,y+5),g,fill='white',font=font)
            size=tuple(v*scale for v in items[g]['size'])
            original=load(OUT/items[g]['source']).resize(size,Image.Resampling.NEAREST)
            hd=load(OUT/current[g]['channels']['albedo']['file']).resize(size,Image.Resampling.BOX)
            canvas.alpha_composite(original,(x+4,y+28))
            canvas.alpha_composite(hd,(x+12+width,y+28))
        canvas.convert('RGB').save(OUT/'review'/f'{board}-{scale}x.png')


def apertures(image):
    mask=(image[...,3]==0).astype('u1')
    _,labels,stats,_=cv2.connectedComponentsWithStats(mask,connectivity=4)
    h,w=mask.shape
    ids=[i for i,(x,y,rw,rh,area) in enumerate(stats)
         if x>0 and y>0 and x+rw<w and y+rh<h and area>=8]
    return np.isin(labels,ids)


def notes_for(report):
    return {
        g: [
            {'id':name,'graphics':list(faces),'deviationOriginalPx':report['afterMaxDeviationOriginalPx'][name],
             'thresholdOriginalPx':LIMIT,'report':(OUT/'assembly-seam-verification.json').relative_to(ROOT).as_posix(),
             'status':'pass'}
            for name,faces in report['measurements']['after'].items() if g in faces
        ]
        for g in IDS
    }


def write_pending(notes):
    lock=QUEUE.parent/'.catalog.lock'
    temp=QUEUE.with_suffix('.assembly.tmp')
    with lock.open('a') as hold:
        fcntl.flock(hold,fcntl.LOCK_EX)
        with QUEUE.open(encoding='utf-8-sig',newline='') as src,temp.open('w',encoding='utf-8-sig',newline='') as dst:
            reader=csv.DictReader(src)
            fields=list(reader.fieldnames)
            if HD_ASSEMBLY_NOTES not in fields:
                fields.append(HD_ASSEMBLY_NOTES)
            writer=csv.DictWriter(dst,fieldnames=fields)
            writer.writeheader()
            remaining=set(notes)
            for row in reader:
                key=row['key']
                g=key.removeprefix('item:')
                if key.startswith('item:') and g in notes:
                    previous=json.loads(row.get(HD_ASSEMBLY_NOTES) or '[]')
                    keys={(item['id'],tuple(item['graphics'])) for item in notes[g]}
                    keep=[item for item in previous if (item['id'],tuple(item['graphics'])) not in keys]
                    row[HD_ASSEMBLY_NOTES]=json.dumps([*keep,*notes[g]],ensure_ascii=False,separators=(',',':'))
                    remaining.remove(g)
                writer.writerow(row)
            if remaining:
                raise ValueError(f'Missing pending rows: {sorted(remaining)}')
        temp.replace(QUEUE)


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--publish',action='store_true')
    args=parser.parse_args()
    items=read(OUT/'items.json')
    manifest=read(OUT/'manifest.json')
    current=manifest['items']
    for faces in JOINTS.values():
        offsets=[]
        for face in faces:
            dx,dy=next((x,y) for _,parts in SCENES for g,x,y in parts if g==face.graphic)
            ax,ay=current[face.graphic]['anchorPx']
            offsets.append((dy+ay)-face.slope*(dx+ax))
        assert len(set(offsets))==1,(faces,offsets)
    original={g:np.array(load(OUT/items[g]['source']).resize(tuple(4*n for n in items[g]['size']),
                                                              Image.Resampling.NEAREST)) for g in IDS}
    before={g:np.array(load(OUT/current[g]['channels']['albedo']['file'])) for g in IDS}
    after=repair(before)
    measured_before=measure(before)
    measured_after=measure(after)
    errors=join_errors(measured_after)
    print('Before (original pixel):',join_errors(measured_before))
    print('After (original pixel): ',errors)
    assert all(v<LIMIT for group in errors.values() for v in group.values()),errors
    report={'units':'original art pixels','thresholdOriginalPx':LIMIT,'operator':'<',
            'placementsOriginalPx':dict(SCENES),'measurements':{'before':measured_before,'after':measured_after},
            'sampleColumnRanges4x':{
                name:{face.graphic:list(face.sample) for face in faces}
                for name,faces in JOINTS.items()
            },
            'beforeMaxDeviationOriginalPx':join_errors(measured_before),
            'afterMaxDeviationOriginalPx':errors}
    projection_checks={}
    for g,rgba in after.items():
        raw=load(OUT/items[g]['source'])
        reference,_=reference_body(raw)
        edge_plan(reference,g,items[g]['name'])
        visible=rgba[...,3]>0
        check=projection.evaluate(reference,visible,g)
        assert check['passed'],(g,check)
        assert np.array_equal(apertures(before[g]),apertures(rgba)),g
        check['maskIoU']=float(np.count_nonzero(reference&visible)/np.count_nonzero(reference|visible))
        projection_checks[g]=check
    report['projectionChecks']=projection_checks
    if not args.publish:
        render(original,before,after,current,Path('/tmp/tazuo-012b-strict-assembly.png'))
        return
    pending=notes_for(report)
    for g,rgba in after.items():
        entry=current[g]
        shape=entry['shape']
        shape.update(projection_checks[g])
        maps,normals=layers(rgba,dict(graphic=g,surfaceMaterial=shape['surfaceMaterial'],
                                     referenceAxes=items[g]['referenceAxes']),shape)
        check_maps(maps,items[g]['size'])
        for name,pixels in maps.items():
            record=entry['channels'][name]
            path=OUT/record['file']
            tmp=path.with_suffix('.tmp')
            Image.fromarray(pixels).save(tmp,format='PNG')
            tmp.replace(path)
            record['sha256']=export.digest(path)
        entry.update(faceNormals=normals,assemblyReview=pending[g])
        export.write_json(OUT/'sprites'/g/'meta.json',entry)
    export.write_json(OUT/'manifest.json',manifest)
    export.write_json(OUT/'assembly-seam-verification.json',report)
    written={g:np.array(load(OUT/current[g]['channels']['albedo']['file'])) for g in IDS}
    assert measure(written)==measured_after
    write_pending(pending)
    render(original,before,written,current,OUT/'review'/'strict-assembly.png')
    clean_finish.OUT=OUT
    for name,board in read(OUT/'board-plan.json').items():
        if not (set(IDS)&set(board['graphics'])):
            continue
        for dark in (False,True):
            comparison(board['graphics'],items,current,OUT/'review'/f'{name}{"-dark" if dark else ""}.png',dark=dark)
        scale_comparison(board['graphics'],items,current,name)


if __name__=='__main__':
    main()
