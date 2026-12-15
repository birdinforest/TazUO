"""Stage the numbered sprites and derive design evidence from the selected HD masters."""
from pathlib import Path
from shutil import copy2
import hashlib
import json

import cv2
import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parents[3] / 'art/item'
V5 = ART / '1f1c-1f4d-orthographic-v5'
HD = ART / 'hd-v5-sprites-v1'
VERSION = '1b09-1f4d-hd-orthographic-v6'
OUT = ART / VERSION
PX, PZ = 22 / 1.16, 4 / .126

# Read against the original art by eye, in the cropped HD master.
# Features specify the main part, its apparent center, and projected long axis.
PILES = {
    '1B09': [('cage', .74,.28,.35,.30), ('skull', .49,.65,.20,0), ('rib', .16,.68,.26,1.04), ('bone', .65,.56,.26,1.03)],
    '1B0A': [('cage', .24,.55,.36,.08), ('pelvis', .58,.42,.29,.55), ('bone', .65,.18,.44,.87), ('bone', .69,.75,.25,-.88), ('rib', .43,.80,.25,.87)],
    '1B0B': [('cage', .28,.30,.40,.77), ('skull', .64,.27,.20,0), ('spine', .69,.66,.45,.48), ('pelvis', .53,.82,.22,.31), ('rib', .18,.55,.26,1.22), ('bone', .88,.48,.28,-1.10)],
    '1B0C': [('cage', .25,.50,.44,-.5), ('skull', .67,.23,.23,0), ('spine', .60,.58,.48,-.80), ('pelvis', .58,.83,.27,.24), ('rib', .86,.43,.28,.80), ('pelvis', .30,.18,.23,.46)],
    '1B0D': [('cage', .26,.29,.38,-.36), ('skull', .53,.66,.22,0), ('bone', .39,.57,.38,-.96), ('rib', .83,.68,.26,-1.08)],
    '1B0E': [('cage', .76,.54,.39,-.12), ('pelvis', .44,.37,.28,-.55), ('bone', .34,.19,.47,-.92), ('bone', .40,.73,.28,.82), ('rib', .64,.79,.26,-.86)],
    '1B0F': [('cage', .74,.38,.40,-.47), ('skull', .35,.28,.21,0), ('spine', .50,.57,.54,-.62), ('pelvis', .38,.77,.27,.30), ('rib', .77,.67,.23,-.85), ('bone', .22,.60,.34,.48)],
    '1B10': [('cage', .75,.53,.42,-.42), ('skull', .39,.30,.21,0), ('spine', .48,.63,.48,.67), ('pelvis', .57,.84,.26,.35), ('rib', .17,.59,.30,-.92), ('rib', .64,.21,.24,.45)],
}
DESCRIPTION = {
 'scroll':'连续纸页向中间形成两条纸卷，两根圆形木芯贯穿，各自有端钮。卷紧后中央扎带有厚度。',
 'bedroll':'四块织物各有独立折痕，高度图取自校正后的高清布面。对接边沿用地图配对和平面坐标。',
 'sign':'来自高清图的实木竖板面和画字。背面两根撑木、侧边厚度按木牌结构推定。',
 'pedestal':'柱帽比脚座宽厚，脚座两级台阶，细方柱四面都有内凹线脚。',
 'brazier':'浅盆窄唇，下方环形接触，内部是散布实体炭块和发光裂隙，俯视参考采用重绘稿。',
 'tools':'立起的密集箭束、皮革束口、正面小袋和两根背带。箭头藏在袋内。',
 'bonework':'骨干、关节和骷髅体积由三维网格表达，骨缝与肢体之间的负空间保留。',
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(file, data):
    file.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def foreground(path):
    return np.asarray(Image.open(path).convert('RGBA'))


def flat_patch(rgba, corners, size=320):
    h,w=rgba.shape[:2]
    src=np.float32(corners)*[w-1,h-1]
    dst=np.float32([(0,0),(size-1,0),(size-1,size-1),(0,size-1)])
    matrix=cv2.getPerspectiveTransform(np.float32(src),dst)
    return cv2.warpPerspective(rgba,matrix,(size,size),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)


def folds(rgba, axis):
    # Upright UV with world X increasing to the right and V increasing toward +Z.
    corners=([(.49,.04),(.94,.49),(.51,.95),(.06,.52)] if axis=='z' else
             [(.51,.95),(.06,.52),(.49,.04),(.94,.49)])
    rect=flat_patch(rgba,corners)
    light=cv2.cvtColor(rect[...,:3],cv2.COLOR_RGB2GRAY).astype(np.float32)/255
    contrast=cv2.GaussianBlur(light,(0,0),8)-cv2.GaussianBlur(light,(0,0),35)
    return np.round(np.clip(cv2.resize(contrast,(13,13),interpolation=cv2.INTER_AREA)*10,-1,1),3).tolist()


def palette(rgba, base, ribbon):
    rgb=rgba[rgba[...,3]>218,:3]
    if len(rgb)<100:
        raise ValueError('Reference has too few opaque pixels')
    hsv=cv2.cvtColor(rgb.reshape(-1,1,3),cv2.COLOR_RGB2HSV).reshape(-1,3)
    mask=(hsv[:,2]>94)&(hsv[:,2]<240)&(hsv[:,1]<170)
    colors=rgb[mask] if mask.sum()>100 else rgb
    result=np.round(np.median(colors,axis=0)*.62+np.asarray(base)*.38).astype(int).tolist()
    vivid=(hsv[:,1]>103)&(hsv[:,2]>125)
    # Tie knot color: constrain the range to the old dye family so warm paper cannot replace a cool ribbon.
    hue=int(cv2.cvtColor(np.uint8([[ribbon]]),cv2.COLOR_RGB2HSV)[0,0,0])
    dist=np.abs(hsv[:,0].astype(int)-hue)
    knot=vivid&(np.minimum(dist,180-dist)<14)
    band=np.round(np.median(rgb[knot],axis=0)*.7+np.asarray(ribbon)*.3).astype(int).tolist() if knot.sum()>80 else ribbon
    return result,band


def design():
    doc=json.loads((V5/'design.json').read_text())
    refs=json.loads((V5/'references.json').read_text())
    registry=json.loads((ART/'models.json').read_text())['items']
    sources=json.loads((HD/'manifest.json').read_text())
    assert sources['items'].keys()==doc['items'].keys()
    for directory in ('source','hd','masters','textures/high','textures/low'):
        (OUT/directory).mkdir(parents=True,exist_ok=True)
    doc['version']=VERSION
    for g,item in doc['items'].items():
        source=sources['items'][g]
        ref=refs[g]
        original=V5/ref['referencePng']['file']
        albedo=HD/source['channels']['albedo']['file']
        master=HD/source['nativeMaster']
        assert sha(albedo)==source['channels']['albedo']['sha256'] and sha(original)==ref['referencePng']['sha256']
        for path, kind in ((original,'source'),(albedo,'hd'),(master,'masters')):
            dest=OUT/kind/f'{g}.png'
            if not dest.exists() or sha(dest)!=sha(path):
                copy2(path,dest)
        rgba=foreground(master)
        item['graphic']=g
        item['sourceVersion']='hd-v5-sprites-v1'
        item['hdMasterGraphic']=source['masterGraphic']
        item['hdGeometry']=DESCRIPTION[item['form']]
        item['hdPalette'],item['band']=palette(rgba,item['palette'],item.get('band',item['palette']))
        item['materialPrefix']=f'hd-{source["masterGraphic"]}'
        if item['form']=='bonework':
            coverage=float(np.mean(rgba[...,3]>=128))
            item['hdBoneFullness']=round(float(np.clip(.88+coverage*.35,.92,1.10)),4)
        item['v5Pose']=item.pop('poseFit',None)
        item.pop('silhouetteCheck',None)
        if item['form']=='bedroll':
            item['hdFolds']=folds(rgba,item['bridgeAxis'])
        if item['form']=='scroll':
            d=item['shapePlan']['dimensions']
            if item['rolled']:
                # Distinguish compact and thinner variants using actual opaque ratios and ribbon.
                ratio=(rgba.shape[1]/rgba.shape[0])
                d['rollLength']*=float(np.clip(.95+(ratio-1)*.15,.90,1.08))
                d['strapWidth']*=1.23
                d['rollSeparation']*=1.07
                d['rollRadius']*=1.02
            else:
                d['sheetWidth']*=1.07
                d['rollRadius']*=1.09
                item['axes']=['z']
        if g in PILES:
            bx=source['sourceAlphaBBoxPx']
            width,height=bx[2]-bx[0],bx[3]-bx[1]
            parts=[]
            for kind,u,v,size,angle in PILES[g]:
                x=(u-.5)*width
                height3={'cage':.108,'skull':.09,'pelvis':.045,'bone':.042,'spine':.046,'rib':.038}[kind]
                z=(v-.5)*height+height3*PZ
                parts.append({'kind':kind,'center':[(z+x)/PX/2,height3,(z-x)/PX/2],
                              'size':size*max(width,height)/(2**.5*PX),'angle':angle})
            item['hdBoneParts']=parts
        old=[row for row in registry[f'item:{g}'] if row['source'].get('assetVersion')==V5.name]
        assert len(old)==4,g
        ref['oldByCondition']={row['source']['condition']:row for row in old if row['source']['lod']=='high'}
        ref['old']=ref['oldCandidate']=ref['oldByCondition']['aged']
        ref['hdReference']={'file':f'hd/{g}.png','sha256':sha(albedo),'master':f'masters/{g}.png',
                            'masterSha256':sha(master),'masterGraphic':source['masterGraphic'],'hdAnchorPx':source['anchor4xPx'],
                            'alphaBBoxPx':source['alphaBBox4xPx'],'assessment':source['automatedNotes']}
    write(OUT/'design.json',doc)
    write(OUT/'references.json',refs)
    copy2(V5/'map-placements.csv',OUT/'map-placements.csv')
    print(f'{len(refs)} numbered original/HD pairs and HD painting masters saved')


if __name__=='__main__':
    design()
