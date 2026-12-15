"""Measure sprite projection, then resample the painted surface through matched edge landmarks."""
import math

import cv2
import numpy as np

CORNERS={'0006','0010','0014','001A','0024','002D'}
POSTS={'0009','0013','0017','001D','0027','0030'}
FREEFORM={'0002','0003','0004','0005','0028','0029','002A','002B','002C'}
PART_EDGES={
    '0002':[('crossbar underside',1,.17,.38),('upper hook',0,.59,.90)],
    '0003':[('crossbar underside',1,.46,.90),('upper hook',0,.15,.38)],
    '0004':[('crossbar underside',1,.14,.40),('upper hook',0,.61,.90)],
    '0005':[('crossbar',0,.62,.89),('upper hook',0,.13,.42)],
    '0028':[('left arch branch',0,.20,.44),('right arch branch',0,.58,.85)],
    '0029':[('arch shoulder',0,.41,.83)],
    '002A':[('arch shoulder',0,.15,.79)],
    '002B':[('arch crown',0,.12,.78)],
    '002C':[('arch crown',0,.21,.86)],
}
SCALE=4
HEIGHT_TOLERANCE=1.5
POSITION_TOLERANCE=1.5


def bounds(mask):
    y,x=np.nonzero(mask)
    return int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)


def profiles(mask,box,nodes):
    x0,y0,x1,y1=box
    cropped=mask[y0:y1,x0:x1]
    valid=np.flatnonzero(cropped.any(axis=0))
    first=np.argmax(cropped[:,valid],axis=0)
    last=len(cropped)-np.argmax(cropped[::-1,valid],axis=0)
    columns=(valid+.5)/(x1-x0)
    return np.interp(nodes,columns,first),np.interp(nodes,columns,last)


def design_nodes(graphic):
    if graphic in POSTS:
        return np.array([0,.12,.27,.41,.50,.59,.73,.88,1])
    if graphic in CORNERS or graphic in FREEFORM:
        return np.array([0,.075,.17,.30,.42,.50,.58,.70,.83,.925,1])
    return np.array([0,.10,.25,.50,.75,.90,1])


def edge_bands(graphic):
    if graphic in PART_EDGES:
        return PART_EDGES[graphic]
    if graphic=='0024':
        return [('top-left',0,.19,.44),('top-right',0,.56,.83)]
    if graphic in POSTS|CORNERS:
        return [('top-left',0,.15,.40),('top-right',0,.60,.85)]
    return [('top',0,.18,.82),('foot',1,.18,.82)]


def measures(mask,graphic):
    box=bounds(mask)
    edges={}
    width=box[2]-box[0]
    for name,idx,start,end in edge_bands(graphic):
        run=np.linspace(start,end,11)
        edge=profiles(mask,box,run)[idx]
        slope=float(np.polyfit(run*width,edge,1)[0])
        degrees=math.degrees(math.atan(slope))
        edges[name]={'angleDeg':round(degrees,3),'slope':slope,'runPx':float((end-start)*width)}
    return box,edges


def evaluate(reference,output,graphic):
    refbox,ref=measures(reference,graphic)
    outbox,new=measures(output,graphic)
    deltas=np.asarray(outbox)-np.asarray(refbox)
    refheight=refbox[3]-refbox[1]
    resultheight=outbox[3]-outbox[1]
    edges=[]
    for name,r in ref.items():
        n=new[name]
        residual=abs(n['slope']-r['slope'])*r['runPx']/SCALE
        delta=abs(n['angleDeg']-r['angleDeg'])
        # On very narrow slopes one source pixel causes a large change in degrees.
        passed=delta<=5.0 or (r['runPx']/SCALE<11 and residual<=1.25)
        edges.append({'edge':name,'referenceDeg':r['angleDeg'],'candidateDeg':n['angleDeg'],
                      'deltaDeg':round(delta,3),'yResidualAtEdgeEndPx':round(residual,3),'passed':passed})
    height_delta=(resultheight-refheight)/SCALE
    return {'originalBox4x':refbox,'candidateBox4x':outbox,'originalHeightPx':refheight/SCALE,
            'candidateHeightPx':resultheight/SCALE,'heightDeltaPx':height_delta,
            'topDeltaPx':float(deltas[1]/SCALE),'bottomDeltaPx':float(deltas[3]/SCALE),
            'edges':edges,'angleMethod':'annotated part-edge bands' if graphic in PART_EDGES else 'straight edge bands',
            'passed':bool(abs(height_delta)<=HEIGHT_TOLERANCE and max(abs(deltas[[1,3]]))/SCALE<=POSITION_TOLERANCE
                          and all(e['passed'] for e in edges))}


