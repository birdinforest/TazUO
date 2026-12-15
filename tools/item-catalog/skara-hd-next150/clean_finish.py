"""Export and audit clean artwork without reading any previous HD raster or model."""
import argparse
from collections import Counter
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

from clean_source import OUT
from finish import (edge_plan, export, hole_count, layers, load, projection, rank,
                    read, reference_body, repair_glazing)
from detail_projection import correct, status
from axis_review import align_roll, angle_rows, wall_measure, orientation, axis_error, wall_repair

SIZE=4
ARCHITECTURAL_PARTS={'wall','arch','window','post','pillar','column','buttress','loop','door','battlement'}
# Height fraction and strength of each upper-arc correction.
ANKH_ARCS={'0002':(.56,.90),'0004':(.56,.30),'0005':(.48,1.)}


def json_values(value):
    if isinstance(value,np.generic):
        return value.item()
    if isinstance(value,dict):
        return {k:json_values(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):
        return [json_values(v) for v in value]
    return value


def remove_page(pane):
    rgba=np.array(pane)
    rgb=rgba[...,:3].astype('f')
    alpha=rgba[...,3]/255.
    border=np.concatenate([rgb[:5].reshape(-1,3),rgb[-5:].reshape(-1,3),
                           rgb[:,:5].reshape(-1,3),rgb[:,-5:].reshape(-1,3)])
    pale=np.median(border,axis=0)
    if min(pale)<147 or np.ptp(pale)>16:
        raise ValueError('Opaque cell background is not a neutral page')
    dist=np.linalg.norm(rgb-pale,axis=2)
    hues=np.ptp(rgb,axis=2)
    opaque=(alpha>=.9)&((dist>36)|(hues>27))
    _,_,components,_=cv2.connectedComponentsWithStats(np.uint8(opaque))
    if len(components)<2 or components[1:,4].max()<80:
        raise ValueError('No foreground on pale page')
    seeds=np.where(opaque,cv2.GC_FGD,cv2.GC_PR_BGD).astype('u1')
    seeds[(dist<12)&(hues<9)]=cv2.GC_BGD
    seeds[:2]=seeds[-2:]=seeds[:,:2]=seeds[:,-2:]=cv2.GC_BGD
    models=[np.zeros((1,65),'d') for _ in range(2)]
    cv2.grabCut(np.ascontiguousarray(rgba[...,:3]),seeds,None,*models,2,cv2.GC_INIT_WITH_MASK)
    mask=(seeds==cv2.GC_FGD)|(seeds==cv2.GC_PR_FGD)
    rgba[...,3]=np.where(mask,rgba[...,3],0)
    rgba[~mask]=0
    return Image.fromarray(rgba)


def cut_board(path,plan):
    board=load(path)
    alpha=np.asarray(board)[...,3]
    page=(alpha<10).mean()<.14
    if page and plan['rows']==plan['cols']==1:
        # A broad single sprite can nearly fill a valid transparent canvas.
        border=np.concatenate((alpha[0],alpha[-1],alpha[:,0],alpha[:,-1]))
        page=(border<10).mean()<.9 or not (alpha<10).any()
    if page:
        xs=[round(i*board.width/plan['cols']) for i in range(plan['cols']+1)]
        ys=[round(i*board.height/plan['rows']) for i in range(plan['rows']+1)]
    else:
        xs,ys=export.partitions(alpha,plan['cols'],plan['rows'])
    for i,g in enumerate(plan['graphics']):
        col,row=i%plan['cols'],i//plan['cols']
        rect=xs[col],ys[row],xs[col+1],ys[row+1]
        pane=board.crop(rect)
        if page:
            try:
                pane=remove_page(pane)
            except ValueError as error:
                yield g,None,{'issue':str(error),'cell':rect}
                continue
        box=pane.getchannel('A').point(lambda a:255 if a>=90 else 0).getbbox()
        if box is None:
            yield g,None,{'issue':'empty cell','cell':rect}
            continue
        pad=min(box[0],box[1],pane.width-box[2],pane.height-box[3])
        yield g,pane.crop(box),{'cell':rect,'bounds':box,'marginPx':pad,'pageMatte':page}


def match_stone_palette(rgba, original):
    # Compare material statistics in Lab. Preserve the painted grain and shadow
    # pattern while bringing the fabric of this slate set back to gray-green.
    selected=rgba[...,3]>=128
    source=cv2.cvtColor(np.ascontiguousarray(original[...,:3]),cv2.COLOR_RGB2LAB)
    painted=cv2.cvtColor(np.ascontiguousarray(rgba[...,:3]),cv2.COLOR_RGB2LAB)
    source_median=np.median(source[original[...,3]>=128],axis=0)
    painted_median=np.median(painted[selected],axis=0)
    adjusted=painted.astype('f')
    adjusted[selected,0]+=.75*(source_median[0]-painted_median[0])
    adjusted[selected,1:]=.65*(adjusted[selected,1:]-painted_median[1:])+source_median[1:]
    rgb=cv2.cvtColor(np.clip(adjusted,0,255).astype('u1'),cv2.COLOR_LAB2RGB)
    rgba[selected,:3]=rgb[selected]


def repair_matte_pinholes(rgba):
    # Pale marbling can be mistaken for the neutral page. A one-source-pixel
    # gap wholly inside the paint is below the size of the measured apertures.
    open_pixels=np.uint8(rgba[...,3]<128)
    count,labels,stats,_=cv2.connectedComponentsWithStats(open_pixels,connectivity=4)
    fill=np.zeros_like(open_pixels)
    height,width=fill.shape
    for i in range(1,count):
        x,y,w,h,area=stats[i]
        if area<=SIZE*SIZE and x>0 and y>0 and x+w<width and y+h<height:
            fill[labels==i]=1
    if fill.any():
        restored=cv2.inpaint(np.ascontiguousarray(rgba[...,:3]),fill,3,cv2.INPAINT_TELEA)
        rgba[fill>0,:3]=restored[fill>0]
        rgba[fill>0,3]=255
    return int(fill.sum())


def clear_window_matte(rgba):
    alpha=rgba[...,3]>=128
    height,width=alpha.shape
    count,labels,stats,_=cv2.connectedComponentsWithStats(np.uint8(~alpha),connectivity=8)
    apertures=[i for i in range(1,count)
               if stats[i,0]>0 and stats[i,1]>0 and stats[i,0]+stats[i,2]<width
               and stats[i,1]+stats[i,3]<height]
    if not apertures:
        return 0
    opening=labels==max(apertures,key=lambda i:stats[i,4])
    # The neutral residual can extend a few native pixels beyond the initial
    # transparent core, especially at the arch crown.
    neighborhood=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(27,65))
    zone=cv2.dilate(opening.astype('u1'),neighborhood)>0
    rgb=rgba[...,:3]
    matte=zone&alpha&(rgb.min(axis=2)>=229)&(np.ptp(rgb,axis=2)<=17)
    seed=(opening|matte).astype('u1')
    _,components=cv2.connectedComponents(seed,connectivity=8)
    trim=matte&(components==components[opening][0])
    rgba[trim]=0
    return int(trim.sum())


