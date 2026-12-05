#!/usr/bin/env python3
"""Local review server for Skara HD static candidates.

Run from the repository root:

    python3 docs/hd-static-review-server.py

Then open http://127.0.0.1:8765/
"""

from __future__ import annotations

import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import hd_static_queue as queue  # noqa: E402

HOST = "127.0.0.1"
PORT = 8765
PAGE = ROOT / "docs/高清素材待审核.html"
DRAGON_VIEWER = ROOT / "tools/dragon-3d"
DRAGON_ROUTE = "/models/red-dragon/"
DRAGON_FILES = {
    "": ("index.html", "text/html; charset=utf-8"),
    "index.html": ("index.html", "text/html; charset=utf-8"),
    "style.css": ("style.css", "text/css; charset=utf-8"),
    "preview.mjs": ("preview.mjs", "text/javascript; charset=utf-8"),
    "model.mjs": ("model.mjs", "text/javascript; charset=utf-8"),
    "assets/reference-crop.png": ("assets/reference-crop.png", "image/png"),
    "assets/projected-color.png": ("assets/projected-color.png", "image/png"),
    "assets/material-atlas.png": ("assets/material-atlas.png", "image/png"),
    "assets/geometry.json": ("assets/geometry.json", "application/json; charset=utf-8"),
    "reference/front.png": ("reference/front.png", "image/png"),
    "reference/front-oblique.png": ("reference/front-oblique.png", "image/png"),
    "reference/rear.png": ("reference/rear.png", "image/png"),
    "output/red-dragon-static.glb": ("output/red-dragon-static.glb", "model/gltf-binary"),
}
for module in (
    "build/three.module.js",
    "build/three.core.js",
    "examples/jsm/controls/OrbitControls.js",
    "examples/jsm/loaders/GLTFLoader.js",
    "examples/jsm/exporters/GLTFExporter.js",
    "examples/jsm/utils/BufferGeometryUtils.js",
    "examples/jsm/utils/SkeletonUtils.js",
):
    relative = f"node_modules/three/{module}"
    DRAGON_FILES[relative] = (relative, "text/javascript; charset=utf-8")

CATALOG_PNG = Path("/Users/forrrest/projects/UO-Memento/art/skara-resource-catalog")
ANIMATIONS = {
    "0x201D": {
        "root": ROOT / "art/human-animation/equipment-0x201D-painted-v1/0x201D",
        "title": "0x201D 吸血鬼长袍",
    },
    "0x1718": {
        "root": ROOT / "art/human-animation/equipment-0x1718-painted-v3/0x1718",
        "title": "0x1718 法师帽",
    },
    "0x13FF": {
        "root": ROOT / "art/human-animation/equipment-0x13FF-painted-v1/0x13FF",
        "title": "0x13FF 刀",
    },
}
LOCK = threading.Lock()
ANIM_LOCK = threading.Lock()
ANIM_CACHE: dict[str, dict] = {}

# PeopleAnimationGroup, the layout used by equipment animation 0x01A4.
CLIP_NAMES = (
    "徒手行走",
    "持械行走",
    "徒手奔跑",
    "持械奔跑",
    "站立",
    "小动作 1",
    "小动作 2",
    "单手备战站立",
    "双手备战站立",
    "单手攻击",
    "徒手攻击 1",
    "徒手攻击 2",
    "双手下劈",
    "双手横扫",
    "双手刺击",
    "备战行走",
    "指向施法",
    "范围施法",
    "弓箭攻击",
    "弩攻击",
    "受击",
    "死亡 1",
    "死亡 2",
    "骑乘慢行",
    "骑乘快行",
    "骑乘站立",
    "骑乘攻击",
    "骑乘弓箭",
    "骑乘弩",
    "拍马",
    "转身",
    "徒手攻击并行走",
    "鞠躬",
    "敬礼",
    "小动作 3",
)
# Stored file directions are the unmirrored facings.
DIRECTION_LABELS = ("东南", "南", "西南", "西", "西北")


def animation_catalog(graphic: str = "0x201D") -> dict:
    if graphic not in ANIMATIONS:
        raise KeyError(graphic)
    with ANIM_LOCK:
        cached = ANIM_CACHE.get(graphic)
        if cached is not None:
            return cached
        spec = ANIMATIONS[graphic]
        root = spec["root"]
        manifest = json.loads((root / "manifest.json").read_text())
        grouped: dict[tuple[int, int], list[dict]] = {}
        files: dict[tuple[int, int, int], str] = {}
        for item in manifest["frames"]:
            group = int(item["group"])
            direction = int(item["direction"])
            frame = int(item["frame"])
            frame_spec = item["4x"]
            width, height = frame_spec["size"]
            center_x, center_y = frame_spec["center"]
            grouped.setdefault((group, direction), []).append({
                "frame": frame,
                "w": width,
                "h": height,
                "cx": center_x,
                "cy": center_y,
            })
            relative = frame_spec["file"]
            resolved = (root / relative).resolve()
            if not resolved.is_relative_to((root / "frames-4x").resolve()):
                raise ValueError(f"frame path leaves the 4x directory: {relative}")
            files[(group, direction, frame)] = relative
        clips = []
        for group in sorted({key[0] for key in grouped}):
            directions = []
            for direction in range(5):
                frames = sorted(grouped.get((group, direction), []), key=lambda row: row["frame"])
                if not frames:
                    continue
                left = min(-row["cx"] for row in frames)
                right = max(-row["cx"] + row["w"] for row in frames)
                top = min(-(row["h"] + row["cy"]) for row in frames)
                bottom = max(-row["cy"] for row in frames)
                directions.append({
                    "direction": direction,
                    "label": DIRECTION_LABELS[direction],
                    "bounds": {
                        "x": left,
                        "y": top,
                        "width": right - left,
                        "height": bottom - top,
                    },
                    "frames": frames,
                })
            name = CLIP_NAMES[group] if group < len(CLIP_NAMES) else f"动作 {group}"
            clips.append({"group": group, "name": name, "directions": directions})
        catalog = {
            "graphic": manifest["graphic"],
            "animationId": manifest["animationId"],
            "title": spec["title"],
            "density": "4x",
            "frameCount": manifest["frameCount"],
            "directions": [
                {"id": index, "label": label} for index, label in enumerate(DIRECTION_LABELS)
            ],
            "clips": clips,
            "files": files,
        }
        ANIM_CACHE[graphic] = catalog
        return catalog


