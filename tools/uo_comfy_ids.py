"""Britain other statics: list, or pass a text file of hex Graphics to run ComfyUI."""

import argparse
import base64
import hashlib
import html
import io
import json
import math
import re
import shutil
import struct
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import requests
import uo_detail_check as detail
from PIL import Image
from uo_extract import original

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/item-catalog"))


OUT = ROOT / "art/item/britain-other-statics-hd/comfy-ids"
ENGINE = Path("/Volumes/forrrest-pc-15/UO_ID_Workflow/engine")
URL = "http://forrrest-pc-26:8188"


def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def write(p, data):
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(
        json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    )
    tmp.replace(p)


def inventory():
    from hd_static_queue import load_manifest_statics

    data = read(ROOT / "art/item/britain-hd-inventory/inventory.json")
    rows = {
        r["graphic"]: r
        for r in data["scans"]["base"]["city"]["rows"]
        if r["kind"] == "static" and r["category"] == "其他静态" and not r["excluded"]
    }
    registry = read(ROOT / "docs/hd-static-registry.json")["items"]
    registered = {r["hex"] for r in registry if r["inManifest"]}
    runtime = {f"{r['graphic']:04X}" for r in load_manifest_statics()}
    review = {r["hex"] for r in read(ROOT / "docs/hd-static-review.json")["items"]}
    missing = sorted(rows.keys() - registered)
    audit = {
        "scope": "Sosaria/base/city/其他静态",
        "total": len(rows),
        "registered": len(rows.keys() & registered),
        "pending": len(missing),
        "registryWithoutRuntime": sorted((rows.keys() & registered) - runtime),
        "review": sorted(review & set(missing)),
        "ids": missing,
    }
    return Path(data["inputs"]["baseMulRoot"]), rows, audit


def parse_ids(path):
    tokens = re.split(
        r"[,，\s]+",
        re.sub(r"#[^\n]*", "", path.read_text(encoding="utf-8-sig")).strip(),
    )
    if not tokens or any(
        not re.fullmatch(r"(?:0[xX])?[\da-fA-F]{4}", t) for t in tokens
    ):
        raise ValueError("Expected four-digit hexadecimal IDs")
    return list(dict.fromkeys(t[-4:].upper() for t in tokens))


def catalog(base):
    from catalog_data import tile_data

    flags = (
        (ROOT / "src/ClassicUO.Assets/TileDataLoader.cs")
        .read_text()
        .split("public enum TileFlag", 1)[1]
    )
    layers = (
        (ROOT / "src/ClassicUO.Client/Game/Data/Layers.cs")
        .read_text()
        .split("public enum TooltipLayers", 1)[0]
    )
    return tile_data(base / "tiledata.mul", flags, layers)[0]


