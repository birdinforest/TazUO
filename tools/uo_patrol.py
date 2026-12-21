"""Local macOS patrol. Never invoke a model, submit work, or modify production decisions."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import plistlib
import re
import subprocess
import sys
import time

import uo_checkpoint as cp

LABEL = "local.tazuo.production-patrol"
STORE = Path.home() / "Library/Application Support/TazUO/production-patrol"
PLIST = Path.home() / "Library/LaunchAgents" / (LABEL + ".plist")
SCRIPT = Path(__file__).resolve()


def identity(pid):
    p = subprocess.run(["/bin/ps", "-p", str(pid), "-o", "lstart="],
                       text=True, capture_output=True, timeout=5)
    return p.stdout.strip() if not p.returncode else ""


def notify(text):
    # Message is an argument, never AppleScript source.
    script = 'on run argv\ndisplay notification (item 1 of argv) with title "UO 生产巡检"\nend run'
    subprocess.run(["/usr/bin/osascript", "-e", script, text], check=True, timeout=8)


def inspect(root, job, now):
    running = bool(job["started"] and identity(job["pid"]) == job["started"])
    plan = json.loads((root / "plan.json").read_bytes())
    state = cp.load(root, plan)
    if not state:
        raise ValueError("队列报告缺失")
    summary = state["summary"]
    report = cp.inspect(root, now, running)
    alerts = [a for a in report["alerts"] if a != "check progress"]
    backup = root / "queue.backup.json"
    if not backup.is_file():
        alerts.append("断点备份缺失")
    elif "invalid backup" not in alerts:
        stamp, _ = cp.decode_copy(backup, plan)
        if stamp != (root / "queue.json").stat().st_mtime_ns and report["ageSeconds"] > 60:
            alerts.append("断点备份滞后")
    if not running and not job.get("finished"):
        alerts.append("生产进程已退出，未收到完成回执")
    if summary.get("paused"):
        alerts.append("队列暂停")
    if summary["blocked"]:
        alerts.append(f"熔断 {len(summary['blocked'])} 类")
    counts = summary["counts"]
    for key, label in (("failed", "执行异常"), ("incomplete", "缺件"),
                       ("repair-failed", "返工失败"), ("held", "暂缓")):
        if counts.get(key):
            alerts.append(f"{label} {counts[key]} 件")
    if job.get("finished"):
        alerts.append(f"处理结束，待审核 {counts.get('manual-review', 0)} 件")
    return dict(report, alerts=alerts, running=running, counts=counts,
                batch=summary["batches"], items=summary["items"])


def tick(path, job):
    now = time.time()
    try:
        result = inspect(cp.BASE / path.stem, job, now)
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, subprocess.SubprocessError) as exc:
        result = {"alerts": ["断点读取失败 " + str(exc)[:180]]}
    messages = result["alerts"]
    previous = job.get("report", {}).get("alerts", [])
    job.update(checkedAt=now, report=result)
    if messages != previous:
        text = path.stem[-8:] + " · " + ("，".join(messages) or "巡检恢复正常")
        with (STORE / "events.jsonl").open("ab") as out:
            out.write((json.dumps({"at":now,"queue":path.stem,"message":text}, ensure_ascii=False)+"\n").encode())
        try:
            notify(text)
        except (OSError, subprocess.SubprocessError) as exc:
            job["notificationError"] = str(exc)[:160]
    cp.atomic(path, cp.encode(job))


def track(root, finished=False):
    try:
        _track(root, finished)
    except (OSError, ValueError, TypeError, AttributeError, subprocess.SubprocessError) as exc:
        print(f"Patrol unavailable for {root.name}: {exc}", file=sys.stderr, flush=True)


def _track(root, finished):
    if not PLIST.exists() or root.parent.resolve() != cp.BASE.resolve():
        return
    if not re.fullmatch("queue-[a-f0-9]{16}", root.name):
        return
    STORE.mkdir(parents=True, exist_ok=True)
    path = STORE / (root.name + ".json")
    with (STORE / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        pid = os.getpid()
        job = dict(pid=pid, started=identity(pid), finished=finished)
        if finished and path.exists():
            job.update(report=json.loads(path.read_bytes()).get("report", {}))
        tick(path, job)


def run():
    STORE.mkdir(parents=True, exist_ok=True)
    with (STORE / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for path in STORE.glob("queue-*.json"):
            try:
                job = json.loads(path.read_bytes())
                if not job.get("finished"):
                    tick(path, job)
            except (OSError, ValueError, TypeError, AttributeError) as exc:
                print(f"Patrol record {path.name}: {exc}", file=sys.stderr)


def install():
    domain = f"gui/{os.getuid()}"
    STORE.mkdir(parents=True, exist_ok=True)
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    spec = dict(Label=LABEL, ProgramArguments=[sys.executable,"-B",str(SCRIPT)],
                StartInterval=300, RunAtLoad=True, StandardErrorPath=str(STORE/"patrol.log"))
    if PLIST.exists() and plistlib.loads(PLIST.read_bytes()).get("Label") != LABEL:
        raise ValueError("LaunchAgent name conflict")
    cp.atomic(PLIST, plistlib.dumps(spec))
    ctl = "/bin/launchctl"
    if subprocess.run([ctl,"print",domain+"/"+LABEL],capture_output=True).returncode == 0:
        subprocess.run([ctl,"bootout",domain+"/"+LABEL],check=True)
    subprocess.run([ctl,"bootstrap",domain,str(PLIST)],check=True)
    print(STORE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--install", action="store_true")
    if parser.parse_args().install:
        install()
    else:
        run()
