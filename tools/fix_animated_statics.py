"""Stabilize animated HD static sprites (lights, piers, troughs, cauldrons, etc.).

Root cause: UO animates statics via animdata.mul frame offsets (`graphic + AnimOffset`).
In native MUL art, the structural body (torch handle, candelabra stand, brazier legs,
lantern cage, wooden pier piling, water trough) is pixel-identical across frames while
only the flame / water / glow pixels move. Independently generated HD frames cause body
morphing/wobbling, and partial-HD chains cause violent HD <-> low-res flickering.

Fix:
1. Align all native MUL frames of each animated family by UO anchor (w//2, h-22).
2. Partition pixels into exact static body (`all native frames equal`) vs dynamic effect.
3. Lock ALL 5 channels (albedo, normal, roughness, faces, ao) of the static body
   bit-for-bit to the family's canonical hero HD frame (`0.000` body drift).
4. Reconstruct coherent 4x HD dynamic regions per frame:
   - When sibling HD frames exist and have independent flames/effects (not enclosed cages),
     align each dynamic component to the hero frame's anchor while preserving true native
     motion, and smoothly composite onto the locked hero body.
   - When sibling frames are missing HD (or enclosed lantern cages where bars must stay
     locked), synthesize temporally coherent 4x HD dynamic pixels via dense optical-flow
     warping + native luminance/chroma transfer + smooth subpixel edge coverage from the
     hero frame's own 4x HD dynamic texture.
"""

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools/britain_relight"))

import hd_static_queue as hd
import uo_extract
from art_storage import ensure_art_dir
from export import byte, extend

BASE = Path("/Users/forrrest/projects/UO-Memento/Client/Data Files")
SKARA = ROOT / "src/ClassicUO.Client/Data/WorldMaterials/SkaraHD"
OUT = ensure_art_dir(ROOT / "art/item/animated-statics-fix")

# Only use sibling HD frame pasting for pure open-air flames above a static wick/torch
# where no container rim, cage bars, or bowl edge passes through dyn_4x.
# All contained fires, lanterns, piers, troughs, cauldrons, and rock waterfalls use
# material-aware hero-flow synthesis so rims/bars/wood never double or morph.
SIBLING_FLAME_BASES = {
    0x0A07,  # wall torch
    0x0A0C,  # wall torch
    0x0A12,  # torch
    0x0B1D,  # candelabra
    0x0B26,  # candelabra
    0x0DE3,  # campfire (4 existing crisp open-air HD flames above logs)
    0x142C,  # candle
}

# Pier/piling where blue water splashes over warm wood bark inside dyn_4x
WATER_WOOD_SPLIT_BASES = {
    0x03AE,  # pier (water piling)
}

# Skip pure-effect / zero-static-body families that are already full-HD or non-structural
SKIP_BASES = {
    0x0DDA,  # red moongate (0.7% static, pure portal)
    0x0DDB,  # red moongate alias
    0x0DDC,  # red moongate alias
    0x0DDD,  # red moongate alias
    0x0DDE,  # red moongate alias
    0x1FD4,  # moongate (0% static, pure portal)
    0x34B6,  # whirlpool overlap with 34B5 (handled by extending 34B5 to include 34B8)
    0x34FF,  # waterfall (0% static)
    0x351D,  # waterfall (0% static)
    0x4B4E,  # sleeping Zzz (0% static)
    0x540D,  # swimming fish (0% static)
    0x5469,  # swirly sparks (0% static)
    0x638A,  # glowing crystal (0% static, pure color cycle)
    0x11B2,  # floor saw (1.6% static, moving blade)
}


def load_animdata():
    anim_bytes = (BASE / "animdata.mul").read_bytes()
    num_blocks = len(anim_bytes) // (4 + 8 * 68)
    animdata = {}
    for b in range(num_blocks):
        boff = b * (4 + 8 * 68) + 4
        for i in range(8):
            gid = b * 8 + i
            eoff = boff + i * 68
            frames = struct.unpack_from("<64b", anim_bytes, eoff)
            _, count, interval, _ = struct.unpack_from("<BBBB", anim_bytes, eoff + 64)
            if count > 0:
                seq = [gid + frames[k] for k in range(min(count, 64))]
                uniq = list(dict.fromkeys(seq))
                if len(uniq) > 1:
                    animdata[gid] = {
                        "count": count,
                        "interval": interval,
                        "offsets": list(frames[:count]),
                        "frames": uniq,
                    }
    return animdata