def prepare(base, rows, ids, folder, tiles):
    meta = {}
    for code in ids:
        image, digest = original(base, code)
        if not image.getbbox():
            raise ValueError("empty original " + code)
        row = rows[code]
        tile = tiles.get(int(code, 16), {})
        name = " ".join((tile.get("name") or row["name"] or "").split())
        if tile.get("name") and row["name"] and name != " ".join(row["name"].split()):
            raise ValueError(f"Inventory and TileData disagree for {code}")
        if not name:
            raise ValueError("unknown name " + code)
        meta[code] = {
            "file": code + ".png",
            "name": name,
            "tile": tile,
            "placements": row["placements"],
            "sourceSize": list(image.size),
            "originalBounds": list(image.getbbox()),
            "logicalAnchor": [image.width // 2, image.height - 22],
            "mulSHA256": digest,
        }
        image.save(folder / (code + ".png"))
    return meta


# Explicit structural families avoid grouping unrelated adjacent props by name.
FAMILIES = [
    line.split()
    for line in (
        "12B1 12B2",
        "1564 1565",
        "1566 1567",
        "1568 1569",
        "156A 156B",
        "1634 1637",
        "1A82 1A83 1A86",
        "1C52 1C53 1C54",
        "1C55 1C56 1C57",
        "1F26 1F27",
        "5692 5693 5697",
    )
]


def map_group(meta, pair):
    from itertools import product

    selected = None
    for positions in product(*(meta[c]["placements"] for c in pair)):
        coords = {tuple(pos[:3]) for pos in positions}
        if len(coords) != len(pair) or len({z for x, y, z in coords}) != 1:
            continue
        edges = sum(
            abs(x - a) + abs(y - b) == 1 for x, y, z in coords for a, b, k in coords
        )
        if edges >= 2 * (len(pair) - 1):
            selected = positions
            break
    if selected is None:
        raise ValueError("No connected placement " + str(pair))
    items = {}
    for c, pos in zip(pair, selected):
        m = meta[c]
        x, y, z = pos[:3]
        ax, ay = m["logicalAnchor"]
        items[c] = {
            k: m[k] for k in ("file", "logicalAnchor", "sourceSize", "originalBounds")
        }
        items[c].update(
            mapXYZ=[x, y, z],
            canvasPosition=[22 * (x - y) - ax, 22 * (x + y) - 4 * z - ay],
        )
    origins = [min(v["canvasPosition"][i] for v in items.values()) for i in range(2)]
    for v in items.values():
        v["canvasPosition"] = [a - b for a, b in zip(v["canvasPosition"], origins)]
        v["groupAnchor"] = [
            a + b for a, b in zip(v["canvasPosition"], v["logicalAnchor"])
        ]
    size = [
        max(v["canvasPosition"][i] + v["sourceSize"][i] for v in items.values())
        for i in range(2)
    ]
    order = sorted(pair, key=lambda c: items[c]["groupAnchor"][1])
    return {
        "version": 1,
        "kind": "uo.static.assembly",
        "groupId": "group-" + "-".join(pair),
        "map": 1,
        "scale": 4,
        "sceneSize": size,
        "items": items,
        "drawOrder": order,
        "prompt": meta[pair[0]]["name"] + ", continuous structure",
        "partition": {"type": "source-distance"},
        "qa": {
            "maxPhysicalSeamExclusivePx": 0.03,
            "physicalSeamReference": None,
            "autoRegister": False,
        },
    }


def ownership(rgba, cfg, src):
    # Match projected source coverage inside valid canvases. No alpha clipping.
    costs = []
    slices = {}
    for c in cfg["drawOrder"]:
        m = cfg["items"][c]
        x, y = [i * 4 for i in m["canvasPosition"]]
        w, h = [i * 4 for i in m["sourceSize"]]
        crop = np.s_[y : y + h, x : x + w]
        slices[c] = crop
        mask = np.asarray(
            Image.open(src / m["file"])
            .getchannel("A")
            .resize((w, h), Image.Resampling.NEAREST)
        )
        field = np.full((rgba.height, rgba.width), np.inf, np.float32)
        field[crop] = cv2.distanceTransform((mask == 0).astype("uint8"), cv2.DIST_L2, 5)
        costs.append(field)
    pixels = np.asarray(rgba)
    if np.any((pixels[:, :, 3] > 0) & ~np.isfinite(np.min(costs, axis=0))):
        raise ValueError("Visible pixels outside all member canvases")
    owner = np.argmin(costs[::-1], axis=0)
    pieces = {}
    for i, c in enumerate(reversed(cfg["drawOrder"])):
        crop = slices[c]
        piece = pixels[crop].copy()
        piece[owner[crop] != i] = 0
        pieces[c] = Image.fromarray(piece)
    return pieces


def engine():
    hashes = {
        "uo_assembly": "6ada632c92244ef7082a7e0cb33263d706cd9da08ae786b9c16394475f06d9af",
        "uo_batch_upscale": "a25b0cd8f730f22d08516302f6c84a330b7a606fce82e0da2d861efb811a0afc",
        "uo_eval_iou": "9c938e6af9004d7b592310669f21da42ff695b7ba2a9205cf6807dfb5dacfa48",
    }
    cache = OUT / "engine"
    cache.mkdir(exist_ok=True)
    for name, digest in hashes.items():
        path = cache / (name + ".py")
        source = (path if path.exists() else ENGINE / path.name).read_bytes()
        if hashlib.sha256(source).hexdigest() != digest:
            raise ValueError("Check workflow revision: " + name)
        if not path.exists():
            path.write_bytes(source)
    sys.path.insert(0, str(cache))
    import uo_assembly
    import uo_batch_upscale
    import uo_eval_iou

    return uo_batch_upscale, uo_assembly, uo_eval_iou


def api(method, route, **kwargs):
    response = requests.request(method, URL + route, timeout=60, **kwargs)
    response.raise_for_status()
    return response


MAPS = ("normal", "roughness", "ao", "faces")
OUTPUTS = {
    "18": "master",
    "31": "albedo",
    "32": "normal",
    "33": "roughness",
    "34": "ao",
    "35": "faces",
}


def generate(batch, source, desc, folder, material, offline, settings):
    # Cache the receipt before polling. An interrupted run resumes the same job.
    folder.mkdir(exist_ok=True, parents=True)
    receipt = folder / "receipt.json"

    fingerprint = hashlib.sha256(
        source.tobytes()
        + str(source.size).encode()
        + desc.encode()
        + json.dumps(settings).encode()
    ).hexdigest()
    stamp = folder / "input.sha256"
    if stamp.exists() and stamp.read_text() != fingerprint:
        raise ValueError("Source or description changed, refusing stale master")
    if not stamp.exists():
        stamp.write_text(fingerprint)
    files = {k: folder / (name + ".png") for k, name in OUTPUTS.items()}
    if offline and not all(f.is_file() for f in files.values()):
        raise ValueError("Missing ComfyUI output")
    if not receipt.exists():
        buf = io.BytesIO()
        source.save(buf, format="PNG")
        payload = buf.getvalue()
        file = "uo_" + hashlib.sha256(payload).hexdigest()[:24] + ".png"
        upload = api(
            "POST", "/upload/image", files={"image": (file, payload, "image/png")}
        ).json()
        workflow = batch.build_comfy_prompt(
            upload["name"],
            settings["prompt"],
            "UO_IDS/" + folder.name,
            settings["denoise"],
            settings["cn"],
            0,
            settings["steps"],
            settings["seed"],
            1.0,
        )
        if settings.get("preserveInk"):
            # Bypass SR only on the diffusion input. Keep the SR anchor for material reconstruction.
            workflow["8"]["inputs"]["image"] = ["5", 0]
        if "20" in workflow and material != "wood":
            workflow["20"]["inputs"].update(low_threshold=0.22, high_threshold=0.48)
        workflow["30"] = {
            "class_type": "UOSpriteMaterial",
            "inputs": {
                "source": ["1", 0],
                "coverage": ["4", 0],
                "paint": ["17", 0],
                "upscaled": ["7", 0],
                "material": material,
            },
        }
        for index, name in enumerate(("albedo", *MAPS)):
            workflow[str(31 + index)] = {
                "class_type": "SaveImage",
                "inputs": {
                    "images": ["30", index],
                    "filename_prefix": "UO_IDS_v3/" + folder.name + "_" + name,
                },
            }
        # Replay unchanged RGB paint when only the material node was revised.
        root = folder.parents[2]
        prior = previous_folder(root) / folder.relative_to(root)
        if (
            root.name.endswith("-alpha")
            and (prior / "input.sha256").is_file()
            and (prior / "input.sha256").read_text() == fingerprint
            and (prior / "master.png").is_file()
        ):
            paint = (prior / "master.png").read_bytes()
            sha = hashlib.sha256(paint).hexdigest()
            previous = api(
                "POST",
                "/upload/image",
                files={"image": ("paint_" + sha + ".png", paint, "image/png")},
            ).json()
            workflow = {
                k: v
                for k, v in workflow.items()
                if k
                in {
                    "1",
                    "2",
                    "3",
                    "4",
                    "4b",
                    "5",
                    "6",
                    "7",
                    "18",
                    "30",
                    "31",
                    "32",
                    "33",
                    "34",
                    "35",
                }
            }
            workflow["17"] = {
                "class_type": "LoadImage",
                "inputs": {"image": previous["name"]},
            }
            write(
                folder / "paint-source.json",
                {"file": str((prior / "master.png").relative_to(OUT)), "sha256": sha},
            )
        write(folder / "workflow.json", workflow)
        result = api("POST", "/prompt", json={"prompt": workflow}).json()
        write(receipt, result)
    pid = read(receipt)["prompt_id"]
    if not all(f.exists() for f in files.values()):
        for _ in range(360):
            entry = api("GET", "/history/" + pid).json().get(pid)
            if entry:
                if entry["status"]["status_str"] == "error":
                    raise RuntimeError(str(entry["status"])[:500])
                for node, path in files.items():
                    info = entry["outputs"][node]["images"][0]
                    tmp = path.with_suffix(".part")
                    tmp.write_bytes(api("GET", "/view", params=info).content)
                    Image.open(tmp).verify()
                    tmp.replace(path)
                break
            time.sleep(1)
        else:
            raise TimeoutError(pid)
    return Image.open(files["31"]).convert("RGBA")


def apply_feedback(settings, desc, material, feedback):
    # Only predefined corrections reach CLIP. Never execute free-form review text.
    reasons = {row["issue"] for row in feedback.values()}
    goals = {
        "projection": "retain exact projected angle and all source contact points",
        "detail": "restore fine distinguishing marks in their original positions",
    }
    prompt = ", ".join(
        goals.get(r, detail.correction(material, r)) for r in sorted(reasons)
    )
    settings.update(seed=7381, denoise=0.46, cn=0.66)
    if desc.lower() == "tarot" and "detail" in reasons:
        prompt = (
            "preserve each miniature painted motif in its exact location and original "
            "colors, tiny multicolored stripes and blue-white checked card backs where visible"
        )
        settings.update(preserveInk=True, denoise=0.29, cn=0.72)
    elif desc.lower() == "pillow" and "detail" in reasons:
        prompt = (
            "deep central tuft, deep radiating cross creases dividing four puffy lobes, "
            "soft woven cloth tightly pulled inward at center"
        )
        settings.update(denoise=0.44, cn=0.74, preserveInk=True)
    elif "chainmail" in desc.lower():
        prompt = (
            "continuous dense mesh of tiny interlocking dark steel wire rings "
            "covering entire flexible hood and flared neck mantle, open weave maille throughout"
        )
        settings.update(denoise=0.71, cn=0, steps=10)
    settings["prompt"] = prompt + ", " + settings["prompt"]


def render(batch, source, desc, folder, material, offline, vision=None):
    attempts = []
    issues = []
    extra = read(folder / "retry.json") if (folder / "retry.json").exists() else None
    feedback = read(folder / "astra.json") if (folder / "astra.json").exists() else None
    for n in range(1 if feedback else 3):
        forced = extra and n == extra["attempt"] - 1
        if forced:
            issues = [extra["reason"]]
        if (
            not forced
            and n == 2
            and not (
                "ink" in issues
                or "mesh" in issues
                or ("texture" in issues and material == "fabric")
            )
        ):
            break
        settings = detail.recipe(source, desc, material, issues)
        if forced:
            settings.update(seed=3210 + n, denoise=0.55, cn=0.68)
            if material == "metal" and "chainmail" in desc.lower():
                settings.update(denoise=0.69, cn=0)
            settings["prompt"] = (
                detail.correction(material, issues[0]) + ", " + settings["prompt"]
            )
        elif n == 2 and "mesh" in issues:
            settings.update(seed=2026, denoise=0.66, cn=0, steps=10)
            settings["prompt"] = (
                detail.recipe(source, desc, material, [])["prompt"].split(
                    "photorealistic"
                )[0]
                + "photorealistic dark medieval fantasy 3D rendered armor and equipment prop, Diablo II Resurrected and Baldurs Gate 3 item aesthetic, authentic weathered matte-satin PBR surface with fine metallic detail and realistic wear, even diffuse studio illumination from upper left, clean natural object edges, isolated cutout on completely uniform pure solid white background"
            )
        elif n == 2 and material == "fabric":
            settings.update(seed=822, denoise=0.67, cn=0.36)
            settings["prompt"] = (
                "coarse woven flax threads, visible warp and weft across the surface, hand-stitched piping, "
                + settings["prompt"]
            )
        elif n == 2:
            settings.update(seed=4711, cn=0.56, denoise=0.48, preserveInk=True)
            settings["prompt"] = (
                "hand painted saturated jewel tone miniature illustrations matching the source ink colors on ivory tarot cards, distinct small symbols in the same positions, "
                + settings["prompt"]
            )
        if vision:
            settings["prompt"] = vision_prompt(settings["prompt"], vision, desc)
        if feedback:
            apply_feedback(settings, desc, material, feedback)
        patch = source.crop(settings["box"])
        stage = folder / f"attempt-{n + 1}"
        result = generate(batch, patch, desc, stage, material, offline, settings)
        raw = Image.open(stage / "master.png")
        measures = detail.inspect(patch, raw, result, desc)
        attempts.append(
            {"settings": settings, "measurements": measures, "reason": issues}
        )
        write(stage / "analysis.json", attempts[-1])
        issues = measures["issues"]
        if forced or (not issues and not extra):
            break

    def rank(i):
        entry = attempts[i]["measurements"]
        return (
            len(entry["issues"]),
            -(entry.get("mesh") or 0),
            -entry.get("inkRetention", 0),
            -entry["paint"]["texture"],
            -entry["final"]["toneCorrelation"],
        )

    best = min(range(len(attempts)), key=rank)
    if (
        extra
        and len(attempts) == extra["attempt"]
        and len(attempts[-1]["measurements"]["issues"])
        <= len(attempts[best]["measurements"]["issues"])
    ):
        best = len(attempts) - 1
    stage = folder / f"attempt-{best + 1}"
    write(folder / "detail.json", {"attempts": attempts, "selected": best + 1})
    for f in ["workflow.json", "receipt.json", "master.png"]:
        shutil.copyfile(stage / f, folder / f)
    left, top, _, _ = attempts[best]["settings"]["box"]
    for name, bg in [
        ("albedo", (0, 0, 0, 0)),
        ("normal", (128, 128, 255)),
        ("roughness", 255),
        ("ao", 255),
        ("faces", 0),
    ]:
        mode = "RGBA" if name == "albedo" else ("RGB" if name == "normal" else "L")
        im = Image.open(stage / (name + ".png")).convert(mode)
        if im.size != (patch.width * 4, patch.height * 4):
            raise ValueError("Unexpected patch size")
        full = Image.new(mode, (source.width * 4, source.height * 4), bg)
        full.paste(im, (left * 4, top * 4))
        full.save(folder / (name + ".png"))
    return Image.open(folder / "albedo.png")


def evaluate(evaluator, src, dst, overlay):
    with Image.open(dst) as im:
        if (
            im.mode != "RGBA"
            or im.size != tuple(x * 4 for x in Image.open(src).size)
            or not im.getbbox()
        ):
            raise ValueError("bad RGBA or 4x dimensions " + dst.name)
    scores = evaluator.eval_pair(src, dst, overlay)
    for k in ("orig_diag", "gen_diag"):
        if not math.isfinite(scores[k]):
            scores[k] = None
    a, b = scores["orig_diag"], scores["gen_diag"]
    scores["angleDelta"] = None if a is None or b is None else abs(a - b)
    axes = []
    for path in (src, dst):
        y, x = np.where(np.asarray(Image.open(path).getchannel("A")) > 128)
        if len(x) < 3:
            break
        values, vectors = np.linalg.eigh(np.cov([x, y]))
        if values[1] < 1.15 * values[0]:
            break
        axes.append(float(np.degrees(np.arctan2(vectors[1, -1], vectors[0, -1]))))
    scores["axisDelta"] = (
        abs((axes[1] - axes[0] + 90) % 180 - 90) if len(axes) == 2 else None
    )
    return scores


def material_for(name):
    material = "detail"
    for pattern, kind in [
        ("scaffold|wood|board|coffin|cart|oars", "wood"),
        ("mail|armor|sword|helm|shield|axe|iron|metal", "metal"),
        ("rock|stone", "stone"),
        ("water|liquid", "water"),
        ("tarot|paper|map", "paper"),
        ("pillow|cloth", "fabric"),
    ]:
        if re.search(pattern, name, re.IGNORECASE):
            material = kind
            break
    return material


def crop_for(m):
    x, y = [4 * i for i in m["canvasPosition"]]
    w, h = [4 * i for i in m["sourceSize"]]
    return np.s_[y : y + h, x : x + w]


def maps_for(work, out, c, cfg):
    hashes = {}
    alpha = np.array(Image.open(out / (c + ".png")))[:, :, 3]
    for name in MAPS:
        im = Image.open(work / (name + ".png")).convert(
            "RGB" if name == "normal" else "L"
        )
        arr = np.array(im)
        if cfg:
            arr = arr[crop_for(cfg["items"][c])].copy()
        if arr.shape[:2] != alpha.shape:
            raise ValueError("Map size " + name)
        if name == "normal":
            arr[alpha == 0] = [128, 128, 255]
            if (
                np.max(abs(np.linalg.norm(arr.astype(float) / 127.5 - 1, axis=2) - 1))
                > 0.015
            ):
                raise ValueError("Normal not unit length")
        else:
            arr[alpha == 0] = 0 if name == "faces" else 255
            if name == "faces" and not np.array_equal(arr > 0, alpha > 0):
                raise ValueError("Faces coverage mismatch")
        path = out / f"{c}-{name}.png"
        Image.fromarray(arr).save(path)
        if not np.array_equal(np.asarray(Image.open(path)), arr):
            raise ValueError("Map readback " + name)
        hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def verify_layers(work, cfg, paths):
    group = Image.open(work / "albedo.png")
    merged = Image.new("RGBA", group.size)
    counts = np.zeros((group.height, group.width), np.int32)
    errors = {}
    for c in cfg["drawOrder"]:
        m = cfg["items"][c]
        layer = Image.open(paths[c])
        merged.alpha_composite(layer, tuple(4 * i for i in m["canvasPosition"]))
        counts[crop_for(m)] += np.array(layer)[:, :, 3] > 0
    merged.save(work / "rejoined.png")
    errors["albedo"] = int(
        np.any(np.asarray(merged) != np.asarray(group), axis=2).sum()
    )
    for name in MAPS:
        orig = np.asarray(
            Image.open(work / (name + ".png")).convert(
                "RGB" if name == "normal" else "L"
            )
        )
        board = orig.copy()
        board[np.asarray(group)[:, :, 3] > 0] = 0
        for c in cfg["drawOrder"]:
            mask = np.asarray(Image.open(paths[c]))[:, :, 3] > 0
            part = np.asarray(Image.open(paths[c].with_name(c + "-" + name + ".png")))
            board[crop_for(cfg["items"][c])][mask] = part[mask]
        errors[name] = int(np.count_nonzero(board != orig))
    if any(errors.values()):
        raise ValueError(str(errors))
    return {
        "zero_diff": True,
        "diff_pixel_count": 0,
        "errors": errors,
        "occluded_samples": int((counts > 1).sum()),
    }


def review(folder, meta, report):
    previous = previous_folder(folder)
    prior = (
        read(previous / "report.json")["checks"]
        if (previous / "report.json").exists()
        else {}
    )
    sections = []
    comparison = {}

    def pct(v):
        return f"{v:.1%}" if v is not None else "—"

    for c in report["ids"]:
        label = html.escape(meta.get(c, {}).get("name", ""))
        if c in report["errors"]:
            sections.append(
                f"<article>{c} {label} · {html.escape(report['errors'][c])}</article>"
            )
            continue
        m = report["checks"][c]
        w, h = map(int, m["gen_size"].split("x"))
        angle = "不可测" if m["angleDelta"] is None else f"{m['angleDelta']:.2f}°"
        warnings = "、".join(m["warnings"]) or "待人工验收"
        axis = "不稳定" if m["axisDelta"] is None else f"{m['axisDelta']:.2f}°"
        old = prior.get(c, {}).get("iou")
        paths = [("input/" + c, "原图 ×4")]
        if old is not None:
            paths.append(("../" + previous.name + "/4x/" + c, "上轮"))
        paths.extend([("4x/" + c, "新版"), ("overlays/" + c, "差异")])

        def figures(items, w=w, h=h, c=c):
            return "".join(
                f'<figure><img width="{w}" height="{h}" src="{path}.png" alt="{c} {title}"><figcaption>{title}</figcaption></figure>'
                for path, title in items
            )

        maps = figures([("4x/" + c + "-" + name, name) for name in MAPS])
        key = next((k for k, v in report["groups"].items() if c in v["pieces"]), c)
        raw = Image.open(folder / "jobs" / key / "master.png").convert("RGB")
        native = Image.open(folder / "input" / (c + ".png"))
        if key != c:
            native = Image.open(folder / "jobs" / key / "native_group.png")
        audit = m["detail"]
        selected = audit["attempts"][audit["selected"] - 1]
        pre = report.get("preGeneration", {}).get(key)
        observation_html = ""
        if pre:
            entries = "".join(
                f"<li>{title}　{html.escape(pre['observations'][field])}</li>"
                for field, title in [
                    ("object", "物品"),
                    ("material", "材质"),
                    ("parts", "部件"),
                    ("detail", "纹样"),
                    ("projection", "投影"),
                    ("uncertain", "不确定"),
                ]
            )
            actual = html.escape(selected["settings"]["prompt"])
            material_label = html.escape(pre.get("materialPrior", "未传入"))
            evidence = html.escape(", ".join(pre.get("acceptedTerms", [])) or "无")
            observation_html = f"<details><summary>出图前观察与最终提示词</summary><p>游戏名称 {label} · 按名称推断的材质 {material_label}</p><p>模型原始观察，可能误判</p><ul>{entries}</ul><p>采纳的补充描述　{evidence}</p><p>实际绘图提示词　{actual}</p></details>"
        measures = selected["measurements"]
        diagnostics = f"内部纹理覆盖 {pct(measures['paint']['texture'])} · 明暗相关 {measures['final']['toneCorrelation']:.2f}"
        if "mesh" in measures:
            diagnostics += f" · 多方向细纹 {pct(measures['mesh'])}"
        if "inkRetention" in measures:
            diagnostics += f" · 彩色图案保留 {pct(measures['inkRetention'])}"
        trial_links = "　".join(
            f'<a href="jobs/{key}/attempt-{n + 1}/master.png">第 {n + 1} 次母图</a>'
            for n in range(len(audit["attempts"]))
        )
        native = native.crop(selected["settings"]["box"])
        mask = (
            np.asarray(
                native.getchannel("A").resize(raw.size, Image.Resampling.NEAREST)
            )
            > 128
        )
        contrast = np.max(255 - np.asarray(raw), axis=2) > 18
        coverage = float(contrast[mask].mean())
        comparison[c] = {
            "previousIoU": old,
            "finalIoU": m["iou"],
            "rawNonWhiteRecall": coverage,
            "scope": key,
            "angleDelta": m["angleDelta"],
            "warnings": m["warnings"],
        }
        sections.append(f"""<article><b>0x{c}　{label}</b><p>IoU {pct(old)} → {pct(m["iou"])} · 主斜边偏差 {angle} · 轮廓主轴偏差 {axis} · {warnings}</p>
<p>{diagnostics} · 共 {len(audit["attempts"])} 次</p><div>{figures(paths)}</div>{observation_html}<details><summary>材质通道与母图</summary><div>{maps}</div>
{trial_links} · <a href="jobs/{key}/detail.json">内部检查与返工记录</a> · 采用第 {audit["selected"]} / {len(audit["attempts"])} 次 · 抠图前原轮廓内非白占比 {pct(coverage)}（{key}）</details></article>""")
    for k, v in report["groups"].items():
        if "finalLayers" not in v:
            continue
        sections.append(
            f'<article>{k} · 五通道复拼差异 {sum(v["finalLayers"]["errors"].values())} · 共边最大偏差 {v.get("currentPeak", "未测")} 原图像素 · <a href="jobs/{k}/current-seam.json">采样记录</a><div><img src="jobs/{k}/comparison_same_scale.png"></div></article>'
        )
    page = """<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>其他静态 · 4× 材质复测</title><style>body{background:#171c21;color:#e7ecef;font:16px system-ui;margin:4vw;max-width:1160px}
article{padding:18px 0;border-top:1px solid #51606a}div{display:flex;gap:18px;overflow:auto}figure{margin:0;text-align:center}
article>div figure:first-child img{image-rendering:pixelated}figure img{background:#353c46}p,figcaption{color:#bac7d5}details{margin-top:16px}summary,a{cursor:pointer;color:#85d7c9}summary{padding:8px 0}</style>
<h2>其他静态 · 4× 材质复测</h2><p>同尺度对照可横向滑动。绿色为重合，红色为缺失，蓝色为溢出。IoU 低于 80% 或主斜边偏差超过 5° 提示复核。</p>
<p>新版轮廓受原图透明度约束。IoU 衡量最终占位，不能证明内部结构正确。材质由 ComfyUI 节点估算，Faces 为单面索引。全部未登记。</p>"""
    page += '<p>检查透明边缘　<button onclick="document.body.dataset.bg=this.value" value="black">黑底</button> <button onclick="document.body.dataset.bg=this.value" value="light">浅底</button> <button onclick="document.body.dataset.bg=this.value" value="grid">透明棋盘</button></p><style>body[data-bg=black] img{background:black}body[data-bg=light] img{background:#fafafa}body[data-bg=grid] img{background:repeating-conic-gradient(#666 0% 25%,#aaa 0% 50%) 0/16px 16px}</style>'
    write(folder / "comparison.json", comparison)
    (folder / "review.html").write_text(page + "".join(sections))


def previous_folder(folder):
    if folder.name == "sprites":
        return folder.with_name("baseline")
    if folder.name.endswith("-alpha"):
        return folder.with_name(folder.name.removesuffix("-alpha"))
    return folder.with_name(
        folder.name.split("-vision-v4")[0] + "-detail-v3"
        if "-vision-v4" in folder.name
        else folder.name.replace("-detail-v3", "-pbr-v2")
    )


def observe_source(judge, key, source, members, meta, desc):
    # TileData identifies objects. A material inferred from the noun is a prior only.
    facts = []
    for code in members:
        row = meta[code]
        tile = row["tile"]
        facts.append(
            {
                "graphic": code,
                "name": row["name"],
                "source": "tiledata.mul" if tile.get("name") else "inventory",
                "heightZ": tile.get("heightZ"),
                "flags": tile.get("flags", []),
                "hues": sorted(
                    {p[3] for p in row["placements"] if len(p) > 3 and p[3] is not None}
                ),
            }
        )
    first = facts[0]
    prior = material_for(first["name"])
    context = (
        first["name"] + "。游戏档案确认 0x" + first["graphic"] + " " + first["name"]
    )
    if first["heightZ"] is not None:
        context += f"，高度Z={first['heightZ']}"
    if "Wearable" in first["flags"]:
        context += "，可穿戴"
    if len(members) > 1:
        context += "，拼接整组"
    context += "。类别不可更换。"
    if prior != "detail":
        context += f"材质先验 {prior}（按名称推断）。"
    context += "灰度明暗不是材质证据，无证据写 unknown"
    result = judge.describe(key, source, context)
    result.update(gameFacts=facts, materialPrior=prior, context=context)
    # Neither a model's category guess nor its camera guess controls the renderer.
    obs = result["observations"]
    result["rawPhrases"] = result["phrases"]
    result["phrases"] = [
        t
        for t in result["phrases"]
        if t
        not in (
            obs["object"].strip(),
            obs["projection"].strip(),
            obs["material"].strip(),
        )
    ]
    if prior == "fabric":
        result["phrases"] = [
            t
            for t in result["phrases"]
            if not re.search(
                r"\b(?:cross|arms?)\b|steel|silver|chrome|gold|brass|bronze|copper",
                t,
                re.IGNORECASE,
            )
        ]
    if not accepted_terms(result, desc):
        # Repeat without a class suggestion. Permit only a tone supported by RGB measurements.
        if hasattr(judge, "appearance"):
            extra = judge.appearance(key, source)
            tone = extra["tones"]
        else:
            extra = judge.describe(
                key + "-appearance",
                source,
                "unknown。只观察颜色分布，detail 用英文写主要颜色，不猜身份材质",
            )
            tone = extra["observations"]["detail"]
        result["appearance"] = extra
        with Image.open(source) as im:
            rgba = np.array(im.convert("RGBA"), dtype=float)
        rgb = rgba[rgba[:, :, 3] > 127, :3]
        if (
            len(rgb)
            and np.percentile(np.ptp(rgb, axis=1), 90) < 12
            and re.search(r"\bgr[ae]y\b", tone, re.IGNORECASE)
        ):
            result["phrases"].append("neutral gray tones")
    result["acceptedTerms"] = accepted_terms(result, desc)
    return result


def accepted_terms(vision, desc):
    # Keep material-specific constraints. Do not send uncertainty text or a conflicting identity.
    terms = vision["phrases"]
    observation = vision["observations"]
    obj = observation["object"].strip()
    # Explicit counts and pixel-art rendering artifacts are unreliable on tiny sprites.
    terms = [
        t
        for t in terms
        if t != obj
        and not re.search(
            r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten|pixelated|pixel|pixels|8-bit|text|logo|diagonal posts)\b",
            t,
            re.IGNORECASE,
        )
    ]
    # Source resolution defects describe the input, never the target finish.
    defect = re.compile(
        r"\b(blur(?:red|ry)?|fuzzy|blocky|jagged|aliased|low[- ]res(?:olution)?|compression artifacts?)\b",
        re.IGNORECASE,
    )
    terms = [
        ", ".join(part.strip() for part in t.split(",") if not defect.search(part))
        if defect.search(t)
        else t
        for t in terms
    ]
    terms = [t for t in terms if t]
    # Keep the existing source of material and geometry authoritative.
    incompatible = {
        "metal": r"cloth|leather|bamboo|plastic|ceramic|gold|bronze|wood|stone",
        "wood": r"bamboo|plastic|ceramic|stone|concrete|iron|steel|metal|aluminum",
        "fabric": r"stone|wood|iron|metal|plastic|paper|leather|glass",
        "stone": r"wood|metal|paper|cloth|weapon|crystal|gem",
        "paper": r"metal|glass|plastic|ceramic|leather|wood",
    }
    avoid = incompatible.get(material_for(desc))
    if avoid:
        terms = [t for t in terms if not re.search(avoid, t, re.IGNORECASE)]
    terms = [
        t
        for t in terms
        if not re.search(
            r"no occlusion|no overlap|perspective|degrees|no shading|uncertain|unidentifiable|ambiguous|central axis|[0-9]",
            t,
            re.IGNORECASE,
        )
    ]
    if "tarot" in desc.lower():
        terms = [
            t
            for t in terms
            if not re.search(r"book|metal|plastic|glass|tile|button", t, re.IGNORECASE)
        ]
    if "rock" in desc.lower():
        terms = [
            t
            for t in terms
            if not re.search(r"wood|metal|paper|cloth|weapon", t, re.IGNORECASE)
        ]
    if "chainmail" in desc.lower():
        terms = [
            t
            for t in terms
            if not re.search(r"helmet|plate|solid|visor|bell", t, re.IGNORECASE)
        ]
    return terms


