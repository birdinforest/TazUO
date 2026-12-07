"""Measure structural lines per face and correct their projection within the painted silhouette."""
from dataclasses import dataclass
import math

import cv2
import numpy as np

ANGLE_LIMIT=5.0
END_LIMIT=1.25
SHORT_RUN=11
LSD=cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD)


@dataclass
class Face:
    x0:int
    x1:int
    slope:float|None
    name:str
    top_fraction:float=.14
    bottom_fraction:float=.88
    seam:int|None=None


CURVED={'0002','0003','0004','0005','0028','0029','002A','002B','002C','0045','0046','0047','0048','0049',
        '006D','006E','006F','0070','0071','007A','007B','007C','007D','007E','007F',
        '0086','0087','008A','008B','00C6'}
POSTS={'0009','0013','0017','001D','0027','0030','0036','0040','0044','005A','0062','0066','0067','0068','006C',
       '0077','0080','0081','0082','0083','0084','0085','008C','008D','008E','008F','0093','009D','00A9','00B1','00C0'}
CONVEX_MASONRY={'0072','0073','0074','0075','0076','00C5'}
BATTLEMENTS=CONVEX_MASONRY-{'00C5'}


def bbox(mask):
    yy,xx=np.nonzero(mask)
    return int(xx.min()),int(yy.min()),int(xx.max())+1,int(yy.max())+1


def boundary(mask,xs):
    first=[]
    last=[]
    for x in xs:
        y=np.flatnonzero(mask[:,x])
        first.append(y[0] if len(y) else np.nan)
        last.append(y[-1]+1 if len(y) else np.nan)
    return np.array((first,last))


def outline_axes(rgba):
    mask = rgba[...,3]>=128
    left,_,right,_ = bbox(mask)
    x = np.arange(left,right,4)
    foot = boundary(mask,x)[1]
    result = []
    for sign in (-1,1):
        # Test a consistent foot segment. Canceling the expected slope binds
        # the fit to one facet instead of averaging the two at the join.
        level = foot-sign*x
        best = None
        for start in range(len(x)-4):
            end = start+5
            while end <= len(x) and np.ptp(level[start:end]) <= 6:
                end += 1
            stop = end-1
            if stop-start < 5:
                continue
            xs, ys = x[start:stop], foot[start:stop]
            slope, intercept = np.polyfit(xs,ys,1)
            if abs(slope-sign)>.22:
                continue
            if best is None or len(xs)>best[0]:
                best = len(xs), xs, slope, intercept
        if best:
            _,xs,slope,intercept = best
            result.append({'startX':int(xs[0]), 'endX':int(xs[-1]), 'slope':float(slope),
                           'line':[[int(v),round(float(slope*v+intercept),2)] for v in (xs[0],xs[-1])]})
    return result



def edge_axis(mask,left,right):
    if right-left<9:
        return None
    xs=np.rint(np.linspace(left+(.12*(right-left)),right-1-(.12*(right-left)),17)).astype(int)
    results=[]
    for ys in boundary(mask,xs):
        good=np.isfinite(ys)
        if good.sum()<7:
            continue
        a,b=np.polyfit(xs[good],ys[good],1)
        smooth=float(np.median(abs(ys[good]-(a*xs[good]+b))))
        results.append((smooth,float(a)))
    if not results:
        return None
    smooth,a=min(results)
    if smooth>max(3.,(right-left)*.065) or abs(a)>1.9:
        return None
    return a


