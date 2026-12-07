"""Rebuild independently designed surface details on the reviewed 4× geometry."""

from argparse import ArgumentParser
from hashlib import sha256
from html import escape
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from assemblies import SCENES, paint_line, phase_in_canvas
from batch_prepare import OUT, read, write
from render import Atlas, check_maps, normal_channels
from review import straight_edges


REVISION = OUT / "review/revision-2"
OLD = REVISION / "before"
STAGING = REVISION / "detail-stage"
EXTERIOR = {"albedo": 0, "faces": 0, "normal": (128, 128, 255), "ao": 255, "roughness": 255}
BEAM = {0x0141, 0x0142, 0x0143, 0x0144, 0x019C, 0x019D, 0x019E, 0x019F, 0x01A0, 0x01A1, 0x01A2}
CUT_LOGS = {0x0145, 0x0146, 0x0147, 0x0148, 0x019B, 0x01A3, 0x01A8, 0x01B5, 0x01B9,
            0x01CB, 0x01CC, 0x01CD, 0x01CE, 0x01F3, 0x0229, 0x0233, 0x02E1}
UNIQUE = {0x020D, 0x021B, 0x021C, 0x023F, 0x0240, 0x02DD, 0x02ED, 0x02EE}
GEM_PALETTES = {
    "023B": (118, 190, 250), "023C": (40, 205, 131), "023D": (241, 134, 53),
    "023E": (223, 45, 57), "024B": (197, 47, 62), "02DA": (94, 211, 155),
}
FINDINGS = {
    "plaster": "Build an independent load-bearing perimeter and joined header. Distinguish infill, timber and buttress.",
    "beam": "Put long grain along the member, with brighter end grain and a shadowed lower face.",
    "pole": "Shade a round shaft separately from its cut end. Preserve the shaft position and attachment height.",
    "sandstone": "Separate pale ashlar, broad pilaster fields and moulded cap/base. Reserve visible joints for masonry.",
    "granite": "Reduce cool striations and scale joints to rough individual stones and split caps.",
    "dungeon": "Rebuild mossy individual blocks and the stone-clad hinge rather than sheet slate.",
    "cave": "Build naturally rounded rock relief with standing fracture lines and separate sediment shelves.",
    "lattice": "Restore the wood and rattan weave, its binding and support poles in the panel coordinates.",
    "hide": "Restore the stitched earth-tone hide, pole and binding as distinct components.",
    "tent": "Differentiate blue, blue-green, lavender and gray textile sets and show poles apart from the fabric.",
    "marble": "Give smooth stone its cool body, face-dependent light and variant-specific bands or column joints.",
    "metal": "Restore light metal panels, a jointed trim and distinct controls on control-panel variants.",
    "stakes": "Separate individual rounded stakes, shaded shafts, and cut or riven timber ends.",
    "panel": "Restore the distinct timber-panel families, their posts, grain, joints and fasteners.",
    "hatch": "Place iron perimeter, handle and timber boards on the same horizontal projection axes.",
    "unique": "Replace the generic surface overlay with an independent design for the particular prop.",
    "gemcolor": "Preserve brightness and facets while restoring the material color that distinguishes the prop.",
    "projection": "Fit a measurable outer transition while preserving the independent prop and material.",
}


def family(graphic, item, entry):
    gid = int(graphic, 16)
    name = item["name"]
    if gid in UNIQUE:
        return "unique"
    if graphic in GEM_PALETTES:
        return "gemcolor"
    if graphic == "0313":
        return "projection"
    if entry["design"]["master"] != "boards/material-surfaces.png":
        return None
    if name == "patch":
        return None
    if "trap door" == name:
        return "hatch"
    if 0x020F <= gid <= 0x021A:
        return None
    if gid in BEAM:
        return "beam"
    if gid in CUT_LOGS:
        return "pole"
    if "plaster" in name or name == "archway" or gid == 0x0149 or entry["material"] == "plaster":
        return "plaster"
    if gid in (0x01EC, 0x01EE, 0x01EF):
        return "sandstone"
    if 0x02C7 <= gid <= 0x02D9 or 0x0354 <= gid <= 0x0365:
        return "granite"
    if "sandstone" in name or entry["material"] == "sandstone":
        return "sandstone"
    if "cave" in name:
        return "cave"
    if "dungeon" in name or (name == "secret door" and gid < 0x0324):
        return "dungeon"
    if name == "tent wall":
        return "tent"
    if 0x01A5 <= gid <= 0x01B0:
        return "lattice"
    if 0x01B6 <= gid <= 0x01C9 or 0x022C <= gid <= 0x022F:
        return "hide"
    if 0x021D <= gid <= 0x022B:
        return "stakes"
    if entry["material"] == "marble":
        return "marble"
    if name == "metal wall":
        return "metal"
    if 0x0334 <= gid <= 0x0353:
        return "panel"
    if entry["material"] == "granite":
        return "granite"
    return None


