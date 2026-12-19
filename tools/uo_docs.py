"""Publish committed UO manuals and source hashes to the household SMB share."""

import argparse
import fcntl
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

VOLUME = Path("/Volumes/forrrest-pc-15")
DEST = VOLUME / "UO_ID_Workflow/docs"
MANUALS = {
    "00-START.txt": "docs/uo-production.md",
    "01-Technical.txt": "tools/uo-comfy-ids.md",
}
SOURCES = (
    *MANUALS.values(),
    "setup.sh",
    "tools/uo_*.py",
    "tools/test_uo*.py",
    "tools/uo-comfy-ids",
    "tools/uo-run-windows.cmd",
    "tools/art_storage.py",
    "tools/hd_static_queue.py",
    "tools/item-catalog/catalog_data.py",
)
BRANCH = "expedition-client-dev"
HOOK = """
# TazUO committed manual sync v1
uo_previous_status=$?
if [ "$(git branch --show-current)" = "expedition-client-dev" ]; then
    git show HEAD:tools/uo_docs.py | python3 -B - --on-commit ||
        echo "UO documentation sync failed. Retry with python3 -B tools/uo_docs.py --publish" >&2
fi
exit "$uo_previous_status"
"""


def git(*args):
    return subprocess.check_output(["git", *args])


def install():
    path = Path(git("rev-parse", "--git-path", "hooks/post-commit").decode().strip())
    common = Path(git("rev-parse", "--git-common-dir").decode().strip()).resolve()
    if path.parent.resolve() != common / "hooks":
        raise ValueError(
            "Custom hooks directory detected. Refusing to change shared hooks."
        )
    path.parent.mkdir(exist_ok=True, parents=True)
    if path.is_symlink():
        raise ValueError("Cannot append to a linked hook")
    old = path.read_text() if path.exists() else "#!/bin/sh\n"
    if HOOK not in old:
        if not old.startswith("#!/bin/sh\n") or any(
            line.strip()
            and not line.startswith(
                ("#", "command -v git-lfs ", "git lfs post-commit ")
            )
            for line in old.splitlines()
        ):
            raise ValueError(
                "Custom post-commit hook found. Preserve it and integrate manually."
            )
        path.write_text(old + HOOK)
    elif path.stat().st_mode & 0o100:
        return
    path.chmod(path.stat().st_mode | 0o100)
    print("Installed", path)


def payload(revision):
    names = git(
        "ls-tree",
        "-r",
        "--name-only",
        "-z",
        revision,
        "--",
        "docs",
        "tools",
        "setup.sh",
    )
    sources = {}
    for raw in names.split(b"\0"):
        path = Path(raw.decode())
        if raw and any(path.match(pattern) for pattern in SOURCES):
            sources[path.as_posix()] = git("show", f"{revision}:{path.as_posix()}")
    data = {name: sources[source] for name, source in MANUALS.items()}
    hashes = {
        name: hashlib.sha256(content).hexdigest() for name, content in sources.items()
    }
    data["manifest.json"] = json.dumps(
        {"manuals": MANUALS, "sourceSHA256": hashes}, indent=2, sort_keys=True
    ).encode()
    return data


def sync(dest, files, publish=False):
    if publish:
        dest.mkdir(exist_ok=True)
    for name, data in files.items():
        path = dest / name
        if path.is_file() and path.read_bytes() == data:
            continue
        if publish:
            with tempfile.TemporaryDirectory(dir=dest) as tmp:
                stage = Path(tmp) / name
                stage.write_bytes(data)
                stage.replace(path)
        if not path.is_file() or path.read_bytes() != data:
            raise ValueError(f"Documentation or source version mismatch: {path}")
    print("Verified", dest, *files)


def update(state, automatic=False, check=False):
    if git("branch", "--show-current").decode().strip() != BRANCH:
        raise ValueError(f"Run on {BRANCH}")
    state.mkdir(exist_ok=True)
    with (state / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        revision = git("rev-parse", "HEAD").decode().strip()
        pending = state / "pending"
        last = state / "verified"
        files = payload(revision)
        digest = hashlib.sha256(files["manifest.json"]).hexdigest()
        if (
            automatic
            and not pending.exists()
            and last.exists()
            and last.read_text() == digest
        ):
            return
        if not check:
            pending.write_text(revision)
        if (
            not VOLUME.is_mount()
            or not (DEST.parent / "engine/uo_assembly.py").is_file()
        ):
            raise OSError("Mount the household L share first")
        sync(DEST, files, publish=not check)
        if not check:
            last.write_text(digest)
            pending.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--install-hook", action="store_true")
    mode.add_argument("--on-commit", action="store_true")
    mode.add_argument("--publish", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.install_hook:
        install()
    else:
        common = Path(git("rev-parse", "--git-common-dir").decode().strip())
        try:
            update(common / "uo-docs", args.on_commit, args.check)
        except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
            parser.exit(1, f"UO docs: {exc}\n")