def planes(mask,graphic,name):
    left,top,right,bottom=bbox(mask)
    w=right-left
    h=bottom-top
    if graphic in ('0000','0001','00C4'):
        return [],'flat debug label or natural cliff'
    if graphic in CURVED:
        return [],'curved and faceted carving; cross-face line detector is not applicable'
    if graphic in POSTS or any(part in name.split() for part in ('post','pillar','column')):
        return [],'post shaft and top cap reviewed independently'
    if w<24 or w/h<.12:
        return [],'no reliably measurable cross-face line on narrow post'
    if name in ('bone pile','skeleton','bone','spine','jaw bone','pelvis bone','rib cage','bone shards','skeleton with meat','scroll','bowyer tools','brazier','bedroll','sign','pedestal'):
        return [],'non-architectural prop requires a feature-specific review'
    if graphic in {'0090','009A'}:
        split=(left+right)//2
        return [Face(left,left+round(w*.31),1.,'left logs',.16,.89,split),
                Face(right-round(w*.31),right,-1.,'right logs',.16,.89,split)],None
    if graphic in {'0096','0097','00A0','00A1'}:
        wing_right=graphic in {'0096','00A0'}
        bounds=(left+round(w*.54),right) if wing_right else (left,right-round(w*.54))
        return [Face(*bounds,(-1. if wing_right else 1.),'log wing',.12,.88)],None
    if graphic in CONVEX_MASONRY:
        # The rising edge of a battlement is the coping, not a brick
        # course. The two footprint edges give the axes of the actual walls.
        columns=np.arange(left+round(w*.32),left+round(w*.68))
        foot=boundary(mask,columns)[1]
        seam=round(float(np.median(columns[foot>=np.nanmax(foot)-3])))
        return [Face(left,seam,1.,'left masonry',.23,.91,seam),
                Face(seam,right,-1.,'right masonry',.23,.91,seam)],None
    # A corner has an inward V in the outline. Require both outlines to
    # support it, so an arch's interior opening cannot be mistaken for a seam.
    x=(left+np.array([.12,.32,.5,.68,.88])*(w-1)).astype(int)
    edge=boundary(mask,x)
    topdepth=min(edge[0,2]-edge[0,0],edge[0,2]-edge[0,-1])
    footdepth=min(edge[1,2]-edge[1,0],edge[1,2]-edge[1,-1])
    corners=topdepth>w*.10 and footdepth>w*.08
    if corners:
        choices=np.arange(left+round(w*.38),left+round(w*.62))
        top_edge=boundary(mask,choices)[0]
        foot_edge=boundary(mask,choices)[1]
        seam=int(choices[np.nanargmax(cv2.GaussianBlur((top_edge+foot_edge).astype(np.float32).reshape(1,-1),(5,1),0)[0])])
        bounds=[(left,seam,'left'),(seam,right,'right')]
    else:
        bounds=[(left,right,'front')]
    return [Face(x0,x1,edge_axis(mask,x0,x1),side,
                 .24 if h/w<1.65 else .12,.89,seam if corners else None)
            for x0,x1,side in bounds],None


def segments(rgba):
    mask=rgba[...,3]>=128
    grey=cv2.cvtColor(rgba[...,:3],cv2.COLOR_RGB2GRAY)
    contrast=cv2.createCLAHE(clipLimit=1.7,tileGridSize=(7,7)).apply(grey)
    distance=cv2.distanceTransform(np.uint8(mask),cv2.DIST_L2,5)
    lines=LSD.detect(cv2.GaussianBlur(contrast,(0,0),.8))[0]
    if lines is None:
        return []
    out=[]
    for x1,y1,x2,y2 in lines[:,0,:]:
        if x1>x2:
            x1,y1,x2,y2=x2,y2,x1,y1
        dx=x2-x1
        dy=y2-y1
        if dx<7 or abs(dy)>1.9*dx:
            continue
        xs=np.clip(np.rint(np.linspace(x1,x2,7)).astype(int),0,mask.shape[1]-1)
        ys=np.clip(np.rint(np.linspace(y1,y2,7)).astype(int),0,mask.shape[0]-1)
        if (distance[ys,xs]>=3).sum()<6:
            continue
        out.append((float(x1),float(y1),float(x2),float(y2),math.degrees(math.atan2(dy,dx)),float(dx)))
    return out


def estimate(lines,face,mask,expected=None,relaxed=False):
    w=face.x1-face.x0
    within=[]
    for line in lines:
        x0,y0,x1,y1,_,length=line
        if x0<face.x0+1 or x1>=face.x1-1 or length<max(7,w*.095):
            continue
        xs=np.rint(np.linspace(x0,x1,3)).astype(int)
        vertices=boundary(mask,xs)
        yy=np.array([y0,(y0+y1)*.5,y1])
        band=(yy-vertices[0])/np.maximum(vertices[1]-vertices[0],1.)
        if np.all((band>=face.top_fraction)&(band<=face.bottom_fraction)):
            within.append(line)
    if expected is not None:
        aligned=[l for l in within if abs(l[4]-expected)<=(34 if relaxed else 20)]
        if len(aligned)>=2 and sum(l[5] for l in aligned)>=w*.27:
            within=aligned
        elif not relaxed:
            return None
    if len(within)<2:
        return None
    data=np.array(within)
    degrees=data[:,4]
    weights=data[:,5]**1.65
    grid=np.arange(-62,63,.75)
    support=np.exp(-.5*((grid[:,None]-degrees)/5)**2)@weights
    angle=grid[np.argmax(support)]
    near=np.abs(degrees-angle)<=7
    selected=data[near]
    if len(selected)<2 or selected[:,5].sum()<w*.24:
        return None
    # Distinct locations matter more than repeatedly detecting one thick frame.
    if np.ptp((selected[:,1]+selected[:,3])/2)<max(4,w*.075):
        return None
    estimate=float(np.average(degrees[near],weights=weights[near]))
    return {'angleDeg':round(estimate,3),'segments':len(selected),
            'meanRun4x':round(float(np.mean(selected[:,5])),2),
            'basis':[[round(float(v),1) for v in r[:4]] for r in selected[np.argsort(selected[:,5])[-3:]]]}


