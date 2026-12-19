"""One stateless vision request per image. No model tools or file writes requested."""

import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from uo_sheets import read, save

MODEL = "gpt-6.3-astra"
PROMPT = """Inspect only the attached image. Do not call tools. Each labeled card shows one original game sprite (left) and its 4x redraw (right), same scale. Evaluate each ID independently. Flag wrong object or substituted variant, missing or extra parts, changed count, material, projected orientation or silhouette, broken connections, and lost defining details. Ignore ordinary resolution improvements. A scaffold may be a partial component. No guessing exact counts from noise. Only return JSON {"flags":[{"id":"four hex digits","issue":"identity|structure|projection|material|detail|uncertain","reason":"short visible evidence in Chinese"}]}. Use uncertain for genuinely inconclusive cases. Omit clear passes. At most one entry per ID. No prose."""
ISSUES = ["identity", "structure", "projection", "material", "detail", "uncertain"]
SCHEMA = {
    "type": "object",
    "properties": {
        "flags": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "issue": {"type": "string", "enum": ISSUES},
                    "reason": {"type": "string"},
                },
                "required": ["id", "issue", "reason"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["flags"],
    "additionalProperties": False,
}


def validate(reply, ids):
    flags = {}
    for item in reply["flags"]:
        code = item["id"].upper().removeprefix("0X")
        if (
            code not in ids
            or code in flags
            or item["issue"] not in ISSUES
            or not item["reason"].strip()
        ):
            raise ValueError(f"Bad review for {code}")
        flags[code] = {"issue": item["issue"], "reason": item["reason"]}
    return flags


def inspect_image(path, ids, receipt):
    key = hashlib.sha256(
        path.read_bytes() + json.dumps([MODEL, PROMPT, SCHEMA, ids]).encode()
    ).hexdigest()
    if receipt.exists():
        row = read(receipt)
        if row["key"] != key:
            raise ValueError(f"Changed image or prompt for {receipt}")
        return row
    with tempfile.TemporaryDirectory(prefix="uo-vision-") as tmp:
        temp = Path(tmp)
        img = temp / "comparison.png"
        shutil.copyfile(path, img)
        save(temp / "format.json", SCHEMA)
        cmd = [
            "codex",
            "exec",
            "--model",
            MODEL,
            "--no-subagents",
            "--ephemeral",
            "--ignore-user-config",
            "--skip-git-repo-check",
            "--sandbox",
            "read-only",
            "--json",
            "-c",
            'model_reasoning_effort="low"',
            "--output-schema",
            str(temp / "format.json"),
            "--image",
            str(img),
            "-",
        ]
        p = subprocess.run(
            cmd,
            check=False,
            cwd=tmp,
            input=PROMPT,
            text=True,
            capture_output=True,
            timeout=240,
        )
        events = [json.loads(s) for s in p.stdout.splitlines() if s.startswith("{")]
        if p.returncode or not events:
            raise RuntimeError(
                str(
                    [
                        e.get("message") or e.get("error")
                        for e in events
                        if "error" in e.get("type", "") or "failed" in e.get("type", "")
                    ]
                )[-450:]
                + p.stderr[-300:]
            )
        items = [e["item"] for e in events if e["type"] == "item.completed"]
        if any(i["type"] not in ("agent_message", "reasoning") for i in items):
            raise RuntimeError("Unexpected tool call in visual audit")
        output = next(i["text"] for i in items if i["type"] == "agent_message")
        usage = next(e["usage"] for e in events if e["type"] == "turn.completed")
        row = {
            "key": key,
            "model": MODEL,
            "ids": ids,
            "usage": usage,
            "flags": validate(json.loads(output), ids),
        }
        save(receipt, row)
        return row


def review(folder, mode, dest):
    index = read(folder / "index.json")
    dest.mkdir(exist_ok=True, parents=True)
    results = []
    for grid in index["sheets"]:
        jobs = (
            [(grid["file"], grid["ids"])]
            if mode == "grid"
            else [(c + ".png", [c]) for c in grid["ids"]]
        )
        for name, ids in jobs:
            path = folder / name
            if hashlib.sha256(path.read_bytes()).hexdigest() != index["sha256"][name]:
                raise ValueError(name)
            row = inspect_image(path, ids, dest / (path.stem + ".json"))
            results.append(row)
            print(mode, name, row["usage"], flush=True)
    return results


if __name__ == "__main__":
    import argparse

    cli = argparse.ArgumentParser()
    cli.add_argument("sheets", type=Path)
    args = cli.parse_args()
    rows = review(args.sheets, "grid", args.sheets.parent / "astra-grid")
    save(
        args.sheets.parent / "astra-flags.json",
        {c: f for row in rows for c, f in row["flags"].items()},
    )
