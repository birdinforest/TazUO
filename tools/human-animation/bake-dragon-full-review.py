"""Bake and audit every populated 0x003D animation slot into a review pack."""

import argparse
from collections import defaultdict
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import shutil

import cv2
import numpy as np
from PIL import Image

from importlib import import_module
review = import_module("bake-dragon-walk-review")

GRAPHIC = "0x003D"
ASSET_VERSION = "4.0.0-review.1"
VERSION_DATE = "2026-11-24"
ACTIONS = {
    0:"步行", 1:"站立", 2:"倒地一", 3:"倒地二", 4:"攻击一", 5:"攻击二",
    6:"攻击三", 10:"踉跄", 11:"拍击地面", 12:"施法", 15:"受击二", 16:"受击三",
    17:"待机动作一", 18:"待机动作二", 19:"飞行", 20:"降落", 21:"空中倒地",
}
FAMILIES = {
    "ground": (0, 0), "flight": (19, 2), "flight-up": (19, 0),
    "fallen": (2, 3), "fallen-flat": (3, 3),
    "wing-attack": (6, 3), "cast": (12, 7), "aerial-fall": (21, 6),
}


def read_rgba(path):
    with Image.open(path) as image:
        return np.array(image.convert("RGBA"))


def split_board(path, dest, family):
    """Extract the five isolated subjects; loose low-alpha tint is discarded."""
    rgba = read_rgba(path)
    height, width = rgba.shape[:2]
    files = []
    for direction in range(5):
        row, col = divmod(direction, 3)
        cell = rgba[row*height//2:(row+1)*height//2, col*width//3:(col+1)*width//3].copy()
        solid = (cell[...,3] >= 192).astype(np.uint8)
        if np.median(cell[[0,0,-1,-1],[0,-1,0,-1],3]) >= 128:
            # A pale matte leaked into this board's alpha. Keep only the
            # painted warm subject before slicing and registering it.
            red,green,blue = np.moveaxis(cell[...,:3].astype(np.int16),2,0)
            solid &= (red-green>9)&(red-blue>20)
        count, labels, stats, _ = cv2.connectedComponentsWithStats(solid)
        if count < 2:
            raise ValueError(f"No subject found in {path.name}, slot {direction}")
        dominant = 1+stats[1:, cv2.CC_STAT_AREA].argmax()
        subject = (labels == dominant).astype(np.uint8)
        if family == "flight" and direction == 2:
            # This painted cell adds a second head. Use the other elevation
            # of the same flight projection when choosing correspondence.
            files.append(None)
            continue
        x,y,w,h = cv2.boundingRect(subject)
        cell[...,3] = np.where(subject, 255, 0)
        cell[subject == 0,:3] = 0
        file = dest/f"{family}-{direction}.png"
        Image.fromarray(cell[y:y+h,x:x+w]).save(file)
        files.append(file)
    return files


@dataclass
class Anchor:
    family: str
    source: np.ndarray
    pixels: np.ndarray
    support: np.ndarray
    lookup: np.ndarray
    confidence: np.ndarray


def solve_flow(solver, current, previous):
    backward = solver.calc(current, previous, None)
    forward = solver.calc(previous, current, None)
    coords = review.grids(current.shape[1], current.shape[0]) + backward
    error = np.linalg.norm(backward + review.remap(forward, coords), axis=2)
    pigment = abs(current.astype(np.float32) - review.remap(previous, coords))
    confidence = np.exp(-.085 * error**2 - .00010 * pigment**2)
    return coords, confidence


def fit_anchor(family, original, artwork, solver, explicit=False):
    source = read_rgba(original)
    h,w = source.shape[:2]
    expanded, mask, (x,y,rw,rh) = review.prepare_master(artwork)
    pixels = expanded[y:y+rh,x:x+rw].copy()
    support = mask[y:y+rh,x:x+rw].copy()
    grid = review.grids(w,h)
    scale = np.array([rw/w,rh/h],np.float32)
    if explicit:
        points, values, _ = zip(*review.LANDMARKS)
        lookup = (review.thin_plate_map(points, values, grid)+.5)*scale-.5
        trust = np.ones((h,w),np.float32)
        return Anchor(family,source,pixels,support,lookup,trust)
    # Normalize the master to the source bounds first, and refine small
    # discrepancies in the painted contour and joints using bounded flow.
    crop = cv2.resize(pixels,(w,h),interpolation=cv2.INTER_AREA)
    alpha = cv2.resize(support,(w,h),interpolation=cv2.INTER_AREA)
    rgba = np.dstack((crop,np.rint(alpha*255))).astype(np.uint8)
    old = np.pad(review.motion_signal(source), 9)
    new = np.pad(review.motion_signal(rgba), 9)
    fitted, trust = solve_flow(solver,old,new)
    fitted = fitted[9:-9,9:-9]-9
    delta = fitted-grid
    length = np.maximum(1,np.linalg.norm(delta, axis=2))
    fitted = grid+delta*np.minimum(1,max(3,min(w,h)*.09)/length)[...,None]
    lookup = (fitted+.5)*scale-.5
    return Anchor(family,source,pixels,support,lookup,trust[9:-9,9:-9])


def prepare_anchors(root, masters, solver, source_keys):
    directions = defaultdict(dict)
    for family,(action,frame) in FAMILIES.items():
        files = split_board(masters/f"{family}-board.png", masters, family)
        for direction,file in enumerate(files):
            use_approved = (family,direction)==("ground",2)
            if use_approved:
                file = root/"dragon-walk-review/reference-master.png"
            if (family,direction)==("flight",2) and (masters/"flight-side-master.png").is_file():
                file = masters/"flight-side-master.png"
            if file is None:
                continue
            key = source_keys[action,direction,frame]
            directions[direction][family] = fit_anchor(family,root/"source"/key["file"],
                                                       file,solver,explicit=use_approved)
    return directions


def place(frames, source_dir):
    left = min(-f["centerX"] for f in frames)-14
    top = min(-f["height"]-f["centerY"] for f in frames)-14
    right = max(f["width"]-f["centerX"] for f in frames)+14
    bottom = max(-f["centerY"] for f in frames)+14
    rects, images, signals = [], [], []
    for f in frames:
        w,h = f["width"],f["height"]
        x,y = -f["centerX"]-left, -h-f["centerY"]-top
        image = read_rgba(source_dir/f["file"])
        canvas = np.zeros((bottom-top,right-left,4),np.uint8)
        canvas[y:y+h,x:x+w] = image
        rects.append((x,y,w,h))
        images.append(image)
        signals.append(review.motion_signal(canvas))
    return images, signals, rects


def bind_pose(anchor, signal, rect, solver):
    x,y,w,h = rect
    sh,sw = anchor.source.shape[:2]
    projected = np.zeros_like(signal)
    projected[y:y+h,x:x+w] = cv2.resize(review.motion_signal(anchor.source),(w,h),interpolation=cv2.INTER_LINEAR)
    coords, trust = solve_flow(solver,signal,projected)
    logical = (coords-(x,y)+.5)*np.array((sw/w,sh/h))-.5
    reference_mask = (anchor.source[...,3] >= 128).astype(np.float32)
    overlap = review.remap(reference_mask,logical)
    visible = signal > 25
    normalized = np.clip(trust*overlap,0,1)
    score = float(normalized[visible].mean()) if visible.any() else 0
    return logical.astype(np.float32), normalized, score


def eligible(group, index, count):
    if group==19:
        return ("flight-up","flight")
    if group==20:
        return ("flight-up","flight") if index==0 else ("flight-up","flight","ground")
    if group==21:
        if index==0:
            return ("flight-up","flight")
        return ("aerial-fall",) if index==count-1 else ("flight","aerial-fall","fallen-flat")
    if group in (2,3):
        final = "fallen" if group==2 else "fallen-flat"
        return (final,"ground") if index==0 else (final,)
    if group==6:
        if index==0:
            return ("ground",)
        return ("wing-attack",) if index==count-1 else ("ground","wing-attack","flight-up")
    if group==12:
        return ("cast",) if index==count//2 else ("ground","cast","flight-up")
    return ("ground",)


def seed_poses(group, signals, rects, candidates, solver):
    count = len(signals)
    indexes = [0]
    if group in (2,3,6,12,19,20,21) and count>1:
        # Add keys only where the projection changes enough to expose a
        # different surface. Ordinary walking uses one reference per view
        # throughout the loop, as in the approved sample.
        indexes = sorted({0,count//2,count-1})
    if group==19 and count>3:
        indexes = sorted({2,*indexes})
    seeds = []
    for idx in indexes:
        choices = [name for name in eligible(group,idx,count) if name in candidates]
        if not choices:
            choices = [name for name in ("flight-up","flight","ground") if name in candidates]
        ranked = []
        for name in choices:
            anchor = candidates[name]
            coords, trust, score = bind_pose(anchor,signals[idx],rects[idx],solver)
            ranked.append((score,anchor,coords,trust))
        _,anchor,coords,trust = max(ranked,key=lambda option:option[0])
        master_uv = review.remap(anchor.lookup,coords,border=cv2.BORDER_REPLICATE)
        trust *= np.sqrt(review.remap(anchor.confidence,coords))
        seeds.append((idx,anchor,master_uv,trust))
    return seeds


def motion_maps(signals, solver, cyclic):
    count = len(signals)
    result = {}
    for i in range(count if cyclic and count>1 else count-1):
        j=(i+1)%count
        for a,b in ((i,j),(j,i)):
            result[a,b] = solve_flow(solver,signals[a],signals[b])
    return result


def track_to(seed, target, direction, count, motion, cyclic):
    index, anchor, lookup, confidence = seed
    distance = 0
    while index != target:
        next_index = index+direction
        if not cyclic and not 0 <= next_index < count:
            return None
        next_index %= count
        uv, trust = motion[next_index,index]
        lookup = review.remap(lookup,uv,border=cv2.BORDER_REPLICATE)
        confidence = trust*(.26+.74*review.remap(confidence,uv))
        index = next_index
        distance += 1
    return anchor,lookup,confidence,distance


def selected_tracks(seeds, target, count, motion, cyclic):
    if count==1:
        return [track_to(seeds[0],0,1,count,motion,cyclic)]
    indexes = [s[0] for s in seeds]
    if target in indexes:
        return [track_to(seeds[indexes.index(target)],target,1,count,motion,cyclic)]
    lower = [s for s in seeds if s[0]<target]
    upper = [s for s in seeds if s[0]>target]
    paths = []
    if lower or cyclic:
        paths.append(track_to((lower or seeds)[-1],target,1,count,motion,cyclic))
    if upper or cyclic:
        paths.append(track_to((upper or seeds)[0],target,-1,count,motion,cyclic))
    return paths


def approved_swatches(path):
    rgba = read_rgba(path)
    x,y,w,h = cv2.boundingRect((rgba[...,3]>=128).astype(np.uint8))
    rgb = rgba[y:y+h,x:x+w,:3].astype(np.float32)
    gray = rgb@np.array([.56,.32,.12],np.float32)
    tiles = []
    for (a,b,c,d) in ((.43,.58,.54,.68),(.64,.36,.72,.42)):
        tile = gray[round(b*h):round(d*h),round(a*w):round(c*w)]
        tile = cv2.resize(tile,(72,72),interpolation=cv2.INTER_AREA)
        grain = tile-cv2.GaussianBlur(tile,(0,0),5)
        tiles.append(np.clip(grain/max(float(grain.std())*2.4,1),-1,1))
    return tiles


def bake_frame(sprite, backup, rect, tracks, swatches, density, group, preserve_source=None):
    x,y,w,h = rect
    coords = review.grids(w,h,density)
    source,alpha = review.rgba_sample(sprite,coords)
    base,_ = review.rgba_sample(backup,(coords+.5)*2-.5)
    zone = np.s_[y:y+h,x:x+w]
    size = (w*density,h*density)
    transfers, strengths, grain = [], [], []
    red,green,blue = np.moveaxis(source,2,0)
    membrane = np.clip((green-.33*red-3)/30,0,1)*np.clip((green-39)/31,0,1)
    for anchor,lookup,confidence,distance in tracks:
        uv = review.remap(lookup[zone],coords,border=cv2.BORDER_REPLICATE)
        certainty = cv2.resize(confidence[zone],size,interpolation=cv2.INTER_LINEAR)
        painted = review.remap(anchor.pixels,uv,border=cv2.BORDER_REPLICATE)
        present = review.remap(anchor.support,uv)
        # Keep the source's wing/skin boundary and dark occlusions. Remove
        # mismatched paint gradually so it does not introduce a hard seam.
        pr,pg,pb = np.moveaxis(painted,2,0)
        master_membrane = np.clip((pg-.33*pr-3)/30,0,1)*np.clip((pg-39)/31,0,1)
        class_error = abs(membrane-master_membrane)
        shadow = np.clip((red+20)/75,.14,1)
        match = (1-.68*class_error)*shadow
        numeric_weight = 1/(1+distance)**2
        strengths.append((certainty*present*match,numeric_weight))
        transfers.append(painted)
        th,tw = anchor.support.shape
        # The approved master supplies the texture in low-trust areas too,
        # without copying wing or facial geometry across an occlusion.
        tex = uv*np.array([tw**-1,th**-1],np.float32)*np.array([375,315],np.float32)
        skin = review.remap(swatches[0],tex,border=cv2.BORDER_REFLECT)
        wing = review.remap(swatches[1],tex*.78,border=cv2.BORDER_REFLECT)
        grain.append((1-membrane)*skin+membrane*wing)
    total_basis = sum(b for _,b in strengths)
    weights = [confidence*b/total_basis for confidence,b in strengths]
    support = sum(weights)
    paint = sum(im*weight[...,None] for im,weight in zip(transfers,weights))
    paint /= np.maximum(support[...,None],.001)
    # Retain broad source shading of crossed wings, legs and neck. The
    # master contributes its interior color, linework and microstructure.
    luma = source@np.array((.52,.36,.12),np.float32)
    source_level = cv2.GaussianBlur(luma*alpha,(0,0),density*1.6)/np.maximum(cv2.GaussianBlur(alpha,(0,0),density*1.6),.001)
    form = np.clip((luma-source_level)*.23,-10,10)
    paint += form[...,None]
    keep = np.clip((support-.06)/.61,0,.94)
    texture = sum(g*b/total_basis for g,(_,b) in zip(grain,strengths))
    relief = 18*texture*np.clip((luma-10)/51,0,1)*alpha**3
    base = base+relief[...,None]
    rgb = base*(1-keep[...,None])+paint*keep[...,None]
    if group==12:
        # Preserve the yellow/orange spell pixels present in the source.
        flame = np.clip((green-145)/55,0,1)*np.clip((red-190)/40,0,1)
        rgb = rgb*(1-flame[...,None])+source*flame[...,None]
    if preserve_source is not None:
        preserve = review.remap(preserve_source, coords)[..., None]
        rgb = rgb * (1 - preserve) + source * preserve
    alpha8 = np.rint(alpha*255).astype(np.uint8)
    pixels = np.dstack((np.rint(np.clip(rgb,0,255)).astype(np.uint8),alpha8))
    pixels[alpha8==0,:3] = 0
    opacity = alpha8>=128
    return pixels, float(keep[opacity].mean()) if opacity.any() else 0


def save_frame(frame, path, density, pixels, source, weight):
    h,w = source.shape[:2]
    assert pixels.shape==(h*density,w*density,4)
    a = pixels[...,3].astype(np.float32).reshape(h,density,w,density).mean((1,3))
    if not np.array_equal(a>=128,source[...,3]>=128):
        raise ValueError(f"Silhouette changed: {path}")
    assert not np.any(pixels[pixels[...,3]==0,:3])
    return {"file":str(path),"size":[w*density,h*density],
            "center":[frame["centerX"]*density,frame["centerY"]*density],
            "meanMasterWeight":round(weight,4)}


def preview_data(frame, candidate):
    return {
        "frame":frame["frame"],
        "center":[frame["centerX"],frame["centerY"]],
        "size":[frame["width"],frame["height"]],
        "images":[Path("../source",frame["file"]).as_posix(),
                  Path("../versions/v3-material-detail/hd-2x",frame["file"]).as_posix(),
                  candidate],
    }


def bake(args):
    root,out = args.workspace,args.output
    masters=out/"masters"
    backup=root/"versions/v3-material-detail/hd-2x"
    out.mkdir(parents=True,exist_ok=True)
    source = json.loads((root/"source/source-manifest.json").read_text())
    target = next(t for t in source["targets"] if t["graphic"]==GRAPHIC)
    groups = defaultdict(list)
    keys = {}
    for f in target["frames"]:
        groups[f["group"],f["direction"]].append(f)
        keys[f["group"],f["direction"],f["frame"]]=f
    cv2.setNumThreads(1)
    solver=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    cameras=prepare_anchors(root,masters,solver,keys)
    swatches=approved_swatches(root/"dragon-walk-review/reference-master.png")
    approved=json.loads((root/"dragon-walk-review/review-manifest.json").read_text())
    selected = set(args.groups or ACTIONS)
    if selected - set(ACTIONS):
        raise ValueError(f"Unknown action groups: {sorted(selected - set(ACTIONS))}")
    audit = {}
    if args.groups:
        previous = json.loads((out/"manifest.json").read_text())
        if previous["graphic"] != GRAPHIC or len(previous["frames"]) != len(keys):
            raise ValueError("A partial bake needs a complete existing review pack")
        audit = {(r["group"],r["direction"],r["frame"]):r for r in previous["frames"]}
    for (group,direction),frames in sorted(groups.items()):
        if group not in selected:
            continue
        frames.sort(key=lambda f:f["frame"])
        images,signals,rects=place(frames,root/"source")
        keep_approved=(group,direction)==(0,2)
        cyclic=group in (0,19)
        if not keep_approved:
            seeds=seed_poses(group,signals,rects,cameras[direction],solver)
            motion=motion_maps(signals,solver,cyclic)
        weights=[]
        for frame,im,rect in zip(frames,images,rects):
            i=frame["frame"]
            entry={k:frame[k] for k in ("group","direction","frame")}
            old=read_rgba(backup/frame["file"])
            tracks=[] if keep_approved else selected_tracks(seeds,i,len(frames),motion,cyclic)
            entry["masters"]=["approved-side-walk"] if keep_approved else list(dict.fromkeys(t[0].family for t in tracks))
            for density in (4,2):
                p=Path(f"frames-{density}x",f"group-{group:02d}",f"direction-{direction}",f"frame-{i:02d}.png")
                destination=out/p
                destination.parent.mkdir(parents=True,exist_ok=True)
                if keep_approved:
                    prior=approved["frames"][i][f"{density}x"]
                    shutil.copyfile(root/"dragon-walk-review"/prior["file"],destination)
                    rgba,weight=read_rgba(destination),prior["meanMasterWeight"]
                else:
                    rgba,weight=bake_frame(im,old,rect,tracks,swatches,density,group)
                    Image.fromarray(rgba).save(destination,compress_level=3)
                entry[f"{density}x"]=save_frame(frame,p,density,rgba,im,weight)
            audit[group,direction,i] = entry
            weights.append(entry["4x"]["meanMasterWeight"])
        avg=np.mean(weights)
        print(f"{group:02d}/{direction}: {len(frames):2d} frames, mean paint weight {avg:.2f}",flush=True)
    records = [audit[key] for key in keys]
    sequences = []
    for (group,direction),frames in sorted(groups.items()):
        previews = [preview_data(f,audit[group,direction,f["frame"]]["2x"]["file"])
                    for f in sorted(frames,key=lambda f:f["frame"])]
        sequences.append({"group":group,"name":ACTIONS[group],"direction":direction,"frames":previews})
    manifest={"graphic":GRAPHIC,"scope":"Offline review only","frameCount":len(records),
              "approvedFramesCopied":sum((x["group"],x["direction"])==(0,2) for x in records),
              "densityVariants":[4,2],"frames":records}
    write_review_metadata(root,out,manifest)
    return sequences


def write_review_metadata(root, out, manifest):
    """Describe the review package without rebaking the PNGs."""
    source_path = root/"source/source-manifest.json"
    source_manifest = json.loads(source_path.read_text())
    source = next(target for target in source_manifest["targets"] if target["graphic"] == GRAPHIC)
    frames = manifest["frames"]
    def frame_key(frame):
        return frame["group"],frame["direction"],frame["frame"]

    if manifest["graphic"] != GRAPHIC or list(map(frame_key,frames)) != list(map(frame_key,source["frames"])):
        raise ValueError("Review metadata requires the complete source frame sequence")
    counts = defaultdict(lambda: defaultdict(int))
    for frame in frames:
        counts[frame["group"]][frame["direction"]] += 1
        for density in manifest["densityVariants"]:
            if not (out/frame[f"{density}x"]["file"]).is_file():
                raise ValueError(f"Missing {density}x PNG for {frame_key(frame)}")
    manifest["assetVersion"] = ASSET_VERSION
    manifest["metadata"] = "meta.json"
    content = (json.dumps(manifest,indent=2)+"\n").encode("utf-8")
    (out/"manifest.json").write_bytes(content)
    approved_count = sum((f["group"],f["direction"]) == (0,2) for f in frames)
    runtime_pack = root/"hd-2x"
    runtime_manifest = json.loads((runtime_pack/"manifest.json").read_text())
    runtime_dragon = next(t for t in runtime_manifest["targets"] if t["graphic"] == GRAPHIC)
    imported = runtime_dragon.get("assetVersion") == ASSET_VERSION
    metadata = {
        "schemaVersion": 1,
        "assetId": "dragon-unmounted-003d",
        "assetVersion": ASSET_VERSION,
        "versionDate": VERSION_DATE,
        "revision": 4,
        "status": "local-client-test" if imported else "offline-review",
        "review": {
            "approvedSample": {"group":0,"direction":2,"frames":approved_count,
                               "manifest":"../dragon-walk-review/review-manifest.json"},
            "fullPackApproval": "pending",
            "viewer": "review.html",
            "previewHue": 2944,
            "previewFrameMilliseconds": 100,
        },
        "runtime": {
            "imported": imported,
            "currentPack": "../hd-2x",
            "currentDragonRevision": runtime_dragon.get("revision",runtime_manifest["revision"]),
            "currentDragonVersion": runtime_dragon.get("assetVersion"),
        },
        "source": {
            "graphic": source["graphic"],
            "animationId": source["animationId"],
            "container": source["source"]+".mul",
            "layout": source["layout"],
            "frameManifest": "../source/source-manifest.json",
        },
        "baseline": {"revision":3,"manifest":"../versions/v3-material-detail/hd-2x/manifest.json"},
        "coverage": {
            "logicalFrames": len(frames),
            "approvedSampleFrames": approved_count,
            "newFrames": len(frames)-approved_count,
            "pngFiles": len(frames)*len(manifest["densityVariants"]),
            "actionGroups": len(counts),
            "storedDirections": sorted({f["direction"] for f in frames}),
            "sequences": sum(len(directions) for directions in counts.values()),
            "actions": [{"group":group,"name":ACTIONS[group],
                         "framesByDirection":dict(sorted(directions.items()))}
                        for group,directions in sorted(counts.items())],
        },
        "densities": [{"scale":density,"directory":f"frames-{density}x",
                       "role":"master" if density==4 else "client-candidate"}
                      for density in manifest["densityVariants"]],
        "frameFormat": {
            "imageFormat":"PNG",
            "channels":"RGBA",
            "alpha":"straight",
            "transparentRgb":[0,0,0],
            "frameKey":["group","direction","frame"],
            "dimensionsAndCenterUnits":"texture pixels at the declared density",
            "logicalSilhouetteAlphaThreshold":128,
        },
        "improvements": [
            {"id":"painted-view-masters","description":"按方向和关键姿势配准高清母图，细化龙鳞、翼骨、翼膜、角与爪。"},
            {"id":"motion-registration","description":"以源帧锚点对齐各姿势，使用双向光流传播材质，保留透明孔洞与帧序。"},
            {"id":"difficult-action-keyframes","groups":[6,12,19,21],
             "description":"为挥翼攻击、施法、侧向飞行与空中倒地补做关键姿势母图。"},
            {"id":"alpha-coverage","description":"沿用源轮廓生成透明覆盖率，清除全透明像素的 RGB。"},
            {"id":"synchronized-review","description":"原版、第三版和新版同步播放，支持逐帧、调色与背景切换。"},
        ],
        "provenance": {
            "approvedMaster":"../dragon-walk-review/reference-master.png",
            "masterBoardPrompts":"masters/prompts.json",
            "sideFlightPrompt":"masters/flight-side-prompt.txt",
            "generator":"../../../../tools/human-animation/bake-dragon-full-review.py",
            "productionGuide":"../../../../docs/hd-animation-frame-production.md",
        },
        "qualityNotes": [
            "全量结构与轮廓核对、批准样片逐字节检查和浏览器检查的记录见 README.md。",
            "挥翼攻击和空中倒地的个别中间帧混用第三版明暗与母图局部纹理。",
        ],
        "frameManifest": {
            "path":"manifest.json",
            "sha256":hashlib.sha256(content).hexdigest(),
        },
        "reviewNotes":"README.md",
    }
    (out/"meta.json").write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("workspace",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("hues",type=Path,nargs="?")
    p.add_argument("--groups",type=int,nargs="+",help="Rebake the given groups in an existing complete review")
    p.add_argument("--metadata-only",action="store_true",help="Refresh metadata for an existing review without baking")
    args=p.parse_args()
    if args.metadata_only:
        if args.hues or args.groups:
            p.error("--metadata-only uses only the workspace and output arguments")
        manifest = json.loads((args.output/"manifest.json").read_text())
        write_review_metadata(args.workspace,args.output,manifest)
        return
    if args.hues is None:
        p.error("the hues file is required when baking frames")
    sequences=bake(args)
    from importlib import import_module
    import_module("make-dragon-full-review").write_previews(args.output,sequences,args.hues,args.groups)


if __name__=="__main__":
    main()