def remap(master,reference,graphic,strength=1.,vertical=(1.,0.),edge_width=.13):
    """Use the original for feature positions. Every output RGBA sample comes from the painting."""
    source=np.asarray(master.convert('RGBa'))
    painted=source[...,3]>=128
    sx0,sy0,sx1,sy1=bounds(painted)
    tx0,ty0,tx1,ty1=bounds(reference)
    sw,sh=sx1-sx0,sy1-sy0
    tw,th=tx1-tx0,ty1-ty0
    nodes=design_nodes(graphic)
    src_top,src_bottom=profiles(painted,(sx0,sy0,sx1,sy1),nodes)
    dst_top,dst_bottom=profiles(reference,(tx0,ty0,tx1,ty1),nodes)
    dst_top=dst_top*strength+(src_top*th/sh)*(1-strength)
    dst_bottom=dst_bottom*strength+(src_bottom*th/sh)*(1-strength)
    # Preserve an authored interior where the cropped silhouettes have little overlap.
    middle=(dst_top+dst_bottom)/2
    span=np.clip(dst_bottom-dst_top,(src_bottom-src_top)*th/sh*.53,(src_bottom-src_top)*th/sh*2.0)
    dst_top,dst_bottom=middle-span*.5,middle+span*.5
    h,w=reference.shape
    yy,xx=np.indices((h,w),dtype=np.float32)
    yy=(yy+.5-vertical[1])/vertical[0]-.5
    tx=(xx[0]+.5-tx0)/tw
    top=np.interp(tx,nodes,dst_top)
    bottom=np.interp(tx,nodes,dst_bottom)
    original_top=np.interp(tx,nodes,src_top)
    original_bottom=np.interp(tx,nodes,src_bottom)
    edge_blend=np.clip(np.minimum(tx,1-tx)/edge_width,0,1)
    edge_blend=edge_blend*edge_blend*(3-2*edge_blend)
    top=edge_blend*top+(1-edge_blend)*original_top*th/sh
    bottom=edge_blend*bottom+(1-edge_blend)*original_bottom*th/sh
    fy=(yy+.5-ty0-top)/np.maximum(bottom-top,.1)
    mapped_y=(sy0-.5+original_top+fy*(original_bottom-original_top)).astype(np.float32)
    mapped_x=np.broadcast_to(sx0-.5+tx*sw,(h,w)).astype(np.float32)
    rgba=cv2.remap(source,mapped_x,mapped_y,cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_CONSTANT)
    opacity=rgba[...,3].astype(np.float32)
    rgb=rgba[...,:3].astype(np.float32)*255/np.maximum(opacity[...,None],1)
    rgba[...,:3]=np.uint8(np.clip(np.rint(rgb),0,255))
    visible=opacity>=128
    visible&=(tx>=0)&(tx<=1)
    rgba[~visible]=0
    rgba[...,3]=np.uint8(visible)*255
    return rgba


def fit(master,reference,graphic,refine=False):
    best=None
    for strength in (1.17,1.,.90,.82,.73,.64,.55,.46,.28,.12,0.):
        rgba=remap(master,reference,graphic,strength)
        alpha=rgba[...,3]>0
        result=evaluate(reference,alpha,graphic)
        overlap=float(np.count_nonzero(reference&alpha)/np.count_nonzero(reference|alpha))
        rank=(result['passed'],overlap-.025*strength-.012*abs(result['heightDeltaPx']))
        if best is None or rank>best[0]:
            best=rank,rgba,result,strength,overlap
    if refine and not best[2]['passed']:
        for edge_width in (.07,.13,.22):
            for strength in (0.,.36,.68,.91,1.13,1.32,1.55):
                probe=remap(master,reference,graphic,strength,edge_width=edge_width)
                result=evaluate(reference,probe[...,3]>0,graphic)
                start=result['candidateBox4x'][1]
                end=result['candidateBox4x'][3]
                target_start=result['originalBox4x'][1]
                target_end=result['originalBox4x'][3]
                ratio=(target_end-target_start)/(end-start)
                translation=target_start-start*ratio
                rgba=remap(master,reference,graphic,strength,(ratio,translation),edge_width)
                alpha=rgba[...,3]>0
                result=evaluate(reference,alpha,graphic)
                overlap=float(np.count_nonzero(reference&alpha)/np.count_nonzero(reference|alpha))
                rank=(result['passed'],overlap-.025*strength-.012*abs(result['heightDeltaPx']))
                if rank>best[0]:
                    best=rank,rgba,{**result,'heightRefit':[ratio,translation]},strength,overlap
    return best[1],{**best[2],'landmarkBlend':best[3],'maskIoU':round(best[4],4)}
