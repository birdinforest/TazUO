"""Material features in continuous map UV, with separate height and pigment."""
import numpy as np
from PIL import Image


def smooth(value):
    value=np.clip(value,0,1)
    return value*value*(3-2*value)


def noise(rng, rows, cols, n):
    coarse=Image.fromarray(rng.random((rows,cols),dtype=np.float32))
    return np.asarray(coarse.resize((n,n),Image.Resampling.BICUBIC)).clip(0,1)-.5


def grain(rng, n, count, radii, aspect, margin, u_scale=1):
    """Buried, faceted mineral grains with a flattened edge and rounded top."""
    height=np.zeros((n,n),dtype=np.float32)
    pigment=np.zeros_like(height)
    for cx,cy in rng.uniform(margin,n-margin,(count,2)):
        radius=rng.uniform(*radii)
        long,short=radius,radius*rng.uniform(*aspect)
        angle,phase=rng.uniform(0,2*np.pi,2)
        strength=rng.uniform(.38,1)
        rim=int(radius*1.4+2)
        left,right=max(0,int(cx)-rim),min(n,int(cx)+rim+1)
        top,bottom=max(0,int(cy)-rim),min(n,int(cy)+rim+1)
        yy,xx=np.ogrid[top:bottom,left:right]
        x,y=(xx+.5-cx)/u_scale,yy+.5-cy
        u=(x*np.cos(angle)+y*np.sin(angle))/long
        v=(-x*np.sin(angle)+y*np.cos(angle))/short
        theta=np.arctan2(v,u)
        distance=np.hypot(u,v)/(1+.11*np.cos(3*theta+phase)+.07*np.sin(5*theta-phase))
        inside=1-smooth((distance-.7)/.37)
        bump=inside*(.55+.45*(1-np.minimum(distance,1)))*strength
        area=np.s_[top:bottom,left:right]
        height[area]=np.maximum(height[area],bump)
        pigment[area]+=inside*rng.choice((-1,-.58,.42,.74,1.05))
    return height, pigment.clip(-1.5,1.5)


def directional_relief(height, gain):
    vy,vx=np.gradient(height)
    return np.clip((vx*.7+vy*.58)*gain,-33,32)


def veins(rng,u,v):
    fissure=np.zeros_like(u)
    for _ in range(4):
        cx,cy=rng.uniform(.14,.86,2)
        angle=rng.uniform(0,np.pi*2)
        length=rng.uniform(.09,.22)
        x,y=u-cx,v-cy
        s=x*np.cos(angle)+y*np.sin(angle)
        t=-x*np.sin(angle)+y*np.cos(angle)
        across=t-.0045*np.sin(s*66+angle)-.0027*np.sin(s*158+angle)
        ends=smooth((length*.53-abs(s))/max(length*.21,.001))
        width=.0023*(.5+.5*np.cos(s*30+angle)**2)
        fissure=np.maximum(fissure,ends*np.exp(-(across/width)**2))
    return fissure


def slab_surface(native,texmap,u,v,seed,base):
    n=len(u)
    rng=np.random.default_rng(seed)
    crystal, flecks=grain(rng,n,620,(2.0,6.5),(.49,.97),6)
    inclusions, deposits=grain(rng,n,33,(6,12),(.48,.92),10)
    mottling=noise(rng,18,17,n)
    ground=noise(rng,38,41,n)
    edge=np.minimum.reduce([u,1-u,v,1-v])
    chipped=edge+noise(rng,44,44,n)*.008
    face=smooth((chipped-.009)/.052)
    crack=veins(rng,u,v)*face
    stone_height=face*(.70+crystal*.086+inclusions*.043+ground*.036)-crack*.052
    core=native*.19+base*.81
    # Real TexMap color and local veins distinguish each tile; synthetic angular
    # inclusions supply the frequencies missing from the 44 px source.
    tex_tint=(texmap-texmap.mean(axis=(0,1)))*.11
    light=directional_relief(stone_height,410)
    pigment=(crystal*.35+flecks*.64)*21+deposits*7+mottling*18+ground*11-crack*28
    bevel=(1-face)*(-24)+np.exp(-((edge-.048)/.014)**2)*5
    near=core+tex_tint+(pigment+light+bevel)[...,None]
    far=core+(pigment*.39+light*.65+bevel)[...,None]
    rough=.73+.10*(1-face)+.075*abs(flecks)+crack*.16
    ao=.82+.18*face-crack*.12-crystal*.027
    return near,far,stone_height,rough,ao