class Frame:
    def __init__(self, pixels, entry):
        self.mask = pixels[..., 3] >= 128
        self.y, self.x = np.indices(self.mask.shape, dtype="f") / 4 + .125
        d = entry["design"]
        self.x0, self.y0, self.x1, self.y1 = np.array(d["bbox4x"]) / 4
        self.w = self.x1-self.x0
        self.h = self.y1-self.y0
        self.u = (self.x-self.x0)/self.w
        self.vertical = (self.y-self.y0)/self.h
        slopes = d["assemblyAxes"]
        split = d.get("faceSplitPx")
        self.right = self.x >= split if split is not None else np.zeros_like(self.mask)
        self.phase = self.y-self.x*(slopes[0] if slopes else 0)
        self.center = self.u
        self.face_width = np.full(self.mask.shape, self.w)
        if split is not None:
            self.phase = np.where(self.right, self.y+self.x-2*split, self.phase)
            left_width, right_width = max(split-self.x0,1), max(self.x1-split,1)
            self.center = np.where(self.right,(self.x-split)/right_width,(self.x-self.x0)/left_width)
            self.face_width = np.where(self.right,right_width,left_width)
        self.face_x = self.center*self.face_width
        lowest = np.quantile(self.phase[self.mask], .97)
        highest = np.quantile(self.phase[self.mask], .035)
        self.v = lowest-self.phase
        self.span = max(1, lowest-highest)
        self.t = self.v/self.span
        support = np.flatnonzero(self.mask.any(axis=0))
        top = np.interp(np.arange(self.mask.shape[1]),support,np.argmax(self.mask[:,support],axis=0))/4
        bottom = np.interp(np.arange(self.mask.shape[1]),support,self.mask.shape[0]-np.argmax(self.mask[::-1,support],axis=0))/4
        self.from_top = self.y-top[None,:]
        self.from_bottom = bottom[None,:]-self.y
        self.edge = cv2.distanceTransform(np.uint8(self.mask),cv2.DIST_L2,5)/4

    def grain(self, atlas, material, seed, x=None, y=None, neutral=0):
        xx = self.face_x if x is None else x
        yy = self.v if y is None else y
        grain = atlas.sample(material, xx*8, yy*6, seed)
        if neutral:
            grain = grain*(1-neutral) + np.mean(grain,axis=2)[...,None]*neutral
        return grain


def shade(rgb, amount):
    return rgb*np.asarray(amount)[...,None] if np.ndim(amount) else rgb*amount


def mix(a, b, t):
    if np.ndim(t):
        t = np.asarray(t)[...,None]
    return a*(1-t)+np.asarray(b)*t


def rated(rgb, color, strength):
    lum = rgb.mean(axis=2)
    luminance = np.maximum(lum, 5)
    target = np.asarray(color) * (luminance[...,None]/145)
    return mix(rgb, target, strength)


def near(values, position, radius):
    return np.clip(1-np.abs(values-position)/radius,0,1)


def strips(rgb, depth, world, heights, color, width, relief):
    for height in heights:
        band = near(world,height,width)
        rgb = mix(rgb,color,band*.8)
        depth += band*relief
    return rgb


def load_bearing_wood(frame, atlas, seed):
    grain = frame.grain(atlas, "wood", seed, frame.x*1.7, frame.y*.27)
    return rated(grain, (139,105,71), .74)


def stone_faces(frame, grain, seed, course, block, smooth):
    uv = frame.face_x
    v = frame.v
    irregularity = (np.sin(uv*1.05+v*.36)*.47+np.sin(uv*.44-v*.76)*.68)*(1-smooth)
    joint = (v+irregularity)/course
    row = np.floor(joint)
    av = np.mod(v+irregularity,course)
    column = uv+np.mod(row,2)*block*.52
    au = np.mod(column+np.sin(av*.47)*.78*(1-smooth), block)
    dv = np.minimum(av,course-av)
    du = np.minimum(au,block-au)
    depth = np.clip((np.minimum(dv,du)-.25)*1.05,0,1.0)
    bevel = np.sqrt(depth)
    dapple = np.sin(row*1.72+np.floor(column/block)*3.45+seed*.73)
    light = (.91+ .11*dapple + np.clip((au-du)/block,0,.4)*.09
             + .11*near(dv,1.45,1.0) - .15*near(du,.35,.65))
    return shade(grain,light*(.49+.51*bevel)),depth*2.4


