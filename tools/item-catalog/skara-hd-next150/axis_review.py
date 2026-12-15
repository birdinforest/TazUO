"""Audit the object axes of existing SkaraHD sprites before revising shared details."""
import argparse
from collections import Counter
import math
import json

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from detail_projection import Face, boundary, bbox, estimate, outline_axes, paint_battlement, segments
from interior_batch import CURRENT, EXTRA, OUT, ROOT, DEST, export, load, queue, read, sources, verify
from finish import layers

REPORT = OUT / 'object-axis-review.json'
REVIEW = OUT / 'review'

FEATURES = {
    'bonework': 'bone shafts, joints, chain hang and contact points',
    'scroll': 'wooden roll axes, bindings and paper plane',
    'bedroll': 'floor-plane corners, hem and fold direction',
    'sign': 'board edges, lettering baseline and mounting face',
    'pedestal': 'shaft, independent base and capital, rim angles',
    'brazier': 'bowl rim, ember bed and supporting foot',
    'tools': 'arrow shafts, fletching rise and bag opening',
}


def orientation(rgba):
    y, x = np.nonzero(rgba[...,3] >= 128)
    values, vectors = np.linalg.eigh(np.cov([x,y]))
    major = vectors[:,1]
    angle = math.degrees(math.atan2(major[1], major[0]))
    return float((angle+90)%180-90), float(math.sqrt(values[1]/max(.001,values[0])))


def axis_error(a,b):
    return abs((a-b+90)%180-90)




def face_lines(rgba, axis):
    expected = math.degrees(math.atan(axis['slope']))
    start, stop = axis['startX'], axis['endX']
    mask = rgba[...,3]>=128
    face = Face(start,stop+1,axis['slope'],'wall plane',.24,.91)
    return estimate(segments(rgba),face,mask,expected)


def draw_affine(rgba, matrix):
    colors = rgba.astype(np.float32)
    colors[...,:3] *= colors[...,3:] / 255
    result = cv2.warpAffine(colors,matrix,rgba.shape[1::-1],flags=cv2.INTER_CUBIC)
    return unpremultiply(result)


def unpremultiply(result):
    solid = result[...,3]>=128
    out = np.zeros(result.shape,'u1')
    out[solid,:3] = np.uint8(np.clip(result[solid,:3]*255/result[solid,3:4],0,255))
    out[solid,3] = 255
    return out


def align_roll(reference,current):
    goal,_ = orientation(reference)
    actual,_ = orientation(current)
    y,x = np.nonzero(current[...,3]>=128)
    cx,cy = (x.min()+x.max())/2,(y.min()+y.max())/2
    delta = (goal-actual+90)%180-90
    best = current
    for nudge in (0,-.75,.75,-1.5,1.5):
        matrix = cv2.getRotationMatrix2D((cx,cy),-(delta+nudge),1.)
        points = np.stack([x,y],axis=-1)@matrix[:,:2].T+matrix[:,2]
        size = np.ptp(points,axis=0)+1
        scale = (np.ptp(y)+1)/size[1]
        if size[0]*scale>current.shape[1]-2:
            continue
        matrix *= scale
        # Reposition in the original canvas before sampling, preserving the
        # vertical extent and avoiding clipping or stretching the rolls.
        matrix[0,2] += np.clip(cx,size[0]*scale/2,current.shape[1]-size[0]*scale/2)-points[:,0].mean()*scale
        matrix[1,2] += y.min()-points[:,1].min()*scale
        candidate = draw_affine(current,matrix)
        if axis_error(goal,orientation(candidate)[0]) < axis_error(goal,orientation(best)[0]):
            best = candidate
    return best


def align_sign(original,current):
    left,_,right,_ = bbox(original[...,3]>=128)
    x0,_,x1,_ = bbox(current[...,3]>=128)
    scale = (right-left)/(x1-x0)
    return draw_affine(current,np.float32([[scale,0,left-x0*scale],[0,1,0]]))


def remap_rgba(rgba, x, y):
    colors=rgba.astype(np.float32)
    colors[...,:3]*=colors[...,3:]/255
    result=cv2.remap(colors,x.astype('f'),y.astype('f'),cv2.INTER_CUBIC)
    return unpremultiply(result)


