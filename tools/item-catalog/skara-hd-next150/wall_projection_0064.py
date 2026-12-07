"""Draw 0064 in wall-local coordinates and verify the stripes in the final raster."""
import argparse
import math

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from finish import DEST, OUT, ROOT, export, layers, load, queue, read, verify

GRAPHIC = '0064'
METHOD = 'wall-local raster with separately shaded planar coping'
REVISION = 'rough-hewn-masonry'
REPORT = OUT / 'review' / '0064-wall-projection.png'
# Each course crosses the corner at the same wall-local height.
COURSES = {'first mortar joint': 20, 'second mortar joint': 40,
           'third mortar joint': 60, 'fourth mortar joint': 80}
HEIGHT = 96


def measure_foot(original):
    mask = np.asarray(original)[..., 3] > 127
    foot = np.array([np.flatnonzero(col)[-1] + 1 if col.any() else 0 for col in mask.T])
    spans = (np.arange(14, 21), np.arange(24, 43))
    return [float(np.polyfit(columns + .5, foot[columns] - .5, 1)[0]) for columns in spans]


def geometry(original):
    left, top, right, bottom = (4*n for n in original.getchannel('A').getbbox())
    join = 88
    near_y = bottom - HEIGHT
    slopes = np.round(measure_foot(original), 6)
    return_edge = [left, near_y + slopes[0]*(left-join)]
    front_edge = [right, near_y + slopes[1]*(right-join)]
    near = [join, near_y]
    # Orthographic projection of a parallelogram. The fourth point is fixed
    # by the two projected edge vectors, including the edge opposite the join.
    far = [return_edge[i]+front_edge[i]-near[i] for i in range(2)]
    assert far[1] == top
    return np.asarray([near, front_edge, far, return_edge]), slopes


def stone_noise(u, v, seed):
    rng = np.random.default_rng(seed)
    out = np.zeros_like(u, dtype=np.float32)
    for spacing, amount in [(26, 12), (9, 10), (3.4, 8), (1.2, 5)]:
        tile = rng.normal(0, 1, (128, 128)).astype(np.float32)
        out += amount*cv2.remap(tile, (u/spacing+41).astype('f'), (v/spacing+32).astype('f'),
                               cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP)
    return out


def colorize(u, v, base, seed, patch):
    grain = stone_noise(u,v,seed)
    weather = stone_noise(u+48,v+57,seed+2)
    moss = np.clip(weather-11,0,27)*patch
    fleck = np.maximum(stone_noise(u+110,v+32,seed+4)-13,0)
    grain += np.clip(fleck,0,21)*.62
    grain -= np.clip(-weather-12,0,19)*.38
    return (np.asarray(base) + grain[...,None]*[1.04,1.,.93]
            + moss[...,None]*[-.32,.22,-.43])


