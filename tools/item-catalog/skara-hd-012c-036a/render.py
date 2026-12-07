"""Render original Skara-compatible designs without reusing reference colors."""

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image

from batch_prepare import OUT, read, write

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skara-hd-next150"))
from clean_finish import check_maps


SCALE = 4
SAMPLING = 3
MATERIALS = (
    "slate", "granite", "marble", "sandstone", "plaster", "wood", "jute", "hide", "iron"
)
ROUGHNESS = {
    "slate": 211, "granite": 207, "marble": 170, "sandstone": 220, "plaster": 228,
    "wood": 205, "jute": 237, "hide": 216, "iron": 155, "gem": 107, "bone": 199,
}
OBJECTS = {
    "0224": (0, False, "bone"), "0225": (0, True, "bone"),
    "023A": (1, False, "hide"), "023B": (2, False, "gem"),
    "023C": (3, False, "gem"), "023D": (4, False, "gem"),
    "023E": (5, False, "gem"), "023F": (6, False, "gem"),
    "0240": (7, False, "gem"), "024B": (8, False, "hide"),
    "02DA": (9, False, "gem"), "02DB": (10, False, "jute"),
    "02DC": (11, False, "iron"), "02DD": (12, False, "jute"),
    "0313": (13, False, "bone"), "01FA": (15, False, "granite"),
}
DIRECTION_OBJECTS = {
    "01FB": (0, "wood"), "01FC": (1, "wood"), "01FD": (2, "wood"), "01FE": (3, "wood"),
    "02ED": (4, "wood"), "02EE": (5, "wood"), "0224": (6, "bone"), "0225": (7, "bone"),
}
STRUCTURE_OBJECTS = {
    "01FA": (0, "granite"), "02DB": (1, "jute"), "02DA": (2, "gem"),
    "0313": (3, "bone"), "023A": (4, "hide"), "02DC": (5, "iron"),
}
WOOD_ENDS = {"wood post", "wooden post", "wooden pole", "wood pole", "log post", "dock pole"}
MASONRY = {"slate", "granite", "marble", "sandstone"}


def identity(graphic, name):
    gid = int(graphic, 16)
    if "window" in name:
        material = (
            "plaster" if gid < 0x0158 or 0x0207 <= gid <= 0x020A else
            "jute" if 0x01AD <= gid <= 0x01B0 else
            "hide" if 0x01C4 <= gid <= 0x01C7 else
            "sandstone" if gid < 0x016C or 0x0252 <= gid <= 0x0254 else
            "marble" if 0x0295 <= gid <= 0x02AE else "granite"
        )
        return material, "pierced frame"
    if "secret door" in name:
        return ("slate" if gid < 0x0324 else "granite" if gid < 0x0334 else "wood"), "concealed hinge"
    if "plaster" in name or name == "archway" or graphic == "0149":
        return "plaster", "mortised timber infill"
    if "sandstone" in name or "battlement" in name:
        return "sandstone", "chisel-faced courses"
    if "marble" in name:
        return "marble", "dressed marble"
    if "dungeon" in name or "cave" in name:
        return "slate", "fractured slate"
    if "metal" in name or "trap door" in name:
        return "iron", "overlapping iron panels"
    if "hide" in name:
        return "hide", "stitched hide"
    if "tent" in name:
        return "jute", "tensioned canvas"
    if "bamboo" in name:
        return "wood", "bound bamboo staves"
    if "rattan" in name:
        return "jute", "woven lattice"
    if name in WOOD_ENDS:
        return "wood", "turned or hewn pole"
    if name == "patch":
        return "granite", "stone footing"
    if any(word in name for word in ("wood", "palisade", "bridge", "door")) or not name:
        return "wood", "framed timber"
    return "granite", "split-face masonry"