def vision_prompt(base, vision, desc):
    terms = accepted_terms(vision, desc)
    if not terms:
        return base
    first, sep, rest = base.partition(", ")
    return first + ", " + ", ".join(terms) + sep + rest


def windows_sources(ids, rows, folder, save_images=True):
    graph = {"1": {"class_type": "UOMulExtract", "inputs": {"graphics": ",".join(ids)}}}
    pid = api("POST", "/prompt", json={"prompt": graph}).json()["prompt_id"]
    for _ in range(120):
        entry = api("GET", "/history/" + pid).json().get(pid)
        if entry:
            break
        time.sleep(0.5)
    if not entry or entry["status"]["status_str"] != "success":
        raise RuntimeError(
            f"PC26 MUL extraction failed: {pid} {str((entry or {}).get('status'))[:350]}"
        )
    data = json.loads(entry["outputs"]["1"]["uo_sources"][0])
    meta = data["meta"]
    if set(meta) != set(ids) or set(data["images"]) != set(ids):
        raise ValueError("Incomplete Windows sources")
    for c in ids:
        row = meta[c]
        if rows is not None and (
            row["name"] != " ".join(rows[c]["name"].split())
            or row["placements"] != rows[c]["placements"]
        ):
            raise ValueError(f"PC26 and city inventory disagree for {c}")
        png = base64.b64decode(data["images"][c], validate=True)
        with Image.open(io.BytesIO(png)) as im:
            if (
                im.mode != "RGBA"
                or list(im.size) != row["sourceSize"]
                or (list(im.getbbox()) if im.getbbox() else None)
                != row["originalBounds"]
            ):
                raise ValueError(f"PC26 PNG mismatch for {c}")
        if save_images:
            (folder / (c + ".png")).write_bytes(png)
    write(
        folder.parent / "windows-extraction.json"
        if save_images
        else folder / "catalog-extraction.json",
        {
            "host": data["host"],
            "snapshot": data["snapshot"],
            "prompt_id": pid,
            "ids": ids,
            "graph": graph,
        },
    )
    return meta