def fit_prop(master,size,box):
    # A small correction brings a newly painted prop back to the original
    # canvas without flattening a round form or copying original alpha.
    target_w,target_h=(SIZE*(box[2]-box[0]),SIZE*(box[3]-box[1]))
    ratio=(target_w/target_h)/(master.width/master.height)
    if not .84<=ratio<=1.19:
        return export.downscale(master,size,box),False
    stage=Image.new('RGBA',tuple(SIZE*n for n in size))
    stage.paste(master.convert('RGBa').resize((target_w,target_h),Image.Resampling.LANCZOS).convert('RGBA'),
                (box[0]*SIZE,box[1]*SIZE))
    rgba=np.array(stage)
    transparent=rgba[...,3]<128
    rgba[transparent]=0
    rgba[~transparent,3]=255
    return rgba,True


def fit_cut_ankh(master,size,box,reference,graphic):
    # A column warp pulls the arm and ring in opposite directions where
    # the topmost opaque pixel jumps. Fit this joined object as one piece.
    painted=master.getchannel('A').point(lambda alpha:255 if alpha>=128 else 0)
    source_box=painted.getbbox()
    if not source_box:
        raise ValueError('Ankh master has no solid silhouette')
    x0,y0,x1,y1=(SIZE*n for n in box)
    piece=np.array(master.crop(source_box))
    opaque=piece[...,3]>=128
    count,labels,stats,_=cv2.connectedComponentsWithStats(np.uint8(~opaque),connectivity=4)
    height,width=opaque.shape
    fill=np.zeros_like(opaque)
    if hole_count(reference)==0:
        for index in range(1,count):
            lx,ly,w,h,_=stats[index]
            if lx>0 and ly>0 and lx+w<width and ly+h<height:
                fill|=labels==index
    if fill.any():
        rgb=cv2.inpaint(np.ascontiguousarray(piece[...,:3]),fill.astype('u1'),3,cv2.INPAINT_TELEA)
        piece[fill,:3]=rgb[fill]
        piece[fill,3]=255

    # The cut remains vertical. Smoothly change only the width of the upper
    # arc about that edge; all pixels on a row keep their original height.
    # Compose this correction with the canvas fit before sampling the paint.
    fitted=cv2.resize(piece[...,3],(x1-x0,y1-y0),interpolation=cv2.INTER_AREA)>127
    desired=reference[y0:y1].sum(axis=1)
    ratio=np.clip((desired+2)/(fitted.sum(axis=1)+2),.59,1.65).astype('f')
    ratio=cv2.GaussianBlur(ratio[:,None],(1,0),sigmaX=0,sigmaY=6).ravel()
    taper,strength=ANKH_ARCS[graphic]
    progress=np.arange(y1-y0)/(y1-y0)
    blend=np.clip((taper-progress)/.16,0,1)
    blend=blend*blend*(3-2*blend)
    scale=1+blend*(ratio-1)*strength
    y,x=np.indices((SIZE*size[1],SIZE*size[0]),dtype='f')
    cut=x0 if graphic=='0005' else x1-1
    factors=np.ones(y.shape[0],dtype='f')
    factors[y0:y1]=scale
    map_x=((cut+(x-cut)/factors[:,None]-x0+.5)*width/(x1-x0)-.5).astype('f')
    map_y=((y-y0+.5)*height/(y1-y0)-.5).astype('f')
    pixels=piece.astype('f')
    pixels[...,:3]*=pixels[...,3:]/255
    filtered=cv2.remap(pixels,map_x,map_y,cv2.INTER_LANCZOS4)
    rgba=np.zeros(filtered.shape,dtype='u1')
    rgba[...,3]=np.uint8(np.clip(filtered[...,3],0,255))
    visible=rgba[...,3]>=128
    visible[:y0]=visible[y1:]=False
    rgba[visible,:3]=np.uint8(np.clip(filtered[visible,:3]*255/filtered[visible,3:4],0,255))
    rgba[~visible]=0
    rgba[visible,3]=255
    return rgba,int(fill.sum())


