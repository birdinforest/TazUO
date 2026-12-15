"""Author fixed-scale object-space sections and front/side/top/bottom studies before meshing."""
from pathlib import Path
import json
import math

import numpy as np
from PIL import Image

PACKAGE=Path(__file__).resolve().parents[3]/'art/item/1f1c-1f4d-orthographic-v3'
doc=json.loads((PACKAGE/'design-input.json').read_text())
plans={
 'skull': {'dimensions':{'vaultRadii':[.147,.153,.132],'vaultCenter':[0,.045,-.034],
                       'faceWidth':.234,'jawWidth':.176,'orbitRadii':[.047,.038],'jawDepth':.135},
           'front':'Continuous vault above orbital rings, nasal recess and mandibular arch.',
           'side':'Vault extends behind both sockets. The maxilla projects forward. The jaw hinges behind the cheek.',
           'top':'The vault is an oval and occupies most of the depth.',
           'bottom':'Separate jaw arch, palate, and underside of the vault.'},
 'rolled':{'dimensions':{'rollLength':.47,'rollRadius':.046,'rollSeparation':.095,'paperThickness':.003,
                         'bridgeWidth':.095,'strapWidth':.052},
           'front':'Two separate paper spirals tangent to a common bridge. Cross-section of each roll stays round.',
           'side':'Parallel roll axes, offset paper lips, and binding at the longitudinal center.',
           'top':'Two raised cylindrical runs with a narrow center groove and a transverse ribbon.',
           'bottom':'A continuous sheet bridges the two rolled ends.'},
 'openScroll':{'dimensions':{'sheetWidth':.39,'rollLength':.51,'rollRadius':.032,'paperThickness':.003},
           'front':'Two round curls at the edges of a continuous extended sheet.',
           'side':'Low paper web. The two curls stand above it.',
           'top':'Two edge rollers, a single paper field, seal and a short ribbon.',
           'bottom':'Unprinted paper web and underside of two curled edges.'},
 'crystal':{'dimensions':{'baseWidth':.235,'baseDepth':.222,'baseHeight':.071,
                          'mainHeight':[.293,.322,.299],'mainBase':[.112,.114,.106],'shoulder':[.058,.064,.057]},
           'front':'Tall offset main prism with a narrow upper ridge and shorter adjoining facets.',
           'side':'Broad lower shoulder with a deep central prism and lower side spurs.',
           'top':'Asymmetric multi-facet cluster set into a recessed square collar.',
           'bottom':'Square tapered stone base, shared mounting plane.'},
 'bonework':{'dimensions':{'shaftRadius':.027,'distalRadius':.033,'ribRadius':.014,'vaultRatio':[.147,.153,.132]},
             'front':'Round shaft with expanded ends. Ribs are curved beams with open space between them.',
             'side':'Separate cortical shaft and thicker ends make a continuous volume.',
             'top':'Ribs arc around an open cavity. Skeletal fragments overlap at different depths.',
             'bottom':'Contact and support are derived after articulation from the round cross-sections.'},
}
for graphic,item in doc['items'].items():
    kind=('rolled' if item['rolled'] else 'openScroll') if item['form']=='scroll' else item['form']
    if kind in plans:
        item['shapePlan']=plans[kind]
    if kind=='skull':
        rgba=np.asarray(Image.open(PACKAGE/'source'/f'{graphic}.png'))
        ys,xs=np.nonzero((rgba[...,3]>0)&(np.max(rgba[...,:3],axis=2)>30))
        cov=np.cov(xs,ys)
        line=.5*math.atan2(2*cov[0,1],cov[0,0]-cov[1,1])
        roll=math.pi/2-line
        if roll>math.pi/2:
            roll-=math.pi
        item['poseRollRad']=round(roll,6)
        item['fitSpriteBox']=[int(xs.min()),int(ys.min()),int(xs.max())+1,int(ys.max())+1]
        item['poseEvidence']='Dominant image-plane axis from the main visible shape, excluding near-black isolated pixels. The face pitches away from the UO camera.'
    item['fitPolicy']='tile-module' if item['form']=='bedroll' else 'uniform scale plus attachment translation; rigid pose'
