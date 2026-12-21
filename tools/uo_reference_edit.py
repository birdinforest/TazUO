"""ComfyUI FLUX.2 Klein edit pass, pinned style references and bounded patch export."""
import hashlib
import io
import json
import re
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

VERSION = "klein4-rework-v2"
MODEL = "flux-2-klein-4b.safetensors"
VAE = "flux2-vae.safetensors"
SAMPLES = Path(__file__).parent / "sample/static"
MAPS = ("albedo", "normal", "roughness", "ao", "faces")


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prior_job(out, job, feedback, reviewer):
    if feedback:
        # Use the exact candidate that Astra just reviewed, including on retry.
        target = read(job.parents[1] / "visual-edit.json")["previous"]
        prior = out / target
    elif reviewer:
        import uo_pc15

        candidates = set()
        for code, note in reviewer.items():
            project = note["project"]
            if not project.startswith(("uo-hd-", "uo-failed-")) or Path(project).name != project:
                raise ValueError("Unexpected reviewer project")
            record = read(out / ".pc15" / (project + ".json"))
            entry = record["items"][code]
            folder = Path(record["root"]) / entry["folder"]
            if not folder.resolve().is_relative_to(out.resolve()):
                raise ValueError("Invalid rejection path")
            if (
                note["revision"] != entry["revision"]
                or uo_pc15.candidate(folder, code, {})[3] != entry["revision"]
            ):
                raise ValueError("Rejected version changed")
            candidates.add(folder / "sprites")
        if len(candidates) != 1:
            raise ValueError("Inconsistent assembly revisions")
        prior = candidates.pop()
    else:
        return None
    if not prior.resolve().is_relative_to(out.resolve()):
        raise ValueError("Invalid prior candidate")
    base = prior / "jobs" / job.name
    audit = read(base / "detail.json")
    return base / ("attempt-%d" % audit["selected"])


def rework_route(reviewer, feedback=None, second=False):
    """Choose the smallest edit that can fix every requested defect."""
    issues = {row.get("issue") for row in (feedback or {}).values()}
    if second or issues & {"identity", "structure", "projection", "seam", "uncertain"}:
        return "full"
    kinds = set()
    for row in (reviewer or {}).values():
        note = row["note"].strip().lower()
        if not note or re.search(
            "身份|形态|形状|缺失|位置|角度|拼接|接缝|部件缺|应该是|不应该是|"
            "不是|不确定|结构错误|结构不对|结构有误|重画|重绘|"
            "identity|geometry|structure|shape|missing|seam|projection|uncertain", note
        ):
            return "full"
        if re.search("描边|锯齿|白边|黑边|边缘|勾边|outline|halo|jagg|edge", note):
            kinds.add("edge")
        elif re.search("颜色|色调|色差|色相|亮度|色彩|偏暗|过暗|太暗|偏亮|colour|color|brightness|hue", note):
            kinds.add("color")
        elif re.search("材质|纹理|木纹|质感|material|texture|grain", note):
            kinds.add("material")
        else:
            return "full"
    if any(re.search("描边|锯齿|outline|halo|jagg", row.get("repair", ""), re.I)
           for row in (feedback or {}).values()):
        kinds.add("edge")
    if len(kinds) > 1:
        return "full"
    return next(iter(kinds), "local")


def rework_settings(settings, reviewer, feedback, second, attempt):
    route = rework_route(reviewer, feedback, second)
    instruction = {
        "full": "Reconstruct every part from the original sprite, including correct spatial relationships, openings, joins and contact points.",
        "edge": "Repaint the full perimeter and internal outlines with continuous antialiased material edges, replacing thick dark strokes and bright halos with natural shading.",
        "color": "Match each visible plane to the source hue, brightness and saturation, including the indicated local accents.",
        "material": "Restore the specified surface material, fine physical texture and natural highlights within its boundaries.",
        "local": "Correct the marked area and blend its surface continuously into the surrounding material.",
    }[route]
    if any(re.search("描边|锯齿|白边|黑边|outline|halo|jagg", row["note"], re.I)
           for row in (reviewer or {}).values()) and route != "edge":
        instruction += " Use smooth material edges free of ink outlines or white halos."
    if reviewer or feedback:
        settings["prompt"] = instruction + " " + settings["prompt"]
        identity = [(code, row["revision"], row["at"], row["note"])
                    for code, row in sorted((reviewer or {}).items())]
        key = json.dumps([VERSION, identity, feedback, second, attempt, settings["seed"]], sort_keys=True)
        settings["seed"] = int(hashlib.sha256(key.encode()).hexdigest()[:12], 16)
        if route == "color":
            settings["colorRetry"] = True
    return route