def align_pedestal(current):
    y,x=np.indices(current.shape[:2],dtype=np.float32)
    center=92.
    # Heights measured on the near corner where the two projected faces meet.
    height=y+np.abs(x-center)
    new_levels=[0,68,81,122,148,187,207]
    old_levels=[0,67,81,142,159,187,207]
    sample_height=np.interp(height,new_levels,old_levels)
    new_x=center+(x-center)*np.interp(height,[0,74,88,116,131,188],[1,1,.88,.88,1,1])
    mapped=remap_rgba(current,new_x,sample_height-np.abs(new_x-center))
    return mapped, {'previousHeights4x':old_levels,'targetHeights4x':new_levels}


def align_brazier(current):
    y,x=np.indices(current.shape[:2],dtype=np.float32)
    # The UO rim is approximately 100 x 68, compared with 90 x 78 before.
    sample_x=94+(x-94)*.90
    sample_y=np.interp(y,[0,68,87,88,120],[0,78,87,88,120])
    return remap_rgba(current,sample_x,sample_y)


def shear_face(rgba,axes,observed,factor):
    y,x = np.indices(rgba.shape[:2],dtype=np.float32)
    mask = rgba[...,3]>=128
    shift = np.zeros_like(y)
    for axis,line in zip(axes,observed,strict=True):
        if not line:
            continue
        before = math.tan(math.radians(line['angleDeg']))
        diff = axis['slope']-before
        if abs(diff)<.11:
            continue
        start,end = axis['startX'],axis['endX']
        other = next((p for p in axes if p is not axis),None)
        if other is not None:
            corner = (end+other['startX'])/2 if start<other['startX'] else (start+other['endX'])/2
        else:
            corner = (start+end)/2
        # Smooth only in the small margins outside the measured plane.
        weight = np.clip(np.minimum(x-start+6,end+6-x)/6,0,1)
        shift += weight*(x-corner)*diff*factor
    distance = cv2.distanceTransform(mask.astype('u1'),cv2.DIST_L2,5)
    admissible = np.clip((distance-2)/np.maximum(5,np.abs(shift)*.8),0,1)
    raster = cv2.remap(rgba[...,:3],x,y-shift*admissible,cv2.INTER_LINEAR,
                       borderMode=cv2.BORDER_REPLICATE)
    out = np.dstack((raster,rgba[...,3]))
    out[~mask] = 0
    return out


def wall_measure(rgba,axes):
    return [face_lines(rgba,axis) for axis in axes]


def angle_rows(axes, lines, *, measured_span=False):
    rows = []
    for axis,line in zip(axes,lines,strict=True):
        angle = math.degrees(math.atan(axis['slope']))
        row = {'geometry':axis,'angleDeg':round(angle,3),'inside':line}
        if line is not None:
            error = axis_error(angle,line['angleDeg'])
            span = axis['endX'] - axis['startX']
            if measured_span:
                span = min(span, line['meanRun4x'])
            residual = abs(axis['slope']-math.tan(math.radians(line['angleDeg']))) * span/4
            row.update(errorDeg=round(error,3), residualPx=round(residual,3),
                       measuredSpan4x=round(span,3),
                       passed=error<=5 or (span<44 and residual<=1.25))
        rows.append(row)
    return rows


def wall_repair(rgba, axes, before, lines):
    def error(rows):
        return sum(max(0,row.get('errorDeg',0)-4) for row in rows)
    best = rgba,before
    for factor in (.75,1,1.25,1.5):
        new = shear_face(rgba,axes,lines,factor)
        after = angle_rows(axes,wall_measure(new,axes))
        if any('passed' in a and 'passed' not in b for a,b in zip(before,after,strict=True)):
            continue
        if error(after)<error(best[1]):
            best = new,after
    return best


