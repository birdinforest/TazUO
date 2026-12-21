"""Publish one frozen production run to PC15 and apply its explicit review decisions."""

import argparse
import fcntl
import hashlib
import html
import io
import json
import os
import plistlib
import re
import subprocess
import sys
import tarfile
import time
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from urllib.parse import unquote, urlsplit
from uuid import uuid4

import hd_static_queue as registry
from uo_astra_review import WORKFLOW
from art_storage import ensure_art_dir
from PIL import Image
from uo_comfy_ids import OUT, ROOT, read, write

HOME = "https://forrrest-pc-15.tail3cfc72.ts.net:8443"
BASE = "/srv/homelab/art-manager"
SSH = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", "pc15-ts"]
WSL = "wsl -d homelab-docker -u arm-svc -e "
CHANNELS = {
    "albedo": "高清底色",
    "normal": "法线",
    "roughness": "粗糙度",
    "ao": "环境遮蔽",
    "faces": "分面",
}
LOCAL = OUT / ".pc15"
LINKS = re.compile(r"""(?:src|href)=["']([^"']+)["']""")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def remote(script):
    setup = f"import sys,json,os\nfrom pathlib import Path\nbase=Path('{BASE}')\nsys.path.insert(0,str(base/'app'))\n"
    result = subprocess.run(
        SSH + [WSL + "python3 -B -"],
        input=(setup + script).encode(),
        stdout=subprocess.PIPE,
        timeout=180,
        check=True,
    )
    return json.loads(result.stdout)


def files_for(root, *, failure=False):
    if (root / "queue.json").exists():
        state = read(root / "queue.json")
        if state["summary"].get("phase") != "done" or state["summary"].get("active"):
            raise ValueError("Queue has not completed review")
        for unit in state["units"].values():
            if unit["stage"] != ("repair-failed" if failure else "manual-review"):
                continue
            if not failure and unit.get("reviewer") and unit.get("acceptance") != "verified":
                raise ValueError("Unverified rework cannot enter review: " + ",".join(unit["ids"]))
            for code in unit["ids"]:
                revised = code in unit.get("revised", {})
                folder = root / unit["source"]
                selected = root / unit["repair"] if revised else folder
                if unit.get("selected") and selected != root / unit["selected"]:
                    raise ValueError("Mismatched selected trial: " + code)
                check = unit["revised" if revised else "original"][code]
                yield (
                    code,
                    folder,
                    selected,
                    unit.get("outstanding", {}).get(code),
                    check,
                )
    else:
        if failure:
            raise ValueError("Failure publication requires a production queue")
        result = read(root / "production/result.json")
        for code in read(root / "status.json")["ids"]:
            folder = root / "production/repair" if code in result["repairIds"] else root
            yield code, root, folder, result["astraOutstanding"].get(code), {}


def candidate(folder, code, check):
    src = folder / "sprites"
    row = read(src / "report.json")["checks"][code]
    meta = read(src / "input/metadata.json")[code]
    paths = {"original.png": src / "input" / (code + ".png")}
    hashes = {"original.png": digest(paths["original.png"].read_bytes())}
    if check and (
        check["source"] != hashes["original.png"] or check["sha256"] != row["sha256"]
    ):
        raise ValueError("Changed queue asset " + code)
    width, height = meta["sourceSize"]
    channels = {}
    for role in CHANNELS:
        name = f"{code}-{role}.png"
        path = src / "4x" / (code + ".png" if role == "albedo" else name)
        expected = row["sha256"] if role == "albedo" else row["channels"][role]
        if digest(path.read_bytes()) != expected:
            raise ValueError("Changed channel " + name)
        with Image.open(path) as im:
            if im.size != (4 * width, 4 * height) or im.mode != {
                "albedo": "RGBA",
                "normal": "RGB",
            }.get(role, "L"):
                raise ValueError("Invalid 4x channel " + name)
            im.verify()
        paths[name] = path
        hashes[name] = expected
        channels[role] = {"sha256": expected}
    item = dict(
        hex=code,
        name=meta["name"],
        material=row["material"],
        width=width,
        height=height,
        worldStatic=True,
        channels=channels,
    )
    revision = digest(json.dumps([item, hashes], sort_keys=True).encode())
    warnings = list(row["warnings"])
    if row.get("color") and not row["color"]["colorIssues"]:
        from uo_detail_check import color_label
        warnings.append(color_label(row["color"]))
    return item, paths, hashes, revision, warnings