def footprint_axis(mask,face):
    width=face.x1-face.x0
    x=np.linspace(face.x0+width*.15,face.x1-width*.15,16).astype(int)
    y=boundary(mask,x)[1]
    slope,offset=np.polyfit(x,y,1)
    return {'angleDeg':round(math.degrees(math.atan(slope)),3),'segments':1,
            'meanRun4x':float(np.ptp(x)),
            'basis':[[int(x[0]),round(slope*x[0]+offset,1),
                      int(x[-1]),round(slope*x[-1]+offset,1)]]}


def audit(original,rgba,graphic,name):
    original_mask=original[...,3]>=128
    hd_mask=rgba[...,3]>=128
    if not original_mask.any() or not hd_mask.any():
        return {'faces':[],'classification':'transparent image; no structural lines'}
    surfaces,reason=planes(original_mask,graphic,name)
    # Bind plain walls to a continuous edge on each wall face. Footprint
    # fitting keeps turn edges and narrow returns out of the main-face slope.
    axes={}
    if name in {'wooden wall','stone wall','brick wall','window','arrow loop','metal wall','marble wall','secret door','plaster wall'}:
        reference_axes=[axis for axis in outline_axes(original) if axis['endX']-axis['startX']>=36]
        if reference_axes:
            reference_axes.sort(key=lambda axis:axis['startX'])
            seam=None
            if len(reference_axes)==2:
                seam=(reference_axes[0]['endX']+reference_axes[1]['startX'])//2
            surfaces=[]
            for index,axis in enumerate(reference_axes):
                name_for_face=f'wall face {index+1}'
                span=axis['endX']-axis['startX']
                top_band=.20 if span<44 else .24
                surfaces.append(Face(axis['startX'],axis['endX']+1,axis['slope'],name_for_face,top_band,.91,seam))
                axes[name_for_face]=axis
            reason=None
    original_lines=segments(original)
    hd_lines=segments(rgba)
    rows=[]
    for face in surfaces:
        expected=math.degrees(math.atan(face.slope)) if face.slope is not None else None
        target=estimate(original_lines,face,original_mask,expected)
        if face.name in axes:
            axis=axes[face.name]
            target={'angleDeg':round(expected,3),'segments':1,
                    'meanRun4x':axis['endX']-axis['startX'],
                    'basis':[[*axis['line'][0],*axis['line'][1]]]}
            method='footprint edge of the same wall plane'
        elif graphic in CONVEX_MASONRY:
            target=footprint_axis(original_mask,face)
            method='footprint edge of the same masonry plane'
        elif target is None and expected is not None and abs(expected)>=12:
            target={'angleDeg':round(expected,3),'segments':0,'meanRun4x':round((face.x1-face.x0)*.5,1),'basis':[]}
            method='matching reference face axis'
        elif target:
            method='reference interior line segments'
        else:
            method='reference plane indeterminate'
        measured=estimate(hd_lines,face,hd_mask,expected,relaxed=True)
        result={'face':face.name,'x4x':[face.x0,face.x1],
                'reference':target,'candidate':measured,'referenceMethod':method,'joinX4x':face.seam}
        if target and measured:
            delta=abs(measured['angleDeg']-target['angleDeg'])
            # A measured trim fragment and a reference foot can span different
            # lengths. Compare their endpoint deviation over the shared run.
            run=(min(target['meanRun4x'],measured['meanRun4x']) if face.name in axes
                 else max(target['meanRun4x'],measured['meanRun4x']))/4
            residual=abs(math.tan(math.radians(measured['angleDeg']))-math.tan(math.radians(target['angleDeg'])))*run
            result.update(deltaDeg=round(delta,3),endResidualPx=round(residual,3),
                          passed=delta<=ANGLE_LIMIT or (run<SHORT_RUN and residual<=END_LIMIT))
        rows.append(result)
    return {'faces':rows,'classification':reason or 'structural line assessment'}


def warp(rgba,report,factor):
    h,w=rgba.shape[:2]
    y,x=np.indices((h,w),dtype=np.float32)
    shift=np.zeros_like(y)
    alpha=rgba[...,3]>=128
    distance=cv2.distanceTransform(np.uint8(alpha),cv2.DIST_L2,5)
    for face in report['faces']:
        if face.get('passed',True):
            continue
        x0,x1=face['x4x']
        old=math.tan(math.radians(face['candidate']['angleDeg']))
        new=math.tan(math.radians(face['reference']['angleDeg']))
        center=face.get('joinX4x') or (x0+x1-1)/2
        width=x1-x0
        diff=np.clip(new-old,-1.35,1.35)
        shift+=((x>=x0)&(x<x1))*(x-center)*diff*factor
    # Start with a planar shear, then shorten only samples that would leave
    # the actual alpha span or cross a window aperture. Straight features in
    # the main face stay straight without a wide non-linear edge transition.
    ratio=np.clip((distance-1)/np.maximum(2,np.abs(shift)*.72),0,1)
    proposed=np.rint(y-shift*ratio).astype(int)
    proposed=np.clip(proposed,0,h-1)
    reachable=alpha[proposed,x.astype(int)]
    ratio=np.where(reachable,ratio,ratio*.30)
    source=np.asarray(cv2.remap(rgba[...,:3],x,y-shift*ratio,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE))
    out=np.dstack((source,rgba[...,3])).copy()
    out[rgba[...,3]==0,:3]=0
    return out


