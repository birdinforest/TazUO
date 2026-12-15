#!/usr/bin/env python3
"""Embed shared PBR images into the four self-contained GLB variants per Graphic."""
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
import argparse
import json
from struct import unpack_from
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PACKAGE = ROOT / "art/item/1f1c-1f4d-orthographic-v2"
sys.path.insert(0, str(HERE.parent))
from glb import describe, read_glb, write_glb

DESIGN = json.loads((PACKAGE / "design.json").read_text())["items"]


@lru_cache(maxsize=96)
def picture(lod, source, condition, channel):
    payload=(PACKAGE/"textures"/lod/f"{source}-{condition}-{channel}.png").read_bytes()
    size=1024 if lod=="high" else 256
    if not payload.startswith(b"\x89PNG") or unpack_from(">II",payload,16)!=(size,size):
        raise ValueError(f"Invalid PBR image {lod}/{source}/{condition}/{channel}")
    return payload


def linear_rgb(hex_color):
    def convert(value):
        srgb=value/255
        return srgb/12.92 if srgb<=.04045 else ((srgb+.055)/1.055)**2.4
    return [convert(int(hex_color[i:i+2],16)) for i in (0,2,4)]+[1]


def stamp(geometry,raw,lod,condition):
    doc=deepcopy(geometry)
    packed=bytearray(raw)
    doc["samplers"]=[{"magFilter":9729,"minFilter":9987,"wrapS":33071,"wrapT":33071}]
    embedded={}

    def texture(source,channel):
        key=(source,channel)
        if key in embedded:return embedded[key]
        image=picture(lod,source,condition,channel)
        packed.extend(b"\0"*((-len(packed))%4))
        views=doc["bufferViews"]
        index=len(views)
        views.append({"buffer":0,"byteOffset":len(packed),"byteLength":len(image)})
        packed.extend(image)
        images=doc.setdefault("images",[])
        textures=doc.setdefault("textures",[])
        images.append({"bufferView":index,"mimeType":"image/png","name":f"{source}-{condition}-{channel}"})
        textures.append({"source":len(images)-1,"sampler":0})
        embedded[key]=len(textures)-1
        return embedded[key]

    normal_scale=.73 if condition=="aged" else .51
    for node in doc["nodes"]:
        if "graphic" in node.get("extras",{}):node["extras"]["condition"]=condition
    for material in doc["materials"]:
        pbr=material.setdefault("pbrMetallicRoughness",{})
        extra=material.get("extras",{})
        atlas=extra.get("atlas")
        if atlas:
            extra.update(condition=condition,normalStrength=normal_scale)
            orm=texture(atlas,"orm")
            albedo=texture(atlas,"albedo")
            pbr["baseColorTexture"]={"index":albedo}
            if extra.get("emissiveAtlas"):
                material["emissiveTexture"]={"index":albedo}
                if condition=="aged":
                    material["emissiveFactor"]=[v*.82 for v in material.get("emissiveFactor",[1,1,1])]
            pbr["metallicRoughnessTexture"]={"index":orm}
            material["normalTexture"]={"index":texture(atlas,"normal"),"scale":normal_scale}
            material["occlusionTexture"]={"index":orm,"strength":.91}
        elif material.get("name")=="Recessed joints":
            pbr["baseColorFactor"]=linear_rgb("4a463a" if condition=="aged" else "625a4b")
    doc["buffers"][0]["byteLength"]=len(packed)
    return doc,packed


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graphics",nargs="*",default=list(DESIGN))
    args=parser.parse_args()
    output=PACKAGE/"models"
    output.mkdir(exist_ok=True)
    items={}
    for graphic in args.graphics:
        if graphic not in DESIGN:raise ValueError(graphic)
        structural=json.loads((PACKAGE/"structural"/f"{graphic}.json").read_text())
        variants=[]
        for lod in ("high","low"):
            geo,raw=read_glb(PACKAGE/"geometry"/f"{graphic}-{lod}.glb",binary=True)
            for condition in ("aged","new"):
                doc,payload=stamp(geo,raw,lod,condition)
                bounds=describe(doc)
                assert bounds["vertices"]==structural[lod]["triangles"]*3
                assert [bounds["boundsM"]["min"],bounds["boundsM"]["max"]]==structural[lod]["bounds"]
                filename=f"{graphic}-ortho-v2-threejs-{lod}-{condition}.glb"
                path=output/filename
                temp=path.with_suffix('.tmp')
                write_glb(temp,doc,payload)
                temp.replace(path)
                variants.append(dict(file=f"models/{filename}",lod=lod,condition=condition,
                    texturePx=1024 if lod=="high" else 256,triangles=structural[lod]["triangles"],
                    bytes=path.stat().st_size,embeddedImages=len(doc.get("images",[]))))
        items[graphic]={"geometry":structural,"variants":variants}
    total=len(items)*4
    index=PACKAGE/"packed.json"
    if len(items)!=len(DESIGN):
        if index.exists():
            full=json.loads(index.read_text())
            full.update(items)
            items=full
        else:
            index=PACKAGE/"packed-partial.json"
    index.write_text(json.dumps(items,indent=2)+"\n")
    print(f"Packed {total} GLBs")

if __name__=="__main__":
    main()
