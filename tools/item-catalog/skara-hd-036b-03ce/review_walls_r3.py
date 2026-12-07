"""Stage revised plaster, arch and rubble artwork for an independent join audit."""
from argparse import ArgumentParser
from collections import defaultdict
from copy import deepcopy
from shutil import copy2

import cv2
import numpy as np
from PIL import Image, ImageOps

from batch_prepare import OUT, read, write
from finish_masters import channels, openings, seams
from review_walls import (
    SCALE, describe_cell, digest, horizontal_profile, rasterize,
    refine_joints, rgba, sample_master, samples,
)
import review_walls

REVIEW = OUT / "review/revision-3"
STAGE = REVIEW / "plaster-rubble-staged"


def cell_art(board, spec):
    image = np.array(rgba(board))
    # Remove ImageGen's semiopaque studio matte before detecting cells; use the
    # native board unchanged for all work with a true isolated background.
    threshold = spec.get("matteThreshold", 128)
    image[image[..., 3] < threshold] = 0
    if threshold > 128:
        image[image[..., 3] >= threshold, 3] = 255
    cols, rows = spec["grid"]
    alpha = image[...,3] >= 128
    xs,ys = seams(alpha.sum(axis=0),cols),seams(alpha.sum(axis=1),rows)
    row,col = divmod(spec["slot"],cols)
    frame = [xs[col],ys[row],xs[col+1],ys[row+1]]
    cell = Image.fromarray(image).crop(frame)
    _,_,master,crop = describe_cell(ImageOps.expand(cell,border=5), (1,1), 0)
    return cell,frame,master,[value-5 for value in crop]


def texture_layers(pixels, edge_cap, edge_foot, source_side):
    """Estimate material transitions above/below the painted plaster panel."""
    alpha = pixels[..., 3] >= 128
    spans = np.flatnonzero(alpha.any(axis=0) & source_side)
    inset = int(len(spans) * .27)
    spans = spans[inset:-inset]
    samples_above = np.arange(3, max(12, int(np.median(edge_foot[spans] - edge_cap[spans]) * .29)))
    samples_below = np.arange(3, max(12, int(np.median(edge_foot[spans] - edge_cap[spans]) * .23)))
    luminance = pixels[..., :3].astype(float) @ np.array([.21, .72, .07])

    def best(depth, cap, start, weight):
        base = (edge_cap if cap else edge_foot)[spans].astype(int)
        rows = base[None, :] + depth[:, None] * (1 if cap else -1)
        values = np.median(luminance[rows.clip(0, pixels.shape[0] - 1), spans], axis=1)
        smooth = cv2.GaussianBlur(values.astype("float32")[None, :], (7, 1), 1.4)[0]
        curve = np.gradient(smooth)
        score = curve - weight * abs(depth - start)
        return int(depth[score.argmax()])

    height = np.median(edge_foot[spans] - edge_cap[spans])
    return best(samples_above, True, height * .12, .055), best(samples_below, False, height * .09, .055)


def timber_rails(result,pixels,native_x,native_top,native_base,cap_paint,foot_paint,
                 x,y4,cap,foot,east,corner,left,right,*,separate_planes=False):
    """Sample newly painted wood onto independent top, front and return planes."""
    cap_run=np.where(east,x-4,39-x)*SCALE
    top_to_front=np.clip((cap_run+7*SCALE)-cap,2*SCALE,7*SCALE)
    fascia=np.maximum(cap_run+18*SCALE,cap+9*SCALE)
    sill=foot-8*SCALE
    if separate_planes:
        top_to_front=np.full_like(cap,5*SCALE)
        fascia=cap+18*SCALE
    visible=result[...,3]>=128
    # Isolate a stable region of the painted wood. The band limits and
    # illumination break all share the wall's true projection, including ends.
    native_top_fraction=np.clip((y4-cap)/top_to_front,0,1)
    native_fascia_fraction=np.clip((y4-cap-top_to_front)/np.maximum(fascia-cap-top_to_front,1),0,1)
    on_top = (y4<cap+top_to_front)
    source_v=np.where(on_top,native_top+1.6+native_top_fraction*np.maximum(cap_paint*.29-2,1),
                      native_top+cap_paint*.30+native_fascia_fraction*np.maximum(cap_paint*.50,1))
    if separate_planes:
        source_v=np.where(on_top,native_top+2+native_top_fraction*np.maximum(cap_paint*.20,1),
                          native_top+2+cap_paint*.19+native_fascia_fraction*np.maximum(cap_paint*.21,1))
    from_cap=sample_master(pixels,native_x,source_v)
    foot_fraction=np.clip((foot-y4)/np.maximum(foot-sill,1),0,1)
    sill_depth=.42 if separate_planes else .78
    from_sill=sample_master(pixels,native_x,native_base-2-foot_fraction*np.maximum(foot_paint*sill_depth,1))
    for asset, mask, tint, target in (
        (from_cap,on_top, [20,15,6], [135,96,63]),
        (from_cap,(y4>=cap+top_to_front)&(y4<fascia), [-5,-8,-9], [84,58,40]),
        (from_sill,y4>=sill,[-5,-8,-9],[80,53,35]),
    ):
        mask=mask&visible&(asset[...,3]>=128)
        color=asset[mask,:3].astype(float)
        center=np.median(color,axis=0)
        if len(color):
            minimum,maximum=(-55,55) if separate_planes else (tint,np.array(tint)+40)
            shift=np.clip(np.array(target)-center,minimum,maximum)
            result[mask,:3]=np.uint8(np.rint(np.clip(color+shift,0,255)))
    # A far edge is an actual end face. Shade only its wood and preserve the
    # reference geometry and hand-painted plaster as it runs into the timber.
    edge_span=np.where(east,x-left,right-x)
    if corner:
        edge_span=np.where(east,x,right-x)
    shade=visible&(edge_span<1.1)&((y4<sill)&(y4>=fascia))
    result[shade,:3]=np.uint8(result[shade,:3]*.94)