def region(alpha, desc, feedback, reviewer):
    # Coordinates normalized to the visible object, never to sheet margins.
    x, y, w, h = cv2.boundingRect(alpha)
    if not w or not h:
        raise ValueError("Empty source")
    if rework_route(reviewer, feedback) == "edge":
        # Include the antialiased fringe outside the low-resolution source and
        # internal strokes. The material node still constrains coverage.
        return cv2.dilate(alpha, np.ones((7, 7), np.uint8))
    mask = np.zeros_like(alpha)
    note = " ".join(n["note"] for n in (reviewer or {}).values())
    if "crate" in desc.lower() and "框架" in note:
        # Raised corner rails + side panels. Keep the accepted centre of the lid.
        pts = np.float32([[0, 0.24], [0.65, 0.66], [1, 0.43], [1, 1], [0, 1]])
        cv2.fillPoly(mask, [np.rint(pts * [w, h] + [x, y]).astype(np.int32)], 255)
    for item in (feedback or {}).values():
        box = item.get("region")
        if not box:
            continue
        left, top, right, bottom = box
        if not (0 <= left < right <= 100 and 0 <= top < bottom <= 100):
            raise ValueError("Invalid object-local edit rectangle")
        mask[
            y + int(top * h / 100) : y + int(np.ceil(bottom * h / 100)),
            x + int(left * w / 100) : x + int(np.ceil(right * w / 100)),
        ] = 255
    if not mask.any():
        # Unlocalized material problems affect the interior, never outer coverage.
        mask[:] = 255
    safe = cv2.erode(alpha, np.ones((3, 3), np.uint8))
    if not safe.any():
        safe = alpha
    mask = cv2.bitwise_and(mask, safe)
    if not mask.any():
        raise ValueError("No foreground in requested edit")
    return mask


def edit_mask(alpha, desc, feedback, reviewer, assembly, crop, src):
    if not assembly:
        return region(alpha, desc, feedback, reviewer)
    combined = np.zeros_like(alpha)
    for code in set(feedback or {}) | set(reviewer or {}):
        piece = assembly["items"][code]
        dx, dy = (4 * (x - y) for x, y in zip(piece["canvasPosition"], crop[:2]))
        with Image.open(src / (code + ".png")) as im:
            a = np.asarray(
                im.getchannel("A").resize(
                    (im.width * 4, im.height * 4), Image.Resampling.NEAREST
                )
            )
        plane = np.zeros_like(alpha)
        y, x = np.nonzero(a)
        y, x = y + dy, x + dx
        valid = (y >= 0) & (x >= 0) & (y < plane.shape[0]) & (x < plane.shape[1])
        plane[y[valid], x[valid]] = 255
        part = {code: feedback[code]} if code in (feedback or {}) else None
        notes = {code: reviewer[code]} if code in (reviewer or {}) else None
        combined |= region(plane, desc, part, notes)
    return combined if rework_route(reviewer, feedback) == "edge" else combined & alpha


def prepare(out, job, patch, desc, settings, feedback, reviewer, stage, assembly=None):
    marker = job.parents[1] / "visual-edit.json"
    if not marker.exists():
        return
    version = read(marker)["version"]
    if version not in (VERSION, "klein4-local-v1"):
        raise ValueError("Unknown edit recipe")
    refs = read(SAMPLES / "workflow.json")["references"]
    if len(refs) != 4 or any(sha(SAMPLES / f) != v for f, v in refs.items()):
        raise ValueError("Reference image changed")
    info = dict(version=version, model=MODEL, references=refs)
    settings["visualEdit"] = info
    if version == VERSION and (reviewer or feedback):
        info["route"] = rework_settings(settings, reviewer, feedback,
                                        (job / "second-round.json").exists(), stage.name)
        if info["route"] == "full":
            # Keep the source-driven generation path. No previous master,
            # latent mask, or post-composite can reintroduce a rejected shape.
            return
    prior = prior_job(out, job, feedback, reviewer)
    if prior is None:
        return
    old = read(prior / "analysis.json")["settings"]
    if list(old["box"]) != list(settings["box"]):
        raise ValueError("Prior crop changed")
    stage.mkdir(parents=True, exist_ok=True)
    a = np.asarray(
        patch.getchannel("A").resize(
            (patch.width * 4, patch.height * 4), Image.Resampling.NEAREST
        )
    )
    mask = edit_mask(
        np.where(a > 0, 255, 0).astype(np.uint8),
        desc,
        feedback,
        reviewer,
        assembly,
        settings["box"],
        job.parents[1] / "input",
    )
    if not mask.any():
        raise ValueError("Missing local region")
    Image.fromarray(mask).save(stage / "region.png")
    info.update(
        previous=str(prior.relative_to(out)),
        priorHashes={k: sha(prior / (k + ".png")) for k in ("master", *MAPS)},
        mask=sha(stage / "region.png"),
        pixels=int(np.count_nonzero(mask)),
    )
    if "crate" in desc.lower() and any(
        "框架" in n["note"] for n in (reviewer or {}).values()
    ):
        settings["prompt"] = (
            "Raised solid timber corner posts and projecting rails form a proud frame around both recessed side panels. "
            "A closed lid, tight boards, fine wood pores. " + settings["prompt"]
        )


