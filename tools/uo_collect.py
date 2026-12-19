"""Collect a completed, immutable PC26 run on T5 with verified file copies."""

import argparse
import hashlib
import time
from pathlib import Path

from art_storage import ensure_art_dir
from uo_comfy_ids import OUT, read, write


def collect(source, wait):
    stop = time.monotonic() + wait
    while True:
        state = read(source / "status.json")
        if state["stage"] == "ready":
            break
        if state["stage"] == "failed":
            raise RuntimeError(state)
        if time.monotonic() >= stop:
            raise TimeoutError(state)
        time.sleep(5)
    ids = state["ids"]
    tag = hashlib.sha256(",".join(ids).encode()).hexdigest()[:10]
    root = ensure_art_dir(OUT / f"{ids[0]}-{ids[-1]}-{tag}-{source.name}")
    files = {}
    for original in source.rglob("*"):
        if original.name.startswith("._") or not original.is_file():
            continue
        if original.is_symlink():
            raise ValueError(original)
        rel = original.relative_to(source)
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        data = original.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        if target.exists() and target.read_bytes() != data:
            raise ValueError(f"Refusing to replace {target}")
        if not target.exists():
            target.write_bytes(data)
        if hashlib.sha256(target.read_bytes()).hexdigest() != sha:
            raise OSError(target)
        files[rel.as_posix()] = sha
    write(root / "transfer.json", files)
    return root


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("--wait", type=int, default=0)
    args = parser.parse_args()
    print(collect(args.source, args.wait))