def project_plaster_faces(result, pixels, native_limits, shared_edges, panel_limits, corner):
    """Map complete planar faces so painted braces remain straight under reprojection."""
    source_start, source_middle, source_end, native_top, native_bottom = native_limits
    inner_cap, inner_foot, painted = shared_edges
    left, right, width = panel_limits
    y, x = np.indices(result.shape[:2], dtype=np.float32)
    planes = [("east",left*SCALE,22*SCALE,source_start,source_middle),
              ("west",22*SCALE,right*SCALE-1,source_middle,source_end)] if corner else [
               (next(iter(painted)),left*SCALE,right*SCALE-1,source_start,source_end)]
    for name, x0, x1, u0, u1 in planes:
        # Ignore outside bevel and end-post pixels when measuring the rail's slope.
        u = np.arange(np.ceil(u0),np.floor(u1)).astype(int)
        margin = max(2,len(u)//6)
        u = u[margin:-margin]
        if len(u)<3:
            continue
        cap,foot=painted[name]
        top=np.polyval(np.polyfit(u,native_top[u],1),[u0,u1])+cap
        bottom=np.polyval(np.polyfit(u,native_bottom[u],1),[u0,u1])-foot
        # The trim is projected separately. Use interior plaster past the
        # hand-painted bevel to keep trim from appearing a second time.
        inset=np.maximum(2,(bottom-top)*.055)
        top+=inset
        bottom-=inset
        l,r=int(x0),min(width-1,int(x1))
        xy=np.float32([[l,inner_cap[0,l]],[r,inner_cap[0,r]],
                       [r,inner_foot[0,r]],[l,inner_foot[0,l]]])
        uv=np.float32([[u0,top[0]],[u1,top[1]],[u1,bottom[1]],[u0,bottom[0]]])
        matrix=cv2.getPerspectiveTransform(xy,uv)
        field = (x>=l)&(x<=r)&(y>=inner_cap)&(y<=inner_foot)&(result[...,3]>=128)
        if not field.any():
            continue
        coords=np.stack([x,y],axis=-1)
        mapped=cv2.perspectiveTransform(coords,matrix)
        paint=sample_master(pixels,mapped[...,0],mapped[...,1])[field]
        region=result[field]
        available=paint[:,3]>=128
        region[available,:3]=paint[available,:3]
        result[field]=region


def plaster_fill(ref, master, spec, constraints):
    """Project the material bands and braced plaster between surveyed timber beams."""
    pixels = np.array(master)
    if spec.get("flip"):
        pixels = np.ascontiguousarray(pixels[:, ::-1])
    alpha = pixels[..., 3] >= 128
    bx, _, bw, _ = cv2.boundingRect(alpha.astype(np.uint8))
    left, _, right, _ = ref.getbbox()
    y_4x, x_4x = np.indices((ref.height * SCALE, ref.width * SCALE), dtype=np.float32)
    x = x_4x / SCALE
    half = 22
    native_x = bx + (x-left) * (bw-1) / (right-left)
    corner = spec["mode"] == "corner"
    if corner:
        east = x < half
        middle = bx+(bw-1) * spec.get("nativeSeamFraction", .5)
        native_x = np.where(east, bx + x / half * (middle-bx),
                            middle + (x-half) / half * (bx+bw-1-middle))
    else:
        east = np.full(x.shape, spec["mode"] == "down")
        middle = bx
    upper = horizontal_profile(alpha, "upper")
    lower = horizontal_profile(alpha, "lower")
    cols = np.arange(alpha.shape[1])
    native_top = np.interp(native_x, cols, upper)
    native_base = np.interp(native_x, cols, lower)
    # Two visible directions plus the return on the timber's exposed ends.
    east_cap = np.maximum(x - 4, 7-x)
    west_cap = np.maximum(39-x, x-37)
    east_foot = np.minimum(x+84, 127-x)
    cap = np.where(east, east_cap, west_cap) * SCALE
    foot = east_foot * SCALE
    for name, edge in (("cap", cap), ("foot", foot)):
        verified = constraints.get(name, {})
        if verified:
            xx = np.array(sorted(verified))
            delta = np.array([verified[k] for k in xx]) - edge[0, xx]
            # Project corrections only over each corroborated edge span.
            cuts = np.split(np.arange(len(xx)), np.flatnonzero(np.diff(xx) > 1)+1)
            for cut in cuts:
                keys = xx[cut]
                edge += np.interp(np.arange(edge.shape[1]), [keys[0]-4,*keys,keys[-1]+4],
                                  [0,*delta[cut],0])
    painted = {}
    for face in ("east", "west") if corner else ("east" if east[0, 0] else "west",):
        side = ((cols < middle) if face == "east" else (cols >= middle)) if corner else np.ones(len(cols), bool)
        painted[face] = texture_layers(pixels, upper, lower, side)
    if corner:
        cap_paint = np.where(east, painted["east"][0], painted["west"][0])
        foot_paint = np.where(east, painted["east"][1], painted["west"][1])
    else:
        cap_paint, foot_paint = next(iter(painted.values()))
    native_middle_top = native_top + cap_paint
    native_middle_base = native_base - foot_paint
    inner_cap = cap + (18 * SCALE)
    inner_foot = foot - (8 * SCALE)
    native_y = np.where(
        y_4x < inner_cap,
        native_top + (y_4x-cap)/np.maximum(inner_cap-cap,1)*(native_middle_top-native_top),
        np.where(y_4x > inner_foot,
                 native_middle_base + (y_4x-inner_foot)/np.maximum(foot-inner_foot,1)*(native_base-native_middle_base),
                 native_middle_top + (y_4x-inner_cap)/np.maximum(inner_foot-inner_cap,1)*(native_middle_base-native_middle_top)),
    )
    # Half-pixel margin makes the registered sample at the analytic wall edge
    # robust to the original soft edge of the brushwork in the native board.
    bounded = (y_4x>=cap-.4)&(y_4x<=foot+.4)&(x>=left)&(x<right)
    # The wood planes are drawn geometrically here; RGB is always from the new
    # independent board. Nudge only edge samples inside the painted surface.
    on_cap = bounded & (y_4x<cap+1.4)
    on_foot = bounded & (y_4x>foot-1.4)
    native_y[on_cap] = (native_top+1.5)[on_cap]
    native_y[on_foot] = (native_base-1.5)[on_foot]
    result = sample_master(pixels, np.clip(native_x, bx+1, bx+bw-2), native_y)
    result[~bounded] = 0
    if spec.get("planarFacade"):
        project_plaster_faces(result,pixels,(bx+1,middle,bx+bw-2,upper,lower),
                              (inner_cap,inner_foot,painted),(left,right,result.shape[1]),corner)
    timber_rails(result,pixels,np.clip(native_x,bx+1,bx+bw-2),native_top,native_base,
                 cap_paint,foot_paint,x,y_4x,cap,foot,east,corner,left,right,
                 separate_planes=spec.get("planarFacade",False))
    cap_inset=cap+18*SCALE
    sill_inset=foot-8*SCALE
    place_material_seam(result,y_4x-cap_inset)
    place_material_seam(result,sill_inset-y_4x)
    return result, {
        "kind": ("planar homography on the painted facade with separately projected rails and returns"
                 if spec.get("planarFacade") else
                 "independently painted surfaces projected on timber panel, separate rails, and exposed returns"),
        "referenceAlphaUsed": False,
        "referenceRgbUsed": False,
        "capToPlasterOriginalPx": 18,
        "footToPlasterOriginalPx": 8,
        "paintedRailThickness": painted,
        "paintedComponentHorizontalFlip": bool(spec.get("flip")),
    }


def place_material_seam(image, distance):
    """Finish the exposed plaster lip and the contact shadow beside the timber."""
    # Brush texture and chroma are preserved. The smallest lip at the contact
    # uses flat, locally consistent illumination like a real shadowed step.
    luma=np.array([.2126,.7152,.0722])
    alpha=image[...,3]>=128
    for side,target in ((distance>=0,132),(distance<0,69)):
        closeness=np.where(side, np.where(distance>=0,distance,-1-distance),99)
        weight=(1-np.clip((closeness-1)/5,0,1))*alpha
        useful=weight>0
        tones=image[useful,:3].astype(float)
        shift=target-tones @ luma
        image[useful,:3]=np.uint8(np.rint(np.clip(tones+weight[useful,None]*shift[:,None],0,255)))


def arch_crown(x, graphic):
    east = x < 22
    cap = np.where(east,np.maximum(x-4,7-x),np.maximum(39-x,x-37))
    ground = np.minimum(x+84,127-x)
    if graphic in ("0397","03A0"):
        reach = abs(x-22)
        return cap,np.where(reach<11.2,ground,
                            np.interp(reach,[11.2,13,17,20,22],[28,23,15,10,7]))
    if graphic == "0398":
        return np.maximum(39-x,x-37),np.where(x<33,ground,
                                             np.interp(x,[33,35,39,44],[33,25,16,11]))
    if graphic == "039A":
        return np.maximum(x-4,7-x),np.where(x>=11.5,ground,
                                           np.interp(x,[0,3,6,9,11.5],[11,15,22,32,44]))
    if graphic == "0399":
        return np.maximum(x-4,7-x),np.interp(x,[0,4,6,9,12,16,20,24,27],[52,48,46,39,33,28,27,24,22])
    return np.maximum(39-x,x-37),np.interp(x,[17,20,24,28,33,36,40,44],[22,27,27,29,36,45,49,52])


def extend_edges(pixels):
    """Extend the native paint beneath an opaque geometric projection mesh."""
    alpha=pixels[...,3]>=128
    _,labels=cv2.distanceTransformWithLabels((~alpha).astype(np.uint8),cv2.DIST_L2,5,
                                             labelType=cv2.DIST_LABEL_PIXEL)
    rgba_by_label=np.zeros((int(labels.max())+1,4),np.uint8)
    rgba_by_label[labels[alpha]]=pixels[alpha]
    pixels=rgba_by_label[labels]
    pixels[...,3]=255
    return pixels


def arch_fill(source, master, graphic, *, flip=None, separate_planes=False):
    """Draw the opening in world projection from the crown and jamb sections."""
    pixels = np.array(master)
    if flip is None:
        flip=graphic in ("0398","0399","039A","039B")
    if flip:
        pixels = np.ascontiguousarray(pixels[:,::-1])
    alpha=pixels[...,3]>=128
    bx,_,bw,_ = cv2.boundingRect(alpha.astype(np.uint8))
    left,top,right,bottom = source.getbbox()
    y4,x4 = np.indices((source.height*SCALE,source.width*SCALE),dtype=np.float32)
    xx=x4/SCALE
    yy=y4/SCALE
    cap,foot=arch_crown(xx,graphic)
    foot=np.minimum(foot,bottom-.1)
    cap=np.maximum(cap, top)
    # The visible jamb controls both UV ranges. This distributes source
    # brushwork around the missing material without scaling the opening shut.
    full=(graphic in ("0397","0398","039A","03A0"))
    xn=(xx-left)/(right-left)
    if full:
        if graphic in ("0397","03A0"):
            jamb_left,jamb_right = .247,.75
        elif graphic=="0398":
            jamb_left,jamb_right = 0,16/27
        else:
            jamb_left,jamb_right = 11.5/27,1
        footline=horizontal_profile(alpha,"lower")[bx:bx+bw]
        stands=np.flatnonzero(footline>np.quantile(footline,.95)-bw*.075)
        jamb_paint_left=stands[0]/max(bw-1,1)
        jamb_paint_right=stands[-1]/max(bw-1,1)
        if 0<jamb_left<jamb_right<1:
            xn=np.interp(xn,[0,jamb_left,jamb_right,1],[0,jamb_paint_left,jamb_paint_right,1])
        elif jamb_left==0:
            xn=np.interp(xn,[0,jamb_right,1],[0,jamb_paint_right,1])
        else:
            xn=np.interp(xn,[0,jamb_left,1],[0,jamb_paint_left,1])
    mx=np.clip(bx+xn*(bw-1),bx+1,bx+bw-2)
    cols=np.arange(alpha.shape[1])
    upper=horizontal_profile(alpha,"upper")
    lower=horizontal_profile(alpha,"lower")
    native_top=np.interp(mx,cols,upper)
    native_bottom=np.interp(mx,cols,lower)
    native_span=np.maximum(native_bottom-native_top-3,0)
    span=np.maximum(foot-cap,1)
    my = native_top+1.5+(np.clip((yy-cap)/span,0,1))*native_span
    output=sample_master(extend_edges(pixels),mx,my)
    output[(xx<left)|(xx>=right)|(yy<cap-.17)|(yy>foot+.17)|(cap>=foot)] = 0
    if separate_planes:
        cap_height=18
        wood_fraction=np.clip((yy-cap)/cap_height,0,1)
        # The cap keeps its thickness where the shorter plaster haunch ends.
        # Sample the fresh timber from the crown, independently of the void.
        depth=np.clip(np.median(native_span)*.062,7,25)
        top_colour=sample_master(extend_edges(pixels),mx,native_top+2+wood_fraction*depth)
        projected_cap=(output[...,3]>=128)&(yy<cap+cap_height)
        for face,target in ((yy-cap<5,(132,94,62)),(yy-cap>=5,(76,50,32))):
            surface=projected_cap&face
            if surface.any():
                grain=top_colour[surface,:3].astype(float)
                shift=np.clip(np.array(target)-np.median(grain,axis=0),-55,55)
                output[surface,:3]=np.uint8(np.clip(np.rint(grain+shift),0,255))
        if full:
            base=(output[...,3]>=128)&(yy>foot-8)&(foot-cap>56)
            output[base,:3]=np.uint8(top_colour[base,:3].astype(float)*.75)
    if graphic in ("0397","0398","039A","03A0"):
        material_line = np.where(xx<22,xx-4,39-xx)
        place_material_seam(output,y4-(material_line+18)*SCALE)
    return output,{
        "kind":"separate sloping cap, jamb, footprint and void defined by measured architectural landmarks",
        "referenceAlphaUsed":False,"referenceRgbUsed":False,"openingsAreGeometry":True,
        "separatelyProjectedTimber":separate_planes,
    }


def shaped_rubble(source,master,graphic):
    """Bend the independent stone artwork around the major observed volumes."""
    silhouettes={
        "03B7": ([.87,.77,.60,.39,.17,.06,.01,.13,.42],[.91,.97,.83,.88,.88,.87,.79,.68,.56]),
        "03B8": ([.21,.20,.27,.30,.36,.29,.11,.01,.22],[.46,.65,.76,.90,.98,.89,.76,.59,.50]),
        "03B9": ([.53,.40,.35,.20,.12,.08,.02,.05,.19],[.63,.91,.98,.98,.94,.84,.74,.60,.54]),
        "03BA": ([.18,.04,.00,.03,.13,.23,.36,.42,.52],[.47,.59,.60,.74,.85,.96,.99,.96,.86]),
        "03BB": ([.24,.12,.04,.01,.00,.08,.17,.35,.81],[.68,.76,.89,.93,.91,.89,.94,.98,.91]),
        "03BC": ([.07,.03,.01,.00,.00,.10,.21,.30,.45],[.60,.73,.80,.92,.98,.86,.75,.64,.52]),
        "03BD": ([.22,.14,.06,.00,.05,.16,.27,.43,.63],[.57,.67,.71,.84,.90,.98,.94,.85,.77]),
    }
    # These sparse independent construction guides are edited volume crests
    # and bases; they're not masks. Every chip/gap in the artwork remains.
    crest,base=silhouettes[graphic]
    px=np.array(master)
    alpha=px[...,3]>=128
    bx,_,bw,_=cv2.boundingRect(alpha.astype(np.uint8))
    left,top,right,bottom=source.getbbox()
    y4,x4=np.indices((source.height*SCALE,source.width*SCALE),dtype=np.float32)
    xn=((x4+.5)/SCALE-left)/(right-left)
    yn=((y4+.5)/SCALE-top)/(bottom-top)
    cap=np.interp(xn,np.linspace(0,1,len(crest)),crest)
    foot=np.interp(xn,np.linspace(0,1,len(base)),base)
    mx=np.clip(bx+xn*(bw-1),bx+.45,bx+bw-1.45)
    cols=np.arange(alpha.shape[1])
    ncap=np.interp(mx,cols,horizontal_profile(alpha,"upper"))
    nfoot=np.interp(mx,cols,horizontal_profile(alpha,"lower"))
    fragments={
        "03B7": (0.0,.80,.145,1.0),
        "03B8": (.19,.08,.43,.30),
        "03BB": (.72,.77,1.0,1.0),
    }
    detached = None
    if graphic in fragments:
        _,labels,stats,_=cv2.connectedComponentsWithStats(alpha.astype(np.uint8),connectivity=8)
        area_order=np.argsort(stats[1:,cv2.CC_STAT_AREA])[::-1]+1
        main,chip=area_order[:2]
        detached=px.copy()
        detached[labels!=chip]=0
        px[labels!=main]=0
    frac=(yn-cap)/(foot-cap)
    my=ncap+frac*(nfoot-ncap)
    output=sample_master(px,mx,my)
    output[(xn<0)|(xn>=1)|(frac<0)|(frac>1)]=0
    if detached is not None:
        fragment=Image.fromarray(detached)
        native=fragment.crop(fragment.getbbox())
        endpoints=fragments[graphic]
        place_x=round((left+(right-left)*endpoints[0])*SCALE)
        place_y=round((top+(bottom-top)*endpoints[1])*SCALE)
        chip_width=round((right-left)*(endpoints[2]-endpoints[0])*SCALE)
        chip_height=round((bottom-top)*(endpoints[3]-endpoints[1])*SCALE)
        fitted=native.resize((chip_width,chip_height),Image.Resampling.LANCZOS)
        layer=Image.fromarray(output)
        layer.alpha_composite(fitted,(place_x,place_y))
        output=np.array(layer)
        output[output[...,3]<128]=0
        output[output[...,3]>=128,3]=255
    return output,{"kind":"continuous mapping onto independently defined rough-stone volume guides",
                   "referenceAlphaUsed":False, "referenceRgbUsed":False,
                   "volumeCrest":crest,"volumeBase":base}


def stone_grade(output, source):
    painted=output[...,3]>=128
    base=np.array(source)
    mastered=output[painted,:3]
    # Derive an object-level target color from the source palette. No source
    # color is sampled at a pixel position, and all texture stays in the new art.
    shade = np.median(base[base[...,3]>=128,:3],axis=0)
    center = np.median(mastered,axis=0)
    boost = np.clip(shade-center,12,60)*.86
    pixels=mastered.astype(float)
    light=pixels @ np.array([.21,.72,.07])
    region=np.clip((light-12)/42,.48,1)
    output[painted,:3]=np.uint8(np.rint(np.clip(pixels+boost*region[:,None],0,255)))
    return output


def fit_stone_face(output,pixels,stone,raw):
    """Lay new quarried-stone brushwork on the surveyed central stone planes."""
    y,x=np.indices(output.shape[:2],dtype=np.float32)
    points=np.stack((x,y),axis=-1)
    source_shape=np.float32(raw)
    projection=cv2.getPerspectiveTransform(np.float32(stone)*SCALE,source_shape)
    mx,my = cv2.perspectiveTransform(points.reshape(1,-1,2),projection).reshape(*x.shape,2).transpose(2,0,1)
    face=sample_master(pixels,mx,my)
    polygon=np.zeros(output.shape[:2],np.uint8)
    cv2.fillConvexPoly(polygon,np.int32(np.rint(np.float32(stone)*SCALE)),255)
    distance=cv2.distanceTransform(polygon,cv2.DIST_L2,5)
    weight=np.clip(distance/(2.1+.9*np.sin(x*.22+y*.31)),0,1)
    weight*=((output[...,3]>=128)&(face[...,3]>=128))
    output[...,:3]=np.uint8(np.rint(output[...,:3]*(1-weight[...,None])+face[...,:3]*weight[...,None]))


def ruin_corner(source, master):
    """Map the connected fractured arms to an independently drawn V footprint."""
    pixels=np.array(master)
    alpha=pixels[...,3]>=128
    bx,by,bw,bh=cv2.boundingRect(alpha.astype(np.uint8))
    y4,x4=np.indices((source.height*SCALE,source.width*SCALE),dtype=np.float32)
    x,y=x4/SCALE,y4/SCALE
    upper=horizontal_profile(alpha,"upper")
    lower=horizontal_profile(alpha,"lower")
    cap=np.interp(x,[0,2,6,8.5,12,16,18,22,25,28,30,33,36,40,44],
                    [16,12,7,3,5,3,1,2,7,12,10,9,12,13.5,16])
    foot=np.minimum(x+26,69-x)
    surface_fraction=np.clip((y-cap)/np.maximum(foot-cap,1),0,1)
    band=np.exp(-.5*((x/44-.41)/.20)**2) * np.sin(np.pi*x/44)
    fit_x=np.clip(x/44-.16*band*(1-surface_fraction)**1.8,0,1)
    mx=np.clip(bx+fit_x*(bw-1),bx+1,bx+bw-2)
    cols=np.arange(alpha.shape[1])
    native_top=np.interp(mx,cols,upper)
    native_bottom=np.interp(mx,cols,lower)
    my=native_top+1.5+surface_fraction*(native_bottom-native_top-3)
    output=sample_master(pixels,mx,my)
    output[(y<cap)|(y>foot)]=0
    planes=(
        ([[22.5,30.0],[43.5,16.0],[43.3,24.8],[22.5,46.0]],
         [[.54,.60],[.963,.44],[.971,.585],[.55,.915]]),
        ([[12.6,9.9],[19.8,5.7],[25.4,10.0],[21.0,13.6]],
         [[.189,.244],[.249,.192],[.339,.241],[.292,.283]]),
        ([[12.6,9.9],[21.0,13.6],[21.3,23.5],[12.9,20.4]],
         [[.189,.256],[.292,.287],[.322,.430],[.220,.390]]),
        ([[21.0,13.6],[25.4,10.0],[26.5,19.6],[21.3,23.5]],
         [[.292,.287],[.339,.243],[.371,.369],[.322,.430]]),
    )
    for stone,material in planes:
        raw=np.float32(material)*[bw,bh]+[bx,by]
        fit_stone_face(output,pixels,stone,raw)
    return output,{
        "kind":"nonuniform fractured crown, intersecting footprint, and separate faceted middle stone",
        "referenceAlphaUsed":False,"referenceRgbUsed":False,
        "centralStoneFaces":["upper cap","left front","right front"],
    }


def join_constraints(items, snapshot):
    constraints = defaultdict(lambda: defaultdict(dict))
    for pair in snapshot["fixtures"]:
        if pair["after"]["status"] != "profile-edge-pass":
            continue
        for side, graphic in enumerate(pair["graphics"]):
            for feature in pair["features"]:
                edge, xs, ys = samples(pair, feature, side, items)
                for x, y in zip(xs, ys):
                    expected = constraints[graphic][edge].setdefault(int(x), int(y))
                    if expected != y:
                        raise ValueError(f"{graphic} has conflicting surveyed {edge} positions at x={x}.")
    return constraints


def staged_record(previous, board, stage, frame, crop, source, output, fit, joint, spec):
    record = deepcopy(previous)
    record.pop("assemblyProfileCorrection", None)
    record.pop("wallRescreen",None)
    record["masterSheet"] = board.relative_to(OUT).as_posix()
    record["masterSize"] = list(rgba(board).size)
    record["masterSha256"] = digest(board)
    record["prompt"] = record["masterSheet"].removesuffix(".png")+"-prompt.txt"
    crop_path=stage/f"{stage.name}-master.png"
    record["masterCropSha256"] = digest(crop_path)
    paint_pixels=np.array(rgba(crop_path))
    painted_colors=np.unique(paint_pixels[paint_pixels[...,3]>=128,:3],axis=0)
    source_pixels = np.array(source)
    original = np.repeat(np.repeat(source_pixels, SCALE, axis=0), SCALE, axis=1)
    mask = output[...,3]>=128
    reference = original[...,3]>=128
    bbox = list(Image.fromarray(output).getbbox())
    bounds = [v*SCALE for v in source.getbbox()]
    record["measurements"].update({
        "cellRect": frame, "paintedRectInCell":crop, "candidateBounds":bbox, "sourceBounds4x":bounds,
        "worldShapeIoU": round(float((mask&reference).sum()/(mask|reference).sum()),4),
        "sourceEnclosedOpenings": openings(source_pixels[...,3]>=128),
        "candidateEnclosedOpenings4x": [r for r in openings(mask) if r[-1]>=16],
        "widthDifferenceOriginalPx": abs((bbox[2]-bbox[0])-(bounds[2]-bounds[0]))/SCALE,
        "heightDifferenceOriginalPx": abs((bbox[3]-bbox[1])-(bounds[3]-bounds[1]))/SCALE,
        "projectionFit":fit,
        "aspectDeviation": round(abs(((crop[2]-crop[0])/(crop[3]-crop[1])) /
                                     ((bounds[2]-bounds[0])/(bounds[3]-bounds[1]))-1),4),
        "paintedRgbCount":len(painted_colors),
    })
    record["wallRevision"] = {
        "observation":spec["notes"], "jointCalibration":joint,
        "referenceRgbUsed":False, "referenceAlphaUsed":False, "revision":3,
    }
    record["visualReview"].update(
        masterSha256=record["masterSha256"], cellRect=frame, blocking=True,
        blockingReasons=["Awaiting comparison review and assembly remeasurement."],
        componentOpeningMaterialObservation=spec["notes"],
        comparison=f"review/revision-3/r3-{spec['category']}.png",
    )
    record["status"] = "needs-rework"
    return record


def publish(graphics):
    from audit_r3_joins import fixtures_for, measure
    from assembly_review import rgba as pixels
    from package_review import validate

    plan = read(REVIEW/"plaster-rubble-plan.json")
    revised=read(REVIEW/"plaster-rubble-staged.json")
    if set(plan)!=set(revised):
        raise ValueError("The staged candidates do not cover the reviewed selection.")
    snapshot=read(REVIEW/"before/manifest.json")["items"]
    selected=set(graphics or revised)
    if not selected<=set(revised):
        raise ValueError("Requested publication contains graphics outside this reviewed selection.")
    manifest=read(OUT/"manifest.json")
    scores=read(OUT/"review/scores.json")
    entries=manifest["items"]
    items=read(OUT/"items.json")
    original={g:pixels(OUT/r["source"]) for g,r in entries.items()}
    after={}
    for g,record in entries.items():
        original_deposit=OUT/record["channels"]["albedo"]["file"]
        after[g]=pixels(STAGE/g/f"{g}-albedo.png" if g in selected else original_deposit)
    fixtures,_=fixtures_for(original,items)
    measured={}
    for row in fixtures:
        if row.get("trim") and any(g in revised for g in row["graphics"]):
            measured[row["id"]]=measure(row,after,original,items)
    if not measured or any(r["status"]!="profile-edge-pass" for r in measured.values()):
        failed=[group for group,result in measured.items() if result["status"]!="profile-edge-pass"]
        raise ValueError(f"Wood/arch trial requires review: {failed}.")
    caveats={
        "0396":"原图的污迹边界在低分辨率下难以区分，重新画成上中部的风化斑，与原图的深浅节奏仍不同。",
        "03B8":"断隙和朝向已恢复，左上独立碎石与主石两者体积仍为单视图估计。",
        "03BF":("中央块石以新母本的正面、短面和顶面分别投影。细裂面位置为单张原图下的推定，底缘浅色石带比原图弱。"
                if plan["03BF"].get("visualApproved")
                else "当前可辨为连续塌墙，脚线及左右高低关系已恢复，中央部分砌石在顶面转折处仍显拉长，逐件审核保留待返工。"),
    }
    # Only the first generated 03BF composition has an overlong center block.
    held={"03BF"} if not plan["03BF"].get("visualApproved") else set()
    report={
        "scope":list(revised),
        "comparisonBoards":[f"review/revision-3/r3-{family}.png" for family in ("plaster","arch","rubble")],
        "sourceUse":"原图只用于结构、材质、投影、尺寸和量测，对照保持原画。成片彩色和透明边缘来自独立母本及其几何投影。",
        "reviews":{}, "masters":{}, "measuredWoodAndArchFixtures":measured,
        "maxWoodAndArchDeviationOriginalPx":max(v["maxDeviationOriginalPx"] for v in measured.values()),
        "materialBoundaryNotes":"木帽外边、木帽与灰泥的材质边、脚梁与灰泥的材质边按两面投影分别核对。",
    }
    files_to_copy = []
    for graphic,staged in revised.items():
        record=deepcopy(staged if graphic in selected else entries[graphic])
        if graphic in selected:
            revised[graphic]=record
        record["visualReview"]["blocking"]=graphic in held
        record["visualReview"]["blockingReasons"]=[caveats[graphic]] if graphic in held else []
        record["visualReview"]["scores"]={
            "identity":2, "viewAndProportion":1 if graphic in held else 2,
            "componentsAndOpenings":2, "paintedMaterial":1 if graphic in caveats else 2, "board":2,
        }
        record["visualReview"]["geometryEligible"]=True
        record["status"]="needs-rework" if graphic in held else "visual-pass"
        record["wallRevision"]["visualCaveat"]=caveats.get(graphic)
        record["wallRevision"]["jointCalibration"]={
            "status":"remeasured","method":"independent placement and section audit",
        } if any(graphic in row["graphics"] and row["id"] in measured for row in fixtures) else {
            "status":"no source-backed, shared timber interface in this audit",
        }
        master=report["masters"].setdefault(record["masterSheet"],{
            "file":record["masterSheet"],"prompt":record["prompt"],"sha256":record["masterSha256"],
            "graphics":[],
        })
        master["graphics"].append(graphic)
        report["reviews"][graphic]={
            "status":record["status"],"observation":plan[graphic]["notes"],
            "remaining":caveats.get(graphic),"measurements":record["measurements"],
            "beforeSha256":snapshot[graphic]["channels"]["albedo"]["sha256"],
            "afterSha256":record["channels"]["albedo"]["sha256"],
        }
        if graphic not in selected:
            continue
        for relative,checksum in (
                (record["nativeCell"],None), (record["masterCrop"],record["masterCropSha256"]),
                *((info["file"],info["sha256"]) for info in record["channels"].values())):
            target=OUT/relative
            stage=STAGE/graphic/target.name
            if not stage.is_file() or (checksum and digest(stage)!=checksum):
                raise ValueError(f"Staged manifest checksum mismatch: {stage}.")
            files_to_copy.append((stage,target))
    for stage,target in files_to_copy:
        pending=target.with_suffix(target.suffix+".r3-tmp")
        copy2(stage,pending)
        pending.replace(target)
    entries.update({g:revised[g] for g in selected})
    scores.update({g:revised[g]["visualReview"] for g in selected})
    validate(entries,items)
    write(OUT/"manifest.json",manifest)
    write(OUT/"review/scores.json",scores)
    write(REVIEW/"plaster-rubble-report.json",report)
    print(f"Published {len(selected)} candidates, {len(held)} held for visual refinements, {len(measured)} wood/arch trials.")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("graphics", nargs="*")
    parser.add_argument("--publish",action="store_true",help="Publish the inspected staged RGB art and material maps.")
    args = parser.parse_args()
    if args.publish:
        publish(args.graphics)
        return
    plan = read(REVIEW/"plaster-rubble-plan.json")
    entries = read(REVIEW/"before/manifest.json")["items"]
    constraints = join_constraints(read(OUT/"items.json"), read(REVIEW/"before/assembly-verification.json"))
    patches = {}
    if args.graphics and (REVIEW/"plaster-rubble-staged.json").exists():
        patches = read(REVIEW/"plaster-rubble-staged.json")
    for graphic,spec in plan.items():
        if args.graphics and graphic not in args.graphics:
            continue
        board = OUT/"boards"/(spec["board"]+".png")
        if not board.exists():
            continue
        try:
            cell, frame, master, crop = cell_art(board,spec)
            source = rgba(OUT/entries[graphic]["source"])
            if spec["category"]=="plaster":
                output, fit = plaster_fill(source,master,spec,constraints[graphic])
                joint = {"status":"surveyed bands rendered, independent audit pending"}
            elif spec["category"]=="arch":
                output,fit=arch_fill(source,master,graphic)
                joint = {"status":"crown and jamb rendered, independent audit pending"}
            elif graphic=="03BF":
                output,fit=ruin_corner(source,master)
                joint = {"status":"footprint rendered, independent audit pending"}
            elif spec["category"]=="rubble" and graphic!="03BE":
                output,fit=shaped_rubble(source,master,graphic)
                joint = {"status":"separate rubble without a surveyed joining edge"}
            else:
                output, fit, paint = rasterize(source,master,spec.get("mode"),graphic,spec)
                output, joint = refine_joints(output,paint,constraints[graphic])
            if spec["category"]=="rubble":
                output=stone_grade(output,source)
            stage = STAGE/graphic
            stage.mkdir(parents=True,exist_ok=True)
            cell.save(stage/f"{graphic}-native-cell.png")
            master.save(stage/f"{graphic}-master.png")
            record = staged_record(entries[graphic],board,stage,frame,crop,source,output,fit,joint,spec)
            for name, texture in channels(output,"plaster" if spec["category"]!="rubble" else "rough").items():
                texture_path = stage/f"{graphic}-{name}.png"
                Image.fromarray(texture).save(texture_path)
                record["channels"][name]["sha256"] = digest(texture_path)
            patches[graphic] = record
            print(graphic, record["measurements"]["worldShapeIoU"], joint, flush=True)
        except (ValueError,cv2.error) as error:
            print(graphic, error, flush=True)
    write(REVIEW/"plaster-rubble-staged.json",patches)
    photos = {g:np.array(rgba(STAGE/g/f"{g}-albedo.png")) for g in patches}
    review_walls.REVIEW = REVIEW
    for category in ("plaster","arch","rubble"):
        graphics = [g for g,spec in plan.items() if spec["category"]==category]
        review_walls.inspect_panels(
            f"R3 {category}: original / prior / revised",
            graphics,entries,photos,REVIEW/f"r3-{category}.png",
        )


if __name__ == "__main__":
    main()