(PACKAGE/'plans.json').write_text(json.dumps(plans,indent=2)+'\n')
(PACKAGE/'design.json').write_text(json.dumps(doc,indent=2)+'\n')

# Four-view sketches use a common nominal scale within each specimen. The later
# Three.js plates show the same views from the finished solid.
out=['<svg xmlns="http://www.w3.org/2000/svg" width="920" height="700" viewBox="0 0 920 700">',
     '<rect width="920" height="700" fill="#222e2a"/><g fill="#f6eee2" font-family="sans-serif">',
     '<text x="26" y="36" font-size="23">形体设计 · 正视 / 侧视 / 顶视 / 底视</text>']
labels=['正视','侧视','顶视','底视']
for i,label in enumerate(labels):
    out.append(f'<text x="{258+i*161}" y="75" font-size="16">{label}</text>')
for r,(kind,name) in enumerate([('skull','头骨'),('bonework','长骨'),('rolled','双卷芯'),('openScroll','摊开卷轴'),('crystal','晶簇')]):
    y=135+r*119
    out.append(f'<text x="24" y="{y}" font-size="17">{name}</text>')
    for i in range(4):
        x=278+i*161
        out.append(f'<g transform="translate({x},{y})" stroke="#edc7a0" fill="none" stroke-width="2">')
        out.append('<path d="M-57 35h114 M0 -48v85" stroke="#47564c"/>')
        if kind=='skull':
            if i==0: out.append('<path d="M-24 2C-41 -12 -33 -37 0 -39C33 -37 41 -12 24 2L19 26 0 33 -19 26Z"/><ellipse cx="-13" cy="4" rx="8" ry="7"/><ellipse cx="13" cy="4" rx="8" ry="7"/><path d="M-12 21H12M-3 14L0 9 3 14Z"/>')
            elif i==1: out.append('<path d="M-29 -2C-45 -28 -21 -42 1 -37C23 -32 27 -18 26 -3L39 9 28 23 10 29 -4 28 -11 9Z"/><ellipse cx="23" cy="5" rx="8" ry="7"/>')
            else: out.append('<ellipse cy="-4" rx="29" ry="34"/><path d="M-19 8C-21 35 21 35 19 8"/>')
        elif kind=='bonework':
            if i==0: out.append('<circle r="15"/><circle r="8" stroke="#899a88"/>')
            else: out.append('<path d="M-37 -13Q-49 0 -37 13L-24 10Q0 4 24 10L37 13Q49 0 37 -13L24 -10Q0 -4 -24 -10Z"/>')
        elif kind in ('rolled','openScroll'):
            gap=13 if kind=='rolled' else 44
            if i==0:
                out.append(f'<path d="M{-gap} 8H{gap}"/>')
                for sign in (-1,1):
                    ps=[]
                    for step in range(60):
                        angle=step/59*math.tau*1.68
                        radius=2+10*step/59
                        ps.append(f'{sign*(gap+math.cos(angle)*radius):.1f},{-4+math.sin(angle)*radius:.1f}')
                    out.append('<polyline points="'+' '.join(ps)+'"/>')
            elif i==1:
                out.append('<rect x="-43" y="-16" width="86" height="24" rx="8"/><path d="M-10 -17V9M10 -17V9"/>')
            else:
                out.append(f'<rect x="{-gap}" y="-39" width="{2*gap}" height="78"/><rect x="{-gap-9}" y="-40" width="18" height="80" rx="6"/><rect x="{gap-9}" y="-40" width="18" height="80" rx="6"/>')
                if kind=='rolled' and i==2: out.append(f'<path d="M{-gap-9} -7H{gap+9}M{-gap-9} 7H{gap+9}"/>')
        else:
            if i<2:out.append('<path d="M-26 29H26L22 16H-22ZM-16 16L-12 0 -6 8 -2 -22 7 -42 11 -6 18 3 19 16ZM0 16L7 -42M13 15L11 -6"/>')
            else:out.append('<path d="M-28 -23H28V23H-28ZM-20 -15H20V15H-20Z"/>')
        out.append('</g>')
out+=['</g></svg>']
(PACKAGE/'form-studies.svg').write_text('\n'.join(out)+'\n')