def propose(g,item,original,master,cell):
    w,h=item['size']
    original_array=np.asarray(original.resize((SIZE*w,SIZE*h),Image.Resampling.NEAREST))
    actual=item['name']
    solid=original_array[...,3]>=128
    if g in ANKH_ARCS:
        rgba,filled=fit_cut_ankh(master,(w,h),item['bbox'],solid,g)
        visible=rgba[...,3]>=128
        shape=projection.evaluate(solid,visible,g)
        shape.update(
            maskIoU=float(np.sum(solid&visible)/np.sum(solid|visible)),
            edgePlan='level-preserving upper arc fit around the cut edge',
            sourceHoles=hole_count(solid),finalHoles=hole_count(visible),
        )
        master_mask=np.uint8(np.asarray(master)[...,3]>=128)
        master_components=cv2.connectedComponents(master_mask,connectivity=8)[0]-1
        final_components=cv2.connectedComponents(np.uint8(visible),connectivity=8)[0]-1
        detail={'status':'visual','masterComponents':master_components,
                'finalComponents':final_components,'resampling':'one composed canvas and arc fit',
                'filledUnsupportedHoleMasterPixels':filled}
        audit=[]
        maps,face_normals=layers(rgba,{'graphic':g},shape)
    elif (g<'00C8' and g not in {'0000','0001'}) or ARCHITECTURAL_PARTS.intersection(actual.split()):
        reference,_=reference_body(original)
        edge=edge_plan(reference,g,actual)
        if 'window' in actual or 'loop' in actual:
            master,added,_=repair_glazing(master,reference,g)
        else:
            added=0
        if item.get('straightSlab'):
            rgba=projection.remap(master,reference,g,0.)
            visible=rgba[...,3]>=128
            shape=projection.evaluate(reference,visible,g)
            shape['maskIoU']=float(np.sum(reference&visible)/np.sum(reference|visible))
            shape['landmarkBlend']=0.
        else:
            rgba,shape=projection.fit(master,reference,g,refine=int(g,16)>=0xc8)
        if shape['maskIoU']<.69:
            mirror,other=projection.fit(ImageOps.mirror(master),reference,g)
            if rank(mirror,other,reference)>(rank(rgba,shape,reference)[0],rank(rgba,shape,reference)[1]+.08):
                rgba,shape=mirror,other
                shape['mirrored']=True
        structural_lines=item.get('structuralLines',True)
        if structural_lines:
            rgba,detail=correct(original_array,rgba,g,actual)
            detail['status']=status(detail['after'])
        else:
            detail={'status':'visual','reason':item['detailReviewBasis']}
        axes=[a for a in item['referenceAxes'] if a['endX']-a['startX']>=36]
        if not structural_lines or any(word in actual for word in ('arch','battlement')):
            # The source edge may belong to a coping or springing line.
            # Review those landmarks with the dedicated silhouette result.
            axes=[]
        measured=wall_measure(rgba,axes)
        audit=angle_rows(axes,measured,measured_span=int(g,16)>=0xc8)
        if any(face.get('passed') is False for face in audit) and 'wall' in actual:
            improved,new_audit=wall_repair(rgba,axes,audit,measured)
            if all(face.get('passed') is not False for face in new_audit):
                rgba,audit=improved,new_audit
                detail={**detail,'status':'visual','method':'wall-foot reprojection; recheck face details and gutters'}
        if cell.get('pageMatte') and int(g,16)>=0xc8:
            shape['repairedMattePinholesPx4x']=repair_matte_pinholes(rgba)
        if item.get('clearWindowMatte'):
            shape['removedWindowMattePx4x']=clear_window_matte(rgba)
        source_holes=hole_count(reference)
        final_holes=hole_count(rgba[...,3]>=128)
        shape.update(edgePlan=edge,correctedOpenings=added,sourceHoles=source_holes,finalHoles=final_holes)
        row={'graphic':g}
        if int(g,16)>=0xc8:
            material='marble' if 'marble' in actual or '00F8'<=g<='0126' else (
                'wood' if 'wooden' in actual else 'plaster' if 'plaster' in actual else 'stone')
            row.update(surfaceMaterial=material,referenceAxes=item['referenceAxes'])
            shape['surfaceMaterial']=material
            if g<='00F7':
                match_stone_palette(rgba,original_array)
                shape['paletteBasis']='local source stone Lab medians, painted variation preserved'
        maps,face_normals=layers(rgba,row,shape)
    else:
        rgba,height_fit=fit_prop(master,(w,h),item['bbox'])
        if actual=='scroll' and g!='1F23':
            source_angle,aspect=orientation(original_array)
            if aspect>1.7:
                painted,_=orientation(rgba)
                if abs(painted-source_angle)>45:
                    mirrored,_=fit_prop(ImageOps.mirror(master),(w,h),item['bbox'])
                    mirrored_angle,_=orientation(mirrored)
                    if axis_error(mirrored_angle,source_angle)<axis_error(painted,source_angle):
                        rgba=mirrored
                rgba=align_roll(original_array,rgba)
        mask=rgba[...,3]>=128
        refbox=np.asarray(item['bbox'])*4
        box=np.asarray(Image.fromarray(rgba).getbbox())
        delta=(box-refbox)/4
        shape={'maskIoU':float(np.sum(solid&mask)/np.sum(solid|mask)),'boundedAspectCorrection':height_fit,
               'heightDeltaPx':float(delta[3]-delta[1]),'topDeltaPx':float(delta[1]),
               'bottomDeltaPx':float(delta[3]),'passed':all(abs(n)<=1.5 for n in (delta[3]-delta[1],delta[3],delta[1]))}
        family={'bowyer tools':'tools','sign':'sign','brazier':'brazier','pedestal':'pedestal','bedroll':'bedroll',
                'scroll':'scroll'}.get(actual,'bonework')
        maps={'albedo':rgba,**export.plausible_maps(rgba,family)}
        face_normals=[[0,1,0]]
        audit=[]
        detail={'status':'visual'}
        if g>='1B09':
            angle,aspect=orientation(original_array)
            other,_=orientation(rgba)
            if aspect>1.5:
                detail['dominantAxis']={'referenceDeg':angle,'candidateDeg':other,'errorDeg':axis_error(angle,other)}
    issues=[]
    if cell.get('pageMatte'):
        issues.append('Removed a pale generated page; inspect alpha, gaps and attachments')
    if cell['marginPx']<2:
        issues.append('Possible cropping at cell edge')
    if not shape['passed']:
        issues.append('Silhouette/Y differs from reference')
    if g in ANKH_ARCS and (master_components!=final_components or shape['sourceHoles']!=shape['finalHoles']):
        issues.append('Ankh connectivity or enclosed opening changed')
    if shape['maskIoU']<.66 and g not in {'0000','0001'}:
        issues.append('Low silhouette overlap')
    if detail['status']=='redo' or any(row.get('passed') is False for row in audit):
        issues.append('Interior lines need projection correction')
    if detail.get('dominantAxis',{}).get('errorDeg',0)>7:
        issues.append('Dominant part direction differs from reference')
    if shape.get('finalHoles',0)<shape.get('sourceHoles',0) and ('window' in actual or 'loop' in actual):
        issues.append('Original aperture missing')
    if shape.get('finalHoles',0)>shape.get('sourceHoles',0) and int(g,16)>=0xc8:
        issues.append('Opening added to the original silhouette')
    return maps, {'shape':shape,'internalDetail':detail,'faceAxes':audit,'issues':issues,'faceNormals':face_normals}


