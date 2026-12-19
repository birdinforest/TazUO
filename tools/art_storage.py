"""Prepare a TazUO authoring directory on the indexed T5. Never mount or create a volume."""
import argparse
import ctypes
import errno
import json
import os
import plistlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ART = Path(__file__).resolve().parents[1] / "art"


def _check_volume(root, uuid):
    volume = root.parents[1]
    if not root.is_dir() or root.resolve() != root or not volume.is_mount():
        raise RuntimeError(f"T5 is offline or the mount path changed: {volume}")
    info = plistlib.loads(subprocess.check_output(
        ["/usr/sbin/diskutil", "info", "-plist", str(volume)]))
    if (info.get("VolumeUUID") != uuid or info.get("MountPoint") != str(volume)
            or root.stat().st_dev != volume.stat().st_dev):
        raise RuntimeError(f"Wrong T5 volume: {volume}")


def _atomic_write(path, data):
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        stage = Path(tmp) / path.name
        stage.write_bytes(data)
        if path.exists():
            stage.chmod(path.stat().st_mode & 0o777)
        stage.replace(path)


def write_if_changed(path, data):
    """Avoid replacing identical generated files or truncating a hard-linked input."""
    if path.is_symlink():
        raise ValueError(f"Refusing to overwrite a link: {path}")
    if path.is_file() and path.read_bytes() == data:
        return
    _atomic_write(path, data)


def ensure_art_dir(path):
    """Return the logical path. Link only new batch directories, never replace local data."""
    path = Path(path).absolute()
    if ".." in path.parts:
        raise ValueError(f"Use an unambiguous art path: {path}")
    local = ART / "storage.json"
    if not local.is_file():
        raise RuntimeError(f"Use the main TazUO workspace with its T5 index: {local}")
    import fcntl
    with (ART / ".storage.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        original = local.read_bytes()
        index = json.loads(original)
        root = Path(index["externalArt"])
        if Path(index["workspaceArt"]) != ART or root.parts[-2:] != ("TazUO", "art"):
            raise RuntimeError("Unexpected art workspace or T5 root")
        _check_volume(root, index["volumeUUID"])
        if root in path.parents:
            path = ART / path.relative_to(root)
        rel = path.relative_to(ART)
        key = rel.as_posix().casefold()
        reserved = ("human-animation/graphid-hd-runtime", "hd-static-review", "maintenance", ".rollback")
        if (not rel.parts or key in {"item", "human-animation"} or key.startswith("unity-")
                or any(key == item or key.startswith(item + "/") for item in reserved)):
            raise ValueError(f"Choose a specific art batch: {path}")
        target = root / rel
        if target.resolve() != target:
            raise RuntimeError(f"Unexpected link inside T5: {target}")
        registered = {Path(x) for x in index["linkedDirectories"]}
        for part in reversed([rel, *rel.parents]):
            link = ART / part
            if part in registered or link.is_symlink():
                if (part not in registered or not link.is_symlink() or not link.is_dir()
                        or link.resolve() != root / part or path.resolve() != target):
                    raise RuntimeError(f"Missing or changed T5 link: {link}")
                path.mkdir(parents=True, exist_ok=True)
                return path
        if path.exists() or target.exists():
            raise FileExistsError(f"Existing local batch or T5 snapshot; use a new batch or a linked subdirectory: {path}")
        remote = root.parent / "storage.json"
        if remote.read_bytes() != original:
            raise RuntimeError("Local and T5 storage indexes differ. Reconcile them before adding a batch.")
        path.parent.mkdir(parents=True, exist_ok=True)
        target.mkdir(parents=True)
        index["linkedDirectories"].append(rel.as_posix())
        data = (json.dumps(index, ensure_ascii=False, indent=2) + "\n").encode()
        try:
            path.symlink_to(target, target_is_directory=True)
            try:
                _atomic_write(remote, data)
                try:
                    _atomic_write(local, data)
                except BaseException:
                    _atomic_write(remote, original)
                    raise
            except BaseException:
                if path.is_symlink() and path.readlink() == target:
                    path.unlink()
                raise
        except BaseException:
            if target.is_dir() and not any(target.iterdir()):
                target.rmdir()
            raise
        return path


def _same_bytes(a, b):
    if a.stat().st_size != b.stat().st_size:
        return False
    with a.open("rb") as left, b.open("rb") as right:
        while chunk := left.read(1024 * 1024):
            if chunk != right.read(len(chunk)):
                return False
        return not right.read(1)


def copy_art_file(source, target):
    """Copy to a file, reusing identical bytes and APFS copy-on-write when available."""
    source, target = Path(source), Path(target)
    if target.is_symlink():
        raise ValueError(f"Refusing to replace a link: {target}")
    if target.is_file() and _same_bytes(source, target):
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / "asset"
        if sys.platform == "darwin" and source.stat().st_dev == target.parent.stat().st_dev:
            clone = ctypes.CDLL(None, use_errno=True).clonefile
            if clone(os.fsencode(source.resolve()), os.fsencode(stage), 0) != 0:
                error = ctypes.get_errno()
                if error not in (errno.EXDEV, errno.ENOTSUP, errno.EINVAL, errno.ENOSYS):
                    raise OSError(error, os.strerror(error), source)
        if not stage.exists():
            shutil.copy2(source, stage)
        stage.replace(target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directories", nargs="+", type=Path)
    for directory in parser.parse_args().directories:
        print(ensure_art_dir(directory))