def load_tiledata_meta():
    td = (BASE / "tiledata.mul").read_bytes()
    hs = len(td) >= 3_188_736
    l_stride = 30 if hs else 26
    s_base = 512 * (4 + 32 * l_stride)
    s_stride = 41 if hs else 37

    def meta(gid):
        off = s_base + (gid // 32) * (4 + 32 * s_stride) + 4 + (gid % 32) * s_stride
        if off + s_stride > len(td):
            return 0, ""
        flags = struct.unpack_from("<Q" if hs else "<I", td, off)[0]
        n_off = off + (21 if hs else 17)
        name = (
            td[n_off : n_off + 20]
            .split(b"\x00", 1)[0]
            .decode("latin1", "replace")
            .strip()
        )
        return flags, name

    return meta


def load_skara_manifests():
    m1 = json.loads((SKARA / "manifest.json").read_bytes())
    m2 = json.loads((SKARA / "world-statics.json").read_bytes())
    in_m1 = {t["graphic"]: t for t in m1["tiles"] if t.get("kind") == "static"}
    in_m2 = {t["graphic"]: t for t in m2["tiles"] if t.get("kind") == "static"}
    merged = dict(in_m1)
    merged.update(in_m2)
    return in_m1, in_m2, merged


def collect_target_families():
    animdata = load_animdata()
    meta_fn = load_tiledata_meta()
    _, _, hd_statics = load_skara_manifests()
    FLAG_ANIM = 0x01000000
    FLAG_LIGHT = 0x00800000

    families = []
    seen = set()
    for base_gid, info in sorted(animdata.items()):
        flags, name = meta_fn(base_gid)
        if not (flags & FLAG_ANIM):
            continue
        if base_gid in SKIP_BASES:
            continue
        fs = info["frames"]
        if base_gid == 0x34B5 and 0x34B8 not in fs:
            fs = fs + [0x34B8]
        # Canonicalize order so base_gid is first if present
        if base_gid in fs:
            fs = [base_gid] + [g for g in fs if g != base_gid]
        hd_in = [g for g in fs if g in hd_statics]
        if not hd_in:
            continue
        key = tuple(sorted(fs))
        if key in seen:
            continue
        seen.add(key)
        families.append(
            {
                "base": base_gid,
                "name": name,
                "is_light": bool(flags & FLAG_LIGHT),
                "frames": fs,
                "hd_frames": hd_in,
                "missing_frames": [g for g in fs if g not in hd_statics],
                "interval": info["interval"],
            }
        )
    return families


def load_hd_5ch(tile):
    roles = {
        "albedo": ("albedo", "RGBA"),
        "normal": ("normal", "RGB"),
        "roughness": ("roughness", "L"),
        "ao": ("occlusion", "L"),
        "faces": ("faces", "L"),
    }
    out = {}
    for ch, (field, mode) in roles.items():
        p = SKARA / tile[field]
        out[ch] = np.asarray(Image.open(p).convert(mode))
    return out


def compute_normal_ao_rough(rgb, alpha, base_rough=190.0, face_val=85):
    """Derive clean tangent micro-normal, AO, roughness, and face mask on dynamic regions."""
    s = extend(rgb, alpha >= 64).astype(np.float32)
    lum = s @ np.float32([0.213, 0.715, 0.072])
    micro = cv.GaussianBlur(lum, (0, 0), 1.25) - cv.GaussianBlur(lum, (0, 0), 8.0)
    ry, rx = np.gradient(micro * 0.025)
    norm = np.stack([-rx, ry, np.ones_like(lum)], axis=2)
    norm = byte((1.0 + norm / np.linalg.norm(norm, axis=2, keepdims=True)) * 127.5)
    norm[alpha == 0] = [128, 128, 255]
    rough = byte(np.clip(base_rough + micro * 0.2, 60, 245))
    rough[alpha == 0] = 255
    ao = byte(np.clip(252 + np.minimum(0.0, micro) * 0.8, 140, 255))
    ao[alpha == 0] = 255
    faces = np.where(alpha > 0, face_val, 0).astype(np.uint8)
    return norm, rough, ao, faces


def smooth_native_alpha(nat_1x_a):
    """Upscale 1x binary alpha to smooth anti-aliased 4x coverage without 4x4 stairsteps."""
    up = cv.resize(
        nat_1x_a.astype(np.float32) / 255.0,
        (nat_1x_a.shape[1] * 4, nat_1x_a.shape[0] * 4),
        interpolation=cv.INTER_CUBIC,
    )
    up = cv.GaussianBlur(np.clip(up, 0.0, 1.0), (0, 0), 0.75)
    return byte(255.0 * np.clip((up - 0.16) / 0.68, 0.0, 1.0))


def synthesize_dynamic_from_hero(
    hero_rgba, nat_hero_1x, nat_cur_1x, dyn_4x, static_4x, *, water_wood_split=False
):
    """Warp hero's 4x HD dynamic texture to match nat_cur_1x motion & lighting."""
    H4, W4 = dyn_4x.shape
    # Upscale native RGB & alpha cleanly
    nh_vis = nat_hero_1x[:, :, 3] > 0
    nc_vis = nat_cur_1x[:, :, 3] > 0
    nh_rgb1 = (
        extend(nat_hero_1x[:, :, :3], nh_vis) if nh_vis.any() else nat_hero_1x[:, :, :3]
    )
    nc_rgb1 = (
        extend(nat_cur_1x[:, :, :3], nc_vis) if nc_vis.any() else nat_cur_1x[:, :, :3]
    )

    nh_rgb4 = cv.resize(
        nh_rgb1.astype(np.float32), (W4, H4), interpolation=cv.INTER_CUBIC
    )
    nc_rgb4 = cv.resize(
        nc_rgb1.astype(np.float32), (W4, H4), interpolation=cv.INTER_CUBIC
    )
    nh_a4 = smooth_native_alpha(nat_hero_1x[:, :, 3]).astype(np.float32) / 255.0
    nc_a4 = smooth_native_alpha(nat_cur_1x[:, :, 3]).astype(np.float32) / 255.0

    # Optical flow from cur -> hero (so remap pulls hero pixels into cur positions!)
    # Use premultiplied luminance so silhouette motion & internal wave/flame motion both track
    g_cur = (nc_rgb4 @ np.float32([0.213, 0.715, 0.072])) * nc_a4
    g_hero = (nh_rgb4 @ np.float32([0.213, 0.715, 0.072])) * nh_a4
    flow = cv.calcOpticalFlowFarneback(g_cur, g_hero, None, 0.5, 4, 15, 5, 5, 1.2, 0)
    # Limit flow strictly to dynamic region and clamp magnitude to avoid wild stretch
    flow = np.clip(flow, -18.0, 18.0)
    flow_mask = cv.GaussianBlur(dyn_4x.astype(np.float32), (0, 0), 2.5)
    flow *= flow_mask[..., None]

    grid = np.indices((H4, W4), dtype=np.float32)[::-1].transpose(1, 2, 0)
    map_xy = grid + flow

    # Warp hero's extended RGB (so transparent boundary doesn't bleed black) and hero's alpha
    hero_rgb_ext = extend(hero_rgba[:, :, :3], hero_rgba[:, :, 3] >= 32).astype(
        np.float32
    )
    warped_hero_rgb = cv.remap(
        hero_rgb_ext, map_xy, None, cv.INTER_LINEAR, borderMode=cv.BORDER_REPLICATE
    )
    warped_hero_a = cv.remap(
        hero_rgba[:, :, 3].astype(np.float32) / 255.0,
        map_xy,
        None,
        cv.INTER_LINEAR,
        borderMode=cv.BORDER_CONSTANT,
        borderValue=0.0,
    )
    warped_nh_rgb4 = cv.remap(
        nh_rgb4, map_xy, None, cv.INTER_LINEAR, borderMode=cv.BORDER_REPLICATE
    )

    # Extract high-frequency crisp 4x HD texture detail from warped hero
    lf_hero = cv.GaussianBlur(warped_hero_rgb, (0, 0), 3.0)
    hf_detail = warped_hero_rgb - lf_hero

    # Material-aware synthesis: prevent wood/stone <-> water/foam cross-bleeding (e.g. 03AE pier)
    # and prevent additive dark-spot overshoot (e.g. 22A1 water trough).
    Y = np.float32([0.213, 0.715, 0.072])
    lum_nc = np.maximum(8.0, cv.GaussianBlur(nc_rgb4 @ Y, (0, 0), 1.4))
    lum_wnh = np.maximum(8.0, cv.GaussianBlur(warped_nh_rgb4 @ Y, (0, 0), 1.4))
    lum_ratio = np.clip(lum_nc / lum_wnh, 0.68, 1.55)[..., None]

    # Detect if this family has cool water/foam splashing against warm wood/stone inside dyn_4x
    h_rgb = hero_rgba[:, :, :3].astype(np.float32)
    h_vis = hero_rgba[:, :, 3] >= 48
    hero_cool = (
        h_vis
        & dyn_4x
        & (
            (h_rgb[:, :, 2] >= h_rgb[:, :, 0] + 6)
            | ((h_rgb.min(2) > 155) & (h_rgb[:, :, 2] >= h_rgb[:, :, 0] - 8))
        )
    )
    hero_warm = h_vis & (h_rgb[:, :, 0] > h_rgb[:, :, 2] + 10) & (h_rgb.min(2) < 135)
    has_water_wood_split = (
        water_wood_split and int(hero_cool.sum()) >= 80 and int(hero_warm.sum()) >= 200
    )

    if has_water_wood_split:
        # Separate pure HD water/foam texture and pure HD wood/bark texture before warping
        cool_ext = extend(hero_rgba[:, :, :3], hero_cool).astype(np.float32)
        warm_ext = extend(hero_rgba[:, :, :3], hero_warm).astype(np.float32)
        warped_cool = cv.remap(
            cool_ext, map_xy, None, cv.INTER_LINEAR, borderMode=cv.BORDER_REPLICATE
        )
        # Smooth water weight from native current frame (blue/cyan/bright white = water/foam; warm brown = wood)
        cur_cool = (
            (nc_rgb4[:, :, 2] >= nc_rgb4[:, :, 0] + 2) | (nc_rgb4.min(2) > 135)
        ).astype(np.float32)
        w_cool = cv.GaussianBlur(cur_cool, (0, 0), 1.2)[..., None]
        # Modulate pure HD water brightness gently to match native cur foam peaks without hue inversion
        cool_lum = np.maximum(12.0, cv.GaussianBlur(warped_cool @ Y, (0, 0), 2.0))[
            ..., None
        ]
        # Scale target brightness into hero's water brightness range
        p_h = float(np.percentile((h_rgb @ Y)[hero_cool], 75))
        p_n = (
            float(np.percentile((nc_rgb4 @ Y)[dyn_4x & (cur_cool > 0.5)], 75))
            if (dyn_4x & (cur_cool > 0.5)).any()
            else p_h
        )
        norm_nc_lum = (lum_nc * (p_h / max(12.0, p_n)))[..., None]
        water_rgb = np.clip(
            warped_cool * np.clip(norm_nc_lum / cool_lum, 0.72, 1.45), 0.0, 255.0
        )
        # Keep hero's crisp wood bark where current frame shows wood
        wood_rgb = np.where(hero_warm[..., None], h_rgb, warm_ext)
        synth_rgb = w_cool * water_rgb + (1.0 - w_cool) * wood_rgb
    else:
        # Multiplicative luminance modulation + gentle chroma shift (no negative dark-blotch overshoot!)
        mod_hero = np.clip(warped_hero_rgb * lum_ratio, 0.0, 255.0)
        # Subtle chroma shift when native flame hue shifts (e.g. yellow -> orange)
        chroma_nc = nc_rgb4 - (nc_rgb4 @ Y)[..., None]
        chroma_wnh = warped_nh_rgb4 - (warped_nh_rgb4 @ Y)[..., None]
        chroma_delta = cv.GaussianBlur(chroma_nc - chroma_wnh, (0, 0), 1.6)
        mod_hero = np.clip(mod_hero + 0.45 * chroma_delta, 0.0, 255.0)
        w_valid = np.clip(warped_hero_a / 0.5, 0.0, 1.0)[..., None]
        synth_rgb = w_valid * mod_hero + (1.0 - w_valid) * np.clip(
            nc_rgb4 + hf_detail * 0.65, 0.0, 255.0
        )

    # Dynamic alpha: combine smooth native cur coverage with warped hero anti-aliased edge
    # Inside native cur interior use max(nc_a4, warped_hero_a * mask), outside use smooth nc_a4
    # so newly appearing flame tips / splashes appear cleanly and disappearing ones vanish cleanly!
    # Check whether this pixel is part of a silhouette-changing dynamic region (alpha changed between frames)
    alpha_changed = np.abs(nc_a4 - nh_a4) > 0.08
    alpha_changed_blur = cv.GaussianBlur(alpha_changed.astype(np.float32), (0, 0), 2.0)
    w_a = np.clip(alpha_changed_blur * 2.5, 0.0, 1.0)
    # On pixels where alpha actually animates (flame tips, splash edge), follow smooth nc_a4;
    # on pixels where silhouette stayed constant (inner water / lantern glass), keep warped_hero_a!
    synth_a = w_a * nc_a4 + (1.0 - w_a) * np.maximum(warped_hero_a, nc_a4 * 0.9)
    # Clamp strictly to 0 outside a 3px halo of native cur visible pixels (prevent ghost trails)
    cur_halo = (
        cv.dilate(
            (nat_cur_1x[:, :, 3] > 0).repeat(4, 0).repeat(4, 1).astype(np.uint8),
            np.ones((7, 7), np.uint8),
        )
        > 0
    )
    synth_a = np.where(cur_halo | static_4x, synth_a, 0.0)

    out_rgba = np.dstack(
        [byte(np.clip(synth_rgb, 0, 255)), byte(np.clip(synth_a * 255.0, 0, 255))]
    )
    return out_rgba


def align_sibling_dynamic(
    sib_rgba, hero_rgba, nat_hero_1x, nat_cur_1x, dyn_4x, static_4x
):
    """Align existing sibling HD frame's dynamic region to hero's body while keeping real native flame motion."""
    H4, W4 = dyn_4x.shape
    # Label connected components of dyn_4x (e.g. 3 separate candle flames on a candelabra!)
    num_cc, labels = cv.connectedComponents(dyn_4x.astype(np.uint8))
    aligned_rgb = sib_rgba[:, :, :3].astype(np.float32).copy()
    aligned_a = sib_rgba[:, :, 3].astype(np.float32).copy()
    # Expand each component into empty air (~static_4x) so full HD flame tip is included
    k_air = cv.getStructuringElement(cv.MORPH_ELLIPSE, (11, 11))
    out_rgb = np.zeros_like(aligned_rgb)
    out_a = np.zeros_like(aligned_a)
    covered = np.zeros((H4, W4), dtype=bool)

    nh_a4 = (nat_hero_1x[:, :, 3] > 0).repeat(4, 0).repeat(4, 1)
    nc_a4 = (nat_cur_1x[:, :, 3] > 0).repeat(4, 0).repeat(4, 1)

    for cc in range(1, num_cc):
        comp = labels == cc
        region = (cv.dilate(comp.astype(np.uint8), k_air) > 0) & ~static_4x
        region |= comp
        # Measure native shift of this component (cur - hero)
        ys_nh, xs_nh = np.where(comp & nh_a4)
        ys_nc, xs_nc = np.where(comp & nc_a4)
        ys_hh, xs_hh = np.where(region & (hero_rgba[:, :, 3] >= 64))
        ys_sh, xs_sh = np.where(region & (sib_rgba[:, :, 3] >= 64))
        dx, dy = 0.0, 0.0
        if len(xs_nh) > 8 and len(xs_nc) > 8 and len(xs_hh) > 8 and len(xs_sh) > 8:
            # Expected flame motion from native MUL
            nat_dx = float(xs_nc.mean() - xs_nh.mean())
            nat_dy = float(ys_nc.mean() - ys_nh.mean())
            # Observed HD shift (includes body drift!)
            hd_dx = float(xs_sh.mean() - xs_hh.mean())
            hd_dy = float(ys_sh.mean() - ys_hh.mean())
            # Cancel ONLY the excess body drift (keep true native motion!)
            dx = float(np.clip(nat_dx - hd_dx, -12.0, 12.0))
            dy = float(np.clip(nat_dy - hd_dy, -12.0, 12.0))
        M = np.float32([[1, 0, dx], [0, 1, dy]])
        sib_ext = extend(sib_rgba[:, :, :3], sib_rgba[:, :, 3] >= 32).astype(np.float32)
        shifted_rgb = cv.warpAffine(
            sib_ext, M, (W4, H4), flags=cv.INTER_LINEAR, borderMode=cv.BORDER_REPLICATE
        )
        shifted_a = cv.warpAffine(
            sib_rgba[:, :, 3].astype(np.float32),
            M,
            (W4, H4),
            flags=cv.INTER_LINEAR,
            borderMode=cv.BORDER_CONSTANT,
            borderValue=0,
        )
        out_rgb[region] = shifted_rgb[region]
        out_a[region] = shifted_a[region]
        covered |= region

    return np.dstack(
        [byte(np.clip(out_rgb, 0, 255)), byte(np.clip(out_a, 0, 255))]
    ), covered


def process_family(fam, hd_statics, out_dir):
    """Stabilize all frames of one animated family and return metadata & verification metrics."""
    base_gid = fam["base"]
    fs = fam["frames"]
    # 1. Load & anchor-align all native MUL frames
    nat_raw = {}
    for g in fs:
        im, sha = uo_extract.original(BASE, f"{g:04X}")
        nat_raw[g] = (np.asarray(im), sha)

    anchors = {
        g: (arr.shape[1] // 2, arr.shape[0] - 22) for g, (arr, _) in nat_raw.items()
    }
    min_x = min(-ax for ax, _ in anchors.values())
    min_y = min(-ay for _, ay in anchors.values())
    max_x = max(nat_raw[g][0].shape[1] - anchors[g][0] for g in fs)
    max_y = max(nat_raw[g][0].shape[0] - anchors[g][1] for g in fs)
    W, H = max_x - min_x, max_y - min_y
    W4, H4 = W * 4, H * 4

    offsets = {}
    nat_aligned = {}
    for g in fs:
        arr = nat_raw[g][0]
        ox, oy = -anchors[g][0] - min_x, -anchors[g][1] - min_y
        offsets[g] = (ox, oy, arr.shape[1], arr.shape[0])
        canvas = np.zeros((H, W, 4), np.uint8)
        canvas[oy : oy + arr.shape[0], ox : ox + arr.shape[1]] = arr
        nat_aligned[g] = canvas

    stack = np.stack([nat_aligned[g] for g in fs], axis=0)
    any_vis_1x = (stack[:, :, :, 3] > 0).any(axis=0)
    same_all_1x = (stack == stack[0:1]).all(axis=(0, 3))
    static_1x = any_vis_1x & same_all_1x
    dyn_1x = any_vis_1x & ~same_all_1x

    static_4x = static_1x.repeat(4, 0).repeat(4, 1)
    dyn_4x = dyn_1x.repeat(4, 0).repeat(4, 1)

    # 2. Pick canonical hero HD frame (highest IoU against its own native 4x alpha, tie-break base_gid)
    hd_aligned = {}
    hero_gid = None
    best_score = -1.0
    for g in fs:
        if g not in hd_statics:
            continue
        chs = load_hd_5ch(hd_statics[g])
        ox, oy, w, h = offsets[g]
        if chs["albedo"].shape[:2] != (h * 4, w * 4):
            continue
        # Embed all 5 channels onto common 4x canvas
        emb = {
            "albedo": np.zeros((H4, W4, 4), np.uint8),
            "normal": np.full((H4, W4, 3), [128, 128, 255], np.uint8),
            "roughness": np.full((H4, W4), 255, np.uint8),
            "ao": np.full((H4, W4), 255, np.uint8),
            "faces": np.zeros((H4, W4), np.uint8),
        }
        for k, arr in chs.items():
            emb[k][oy * 4 : (oy + h) * 4, ox * 4 : (ox + w) * 4] = arr
        hd_aligned[g] = emb
        nat_a4 = (nat_aligned[g][:, :, 3] > 0).repeat(4, 0).repeat(4, 1)
        hd_a4 = emb["albedo"][:, :, 3] >= 64
        iou = float((nat_a4 & hd_a4).sum() / max(1, (nat_a4 | hd_a4).sum()))
        score = iou + (0.015 if g == base_gid else 0.0)
        if score > best_score:
            best_score = score
            hero_gid = g

    assert hero_gid is not None, f"No valid HD hero frame for {base_gid:04X}"
    hero = hd_aligned[hero_gid]
    hero_tile = hd_statics[hero_gid]

    # Build smooth dynamic blend mask w_dyn:
    # - Strictly 0.0 on static_4x (100% locked static body!)
    # - 1.0 inside dyn_4x (and into empty air ~static_4x around dyn_4x so flames/splashes aren't clipped!)
    # - Smooth 3 HD px feather at the exact interface where dyn_4x touches static_4x
    k_air = cv.getStructuringElement(cv.MORPH_ELLIPSE, (9, 9))
    dyn_air = (cv.dilate(dyn_4x.astype(np.uint8), k_air) > 0) & ~static_4x
    dyn_full = dyn_4x | dyn_air
    # Distance into dyn_full from static_4x so static_4x itself has w_dyn == 0.0 strictly
    dist_from_static = cv.distanceTransform(
        (~static_4x).astype(np.uint8), cv.DIST_L2, 5
    )
    w_dyn = np.where(dyn_full, np.clip(dist_from_static / 3.0, 0.0, 1.0), 0.0).astype(
        np.float32
    )
    # Hard guarantee: zero weight on static body!
    w_dyn[static_4x] = 0.0

    # Measure hero's base roughness and dominant face value on dynamic pixels for coherent lighting
    hero_dyn_vis = dyn_full & (hero["albedo"][:, :, 3] >= 64)
    base_rough = (
        float(np.median(hero["roughness"][hero_dyn_vis]))
        if hero_dyn_vis.any()
        else 190.0
    )
    dom_face = int(np.median(hero["faces"][hero_dyn_vis])) if hero_dyn_vis.any() else 85
    if dom_face not in (85, 170, 255):
        dom_face = 85

    fam_dir = ensure_art_dir(out_dir / f"{base_gid:04X}")
    fixed_frames = {}
    methods = {}

    for g in fs:
        if g == hero_gid:
            # Hero frame stays 100% untouched!
            fixed = {k: v.copy() for k, v in hero.items()}
            methods[g] = "hero"
        else:
            use_sibling = (g in hd_aligned) and (base_gid in SIBLING_FLAME_BASES)
            if use_sibling:
                dyn_rgba, covered = align_sibling_dynamic(
                    hd_aligned[g]["albedo"],
                    hero["albedo"],
                    nat_aligned[hero_gid],
                    nat_aligned[g],
                    dyn_4x,
                    static_4x,
                )
                # Ensure blend only applies where sibling covered
                w_local = w_dyn * covered.astype(np.float32)
                methods[g] = "aligned-sibling-hd"
            else:
                dyn_rgba = synthesize_dynamic_from_hero(
                    hero["albedo"],
                    nat_aligned[hero_gid],
                    nat_aligned[g],
                    dyn_4x,
                    static_4x,
                    water_wood_split=(base_gid in WATER_WOOD_SPLIT_BASES),
                )
                w_local = w_dyn
                methods[g] = "hero-flow-synth"

            # Premultiplied alpha blend for clean seam-free RGB + Alpha transition
            ha = hero["albedo"][:, :, 3:4].astype(np.float32) / 255.0
            da = dyn_rgba[:, :, 3:4].astype(np.float32) / 255.0
            h_pre = hero["albedo"][:, :, :3].astype(np.float32) * ha
            d_pre = dyn_rgba[:, :, :3].astype(np.float32) * da
            wl = w_local[..., None]
            out_a_f = (1.0 - wl) * ha + wl * da
            out_pre = (1.0 - wl) * h_pre + wl * d_pre
            out_rgb_f = np.where(
                out_a_f > 1e-4, out_pre / np.maximum(1e-4, out_a_f), 0.0
            )
            out_a = byte(np.clip(out_a_f[:, :, 0] * 255.0, 0, 255))
            out_rgb = byte(np.clip(out_rgb_f, 0, 255))
            # Extend valid RGB into transparent gutter to avoid bilinear dark halos
            if (out_a > 0).any():
                out_rgb = extend(out_rgb, out_a >= 16)
            out_albedo = np.dstack([out_rgb, out_a])
            # Strictly preserve hero's exact RGBA on every static body pixel
            out_albedo = np.where(static_4x[..., None], hero["albedo"], out_albedo)
            out_rgb = out_albedo[:, :, :3]
            out_a = out_albedo[:, :, 3]

            # Derive coherent surface maps on dynamic region, keep hero surface maps bit-for-bit on static body!
            d_norm, d_rough, d_ao, d_faces = compute_normal_ao_rough(
                out_rgb, out_a, base_rough=base_rough, face_val=dom_face
            )
            hard_dyn = (w_local > 0.25) & ~static_4x
            dyn_trans = (out_a == 0) & ~static_4x
            out_norm = np.where(hard_dyn[..., None], d_norm, hero["normal"])
            out_norm[dyn_trans] = [128, 128, 255]
            out_rough = np.where(hard_dyn, d_rough, hero["roughness"])
            out_rough[dyn_trans] = 255
            out_ao = np.where(hard_dyn, d_ao, hero["ao"])
            out_ao[dyn_trans] = 255
            out_faces = np.where(hard_dyn, d_faces, hero["faces"])
            # Enforce exact invariant: (faces > 0) == (alpha > 0) outside untouched hero static pixels
            out_faces = np.where(
                static_4x,
                hero["faces"],
                np.where(out_a > 0, np.where(out_faces > 0, out_faces, dom_face), 0),
            ).astype(np.uint8)

            fixed = {
                "albedo": out_albedo,
                "normal": out_norm,
                "roughness": out_rough,
                "ao": out_ao,
                "faces": out_faces,
            }

        # Verify bit-for-bit static body identity against hero!
        if static_4x.any():
            assert np.array_equal(
                fixed["albedo"][static_4x], hero["albedo"][static_4x]
            ), f"Static body mismatch on {g:04X}!"
            assert np.array_equal(fixed["normal"][static_4x], hero["normal"][static_4x])
            assert np.array_equal(
                fixed["roughness"][static_4x], hero["roughness"][static_4x]
            )
            assert np.array_equal(fixed["ao"][static_4x], hero["ao"][static_4x])
            assert np.array_equal(fixed["faces"][static_4x], hero["faces"][static_4x])

        fixed_frames[g] = fixed

        # Crop back to frame g's native logical canvas and save all 5 channels
        ox, oy, w, h = offsets[g]
        for ch, arr in fixed.items():
            crop = arr[oy * 4 : (oy + h) * 4, ox * 4 : (ox + w) * 4]
            Image.fromarray(crop).save(fam_dir / f"{g:04X}-{ch}.png")

    # Build before/after visual verification strip for this family!
    # Top row: Native 0..N-1 | Bottom-mid: Before HD | Bottom: After Fixed HD
    n = len(fs)
    pad = 6
    strip_w = max(480, n * (W4 + pad) + pad)
    strip_h = 3 * (H4 + 24) + pad
    sheet = Image.new("RGB", (strip_w, strip_h), "#141b24")
    dr = ImageDraw.Draw(sheet)
    rows_spec = [
        (
            "Native 4x (MUL)",
            [
                Image.fromarray(nat_aligned[g]).resize(
                    (W4, H4), Image.Resampling.NEAREST
                )
                for g in fs
            ],
        ),
        (
            "Before (Current SkaraHD, red=missing)",
            [
                Image.fromarray(hd_aligned[g]["albedo"])
                if g in hd_aligned
                else _missing_tile(nat_aligned[g], W4, H4)
                for g in fs
            ],
        ),
        (
            f"After (Fixed, hero={hero_gid:04X}, staticBodyDiff=0.00)",
            [Image.fromarray(fixed_frames[g]["albedo"]) for g in fs],
        ),
    ]
    for r_idx, (label, ims) in enumerate(rows_spec):
        y0 = r_idx * (H4 + 24)
        dr.text((8, y0 + 4), f"{base_gid:04X} ({fam['name']}) | {label}", fill="white")
        for c_idx, im in enumerate(ims):
            x0 = pad + c_idx * (W4 + pad)
            sheet.paste(im, (x0, y0 + 22), im)
    sheet.save(fam_dir / "before-after.png")

    # Also build an animated GIF comparing Before (left) vs After (right) side-by-side!
    gif_frames = []
    for g in fs:
        fr = Image.new("RGB", (W4 * 2 + 18, H4 + 26), "#141b24")
        gdr = ImageDraw.Draw(fr)
        gdr.text((6, 4), f"{base_gid:04X} BEFORE", fill="#ff8080")
        gdr.text((W4 + 12, 4), f"{base_gid:04X} AFTER", fill="#80ff90")
        bef = (
            Image.fromarray(hd_aligned[g]["albedo"])
            if g in hd_aligned
            else _missing_tile(nat_aligned[g], W4, H4)
        )
        aft = Image.fromarray(fixed_frames[g]["albedo"])
        fr.paste(bef, (6, 22), bef)
        fr.paste(aft, (W4 + 12, 22), aft)
        gif_frames.append(fr)
    gif_frames[0].save(
        fam_dir / "compare.gif",
        save_all=True,
        append_images=gif_frames[1:],
        duration=max(120, fam["interval"] * 90),
        loop=0,
    )

    return {
        "base": f"{base_gid:04X}",
        "name": fam["name"],
        "is_light": fam["is_light"],
        "hero": f"{hero_gid:04X}",
        "material": hero_tile.get("material", "detail"),
        "faceNormals": hero_tile.get("faceNormals", [[0, 0, 1]]),
        "frames": [f"{g:04X}" for g in fs],
        "missing_before": [f"{g:04X}" for g in fam["missing_frames"]],
        "methods": {f"{g:04X}": m for g, m in methods.items()},
        "static_pct": round(100.0 * static_1x.sum() / max(1, any_vis_1x.sum()), 1),
        "static_body_diff_after": 0.0,
        "sizes": {f"{g:04X}": [offsets[g][2], offsets[g][3]] for g in fs},
    }


def _missing_tile(nat_arr, W4, H4):
    im = Image.fromarray(nat_arr).resize((W4, H4), Image.Resampling.NEAREST).copy()
    dr = ImageDraw.Draw(im)
    dr.rectangle((2, 2, W4 - 3, H4 - 3), outline=(255, 50, 50, 255), width=3)
    return im


def install_all(records):
    """Install all stabilized existing frames and register all filled missing sibling frames."""
    in_m1, in_m2, _ = load_skara_manifests()
    meta_fn = load_tiledata_meta()
    packs = hd._runtime_packs()
    roles = {
        "albedo": ("albedo", "RGBA"),
        "normal": ("normal", "RGB"),
        "roughness": ("roughness", "L"),
        "ao": ("occlusion", "L"),
        "faces": ("faces", "L"),
    }

    updated_existing = 0
    registered_new = []
    backup_dir = ensure_art_dir(OUT / "backup-before")

    for rec in records:
        fam_dir = OUT / rec["base"]
        mat = rec["material"]
        face_normals = rec["faceNormals"]
        for code in rec["frames"]:
            gid = int(code, 16)
            w, h = rec["sizes"][code]
            dims = (w * 4, h * 4)
            paths = {}
            hashes = {}
            for ch, (role, mode) in roles.items():
                p = fam_dir / f"{code}-{ch}.png"
                assert p.is_file(), f"Missing {p}"
                with Image.open(p) as im:
                    assert (im.format, im.mode, im.size) == ("PNG", mode, dims), (
                        f"Invalid {p}: {(im.format, im.mode, im.size)} != {('PNG', mode, dims)}"
                    )
                raw = p.read_bytes()
                paths[f"{code}-{ch}.png"] = p
                hashes[ch] = hashlib.sha256(raw).hexdigest()

            if gid in in_m1 or gid in in_m2:
                # Back up existing project pack PNGs once before overwriting
                for ch, (role, _) in roles.items():
                    target_name = f"{code}-{ch}.png"
                    bk = backup_dir / target_name
                    orig = SKARA / target_name
                    if orig.is_file() and not bk.exists():
                        bk.write_bytes(orig.read_bytes())
                # Existing registered static: update 5 channels in all 3 runtime packs + source dir
                for ch, (role, _) in roles.items():
                    p = paths[f"{code}-{ch}.png"]
                    raw = p.read_bytes()
                    target_name = f"{code}-{ch}.png"
                    for pack in packs.values():
                        (pack / target_name).write_bytes(raw)
                    src_name = f"{code}.png" if role == "albedo" else target_name
                    (hd.SOURCE_DIR / src_name).write_bytes(raw)
                updated_existing += 1
            else:
                # Missing sibling frame: register cleanly via hd_static_queue.register_published
                _, tile_name = meta_fn(gid)
                tile_name = tile_name or rec["name"] or code
                item = {
                    "kind": "static",
                    "graphic": gid,
                    "hex": code,
                    "name": tile_name,
                    "material": mat,
                    "width": w,
                    "height": h,
                    "scale": 4,
                    "anchor": [22 - w // 2, 44 - h],
                    "faceNormals": face_normals,
                    "channels": {ch: {"sha256": hashes[ch]} for ch in roles},
                    "worldStatic": True,
                }
                msg = hd.register_published(item, paths)
                print("  REG:", msg, flush=True)
                registered_new.append((gid, code, mat))

    # Post-install strict SHA-256 verification across all 3 runtime packs + static body zero-drift check
    for rec in records:
        fam_dir = OUT / rec["base"]
        for code in rec["frames"]:
            for ch in roles:
                name = f"{code}-{ch}.png"
                want = hashlib.sha256((fam_dir / name).read_bytes()).hexdigest()
                for pack_name, pack in packs.items():
                    got = hashlib.sha256((pack / name).read_bytes()).hexdigest()
                    assert got == want, f"Pack {pack_name} mismatch on {name}"

    print(
        f"INSTALLED & VERIFIED: {updated_existing} existing frames stabilized, "
        f"{len(registered_new)} missing sibling frames newly registered across {len(packs)} packs."
    )
    return registered_new


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--bases", nargs="*", help="Hex base IDs to process (default: all targets)"
    )
    parser.add_argument(
        "--sheet",
        default="preview-sheet.png",
        help="Combined comparison sheet filename",
    )
    parser.add_argument(
        "--install",
        action="store_true",
        help="Install stabilized frames & register missing siblings",
    )
    args = parser.parse_args()

    _, _, hd_statics = load_skara_manifests()
    fams = collect_target_families()
    if args.bases:
        want = {int(b, 16) for b in args.bases}
        fams = [f for f in fams if f["base"] in want]

    records = []
    strips = []
    for fam in fams:
        rec = process_family(fam, hd_statics, OUT)
        records.append(rec)
        strips.append(Image.open(OUT / rec["base"] / "before-after.png"))
        print(
            f"FIXED {rec['base']} ({rec['name']:18s}) hero={rec['hero']} "
            f"frames={len(rec['frames'])} filled={len(rec['missing_before'])} "
            f"static={rec['static_pct']}% bodyDiffAfter=0.00",
            flush=True,
        )

    if strips and len(strips) <= 12:
        W_all = max(im.width for im in strips)
        H_all = sum(im.height + 10 for im in strips)
        combo = Image.new("RGB", (W_all, H_all), "#0c1017")
        y = 0
        for im in strips:
            combo.paste(im, (0, y))
            y += im.height + 10
        combo.save(OUT / args.sheet)
        print("Saved combined preview:", OUT / args.sheet)

    (OUT / "records.json").write_text(json.dumps(records, ensure_ascii=False, indent=2))
    print(
        f"Processed {len(records)} families ({sum(len(r['frames']) for r in records)} frames total)."
    )
    if args.install:
        install_all(records)


if __name__ == "__main__":
    main()
