"""Render per-Graphic comparisons and archive indexed art boards."""
import argparse
import json
import os
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps

from build import LAST, OUT, REVISED, checksum, save_json
from inputs import ROOT, WORKSPACE, Inputs
from preview import BKG, Scene, encode

PRESETS={44:(.5,1,9),88:(.5,1,9),176:(38/44,.25,6),252:(2.5,0,3)}
def material_images(out,prefix,record):
    channels=[("原始 Land Art",record["originalArt"]),("原始 TexMap",record["originalTexMap"])]
    t=record["runtimeTile"]
    if not t:
        return channels
    g=record["graphic"]
    names=[("候选近景","near"),("候选远景","far"),("平均法线","normal"),("粗糙度","rough"),("AO","ao")]
    if "secondary" in t:
        names.append(("平地覆盖","mask-flat"))
        names.append(("坡面覆盖","mask-slope"))
    return channels+[(label,f"{prefix}/{g}/{filename}.png") for label,filename in names]


def auxiliaries(scene,record,path):
    t=record["runtimeTile"]
    if not t:
        return
    p=252
    x,y=record["example"][:2]
    g=int(record["graphic"],16)
    for label,far in (("near",0),("far",1)):
        a=scene.candidate.tile(g,True,x%4,y%4,p,far)
        Image.fromarray(encode(a)).save(path/f"{label}.png")
    sw=scene.candidate
    def take(name,role):
        a=sw.load(sw.materials[name].get(role),p)
        if a is None:
            defaults={"normal":(128,128,255),"roughness":(219,219,219),"occlusion":(255,255,255)}
            return np.broadcast_to(defaults[role],(p,p,3))
        return a[(y%4)*p:(y%4+1)*p,(x%4)*p:(x%4+1)*p]
    for role,label in (("normal","normal"),("roughness","rough"),("occlusion","ao")):
        a=take(t["material"],role)
        if "secondary" in t:
            mask=sw.load(t["slopeTransition"],p)/255
            w=mask[...,0:1]
            a=a*(1-w)+take(t["secondary"],role)*w
            if "transitionSoil" in t:
                soil=mask[...,1:2]
                a=a*(1-soil)+take(t["transitionSoil"],role)*soil
        Image.fromarray(encode(a)).save(path/f"{label}.png")
    for role,form in (("transition","flat"),("slopeTransition","slope")):
        if role in t:
            Image.fromarray(encode(sw.load(t[role],p))).save(path/f"mask-{form}.png")