def joint_grain(u,v,seed):
    """Sample sand and small chips at roughly one HD pixel per grain."""
    rng = np.random.default_rng(seed)
    sand = rng.normal(0,1,(128,128)).astype('f')
    grain = cv2.remap(sand,(u/1.14+47).astype('f'),(v/.95+29).astype('f'),
                      cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
    return np.clip(grain,-1.5,1.5)


def wall_color(u, z, front):
    u = u if front else -u
    lit = 1.13 if front else .93
    levels = np.array([0,*COURSES.values(),HEIGHT])
    row = np.searchsorted(levels[1:-1],z)
    # Separate joints for each course give stones different widths. The zero
    # coordinate remains a shared corner. Only the stone faces are chipped.
    joints = [
        [-27,-13,18,42,60,78], [-19,11,30,52,73],
        [-30,-11,20,39,66], [-22,13,31,56,74],
        [-29,-12,16,35,63,82],
    ]
    horizontal = np.minimum(z-levels[row],levels[row+1]-z)
    vertical = np.full_like(u,12)
    block = np.zeros_like(row)
    for i,edges in enumerate(joints):
        on_row = row==i
        vertical[on_row] = np.min(np.abs(u[on_row,None]-edges),axis=1)
        block[on_row] = np.searchsorted(edges,u[on_row])
    sand = joint_grain(u,z,53)
    grain = stone_noise(u,z,35)
    stone_id = block+row*11
    corner_size = 2.6+.85*np.sin(stone_id*1.91)
    corner = np.hypot(np.maximum(corner_size-horizontal,0),
                      np.maximum(corner_size-vertical,0))
    distance = np.minimum(horizontal,vertical)-np.maximum(corner-corner_size,0)*1.65
    # Broad chips nibble into the arris; fine sand varies it within one pixel.
    chip = np.clip(grain*.055 + sand*.21,-.7,1.55)
    face_weight = np.clip((distance-1.12-chip)/1.22,0,1)
    border = np.exp(-((distance-2.8-chip)/(1.25+.2*np.sin(stone_id)))**2)
    height = .72*np.minimum(np.maximum(distance-1.6-chip,0),4)/4
    height += np.clip(grain*.028,-.56,.56)*face_weight
    height -= .86*(1-face_weight)
    shade = 11*np.sin(stone_id*1.67)+6*np.sin(stone_id*.87)
    rgb = colorize(u,z,[118,116,103],6,1.25)*lit
    rgb += (shade+grain*.49)[...,None]
    direction = np.where(z-levels[row]<levels[row+1]-z,1.,-.62)
    rgb += (border*(direction*18+4*sand))[...,None]*[1.,.95,.79]
    mortar = colorize(u,z,[46,46,39],11,.1)*lit+sand[...,None]*[16,15,12]
    blend = face_weight
    # At the coping, stone meets stone directly. Keep the sharp common edge.
    blend = np.maximum(blend,np.clip(1-z/4,0,1))
    rgb = rgb*blend[...,None]+mortar*(1-blend[...,None])
    rgb -= (14*np.exp(-np.maximum(z,0)/1.38))[...,None]
    return rgb,height


def top_color(u, v):
    rgb = colorize(u,v,[156,151,132],18,1.1)
    block = np.searchsorted([26,56],u)
    rgb += np.take([6,-4,3], block)[...,None]
    # The slab is flat. Each cross-joint is a narrow cut inside it,
    # with a tapered depth at the common outer edge.
    joint_dist = np.minimum(abs(u-26),abs(u-56))
    edge = np.minimum.reduce([u,88-u,v,36-v])
    taper = np.clip(edge/2.5,0,1)
    sand = joint_grain(u,v,85)
    cut = np.exp(-(joint_dist/(.95+.13*sand))**2)*taper
    rgb -= (cut*(33-13*sand))[...,None]
    rgb += (np.exp(-((joint_dist-1.8)/.85)**2)*(8+3*sand)*taper)[...,None]
    rgb += (7*np.exp(-((edge-.9)/1.5)**2))[...,None]
    return rgb,cut*(-.53+.13*sand)


def draw_wall(original):
    cap, slopes = geometry(original)
    near, front_edge, _, return_edge = cap
    h,w = 4*original.height,4*original.width
    samples = 3
    y,x = (np.indices((h*samples,w*samples),dtype='f')+.5)/samples
    labels = np.zeros_like(x,dtype='u1')
    rgb = np.zeros((*x.shape,3),dtype='f')
    relief = np.zeros_like(x)
    for i,(edge,code,sign) in enumerate([(return_edge,85,-1),(front_edge,170,1)]):
        u = (x-near[0])*sign
        z = y-near[1]-slopes[i]*(x-near[0])
        mask = (u>=0)&(u<abs(edge[0]-near[0]))&(z>=0)&(z<=HEIGHT+.08)
        paint,depth = wall_color(u,z,code==170)
        rgb[mask],relief[mask] = paint[mask],depth[mask]
        labels[mask] = code
    axes = np.stack([(front_edge-near)/88,(return_edge-near)/36],axis=1)
    u,v = (np.stack([x-near[0],y-near[1]],axis=-1)@np.linalg.inv(axes).T).transpose(2,0,1)
    cover = (u>=0)&(u<=88)&(v>=0)&(v<=36)
    paint,depth = top_color(u,v)
    rgb[cover],relief[cover] = paint[cover],depth[cover]
    labels[cover] = 255

    rgb = cv2.resize(np.clip(rgb,0,255),(w,h),interpolation=cv2.INTER_AREA)
    coverage = cv2.resize((labels>0).astype('f'),(w,h),interpolation=cv2.INTER_AREA)
    faces = labels[samples//2::samples,samples//2::samples].copy()
    # A diagonal corner that exactly passes a pixel centre owns that pixel.
    mask = faces>0
    rgba = np.zeros((h,w,4),dtype='u1')
    rgba[mask,:3] = np.uint8(np.clip(rgb[mask]/coverage[mask,None],0,255))
    rgba[mask,3] = 255
    assert list(Image.fromarray(rgba).getbbox()) == [4*n for n in original.getchannel('A').getbbox()]
    relief = cv2.resize(relief,(w,h),interpolation=cv2.INTER_AREA)
    return rgba,faces,relief


def material_maps(rgba,faces,relief,projection):
    maps,_ = layers(rgba,{'graphic':GRAPHIC},projection)
    maps['faces'] = faces
    surface = faces>0
    normal = maps['normal'][surface].astype(np.float32)/127.5-1
    dy,dx = np.gradient(cv2.GaussianBlur(relief,(3,3),.52))
    normal[:,0] -= .8*dx[surface]
    normal[:,1] += .8*dy[surface]
    normal /= np.linalg.norm(normal,axis=1,keepdims=True)
    maps['normal'][surface] = np.rint(np.clip(normal*.5+.5,0,1)*255).astype('u1')
    recess = np.maximum(0,-relief[surface])
    maps['ao'][surface] = np.rint(maps['ao'][surface]*np.clip(1-.14*recess,.78,1)).astype('u1')
    maps['roughness'][surface] = np.rint(np.clip(maps['roughness'][surface]+9*recess,0,255)).astype('u1')
    return maps


def measure_lines(rgba, original):
    cap, slopes = geometry(original)
    near, far_front, _, far_return = cap
    gray = cv2.cvtColor(rgba[...,:3],cv2.COLOR_RGB2GRAY).astype(float)
    gray = cv2.GaussianBlur(gray,(3,3),.7)
    results = []
    for face,edge,slope in zip(('return','front'),(far_return,far_front),slopes,strict=True):
        lo,hi = sorted((near[0],edge[0]))
        cols = np.arange(int(lo)+5,int(hi)-5)
        baseline = near[1]+(cols+.5-near[0])*slope-.5
        for feature,offset in {'coping border':0,**COURSES}.items():
            target = baseline+offset
            y = np.rint(target).astype(int)
            search = y[None,:]+np.arange(-3,4)[:,None]
            if offset==0:
                score = gray[search-1,cols]-gray[search+1,cols]
            else:
                score = (gray[search-2,cols]+gray[search+2,cols])*.5-gray[search,cols]
            rank = score.argmax(axis=0)
            observed = search[rank,np.arange(len(cols))]
            strength = score[rank,np.arange(len(cols))]
            usable = strength>5
            if usable.sum()<len(cols)*.8:
                raise ValueError(f'Insufficient pixel evidence for {face} {feature}')
            xs,ys = cols[usable],observed[usable]
            measured,intercept = np.polyfit(xs,ys,1)
            errors = ys-target[usable]
            results.append({'face':face,'feature':feature,'designDeg':round(math.degrees(math.atan(slope)),3),
                            'observedDeg':round(math.degrees(math.atan(measured)),3),
                            'line': [[int(x),round(float(x*measured+intercept),2)] for x in (xs.min(),xs.max())],
                            'maxResidualHDpx':round(float(max(abs(errors))),2),
                            'rmsResidualHDpx':round(float(np.sqrt(np.mean(errors**2))),2),
                            'samples':len(xs)})
    return results


def cap_outline(rgba, original):
    cap,_ = geometry(original)
    alpha=rgba[...,3]>0
    records=[]
    for p,q in ((cap[3],cap[2]),(cap[2],cap[1])):
        a,b = sorted((p,q),key=lambda xy:xy[0])
        x = np.arange(math.ceil(a[0])+3,math.floor(b[0])-3)
        expected = a[1]+(b[1]-a[1])/(b[0]-a[0])*(x+.5-a[0])-.5
        actual = alpha[:,x].argmax(axis=0)
        records.append({'endpoints4x':[a.tolist(),b.tolist()],
                        'maxResidualHDpx':round(float(max(abs(actual-expected))),2)})
    return records


def detail_contrast(rgba, original, scale):
    """Read median local luminance differences from the exported pixels."""
    cap,slopes = geometry(original)
    near,front,_,end = cap
    gray = cv2.cvtColor(rgba[...,:3],cv2.COLOR_RGB2GRAY).astype('f')
    if scale==1:
        gray = cv2.resize(gray,original.size,interpolation=cv2.INTER_AREA)
    factor = scale/4
    data = {}
    for name,edge,slope in zip(('return','front'),(end,front),slopes,strict=True):
        left,right = sorted((near[0],edge[0]))
        x = np.arange(left+5,right-4,dtype=np.float32)
        baseline = near[1]+(x-near[0])*slope

        def pixels(height):
            cols=(x*factor-.5).astype('f')[None,:]
            rows=((baseline+height)*factor-.5).astype('f')[None,:]
            return cv2.remap(gray,cols,rows,cv2.INTER_LINEAR).ravel()

        seams=[pixels(level-5)-pixels(level) for level in (60,80)]
        data[name]={'mortar':round(float(np.median(seams)),2)}
    return data


def comparison(original,before,new,measurements,outline):
    width,height=335,465
    out=Image.new('RGBA',(width*3,height*2+66),'#e9e1d2')
    draw=ImageDraw.Draw(out)
    title=ImageFont.load_default(size=21)
    small=ImageFont.load_default(size=14)
    draw.text((20,14),'0x0064  Rough-hewn stone wall  /  chipped arrises',font=title,fill='#29241e')
    draw.text((20,43),'Same scale  ·  Cyan and orange trace edges measured in the new raster',font=small,fill='#29241e')
    src=original.resize((176,224),Image.Resampling.NEAREST)
    labels=['UO original','Previous HD','Corrected HD']
    for row in range(2):
        for col,(tile,label) in enumerate(zip([src,Image.fromarray(before),Image.fromarray(new)],labels,strict=True)):
            x,y=col*width+8,66+row*height+6
            draw.rectangle((x,y,x+width-16,y+height-12),fill='#292a27')
            draw.text((x+10,y+8),label,font=title,fill='#f8eedc')
            pos=(x-11,y+40)
            out.alpha_composite(tile.resize((317,403),Image.Resampling.NEAREST if col==0 else Image.Resampling.LANCZOS),pos)
            if row==0:
                icon=(original if col==0 else tile.resize(original.size,Image.Resampling.BOX))
                out.alpha_composite(icon,(x+9,y+65))
                draw.text((x+9,y+125),'1x',font=small,fill='#f8eedc')
                continue
            def line(points,color):
                draw.line([(pos[0]+a*317/176,pos[1]+b*403/224) for a,b in points],fill=color,width=2)
            if col==0:
                for edge in outline:
                    line(edge['endpoints4x'],'#eab76c')
                line(((91,221),(171,141)),'#64dfda')
                line(((56,191),(85,220)),'#eab76c')
            elif col==2:
                for edge in outline:
                    line(edge['endpoints4x'],'#eab76c')
                for feature in measurements:
                    line(feature['line'],'#64dfda' if feature['face']=='front' else '#eab76c')
            else:
                draw.text((x+10,y+height-36),'Prior result shown without guide lines',font=small,fill='#f8eedc')
    out.convert('RGB').save(REPORT)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--publish',action='store_true')
    args=parser.parse_args()
    manifest=read(OUT/'manifest.json')
    item=manifest['items'][GRAPHIC]
    if item.get('detailProjection',{}).get('revision')==REVISION:
        raise SystemExit('The rough masonry revision for 0064 is already installed.')
    original=load(ROOT/item['original'])
    before=np.asarray(load(ROOT/item['channels']['albedo']['file']))
    new,faces,relief=draw_wall(original)
    measurements=measure_lines(new,original)
    outline=cap_outline(new,original)
    assert np.array_equal(before[...,3],new[...,3])
    assert all(abs(r['designDeg']-r['observedDeg'])<=3.0 and r['rmsResidualHDpx']<=1.5 for r in measurements)
    assert all(r['maxResidualHDpx']<=1 for r in outline)
    contrast = {}
    for scale in (1,4):
        old = detail_contrast(before,original,scale)
        revised = detail_contrast(new,original,scale)
        assert all(face['mortar'] >= (15 if scale==1 else 35)
                   for face in revised.values()), (scale,old,revised)
        contrast[str(scale)] = {'before':old,'after':revised}
    print('Local luminance contrast',contrast)
    comparison(original,before,new,measurements,outline)
    for result in measurements:
        print(result['face'],result['feature'],result['observedDeg'],result['rmsResidualHDpx'])
    print('Coping silhouette',outline)
    if not args.publish:
        return
    method={'method':METHOD,'revision':REVISION,'status':'pass','rasterMeasurements':measurements,
            'capOutline':outline,'detailContrast':contrast,
            'comparison':REPORT.relative_to(ROOT).as_posix()}
    maps=material_maps(new,faces,relief,item['projectionCheck'])
    item['faceNormals']=[[1,0,0],[0,1,0],[0,0,1]]
    for name,pixels in maps.items():
        path=ROOT/item['channels'][name]['file']
        temp=path.with_suffix('.tmp')
        Image.fromarray(pixels).save(temp,format='PNG')
        temp.replace(path)
        item['channels'][name]['sha256']=export.digest(path)
    item['detailProjection']=method
    previous=item['objectAxisReview']
    previous.update(method=METHOD,after=measurements,revisionSha256=item['channels']['albedo']['sha256'])
    verify(item)
    export.write_json(DEST/GRAPHIC/'meta.json',item)
    export.write_json(OUT/'manifest.json',manifest)
    for name,key,value in [('detail-projection-check.json','items',method),
                           ('object-axis-review.json','items',previous)]:
        path=OUT/name
        batch=read(path)
        batch[key][GRAPHIC]=value
        export.write_json(path,batch)
    queue({GRAPHIC:item})

    # Update the existing batch board containing 0064. Other boards retain
    # their approval evidence, including the earlier before/after comparisons.
    from axis_review import preview, sources
    rows=list(sources())
    index=next(i for i,row in enumerate(rows) if row[2]==GRAPHIC)
    start=index//35*35
    preview([(b,m,g,meta,ref,candidate,candidate,meta['objectAxisReview'])
             for b,m,g,meta,ref,candidate in rows[start:start+35]],
            OUT/'review'/f'object-axis-{index//35+1:02}.png')


if __name__=='__main__':
    main()