def reports(base, prefix, files):
    base = base.resolve()
    pages = []
    for path in sorted(base.rglob("*.html")):
        if path.is_symlink() or not path.resolve().is_relative_to(base):
            raise ValueError(path)
        relative = prefix + path.relative_to(base).as_posix()
        pages.append(relative)
        markup = path.read_text()
        for ref in set(LINKS.findall(markup)):
            url = urlsplit(html.unescape(ref))
            if url.scheme or url.netloc or not url.path:
                continue
            dep = (path.parent / unquote(url.path)).resolve()
            if not dep.is_relative_to(base) or dep.suffix.lower() not in (
                ".png",
                ".json",
                ".html",
                ".jpg",
                ".gif",
                ".webp",
            ):
                raise ValueError("Unexpected report reference " + ref[:90])
            if not dep.is_file():
                if not prefix.startswith("history/"):
                    raise FileNotFoundError(dep)
                markup = markup.replace(
                    'href="' + ref + '"', 'title="历史附件缺失" aria-disabled="true"'
                )
                markup += "<p>历史附件缺失 · " + html.escape(ref) + "</p>"
                continue
            files[".reports/" + prefix + dep.relative_to(base).as_posix()] = dep
        files[".reports/" + relative] = markup.encode()
    return pages


def index(pages, grids, note):
    def link(path):
        return (
            '<li><a href="'
            + html.escape(path, quote=True)
            + '">'
            + html.escape(path)
            + "</a></li>"
        )

    return (
        """<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>UO · 高清素材报告</title><style>body{font:16px/1.6 system-ui;margin:4vw auto;padding:0 16px;max-width:960px;color:#203342;background:#f5f7f8}li{padding:8px 0;border-bottom:1px solid #d3dedf;overflow-wrap:anywhere}a{color:#00645d}ul{padding:0;list-style:none}input{width:100%;font:inherit;padding:8px;box-sizing:border-box}summary{font-weight:600;padding:10px 0}</style>
<h1>高清素材报告</h1><p>"""
        + html.escape(note)
        + "</p><h2>合图与审核回执</h2><ul>"
        + "".join(map(link, grids))
        + "</ul><h2>HTML 报告 · "
        + str(len(pages))
        + '</h2><input placeholder="搜索 Graphic、批次或 repair" type="search"><ul id="list">'
        + "".join(map(link, pages))
        + """</ul><script>document.querySelector('input').oninput=e=>{
for(let li of document.querySelectorAll('#list li'))li.hidden=!li.textContent.toLowerCase().includes(e.target.value.toLowerCase())}</script></html>"""
    ).encode()


