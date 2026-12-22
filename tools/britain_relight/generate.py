"""Britain concept de-light pilot. No access to historical renders, style packs or queues."""

import argparse
import hashlib
import io
import json
import math
import os
import sys
import time
from pathlib import Path

import cv2 as cv
import numpy as np
import requests
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from art_storage import ART, ensure_art_dir
from uo_extract import original

ROOT = ART.parent
OUT = ART / "item/britain-city-production/placement/relight-clean"
URL = os.getenv("UO_COMFY_URL", "http://forrrest-pc-26:8188")
REF = Path(
    os.environ.get(
        "BRITAIN_CONCEPT",
        str(
            Path.home()
            / ".gemini/antigravity/brain/f05a4d85-37a6-4df2-85b5-9e9df95ad6b2"
        ),
    )
)
units = {
    "barrel": (
        [("0E77", 3033, 997, 1)],
        (1175, 574, 1244, 659),
        "an open round oak barrel with two worn dark iron hoops, upright thin staves, dark opening, no lid",
    ),
    "cart": (
        [("3A97", 2993, 1022, 6)],
        (241, 378, 302, 437),
        "small single wheel medieval wooden handcart with open spoked wheel, long parallel handles, faded sage green cloth on the side",
    ),
    "fence": (
        [
            ("0865", 2988, 1022, 0),
            ("0863", 2989, 1022, 0),
            ("0862", 2990, 1022, 0),
            ("0865", 2990, 1021, 0),
            ("0863", 2990, 1017, 0),
            ("0864", 2990, 1018, 0),
        ],
        (264, 269, 312, 350),
        "two separate sections of rustic wooden rail fence, chestnut timber posts with rails, retain all openings",
    ),
    "roof": (
        [
            ("0597", x, y, 25 + 3 * (x - 3005))
            for x in range(3005, 3008)
            for y in range(1014, 1019)
        ],
        (630, 386, 748, 508),
        "repeating rows of overlapping hand-cut blue grey slate roof shingles, tight weathered seams, chipped edges, preserve slope",
    ),
    "stone": (
        [("0064", 3004, y, -2) for y in range(1014, 1019)],
        (475, 515, 530, 581),
        "low foundation wall made of staggered courses of warm grey rough cut stone masonry, thin recessed mortar joints",
    ),
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2))


def blur(a, s):
    return cv.GaussianBlur(a, (0, 0), s)


def de_light(im, s):
    # Divide out the slowly varying irradiance, preserve pigment and fine texture.
    a = np.array(im, dtype=np.float32) / 255
    l = np.maximum(0.035, a @ np.float32([0.213, 0.715, 0.072]))
    field = blur(np.log(l), s)
    flat = a * np.exp((np.median(field) - field) * 0.87)[..., None]
    return Image.fromarray(np.clip(flat * 255, 0, 255).astype("uint8"))