def design_surface(g, item, entry, previous, atlas):
    group = family(g,item,entry)
    if group=="unique":
        return unique_sprite(g,item,entry,previous,atlas)
    seed = int(g,16)
    q=Frame(previous,entry)
    depth = q.edge*.04
    material = entry["material"]
    opacity = q.mask.copy()

    if group=="gemcolor":
        rgb=rated(previous[...,:3].astype("f"),GEM_PALETTES[g],.68)
        return finish(q,rgb,depth+rgb.mean(2)*.035,opacity,material)

    w=q.w
    wood=lambda: load_bearing_wood(q,atlas,seed)
    face_light=np.where(q.right,.78,1.04)
    pct=np.clip(q.center,0,1)

    if group=="plaster":
        grain = shade(rated(q.grain(atlas,"plaster",seed,neutral=.75), (193,179,156), .72),.87)
        unframed = seed in (0x014A,0x0208,0x0209,0x020B,0x020C)
        lean = 1 if entry["design"]["assemblyAxes"]==[1] else -1
        border = np.minimum(pct,1-pct)*q.face_width
        outer = border<np.minimum(2.35,q.face_width*.15)
        header = q.from_top < (5.1 if w>=18 else 3.65)
        plinth = (q.from_bottom < 3.0)&(q.v < 9.0)
        support = np.zeros_like(q.mask)
        if seed in (0x012C,0x0131,0x014C,0x014D,0x014E,0x014F,0x0150,0x0151,0x0152,0x0153):
            slash = np.abs(pct-.14-.71*(1-q.t if lean>0 else q.t)) < .096
            support |= slash & ((q.t>.13)&(q.t<.81)) & (q.edge>1.5)
            if 0x014C <= seed <= 0x0151:
                brace = np.abs(pct+.79*q.t-.79) < .065
                support |= brace & (q.t>.27)&(q.t<.86)
                support |= np.abs(q.t-.69)<.019
        if seed in (0x0154,0x0155):
            # A timber head band leaves the independent window opening untouched.
            support |= (q.t>.79)&(q.t<.84)
            support |= (q.edge<1.58)&(q.t>.28)&(q.t<.73)&(pct>.18)&(pct<.88)
        if seed in (0x013C,0x013D,0x013E,0x013F,0x0140):
            outer &= q.edge>1.4
        timber = (outer|header|plinth|support) & bool(not unframed)
        rgb=np.where(timber[...,None],shade(wood(),.86),grain)
        edge_bevel = near(q.from_top,3.6,.85)*header
        rgb=shade(rgb,1 + .17*edge_bevel)
        depth += timber*1.9 + edge_bevel*.75
        material="plaster"
    elif group in ("beam","pole","stakes","panel"):
        rgb=wood()
        material="wood"
        if group=="pole":
            roundness = np.sqrt(np.maximum(0,1-(2*q.u-1)**2))
            top_depth = max(1.1,w*.34)
            cap = q.from_top<top_depth
            rings=np.cos(np.hypot((q.u-.52)*w,(q.from_top-top_depth*.45)*2.0)*2.6)
            end=rated(q.grain(atlas,"wood",seed+27,q.x*.45,q.y*.85),(148,133,88),.7)
            end=shade(end,.90+.15*rings+.06*near(q.from_top,top_depth,.55))
            rgb=np.where(cap[...,None],end,shade(rgb,.45+.57*roundness+.18*near(q.u,.30,.27)))
            depth+=roundness*3.1 + cap*1.0
        elif group == "beam":
            top=q.from_top<max(1.7,min(w*.23,5.5))
            member=q.from_top if seed in (0x0141,0x0142,0x0143,0x0144) else q.phase
            runs=q.grain(atlas,"wood",seed,member*1.5,q.x*.36)
            rgb=np.where(top[...,None],shade(rated(runs,(157,125,77),.63),1.22),shade(rgb,.68))
            band=near(q.from_top,5.3,1.4)
            rgb=shade(rgb,1+.19*band)
            depth+=top*1.3+band*1.2
        else:
            rounded=group=="stakes"
            board=np.mod(q.face_x+.45,4.20 if rounded else 4.6)
            level=board/(4.20 if rounded else 4.6)
            groove=np.minimum(board,(4.20 if rounded else 4.6)-board)
            form=np.sqrt(np.maximum(1-(level*2-1)**2,0)) if rounded else np.clip(groove,0,1)
            rgb=shade(rgb,.46+.46*form + .14*near(level,.31,.27))
            depth+=form*2.3
            if rounded:
                pointed=seed<=0x0223
                tip_len=9 if pointed else 2.4
                endgrain=rated(q.grain(atlas,"wood",seed+39,q.x*.66,q.y*.7),(172,160,103),.83)
                tip=(q.from_top<tip_len*(.53+.47*form))
                rgb=np.where(tip[...,None],shade(endgrain,.91+.23*form),rgb)
                depth+=tip*1.0
            elif seed<=0x0343:
                railed=(q.from_top<4.2)|(q.from_bottom<3.6)|(q.center<.092)|(q.center>.91)
                rail=rated(q.grain(atlas,"wood",seed+72,q.from_top*1.8,q.x*.34),(148,107,70),.74)
                rgb=np.where(railed[...,None],shade(rail,1.03),rgb)
                pins=railed&(near(np.mod(q.face_x+.50,7.0),3.55,.72)>.52)&((q.from_top<3.5)|(q.from_bottom<3.0))
                rgb=np.where(pins[...,None],np.array([65,62,55]),rgb)
                depth+=railed*1.1+pins*.55
    elif group in ("sandstone","granite","dungeon","marble"):
        if group=="sandstone":
            grain = shade(rated(q.grain(atlas,"sandstone",seed,neutral=.90),
                                 (195,162,110),.84),1.07)
            course,block,smooth=20,20,.75
            if 0x0173 <= seed <= 0x019A or seed in (0x01B3,0x01B4,0x01CA,0x01EC,0x01EE,0x01EF):
                course,block=25.5,18
            material="sandstone"
        elif group=="marble":
            grain=rated(q.grain(atlas,"marble",seed,neutral=.85),(167,179,177),.82)
            grain=mix(grain,(137,150,146),.28)
            course,block,smooth=26,24,.87
            material="marble"
        elif group=="dungeon":
            grain=rated(q.grain(atlas,"granite",seed,neutral=.73),(116,118,87),.76)
            moss=np.clip((np.sin(q.x*.56+q.y*.17)*np.cos(q.y*.39-q.x*.2)+.1)*.50,0,.58)
            grain=mix(grain,(70,79,39),moss)
            course,block,smooth=12,13,.34
            material="slate"
        else:
            sandy=seed<0x02C7
            grain=rated(q.grain(atlas,"granite",seed,neutral=.78),
                        (138,125,101) if sandy else (143,145,128),.76)
            course=17.0 if sandy else 23.5
            block=17.0 if sandy else 19.0
            smooth=.29 if sandy else .48
            if "ruined" in item["name"]:
                course,block,smooth=11,11,.22
            material="granite"
        stone,body=stone_faces(q,grain,seed,course,block,smooth)
        flat = group=="marble" or (group=="sandstone" and (0x024C<=seed<=0x025B or seed in (0x0195,0x0196)))
        if flat:
            edge=near(q.center,.08,.085)+near(q.center,.92,.085)
            rgb=shade(grain,.94+edge*.12)
            body=edge*.4
            broad_trim=group=="sandstone" or 0x0297<=seed<=0x02A0 or 0x02A7<=seed<=0x02AE or 0x02B9<=seed<=0x02BC
            carved=seed in (0x029D,0x029E,0x029F,0x02A0,0x02A7,0x02A8,0x02A9,0x02AD,0x02AE,0x02B9,0x02BA,0x02BB,0x02BC)
            if broad_trim:
                heights=[2.0,5.4,max(q.span-3.8,5.4)]
                if carved:
                    heights.extend((8.0,max(q.span-7.3,8.0)))
                rgb=strips(rgb,body,q.v,heights,(154,156,139) if group=="marble" else (151,117,73),1.15,.95)
            column="column" in item["name"] or 0x0258<=seed<=0x025B
            if column:
                central=np.sqrt(np.maximum(0,1-(2*q.u-1)**2))
                shaft=(q.t>.15)&(q.t<.78)
                rgb=shade(rgb,np.where(shaft,.61+central*.48,1.04))
                rgb=strips(rgb,body,q.t,[.13,.15,.19,.76,.80,.84],(151,147,128),.017,.66)
                body+=shaft*central*2.6
            elif 0x024C<=seed<=0x025B:
                chamfer=near(q.center,.14,.037)+near(q.center,.86,.037)
                arch=np.abs(q.t-.73-(1-(2*pct-1)**2)*.10)<.025
                inset=(chamfer>.25)&(q.t>.13)&(q.t<.77)|arch
                rgb=shade(rgb,1-.29*inset)
                body -= inset*.7
            if 0x0295<=seed<=0x02AE or 0x0252<=seed<=0x0254:
                opening_edge=(q.edge<1.4)&(q.edge>.18)&(q.t>.25)&(q.t<.82)&(pct>.16)&(pct<.84)
                rgb=shade(rgb,np.where(opening_edge,.68,1.0))
                body+=opening_edge*.6
        else:
            rgb=stone
            if group=="sandstone" and seed in (0x0164,0x0167,0x018A,0x018B,0x018C,0x018D):
                low=np.abs(q.t-.54)<.106
                steps=near(q.t,.45,.023)+near(q.t,.64,.024)
                relief=(1-np.abs(np.mod(q.face_x+2.,5.7)/2.85-1))
                incised=low * (.4+.39*relief)
                rgb=shade(rgb,1-.39*incised + .30*steps)
                body+=steps*1.35-incised*.61
        top=q.from_top<np.minimum(4.9,np.maximum(q.face_width*.21,1.75))
        rgb=np.where(top[...,None],shade(grain,1.16),rgb)
        depth += body+top*1.28
        if 0x028B<=seed<=0x0290:
            iron = q.vertical > (.67 if seed in (0x028B,0x028C) else -.1)
            if seed >=0x028D:
                iron = q.vertical < (.57 if w>18 else .62)
            slender = q.edge<1.9
            iron &= slender
            steel=q.grain(atlas,"iron",seed+65)
            steel=rated(steel,(64,66,69),.74)
            rgb=np.where(iron[...,None],shade(steel,.69+q.edge*.35),rgb)
            depth+=iron*.9
    elif group=="cave":
        material="slate"
        roundness=np.sqrt(np.maximum(0,1-(2*pct-1)**2))
        bend=(np.sin(q.vertical*5.7)*2.9+np.cos(q.vertical*8.7)*1.1)
        ridges=np.cos((q.face_x+bend)*1.03+np.sin(q.y*.15)*.84)
        fractures=np.maximum(0,ridges-.52)
        grain=q.grain(atlas,"granite",seed,(q.face_x+bend)*1.55,q.y*.61,.74)
        grain=rated(grain,(139,135,103),.83)
        secondary=q.grain(atlas,"slate",seed+39,q.x*.47,q.y*1.67,.65)
        rgb=mix(grain,rated(secondary,(135,128,103),.76),.29)
        rgb=shade(rgb,.56+roundness*.33+fractures*.37+near(q.edge,1.7,1.3)*.09)
        depth+=roundness*2.1+fractures*1.6
    elif group in ("lattice","hide","tent"):
        roll=np.sin(q.face_x*.22+q.y*.09)
        ribs=np.mod(q.face_x+.3,3.7)
        string=np.mod(q.v+.4,3.85)
        material="jute" if group in ("lattice","tent") else "hide"
        if group=="lattice":
            crossing=(np.floor((q.face_x+.3)/3.7)+np.floor((q.v+.4)/3.85))%2
            upright=near(ribs,1.85,1.44)
            weft=near(string,1.925,1.47)
            weave=np.where(crossing > 0, upright, weft)
            fiber=q.grain(atlas,"wood",seed,q.x*1.12,q.y*.67,.54)
            rgb=shade(rated(fiber,(127,120,78),.75),.51+.55*weave+.17*np.maximum(upright,weft))
            depth+=np.maximum(upright,weft)*1.7+weave*.63
        else:
            grain=q.grain(atlas,material,seed,q.x*.72,q.y*.60,.9)
            color=(119,106,64)
            if group=="tent":
                color=(73,109,129) if seed<0x0200 else (61,114,105) if seed<0x02DE else (93,108,137) if seed<0x0300 else (139,144,142)
            rgb=shade(rated(grain,color,.88),.79+.17*roll+.25*np.sqrt(np.maximum(0,1-(2*q.u-1)**2)))
            depth+=roll*.9
        hems = (q.from_top<1.65) | ((q.from_bottom<1.3)&(group!="tent"))
        knots = hems & (near(np.mod(q.x+.68,4.7),1.65,.77)>.31)
        rgb=np.where(hems[...,None],shade(rgb,.75),rgb)
        rgb=np.where(knots[...,None],mix(rgb,(191,164,115),.68),rgb)
        depth += hems*.8+knots*.81
        post=np.zeros_like(q.mask)
        if group=="lattice":
            post=(pct<.09)|(pct>.93)|(q.from_top<1.7)
        if group=="hide":
            sides = (pct<.16)|(pct>.88)
            post=sides & ((q.from_top<2.9) | (q.from_bottom<3.5) | (w<30) |
                          (entry["design"]["faceSplitPx"] is not None))
        if group=="tent" and seed in (0x01F1,0x01F2,0x01F4,0x01F5,0x01F6,0x01F7,0x0231,0x0232,
                                       0x0234,0x0235,0x0236,0x0237,0x02DF,0x02E0,0x02E2,0x02E3,
                                       0x02E4,0x02E5,0x02E9,0x02EA,0x02EB,0x02EC,0x0369,0x036A):
            peak=np.argmin(np.where(q.mask,q.y,10_000))
            pole_x=q.x.ravel()[peak]
            post=(np.abs(q.x-pole_x)<1.67)&(q.vertical>.115)&(q.edge<3.4)
        rgb=np.where(post[...,None],shade(wood(),.84+.30*near(q.edge,1,1.2)),rgb)
        depth+=post*1.6
    elif group=="metal":
        material="iron"
        metal=rated(q.grain(atlas,"iron",seed,neutral=.82),(158,160,157),.75)
        diamond=np.abs(np.mod(q.face_x+.2,9.2)-4.6)+np.abs(np.mod(q.v,11.5)-5.75)*.67
        seam=(diamond>7.4)*.10
        rgb=shade(mix(metal,(140,144,143),.28),.95-seam)
        rails=(q.from_top<3.2)|(q.from_bottom<3.3)|(np.abs(q.t-.65)<.028)
        rgb=np.where(rails[...,None],shade(metal,1.30),rgb)
        depth+=rails*1.7-seam*4
        if seed in (0x02AF,0x02C6,0x02F5,0x02F6,0x02F7,0x02F8,0x030F):
            panel=(pct>.15)&(pct<.87)&(q.t>.36)&(q.t<.55)
            rgb=np.where(panel[...,None],(42,49,48),rgb)
            distance=np.square((pct-np.round(pct*8)/8)*9.)+np.square((q.t-np.round(q.t*13)/13)*15)
            led=panel&(distance<.25)
            slot=np.clip(np.int32(np.floor(pct*3)),0,2)
            colors=np.array([(198,91,70),(216,163,59),(109,185,110)])
            rgb=np.where(led[...,None],shade(colors[slot],.79+np.maximum(.25-distance,0)),rgb)
            depth+=panel*.6+led*.8
    elif group=="hatch":
        material="wood"
        return hatch(q,atlas,seed)
    else:
        raise ValueError((g,group))
    rgb=shade(rgb,face_light)
    return finish(q,rgb,depth,opacity,material)


