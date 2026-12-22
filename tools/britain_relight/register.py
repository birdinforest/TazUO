"""Register only an explicitly approved batch, pinned to its reviewed asset digest."""

import argparse
import hashlib
import json
from pathlib import Path

from generate import ROOT, ensure_art_dir, sha, write
import hd_static_queue as hd


def register(folder, approved):
    folder = ensure_art_dir(folder)
    record = json.loads((folder / "record.json").read_bytes())
    src = folder / "candidate"
    rows = record["items"]
    fingerprint = hashlib.sha256(
        json.dumps([r["sha256"] for r in rows], sort_keys=True).encode()
    ).hexdigest()
    if not fingerprint == approved == record["assetsSHA"] or (
        "manifestSHA" in record
        and sha((src / "world-statics.json").read_bytes()) != record["manifestSHA"]
    ):
        raise ValueError("Review digest mismatch")
    tiles = {
        f"{t['graphic']:04X}": t
        for t in hd.read_json(src / "world-statics.json")["tiles"]
    }
    if any(tiles.get(r["id"]) != r["tile"] for r in rows):
        raise ValueError("Manifest tile mismatch")
    names = {
        r["graphic"]: r["name"]
        for r in hd.read_json(ROOT / "art/item/britain-hd-inventory/inventory.json")[
            "scans"
        ]["base"]["city"]["rows"]
        if r["kind"] == "static"
    }
    if len(tiles) != len(rows) or set(tiles) != {r["id"] for r in rows}:
        raise ValueError("Batch membership changed")
    jobs = []
    for r in rows:
        c = r["id"]
        if any(sha((src / n).read_bytes()) != h for n, h in r["sha256"].items()):
            raise ValueError(c)
        channels = {n.split("-")[1][:-4]: {"sha256": h} for n, h in r["sha256"].items()}
        item = dict(tiles[c], name=names[c], hex=c, channels=channels, worldStatic=True)
        if int(c, 16) in hd.load_authored():
            if any(
                not (p / n).exists() or sha((p / n).read_bytes()) != h
                for p in hd._runtime_packs().values()
                for n, h in r["sha256"].items()
            ):
                raise ValueError("Different registration: " + c)
        else:
            jobs.append((item, {n: src / n for n in r["sha256"]}))
    for item, paths in jobs:
        print(hd.register_published(item, paths), flush=True)
    for r in rows:
        c = r["id"]
        for pack in hd._runtime_packs().values():
            if any(sha((pack / n).read_bytes()) != h for n, h in r["sha256"].items()):
                raise ValueError(c)
            if (
                sum(
                    t["graphic"] == int(c, 16)
                    for t in hd.read_json(pack / "world-statics.json")["tiles"]
                )
                != 1
            ):
                raise ValueError(c)
        write(
            folder / r.get("group", c) / f"{c}-meta.json",
            {
                "id": c,
                "status": "reviewed",
                "quality": "high",
                "runtime_imported": True,
                "sha256": r["sha256"],
            },
        )
    record.update(status="registered", packs=list(hd._runtime_packs()))
    write(folder / "record.json", record)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--approved-sha", required=True)
    args = parser.parse_args()
    register(args.folder.absolute(), args.approved_sha)
