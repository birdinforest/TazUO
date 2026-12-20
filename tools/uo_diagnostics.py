"""Read-only diagnostics for agents. Never submit a model or generation request."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import art_storage
import requests
import uo_comfy_ids as batch
from uo_comfy_ids import read


def storage():
    index = read(art_storage.ART / "storage.json")
    root = Path(index["externalArt"])
    art_storage._check_volume(root, index["volumeUUID"])
    if not batch.OUT.resolve().is_relative_to(root) or not os.access(
        batch.OUT, os.W_OK
    ):
        raise OSError("Check T5 output mapping or permissions")
    return {
        "root": str(batch.OUT),
        "freeGiB": round(shutil.disk_usage(root).free / 2**30, 1),
    }


def doctor():
    results = {}
    errors = {}

    def check(key, probe):
        try:
            results[key] = probe()
        except (
            OSError,
            ValueError,
            RuntimeError,
            KeyError,
            subprocess.SubprocessError,
        ) as exc:
            errors[key] = str(exc)[:300]

    def get(route):
        response = requests.get(batch.URL + route, timeout=(3, 5))
        response.raise_for_status()
        return response.json()

    def login():
        subprocess.run(
            ["codex", "login", "status"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=10,
            check=True,
        )
        return "signed-in"

    def nodes():
        names = [
            "UOMulExtract",
            "UOLocalDescribe",
            "UOLocalSemantic",
            "UOSpriteMaterialPaletteV5", "UORoundGuide",
            "GrowMask", "MaskToImage", "ImageScaleToTotalPixels",
            "ImageToMask", "Canny", "ImageCompositeMasked",
            "ReferenceLatent", "SetLatentNoiseMask", "Flux2Scheduler", "SamplerCustom",
            "SplitSigmas", "KSamplerSelect",
        ]
        missing = [n for n in names if n not in get("/object_info/" + n)]
        if missing:
            raise RuntimeError("Missing nodes: " + str(missing))
        import uo_reference_edit as edit
        for family, filename in (("diffusion_models", edit.MODEL), ("vae", edit.VAE),
                                 ("text_encoders", "qwen_3_4b_fp8_mixed.safetensors")):
            if filename not in get("/models/" + family):
                raise RuntimeError("Missing " + filename)
        return names

    check("storage", storage)
    check(
        "inventory",
        lambda: {
            k: v
            for k, v in batch.inventory()[2].items()
            if k in ("scope", "pending", "total")
        },
    )
    check("codex", login)
    check(
        "comfyQueue",
        lambda: {
            k: len(v)
            for k, v in get("/queue").items()
            if k in ("queue_running", "queue_pending")
        },
    )
    if "comfyQueue" in results:
        check("nodes", nodes)
    return {
        "ok": not errors,
        "python": sys.executable,
        "checks": results,
        "errors": errors,
    }


def diagnose(root, code):
    code = code.upper().removeprefix("0X")
    if not re.fullmatch(r"[0-9A-F]{4}", code):
        raise ValueError("Expected four hexadecimal digits")
    output = {"root": str(root), "id": code, "files": [], "jobs": []}
    paths = []
    if (root / "queue.json").is_file():
        state = read(root / "queue.json")
        key = next((k for k, v in state["units"].items() if code in v["ids"]), None)
        if key is None:
            raise ValueError("ID outside queue")
        unit = state["units"][key]
        output.update(
            unit=unit,
            blocked=state["blocked"].get(unit["category"]),
            paused=state["summary"].get("paused"),
        )
        wave = unit.get("wave")
        if wave:
            base = root / f"batch-{wave:04d}"
            paths = [base / "units" / key / stage for stage in ("", "repair", "repair-2")]
            for sub in ("source", "repair"):
                if sub in unit:
                    candidate = root / unit[sub]
                    if not candidate.resolve().is_relative_to(root.resolve()):
                        raise ValueError("Unexpected unit path")
                    paths.append(candidate)
        else:
            base = None
    else:
        if code not in read(root / "status.json")["ids"]:
            raise ValueError("ID outside batch")
        base = root / "production"
        paths = [root, base / "repair"]
    if base:
        for stage in ("initial", "recheck", "recheck-2"):
            flags = base / stage / "production-flags.json"
            if flags.exists():
                output[stage] = read(flags).get(code)
    for folder in dict.fromkeys(paths):
        if not folder.is_dir():
            continue
        for rel in (
            "status.json",
            "sprites/report.json",
            "sprites/windows-extraction.json",
            "sprites-semantic-windows-v3/report.json",
        ):
            p = folder / rel
            if not p.exists():
                continue
            row = read(p)
            output["files"].append(
                {
                    "path": str(p),
                    "stage": row.get("stage"),
                    "error": row.get("error") or row.get("errors"),
                    "warnings": row.get("checks", {}).get(code, {}).get("warnings"),
                    "action": row.get("items", {}).get(code, {}).get("action"),
                }
            )
        for job in sorted((folder / "sprites/jobs").glob("*")):
            if code not in job.name.split("-"):
                continue
            for attempt in sorted(job.glob("attempt-*")):
                receipt = attempt / "receipt.json"
                output["jobs"].append(
                    {
                        "path": str(attempt),
                        "prompt_id": read(receipt).get("prompt_id")
                        if receipt.is_file()
                        else None,
                        "analysis": (attempt / "analysis.json").is_file(),
                        "patchCheck": read(attempt / "region-check.json")
                        if (attempt / "region-check.json").exists() else None,
                    }
                )
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, nargs="?")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--queue", action="store_true")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--doctor", action="store_true")
    mode.add_argument("--debug", metavar="ID")
    args = parser.parse_args()
    try:
        if args.doctor:
            result = doctor()
        else:
            if not args.run or (args.limit is not None and args.limit < 1):
                parser.error(
                    "Supply an ID list or batch directory and a positive limit"
                )
            root = args.run
            if root.is_file():
                ids = batch.parse_ids(root)[: args.limit]
                digest = hashlib.sha256(",".join(ids).encode()).hexdigest()
                name = (
                    "queue-" + digest[:16]
                    if args.queue or len(ids) > 10 or (batch.OUT / ("queue-" + digest[:16])).is_dir()
                    else f"{ids[0]}-{ids[-1]}-{digest[:10]}-production"
                )
                pointer = batch.OUT / (".review-queue-" + digest[:16] + ".json")
                if pointer.exists():
                    name = batch.read(pointer)["queue"]
                root = batch.OUT / name
            result = diagnose(root, args.debug)
    except (ValueError, OSError, KeyError) as exc:
        result = {"ok": False, "error": str(exc)[:400]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok", True) else 1


if __name__ == "__main__":
    sys.exit(main())