def run(ids, base, rows, folder, offline=False, vision_host=None):
    batch, asm, evaluator = engine()
    src = folder / "input"
    out = folder / "4x"
    src.mkdir(parents=True, exist_ok=True)
    out.mkdir(exist_ok=True)
    errors = {}
    if vision_host == "windows":
        if offline:
            meta = read(src / "metadata.json")
            if set(meta) != set(ids):
                raise ValueError("Wrong cached ID list")
        else:
            meta = windows_sources(ids, rows, src)
        for c in ids:
            if not meta[c]["originalBounds"]:
                errors[c] = "Transparent source"
    else:
        tiles = catalog(base)
        meta = {}
        for c in ids:
            try:
                meta.update(prepare(base, rows, [c], src, tiles))
            except (
                OSError,
                ValueError,
                RuntimeError,
                KeyError,
                IndexError,
                struct.error,
                cv2.error,
            ) as exc:
                errors[c] = str(exc)
    write(src / "metadata.json", meta)
    extras = []
    reserved = set()
    for family in FAMILIES:
        hits = set(family) & meta.keys()
        reserved.update(hits)
        if hits:
            try:
                if len(hits) != len(family):
                    raise ValueError(
                        "Missing group members " + str(sorted(set(family) - hits))
                    )
                cfg = map_group(meta, family)
                if family == FAMILIES[0]:
                    cfg["groupId"] = "scaffold-12B1-12B2"
                    cfg["partition"] = {
                        "type": "source-distance",
                        "preserveOpaqueOverlap": True,
                    }
                write(folder / (cfg["groupId"] + ".json"), cfg)
                extras.append((cfg["groupId"], cfg["drawOrder"], cfg))
            except ValueError as exc:
                errors.update({c: str(exc) for c in hits})
    plan = asm.discover_batch_plan(src, templates_dir=None)
    if plan.isolated:
        for iso in plan.isolated:
            for f in iso.quarantined_files:
                errors[Path(f).stem] = iso.reason
    jobs = [
        (j.group_id, j.contract["drawOrder"], j.contract) for j in plan.assemblies
    ] + extras
    jobs.extend(
        (p.stem, [p.stem], None) for p in plan.singles if p.stem not in reserved
    )
    report = {
        "ids": ids,
        "errors": errors,
        "checks": {},
        "groups": {},
        "registered": False,
    }
    judge = None
    if vision_host and not offline:
        raw = folder / "observations"
        raw.mkdir(exist_ok=True)
        if vision_host == "windows":
            from uo_comfy_vision import ComfyJudge

            judge = ComfyJudge(raw, URL)
        else:
            from uo_semantic import Judge

            judge = Judge(raw)
    for key, members, cfg in jobs:
        if not set(members) <= meta.keys() or set(members) & errors.keys():
            continue
        print("Running", key, flush=True)
        work = folder / "jobs" / key
        try:
            source = (
                asm.compose_native_scene(cfg, src)
                if cfg
                else Image.open(src / (key + ".png")).convert("RGBA")
            )
            desc = cfg["prompt"] if cfg else meta[key]["name"]
            if offline and not all(
                (work / f).is_file() for f in ("master.png", "receipt.json")
            ):
                raise ValueError("No cached ComfyUI output")
            material = material_for(desc)
            observation = None
            if vision_host:
                work.mkdir(exist_ok=True, parents=True)
                evidence = work / "before.json"
                if offline:
                    observation = read(evidence)
                else:
                    src_file = src / (key + ".png")
                    if cfg:
                        src_file = work / "source-group.png"
                        source.save(src_file)
                    observation = observe_source(
                        judge, key, src_file, members, meta, desc
                    )
                    observation.update(
                        model=judge.model, host=vision_host, ollama=judge.version
                    )
                    write(evidence, observation)
                report.setdefault("preGeneration", {})[key] = observation
            rgba = render(batch, source, desc, work, material, offline, observation)
            paths = {c: out / (c + ".png") for c in members}
            if cfg:
                rgba.save(work / "continuous.png")
                if cfg["partition"]["type"] == "source-distance":
                    pieces = ownership(rgba, cfg, src)
                else:
                    pieces, _ = asm.slice_continuous_scene(rgba, cfg)
                for c in members:
                    pieces[c].save(paths[c])
                verify = asm.reassemble_and_verify(rgba, source, cfg, paths, work)
                if not verify["reassembly"]["zero_diff"]:
                    raise ValueError("Reassembly mismatch")
                if cfg["partition"].get("preserveOpaqueOverlap"):
                    detail.share_alpha(pieces, cfg, src, rgba, crop_for)
                    for c in members:
                        pieces[c].save(paths[c])
                report["groups"][key] = verify
            else:
                rgba.save(paths[key])
            for c in members:
                scores = evaluate(
                    evaluator,
                    src / (c + ".png"),
                    paths[c],
                    folder / "overlays" / (c + ".png"),
                )
                scores["sha256"] = hashlib.sha256(paths[c].read_bytes()).hexdigest()
                scores["material"] = material
                scores["channels"] = maps_for(work, out, c, cfg)
                audit = read(work / "detail.json")
                scores["detail"] = audit
                scores["warnings"] = [
                    "内部待核 "
                    + {
                        "ink": "彩色图案",
                        "texture": "纹理",
                        "mesh": "环网",
                        "coverage": "主体覆盖",
                        "tone": "明暗分布",
                    }.get(x, x)
                    for x in audit["attempts"][audit["selected"] - 1]["measurements"][
                        "issues"
                    ]
                ]
                if scores["iou"] < 0.8:
                    scores["warnings"].append("轮廓偏差")
                if scores["angleDelta"] is None or scores["angleDelta"] > 5:
                    scores["warnings"].append("斜边待核")
                if cfg:
                    scores["warnings"].append("共边未测")
                scores["status"] = "seam-unmeasured" if cfg else "needs-review"
                report["checks"][c] = scores
                print(c, scores["iou"], scores["angleDelta"], flush=True)
            if cfg:
                verify["finalLayers"] = verify_layers(work, cfg, paths)
                if key == "scaffold-12B1-12B2":
                    for variant, path, scale in [
                        ("original", src, 1),
                        (
                            "previous",
                            previous_folder(folder) / "4x",
                            4,
                        ),
                        ("current", out, 4),
                    ]:
                        if all((path / (c + ".png")).exists() for c in members):
                            edge = detail.scaffold_edges(cfg, path, scale)
                            write(work / (variant + "-seam.json"), edge)
                            verify[variant + "Peak"] = edge["peak"]
                    if not edge["passed"]:
                        print("Seam failed", edge["peak"])
                    verify["qa"].update(
                        status="needs-review" if edge["passed"] else "needs-revision",
                        measuredPhysicalSeamPx=edge["peak"],
                        physicalSeamVerified=edge["passed"],
                        note="Shared alpha edge measurement, see current-seam.json",
                    )
                    for c in members:
                        m = report["checks"][c]
                        m["warnings"].remove("共边未测")
                        if not edge["passed"]:
                            m["warnings"].append("共边超差或缺测")
                        m["status"] = verify["qa"]["status"]
        except (requests.ConnectionError, requests.Timeout, TimeoutError):
            # Service loss must pause a queue, not mark every item defective.
            raise
        except (
            OSError,
            ValueError,
            RuntimeError,
            KeyError,
            IndexError,
            struct.error,
            cv2.error,
        ) as exc:
            print("FAILED", key, str(exc), flush=True)
            errors.update({c: str(exc) for c in members})
        write(folder / "report.json", report)
    for c in set(ids) - report["checks"].keys() - errors.keys():
        errors[c] = "No complete job"
    write(folder / "report.json", report)
    review(folder, meta, report)
    return int(bool(errors))


