"""De-light, project and cut the five independent PC26 master plates. No production installs."""

import argparse
import json
import shutil

import cv2 as cv
import numpy as np
from edges import inspect_edge
from generate import OUT, ROOT, blur, ensure_art_dir, sha, units, verify_inputs, write
from PIL import Image


def byte(x):
    return np.clip(x + 0.5, 0, 255).astype("uint8")


def extend(colors, valid):
    """Return nearest uncontaminated pigment without changing silhouette coverage."""
    if not valid.any():
        raise ValueError("No safe pigment samples")
    _, labels = cv.distanceTransformWithLabels(
        (~valid).astype(np.uint8), cv.DIST_L2, 5, labelType=cv.DIST_LABEL_PIXEL
    )
    return colors[valid][labels - 1]


def separate(im):
    # Specific to the eight wood/stone IDs. Magenta isn't an authored pigment.
    # The generator shifts the key, so measure it on the actual background.
    border = np.concatenate(
        [
            im[:6].reshape(-1, 3),
            im[-6:].reshape(-1, 3),
            im[:, :6].reshape(-1, 3),
            im[:, -6:].reshape(-1, 3),
        ]
    )
    bg = np.median(border, axis=0)
    key = np.minimum(im[:, :, 0], im[:, :, 2]) - im[:, :, 1]
    contrast = min(bg[0], bg[2]) - bg[1]
    if contrast < 100 or (key > contrast * 0.8).mean() < 0.08:
        raise ValueError("Insufficient chroma key separation. Reject the plate.")
    obj = key < contrast * 0.45
    # Do not use the mixed border itself for either RGB or surface maps.
    core = cv.erode(
        (key < contrast * 0.12).astype(np.uint8), np.ones((5, 5), np.uint8)
    ).astype(bool)
    core &= key < 9
    rgb = extend(im, core)
    axis = rgb - bg
    projection = ((im - bg) * axis).sum(2) / np.maximum(1, (axis * axis).sum(2))
    coverage = np.clip((projection - 0.08) / 0.84, 0.0, 1.0)
    coverage[key > contrast * 0.82] = 0
    coverage[core] = 1
    coverage[key < contrast * 0.08] = 1
    return rgb, coverage, cv.boundingRect(obj.astype(np.uint8))


def plate(d, layout, *, variant="b", align=False, take_coverage=False, source_dir=None):
    im = np.array(
        Image.open((source_dir or d) / variant / "master.png").convert("RGB"),
        dtype=np.float32,
    )
    source, coverage, (x, y, w, h) = separate(im)
    Image.fromarray(byte(coverage * 255)).save(d / "source-alpha.png")
    x0, y0, x1, y1 = layout["rect"]
    W, H = layout["dim"]
    size = ((x1 - x0) * 4, (y1 - y0) * 4)
    if min(w, h) < min(size) * 0.85:
        raise ValueError("Insufficient source resolution")
    # Resize premultiplied pigment and coverage together. The exported albedo
    # is straight RGBA, so the client's atlas packer premultiplies exactly once.
    rgba = np.dstack([source * coverage[..., None], coverage])
    work = np.zeros((H * 4, W * 4, 4), np.float32)
    work[y0 * 4 : y1 * 4, x0 * 4 : x1 * 4] = cv.resize(
        rgba[y : y + h, x : x + w], size, interpolation=cv.INTER_AREA
    )
    target = np.array(
        Image.open(d / "native.png")
        .getchannel("A")
        .resize((W * 4, H * 4), Image.Resampling.BICUBIC)
    )
    if d.name == "fence" or align:
        mask = byte(work[:, :, 3] * 255)
        flow = cv.calcOpticalFlowFarneback(
            blur(target, 3), blur(mask, 3), None, 0.5, 5, 39, 7, 7, 1.5, 0
        )
        grid = np.indices(target.shape, dtype=np.float32)[::-1].transpose(1, 2, 0)
        work = cv.remap(
            work, grid + np.clip(blur(flow, 3), -32, 32), None, cv.INTER_LINEAR
        )
    alpha = work[:, :, 3]
    rgb = extend(work[:, :, :3] / np.maximum(1e-6, alpha[..., None]), alpha > 0.6)
    if d.name in ("cart", "barrel") or take_coverage:
        target = byte(alpha * 255)
        Image.fromarray(target).save(d / "coverage.png")
    lum = rgb @ np.float32([0.2126, 0.7152, 0.0722])
    weight = alpha * (target.astype(np.float32) / 255)
    field = blur(np.log(lum + 12) * weight, 34) / np.maximum(0.01, blur(weight, 34))
    if not np.any(weight > 0.55):
        raise ValueError("Foreground does not overlap original projection")
    base = np.median(field[weight > 0.5])
    gain = np.exp(np.clip(0.75 * (base - field), -0.55, 0.55))
    if d.name == "cart":
        cloth = (rgb[:, :, 1] > rgb[:, :, 0]) & (rgb[:, :, 1] > rgb[:, :, 2])
        rgb[cloth] *= [0.84, 1.0, 0.83]
    if d.name == "barrel":
        rgb *= np.float32([1.12, 1.06, 1.01])
    img = byte(rgb * gain[..., None])
    img = extend(img, weight > 0.55)
    master = Image.fromarray(img)
    master.putalpha(Image.fromarray(target))
    master.save(d / "unlit-4x.png")
    return img


