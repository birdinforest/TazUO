"""Evidence for each explicit rejection and automatic correction, at the submitted version."""
import hashlib
import re
from pathlib import Path

import numpy as np
from PIL import Image

import uo_comfy_ids as batch


def rejected(code, decision):
    import uo_pc15
    pid = decision["project"]
    if not re.fullmatch(r"uo-(?:hd|failed)-[a-f0-9]{16}", pid):
        raise ValueError("Invalid review project")
    record = batch.read(batch.OUT / ".pc15" / (pid + ".json"))
    entry = record["items"][code]
    folder = Path(record["root"]) / entry["folder"]
    if not folder.resolve().is_relative_to(batch.OUT.resolve()):
        raise ValueError("Invalid rejection folder")
    _, paths, hashes, version, _ = uo_pc15.candidate(folder, code, {})
    if (version != entry["revision"] or version != decision["revision"]
            or hashes["original.png"] != decision["original"]):
        raise ValueError("Rejected candidate changed: " + code)
    return paths[code + "-albedo.png"]


def changes(before, after):
    # Ignore invisible RGB and single-level rounding. A visual verdict is still required.
    def pixels(path):
        with Image.open(path) as im:
            rgba = np.asarray(im.convert("RGBA"), dtype=np.int32)
        rgba[:, :, :3] = (rgba[:, :, :3] * rgba[:, :, 3:] + 127) // 255
        return rgba
    a, b = pixels(before), pixels(after)
    if a.shape != b.shape:
        raise ValueError("Rework canvas changed")
    delta = np.abs(a - b).max(axis=2)
    return dict(maxDelta=int(delta.max()), changedPixels=int((delta >= 3).sum()),
                visiblePixels=int((np.maximum(a[:,:,3], b[:,:,3]) > 0).sum()))


def evidence(root, unit, folder):
    """Recheck the original refusal even when the second review found a different defect."""
    result = {}
    for code in unit["ids"]:
        decision = unit.get("reviewer", {}).get(code)
        prior = [(root / t["folder"] / "sprites/4x" / (code + ".png"), t)
                 for t in unit.get("trials", []) if code in t["flags"]]
        if not decision and not prior:
            continue
        after = folder / "sprites/4x" / (code + ".png")
        before = rejected(code, decision) if decision else prior[0][0]
        note = decision["note"] if decision else ""
        goals = [s.strip() for s in re.split(r"[。！？；;\n]+", note) if s.strip()]
        if decision and not goals:
            goals.append("无笔记的人工拒绝。指出旧图相对原图的具体错误，并验证新图已修正。")
        for _, t in prior:
            flag = t["flags"][code]
            # Avoid feeding a previous checklist bookkeeping error back as a visual goal.
            if not decision or not flag.get("gateOnly"):
                goals.append(flag["reason"] + " " + flag.get("repair", ""))
        delta = changes(before, after)
        def negligible(stats):
            return stats["changedPixels"] < max(1, min(8, stats["visiblePixels"] // 100))
        repeated = negligible(delta) or any(negligible(changes(path, after)) for path, _ in prior)
        result[code] = dict(before=str(before), previousSHA=hashlib.sha256(before.read_bytes()).hexdigest(),
                            candidateSHA=hashlib.sha256(after.read_bytes()).hexdigest(),
                            goals=list(dict.fromkeys(goals)), difference=delta, repeated=repeated)
    return result


def enforce(unit, checks, flags, proof, receipts):
    """Fail closed even when the general visual reviewer simply says pass."""
    rows = {c["id"]: c for r in receipts for c in r.get("checks", [])}
    for code, item in checks.items():
        reason = []
        if item["status"] == "needs-revision":
            reason.append("技术检查未通过")
        if item["semantic"] == "revise":
            reason.append("本地语义检查要求返工")
        if (item.get("color") or {}).get("colorIssues"):
            reason.append("色彩超限")
        if code in proof:
            target = proof[code]
            row = rows.get(code, {})
            if target["candidateSHA"] != item["sha256"]:
                raise ValueError("Candidate changed during review")
            if target["repeated"]:
                reason.append("与被拒版本或未通过的返工版无有效像素差异")
            answers = row.get("corrections", [])
            if (len(answers) != len(target["goals"]) or
                    any(a.get("number") != i or a.get("result") != "resolved"
                        or not a.get("evidence", "").strip() for i,a in enumerate(answers,1))):
                reason.append("原问题未逐条确认解决")
                reason.extend(a.get("evidence","") for a in answers if a.get("result") != "resolved")
            if row.get("issue") != "pass" or row.get("style") != "match":
                reason.append("复验未确认质量及风格通过")
        if code in flags and flags[code]["issue"] == "uncertain" and (unit.get("reviewer") or unit.get("trials")):
            reason.append("复验仍不确定")
        if reason:
            flag = dict(flags.get(code, {}))
            if not flag:
                flag["gateOnly"] = True
            if flag.get("issue") in (None, "uncertain"):
                flag["issue"] = "detail"
            flag["reason"] = " · ".join(filter(None, [flag.get("reason"), *reason]))
            flag["repair"] = flag.get("repair") or "Rebuild the incorrect parts from the original, preserving the defining shape, material and exact local colors."
            flags[code] = flag


def report(dest, proof, receipts, flags):
    """Store the visual evidence alongside its immutable review sheet."""
    from html import escape
    if not proof:
        return
    checks = {x["id"]: x for receipt in receipts for x in receipt.get("checks", [])}
    pages = ['<!doctype html><html lang="zh"><meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width,initial-scale=1">',
             '<title>返工逐项复验</title><h1>返工逐项复验</h1>',
             '<p>三联图从左至右为原图、被拒稿、新稿。两联图为同批普通候选。</p>']
    for sheet in batch.read(dest / "index.json")["sheets"]:
        group = [c for c in sheet["ids"] if c in proof]
        if not group:
            continue
        src = escape(sheet["file"])
        pages.append(f'<a href="{src}"><img width="100%" src="{src}" alt="返工对照"></a>')
        for code in group:
            entry = proof[code]
            answers = checks.get(code, {}).get("corrections", [])
            reason = flags.get(code, {}).get("reason", "本轮单件检查通过，拼接组按整组结论处理")
            pages.append(f'<h2>{escape(code)}</h2><p>{escape(reason)}</p><ol>')
            for idx, goal in enumerate(entry["goals"]):
                answer = answers[idx] if idx < len(answers) else {}
                status = {"resolved":"已修正","unresolved":"未解决"}.get(answer.get("result"),"未确认")
                pages.append(f'<li>{escape(goal)}<p>{status} · {escape(answer.get("evidence","无证据"))}</p></li>')
            pages.append('</ol>')
    (dest / "corrections.html").write_text("\n".join(pages) + "</html>", encoding="utf-8")