def finish(q,rgb,depth,opacity,material):
    rgba=np.zeros((*opacity.shape,4),dtype="u1")
    rgba[opacity,:3]=np.uint8(np.clip(rgb[opacity],0,255))
    rgba[opacity,3]=255
    return normal_channels(rgba,depth,material,q.right),material


def hatch(q,atlas,seed):
    cx,cy=(q.x0+q.x1)/2,(q.y0+q.y1)/2
    wire=(q.x-cx)+(q.y-cy)
    across=(q.x-cx)-(q.y-cy)
    if seed in (0x02C2,0x02C4):
        wire,across=across,wire
    wood=q.grain(atlas,"wood",seed,across*1.12,wire*.48)
    wood=rated(wood,(153,103,60),.7)
    black=q.grain(atlas,"iron",seed,wire*.82,across*.91)
    black=rated(black,(79,80,73),.67)
    seam=np.minimum(np.mod(across,6.1),6.1-np.mod(across,6.1))
    rgb=shade(wood,.69+np.clip(seam*.67,0,.41))
    edge=q.edge<1.52
    brace=np.abs(wire)<1.11
    rgb=np.where((edge|brace)[...,None],black,rgb)
    oval=np.hypot((wire-3.)*.9,across*1.45)
    grip=np.abs(oval-3.55)<.61
    if seed!=0x02C5:
        rgb=np.where(grip[...,None],(131,125,98),rgb)
    else:
        rgb=shade(rgb,.68)
    depth=q.edge*.15+np.clip(seam*.67,0,.67)+(edge|brace)*1.1+grip*.72
    return finish(q,rgb,depth,q.mask,"wood")


