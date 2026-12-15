"""Offline UO/Skara land comparison using the base map's actual quad and UVs."""
import json
from functools import cache, lru_cache

import numpy as np
from PIL import Image, ImageDraw

from inputs import FILL, PREVIOUS, level_file

COLUMNS = ("UO original", "Previous HD", "Britain candidate")
UV = np.array(((0.,0.),(1.,0.),(0.,1.),(1.,1.)))
FLAT_UV = np.array(((.5,0.),(1.,.5),(0.,.5),(.5,1.)))
TRIANGLES = ((0,1,2),(2,1,3))
BKG = "#1c2021"


def rgb(im):
    return np.asarray(im.convert("RGB"),dtype="float32")


def sample(a,x,y,pixel=False,wrap=False):
    n = len(a)
    if pixel:
        return a[np.clip((y*n).astype(int),0,n-1),np.clip((x*n).astype(int),0,n-1)]
    x=x*n-.5
    y=y*n-.5
    left=np.floor(x).astype(int)
    top=np.floor(y).astype(int)
    fx=(x-left)[...,None]
    fy=(y-top)[...,None]
    def limit(index):
        return index % n if wrap else index.clip(0,n-1)
    l,r,t,b=limit(left),limit(left+1),limit(top),limit(top+1)
    return (a[t,l]*(1-fx)+a[t,r]*fx)*(1-fy)+(a[b,l]*(1-fx)+a[b,r]*fx)*fy


def grid(n):
    u,v=np.meshgrid((np.arange(n)+.5)/n,(np.arange(n)+.5)/n)
    return u,v


def encode(values):
    return np.uint8(np.clip(values+.5,0,255))


def stretch_for(inputs,x,y,g):
    return inputs.corners(x,y) if inputs.is_slope(x,y,g) else [inputs.cell(x,y)[1]]*4


def vertices(x,y,zs,width=44):
    return np.array([[22*(x-y)+width*ox, 22*(x+y)+width*oy-4*z]
                     for (ox,oy),z in zip(FLAT_UV,zs)])