def paint_battlement(original,rgba,graphic,name):
    """Lay staggered stone courses in wall coordinates on the existing silhouette."""
    alpha=rgba[...,3]
    mask=alpha>=128
    faces,_=planes(original[...,3]>=128,graphic,name)
    seam=faces[0].seam
    y,x=np.indices(mask.shape,dtype=np.float32)
    dx=x-seam
    shaft=y+np.abs(dx)
    foot=float(np.percentile(shaft[mask],98))
    course_height=35
    stone_width=32
    course=(foot-shaft)/course_height
    row=np.floor(course).astype(int)
    along=np.abs(dx)/stone_width+(row%2)*.5
    stone=np.floor(along).astype(int)
    noise=np.random.default_rng(int(graphic,16))
    tiles=noise.uniform(-13,13,(2,64,64))
    face=(x>=seam).astype(int)
    shade=tiles[face,row%64,stone%64]+np.where(face==0,13,-7)
    # Do not put a vertical mortar joint on the shared corner.
    d_course=(course-row)*course_height
    d_joint=(along-stone)*stone_width
    joint=np.where(np.abs(dx)>3,np.minimum(d_joint,stone_width-d_joint),10)
    mortar=np.minimum(np.minimum(d_course,course_height-d_course)/1.4,joint)
    bevel=np.clip((mortar-1)/2.5,0,1)
    flecks=noise.normal(0,1,mask.shape).astype(np.float32)
    grain=4*flecks+8*cv2.GaussianBlur(flecks,(0,0),2)*7
    moss=cv2.GaussianBlur(flecks,(0,0),4)
    moss=np.maximum(0,moss-.025)*110
    ashlar=np.array([111,111,100])+shade[...,None]+grain[...,None]+moss[...,None]*[.25,1.,-.45]
    bevel_light=np.where((d_course>course_height-5)&(d_course<course_height-2),12,0)
    ashlar+=bevel_light[...,None]
    mortar_rgb=np.array([54,54,46])+shade[...,None]*.32+grain[...,None]*.35
    painted=mortar_rgb+(ashlar-mortar_rgb)*bevel[...,None]
    # Keep the coping and silhouette paint. Use the new courses wherever both
    # walls have height, with a small transition under the top coping.
    top,_=boundary(mask,np.arange(mask.shape[1]))
    depth=y-top[None,:]
    cap=np.clip((depth-6)/8,0,1)
    cap=np.nan_to_num(cap)*mask
    rgb=rgba[...,:3]+(painted-rgba[...,:3])*cap[...,None]
    result=np.dstack((np.uint8(np.clip(rgb,0,255)),alpha))
    result[alpha==0]=0
    return result


def score(report):
    failed=[(r['deltaDeg'],r['endResidualPx']) for r in report['faces'] if r.get('passed') is False]
    checked=sum('passed' in r for r in report['faces'])
    return (-len(failed),checked,-sum(d for d,_ in failed),-sum(y for _,y in failed))


def correct(original,rgba,graphic,name):
    before=audit(original,rgba,graphic,name)
    if graphic in BATTLEMENTS and before['faces']:
        repainted=paint_battlement(original,rgba,graphic,name)
        after=audit(original,repainted,graphic,name)
        return repainted,{'before':before,'after':after,'warpFactor':0,'method':'repainted masonry courses',
                          'authoredCourseAngleDeg':[45,-45]}
    best=rgba,before,0
    if any(r.get('passed') is False for r in before['faces']):
        for factor in (1.,.67,1.33,1.65,.42):
            candidate=warp(rgba,before,factor)
            result=audit(original,candidate,graphic,name)
            # A disappeared line is not a passing angle.
            if not all('passed' not in a or 'passed' in b for a,b in zip(before['faces'],result['faces'],strict=True)):
                continue
            if score(result)>score(best[1]):
                best=candidate,result,factor
    return best[0],{'before':before,'after':best[1],'warpFactor':best[2]}


def status(report):
    faces=report['faces']
    if any(face.get('passed') is False for face in faces):
        return 'redo'
    if faces and all(face.get('passed') is True for face in faces):
        return 'pass'
    if any(face.get('passed') is True for face in faces):
        return 'partial'
    return 'inconclusive'