def unique_sprite(g,item,entry,previous,atlas):
    q=Frame(previous,entry)
    seed=int(g,16)
    if seed==0x020D:
        # Two metal ears hold a coil of braided rope in the center.
        ellipse=np.hypot((q.u-.5)*2,(q.vertical-.50)*2)
        links=(q.vertical<.23)|(q.vertical>.77)
        grain=rated(q.grain(atlas,"wood",seed),(124,94,67),.79)
        rope=near(np.mod(q.y+q.u*2.3,2.6),1.37,1.4)
        rgb=shade(grain,np.where(links,.62,.55+.43*rope))
        hole=links&(np.abs(q.u-.50)<.17)&(ellipse<.78)
        return finish(q,rgb,rope*1.1,q.mask&~hole,"wood")
    if seed in (0x021B,0x021C,0x023F,0x0240):
        dx,dy=q.u-.5,q.vertical-.50
        if seed==0x023F:
            opacity=(np.abs(dx)*1.90+np.abs(dy)*1.90)<.93
            d=np.abs(dx)*1.90+np.abs(dy)*1.90
            body=np.where(dx*dy>0,.93,1.15)
            rgb=np.zeros((*q.mask.shape,3),dtype="f")
            rgb[:]=[220,89,30]
            rgb=shade(rgb,body+.60*near(d,.79,.13)+.64*near(dx,-.13,.14))
            return finish(q,rgb,d*-2.,opacity,"gem")
        if seed==0x0240:
            opacity=q.mask
            faceted=np.where(dx>.04,1.17,.76)+.45*near(dx,.05,.09)
            rgb=np.zeros((*q.mask.shape,3),dtype="f")
            rgb[:]=[127,73,193]
            footing=q.vertical>.81
            rgb=np.where(footing[...,None],(103,91,79),shade(rgb,faceted))
            return finish(q,rgb,faceted*2.0,opacity,"gem")
        palette=(202,101,48) if seed==0x021B else (105,144,57)
        roundness=np.sqrt(np.maximum(0,1-(dx*2)**2-(dy*2)**2))
        opacity=(roundness>.02)
        rgb=np.zeros((*q.mask.shape,3),dtype="f")
        rgb[:]=palette
        rgb=shade(rgb,.59+roundness*.48+.36*near(dx+dy,-.27,.25)*roundness)
        return finish(q,rgb,roundness*2.5,opacity,"hide")
    if seed==0x02DD:
        # Two free roller ends and a writing field on a new parchment design.
        cx,cy=(q.x0+q.x1)/2,(q.y0+q.y1)/2
        a=(q.x-cx)*.71+(q.y-cy)*.71
        b=-(q.x-cx)*.71+(q.y-cy)*.71
        aa,bb=q.w*.388,q.h*.322
        sheet=(np.abs(a)<aa)&(np.abs(b)<bb)
        end=np.abs(np.abs(b)-bb)<1.54
        rod=end&(np.abs(a)<aa+2.0)
        mask=sheet|rod
        page=shade(rated(q.grain(atlas,"plaster",seed,a*.71,b*.67),(226,192,130),.95),.79)
        wood=rated(q.grain(atlas,"wood",seed,b*.69,a*.79),(135,93,45),.82)
        roller=np.where(np.abs(a)>aa,1,.37)
        rgb=np.where(rod[...,None],mix(page,wood,roller),page)
        strokes=(near(np.mod(b+bb+.10,2.25),1.44,.44)>.28)&(np.abs(a)<aa*.68)&(np.abs(b)<bb*.70)
        nicks=(np.sin(a*3.)+.4*np.sin(a*7+b*3)>-.52)
        rgb=np.where((strokes&nicks)[...,None],mix(rgb,(63,78,102),.66),rgb)
        depth=rod*1.62+sheet*.66-strokes*.12
        return finish(q,rgb,depth,mask,"jute")
    if seed in (0x02ED,0x02EE):
        # Three cylindrical bridge timbers, each with independent bindings.
        cx,cy=(q.x0+q.x1)/2,(q.y0+q.y1)/2
        dx,dy=q.x-cx,q.y-cy
        wire,across=(dx+dy,dx-dy) if seed==0x02EE else (dx-dy,dx+dy)
        separation=q.w*.25
        ordinals=np.rint(across/separation)
        radius=separation*.34
        r=across-ordinals*separation
        rounded=np.sqrt(np.maximum(0,1-(r/radius)**2))
        length=q.w*.53*(1-.10*np.abs(ordinals))
        endcap=np.clip((np.abs(wire)-length+2.4)/2.4,0,1)
        wood=q.grain(atlas,"wood",seed,r*.94,wire*.32)
        wood=rated(wood,(151,100,55),.66)
        rope=(np.abs(wire)>length-3.8)&(np.abs(wire)<length-2.5)
        mask=(np.abs(ordinals)<=1)&(np.abs(r)<radius)&(np.abs(wire)<length)
        grip=np.abs(np.sin(wire*2.7+r*3.2))*.16
        rgb=shade(wood,.53+.52*rounded+.13*endcap)
        rgb=np.where(rope[...,None],mix(rgb,shade((177,155,109),.84+grip),.79),rgb)
        return finish(q,rgb,rounded*3.2+rope*.7,mask,"wood")
    raise ValueError(g)