def new_coping(original, rgba, g, name):
    # The source shows one rising shoulder, a peak, and the steep side.
    # Straighten the coping to those landmarks before repainting the courses.
    mask = original[...,3]>=128
    l,t,r,b = bbox(mask)
    peak = (l+r)/2
    x = np.arange(mask.shape[1],dtype=np.float32)
    target_top = np.interp(x,[l,peak,r],[t+(88 if g=='0072' else 292),t,t+(292 if g=='0072' else 88)])
    old_mask = rgba[...,3]>=128
    old_top,foot = boundary(old_mask,np.arange(mask.shape[1]))
    y,xx = np.indices(mask.shape,dtype=np.float32)
    valid = np.isfinite(old_top) & np.isfinite(foot)
    target_top = np.minimum(target_top,np.nan_to_num(foot)-2)
    z = np.clip((y-target_top)/np.maximum(1,np.nan_to_num(foot)-target_top),0,1)
    yy = np.nan_to_num(old_top)+(np.nan_to_num(foot)-np.nan_to_num(old_top)-1)*z
    foreground = valid & (y>=target_top) & (y<foot)
    rgb = cv2.remap(rgba[...,:3],xx,yy.astype('f'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    recolored = np.dstack((rgb,np.uint8(foreground)*255))
    recolored[~foreground] = 0
    return paint_battlement(original,recolored,g,name)


def review_item(batch,g,meta,original,current):
    name = meta.get('name') or ''
    previous=meta.get('objectAxisReview',{})
    if previous.get('revisionSha256') == meta['channels']['albedo']['sha256']:
        return current,previous
    new = current
    if batch == EXTRA:
        family = meta['family']
        ref,ref_shape = orientation(original)
        old,old_shape = orientation(current)
        report = {'features':FEATURES[family],'referenceMajorDeg':round(ref,3),
                  'previousMajorDeg':round(old,3),'majorAxisAspect':round(ref_shape,3)}
        if family=='scroll' and g!='1F23':
            if axis_error(ref,old)>5:
                candidate = align_roll(original,current)
                if axis_error(ref,orientation(candidate)[0])<=5:
                    new = candidate
            final = orientation(new)[0]
            report.update(status='pass' if axis_error(ref,final)<=5 else 'manual',method='closed scroll axis',
                          currentMajorDeg=round(final,3),errorDeg=round(axis_error(ref,final),3))
        elif family=='sign':
            candidate = align_sign(original,current)
            final = orientation(candidate)[0]
            if abs(ref-final)<abs(ref-old) and axis_error(ref,old)>5:
                new = candidate
            report.update(status='pass' if axis_error(ref,orientation(new)[0])<=5 else 'manual',
                          method='board proportions and lettering in one plane',
                          currentMajorDeg=round(orientation(new)[0],3))
        elif family=='pedestal':
            new, levels=align_pedestal(current)
            report.update(status='visual',method='projected base, shaft and capital as separate height bands',
                          **levels)
        elif family=='brazier':
            new=align_brazier(current)
            report.update(status='visual',method='reprojected rim independently from supporting bowl',
                          previousRim4x=[90,78],targetRim4x=[100,68])
        elif family=='bonework' and ref_shape>1.65 and old_shape>1.55:
            report.update(status='pass' if axis_error(ref,old)<=5 else 'manual',method='dominant connected pose axis')
        else:
            report.update(status='visual',method='local axes, oriented landmarks and visual comparison')
        return new,report

    axes = outline_axes(original)
    report = {'referenceAxes':axes,'features':'assembly, outline and internal landmarks'}
    if g in {'0083','0085','008D','008F'}:
        report['visualNote']='Narrow window surround; opening geometry is difficult to resolve at original resolution.'
    if g in {'0000','0001'}:
        return new,{**report,'status':'non-spatial','features':'flat game label'}
    if g=='0064':
        return new,{**report,'status':'pass','method':'manually traced wall, return and top planes',
                    'after':meta['detailProjection'].get('rasterMeasurements',
                                                         meta['detailProjection'].get('afterFrontLines'))}
    if g in {'0072','0074'}:
        new = new_coping(original,current,g,name)
        report['method']='coping landmarks and repainted masonry in the two wall frames'
    if 'arch' in name or 'post' in name or 'ankh' in name or g in {'00C4','0077'}:
        return new,{**report,'status':'visual','features':'local shaft, cap, arch or opening landmarks'}
    axes = [a for a in axes if a['endX']-a['startX']>=36]
    if name=='log wall' and axes:
        main = max(axes,key=lambda a:a['endX']-a['startX'])
        if any((a['endX']-a['startX'])*1.45<main['endX']-main['startX'] for a in axes):
            report['features']='main log courses measured; curved end caps and moulding reviewed visually'
            axes=[main]
    old = wall_measure(current,axes)
    before = angle_rows(axes,old)
    after = angle_rows(axes,wall_measure(new,axes)) if new is not current else before
    if new is current and any(row.get('passed') is False for row in before):
        candidate,outcome = wall_repair(current,axes,before,old)
        if candidate is not current and all(row.get('passed') is not False for row in outcome):
            new,after = candidate,outcome
            report['method']='projected decoration from the measured wall-foot axis'
    if any(row.get('passed') is False for row in after):
        status = 'manual'
    elif after and all(row.get('passed') is True for row in after):
        status = 'pass'
    else:
        status = 'visual'
    return new,{**report,'status':status,'before':before,'after':after}


def preview(rows,path,include_previous=False):
    cols = 4 if include_previous else 5
    cell_w,cell_h = (300,244) if include_previous else (230,164)
    board = Image.new('RGBA',(cols*cell_w,((len(rows)+cols-1)//cols)*cell_h),'#e9e1d3')
    text = ImageDraw.Draw(board)
    font = ImageFont.load_default(size=14)
    for i,(_,_,g,meta,original,old,new,result) in enumerate(rows):
        x,y = (i%cols)*cell_w,(i//cols)*cell_h
        text.text((x+7,y+5),f'{g}  {meta.get("name") or ""}',fill='#25251d',font=font)
        datasets = (original,old,new) if include_previous else (original,new)
        slot = (cell_w-12)//len(datasets)
        alphas = np.stack([img[...,3]>0 for img in datasets])
        x0,y0,x1,y1 = bbox(alphas.any(axis=0))
        for j,rgba in enumerate(datasets):
            tile = Image.fromarray(rgba[y0:y1,x0:x1])
            scale = min((slot-6)/tile.width,(cell_h-54)/tile.height)
            size = tuple(max(1,round(n*scale)) for n in tile.size)
            pos = x+6+j*slot+(slot-size[0])//2,y+26
            board.alpha_composite(tile.resize(size,Image.Resampling.NEAREST if j==0 else Image.Resampling.LANCZOS),pos)
            label = ('UO','Before','Revised')[j] if include_previous else ('UO','HD')[j]
            text.text((x+8+j*slot,y+cell_h-23),label,fill='#25251d',font=font)
            if include_previous and 0<j and 'before' in result:
                for row in result['before' if j==1 else 'after']:
                    for a,b,c,d in (row.get('inside') or {}).get('basis',[])[:2]:
                        text.line([(pos[0]+scale*(a-x0),pos[1]+scale*(b-y0)),(pos[0]+scale*(c-x0),pos[1]+scale*(d-y0))],
                                  fill='#eea744' if j==1 else '#5ac6b2',width=1)
    board.convert('RGB').save(path)


def write_item(batch,g,meta,rgba,changed):
    path = DEST/g/'meta.json'
    dest_meta = read(path) if batch==EXTRA else meta
    if changed:
        if batch==EXTRA:
            maps={'albedo':rgba,**export.plausible_maps(rgba,meta['family'])}
            meta['alphaBBox4xPx']=list(bbox(rgba[...,3]>0))
            if 'alphaBBox4xPx' in dest_meta:
                dest_meta['alphaBBox4xPx']=meta['alphaBBox4xPx']
        else:
            maps,_=layers(rgba,{'graphic':g},{'edgePlan':'','edges':[]})
            old_face=np.asarray(load(ROOT/meta['channels']['faces']['file']).getchannel('R'))
            mask=rgba[...,3]>0
            # Existing face labels correspond to the same sides. Extend labels
            # into new edge pixels after the coping reconstruction.
            if set(np.unique(old_face[old_face>0]))=={85}:
                maps['faces']=mask.astype('u1')*85
            else:
                keep=old_face.copy()
                cols=np.arange(mask.shape[1])[None,:]
                split=(bbox(mask)[0]+bbox(mask)[2])//2
                keep[mask&(keep==0)]=np.broadcast_to(np.where(cols<split,85,170),mask.shape)[mask&(keep==0)]
                keep[~mask]=0
                maps['faces']=keep
        for name,pixels in maps.items():
            entry=meta['channels'][name]
            channel=(batch if batch==EXTRA else ROOT)/entry['file']
            out=channel.with_suffix('.tmp')
            Image.fromarray(pixels).save(out,format='PNG')
            out.replace(channel)
            entry['sha256']=export.digest(channel)
            if batch==EXTRA:
                local=DEST/g/f'{g}-{name}.png'
                out=local.with_suffix('.tmp')
                out.write_bytes(channel.read_bytes())
                out.replace(local)
                dest_meta['channels'][name]['sha256']=entry['sha256']
    if changed:
        meta['objectAxisReview']['revisionSha256']=meta['channels']['albedo']['sha256']
    dest_meta['objectAxisReview']=meta['objectAxisReview']
    if batch!=EXTRA:
        verify(meta)
    else:
        export.write_json(batch/'sprites'/g/'meta.json',meta)
    export.write_json(path,dest_meta)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--publish',action='store_true')
    args=parser.parse_args()
    rows,batches=[],{}
    for batch,manifest,g,meta,original,current in sources(True):
        manifest=batches.setdefault(batch,manifest)
        meta=manifest['items'][g]
        new,result=review_item(batch,g,meta,original,current)
        rows.append((batch,manifest,g,meta,original,current,new,result))
    counts=Counter(row[-1]['status'] for row in rows)
    changed=[row for row in rows if not np.array_equal(row[5],row[6])]
    manual=[row[2] for row in rows if row[-1]['status']=='manual']
    if not changed and REPORT.exists():
        previous=read(REPORT)
        if previous['items']=={row[2]:row[-1] for row in rows}:
            print(dict(counts),'no new revisions',flush=True)
            return
    result={'counts':dict(counts),'modifiedGraphics':[row[2] for row in changed],
            'manualReview':manual,'items':{row[2]:row[-1] for row in rows}}
    export.write_json(REPORT,result)
    pages, revisions = [], []
    for offset in range(0,len(rows),35):
        page=f'object-axis-{offset//35+1:02}.png'
        preview(rows[offset:offset+35],REVIEW/page)
        pages.append(page)
    for offset in range(0,len(changed),12):
        page=f'object-axis-changes-{offset//12+1:02}.png'
        preview(changed[offset:offset+12],REVIEW/page,True)
        revisions.append(page)
    for stale in REVIEW.glob('object-axis-changes-*.png'):
        if stale.name not in revisions:
            stale.unlink()
    index=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>SkaraHD 投影审核</title>',
           '<style>body{margin:24px auto;padding:0 12px;max-width:1160px;font:16px system-ui}img{max-width:100%}summary{cursor:pointer;margin:1rem 0}</style>',
           '<h1>SkaraHD 投影审核</h1><p><a href="../object-axis-review.json">逐件记录</a></p>']
    for title, group in [('原图／修订前／修订后',revisions),('全部原图／高清图',pages)]:
        index.append(f'<h2>{title}</h2>')
        for i,page in enumerate(group,1):
            index.append(f'<details><summary>第 {i} 页</summary><img loading="lazy" src="review/{page}" alt="{title} 第 {i} 页"></details>')
    (OUT/'object-axis-review.html').write_text('\n'.join(index+['</html>']))
    print(dict(counts),'revisions',result['modifiedGraphics'],'manual',manual,flush=True)
    if not args.publish:
        return
    recorded={}
    for batch,_,g,meta,_,current,new,assessment in rows:
        meta['objectAxisReview']=assessment
        write_item(batch,g,meta,new,not np.array_equal(current,new))
        if batch!=EXTRA:
            recorded[g]=meta
    for batch,manifest in batches.items():
        manifest['objectAxisReview']=REPORT.relative_to(ROOT).as_posix()
        export.write_json(batch/'manifest.json',manifest)
        if batch==EXTRA:
            (batch/'gallery-data.js').write_text('window.hdItems='+json.dumps(manifest,ensure_ascii=True,separators=(',',':'))+';\n')
    queue(recorded)
    export.write_json(REPORT,result)


if __name__=='__main__':
    main()