class ArtPack:
    def __init__(self,path,inputs,base=None):
        self.path=path
        self.i=inputs
        self.base=base
        m=json.loads((path/"manifest.json").read_text())
        self.entries={a["graphic"]:a for a in m["tiles"] if a["kind"]=="land"}
        self.materials=m["materials"]
        self.variant=m["groundVariant"]

    @lru_cache(maxsize=48)
    def load(self,f,p):
        file=level_file(f,p)
        if file and (self.path/file).is_file():
            with Image.open(self.path/file) as im:
                return rgb(im)

    @lru_cache(maxsize=32)
    def swatch(self,name,p):
        m=self.materials[name]
        near=self.load(m["albedo"],p)
        far=self.load(m.get("farAlbedo"),p)
        variant=m.get("variants",{}).get(self.variant,[1,1,1])
        def adjust(a):
            if a is None or variant==[1,1,1]:
                return a
            q=a/255
            lin=np.where(q<=.04045,q/12.92,((q+.055)/1.055)**2.4)
            mask=self.load(m.get("tintMask"),p)
            amount=1 if mask is None else mask[...,0:1]/255
            lin=np.clip(lin*(1+(np.array(variant)-1)*amount),0,1)
            return np.where(lin<=.0031308,lin*12.92,1.055*lin**(1/2.4)-.055)*255
        return adjust(near),adjust(far)

    @lru_cache(maxsize=192)
    def tile(self,g,slope,px,py,p,far):
        tile=self.entries.get(g)
        if tile is None:
            return self.base.tile(g,slope,px,py,p,far) if self.base else None
        if slope and (not tile.get("texId") or tile["texId"]!=self.i.meta(g)[0]):
            return None
        if tile.get("albedo"):
            role="slopeAlbedo" if slope else "albedo"
            near=self.load(tile.get(role),p)
            if near is None:
                return self.tile(g,slope,px,py,176,far) if p!=176 else None
            far_role="farSlopeAlbedo" if slope else "farAlbedo"
            alternate=self.load(tile.get(far_role),p)
            return near if alternate is None else ((1-far)*near+far*alternate)
        y,x=np.indices((p,p))
        u,v=(x,y) if slope else (x+y+1-p//2,y-x+p//2)
        if not slope:
            # Match the opaque atlas gutter by extending each scanline.
            lo=np.maximum(0,np.maximum(p//2-y-1,y-p//2+1))
            hi=np.minimum(p-1,np.minimum(3*p//2-y-2,y+p//2))
            y,x=np.indices((p,p))
            x=np.clip(x,lo,hi)
            u,v=x+y+1-p//2,y-x+p//2
        u=np.clip(u,0,p-1)+px*p
        v=np.clip(v,0,p-1)+py*p

        def material(name):
            near,alternate=self.swatch(name,p)
            if near is None:
                return None
            a=near[v,u]
            return a if alternate is None else ((1-far)*a+far*alternate[v,u])

        a=material(tile["material"])
        if tile.get("secondary"):
            mask=self.load(tile.get("slopeTransition" if slope else "transition"),p)
            second=material(tile["secondary"])
            soil=material(tile["transitionSoil"]) if "transitionSoil" in tile else None
            if mask is None or second is None or a is None or ("transitionSoil" in tile and soil is None):
                return self.tile(g,slope,px,py,176,far) if p!=176 else None
            if not slope:
                mask=mask[y,x]
            r=mask[...,0:1]/255
            a=a*(1-r)+second*r
            if soil is not None:
                green=mask[...,1:2]/255
                a=a*(1-green)+soil*green
        elif a is None and p!=176:
            return self.tile(g,slope,px,py,176,far)
        return a


class Scene:
    def __init__(self,inputs,pack):
        self.i=inputs
        self.previous=ArtPack(PREVIOUS,inputs)
        self.candidate=ArtPack(pack,inputs,self.previous)

    @cache
    def original(self,g,slope):
        source=self.i.texture(self.i.meta(g)[0]) if slope else self.i.art(g)
        return rgb(source) if source is not None else None

    def frame(self,cells,center,width,height,scale,p,far,side,outline=None):
        cx,cy=center
        mid_z=sum(stretch_for(self.i,cx,cy,self.i.cell(cx,cy)[0]))/4
        mid=np.array([22*(cx-cy)+22,22*(cx+cy)+22-4*mid_z])
        shift=np.array([width/2,height/2])-mid*scale
        result=np.empty((height,width,3),dtype="uint8")
        result[:]=[28,32,33]
        i=self.i
        focus=None
        for x,y in sorted(cells,key=lambda xy:(sum(xy),xy[0])):
            g,z=i.cell(x,y)
            if g in (0,1,2,0x1DB):
                continue
            slope=i.is_slope(x,y,g)
            zs=i.corners(x,y) if slope else [z]*4
            quad=vertices(x,y,zs)*scale+shift
            if (x,y)==(cx,cy):
                focus=quad
            pack=(None,self.previous,self.candidate)[side]
            a=None if pack is None else pack.tile(g,slope,x%4,y%4,p,far)
            if g in FILL:
                a=None
            original=a is None
            if original:
                a=self.original(g,slope)
            if a is None:
                continue
            uv=UV if slope else FLAT_UV
            for ti in TRIANGLES:
                idx=list(ti)
                self.triangle(result,quad[idx],uv[idx],a,original and not slope)
        output=Image.fromarray(result)
        if outline and focus is not None:
            points=[tuple(focus[x]) for x in (0,1,3,2,0)]
            ImageDraw.Draw(output).line(points,fill=outline,width=1)
        return output

    @staticmethod
    def triangle(dst,quad,uv,tex,pixel):
        h,w=dst.shape[:2]
        left,top=np.maximum(np.floor(quad.min(axis=0)).astype(int),[0,0])
        right,bottom=np.minimum(np.ceil(quad.max(axis=0)).astype(int),[w,h])
        if left>=right or top>=bottom:
            return
        p,q=quad[1]-quad[0],quad[2]-quad[0]
        det=p[0]*q[1]-p[1]*q[0]
        if abs(det)<1e-6:
            return
        y,x=np.indices((bottom-top,right-left),dtype="float32")
        x+=left+.5-quad[0,0]
        y+=top+.5-quad[0,1]
        a=(x*q[1]-y*q[0])/det
        b=(y*p[0]-x*p[1])/det
        use=(a>=-1e-5)&(b>=-1e-5)&(a+b<=1+1e-5)
        uv0=uv[0]+a[use,None]*(uv[1]-uv[0])+b[use,None]*(uv[2]-uv[0])
        if pixel:
            # The native ground diamond uses point sampling.
            here=sample(tex,uv0[:,0],uv0[:,1],pixel=True)
        else:
            # Slope UV endpoints are inset by half a texel on each side.
            if np.array_equal(uv[:,0],uv[:,0].astype(int)):
                uv0=(uv0*(len(tex)-1)+.5)/len(tex)
            here=sample(tex,uv0[:,0],uv0[:,1])
        dst[top:bottom,left:right][use]=encode(here)

    def panel(self,point,zoom,p,far,radius,cell_size,outline=None):
        x,y=point
        w,h=cell_size
        cells=[(x+a,y+b) for a in range(-radius,radius+1) for b in range(-radius,radius+1)]
        dst=Image.new("RGB",(w*3+4,h),BKG)
        for col in range(3):
            im=self.frame(cells,point,w,h,zoom,p,far,col,outline=outline)
            dst.paste(im,(col*(w+2),0))
        return dst