def generation_info(folder, code, repaired):
    src = folder / "sprites"
    groups = read(src / "report.json").get("groups", {})
    key = next((k for k, v in groups.items() if code in v["pieces"]), code)
    job = src / "jobs" / key
    audit = read(job / "detail.json") if (job / "detail.json").exists() else {}
    attempt = audit.get("selected")
    settings = audit["attempts"][attempt - 1]["settings"] if attempt else {}
    receipt = read(job / "receipt.json") if (job / "receipt.json").exists() else {}
    stamp = receipt.get("completedAtMs")
    phase = "材质复测" if audit.get("previousAttempt") else ("返工 2" if folder.name == "repair-2" else "返工" if repaired else "首轮")
    result = dict(stage=phase, attempt=attempt,
                  profile=settings.get("profile"), promptId=receipt.get("prompt_id"))
    if settings.get("visualEdit"):
        result["profile"] = settings["visualEdit"]["version"]
        result["model"] = settings["visualEdit"]["model"]
        if "previous" in settings["visualEdit"]:
            result["stage"] += " · 局部重绘"
    if stamp:
        result["generatedAt"] = melbourne_time(stamp)
    else:
        # Legacy bundles may lack execution history. Never use PC15 upload time.
        path = src / "4x" / (code + ".png")
        result["fileTime"] = melbourne_time(path.stat().st_mtime_ns // 1000000)
    return result


def melbourne_time(ms):
    return datetime.fromtimestamp(ms / 1000, ZoneInfo("Australia/Melbourne")).isoformat(timespec="seconds")


def build(root, history=False, *, version=None, failure=False):
    if failure and version:
        raise ValueError("No approval override on failure evidence")
    material_only = (root / "production/result.json").exists() and read(root / "production/result.json").get("materialOnly")
    generation = {}
    units = {c: u for u in read(root / "queue.json")["units"].values() for c in u["ids"]} if (root / "queue.json").exists() else {}
    files, items, local = {}, {}, {}
    pages = reports(root, "run/", files)
    grids = []
    for path in sorted(root.rglob("*")):
        if path.is_file() and (
            path.name
            in {
                "queue.json",
                "result.json",
                "production-flags.json",
                "surface-flags.json",
                "repair-targets.json",
                "correction-goals.json",
                "combined-flags.json",
                "region-check.json",
                "region.png",
            }
            or re.fullmatch("batch-[0-9]+[.](png|json)", path.name)
        ):
            rel = "run/" + path.relative_to(root).as_posix()
            grids.append(rel)
            files[".reports/" + rel] = path
    for code, first, selected, flag, check in files_for(root, failure=failure):
        if not re.fullmatch("[0-9A-F]{4}", code) or code in items:
            raise ValueError(code)
        if not failure and (selected / "sprites/reviewer.json").is_file() and read(selected / "sprites/reviewer.json") and units.get(code, {}).get("acceptance") != "verified":
            raise ValueError("Missing review gate for " + code)
        item, paths, hashes, revision, warnings = candidate(selected, code, check)
        links = []
        unit = units.get(code, {})
        folders = [root / t["folder"] for t in unit.get("trials", [])]
        if not folders:
            folders = [first] if first == selected else [first, selected]
        for trial_number, folder in enumerate(folders):
            stage = ("初稿" if not trial_number else f"返工 {trial_number}") + ("（选用）" if folder == selected else "")
            if not unit.get("trials"):
                stage = "返工" if trial_number else "初稿"
            for title, sub in [
                ("技术", "sprites"),
                ("语义", "sprites-semantic-windows-v3"),
            ]:
                page = (
                    "run/" + (folder / sub / "review.html").relative_to(root).as_posix()
                )
                if page in pages:
                    links.append(dict(label=stage + title, path=page))
        if unit.get("wave"):
            for sub, label in (("initial", "首轮"), ("recheck", "返工 1"), ("recheck-2", "返工 2")):
                base = f"run/batch-{unit['wave']:04d}/{sub}/"
                if base+"corrections.html" in pages and code in read(root/base[4:]/"correction-goals.json"):
                    links.append(dict(label=label+"逐项复验", path=base+"corrections.html"))
        if not links:
            raise ValueError("No reports for " + code)
        notes = ["返工候选" if selected != first else "首轮候选", *warnings]
        if unit.get("quarantined"):
            notes.insert(0, "质量隔离，未通过自动检查，仅供人工核查")
        if material_only:
            notes[0] = "材质复测，未重新扩散或运行 Astra"
            for link in links:
                link["label"] = "去白边与清晰度对照"
        if check.get("semantic"):
            notes.append("本地语义 " + check["semantic"])
        if flag:
            notes.extend([flag["reason"], flag.get("repair", "")])
        note_path = selected / "sprites/reviewer.json"
        instruction = (read(note_path).get(code) if note_path.exists() else None) or unit.get("reviewer", {}).get(code)
        if instruction:
            note_version = instruction.get("inheritedRevision", instruction["revision"])
            source = "沿用此前拒绝笔记" if instruction.get("inheritedFrom") else "本轮拒绝笔记"
            notes.append(source + "（" + note_version[:8] + "）" + (instruction["note"] or "未填写，按整件重绘"))
        if failure:
            notes.insert(0, "自动复验未通过 · " + unit["failureReason"])
        images = [dict(label="原图", file="original.png", pixelated=True)]
        images.extend(
            dict(label=label, file=f"{code}-{role}.png")
            for role, label in CHANNELS.items()
        )
        meta = dict(
            item,
            id=code,
            status="pending",
            note=" · ".join(filter(None, notes)),
            images=images,
        )
        files[f"statics/{code}/meta.json"] = json.dumps(
            meta, ensure_ascii=False
        ).encode()
        for name, path in paths.items():
            files[f"statics/{code}/{name}"] = path
        generation[code] = generation_info(selected, code, first != selected)
        items[code] = dict(revision=revision, hashes=hashes, reports=links)
        if failure:
            items[code].update(failureReason=unit["failureReason"], reviewNote=(instruction or {}).get("note", ""))
        local[code] = dict(
            revision=revision, folder=selected.relative_to(root).as_posix()
        )
    # Read-only comparisons share the source project's report index, never its decisions.
    for trial in sorted(OUT.glob("blind-*/protocol.json")):
        if (trial.parent/"comparison.html").is_file() and read(trial).get("source")==root.name:
            pages[:0] = reports(trial.parent, trial.parent.name+"/", files)
    if history:
        for d in sorted(OUT.iterdir()):
            if (
                d.is_dir()
                and d != root
                and not d.name.startswith(".")
                and d.name != "engine" and not d.name.startswith("blind-")
            ):
                pages.extend(reports(d, "history/" + d.name + "/", files))
        old = ROOT / "art/item/britain-city-production/review-project"
        if old.is_dir():
            pages.extend(reports(old, "history/city/", files))
        order = ROOT / "art/item/britain-city-production/order"
        if order.is_dir():
            pages.extend(reports(order, "history/order/", files))
    note = f"本轮 {len(items)} 件可审核。历史报告仅供对照，审核请返回项目卡片。"
    if failure:
        note = f"本轮 {len(items)} 件修复失败。请在项目卡片中人工审核。下方报告保留整批生成证据。"
    files[".reports/index.html"] = index(pages, grids, note)
    bundle = dict(items=items, pages=len(pages), source=root.name, workflow=WORKFLOW["name"], generation=generation)
    if failure:
        bundle["uoFailure"] = True
    files[".uo.json"] = json.dumps(bundle, sort_keys=True).encode()
    pid = (
        ("uo-failed-" if failure else "uo-hd-") + digest(json.dumps([root.name, items], sort_keys=True).encode())[:16]
    )
    record = dict(root=str(root), items=local, pages=len(pages))
    receipt = LOCAL / (pid + ".json")
    if failure:
        record["uoFailure"] = True
        return pid, files, record
    if version is None and receipt.is_file():
        version = read(receipt).get("reviewVersion")
    if version:
        if any(units.get(c, {}).get("reviewer") for c in items):
            raise ValueError("Changed rework requires fresh verification")
        from uo_review_revision import overlay
        overlay(root, version, files, bundle, local)
        record["reviewVersion"] = version
    return pid, files, record


def upload(files, pid, title, *, expected=None):
    stage = f"{BASE}/projects/.upload-{uuid4().hex}"
    subprocess.run(SSH + [WSL + "mkdir " + stage], check=True)
    manifest = {}
    try:
        with subprocess.Popen(
            SSH + [WSL + "tar -C " + stage + " -xf -"], stdin=subprocess.PIPE
        ) as proc:
            with proc.stdin, tarfile.open(fileobj=proc.stdin, mode="w|") as tar:
                for name, source in files.items():
                    if Path(name).is_absolute() or ".." in Path(name).parts:
                        raise ValueError(name)
                    data = source if isinstance(source, bytes) else source.read_bytes()
                    manifest[name] = digest(data)
                    info = tarfile.TarInfo(name)
                    info.size = len(data)
                    info.mtime = int(time.time())
                    tar.addfile(info, io.BytesIO(data))
            if proc.wait():
                raise RuntimeError("PC15 transfer failed")
        return remote(f"""
from arm import store
from arm.uo_review import atomic, read
import hashlib,shutil
stage=Path({stage!r})
pid={pid!r}
root=base/'projects'/pid
for name,expected in {manifest!r}.items():
    if hashlib.sha256((stage/name).read_bytes()).hexdigest()!=expected:
        raise ValueError(name)
bundle=read(stage/'.uo.json')
failed=bool(bundle.get('uoFailure'))
if failed!=pid.startswith('uo-failed-') or (failed and {expected is not None!r}):
    raise ValueError('Wrong failure project mode')
if failed:
    from arm import uo_review
    if not getattr(uo_review,'SUPPORTS_UO_FAILURE',False):
        raise ValueError('PC15 requires read-only UO failure support')
doc=store.load_document()
old=next((p for p in doc['projects'] if p['id']==pid),None)
if old and (old['root']!=str(root) or not old.get('uoReview') or bool(old.get('uoFailure'))!=failed):
    raise ValueError('Project ID conflict')
expected={expected!r}
if expected is not None:
    from arm import catalog
    import ctypes
    if not old or not root.is_dir():
        raise ValueError('Missing project')
    previous=read(root/'.uo.json')
    def revisions(doc):
        return dict((k,r['revision']) for k,r in doc['items'].items())
    if previous['source']!=bundle['source'] or previous['pages']!=bundle['pages'] or expected.keys()!=bundle['items'].keys():
        raise ValueError('Wrong source or page set')
    if revisions(previous)!=revisions(bundle):
        if revisions(previous)!=expected:
            raise ValueError('Stale revision')
        for c in expected:
            if previous['items'][c]['hashes']['original.png']!=bundle['items'][c]['hashes']['original.png']:
                raise ValueError('Wrong original')
        def untouched(project):
            return not any((project/name).exists() and read(project/name)
                           for name in ('.notes.json','.applied.json','.decisions.json'))
        if not untouched(root):
            raise ValueError('Review changes exist')
        # Preserve every published report byte and archive the entire old project.
        shutil.rmtree(stage/'.reports')
        shutil.copytree(root/'.reports',stage/'.reports',copy_function=os.link)
        for name in ['.applied.json','.decisions.json']:
            atomic(stage/name,{{}})
        backup=root.with_name('.prior-'+pid+'-'+stage.name.split('-')[-1])
        stage.rename(backup)
        exchange=ctypes.CDLL(None,use_errno=True).renameat2
        def swap():
            if exchange(-100,os.fsencode(root),-100,os.fsencode(backup),2):
                raise OSError(ctypes.get_errno(),'Project exchange failed')
        if not untouched(root):
            raise ValueError('Review started')
        swap()
        if not untouched(backup):
            swap()
            raise ValueError('Concurrent review')
    catalog.refresh_grouped(old)
elif root.exists():
    previous=read(root/'.uo.json')
    if previous['items']!=bundle['items'] or previous['source']!=bundle['source']:
        raise ValueError('Cannot replace published project')
    if bundle['pages']>previous['pages']:
        # Extend historical reports without replacing any card or decision.
        for path in (stage/'.reports').rglob('*'):
            if path.is_file() and path != stage/'.reports/index.html':
                target=root/path.relative_to(stage)
                if not target.exists():
                    target.parent.mkdir(exist_ok=True,parents=True)
                    path.rename(target)
        (stage/'.reports/index.html').replace(root/'.reports/index.html')
        if previous.get('generation'):
            bundle['generation']=previous['generation']
        atomic(root/'.uo.json',bundle)
else:
    for file in ['.applied.json','.decisions.json']:
        atomic(stage/file,{{}})
    stage.rename(root)
if not old:
    detail=' · 修复失败记录，可人工审核，通过后由制作 Mac 登记。' if failed else ' · 原图、4× 五通道、生成与复验报告。通过后制作 Mac 自动登记。'
    doc['projects'].append(dict(id=pid,name={title!r},description=bundle['workflow']+detail,root=str(root),adapter='folder',type='folder',scan='dirs',modelDirs=[],uoReview=True,uoFailure=failed))
    store.save_document(doc)
print(json.dumps(dict(count=len(bundle['items']),pages=bundle['pages'])))
""")
    finally:
        remote(
            f"import shutil; shutil.rmtree({stage!r},ignore_errors=True);print('true')"
        )


def publish(root, history=False):
    root = root.absolute()
    if not root.resolve().is_relative_to(OUT.resolve()):
        raise ValueError("Use a production directory on T5")
    for parent in root.resolve().parents:
        if parent == OUT.resolve():
            break
        if (parent / "queue.json").is_file():
            raise ValueError("Publish the full queue, not an individual trial")
    queue = root / "queue.json"
    stages = {u["stage"] for u in read(queue)["units"].values()} if queue.is_file() else {"manual-review"}
    failed = normal = None
    if "repair-failed" in stages:
        failed = _publish_project(root, history, failure=True)
    if "manual-review" in stages:
        normal = _publish_project(root, history, failure=False)
    if not (normal or failed):
        print("No reviewable candidates", flush=True)
    return normal or failed


def _publish_project(root, history, *, failure):
    pid, files, record = build(root, history, failure=failure)
    if not record["items"]:
        return
    ensure_art_dir(LOCAL)
    receipt = LOCAL / (pid + ".json")
    old = read(receipt) if receipt.exists() else {}
    if not old or record["pages"] > old.get("pages", 0):
        label = "不列颠高清 · 修复失败（人工复核）" if failure else "不列颠高清"
        title = f"{label} · {len(record['items'])} 件 · {root.name[-8:]}"
        result = upload(files, pid, title)
        if result != dict(count=len(record["items"]), pages=record["pages"]):
            raise ValueError("Incomplete publication")
        with (LOCAL / ".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if receipt.exists():
                record["done"] = read(receipt).get("done", {})
            write(receipt, record)
    print(HOME + "/p/" + pid, flush=True)
    return pid


def repair_notes(ids):
    return remote("from arm.uo_review import repair_notes\n"
                  f"print(json.dumps(repair_notes({ids!r}, {WORKFLOW['name']!r}, include_empty=True)))")


def exchange(payload):
    # Archived PC15 projects can still have T5 receipts. Only filter polls,
    # never acknowledgements for decisions that have already been applied.
    setup = ""
    if not any(payload.values()):
        setup = (
            "from arm import store\n"
            "from arm import uo_review\nlive = {p['id'] for p in store.load_document()['projects'] if not p.get('uoFailure') or getattr(uo_review,'MANUAL_FAILURE_REVIEW',False)}\n"
            "payload = {k:v for k,v in payload.items() if k in live}\n"
        )
    return remote(
        "from arm.uo_review import exchange\n"
        + f"payload = {payload!r}\n"
        + setup
        + "print(json.dumps(exchange(payload)))"
    )


def sample_kind(name):
    return " ".join(re.sub(r"[_-]+", " ", name.casefold()).split())


def sample_kinds(root=None):
    # The example library can grow independently of the locked four-image set.
    root = root or Path(__file__).resolve().parent / "sample/static"
    kinds = set()
    for image in root.rglob("*"):
        if image.suffix.lower() != ".png" or not image.is_file() or image.is_symlink():
            continue
        relative = image.relative_to(root)
        if any(part.startswith(".") for part in relative.parts):
            continue
        name = relative.parts[0] if len(relative.parts)>1 else re.sub(r"^\d+[_-]", "", image.stem)
        kinds.add(sample_kind(name))
    return kinds


def sample_reminder(name, code):
    if sample_kind(name) in sample_kinds():
        return ""
    return f" · 样图库缺少 {name}。建议由 Derek 单独确认是否将 {code} 高清底色加入 Sample。审核通过不会自动入库。"


def apply(record, code, decision):
    if record.get("uoFailure") and (decision.get("manualFailureReview") is not True or not decision.get("at")):
        raise ValueError("失败候选缺少人工审核记录")
    entry = record["items"][code]
    if decision["revision"] != entry["revision"]:
        raise ValueError("审核版本不一致")
    revoke = decision["status"] == "refused"
    if revoke and not decision.get("history"):
        return "已拒绝，未导入游戏"
    if not revoke and decision["status"] != "approved":
        raise ValueError("审核决定不合法")
    root = Path(record["root"])
    selected = root / entry["folder"]
    if not selected.resolve().is_relative_to(OUT.resolve()):
        raise ValueError("批次目录不合法")
    item, paths, hashes, revision, _ = candidate(selected, code, {})
    if revision != entry["revision"]:
        raise ValueError("审核后源文件发生变化")
    if revoke:
        return registry.unregister_published(code, hashes)
    reminder = sample_reminder(item["name"], code)
    runtime = {t["graphic"]: t for t in registry.load_manifest_statics()}
    graphic = int(code, 16)
    if graphic in runtime or graphic in registry.load_authored():
        if (
            graphic in runtime
            and graphic in registry.load_authored()
            and all(
                digest((registry.SKARA_DIR / filename).read_bytes())
                == item["channels"][role]["sha256"]
                for role, filename in [(k, f"{code}-{k}.png") for k in CHANNELS]
            )
        ):
            return "已登记到本地游戏" + reminder
        raise ValueError("已有其他版本，未覆盖")
    registry.register_published(item, paths)
    return "已登记到本地游戏" + reminder


def sync():
    if not LOCAL.is_dir():
        return
    with (LOCAL / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        records = {p.stem: read(p) for pattern in ("uo-hd-*.json", "uo-failed-*.json") for p in LOCAL.glob(pattern)}
        if not records:
            return
        updates = {}
        result = exchange({pid: {} for pid in records})
        write(LOCAL / "last-sync.json", dict(at=time.time(), projects=list(result)))
        for pid, decisions in result.items():
            record = records[pid]
            done = record.setdefault("done", {})
            for code, decision in decisions.items():
                last = done.get(code, {})
                if all(last.get(k) == decision.get(k) for k in ("revision", "status", "at")):
                    continue
                try:
                    message = apply(record, code, decision)
                    done[code] = decision
                except Exception as exc:
                    message = ("撤销失败" if decision["status"] == "refused" else "登记失败") + " · " + str(exc)[:180]
                    print(pid, code, message, flush=True)
                updates.setdefault(pid, {})[code] = dict(
                    message=message, revision=decision["revision"], decisionAt=decision["at"]
                )
        if updates:
            exchange(updates)
            for pid in updates:
                write(LOCAL / (pid + ".json"), records[pid])


def install():
    """Register a per-user reader. No network listener or embedded credentials."""
    label = "local.tazuo.pc15-review"
    plist = Path.home() / "Library/LaunchAgents" / (label + ".plist")
    domain = f"gui/{os.getuid()}"
    log = Path.home() / "Library/Logs" / (label + ".log")
    spec = dict(
        Label=label,
        ProgramArguments=[
            sys.executable,
            "-B",
            str(Path(__file__).absolute()),
            "--sync",
        ],
        WorkingDirectory=str(ROOT),
        StartInterval=60,
        RunAtLoad=True,
        StandardOutPath=str(log),
        StandardErrorPath=str(log),
    )
    plist.parent.mkdir(exist_ok=True, parents=True)
    if plist.exists() and plistlib.loads(plist.read_bytes()).get("Label") != label:
        raise ValueError("Launch agent conflict")
    if (
        subprocess.run(
            ["launchctl", "print", domain + "/" + label], capture_output=True
        ).returncode
        == 0
    ):
        subprocess.run(["launchctl", "bootout", domain + "/" + label], check=True)
    plist.write_bytes(plistlib.dumps(spec))
    subprocess.run(["launchctl", "bootstrap", domain, str(plist)], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path, nargs="?")
    parser.add_argument("--install", action="store_true")
    parser.add_argument("--sync", action="store_true")
    parser.add_argument("--history", action="store_true")
    args = parser.parse_args()
    if args.install:
        install()
    elif args.sync:
        sync()
    elif args.root:
        publish(args.root, args.history)
    else:
        parser.error("Specify a production directory or --sync")