class Atlas:
    def __init__(self):
        image = np.asarray(Image.open(OUT / "boards/material-surfaces.png").convert("RGB"))
        h, w = image.shape[:2]
        self.pages = {}
        for i, name in enumerate(MATERIALS):
            col, row = i % 3, i // 3
            self.pages[name] = np.ascontiguousarray(
                image[h*row//3+2:h*(row+1)//3-2, w*col//3+2:w*(col+1)//3-2]
            )

    def sample(self, material, u, v, seed, frequency=1.0):
        canvas = self.pages[material]
        h, w = canvas.shape[:2]
        pu = np.mod((u*frequency + seed*17) / w, 2)
        pv = np.mod((v*frequency + seed*29) / h, 2)
        x = np.where(pu > 1, 2-pu, pu)*(w-1)
        y = np.where(pv > 1, 2-pv, pv)*(h-1)
        return cv2.remap(canvas, x.astype("f"), y.astype("f"), cv2.INTER_LINEAR).astype("f")


@dataclass
class Shape:
    mask: np.ndarray
    top: np.ndarray
    bottom: np.ndarray
    split: float | None
    slopes: tuple
    bbox: tuple
    apertures: list


def slope_index(edge):
    if len(edge) < 8:
        return 0
    changes = edge[5:] - edge[:-5]
    aligned = np.array([np.count_nonzero(np.abs(changes - 5*v) <= 1) for v in (0, 1, -1)])
    if aligned.max() < 3:
        return int(np.clip(round(np.median(changes)/5), -1, 1))
    return (0, 1, -1)[aligned.argmax()]


def geometry(source, name):
    """Use a simplified footprint and openings; render the new contours at 12×."""
    alpha = np.ascontiguousarray(np.uint8(np.asarray(source)[..., 3] >= 128))
    if not alpha.any():
        return None
    h, w = alpha.shape
    contours, tree = cv2.findContours(alpha, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    alpha[:, :] = 0
    # An independent polygon for each occupied part. Legacy pixels supply
    # mounting bounds and opening evidence, not a high-resolution mask.
    output = np.zeros((h*SCALE*SAMPLING, w*SCALE*SAMPLING), dtype=np.uint8)
    m = SCALE*SAMPLING
    apertures = []
    threshold = .7 if min(w, h) < 20 else 1.15
    for i, contour in enumerate(contours):
        if tree[0, i, 3] != -1:
            continue
        outer = cv2.approxPolyDP(contour, threshold, True)[:, 0]
        if len(outer) < 3:
            x, y, width, height = cv2.boundingRect(contour)
            cv2.rectangle(output, (x*m, y*m), ((x+width)*m-1, (y+height)*m-1), 1, -1)
            continue
        center = (outer.min(axis=0) + outer.max(axis=0) + 1) / 2
        polygon = np.round(outer*m + (np.sign(outer+.5-center)*.5+.5)*m).astype("i")
        cv2.fillPoly(output, [polygon], 1)
        child = tree[0, i, 2]
        while child != -1:
            hole = contours[child]
            x, y, width, height = cv2.boundingRect(hole)
            if width >= 3 and height >= 3:
                apertures.append([x, y, width, height])
                loop = cv2.approxPolyDP(hole, .8, True)[:, 0]
                if len(loop) >= 3:
                    cv2.fillPoly(output, [loop*m+m//2], 0)
            child = tree[0, child, 0]
    if name == "bamboo wall":
        visible = np.asarray(source)[...,3]>=128
        occupied = np.flatnonzero(visible.any(axis=0))
        tops = np.argmax(visible[:,occupied],axis=0)
        bases = h-np.argmax(visible[::-1,occupied],axis=0)
        screen_x = np.arange(output.shape[1])/m
        control = occupied+.5
        top = np.interp(screen_x,control,tops)
        bottom = np.interp(screen_x,control,bases)
        # Reconstruct the mounting envelope as continuous curves. Individual
        # visible rounded staves then shorten at alternating narrow grooves.
        notch = np.clip(np.cos((screen_x-occupied[0])*np.pi*.8),.78,1)
        notch = (notch-.78)*1.2
        y = np.arange(output.shape[0])[:,None]/m
        output = np.uint8(
            (screen_x[None,:]>=occupied[0])&(screen_x[None,:]<occupied[-1]+1)
            &(y>=top+notch)&(y<bottom-notch)
        )
    ymin, xmin = np.nonzero(output)
    if len(xmin) == 0:
        return None
    # Classify the screen-facing wall planes from outer footing, upper edge and
    # the nonsloping floor cases. Two walls of a corner have separate UV axes.
    visible = np.asarray(source)[..., 3] >= 128
    x0, x1 = int(xmin.min()/m), int(xmin.max()/m)+1
    occupied = visible[:, x0:x1]
    lo = np.argmax(occupied, axis=0)
    hi = h-1-np.argmax(occupied[::-1], axis=0)
    support = np.flatnonzero(occupied.any(axis=0))
    lo = np.interp(np.arange(len(lo)), support, lo[support])
    hi = np.interp(np.arange(len(hi)), support, hi[support])
    center = int(np.argmax(hi))
    left, right = hi[:center], hi[center:]
    split = None
    if len(left) >= 8 and len(right) >= 8 and slope_index(left) == 1 and slope_index(right) == -1:
        split = (x0+center+.5)*m
        slopes = (1, -1)
    else:
        pad = max((x1-x0)//8, 1)
        a, b = slope_index(lo[pad:-pad]), slope_index(hi[pad:-pad])
        slopes = (a if a and (not b or a == b or "arch" in name) else b or a,)
    cov = np.flatnonzero(output.any(axis=0))
    xx = np.arange(w*m)
    top = np.interp(xx, cov, np.argmax(output[:, cov], axis=0))
    bottom = np.interp(xx, cov, h*m-1-np.argmax(output[::-1, cov], axis=0))
    return Shape(output > 0, top, bottom, split, slopes, (x0, int(ymin.min()/m), x1, int(ymin.max()/m)+1), apertures)


def tint(pixels, color, amount):
    return pixels*(1-amount) + np.asarray(color, dtype="f")*amount


def surface(atlas, material, design, u, v, roof, face_right, seed, shape):
    m = SCALE*SAMPLING
    texture = atlas.sample(material, u/m*4, v/m*4, seed, 2.45)
    intensity = np.ones_like(u, dtype="f")
    depth = texture.mean(axis=2)/255.*1.2
    x0, y0, x1, y1 = shape.bbox
    span = max(x1-x0, 1)
    rise = max(y1-y0, 1)
    v = v/m
    u = u/m
    side = np.broadcast_to(face_right, u.shape)
    intensity *= np.where(side, .79, 1.02)

    if material in MASONRY:
        course, block = {
            "slate": (14, 19), "granite": (17, 16), "marble": (21, 19), "sandstone": (16, 18)
        }[material]
        if design == "stone footing":
            course = 8
        if material == "granite":
            texture = tint(texture, (117, 133, 140), .15)
        if material == "sandstone":
            texture = tint(texture, (211, 171, 114), .26)
        # The phase is in orthographic face coordinates. Individual sandstone
        # and rough stone blocks have chipped profiles across that coordinate.
        relief = (texture[..., 0]-texture[..., 2])*.019
        edge_chips = relief*.9 if material in {"slate", "granite"} else relief*.24
        level = v + edge_chips
        row = np.floor(level/course)
        phase = np.mod(level, course)
        column = u + np.mod(row, 2)*(block*.46)
        long_joint = np.mod(column + edge_chips, block)
        horizontal = np.minimum(phase, course-phase)
        vertical = np.minimum(long_joint, block-long_joint)
        distance = np.minimum(horizontal, vertical)
        shape_bevel = np.clip((distance-.28) / 1.38, 0, 1)
        alternate = np.sin(row*1.85 + np.floor(column/block)*1.51 + seed)
        shade = (-.10+.14*np.sin(np.minimum(phase/course,.5)*3.14) + .06*np.cos(long_joint/block*3.14))
        texture = tint(texture, (35, 39, 38), (1-shape_bevel)[..., None]*.82)
        intensity *= .94 + alternate*.11 + shade + np.clip((1.65-distance)/1.65, 0, 1)*.19
        depth += shape_bevel*2.8 + alternate*.76
        if design == "concealed hinge":
            # A nearly flush recessed plate with fine upright shadow and dark hinge.
            split = np.exp(-np.square((u-x0-span*.58)/.48))
            depth -= split*2
            intensity -= split*.12

    if material == "plaster":
        texture = tint(texture, (221, 198, 165), .18)
        plinth = (v < 4.0)
        edge = min(3.8, span*.13)
        near_side = (np.abs(u-x0) < edge) | (np.abs(x1-u) < edge)
        # A diagonal mortise and small square iron pins are original joinery.
        gable = np.minimum(np.abs(v-(u-x0)*1.30-10), np.abs(v+(u-x1)*1.30-10))
        braces = ((seed % 3) != 1) & (gable < 1.4) & (v < 35)
        lumber = plinth | near_side | braces
        wood = atlas.sample("wood", v*9.0, u*12.5, seed)
        wood = tint(wood, (83, 63, 49), .31)
        texture = np.where(lumber[..., None], wood, texture)
        depth += lumber*.96 + near_side*.8
        fastener = ((np.abs(np.mod(u+2, 9)-4.5)<.53)&(np.abs(np.mod(v+1,19)-9.5)<.55))&lumber
        texture[fastener] = (58, 58, 51)
        depth[fastener] += .9

    if material == "wood":
        if design == "bound bamboo staves":
            reed = np.mod(u-x0+.2,2.65)
            rounded = np.sqrt(np.maximum(1-np.square(reed/1.325-1),0))
            poles = np.floor((u-x0+.2)/2.65)
            texture = tint(texture,(143,157,105),.48)
            texture *= (0.82+0.18*np.cos(poles*2.21))[...,None]
            intensity *= .46+.52*rounded+.19*np.exp(-((reed-.89)/.51)**2)
            pole_joint = np.minimum(np.mod(v+poles*.47,12.5),12.5-np.mod(v+poles*.47,12.5))
            ridge = np.exp(-np.square(pole_joint/.44))
            intensity *= 1-.20*ridge
            bound = (np.abs(v-13)<1.30)|(np.abs(v-54)<1.30)
            rope = atlas.sample("jute",u*38,v*27,seed)
            texture = np.where(bound[...,None],tint(rope,(77,70,54),.52),texture)
            depth += rounded*1.85+ridge*.63+bound*2.0
        elif design == "turned or hewn pole":
            curvature = np.clip(1-((u-x0)/(span*.5)-1)**2, 0, 1)**.6
            intensity *= .53+curvature*.52
            depth += 3.0*curvature
            center = (x0+x1)*.5
            crown = np.sqrt((u-center)**2 + 2*(v-np.max(v)+3)**2)
            intensity *= np.where(roof, .91+.14*np.sin(crown*2.8), 1)
        else:
            seam = np.mod(u + 1.25, 4.5)
            groove = np.clip(1-np.minimum(seam, 4.5-seam)/.75,0,1)
            texture = tint(texture, (102, 79, 62), .22)
            intensity *= 1-groove*.26
            depth -= groove*1.7
            beam = (v < 3.2) | ((v > 20) & (v < 23.8)) | (v > rise-span*.4-5)
            cross = atlas.sample("wood", v*11, u*11, seed)
            texture = np.where(beam[...,None], tint(cross,(86,65,48),.35),texture)
            depth += beam*.9

    if material in {"jute", "hide"}:
        drape = np.sin((u-x0)*.23+.03*v + seed*.13)
        intensity *= .89+.12*drape
        depth += drape*1.6
        trim = (v < 2.4) | ((v > 35) & (np.mod(v, 38) < 2.4))
        stitch = trim & (np.mod(u, 2.1) < 1.15)
        texture = tint(texture, (125, 129, 111) if material=="jute" else (120,74,54), .35)
        texture[stitch] = tint(texture[stitch], (204, 185, 151), .54)
        depth += trim*.7 + stitch*.24

    if material == "iron":
        rail = np.minimum(np.mod(v,13), 13-np.mod(v,13))
        intensity -= np.clip(1-rail/1.65,0,1)*.24
        raised = (np.mod(u+3.5,9)<1.2)&(np.mod(v+0.6,13)<1.2)
        texture[raised] = tint(texture[raised], (151,139,123), .48)
        depth += np.clip(rail/1.6,0,1)*.92 + raised*.8

    transparency = np.zeros(roof.shape,dtype=bool)
    if design == "pierced frame" and not shape.apertures:
        horizontal = (u-x0)/max(span,1)
        opening = (np.abs(horizontal-.47)<.28)&(np.abs(v-rise*.39)<rise*.19)
        jamb = (np.abs(horizontal-.47)<.225)&(np.abs(v-rise*.39)<rise*.166)
        frame = opening&~jamb
        lattice = (np.abs(horizontal-.47)<.029)|(np.abs(v-rise*.39)<.78)
        glass = jamb&~lattice
        # Translucent mineral glazing is subdivided in the pane's own V axis.
        # The coloured gradient and hand-painted detail are independently sourced.
        glaze = tint(texture, (94, 148, 146), .79)
        glaze *= (.81+.22*np.clip((u-v+20)/50,0,1))[...,None]
        texture = np.where(glass[...,None],glaze,texture)
        texture = np.where((frame | (jamb&lattice))[...,None],tint(texture,(62,57,45),.79),texture)
        depth += frame*2.1 - glass*1.6
        transparency = glass

    # The top is a separately lit surface. Its UV applies the transverse axis
    # so streaks and tooling are parallel to the actual projected face.
    top_material = "wood" if material == "plaster" else material
    cap_texture = atlas.sample(top_material, (u+v*.35)*13, (u-v*.65)*13, seed+51)
    if top_material == "wood":
        cap_texture = tint(cap_texture, (141,114,85), .25)
    texture = np.where(roof[..., None], cap_texture, texture)
    texture *= np.where(roof, 1.17, intensity)[..., None]
    return np.uint8(np.clip(texture, 0, 255)), depth, transparency & ~roof


def reduce_sprite(rgb, mask):
    """Area-filter premultiplied material and geometry, then harden alpha once."""
    size = (mask.shape[1]//SAMPLING, mask.shape[0]//SAMPLING)
    rgb = cv2.resize(rgb.astype("f")*mask[...,None],size,interpolation=cv2.INTER_AREA)
    opacity = cv2.resize(mask.astype("f"),size,interpolation=cv2.INTER_AREA)
    rgb /= np.maximum(.001, opacity[..., None])
    visible = opacity >= .5
    rgba = np.zeros((*opacity.shape,4), dtype=np.uint8)
    rgba[visible, :3] = np.uint8(np.clip(rgb[visible],0,255))
    rgba[visible, 3] = 255
    return rgba


def object_sprite(graphic, item, object_atlas, direction_atlas, structure_atlas):
    if graphic == "02DC":
        index, flip, material, rows, cols, board = 0,False,"iron",1,1,"boards/02DC-lamp.png"
        object_atlas = Image.open(OUT/board).convert("RGBA")
        vertical_correction = 1.14
    elif graphic == "02DB":
        index, flip, material, rows, cols, board = 0,False,"jute",1,2,"boards/objects-final-pair.png"
        object_atlas = Image.open(OUT/board).convert("RGBA")
        vertical_correction = 1.23
    elif graphic in STRUCTURE_OBJECTS:
        index, material = STRUCTURE_OBJECTS[graphic]
        flip, rows, cols, board = False, 2, 3, "boards/objects-structure-02.png"
        object_atlas = structure_atlas
        vertical_correction = 1.14
    elif graphic in DIRECTION_OBJECTS:
        index, material = DIRECTION_OBJECTS[graphic]
        flip, rows, cols, board = False, 2, 4, "boards/objects-directions.png"
        object_atlas = direction_atlas
        vertical_correction = 1.14
    elif graphic in OBJECTS:
        index, flip, material = OBJECTS[graphic]
        rows, cols, board = 4, 4, "boards/objects.png"
        vertical_correction = 1.14
    else:
        return None
    width, height = object_atlas.size
    x, y = index % cols, index // cols
    bounds = [0,566,height] if board=="boards/objects-structure-02.png" else [i*height//rows for i in range(rows+1)]
    im = object_atlas.crop((x*width//cols,bounds[y],(x+1)*width//cols,bounds[y+1]))
    rgba = np.asarray(im).copy()
    mask = np.uint8(rgba[...,3] >= 127)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    if count < 2:
        raise ValueError(f"No object in cell {index}")
    main = 1+np.argmax(stats[1:,cv2.CC_STAT_AREA])
    mask = labels == main
    rgba[~mask] = 0
    im = Image.fromarray(rgba)
    im = im.crop(im.getbbox())
    if flip:
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    x0,y0,x1,y1 = item["bbox"]
    # Preserve the new design aspect ratio; a nonmatching occupied size stays
    # visible to the reviewer in the projected bounds and height records.
    sx,sy = (x1-x0)*SCALE/im.width,(y1-y0)*SCALE/im.height
    width_fit,height_fit = min(sx,sy),min(sy,sx*vertical_correction)
    im = im.convert("RGBa").resize((max(1,round(im.width*width_fit)),max(1,round(im.height*height_fit))),
                                  Image.Resampling.LANCZOS).convert("RGBA")
    width, height = item["size"]
    x, y = (x0+x1)*SCALE//2-im.width//2, y1*SCALE-im.height
    output = Image.new("RGBA",(width*SCALE,height*SCALE))
    output.paste(im, (x,y))
    rgba = np.array(output)
    rgba[rgba[...,3]<128] = 0
    rgba[rgba[...,3]>=128,3] = 255
    return rgba, material, f"original props mother-sheet cell {index+1}", board


def normal_channels(rgba, depth, material, right):
    mask = rgba[...,3]>0
    smooth = cv2.GaussianBlur(depth.astype("f"), (0,0), .64)
    dy, dx = np.gradient(smooth)
    dx *= -.425
    dy *= -.425
    length = np.sqrt(dx*dx+dy*dy+1)
    normals = np.dstack((dx/length,dy/length,1/length))
    normal = np.uint8(np.clip((normals*.5+.5)*255.0+.5,0,255))
    normal[~mask] = (128,128,255)
    detail = cv2.distanceTransform(np.uint8(mask),cv2.DIST_L2,3)
    occlusion = np.uint8(np.clip(255-((2.4-detail).clip(0)*9 + (smooth.max()-smooth).clip(0)*3),180,255))
    roughness = np.uint8(np.clip(ROUGHNESS[material]+(smooth-np.median(smooth))*4,45,247))
    for image in (occlusion,roughness):
        image[~mask] = 255
    face_codes = np.where(mask, np.where(right,170,85),0).astype("u1")
    return {"albedo":rgba, "normal":normal, "faces":face_codes, "roughness":roughness, "ao":occlusion}


def render_one(graphic, item, atlas, object_atlas, direction_atlas, structure_atlas):
    source = Image.open(OUT / item["source"]).convert("RGBA")
    independent = object_sprite(graphic, item, object_atlas, direction_atlas, structure_atlas)
    m = SCALE*SAMPLING
    if independent is not None:
        rgba, material, origin, board = independent
        depth = cv2.cvtColor(rgba[..., :3],cv2.COLOR_RGB2GRAY).astype("f")/26.
        right = np.zeros_like(depth,dtype=bool)
        details = {"assemblyAxes": [], "design": origin, "master": board}
        normals = [[0, 0, 1]]
    else:
        shape = geometry(source, item["name"])
        material, design = identity(graphic,item["name"])
        if shape is None:
            raise ValueError(f"{graphic}: source has no visible region")
        yy,xx = np.indices(shape.mask.shape,dtype=np.float32)
        right = np.zeros_like(shape.mask)
        slope = shape.slopes[0]
        phase = yy-xx*slope
        x0,y0,x1,y1 = shape.bbox
        if shape.split is not None:
            right = xx >= shape.split
            phase = np.where(right,yy-(2*shape.split-xx),phase)
        top = shape.top[np.newaxis,:]
        base = shape.bottom[np.newaxis,:]
        roof_height = min(7.0,max(1.8,.10*(x1-x0)))*m
        if design=="bound bamboo staves":
            roof_height = .77*m
        if design in ("split-face masonry","dressed marble","chisel-faced courses"):
            roof_height += min(x1-x0,22)*m*.18
        # Use a common vertical coordinate for surface courses on joined faces.
        bottom_phase = base-xx*slope
        if shape.split is not None:
            bottom_phase = np.where(right,base-(2*shape.split-xx),bottom_phase)
        foot = np.median(bottom_phase[0,int(x0*m+2):int(x1*m-2)])
        local_v = foot-phase
        roof = (yy-top) < roof_height
        seed = int(graphic,16)
        rgb, depth, openings = surface(atlas,material,design,xx,local_v,roof,right,seed,shape)
        rgba = reduce_sprite(rgb, shape.mask & ~openings)
        depth = cv2.resize(depth,(rgba.shape[1],rgba.shape[0]),interpolation=cv2.INTER_AREA)
        right = right[::SAMPLING,::SAMPLING]
        if shape.split is None:
            normals = [[1,0,0]] if slope>=0 else [[0,1,0]]
        else:
            normals = [[1,0,0],[0,1,0]]
        details = {
            "assemblyAxes": list(shape.slopes), "design": design,
            "faceSplitPx": float(shape.split/m) if shape.split is not None else None,
            "footStationPx": float(foot/m), "originalApertureBounds": shape.apertures,
            "master": "boards/material-surfaces.png",
        }
    channels = normal_channels(rgba,depth,material,right)
    check_maps(channels,item["size"])
    visible = rgba[...,3]>=128
    ys,xs = np.nonzero(visible)
    box = [int(xs.min()),int(ys.min()),int(xs.max())+1,int(ys.max())+1] if len(xs) else None
    before = item["bbox"]
    details.update(
        bbox4x=box, expectedSize4x=[i*SCALE for i in item["size"]],
        visibleHeightDeviationOriginalPx=abs((box[3]-box[1])/SCALE-(before[3]-before[1])) if box else None,
    )
    return channels, material, normals, details


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--merge",action="store_true",help="Update selected entries in the existing manifest")
    parser.add_argument("graphics", nargs="*")
    args = parser.parse_args()
    items = read(OUT / "items.json")
    graphics = args.graphics or list(items)
    atlas = Atlas()
    object_atlas = Image.open(OUT / "boards/objects.png").convert("RGBA")
    direction_atlas = Image.open(OUT / "boards/objects-directions.png").convert("RGBA")
    structure_atlas = Image.open(OUT / "boards/objects-structure-02.png").convert("RGBA")
    manifest = {"scale": SCALE, "source": "selection.json", "status": "offline review", "items": {}}
    if args.merge:
        manifest = read(OUT/"manifest.json")
    for index, g in enumerate(graphics,1):
        channels, material, normals, detail = render_one(g,items[g],atlas,object_atlas,direction_atlas,structure_atlas)
        entry = items[g]
        folder = OUT / "sprites" / g
        folder.mkdir(parents=True, exist_ok=True)
        files = {}
        for channel, pixels in channels.items():
            path = folder / f"{g}-{channel}.png"
            Image.fromarray(pixels).save(path)
            files[channel] = {"file": path.relative_to(OUT).as_posix(),"sha256": sha256(path.read_bytes()).hexdigest()}
        meta = {
            "graphic": g, "name": entry["name"], "activation": "offline review only",
            "sizePx": detail["expectedSize4x"], "scale": SCALE, "anchorPx": entry["anchor"],
            "material": material, "faceNormals": normals, "channels": files,
            "design": detail, "original": entry["source"], "status": "review",
        }
        write(folder / "meta.json",meta)
        manifest["items"][g] = meta
        if index%25==0:
            print(f"Rendered {index}/{len(graphics)}",flush=True)
    file = "manifest.json" if not args.graphics or args.merge else "sample-manifest.json"
    write(OUT/file,manifest)


if __name__ == "__main__":
    main()
