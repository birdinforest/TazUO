"""Validate staged SkaraHD artwork, base-map instances, and geometric edge registration."""
import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

from build import MATERIAL_FIELDS, OUT, TRANSITIONS, checksum, save_json
from inputs import FILL, LEVELS, PREVIOUS, Inputs, level_file
from preview import FLAT_UV, Scene, sample, stretch_for, vertices


def verify(out, inputs, samples=False):
    pack=out/"SkaraHD"
    registry=json.loads((out/"registry.json").read_text())
    m=json.loads((pack/"manifest.json").read_text())
    assert checksum(pack/"manifest.json")==registry["runtimeManifestSha256"]
    assert checksum(PREVIOUS/"manifest.json")==registry["sourceManifestSha256"]
    assert [m["version"],m["map"],m["period"],m["landLevels"]]==[1,0,4,list(LEVELS)]
    assert set(registry["files"])=={p.name for p in pack.glob("*.png")}
    for field in ("masters","originals"):
        for file,value in registry[field].items():
            assert checksum(out/file)==value,file
    for file,value in registry["files"].items():
        assert checksum(pack/file)==value,file
    tile={t["graphic"]:t for t in m["tiles"]}
    assert len(tile)==len(m["tiles"])
    assert tile.keys().isdisjoint(FILL)
    if not samples:
        assert tile.keys()==inputs.rows.keys()-FILL
    counts=Counter()
    for source in (m["materials"],):
        for key, material in source.items():
            for role in MATERIAL_FIELDS:
                if role not in material:
                    continue
                for p in LEVELS:
                    name=level_file(material[role],p)
                    if not (pack/name).is_file():
                        assert role in ("normal","roughness","occlusion") and (pack/material[role]).is_file()
                        counts["auxiliaryResamples"]+=1
                        continue
                    with Image.open(pack/name) as im:
                        assert im.mode==("RGB" if role in ("albedo","farAlbedo","normal") else "L"),name
                        assert im.size==(p*4,p*4),name
                        if role=="normal" and key.startswith("britain-"):
                            xyz=np.asarray(im,dtype="float32")/127.5-1
                            assert abs(np.linalg.norm(xyz,axis=-1)-1).max()<.014,name
                        counts["materialChannels"]+=1
    for g,t in tile.items():
        assert (t["kind"],t["width"],t["height"],t["anchor"],t["scale"])==("land",44,44,[0,0],4),g
        assert t["texId"]==inputs.meta(g)[0],g
        for role in ("material","secondary","transitionSoil"):
            assert role not in t or t[role] in m["materials"]
        for role in TRANSITIONS:
            if "secondary" not in t:
                assert role not in t
                continue
            for p in LEVELS:
                file=level_file(t[role],p)
                with Image.open(pack/file) as im:
                    a=np.asarray(im)
                    assert im.mode=="RGB" and im.size==(p,p),file
                    assert np.any(a[...,0]>1),file
                    assert np.all(a[...,2]==0) and np.max(a[...,1]) <= 77,file
                    solid=(a[...,0]==0)|(a[...,0]==255)
                    assert np.all(a[...,1][solid]<=1),file
                counts["transitionChannels"]+=1
    all_cells={}
    records={}
    for key,ref in registry["assets"].items():
        path=out/ref["path"]
        assert checksum(path)==ref["sha256"]
        r=json.loads(path.read_text())
        assert r["id"]==key and r["status"]==ref["status"]
        g=int(r["graphic"],16)
        records[g]=r
        assert r["instances"]==inputs.rows[g]["count"]
        assert r["placements"] and r["runtimeTile"]==tile.get(g)
        assert ([p[:3] for p in r["placements"]]==[list(p) for p in inputs.placements(g)])
        for x,y,z,heights,slope,neighbors in r["placements"]:
            assert heights==inputs.corners(x,y) and slope==inputs.is_slope(x,y,g)
            assert all_cells.get((x,y)) is None
            all_cells[x,y]=(g,z,heights,slope)
            assert neighbors==[[f"land:{ng:04X}",nz] for ng,nz in
                              [inputs.cell(x-1,y),inputs.cell(x+1,y),inputs.cell(x,y-1),inputs.cell(x,y+1)]]
        if r["disposition"]=="previous-hd-retained":
            for file in r["files"]:
                assert checksum(PREVIOUS/file)==r["files"][file],file
        counts[r["disposition"]]+=1

    seam_geometry=0.
    native_seam=0.
    isolated=Scene(inputs,pack)
    seam_colors=[]
    examples=[]
    world_phase_count=0
    offsets=np.linspace(.06,.94,16)
    for (x,y),(g,z,heights,slope) in all_cells.items():
        # Original atlas geometry is computed from the base cell records. HD vertex
        # dimensions and anchor are computed from the actual replacement manifest.
        native=vertices(x,y,stretch_for(inputs,x,y,g))
        target=tile.get(g)
        if target:
            hd=vertices(x,y,heights if slope else [z]*4,target["width"])+target["anchor"]
            assert np.max(np.abs(native-hd))<.03
        else:
            hd=native
        for dx,dy,e,f in ((1,0,[1,3],[0,2]),(0,1,[2,3],[0,1])):
            nx,ny=x+dx,y+dy
            if (nx,ny) not in all_cells:
                continue
            ng,nz,nh,ns=all_cells[nx,ny]
            other_native=vertices(nx,ny,stretch_for(inputs,nx,ny,ng))
            other=tile.get(ng)
            other_hd=(vertices(nx,ny,nh if ns else [nz]*4,other["width"])+other["anchor"]
                      if other else other_native)
            gap=hd[e]-other_hd[f]
            prevgap=native[e]-other_native[f]
            seam_geometry=max(seam_geometry,float(np.linalg.norm(gap-prevgap,axis=-1).max()))
            native_seam=max(native_seam,float(np.linalg.norm(prevgap,axis=-1).max()))
            counts["verifiedMapEdges"]+=1
            if max(np.linalg.norm(gap,axis=-1))>=.03:
                counts["inheritedNonSharedEdges"]+=1
            if g not in tile or ng not in tile:
                continue
            counts["candidateMapEdges"]+=1
            # Quantify a color jump independently of geometric displacement.
            # Compare two samples 0.7 original px from either side of the edge.
            images=[isolated.candidate.tile(h,k,a%4,b%4,88,0) for h,k,a,b in ((g,slope,x,y),(ng,ns,nx,ny))]
            a,b=images
            assert a is not None and b is not None
            margin=.7/44
            uv_a=(np.full_like(offsets,1-margin),offsets) if dx else (offsets,np.full_like(offsets,1-margin))
            uv_b=(np.full_like(offsets,margin),offsets) if dx else (offsets,np.full_like(offsets,margin))
            def draw_uv(im,uv,stretched):
                u,v=uv
                return sample(im,u,v) if stretched else sample(im,(u-v+1)/2,(u+v)/2)
            dist=np.linalg.norm(draw_uv(a,uv_a,slope)-draw_uv(b,uv_b,ns),axis=-1)
            mean=float(np.mean(dist))
            seam_colors.append(mean)
            m1,m2=tile[g]["material"],tile[ng]["material"]
            if m1==m2 and not any("secondary" in tile[i] for i in (g,ng)):
                # Compare unwrapped world U/V at every matched sample along the edge.
                u,v=(x+1,y+offsets) if dx else (x+offsets,y+1)
                s,t=(nx,ny+offsets) if dx else (nx+offsets,ny)
                assert np.array_equal(u,s) and np.array_equal(v,t)
                world_phase_count+=1
            if g!=ng:
                examples.append((mean,x,y,nx,ny,f"{g:04X}",f"{ng:04X}"))
    assert seam_geometry<.03
    assert counts["materialChannels"]+counts["transitionChannels"]==len(registry["files"])
    result=dict(instances=len(all_cells), slopeInstances=sum(row[3] for row in all_cells.values()),
                addedEdgeOffsetPx=seam_geometry, largestOriginalEdgeGapPx=native_seam,
                sameMaterialPhaseEdges=world_phase_count, **counts)
    result["nonFillColorMeanJumpRGB8"]=dict(median=float(np.median(seam_colors)),p95=float(np.percentile(seam_colors,95)))
    # Rank unique Graphic pairs so a large pavement cannot dominate the list.
    seen=set()
    worst=[]
    for mean,x,y,nx,ny,g,ng in sorted(examples,reverse=True):
        key=tuple(sorted((g,ng)))
        if key in seen:
            continue
        seen.add(key)
        worst.append([round(mean,2),x,y,nx,ny,g,ng])
        if len(worst)==12:
            break
    result["strongestColorEdges"]=worst
    save_json(out/"validation.json",result)
    print(json.dumps(result,ensure_ascii=False))
    return result,records


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path)
    parser.add_argument("--output",type=Path,default=OUT)
    parser.add_argument("--samples",action="store_true")
    args=parser.parse_args()
    verify(args.output,Inputs(args.data),args.samples)