def root_network(rng,u,v):
    roots=np.zeros_like(u)
    for start in rng.uniform(.11,.9,9):
        length=rng.uniform(.14,.29)
        angle=rng.uniform(-.27,.27)
        t=(u-.085)/length
        feeder=start+angle*(u-.085)+np.sin(u*22+start*13)*.015
        width=.0065*(1-np.clip(t,0,1)*.81)
        taper=smooth(t/.15)*smooth((1-t)/.21)
        roots=np.maximum(roots,np.exp(-((v-feeder)/width)**2)*taper)
        branch_at=rng.uniform(.30,.53)
        fork=(t-branch_at)/.48
        branch=feeder+rng.uniform(-.089,.089)*np.maximum(fork,0)
        a=smooth(fork/.15)*smooth((1-fork)/.27)
        roots=np.maximum(roots,np.exp(-((v-branch)/.0037)**2)*a*.82)
    return roots


def bank_surface(base):
    """Enrich a single shore Graphic while retaining the periodic base at every edge."""
    near,far,height,rough,ao=base
    result=[layer.copy() for layer in base]
    p=len(height)//4
    v,u=np.mgrid[0:p,0:p].astype(np.float32)/p+.5/p
    edge=np.minimum.reduce([u,1-u,v,1-v])
    interior=smooth((edge-.015)/.071)
    for y in range(4):
        for x in range(4):
            area=np.s_[y*p:(y+1)*p,x*p:(x+1)*p]
            rng=np.random.default_rng(0x02E6+17*y+x)
            strata=noise(rng,24,6,p)
            soil=noise(rng,54,23,p)
            # The native bank falls in +U. Break channels along that axis so
            # the steep projection reads as weathered dirt with transverse shelves.
            shift=.014*np.sin(u*16+v*22)+strata*.032
            runnel=smooth((np.sin((v+shift)*np.pi*32)+.38)/1.38)
            ledge=smooth((np.sin((u+strata*.064)*np.pi*23)+.5)/1.5)
            # All four map1 instances descend 10–15 Z along U. Compensate
            # in material UV so grains keep short faces on the rendered slope.
            stone, chips=grain(rng,p,155,(4.0,13.6),(.53,.93),13,u_scale=.52)
            small, sand=grain(rng,p,570,(1.5,3.5),(.54,.99),7,u_scale=.66)
            stones_on_ledge=smooth((ledge*.38+strata*.91+.14)/.62)
            exposed=stone*(.12+.88*stones_on_ledge)
            roots=root_network(rng,u,v)
            erosion=ledge*.055-runnel*.089+soil*.041+exposed*.17+small*.05+roots*.082
            relief=erosion*interior
            local=directional_relief(relief,610)
            pigment=(strata*27 + soil*17 + ledge*10 - runnel*16 + sand*6 + chips*9)*interior
            fragments=(exposed*interior)[...,None]*np.array([69.,65.,55.])
            fibers=(roots*interior)[...,None]*np.array([51.,35.,13.])
            warm=(ledge*interior)[...,None]*np.array([9.,5.,2.])
            result[0][area]=near[area]+(pigment+local)[...,None]+fragments+warm+fibers
            result[1][area]=far[area]+(pigment*.69+local*.55)[...,None]+fragments*.68+warm+fibers*.64
            result[2][area]=height[area]+relief
            result[3][area]=rough[area] + interior*(runnel*.06-exposed*.25+abs(sand)*.024)
            result[4][area]=ao[area] - interior*(runnel*.08+small*.02)
    return result