def align_outlying_edges(g, maps, item):
    """Fit a measured edge to the original projected direction and ease the repaint."""
    with Image.open(OUT/item["source"]) as source:
        reference=np.array(source.convert("RGBA"))[...,3]>=128
    if g in ("023F","02DD","02ED","02EE"):
        return maps, []
    candidate=maps["albedo"][...,3]>=128
    corrections=[]
    for spec in straight_edges(reference,candidate):
        if spec["withinTolerance"]:
            continue
        lower=spec["edge"]=="lower"
        w=candidate.shape[1]
        visual_extent=np.flatnonzero(candidate.any(axis=0))
        first,last=visual_extent[0],visual_extent[-1]+1
        a,b=spec["columnsOriginalPx"]
        chosen=np.arange(a,b)
        source=(len(reference)-1-np.argmax(reference[::-1],axis=0) if lower else np.argmax(reference,axis=0))
        slope,intercept=np.polyfit(chosen,source[chosen],1)
        xs=np.arange(max(a*4-3,first),min(b*4+3,last,w))
        medium=4*chosen+2
        alpha=maps["albedo"][...,3]>=128
        if not len(xs) or not alpha[:,xs].any(axis=0).all():
            continue
        current=(len(alpha)-1-np.argmax(alpha[::-1],axis=0) if lower else np.argmax(alpha,axis=0))
        dy_median=np.median(current[medium]-(slope*medium+4*intercept))
        desired=np.rint(slope*xs+4*intercept+dy_median).astype("i")
        pad=np.minimum(np.clip((xs-a*4+3)/3,0,1),np.clip((b*4+3-xs)/3,0,1))
        delta=np.rint((desired-current[xs])*pad).astype("i")
        yy=np.arange(len(alpha))[:,None]
        inside = (desired[None,:]-yy) if lower else (yy-desired[None,:])
        taper=np.clip(1-np.maximum(inside-3,0)/11,0,1)
        sample=yy-np.rint(delta*taper).astype("i")
        outside=(sample<0)|(sample>=len(alpha))
        sample=np.clip(sample,0,len(alpha)-1)
        altered={}
        for channel,pixels in maps.items():
            moved=pixels[sample,xs]
            moved[outside]=EXTERIOR[channel]
            result=pixels.copy()
            result[:,xs]=moved
            altered[channel]=result
        revised=altered["albedo"][...,3]>=128
        height=(np.ptp(np.nonzero(revised)[0])+1)/4
        orig=item["bbox"]
        if abs(height-(orig[3]-orig[1]))>1.25:
            continue
        maps=altered
        corrections.append(spec)
    return maps,corrections


