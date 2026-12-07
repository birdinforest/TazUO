"""Bake the V4 surface materials from the concept board's material decisions."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[3]/'art/item/1f1c-1f4d-orthographic-v5/textures'
FAMILIES=('letteredWood','boneSurface','wovenCanvas','coal','emberVein','cord','bagLeather')


def lettering(size):
    board=Image.new('L',(size,size))
    pen=ImageDraw.Draw(board)
    font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Georgia Bold Italic.ttf',round(size*.186))
    pen.text((size*.50,size*.52),'BOWYER',font=font,anchor='mm',fill=255,stroke_width=round(size*.003))
    return np.asarray(board,dtype=np.float32)/255


def save(path,pixels):
    temp=path.with_suffix('.tmp')
    Image.fromarray(np.uint8(np.clip(pixels,0,1)*255+.5)).save(temp,format='PNG',compress_level=4)
    temp.replace(path)


def maps(name,u,v,new,mark):
    roughness=.80
    ao=np.full_like(u,.95)
    metal=np.zeros_like(u)
    high=np.sin(87*u+18*np.sin(18*v+3*u))*np.cos(71*v-7*np.sin(16*u))
    cloud=np.sin(13*u+10*v)*np.cos(21*v-9*u)
    grit=np.sin(641*u+31*v)*np.cos(758*v+12*u)
    stain=np.maximum(0,-cloud)**2
    if name=='letteredWood':
        grain=np.sin(244*v+1.7*np.sin(u*19+v*5)+np.sin(u*38+v*57))*.06
        seams=np.exp(-((v-1/3)*190)**2)+np.exp(-((v-2/3)*190)**2)
        lum=.44+grain+cloud*.04-.21*seams-(.09 if not new else .025)*stain
        paint=mark*(1.0-(.27 if not new else .09)*stain-.076*grit)
        base=np.stack((lum*1.16,lum*.76,lum*.51),axis=-1)
        color=base*(1-paint[...,None])+np.array([.93,.86,.68])*paint[...,None]
        relief=grain*.14-seams*.043+.0025*paint
        return color,relief,.74+.125*seams+.035*grit,ao-.17*seams,metal
    if name=='boneSurface':
        pock=np.maximum(0,np.cos(u*328+2*high)*np.cos(v*403-2*cloud)-.51)**2
        grain=.022*np.cos(143*u+v*24+4*cloud)
        hardened=.15+.85*np.sin(np.pi*v)**.5
        porosity=pock*(1-hardened*.76)
        cortex=.027*np.sin(29*u+17*v+4*cloud)
        lum=.87+grain+cortex-.36*porosity+.036*high-(.19 if not new else .055)*stain
        return np.stack((lum,lum*.972,lum*.913),axis=-1),grain*.24-porosity*.102+cortex*.11,.62+.22*porosity+.044*high,ao-porosity*.34,metal
    if name=='wovenCanvas':
        warp=np.sin(2*np.pi*(94*u+.20*np.sin(v*36+u*7)))
        weft=np.sin(2*np.pi*(112*v+.21*np.cos(u*29)))
        woven=.5*warp+.47*weft+.21*warp*weft
        crease=np.exp(-np.sin(15*u+5*v+.6*np.sin(12*v+u*3))**2*29)
        slub=np.sin(31*u+3*np.sin(v*19))*.017+np.cos(36*v+u*9)*.011
        lum=.80+.044*woven+.039*cloud+slub-.048*crease-(.135 if not new else .034)*stain
        return np.stack((lum*1.015,lum,lum*.952),axis=-1),.022*woven-.044*crease+.007*cloud+slub*.11,.89+.052*crease+.028*woven,ao-.15*crease,metal
    if name in ('coal','emberVein'):
        seam=np.exp(-np.abs(np.sin(u*34+np.sin(v*21+u*7)*.7)*np.sin(v*41+.6*np.cos(u*22)))**.48*7)
        if name=='emberVein':
            heat=np.clip(.13+.85*seam+.13*high+.10*cloud,0,1)
            return np.stack((heat,.59*heat**1.9,.17*heat**3.2),axis=-1),.012*grit-.020*seam,.81+.08*high,ao,metal
        lum=.39+.074*high+.046*grit-.20*seam+(.06 if not new else .021)*stain
        return np.stack((lum*.95,lum*.91,lum),axis=-1),.016*grit-.044*seam,.89+.08*high,ao-.24*seam,metal
    if name=='cord':
        strand=(.5+.5*np.cos((u*13-v*39+high*.075)*np.pi*2))**3
        lum=.73+.10*strand+.04*high-.12*stain
        return np.stack((lum,lum*.95,lum*.86),axis=-1),.024*strand+.006*grit,.85+.035*strand,ao-.10*(1-strand),metal
    prick=np.maximum(0,np.sin(282*u+18*high)*np.cos(323*v+13*cloud))**4
    crease=np.exp(-np.abs(np.sin(u*43+1.4*np.cos(v*18)))*8)
    patina=.12 if new else .19
    lum=.67+.074*high+.039*grit-patina*stain-.094*crease
    return np.stack((lum*1.09,lum*.93,lum*.80),axis=-1),-.026*prick-.022*crease,.70+.15*stain+.07*crease,ao-.15*crease,metal


for lod,size in [('high',1024),('low',256)]:
    d=ROOT/lod
    xy=(np.arange(size,dtype=np.float32)+.5)/size
    u,v=np.meshgrid(xy,xy)
    mark=lettering(size)
    for role in FAMILIES:
        for state in ('new','aged'):
            color,relief,rough,ao,metal=maps(role,u,v,state=='new',mark)
            dy,dx=np.gradient(relief)
            normal=np.stack((-dx*9,dy*9,np.ones_like(u)),axis=-1)
            normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
            for channel,data in [('albedo',color),('normal',normal*.5+.5),('orm',np.stack((ao,rough,metal),axis=-1))]:
                save(d/f'{role}-{state}-{channel}.png',data)