def maps(name, rgb, alpha):
    h, w = alpha.shape
    y, x = np.indices((h, w), dtype=np.float32)
    rgb = extend(rgb, alpha >= 128)
    s = rgb.astype(np.float32)
    l = s @ np.float32([0.213, 0.715, 0.072])
    # Tangent relief, not world-space illumination. Face normals supply coarse slopes.
    micro = blur(l, 1.25) - blur(l, 8)
    ry, rx = np.gradient(micro * 0.032)
    norm = np.stack([-rx, ry, np.ones_like(l)], 2)
    norm = byte((1 + norm / np.linalg.norm(norm, axis=2, keepdims=True)) * 127.5)
    norm[alpha == 0] = [128, 128, 255]
    face = np.ones_like(alpha)
    basis = [[0.65, 0.65, 0.39]]
    rough = np.full_like(l, 190)
    if name == "roof":
        basis = [[-0.3, 0, 0.954]]
        rough[:] = 173
    elif name == "stone":
        basis = [[0.96, 0, 0.28], [0, 0, 1]]
        top = (alpha > 0).argmax(0)
        face[y < top + 44] = 2
        rough[:] = 214
    elif name == "barrel":
        basis = [[0.98, 0.08, 0.18], [0.08, 0.98, 0.18], [0, 0, 1]]
        face[x < w / 2] = 2
        face[((x / w - 0.5) / 0.45) ** 2 + ((y / h - 0.205) / 0.19) ** 2 < 1] = 3
        rough[(s.max(2) - s.min(2) < 17) & (l < 98)] = 99
    elif name == "cart":
        basis = [[0.94, 0, 0.34], [0, 0, 1]]
        face[(y / h < 0.52) & (s[:, :, 1] > s[:, :, 0])] = 2
    face[alpha == 0] = 0
    rough = byte(rough + micro * 0.24)
    rough[alpha == 0] = 255
    ao = byte(252 + np.minimum(0, micro) * 0.97)
    ao[alpha == 0] = 255
    return {
        "albedo": np.dstack([rgb, alpha]),
        "normal": norm,
        "roughness": rough,
        "faces": face * 85,
        "ao": ao,
    }, basis


def load(p):
    return json.loads(p.read_bytes())