def candidate(g, item, entry, atlas, items):
    with Image.open(OLD/f"{g}.png") as im:
        previous = np.array(im.convert("RGBA"))
    if family(g,item,entry)=="projection":
        maps={channel:np.array(Image.open(OUT/record["file"]))
              for channel,record in entry["channels"].items()}
        material=entry["material"]
    else:
        maps, material = design_surface(g,item,entry,previous,atlas)
    if g in {"020D","021B","021C","023F","0240","02DD","02ED","02EE"}:
        maps=fit_prop(item,maps)
    maps,corrections=align_outlying_edges(g,maps,item)
    for scene,lines in SCENES.values():
        for line in lines:
            if line.direction:
                for face in line.faces:
                    if face.graphic==g:
                        paint_line(maps["albedo"],line,face,phase_in_canvas(scene,line,face,items))
    check_maps(maps,item["size"])
    return maps,material,corrections


def fit_prop(item,maps):
    """Place independently rendered props inside the recorded native footprint."""
    rgba=maps["albedo"]
    y,x=np.nonzero(rgba[...,3]>=128)
    source=(int(x.min()),int(y.min()),int(x.max())+1,int(y.max())+1)
    left,top,right,bottom=(int(v)*4 for v in item["bbox"])
    w,h=right-left,bottom-top
    result={}
    for channel,pixels in maps.items():
        cropped=Image.fromarray(pixels).crop(source)
        scaled=np.asarray(cropped.resize((w,h),Image.Resampling.NEAREST))
        target=np.empty_like(pixels)
        target[:]=EXTERIOR[channel]
        target[top:bottom,left:right]=scaled
        result[channel]=target
    return result


def publish(items, revised):
    manifest=read(OUT/"manifest.json")
    for g in revised:
        data=manifest["items"][g]
        staged=read(STAGING/g/"revision.json")
        for name,rec in data["channels"].items():
            source=STAGING/g/f"{name}.png"
            target=OUT/rec["file"]
            target.write_bytes(source.read_bytes())
            rec["sha256"]=sha256(target.read_bytes()).hexdigest()
        data["material"]=staged["material"]
        data["design"]["detailReview"]=staged["detailReview"]
        data["design"]["projectionCorrections"]=staged["projectionCorrections"]
        bbox=staged["bbox4x"]
        data["design"]["bbox4x"]=bbox
        data["design"]["visibleHeightDeviationOriginalPx"]=abs((bbox[3]-bbox[1])/4
                                                              -(items[g]["bbox"][3]-items[g]["bbox"][1]))
        write(OUT/f"sprites/{g}/meta.json",data)
    write(OUT/"manifest.json",manifest)