def check_maps(maps,size):
    assert set(maps)=={'albedo','normal','roughness','ao','faces'}
    for pixels in maps.values():
        assert list(pixels.shape[1::-1])==[SIZE*n for n in size]
    transparent=maps['albedo'][...,3]==0
    assert not maps['albedo'][transparent,:3].any()
    assert not maps['faces'][transparent].any()
    assert np.all(maps['normal'][transparent]==[128,128,255])
    assert np.all(maps['roughness'][transparent]==255) and np.all(maps['ao'][transparent]==255)


def comparison(graphics,items,result,path,*,dark=False):
    cols=5 if len(graphics)==10 else 3
    cw,ch=249,216
    background,foreground,warning=('#292c26','#f3e9d8','#f0c080') if dark else ('#e9e1d3','#26281e','#655039')
    board=Image.new('RGBA',(cols*cw,((len(graphics)+cols-1)//cols)*ch),background)
    draw=ImageDraw.Draw(board)
    font=ImageFont.load_default(size=14)
    for i,g in enumerate(graphics):
        x,y=i%cols*cw,i//cols*ch
        item=items[g]
        draw.text((x+5,y+6),f'{g}  {item["name"]}',font=font,fill=foreground)
        tile=[load(OUT/item['source'])]
        asset=result[g].get('channels',{}).get('albedo')
        tile.append(load(OUT/asset['file']) if asset else None)
        for j,image in enumerate(tile):
            w,h=item['size']
            if image is None:
                continue
            factor=min(115/w,160/h)
            size=tuple(max(1,round(n*factor)) for n in (w,h))
            board.alpha_composite(image.resize(size,Image.Resampling.NEAREST if j==0 else Image.Resampling.LANCZOS),
                                  (x+j*122+(120-size[0])//2,y+27))
        draw.text((x+5,y+190),'UO',font=font,fill=foreground)
        state=result[g]['status']
        draw.text((x+127,y+190),state,font=font,fill=warning if state=='redo' else foreground)
    board.convert('RGB').save(path)


def main():
    global OUT
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=OUT,help='Batch workspace with items and board plan')
    parser.add_argument('--dark-review',action='store_true',help='Generate a second comparison on a dark background')
    parser.add_argument('--retry',action='store_true',help='Try independently generated retry-NN artwork')
    parser.add_argument('--refresh',action='store_true',help='Reapply export and checks for the specified boards')
    parser.add_argument('--graphics',nargs='+',help='Refresh only the selected Graphic IDs')
    parser.add_argument('boards',nargs='*')
    args=parser.parse_args()
    OUT=args.output.resolve()
    items=read(OUT/'items.json')
    plan=read(OUT/'board-plan.json')
    selected=set(args.graphics or items)
    if selected-items.keys():
        parser.error('Unknown Graphic in --graphics')
    manifest=OUT/'manifest.json'
    result=read(manifest)['items'] if manifest.exists() else {g:{'status':'waiting for mother'} for g in items}
    for board,row in plan.items():
        if not selected.intersection(row['graphics']):
            continue
        file=OUT/'boards'/f'{board}.png'
        retry=OUT/'boards'/board.replace('board','retry',1)
        retry=retry.with_suffix('.png')
        variant=retry.with_name(board.replace('board','variant',1)+'.png')
        if args.retry and retry.is_file():
            file=retry
        if args.retry and variant.is_file():
            file=variant
        if not row.get('allowNeutralPage') and file!=OUT/'boards'/f'{board}.png' and (np.asarray(load(file))[...,3]<10).mean()<.14:
            if (np.asarray(load(OUT/'boards'/f'{board}.png'))[...,3]<10).mean()>=.14:
                file=OUT/'boards'/f'{board}.png'
        if not file.exists() or (args.boards and board not in args.boards):
            continue
        digest=export.digest(file)
        if not args.refresh and all(result[g].get('boardSha256')==digest for g in row['graphics']):
            continue
        try:
            cells=list(cut_board(file,row))
        except ValueError as error:
            for g in row['graphics']:
                result[g]={'status':'redo','issues':[str(error)],'boardSha256':digest}
            continue
        for g,master,cell in cells:
            if g not in selected:
                continue
            item=items[g]
            input_file=file
            if args.retry and (single:=OUT/'boards'/f'single-{g}.png').is_file():
                _,new_master,new_cell=next(cut_board(single,{'graphics':[g],'cols':1,'rows':1}))
                if new_master is not None:
                    input_file,master,cell=single,new_master,new_cell
            basis={'board':input_file.relative_to(OUT).as_posix(),'boardSha256':digest,
                   'motherSha256':export.digest(input_file) if input_file!=file else digest,'source':item['source'],
                   'originalSha256':item['sha256'],'sizePx':[4*n for n in item['size']],'anchorPx':item['anchor'],
                   'cell':cell}
            if master is None:
                result[g]={**basis,'status':'redo','issues':[cell['issue']]}
                continue
            try:
                maps,audit=propose(g,item,load(OUT/item['source']),master,cell)
                check_maps(maps,item['size'])
            except (AssertionError,ValueError,IndexError,cv2.error) as e:
                result[g]={**basis,'status':'redo','issues':[str(e) or type(e).__name__]}
                continue
            folder=OUT/'sprites'/g
            folder.mkdir(exist_ok=True)
            master.save(folder/f'{g}-master.png')
            channels={}
            for name,pixels in maps.items():
                path=folder/f'{g}-{name}.png'
                Image.fromarray(pixels).save(path)
                channels[name]={'file':path.relative_to(OUT).as_posix(),'sha256':export.digest(path)}
            visual_file=OUT/'visual-review.json'
            documented=read(visual_file).get(g) if visual_file.is_file() else None
            if documented and documented['mother']==input_file.name:
                audit['visualReview']=documented['note']
                if documented.get('scores'):
                    audit['visualScores']=documented['scores']
                if documented.get('matteVerified'):
                    audit['issues']=[issue for issue in audit['issues']
                                     if not issue.startswith('Removed a pale generated page')]
                if documented['returnForRedraw']:
                    audit['issues'].append(documented['note'])
            result[g]=json_values({**basis,**audit,'channels':channels,'status':'redo' if audit['issues'] else 'review'})
            export.write_json(folder/'meta.json',result[g])
        comparison(row['graphics'],items,result,OUT/'review'/f'{board}.png')
        if args.dark_review:
            comparison(row['graphics'],items,result,OUT/'review'/f'{board}-dark.png',dark=True)
        print(board,dict(Counter(result[g]['status'] for g in row['graphics'])),flush=True)
        export.write_json(manifest,{'source':'local UO art.mul/artidx.mul only','items':result})
    counts=dict(Counter(v['status'] for v in result.values()))
    export.write_json(manifest,{'source':'local UO art.mul/artidx.mul only','counts':counts,'items':result})
    html=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>SkaraHD 独立重制</title>',
          '<style>body{margin:24px auto;max-width:1260px;background:#2b2e26;color:#eee5d4;font:16px system-ui}img{max-width:100%}a{color:#ebbe7a}h2{margin-top:24px}</style>',
          '<h1>SkaraHD 独立重制</h1><p>左侧原图，右侧新生成。Review 表示待看图，Redo 表示仍需返工。</p><p><a href="manifest.json">清单</a> · <a href="prompts.json">首轮提示词</a> · <a href="retry-prompts.json">重绘提示词</a></p>']
    if (OUT/'review'/'ankh-0002-0005.png').is_file():
        html.append('<p><a href="review/ankh-0002-0005.png">Ankh 0x0002–0x0005 撕裂复查对照</a></p>')
    if (OUT/'review'/'plain-panels-cave-00b2-00b3-00c4.png').is_file():
        html.append('<p><a href="review/plain-panels-cave-00b2-00b3-00c4.png">素面木板与洞口岩壁修订对照</a></p>')
    for board,row in plan.items():
        if (OUT/'review'/f'{board}.png').is_file():
            html.append(f'<h2>{row["graphics"][0]}–{row["graphics"][-1]}</h2>')
            if (OUT/'review'/f'{board}-dark.png').is_file():
                html.append(f'<p><a href="review/{board}-dark.png">深底对照</a></p>')
            html.append(f'<img loading="lazy" src="review/{board}.png" alt="{board} 原版与高清候选对照">')
    (OUT/'index.html').write_text('\n'.join(html+['</html>']))
    print(counts)


if __name__=='__main__':
    main()