def preflight(base, rows, audit):
    catalog_rows = {}
    receipts = []
    for start in range(0, len(audit["ids"]), 512):
        chunk = audit["ids"][start : start + 512]
        catalog_rows.update(windows_sources(chunk, rows, OUT, False))
        receipts.append(read(OUT / "catalog-extraction.json"))
    if len(receipts) > 1:
        if len({r["snapshot"] for r in receipts}) != 1:
            raise RuntimeError("MUL snapshot changed during inventory")
        write(
            OUT / "catalog-extraction.json",
            {
                "snapshot": receipts[0]["snapshot"],
                "ids": audit["ids"],
                "parts": receipts,
            },
        )
    for row in catalog_rows.values():
        if not row["originalBounds"]:
            row["error"] = "Transparent source"
    for family in FAMILIES:
        for c in family:
            if c in catalog_rows:
                catalog_rows[c]["family"] = family
    write(OUT / "catalog.json", catalog_rows)


def main():
    from art_storage import ensure_art_dir

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids", help="list or a hex ID text file")
    parser.add_argument("--limit", type=int)
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Replay cached masters without requesting generation",
    )
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--semantic-only",
        action="store_true",
        help="Review existing v3 sprites locally without calling ComfyUI",
    )
    modes.add_argument(
        "--semantic",
        action="store_true",
        help="Run local vision review after successful generation",
    )
    parser.add_argument(
        "--vision",
        choices=("mac", "windows"),
        help="Inspect originals before prompt construction, generate v4, then review",
    )
    parser.add_argument(
        "--judge",
        choices=("mac", "windows"),
        help="Override post-generation review host",
    )
    modes.add_argument(
        "--extract-only",
        action="store_true",
        help="Read original PNGs and metadata on PC26, without inference",
    )
    args = parser.parse_args()
    ensure_art_dir(OUT)
    base, rows, audit = inventory()
    if args.ids == "list":
        write(OUT / "inventory.json", audit)
        preflight(base, rows, audit)
        (OUT / "unfinished.txt").write_text(
            "".join("0x" + c + "\n" for c in audit["ids"])
        )
        print(audit["pending"], OUT / "unfinished.txt")
        return 0
    if args.limit is not None and args.limit <= 0:
        parser.error("limit must be positive")
    ids = parse_ids(Path(args.ids))[: args.limit]
    unknown = set(ids) - set(audit["ids"])
    if unknown:
        parser.error(f"Outside unfinished inventory: {sorted(unknown)}")
    if not (
        args.vision or args.semantic_only or args.semantic or args.offline or args.judge
    ):
        args.vision = "windows"
    tag = hashlib.sha256(",".join(ids).encode()).hexdigest()[:10]
    version = "vision-v4-meta-" + args.vision if args.vision else "detail-v3"
    folder = OUT / f"{ids[0]}-{ids[-1]}-{tag}-{version}"
    if args.extract_only:
        src = (
            ensure_art_dir(OUT / (f"{ids[0]}-{ids[-1]}-{tag}-windows-source")) / "input"
        )
        src.mkdir(exist_ok=True)
        write(src / "metadata.json", windows_sources(ids, rows, src))
        print(src)
        return 0
    if args.vision == "windows":
        revised = folder.with_name(folder.name + "-alpha")
        if not (args.semantic_only or args.offline) or revised.exists():
            folder = revised
    if args.vision and args.semantic_only and not folder.exists():
        folder = folder.with_name(folder.name.replace("-v4-meta-", "-v4-"))
    print(folder, flush=True)
    if not args.semantic_only:
        status = run(ids, base, rows, folder, args.offline, args.vision)
        if status or not (args.semantic or args.vision or args.judge):
            return status
    from uo_semantic import run_semantic

    return run_semantic(
        folder, ids, URL if (args.judge or args.vision) == "windows" else None
    )


if __name__ == "__main__":
    raise SystemExit(main())