def inspect_board(items, graphics, tag, use_staged, number):
    names=["UO original","Before","Revised"]
    canvas=Image.new("RGB",(1320, min(len(graphics),4)*222),"#28323b")
    draw=ImageDraw.Draw(canvas)
    font=ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc",15)
    for i,g in enumerate(graphics):
        row=i*222
        draw.text((10,row+6),f"{g}   {items[g]['name']}   ·   {tag}",font=font,fill="#fff1d6")
        for k,n in enumerate(names):
            left = k*440
            draw.rectangle((left+8,row+28,left+432,row+214), fill="#172027")
            draw.text((left+16,row+35),n,font=font,fill="#e5ded3")
            final=STAGING/g/"albedo.png" if use_staged else OUT/f"sprites/{g}/{g}-albedo.png"
            paths=(OUT/items[g]["source"],OLD/f"{g}.png",final)
            w,h=items[g]["size"]
            scale=min(350/w,152/h,4)
            width,height=round(w*scale),round(h*scale)
            with Image.open(paths[k]) as raw:
                sprite=raw.convert("RGBA").resize((width,height),Image.Resampling.NEAREST if not k else Image.Resampling.LANCZOS)
            canvas.paste(sprite,(left+220-width//2,row+210-height),sprite)
    path=REVISION/f"details-{number:03d}.png"
    canvas.save(path)
    return {"file":path.relative_to(OUT).as_posix(),"graphics":graphics,"subject":tag}


def index_sheet(items, graphics, plans, number, use_staged=True):
    width,height=400,211
    cols=3
    rows=(len(graphics)+cols-1)//cols
    board=Image.new("RGB",(cols*width,rows*height),"#27313a")
    draw=ImageDraw.Draw(board)
    normal=ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc",13)
    for i,g in enumerate(graphics):
        x,y=(i%cols)*width,(i//cols)*height
        width0,height0=items[g]["size"]
        scale=min(124/width0,151/height0,4)
        w,h=round(width0*scale),round(height0*scale)
        name=f"{g} · {items[g]['name']} · {'edited' if plans[g] else 'retained'}"
        draw.text((x+8,y+6),name,font=normal,fill="#fff1da")
        for col,label in enumerate(("UO original","Before","Revised")):
            left=x+col*(width//3)
            draw.rectangle((left+4,y+27,left+width//3-4,y+height-7),fill="#171f25")
            draw.text((left+10,y+34),label,font=normal,fill="#ded6c9")
            final=(STAGING/g/"albedo.png" if plans[g] else OLD/f"{g}.png") if use_staged else (
                OUT/f"sprites/{g}/{g}-albedo.png"
            )
            path=(OUT/items[g]["source"],OLD/f"{g}.png",final)[col]
            with Image.open(path) as image:
                tile=image.convert("RGBA").resize((w,h),Image.Resampling.NEAREST if not col else Image.Resampling.LANCZOS)
            board.paste(tile,(left+(width//3-w)//2,y+height-10-h),tile)
    file=REVISION/f"details-sheet-{number}.png"
    board.save(file)
    return {"file":file.relative_to(OUT).as_posix(),"graphics":graphics}


def details_gallery(boards, grouped):
    parts=['<!doctype html><meta charset="utf-8"><title>Skara HD 012C–036A detail review</title>',
           '<meta name="viewport" content="width=device-width,initial-scale=1">',
           '<style>body{background:#1e2931;color:#eee7db;font:16px system-ui;max-width:1232px;margin:28px auto;padding:0 16px}a{color:#a7d1ec}img{width:100%;height:auto}details{margin:12px 0}summary{cursor:pointer}</style>',
           '<h1>012C–036A 原图、旧候选与细节修订</h1>',
           '<p><a href="../../index.html">批次预览</a> · <a href="details-review.json">逐件记录</a></p>',
           '<h2>按材质和构件查看代表件</h2>']
    for record in boards:
        filename=Path(record["file"]).name
        ids=" / ".join(record["graphics"])
        title=escape(f"{record['subject']} · {ids}")
        parts.append(f'<details><summary>{title}</summary><img loading="lazy" src="{filename}" alt="{title}"></details>')
    parts.append('<h2>500 件逐件对照</h2>')
    for record in grouped:
        filename=Path(record["file"]).name
        ids=record["graphics"]
        title=f"{ids[0]}–{ids[-1]} · {len(ids)} 件"
        parts.append(f'<details><summary>{title}</summary><img loading="lazy" src="{filename}" alt="{title}"></details>')
    (REVISION/"details.html").write_text("\n".join(parts)+"\n",encoding="utf-8")


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("graphics",nargs="*")
    parser.add_argument("--publish",action="store_true")
    parser.add_argument("--commit-staged",action="store_true")
    parser.add_argument("--preview",action="store_true")
    parser.add_argument("--refresh-preview",action="store_true",
                        help="Redraw all detail comparison boards from the published candidates only.")
    args=parser.parse_args()
    items=read(OUT/"items.json")
    if args.refresh_preview:
        report=read(REVISION/"details-review.json")
        plans={g:True for g in report["scope"]["revised"]}
        for number,record in enumerate(report["boards"],1):
            inspect_board(items,record["graphics"],record["subject"],False,number)
        for record in report["everyGraphicBoards"]:
            number=Path(record["file"]).stem.rsplit("-",1)[1]
            revisions={g:plans.get(g,False) for g in record["graphics"]}
            index_sheet(items,record["graphics"],revisions,number,use_staged=False)
        details_gallery(report["boards"],report["everyGraphicBoards"])
        print("Refreshed comparison boards from the published candidates")
        return
    if args.commit_staged:
        staged = read(REVISION/"details-review.json")
        revised = staged["scope"]["revised"]
        publish(items,revised)
        print("Published",len(revised),"staged detail candidates")
        return
    manifest=read(OUT/"manifest.json")["items"]
    atlas=Atlas()
    plans={g:family(g,items[g],manifest[g]) for g in items}
    revised=[]
    by_group={}
    for g in args.graphics or items:
        group=plans[g]
        if group is None:
            continue
        maps,material,corrections=candidate(g,items[g],manifest[g],atlas,items)
        d=STAGING/g
        d.mkdir(parents=True,exist_ok=True)
        for name,layer in maps.items():
            Image.fromarray(layer).save(d/f"{name}.png")
        with Image.open(d/"albedo.png") as im:
            bounds=list(im.getbbox())
        write(d/"revision.json",{"detailReview":group,"material":material,"bbox4x":bounds,
                                "projectionCorrections":corrections})
        revised.append(g)
        by_group.setdefault(group,[]).append(g)
        if len(revised)%50==0:
            print("rendered",len(revised),flush=True)
    if args.publish:
        publish(items,revised)
    if args.preview:
        groups=list(by_group.items())
        boards=[]
        for number,(group, members) in enumerate(groups,1):
            pins = {
                "plaster":["013C","014D","0154","0208"], "beam":["0141","0143","019C","01A2"],
                "pole":["0145","0147","01CB","0229"], "sandstone":["0164","0178","0195","0252"],
                "lattice":["01A5","01A7","01AD","01AF"], "hide":["01B6","01BC","01C4","022D"],
                "tent":["01F0","0230","02DE","0368"], "dungeon":["0241","0249","02F9","0315"],
                "cave":["025D","0262","026B","0274"], "marble":["0297","02A7","02AD","02BB"],
                "metal":["02AF","02F5","0312","0366"], "stakes":["021D","0221","0226","022A"],
                "panel":["0334","033F","0344","0351"], "granite":["01CF","028F","02CB","0355"],
                "hatch":["02C1","02C3","02C4","02C5"], "unique":["021B","023F","02DD","02ED"],
                "gemcolor":["023B","023C","023D","023E"],
            }
            shown=[g for g in pins.get(group,members[:4]) if g in members] or members[:4]
            boards.append(inspect_board(items,shown,group,not args.publish,number))
        compared = (args.graphics or list(items))
        grouped = [
            index_sheet(items, board["graphics"], plans, number)
            for number,board in read(OUT/"board-plan.json").items()
            if set(board["graphics"]).issubset(compared)
        ]
        details_gallery(boards, grouped)
        write(REVISION/"details-review.json",{
            "boards":boards,
            "everyGraphicBoards":grouped,
            "scope":{"visuallyCompared":compared,"revised":revised,
                     "revisionFamilies":{group:{"graphics":graphics,"description":FINDINGS[group]}
                                          for group,graphics in by_group.items()}},
            "unrevised":[g for g in items if g not in revised],
        })
    print("Detail candidates",len(revised),"in",len(by_group),"families")


if __name__=="__main__":
    main()