def prepare(name, native_color=False):
    d = ensure_art_dir(OUT / name)
    inv = json.loads((ART / "item/britain-hd-inventory/inventory.json").read_bytes())
    base = Path(inv["inputs"]["baseMulRoot"])
    rows = {
        r["graphic"]: r
        for r in inv["scans"]["base"]["city"]["rows"]
        if r["kind"] == "static"
    }
    unit, box, desc = units[name]
    items = []
    for c, x, y, z in sorted(unit, key=lambda v: sum(v[1:3])):
        im, hsh = original(base, c)
        loc = next(p for p in rows[c]["placements"] if p[:3] == [x, y, z])
        im.save(OUT / (c + ".png"))
        items.append(
            {
                "id": c,
                "origin": [
                    22 * (x - y) - im.width // 2,
                    22 * (x + y) - 4 * z - im.height + 22,
                ],
                "size": im.size,
                "xyzHue": loc[:4],
                "mulSHA": hsh,
            }
        )
    left, top = (min(item["origin"][i] for item in items) for i in (0, 1))
    for q in items:
        q["offset"] = [q["origin"][0] - left, q["origin"][1] - top]
    dim = tuple(max(q["offset"][i] + q["size"][i] for q in items) for i in (0, 1))
    plate = Image.new("RGBA", dim)
    for q in items:
        plate.alpha_composite(Image.open(OUT / (q["id"] + ".png")), tuple(q["offset"]))
    plate.save(d / "native.png")
    ref = REF / "03_day_close_clear.jpg"
    crop = Image.open(ref).convert("RGB").crop(box)
    crop.save(d / "region.png")
    flat = de_light(crop, 7)
    if native_color:
        flat = flat.convert("L").convert("RGB")
    flat.save(d / "reflectance.png")
    # Model input carries group structure and material placement. No other sprites.
    x0, y0, x1, y1 = plate.getbbox()
    scale = min(12, max(4, 840 // max(x1 - x0, y1 - y0)))
    w, h = [math.ceil((v * scale + 72) / 16) * 16 for v in (x1 - x0, y1 - y0)]
    guide = Image.new("RGB", (w, h), (218, 28, 190))
    ink = plate.crop((x0, y0, x1, y1))
    rgb = np.array(ink.convert("RGB"), np.float32)
    alpha = np.array(ink.getchannel("A")) / 255.0
    grey = rgb.mean(2)
    field = blur(grey * alpha, 6) / np.maximum(0.01, blur(alpha, 6))
    rgb = np.clip(
        rgb
        * (
            np.clip((np.median(field[alpha > 0]) + 16) / (field + 16), 0.65, 1.6)
            ** 0.75
        )[..., None],
        0,
        255,
    )
    src = Image.fromarray(rgb.astype("uint8"))
    if native_color:
        src = ink.convert("RGB")
    src.putalpha(ink.getchannel("A"))
    src = src.resize((ink.width * scale, ink.height * scale), Image.Resampling.LANCZOS)
    guide.paste(src, (32, 32), src.getchannel("A"))
    guide.save(d / "guide.png")
    info = {
        "name": name,
        "items": items,
        "dim": dim,
        "scale": scale,
        "rect": [x0, y0, x1, y1],
        "ref": ref.name,
        "box": box,
        "refSHA": sha(ref.read_bytes()),
        "description": desc,
    }
    write(d / "layout.json", info)
    return d, info


def verify_inputs(d, variant):
    """Verify the two uploaded images against the original ComfyUI request."""
    workflow = json.loads((d / variant / "workflow.json").read_bytes())
    ref = Image.open(d / "reflectance.png")
    pigment = ref.resize(
        tuple(round(n * 256 / max(ref.size) / 16) * 16 for n in ref.size),
        Image.Resampling.LANCZOS,
    )
    for node, im in [("6", Image.open(d / "guide.png")), ("7", pigment)]:
        b = io.BytesIO()
        im.save(b, "PNG")
        if sha(b.getvalue())[:24] not in workflow[node]["inputs"]["image"]:
            raise ValueError(f"Input mismatch in {d.name}/{variant} node {node}")


def run(name, variant, direction=None, *, native_color=False):
    if name not in units:
        raise ValueError(name)
    d = OUT / name
    out = d / variant
    if (out / "master.png").exists() or (out / "prompt.json").exists():
        info = json.loads((d / "layout.json").read_bytes())
        if (
            info["refSHA"] != sha((REF / info["ref"]).read_bytes())
            or list(units[name][1]) != info["box"]
            or units[name][2] != info["description"]
        ):
            raise ValueError("Reference changed. Use a new batch folder.")
        verify_inputs(d, variant)
        if (out / "master.png").exists():
            print(name, variant, "already generated in this pilot")
            return
    else:
        d, info = prepare(name, native_color)
        out = ensure_art_dir(d / variant)
    g = {}

    def node(k, typ, **kw):
        g[k] = {"class_type": typ, "inputs": kw}
        return [k, 0]

    def upload(k, img):
        b = io.BytesIO()
        img.save(b, "PNG")
        data = b.getvalue()
        path = "clean49_" + sha(data)[:24] + ".png"
        r = requests.post(
            URL + "/upload/image",
            files={"image": (path, data, "image/png")},
            timeout=40,
        )
        r.raise_for_status()
        return node(k, "LoadImage", image=r.json()["name"])

    def latent(k, img):
        return node(k + "1", "VAEEncode", pixels=upload(k, img), vae=vae)

    if not (out / "prompt.json").exists():
        model = node(
            "1",
            "UNETLoader",
            unet_name="flux-2-klein-4b.safetensors",
            weight_dtype="default",
        )
        clip = node(
            "2",
            "CLIPLoader",
            clip_name="qwen_3_4b_fp8_mixed.safetensors",
            type="flux2",
            device="default",
        )
        vae = node("3", "VAELoader", vae_name="flux2-vae.safetensors")
        prompt = (
            "Repaint the blurry pixel art of image 1 as a sharp, finely detailed realistic hand painted 4K game asset. Remove blockiness and pixel stairs. Preserve its exact silhouette, geometry, scale, counts, internal openings and position on an absolutely uniform solid chroma key magenta (#da1cbe) background matching image 1, including all openings. No rim light, no white keyline, no reflected magenta on the object. Image 2 is a pigment and material reference only. Repaint as a richly detailed medieval isometric game sprite of "
            + (direction or info["description"])
            + ". Hand painted subtle tactile detail, tiny irregular surface wear. Unlit diffuse albedo, neutral flat illumination, no directional shading, no cast shadow, no glossy highlights, no ink outlines, no ground, no other objects."
        )
        if native_color:
            prompt = prompt.replace(
                "Image 2 is a pigment and material reference only.",
                "STRICT COLOR LOCK. Image 1 is the sole color authority. Preserve every local hue, brightness, saturation and neutral area exactly at its original position. No recoloring, warming, toning, bleaching, color grading, or contrast shifts. Image 2 is monochrome microtexture only.",
            ).replace(
                "Unlit diffuse",
                "Preserve the exact original colors of image 1. Unlit diffuse",
            )
        cond = node("4", "CLIPTextEncode", clip=clip, text=prompt)
        neg = node("5", "ConditioningZeroOut", conditioning=cond)
        guide = Image.open(d / "guide.png")
        target = latent("6", guide)
        ref = Image.open(d / "reflectance.png")
        mat = latent(
            "7",
            ref.resize(
                tuple(round(n * 256 / max(ref.size) / 16) * 16 for n in ref.size),
                Image.Resampling.LANCZOS,
            ),
        )
        cond = node("8", "ReferenceLatent", conditioning=cond, latent=target)
        cond = node("9", "ReferenceLatent", conditioning=cond, latent=mat)
        sampler = node("10", "KSamplerSelect", sampler_name="euler")
        steps = {"a": 6, "b": 4, "c": 5, "d": 5}[variant]
        sig = node(
            "11", "Flux2Scheduler", steps=steps, width=guide.width, height=guide.height
        )
        node("12", "SplitSigmas", sigmas=sig, step=steps - 4)
        sample = node(
            "13",
            "SamplerCustom",
            model=model,
            noise_seed=int(
                sha(
                    (
                        ("native51/" if native_color else "clean49/") + name + variant
                    ).encode()
                )[:10],
                16,
            ),
            add_noise=True,
            cfg=1.0,
            positive=cond,
            negative=neg,
            sampler=sampler,
            sigmas=sig if steps == 4 else ["12", 1],
            latent_image=target,
        )
        decoded = node("14", "VAEDecode", samples=sample, vae=vae)
        node("15", "PreviewImage", images=decoded)
        write(out / "workflow.json", g)
        res = requests.post(URL + "/prompt", json={"prompt": g}, timeout=50)
        if not res.ok:
            raise ValueError(res.text[:1200])
        write(out / "prompt.json", res.json())
    pid = json.loads((out / "prompt.json").read_bytes())["prompt_id"]
    print(name, pid, flush=True)
    for _ in range(480):
        job = requests.get(URL + "/history/" + pid, timeout=30).json().get(pid)
        if job:
            write(out / "receipt.json", job)
            if "15" not in job["outputs"]:
                raise RuntimeError(str(job["status"])[-520:])
            r = requests.get(
                URL + "/view", params=job["outputs"]["15"]["images"][0], timeout=45
            )
            r.raise_for_status()
            im = Image.open(io.BytesIO(r.content))
            im.save(out / "master.png")
            print("done", name, im.size, flush=True)
            return
        time.sleep(2)
    raise TimeoutError(pid)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("names", nargs="*")
    a.add_argument("--variant", choices=["a", "b", "c"], default="b")
    args = a.parse_args()
    for name in args.names or units:
        run(name, args.variant)