def board(paths, labels, dest, width, height, cols):
    slots=cols*width
    sheet=Image.new("RGB",(slots,((len(paths)+cols-1)//cols)*height),BKG)
    d=ImageDraw.Draw(sheet)
    for i,(p,label) in enumerate(zip(paths,labels)):
        x,y=i%cols*width,i//cols*height
        a=Image.open(p).convert("RGBA")
        a=ImageOps.contain(a,(width-4,height-23),Image.Resampling.LANCZOS)
        d.text((x+8,y+4),label,fill="#d2d8c9")
        sheet.paste(a,(x+(width-a.width)//2,y+21),a)
    sheet.save(dest)


def main(out,inputs):
    metrics=json.loads((out/"validation.json").read_text())
    scene=Scene(inputs,out/"SkaraHD")
    data=[]
    families=defaultdict(list)
    for file in sorted((out/"land").glob("*.json")):
        record=json.loads(file.read_text())
        gid=record["graphic"]
        if int(gid,16) not in REVISED:
            continue
        previous=json.loads((LAST/"land"/file.name).read_text())
        assert previous["example"] == record["example"], gid
        point=tuple(record["example"][:2])
        path=out/"preview"/gid
        path.mkdir(exist_ok=True,parents=True)
        for level,(zoom,far,r) in PRESETS.items():
            # 38 apparent pixels at the 176 preset. Match the runtime smoothstep.
            if level==176:
                t=(44-38)/20
                far=t*t*(3-2*t)
            im=scene.panel(point,zoom,level,far,r,(310,222))
            with Image.open(LAST/"preview"/gid/f"{level}.jpg") as prior:
                assert prior.size==im.size
                im.paste(prior.crop((624,0,934,222)),(312,0))
            im.save(path/f"{level}.jpg",quality=97,subsampling=0)
        row=dict(id=gid, name=record["tileDataName"], family=record["recipe"], count=record["instances"],
                 slopes=record["slopeInstances"], position=point, z=record["example"][3],status=record["disposition"],
                 note=("坡面保留旧边界。近景可检查冲沟、露出的碎石、顺坡细根和横向土层。"
                       if gid=="02E6" else "窄倒角、矿物晶粒和断续短裂纹在原单格轮廓内。"),
                 channels=material_images(out,"preview",record))
        auxiliaries(scene,record,path)
        data.append(row)
        families[row["family"]].append(row)

    archive=ROOT/WORKSPACE["itemHdPrototypes"]/"land"/"v2"/"02E6_0436-0441"
    archive.mkdir(exist_ok=True,parents=True)
    master=out/"boards"
    master.mkdir(exist_ok=True)
    indexed=[]
    for index,rows in enumerate(families.values(),1):
        graphics=[r["id"] for r in rows]
        name=graphics[0] if len(graphics)==1 else f"{graphics[0]}-{graphics[-1]}"
        number=f"{index:03d}"
        target=archive/name
        target.mkdir(exist_ok=True)
        for use,paths,labels,dimensions in (
            ("原图参考",[out/r["channels"][0][1] for r in rows],graphics,(120,117,8)),
            ("生成02",[out/r["channels"][2][1] for r in rows if len(r["channels"])>2],graphics,(120,117,8)),
            ("审核对照",[out/"preview"/r["id"]/"252.jpg" for r in rows],
             [f"{r['id']}  {tuple(r['position'])}  | UO Original / Candidate v1 / Revision v2" for r in rows],(780,210,1)),
        ):
            if not paths:
                continue
            filename=f"{number}_{name}_{use}.png"
            dest=target/filename
            source=master/filename
            board(paths,labels,source,*dimensions)
            dest.write_bytes(source.read_bytes())
            indexed.append(dict(path=str(dest.relative_to(archive)),boardNumber=number,graphics=graphics,kind="land",
                                use=use,source=str(source.relative_to(ROOT)),sha256=checksum(dest),bytes=dest.stat().st_size))
            if use=="生成02":
                indexed[-1]["selectedFor"]=[f"land:{r['id']}" for r in rows]
    for entry in indexed:
        p=archive/entry["path"]
        assert p.stat().st_size==entry["bytes"] and checksum(p)==entry["sha256"]
    save_json(archive/"画板索引.json",dict(batch=archive.name,namespace="land",boards=indexed))
    prior=Scene(inputs,LAST/"SkaraHD")
    record=json.loads((out/"land"/"02E6.json").read_text())
    field=Image.new("RGB",(934,4*248),BKG)
    labels=ImageDraw.Draw(field)
    for index,cell in enumerate(record["placements"]):
        point=tuple(cell[:2])
        before=prior.panel(point,2.5,252,0,3,(310,222))
        after=scene.panel(point,2.5,252,0,3,(310,222))
        after.paste(before.crop((624,0,934,222)),(312,0))
        field.paste(after,(0,index*248+23))
        labels.text((10,index*248+4),f"02E6 ({point[0]}, {point[1]})  |  UO / Candidate v1 / Revision v2",fill="#e4ddd1")
    field.save(out/"bank-placements.jpg",quality=97,subsampling=0)
    template=Path(__file__).with_name("review.html").read_text()
    embedded=dict(total=len(data),
                  edges=metrics["verifiedMapEdges"],error=metrics["addedEdgeOffsetPx"],items=data,
                  boards=os.path.relpath(archive/"画板索引.json",out))
    (out/"review.html").write_text(template.replace("__DATA__",json.dumps(embedded,ensure_ascii=False).replace("<","\\u003c")))
    print(f"{len(data)} Graphics, {len(data)*len(PRESETS)} comparison panels and {len(indexed)} indexed boards")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path)
    parser.add_argument("--output",type=Path,default=OUT)
    args=parser.parse_args()
    main(args.output,Inputs(args.data))