def animation_frame_path(graphic: str, group: int, direction: int, frame: int) -> Path | None:
    try:
        catalog = animation_catalog(graphic)
    except KeyError:
        return None
    relative = catalog["files"].get((group, direction, frame))
    if relative is None:
        return None
    root = ANIMATIONS[graphic]["root"]
    path = (root / relative).resolve()
    frames_root = (root / "frames-4x").resolve()
    if not path.is_relative_to(frames_root) or not path.is_file():
        return None
    return path


def sprite_path(kind: str, code: str) -> Path | None:
    source = queue.REVIEW_DIR / code / "original.png"
    if kind == "review":
        return queue.REVIEW_DIR / code / f"{code}-albedo.png"
    if kind == "current":
        current = queue.SKARA_DIR / f"{code}-albedo.png"
        return source if not current.is_file() and source.is_file() else current
    if kind == "original":
        return source if source.is_file() else CATALOG_PNG / "png" / f"static-{code}.png"
    return None


class ReviewHandler(BaseHTTPRequestHandler):
    server_version = "SkaraReview/1.0"

    def log_message(self, fmt: str, *args) -> None:
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def send_bytes(self, payload: bytes, content_type: str, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_bytes(body, "application/json; charset=utf-8", status)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            self.send_bytes(PAGE.read_bytes(), "text/html; charset=utf-8")
            return
        if parsed.path.startswith(DRAGON_ROUTE):
            asset = DRAGON_FILES.get(parsed.path.removeprefix(DRAGON_ROUTE))
            if asset is not None:
                relative, content_type = asset
                path = DRAGON_VIEWER / relative
                if path.is_file():
                    self.send_bytes(path.read_bytes(), content_type)
                    return
            self.send_json({"error": "missing model viewer asset"}, 404)
            return
        if parsed.path == "/api/state":
            with LOCK:
                pending = queue.read_json(queue.PENDING_JSON)
                registered = queue.read_json(queue.REGISTRY_JSON)
                review = queue.read_json(queue.REVIEW_JSON)
                shelved = queue.load_shelved()
            self.send_json({"pending": pending, "registered": registered, "review": review, "shelved": shelved})
            return
        if parsed.path == "/api/sprite":
            query = parse_qs(parsed.query)
            kind = (query.get("kind") or [""])[0]
            code = (query.get("hex") or [""])[0].upper()
            if not code.isalnum() or len(code) != 4:
                self.send_json({"error": "invalid graphic"}, 400)
                return
            path = sprite_path(kind, code)
            if path is None or not path.is_file():
                self.send_json({"error": "missing sprite"}, 404)
                return
            self.send_bytes(path.read_bytes(), "image/png")
            return
        if parsed.path == "/api/anim":
            query = parse_qs(parsed.query)
            graphic = (query.get("graphic") or ["0x201D"])[0]
            if graphic not in ANIMATIONS:
                self.send_json({"error": "unknown animation"}, 400)
                return
            catalog = animation_catalog(graphic)
            public = {key: value for key, value in catalog.items() if key != "files"}
            self.send_json(public)
            return
        if parsed.path == "/api/anim/frame":
            query = parse_qs(parsed.query)
            graphic = (query.get("graphic") or ["0x201D"])[0]
            try:
                group = int((query.get("group") or [""])[0])
                direction = int((query.get("direction") or [""])[0])
                frame = int((query.get("frame") or [""])[0])
            except ValueError:
                self.send_json({"error": "invalid frame"}, 400)
                return
            if graphic not in ANIMATIONS:
                self.send_json({"error": "unknown animation"}, 400)
                return
            path = animation_frame_path(graphic, group, direction, frame)
            if path is None:
                self.send_json({"error": "missing frame"}, 404)
                return
            self.send_bytes(path.read_bytes(), "image/png")
            return
        self.send_json({"error": "not found"}, 404)

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        actions = {"/api/pass": queue.register_reviewed, "/api/refuse": queue.refuse_reviewed}
        action = actions.get(parsed.path)
        if action is None:
            self.send_json({"error": "not found"}, 404)
            return
        if self.headers.get_content_type() != "application/json":
            self.send_json({"error": "expected application/json"}, 415)
            return
        try:
            length = int(self.headers.get("Content-Length") or "0")
        except ValueError:
            length = 0
        if length <= 0 or length > 4096:
            self.send_json({"error": "invalid body"}, 400)
            return
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("invalid body")
            code = str(payload.get("hex", ""))
            with LOCK:
                message = action(code)
        except ValueError as error:
            self.send_json({"error": str(error)}, 400)
            return
        except Exception as error:  # noqa: BLE001 — surface the failure on the review card
            self.send_json({"error": str(error)}, 500)
            return
        self.send_json({"ok": True, "message": message})


def main() -> None:
    if not queue.PENDING_JSON.exists() or not queue.REGISTRY_JSON.exists():
        queue.write_lists()
    httpd = ThreadingHTTPServer((HOST, PORT), ReviewHandler)
    print(f"review page: http://{HOST}:{PORT}/")
    httpd.serve_forever()


if __name__ == "__main__":
    main()