def build():
    dst = ensure_art_dir(OUT / "candidate")
    records = []
    tiles = []
    for name in units:
        d = OUT / name
        layout = load(d / "layout.json")
        verify_inputs(d, "b")
        img = plate(d, layout)
        result = Image.new("RGBA", tuple(i * 4 for i in layout["dim"]))
        items = layout["items"]
        for code in dict.fromkeys(i["id"] for i in items):
            allq = [i for i in items if i["id"] == code]
            q = allq[len(allq) // 2]
            w, h = q["size"]
            u, v = [i * 4 for i in q["offset"]]
            rgb = img[v : v + h * 4, u : u + w * 4]
            a = Image.open(OUT / (code + ".png")).getchannel("A")
            alpha = np.array(
                a.resize(
                    (w * 4, h * 4),
                    Image.Resampling.NEAREST
                    if name in ("roof", "stone", "fence")
                    else Image.Resampling.BICUBIC,
                )
            )
            if name in ("barrel", "cart"):
                alpha = np.array(Image.open(d / "coverage.png"))
            channels, basis = maps(name, rgb, alpha)
            checks = inspect_edge(channels["albedo"])
            if checks["isolated"] or checks["magenta"]:
                raise ValueError(f"{code} requires matte review: {checks}")
            tile = {
                "graphic": int(code, 16),
                "kind": "static",
                "scale": 4,
                "width": w,
                "height": h,
                "anchor": [22 - w // 2, 44 - h],
                "material": "stone" if name in ("stone", "roof") else "wood",
                "faceNormals": basis,
            }
            hashes = {}
            for k, array in channels.items():
                file = dst / f"{code}-{k}.png"
                Image.fromarray(array).save(file)
                assert Image.open(file).size == (w * 4, h * 4)
                hashes[file.name] = sha(file.read_bytes())
                tile["occlusion" if k == "ao" else k] = file.name
            tiles.append(tile)
            records.append(
                {
                    "id": code,
                    "group": name,
                    "sample": q,
                    "edgeChecks": checks,
                    "placements": [p["xyzHue"] for p in allq],
                    "sha256": hashes,
                    "pc26": load(d / "b/prompt.json")["prompt_id"],
                    "masterSHA": sha((d / "b/master.png").read_bytes()),
                    "reference": layout["ref"],
                    "refSHA": layout["refSHA"],
                    "crop": layout["box"],
                    "reflectanceSHA": sha((d / "reflectance.png").read_bytes()),
                }
            )
        for q in items:
            result.alpha_composite(
                Image.open(dst / (q["id"] + "-albedo.png")),
                tuple(i * 4 for i in q["offset"]),
            )
        result.save(d / "reassembled.png")
        if name in ("roof", "stone", "fence"):
            assert np.array_equal(
                np.array(result.getchannel("A")),
                np.array(
                    Image.open(d / "native.png")
                    .getchannel("A")
                    .resize(result.size, Image.Resampling.NEAREST)
                ),
            )
    assert {r["id"] for r in records} == set(
        (ROOT / "tools/britain_relight/pilot.txt").read_text().split()
    )
    write(dst / "world-statics.json", {"version": 1, "tiles": tiles})
    write(
        dst / "manifest.json",
        {
            "version": 1,
            "map": 0,
            "period": 4,
            "bounds": [6888, 180, 6959, 259],
            "materials": {},
            "tiles": [],
        },
    )
    write(
        OUT / "record.json",
        {
            "workflow": "原画去光重建",
            "status": "pending-user-QA",
            "variant": "clean49-b",
            "assetsSHA": sha(
                json.dumps([r["sha256"] for r in records], sort_keys=True).encode()
            ),
            "manifestSHA": sha((dst / "world-statics.json").read_bytes()),
            "items": records,
        },
    )
    return dst


def install(dst):
    root = ROOT / "bin/relight-qa/p48art-bin/Data/WorldMaterials/SkaraHD"
    assert root.resolve() == root and (root.parents[2] / "TazUO.dll").is_file()
    for p in sorted(dst.iterdir()):
        if p.suffix not in (".json", ".png"):
            continue
        dest = root / p.name
        assert not dest.is_symlink()
        shutil.copyfile(p, dest)
        assert p.read_bytes() == dest.read_bytes()
    print("Installed isolated QA:", root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--install-qa", action="store_true")
    if parser.parse_args().install_qa:
        install(build())
    else:
        build()
