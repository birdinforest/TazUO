"""Benchmark equal cards vs sheets with stateless, read-only Astra requests."""

import argparse
import hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image
from uo_astra_review import MODEL, inspect_image
from uo_sheets import build, read, save

# Prespecified wrong file bindings. Labels are never sent to the reviewer.
SWAPS = {
    "12A7": "12AA",
    "12A9": "13A6",
    "12AA": "1368",
    "12B1": "12B2",
    "12B2": "12B1",
    "1368": "136A",
    "136A": "1368",
    "136C": "13BB",
    "13A6": "12B1",
    "13BB": "13A6",
}


def counts(results):
    values = {
        k: sum(x["usage"].get(k, 0) for x in results)
        for k in (
            "input_tokens",
            "cached_input_tokens",
            "cache_write_input_tokens",
            "output_tokens",
            "reasoning_output_tokens",
        )
    }
    values.update(
        requests=len(results),
        total=values["input_tokens"] + values["output_tokens"],
        uncachedInputs=values["input_tokens"] - values["cached_input_tokens"],
    )
    values["flags"] = {k: v for x in results for k, v in x["flags"].items()}
    values["unflagged"] = sorted(
        {c for row in results for c in row["ids"]} - values["flags"].keys()
    )
    return values


def score(result, known):
    if not known:
        return
    misses = sorted(
        c
        for c in known
        if result["flags"].get(c, {}).get("issue", "uncertain") == "uncertain"
    )
    result.update(
        missed=misses,
        n=len(known),
        missRate=len(misses) / len(known),
        noAlertRate=len(result["unflagged"]) / len(known),
    )
    # A generic warning may refer to another defect. Report this stricter proxy separately.
    result["noIdentityStructureOrProjection"] = sorted(
        c
        for c in known
        if result["flags"].get(c, {}).get("issue")
        not in ("identity", "structure", "projection")
    )


def verify_cards(folder, index):
    seen = []
    for group in index["sheets"]:
        with Image.open(folder / group["file"]) as grid:
            for i, c in enumerate(group["ids"]):
                seen.append(c)
                with Image.open(folder / (c + ".png")) as card:
                    w, h = card.size
                    n = grid.width // w
                    x, y = i % n * w, i // n * h
                    if grid.crop((x, y, x + w, y + h)).tobytes() != card.tobytes():
                        raise ValueError("Grid content differs " + c)
    if sorted(seen) != sorted(SWAPS):
        raise ValueError("Unexpected benchmark population")


def benchmark(root, workers, prices=None):
    # Never contaminate the production batch with deliberately mismatched images.
    out = root / "benchmark"
    out.mkdir(exist_ok=True)
    items = read(root / "sprites/report.json")["ids"]
    if set(items) != set(SWAPS):
        raise ValueError("Expected the first ten")
    mapping = {k: root / "sprites/4x" / (v + ".png") for k, v in SWAPS.items()}
    save(out / "control-bindings.json", SWAPS)
    challenge = build(root, "benchmark/controls", mapping)
    todo = []
    for label, folder in [("real", root / "sheets"), ("swapped", challenge)]:
        index = read(folder / "index.json")
        verify_cards(folder, index)
        for j, g in enumerate(index["sheets"]):
            block = [("single", c + ".png", [c]) for c in g["ids"]]
            grid = ("grid", g["file"], g["ids"])
            block.insert(0 if j % 2 else len(block), grid)
            for mode, f, ids in block:
                path = folder / f
                if hashlib.sha256(path.read_bytes()).hexdigest() != index["sha256"][f]:
                    raise ValueError(f)
                target = out / label / mode / (path.stem + ".json")
                target.parent.mkdir(exist_ok=True, parents=True)
                todo.append((label, mode, path, ids, target))

    def call(job):
        label, mode, path, ids, target = job
        row = inspect_image(path, ids, target)
        print(label, mode, ids, row["usage"]["input_tokens"], flush=True)
        return row

    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(call, todo))
    summary = {"model": MODEL, "pricePerMillion": prices, "cases": {}}
    for scenario in ["real", "swapped"]:
        subset = {}
        for method in ["single", "grid"]:
            rows = [
                r
                for job, r in zip(todo, results, strict=True)
                if job[:2] == (scenario, method)
            ]
            s = counts(rows)
            if prices:
                if s["cache_write_input_tokens"]:
                    raise ValueError("Separate cache-write price required")
                s["estimatedCost"] = (
                    s["uncachedInputs"] * prices[0]
                    + s["cached_input_tokens"] * prices[1]
                    + s["output_tokens"] * prices[2]
                ) / 1e6
            score(s, SWAPS if scenario == "swapped" else None)
            subset[method] = s
        subset["totalSavingsFraction"] = (
            1 - subset["grid"]["total"] / subset["single"]["total"]
        )
        summary["cases"][scenario] = subset
    save(out / "metrics.json", summary)
    save(out / "production-flags.json", summary["cases"]["real"]["grid"]["flags"])
    return summary


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("root", type=Path)
    cli.add_argument("--workers", type=int, choices=(1, 2, 3), default=2)
    cli.add_argument(
        "--prices", type=float, nargs=3, metavar=("INPUT", "CACHED", "OUTPUT")
    )
    opts = cli.parse_args()
    benchmark(opts.root, opts.workers, opts.prices)