def graph(g, settings, stage, out, api):
    info = settings["visualEdit"]

    def node(key, kind, **inputs):
        g[key] = dict(class_type=kind, inputs=inputs)
        return [key, 0]

    def upload(key, im):
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        data = buf.getvalue()
        name = "uo_ref_" + hashlib.sha256(data).hexdigest()[:24] + ".png"
        loaded = api(
            "POST", "/upload/image", files={"image": (name, data, "image/png")}
        ).json()
        return node(key, "LoadImage", image=loaded["name"])

    local = "previous" in info
    if local:
        for k in list(g):
            if k not in (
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
            ):
                del g[k]
        master = Image.open(out / info["previous"] / "master.png").convert("RGB")
        target = upload("50", master)
        mask = Image.open(stage / "region.png").resize(
            master.size, Image.Resampling.BILINEAR
        )
        matte = node(
            "52", "ImageToMask", image=upload("51", mask.convert("RGB")), channel="red"
        )
    elif info.get("directInput"):
        mode = info["directInput"]
        if mode not in ("native", "realesrgan"):
            raise ValueError("Unsupported direct input")
        # Experiment only. No Z-Image nodes or first diffusion in either arm.
        for k in list(g):
            if k not in {"1","2","3","4","4b","5","6","7","8","18","30","31","32","33","34","35"}:
                del g[k]
        if mode == "native":
            g["8"]["inputs"].update(image=["5", 0], upscale_method="nearest-exact")
        target = ["8", 0]
    else:
        g["50"] = g.pop("17")
        target = ["50", 0]
    vae = node("53", "VAELoader", vae_name=VAE)
    model = node("54", "UNETLoader", unet_name=MODEL, weight_dtype="default")
    clip = node(
        "55",
        "CLIPLoader",
        clip_name="qwen_3_4b_fp8_mixed.safetensors",
        type="flux2",
        device="default",
    )
    prompt = (
        "Edit image 1 in place. Keep exact scale, silhouette, placement and white background. "
        "Images 2 through 5 are surface finish examples only. Transfer their material realism, "
        "not their shapes, colors or objects. " + settings["prompt"]
    )
    positive = node("56", "CLIPTextEncode", clip=clip, text=prompt)
    negative = node("57", "ConditioningZeroOut", conditioning=positive)
    latent = node("58", "VAEEncode", pixels=target, vae=vae)
    positive = node("59", "ReferenceLatent", conditioning=positive, latent=latent)
    for i, f in enumerate(info["references"]):
        ref = Image.open(SAMPLES / f).convert("RGBA")
        bg = Image.new("RGB", ref.size, "white")
        bg.paste(ref, mask=ref.getchannel("A"))
        bg = bg.resize(
            tuple(max(16, round(n / 16) * 16) for n in ref.size),
            Image.Resampling.LANCZOS,
        )
        k = 60 + i * 3
        encoded = node(str(k + 1), "VAEEncode", pixels=upload(str(k), bg), vae=vae)
        positive = node(
            str(k + 2), "ReferenceLatent", conditioning=positive, latent=encoded
        )
    if local:
        latent = node("72", "SetLatentNoiseMask", samples=latent, mask=matte)
    size = node("73", "GetImageSize", image=target)
    sampler = node("74", "KSamplerSelect", sampler_name="euler")
    total = 4 if local else info.get("scheduleSteps", 6)
    if total not in (4,5,6,8):
        raise ValueError("Unverified schedule")
    sigmas = node(
        "75", "Flux2Scheduler", steps=total, width=size, height=["73", 1]
    )
    if total > 4:
        node("76", "SplitSigmas", sigmas=sigmas, step=total-4)
        sigmas = ["76", 1]
    sample = node(
        "77",
        "SamplerCustom",
        model=model,
        noise_seed=settings["seed"],
        add_noise=True,
        cfg=1.0,
        positive=positive,
        negative=negative,
        sampler=sampler,
        sigmas=sigmas,
        latent_image=latent,
    )
    decoded = node("78", "VAEDecode", samples=sample, vae=vae)
    if local:
        node(
            "17",
            "ImageCompositeMasked",
            destination=target,
            source=decoded,
            mask=matte,
            x=0,
            y=0,
            resize_source=False,
        )
    else:
        g["17"] = g.pop("78")


def protect(stage, info, out):
    if "previous" not in info:
        return
    mask = np.asarray(Image.open(stage / "region.png")) > 0
    prior = out / info["previous"]
    changes = {}
    for key in MAPS:
        file = stage / (key + ".png")
        ref = prior / file.name
        if sha(ref) != info["priorHashes"][key]:
            raise ValueError("Changed prior channel")
        with Image.open(ref) as old, Image.open(file) as new:
            if old.mode != new.mode or old.size != new.size:
                raise ValueError("Incompatible patch")
            original = np.asarray(old)
            merged = np.array(new)
        merged[~mask] = original[~mask]
        tmp = file.with_suffix(".partial")
        Image.fromarray(merged).save(tmp, format="PNG")
        tmp.replace(file)
        saved = np.asarray(Image.open(file))
        if not np.array_equal(saved[~mask], original[~mask]):
            raise ValueError("Edit leaked outside mask")
        changes[key] = int(np.count_nonzero(saved != original))
    if not changes["albedo"] and info.get("version") != VERSION:
        raise ValueError("Empty visual edit")
    (stage / "region-check.json").write_text(
        json.dumps(dict(outsideChanged=0, changedSamples=changes))
    )
