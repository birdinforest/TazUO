"""Create and verify the local SkaraHD comparison and Graphic-range archive."""

from collections import Counter
from hashlib import sha256
import html
from pathlib import Path
import shutil
from urllib.parse import quote

import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

from batch_prepare import OUT, ROOT, read, write
from render import check_maps

FONT = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 16)


def compare(graphics, items, candidates, path, tone):
    cols, rows = 4, (len(graphics)+3)//4
    cw, ch = 300, 240
    bg, fg, inset = (
        ("#242b30", "#f5eee3", "#192126") if tone == "dark" else
        ("#eae6dd", "#242629", "#f6f2e9")
    )
    board = Image.new("RGB", (cols*cw, rows*ch), bg)
    draw = ImageDraw.Draw(board)
    for i, graphic in enumerate(graphics):
        x,y = i%cols*cw,i//cols*ch
        source = items[graphic]
        entry = candidates[graphic]
        new = OUT / entry["channels"]["albedo"]["file"]
        old = OUT / source["source"]
        label = html.unescape(f"{graphic} {entry['name']}")
        draw.text((x+8,y+7), label, font=FONT, fill=fg)
        w,h = source["size"]
        scale = min(128/w,174/h,4)
        width,height = max(1,round(w*scale)),max(1,round(h*scale))
        for column,(ref,caption) in enumerate(((old,"UO original"),(new,"HD candidate"))):
            left = x+4+column*(cw//2)
            draw.rectangle((left,y+29,left+cw//2-8,y+ch-8),fill=inset)
            draw.text((left+6,y+35),caption,font=FONT,fill=fg)
            with Image.open(ref) as im:
                sample = im.resize((width,height), Image.Resampling.NEAREST if ref == old else Image.Resampling.LANCZOS)
            board.paste(sample,(left+(cw//2-8-width)//2,y+ch-height-16),sample)
    board.save(path)


def check_asset(source, candidate):
    layers = {}
    for channel, record in candidate["channels"].items():
        path = OUT / record["file"]
        assert sha256(path.read_bytes()).hexdigest() == record["sha256"],path
        with Image.open(path) as image:
            layers[channel] = np.array(image)
    check_maps(layers,source["size"])
    rgba = layers["albedo"]
    assert set(np.unique(rgba[...,3])).issubset({0,255})
    assert candidate["anchorPx"] == source["anchor"]
    assert sha256((OUT/source["source"]).read_bytes()).hexdigest() == source["sourceSha256"]
    with Image.open(OUT/source["source"]) as raw:
        reference = np.array(raw.convert("RGBA"))[...,3]>=128
    visible = rgba[...,3]>=128
    bbox = candidate["design"]["bbox4x"]
    original = source["bbox"]
    bounds_deltas = [new/4-old for new,old in zip(bbox,original)]
    return {
        "anchor": source["anchor"], "candidateBounds4x":bbox,
        "boundsDeltaOriginalPx":bounds_deltas,
        "referenceOpeningCount": openings(reference,3),
        "candidateOpeningCount": openings(visible,3*16),
        "outerEdges": straight_edges(reference,visible),
    }


def openings(mask, area):
    h,w = mask.shape
    _,_,stats,_ = cv2.connectedComponentsWithStats(np.uint8(~mask),connectivity=4)
    return sum(1 for x,y,a,b,count in stats[1:] if x>0 and y>0 and x+a<w and y+b<h and count>=area)


def straight_edges(reference,candidate):
    """Measure independent exterior line angles on sufficiently straight arcs."""
    covered = reference.any(axis=0)
    cols = np.flatnonzero(covered)
    if len(cols)<15:
        return []
    footprint = np.argmax(reference,axis=0)
    foot = len(reference)-1-np.argmax(reference[::-1],axis=0)
    checks = []
    for label,native in (("upper",footprint),("lower",foot)):
        for region in np.array_split(cols, 2):
            if len(region)<7:
                continue
            m,b = np.polyfit(region,native[region],1)
            if np.max(np.abs(native[region]-(m*region+b)))>1.25:
                continue
            at = 4*region+2
            alpha = candidate[:,at]
            if not alpha.any(axis=0).all():
                continue
            observed = np.argmax(alpha,axis=0) if label=="upper" else len(candidate)-1-np.argmax(alpha[::-1],axis=0)
            fitted,_ = np.polyfit(region,observed/4,1)
            angle = float(np.rad2deg(abs(np.arctan(m)-np.arctan(fitted))))
            residual = abs(fitted-m)*float(region[-1]-region[0])
            passes = angle<=5 or ((region[-1]-region[0])<11 and residual<=1.25)
            checks.append({
                "edge":label,"columnsOriginalPx":[int(region[0]),int(region[-1])+1],
                "angleDeltaDeg":angle,"endYResidualOriginalPx":residual,"withinTolerance":bool(passes)
            })
    return checks


def write_index(candidate_entries):
    page = """<!doctype html><meta charset="utf-8"><title>SkaraHD 012C–036A</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{background:#222a31;color:#ece8e0;font:16px system-ui;max-width:1240px;margin:25px auto;padding:0 20px}
a{color:#a7d1ec}.panel{margin:1rem 0}summary{cursor:pointer;padding:.5rem}img{width:100%;height:auto}</style>
<h1>SkaraHD 012C–036A</h1>
<p>原图与离线高清候选同尺度对照。<a href="selection.json">选取顺序</a> ·
<a href="manifest.json">候选索引</a> · <a href="verification.json">核验记录</a> ·
<a href="assembly-verification.json">专项试拼量测</a></p>
"""
    assembly = OUT/"review/assembly.png"
    if assembly.is_file():
        page += '<p><a href="review/assembly.png">同参数试拼</a></p>'
    extended = OUT/"map-top-edge-verification.json"
    if extended.is_file():
        page += '<p><a href="review/map-top-edges.png">地图组合顶边对照</a> · <a href="map-top-edge-verification.json">地图组合顶边核验</a></p>'
    if (OUT/"review/bamboo-projection.png").is_file():
        page += '<p><a href="review/bamboo-projection.png">竹墙投影修改对照</a></p>'
    for target,label in (
        ("review/revision-2/details.html","500 件细节复核 · 原图、修改前、修改后"),
        ("review/revision-2/assembly.html","181 件地图邻接试拼 · 原图、修改前、修改后"),
    ):
        if (OUT/target).is_file():
            page += f'<p><a href="{target}">{label}</a></p>'
    for number, graphics, dark, light in candidate_entries:
        title = f"{number} · {graphics[0]}–{graphics[-1]}"
        page += f'<details class="panel"><summary>{title}</summary><p><a href="{light}">浅底对照</a></p><img loading="lazy" src="{dark}" alt="{title}"></details>'
    (OUT/"index.html").write_text(page,encoding="utf-8")


def main():
    selection = read(OUT/"selection.json")
    items = read(OUT/"items.json")
    manifest = read(OUT/"manifest.json")
    candidates = manifest["items"]
    assert list(candidates) == list(items) == selection["graphics"]
    paths = read(ROOT/"workspace.json")["paths"]
    name = f"{selection['graphics'][0]}-{selection['graphics'][-1]}"
    archive = ROOT / paths["itemHdPrototypes"] / name
    archive.mkdir(parents=True,exist_ok=True)
    records, gallery = [], []

    def record(number,graphics,purpose,source):
        limits = sorted(set(graphics),key=lambda g:int(g,16))
        domain = limits[0] if len(limits)==1 else f"{limits[0]}-{limits[-1]}"
        folder = archive/domain
        folder.mkdir(exist_ok=True)
        target = folder/f"{number}_{domain}_{purpose}.png"
        shutil.copyfile(source,target)
        digest = sha256(target.read_bytes()).hexdigest()
        assert digest == sha256(source.read_bytes()).hexdigest()
        records.append({
            "path":target.relative_to(archive).as_posix(),"graphics":limits,"boardNumber":number,
            "source":source.relative_to(ROOT).as_posix(),"sha256":digest,"bytes":target.stat().st_size,
        })

    for number,board in read(OUT/"board-plan.json").items():
        graphics = board["graphics"]
        record(number,graphics,"原图参考",OUT/board["original"])
        dark,light = [OUT/"review"/f"{number}-{tone}.png" for tone in ("dark","light")]
        compare(graphics,items,candidates,dark,"dark")
        compare(graphics,items,candidates,light,"light")
        record(number,graphics,"审核对照深底",dark)
        record(number,graphics,"审核对照",light)
        gallery.append((number,graphics,dark.relative_to(OUT).as_posix(),light.relative_to(OUT).as_posix()))

    sheets = (
        "material-surfaces.png", "objects.png", "objects-directions.png",
        "objects-structure-02.png","objects-structure.png",
        "objects-final-pair.png","02DC-lamp.png",
    )
    for number,board in enumerate(sheets,51):
        key = f"boards/{board}"
        assigned = [g for g,c in candidates.items() if c["design"]["master"]==key]
        members = {
            "objects-structure-02.png":["01FA","02DB","02DA","0313","023A","02DC"],
            "objects-structure.png":["01FA","02DB","02DA","0313","023A","02DC"],
            "objects-final-pair.png":["02DB","02DC"],
        }
        affected = members.get(board,assigned)
        revision = {
            "objects-structure-02.png":"生成02","objects-final-pair.png":"生成03","02DC-lamp.png":"生成03",
        }
        record(f"{number:03d}",affected,revision.get(board,"生成01"),OUT/key)
        prompt = OUT/key.replace(".png","-prompt.txt")
        if prompt.is_file():
            records[-1]["prompt"] = {"file":prompt.relative_to(ROOT).as_posix(),"key":"imagegen"}
        records[-1]["selectedFor"] = assigned

    assembly_file = OUT/"assembly-verification.json"
    measured = set()
    if assembly_file.is_file():
        assembly = read(assembly_file)
        for offset,report in enumerate(assembly["groups"].values(),58):
            record(f"{offset:03d}",report["graphics"],"试拼审核对照",OUT/report["comparison"])
            measured.update(report["graphics"])
    map_file = OUT/"map-top-edge-verification.json"
    if map_file.is_file():
        map_review = read(map_file)
        shown = {}
        for group in map_review["groups"]:
            if group["before"]["status"]!="top-edge-pass" and group["after"]["status"]=="top-edge-pass":
                shown.setdefault(group["names"][0],group["graphics"])
            measured.update(group["graphics"])
        graphics = [g for pair in list(shown.values())[:6] for g in pair]
        record("061",graphics,"地图试拼顶边审核对照", OUT/map_review["comparison"])
    bamboo = OUT/"review/bamboo-projection.png"
    if bamboo.is_file():
        record("062",["0212","0215","0217","0219"],"竹墙投影修改对照",bamboo)

    revision=OUT/"review/revision-2"
    details_file=revision/"details-review.json"
    map_followup_file=revision/"assembly-measurements.json"
    detail_review=None
    map_followup=None
    if details_file.is_file():
        details=read(details_file)
        for number,board in enumerate(details["boards"],71):
            record(f"{number:03d}",board["graphics"],"细节复修样张",OUT/board["file"])
        for number,board in enumerate(details["everyGraphicBoards"],101):
            record(f"{number:03d}",board["graphics"],"逐件复修对照",OUT/board["file"])
        detail_review={
            "report":details_file.relative_to(OUT).as_posix(),
            "visuallyCompared":len(details["scope"]["visuallyCompared"]),
            "revised":len(details["scope"]["revised"]),
        }
    if map_followup_file.is_file():
        map_followup=read(map_followup_file)
        for number,board in enumerate(map_followup["boards"],151):
            record(f"{number:03d}",board["graphics"],"地图邻接补审对照",revision/board["file"])
        measured.update(map_followup["passingTargetGraphics"])

    geometric = {g:check_asset(source,candidates[g]) for g,source in items.items()}
    deviations = {g:c["design"]["visibleHeightDeviationOriginalPx"] for g,c in candidates.items()}
    above = {g:x for g,x in deviations.items() if x is None or x>1.25}
    map_evidence = read(OUT/"map-join-leads.json")["pairs"]
    observed = {g for pair in map_evidence for g in pair["graphics"]}
    result = {
        "graphicCount":len(items),"textureChannelsChecked":len(items)*5,
        "archiveBoardsChecked":len(records),
        "candidateStatus":dict(Counter(c["status"] for c in candidates.values())),
        "assemblyCoverage": {
            "graphicsMeasured":sorted(measured),
            "graphicsWithUnmeasuredMapAdjacency":sorted(observed-measured),
            "graphicsWithoutMeasuredOrMapAdjacencyEvidence":sorted(set(items)-observed-measured),
            "scope": "One measured configuration does not validate other joins or unmeasured features.",
        },
        "projection":{
            "visibleHeightThresholdOriginalPx":1.25,
            "visibleHeightDeviationOriginalPx":deviations,"visibleHeightReview":above,
            "perGraphicOuterGeometry":geometric,
            "outerEdgesMeasuredCount":sum(bool(x["outerEdges"]) for x in geometric.values()),
            "outerAngleReview": [
                g for g,x in geometric.items() if any(not e["withinTolerance"] for e in x["outerEdges"])
            ],
            "interiorOpeningCountReview": [
                g for g,x in geometric.items() if x["referenceOpeningCount"]!=x["candidateOpeningCount"]
            ],
            "assemblyReview":assembly_file.relative_to(OUT).as_posix() if assembly_file.is_file() else None,
            "topEdgeReview":map_file.relative_to(OUT).as_posix() if map_file.is_file() else None,
        },
    }
    if detail_review:
        result["detailRevision"]=detail_review
    if map_followup:
        result["adjacencyFollowup"]={
            "report":map_followup_file.relative_to(OUT).as_posix(),
            "targets":len(map_followup["targetGraphics"]),
            "passingTargetGraphics":map_followup["passingTargetGraphics"],
            "reviewTargetGraphics":map_followup["reviewTargetGraphics"],
        }
    write(OUT/"verification.json",result)
    write(archive/"画板索引.json",{
        "schemaVersion":1,"batch":name,"graphicCount":len(items),
        "rangeFolders":len({str(Path(r["path"]).parent) for r in records}),"boards":records,
    })
    write_index(gallery)
    print(f"Verified {len(items)} candidates, {len(items)*5} aligned textures and {len(records)} archived boards.")
    print(f"Visible-height deviations beyond 1.25 original px: {len(above)}")


if __name__ == "__main__":
    main()
