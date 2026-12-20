"""Build and update the Skara HD static review queue.

Registration source of truth is ``authored_statics`` in ``tools/skara-hd.py``.
A static in the SkaraHD manifest is pending until that map contains its graphic.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SKARA_PY = ROOT / "tools/skara-hd.py"
MANIFEST = ROOT / "src/ClassicUO.Client/Data/WorldMaterials/SkaraHD/manifest.json"
WORLD_MANIFEST = MANIFEST.with_name("world-statics.json")
CATALOG = Path("/Users/forrrest/projects/UO-Memento/art/skara-resource-catalog/catalog.json")
DOCS = ROOT / "docs"
PENDING_JSON = DOCS / "hd-static-pending.json"
REGISTRY_JSON = DOCS / "hd-static-registry.json"
REVIEW_JSON = DOCS / "hd-static-review.json"
SHELVED_JSON = DOCS / "hd-static-shelved.json"
PENDING_MD = DOCS / "高清素材待完成.md"
REGISTRY_MD = DOCS / "高清素材登记.md"
SHELVED_MD = DOCS / "高清素材暂时搁置.md"
REVIEW_DIR = ROOT / "art/hd-static-review"
REFUSE_DIR = REVIEW_DIR / "refuse"
SKARA_DIR = ROOT / "src/ClassicUO.Client/Data/WorldMaterials/SkaraHD"
SOURCE_DIR = ROOT / "tools/skara-sources/statics"

AUTHORED_RE = re.compile(r"authored_statics = \{.*?\n\}", re.S)
BATCH_SIZE = 20

ARCH_WORDS = (
    "wall", "roof", "stairs", "floor", "fence", "post", "window", "pillar",
    "door", "thatch", "shingle", "paver", "boards", "rail", "banister",
    "flagstone", "cobblestone",
)
TERRAIN_WORDS = (
    "water", "waterfall", "grasses", "leaves", "swirly", "spark", "foliage",
    "dirt", "furrow",
)
BUCKET_LABEL = {
    "object": "物体",
    "architecture": "建筑",
    "terrain": "地表与特效",
}
BUCKET_ORDER = {"object": 0, "architecture": 1, "terrain": 2}


def load_authored(text: str | None = None) -> dict[int, str]:
    source = SKARA_PY.read_text() if text is None else text
    match = AUTHORED_RE.search(source)
    if not match:
        raise RuntimeError("authored_statics block not found in tools/skara-hd.py")
    namespace: dict = {}
    exec(match.group(0), {"__builtins__": {"dict": dict, "range": range}}, namespace)
    authored = namespace["authored_statics"]
    return {int(graphic): str(material) for graphic, material in authored.items()}


def dump_authored(mapping: dict[int, str]) -> str:
    lines = ["authored_statics = {"]
    for graphic in sorted(mapping):
        lines.append(f"    0x{graphic:04X}: {mapping[graphic]!r},")
    lines.append("}")
    return "\n".join(lines)


def save_authored(mapping: dict[int, str]) -> None:
    text = SKARA_PY.read_text()
    replacement = dump_authored(mapping)
    updated, count = AUTHORED_RE.subn(replacement, text, count=1)
    if count != 1:
        raise RuntimeError("failed to replace authored_statics")
    SKARA_PY.write_text(updated)


def classify(name: str, flags: list[str]) -> str:
    lowered = name.lower()
    if any(word in lowered for word in TERRAIN_WORDS):
        return "terrain"
    if "Wall" in flags or lowered in ("stone", "wood") or any(word in lowered for word in ARCH_WORDS):
        return "architecture"
    return "object"


def hex_id(graphic: int) -> str:
    return f"{graphic:04X}"


def load_catalog() -> dict[int, dict]:
    payload = json.loads(CATALOG.read_text())
    return {
        item["graphic_decimal"]: item
        for item in payload["resources"]
        if item.get("kind") == "static"
    }


def load_manifest_statics() -> list[dict]:
    payload = json.loads(MANIFEST.read_text())
    tiles = {tile["graphic"]: tile for tile in payload["tiles"] if tile.get("kind") == "static"}
    if WORLD_MANIFEST.is_file():
        tiles.update({tile["graphic"]: tile for tile in read_json(WORLD_MANIFEST)["tiles"]
                      if tile.get("kind") == "static"})
    return list(tiles.values())


def animation_note(tile: dict, catalog_item: dict | None) -> str:
    base = tile.get("animationBase")
    graphic = tile["graphic"]
    if base is not None and base != graphic:
        return f"动画帧，基帧 {base:04X}"
    art = (catalog_item or {}).get("art_animation") or {}
    offsets = art.get("frame_offsets") or []
    if base == graphic or offsets:
        extra = sorted({int(offset) for offset in offsets if int(offset) != 0})
        if extra:
            return "动画基帧，偏移 " + ",".join(str(offset) for offset in extra)
        if base == graphic:
            return "动画基帧"
    return ""


def load_shelved() -> dict:
    if not SHELVED_JSON.exists():
        return {"items": []}
    return json.loads(SHELVED_JSON.read_text())


def shelved_graphics() -> set[int]:
    return {int(item["graphic"]) for item in load_shelved().get("items", [])}


def build_pending(authored: dict[int, str] | None = None, review: dict | None = None,
                  *, removing: int | None = None) -> dict:
    authored = load_authored() if authored is None else authored
    shelved = shelved_graphics()
    catalog = load_catalog()
    items = []
    for tile in load_manifest_statics():
        graphic = int(tile["graphic"])
        if graphic == removing or graphic in authored or graphic in shelved:
            continue
        catalog_item = catalog.get(graphic, {})
        name = catalog_item.get("name") or ""
        flags = list(catalog_item.get("flags") or [])
        bucket = classify(name, flags)
        items.append({
            "graphic": graphic,
            "hex": hex_id(graphic),
            "name": name,
            "width": tile.get("width"),
            "height": tile.get("height"),
            "scale": tile.get("scale", 4),
            "anchor": tile.get("anchor"),
            "material": tile.get("material"),
            "occurrences": catalog_item.get("occurrences"),
            "flags": flags,
            "bucket": bucket,
            "bucketLabel": BUCKET_LABEL[bucket],
            "albedo": tile.get("albedo"),
            "animation": animation_note(tile, catalog_item),
            "sourcePng": catalog_item.get("png"),
        })
    if review is None:
        review = read_json(REVIEW_JSON) if REVIEW_JSON.is_file() else {"items": []}
    listed = {item["graphic"] for item in items}
    deferred = {item["graphic"]: index
                for index, item in enumerate(review.get("deferred", []))}
    for item in review["items"] + review.get("deferred", []):
        graphic = item["graphic"]
        if item.get("worldStatic") and graphic not in authored and graphic not in shelved and graphic not in listed:
            row = {key: item.get(key) for key in
                          ("graphic", "hex", "name", "width", "height", "scale", "anchor",
                           "material", "flags", "bucket", "bucketLabel", "animation",
                           "occurrences", "albedo")}
            row["scale"] = row["scale"] or 4
            row["anchor"] = row["anchor"] or [22 - row["width"] // 2, 44 - row["height"]]
            row["flags"] = row["flags"] or []
            if row["bucket"] not in BUCKET_LABEL:
                row["bucket"] = classify(row["name"], row["flags"])
            row["bucketLabel"] = BUCKET_LABEL[row["bucket"]]
            items.append(row)
            listed.add(graphic)
    items.sort(key=lambda item: (3, deferred[item["graphic"]])
               if item["graphic"] in deferred else
               (BUCKET_ORDER[item["bucket"]], item["graphic"]))
    for index, item in enumerate(items, start=1):
        item["queue"] = index
        if item["graphic"] in deferred:
            item["deferredToEnd"] = True
        elif index <= BATCH_SIZE:
            item["batch"] = 1
    return {
        "generatedAt": datetime.now().isoformat(timespec="seconds"),
        "order": "物体、建筑、地表与特效；组内按 Graphic 升序；延期项置于队尾" if deferred else
                 "物体、建筑、地表与特效；组内按 Graphic 升序",
        "source": "SkaraHD manifest and world static review tiles minus authored_statics and the shelved list",
        "count": len(items),
        "batchSize": BATCH_SIZE,
        "items": items,
    }


def build_registry(authored: dict[int, str] | None = None, new_tile: dict | None = None) -> dict:
    authored = load_authored() if authored is None else authored
    catalog = load_catalog()
    manifest = {int(tile["graphic"]): tile for tile in load_manifest_statics()}
    if new_tile is not None:
        manifest[int(new_tile["graphic"])] = new_tile
    known_names = {
        0x0E41: "metal chest",
        0x0E42: "wooden chest",
        0x0E43: "wooden chest",
        0x0E56: "axe stump",
        0x0E57: "oak stump",
        0x0A0C: "wall torch",
        0x0B24: "lamp post",
        0x076C: "sandstone block",
    }
    items = []
    for graphic in sorted(authored):
        catalog_item = catalog.get(graphic, {})
        tile = manifest.get(graphic, {})
        name = tile.get("name") or catalog_item.get("name") or known_names.get(graphic, "")
        if 0x1274 <= graphic <= 0x127C:
            name = name or "chopping station slice"
        items.append({
            "graphic": graphic,
            "hex": hex_id(graphic),
            "name": name,
            "material": authored[graphic],
            "width": tile.get("width"),
            "height": tile.get("height"),
            "inManifest": graphic in manifest,
            "sourceAlbedo": f"{hex_id(graphic)}.png",
        })
    return {
        "generatedAt": datetime.now().isoformat(timespec="seconds"),
        "source": "tools/skara-hd.py authored_statics",
        "count": len(items),
        "items": items,
    }


def render_pending_md(pending: dict) -> str:
    counts = {label: 0 for label in BUCKET_LABEL.values()}
    for item in pending["items"]:
        counts[item["bucketLabel"]] += 1
    lines = [
        "# 高清素材待完成",
        "",
        "SkaraHD 清单和全地图待审核队列中，尚未写入 `tools/skara-hd.py` 的 `authored_statics` 的静态精灵。",
        "地表四档、共用材质色板和过渡遮罩不在这张登记表里，因此不进入本名单。",
        "",
        f"- 生成时间：{pending['generatedAt']}",
        f"- 总数：{pending['count']}",
        f"- 物体：{counts['物体']}，建筑：{counts['建筑']}，地表与特效：{counts['地表与特效']}",
        f"- 排序：{pending['order']}。",
        f"- 本轮制作：序号 1–{pending['batchSize']}。这些条目仍留在本名单，直到审核页上的「通过」把它们登记。",
        "",
        "当前包内底色路径相对于 `src/ClassicUO.Client/Data/WorldMaterials/SkaraHD/`。",
        "",
        "| 序号 | Graphic | 名称 | 分组 | 尺寸 | 材质 | 出现 | 动画 | 本轮 | 底色 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for item in pending["items"]:
        lines.append(
            "| {queue} | `{hex}` | {name} | {bucket} | {width}×{height} | {material} | {occ} | {anim} | {batch} | `{albedo}` |".format(
                queue=item["queue"],
                hex=item["hex"],
                name=item["name"] or "—",
                bucket=item["bucketLabel"],
                width=item["width"],
                height=item["height"],
                material=item["material"] or "—",
                occ="" if item["occurrences"] is None else item["occurrences"],
                anim=item["animation"] or "—",
                batch="是" if item.get("batch") == 1 else "",
                albedo=item["albedo"] or "—",
            )
        )
    lines.append("")
    return "\n".join(lines)


def render_shelved_md(shelved: dict) -> str:
    lines = [
        "# 高清素材暂时搁置",
        "",
        "这些物体生成过候选，但没有在审核页点击「通过」。",
        "候选底色、辅助图和母本已删除。待完成名单会跳过它们。",
        "要重新制作时，先从本名单和 `hd-static-shelved.json` 移除对应条目，再重新生成待完成名单。",
        "",
        f"- 搁置时间：{shelved.get('generatedAt', '')}",
        f"- 总数：{shelved.get('count', len(shelved.get('items', [])))}",
        "",
        "| Graphic | 名称 | 分组 | 尺寸 | 材质 | 动画 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for item in shelved.get("items", []):
        lines.append(
            "| `{hex}` | {name} | {bucket} | {width}×{height} | {material} | {anim} |".format(
                hex=item["hex"],
                name=item.get("name") or "—",
                bucket=item.get("bucketLabel") or "—",
                width=item.get("width"),
                height=item.get("height"),
                material=item.get("material") or "—",
                anim=item.get("animation") or "—",
            )
        )
    lines.append("")
    return "\n".join(lines)


def render_registry_md(registry: dict) -> str:
    lines = [
        "# 高清素材登记",
        "",
        "这是 `tools/skara-hd.py` 里 `authored_statics` 的可读快照。",
        "构建器以那份字典为准。审核页点击「通过」时，会先改字典，再重写本页。",
        "",
        f"- 生成时间：{registry['generatedAt']}",
        f"- 总数：{registry['count']}",
        "",
        "| Graphic | 名称 | 登记材质 | 清单尺寸 | 源图 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for item in registry["items"]:
        size = "—"
        if item.get("width") and item.get("height"):
            size = f"{item['width']}×{item['height']}"
        lines.append(
            f"| `{item['hex']}` | {item['name'] or '—'} | {item['material']} | {size} | `{item['sourceAlbedo']}` |"
        )
    lines.append("")
    return "\n".join(lines)


def write_lists() -> dict:
    authored = load_authored()
    pending = build_pending(authored)
    registry = build_registry(authored)
    DOCS.mkdir(parents=True, exist_ok=True)
    PENDING_JSON.write_text(json.dumps(pending, ensure_ascii=False, indent=2) + "\n")
    REGISTRY_JSON.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n")
    PENDING_MD.write_text(render_pending_md(pending))
    REGISTRY_MD.write_text(render_registry_md(registry))
    if SHELVED_JSON.exists():
        SHELVED_MD.write_text(render_shelved_md(load_shelved()))
    if not REVIEW_JSON.exists():
        REVIEW_JSON.write_text(json.dumps({"items": []}, ensure_ascii=False, indent=2) + "\n")
    return {"pending": pending["count"], "registered": registry["count"]}


def read_json(path: Path) -> dict:
    return json.loads(path.read_text())


def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def refresh_documents() -> None:
    authored = load_authored()
    pending = build_pending(authored)
    registry = build_registry(authored)
    write_json(PENDING_JSON, pending)
    write_json(REGISTRY_JSON, registry)
    PENDING_MD.write_text(render_pending_md(pending))
    REGISTRY_MD.write_text(render_registry_md(registry))
    if SHELVED_JSON.exists():
        SHELVED_MD.write_text(render_shelved_md(load_shelved()))


def review_candidate(hex_code: str) -> tuple[str, dict, dict]:
    code = hex_code.strip().upper()
    if not re.fullmatch(r"[0-9A-F]{4}", code):
        raise ValueError("Graphic 需要是四位十六进制")
    review = read_json(REVIEW_JSON)
    item = next((row for row in review.get("items", []) if row.get("hex") == code), None)
    if item is None:
        raise ValueError(f"{code} 不在待审核列表中")
    return code, review, item


def replace_bytes(path: Path, data: bytes) -> None:
    with NamedTemporaryFile(dir=path.parent, delete=False) as staged:
        temporary = Path(staged.name)
        try:
            staged.write(data)
            staged.close()
            temporary.chmod(path.stat().st_mode & 0o777 if path.exists() else 0o644)
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def commit_files(updates: dict[Path, bytes]) -> None:
    originals = {path: path.read_bytes() if path.exists() else None for path in updates}
    written = []
    try:
        for path, data in updates.items():
            if originals[path] != data:
                replace_bytes(path, data)
                written.append(path)
    except Exception:
        for path in reversed(written):
            old = originals[path]
            if old is None:
                path.unlink(missing_ok=True)
            else:
                replace_bytes(path, old)
        raise


def json_bytes(payload: dict) -> bytes:
    return (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def stage_rollback(code: str, packs: dict[str, Path], updates: dict[Path, bytes]) -> Path | None:
    """Keep one pre-change set per Graphic outside the pack, in the same transaction."""
    backup = SKARA_DIR.parent / f"SkaraHD_backup_{code}"
    changed = {}
    for label, pack in packs.items():
        saved = backup if label == "project" else backup / label
        for target, data in list(updates.items()):
            if target.parent != pack or not target.exists():
                continue
            old = target.read_bytes()
            if old == data:
                del updates[target]
            else:
                changed[saved / target.name] = old
    if not changed:
        return None
    for path in changed:
        path.parent.mkdir(parents=True, exist_ok=True)
    # Files from older partial updates may still exist. Only this list is current.
    changed[backup / "rollback.json"] = json_bytes({
        "graphic": code,
        "files": {str(p.relative_to(backup)): hashlib.sha256(data).hexdigest()
                  for p, data in changed.items()},
    })
    # Persist recovery files before touching runtime data, including on interruption.
    changed.update(updates)
    updates.clear()
    updates.update(changed)
    return backup


def register_reviewed(hex_code: str) -> str:
    """Install the approved five-map set and update both review lists."""
    code, review, item = review_candidate(hex_code)
    return _install(code, review, item, REVIEW_DIR / code)


def register_published(item, paths):
    """Install a pinned PC15 decision without replacing an unrelated local review."""
    code = item["hex"]
    review = read_json(REVIEW_JSON)
    if not re.fullmatch("[A-F0-9]{4}", code) or not item.get("worldStatic"):
        raise ValueError("无效的世界静态素材")
    if any(r["hex"] == code for r in review["items"]):
        raise ValueError("本地有同编号待审核候选，未覆盖")
    return _install(code, review, item, None, paths)


def _runtime_packs():
    packs = {"project": SKARA_DIR}
    for configuration in ("Debug", "Release"):
        pack = ROOT / "bin" / configuration / "net10.0/osx-arm64/Data/WorldMaterials/SkaraHD"
        if (pack / "manifest.json").is_file():
            packs[configuration] = pack
    return packs


def unregister_published(code: str, hashes: dict[str, str]) -> str:
    """Withdraw one pinned world static. Leave PNGs intact for re-approval."""
    if not re.fullmatch("[A-F0-9]{4}", code):
        raise ValueError("无效的世界静态编号")
    graphic = int(code, 16)
    roles = {"albedo": "albedo", "normal": "normal", "roughness": "roughness",
             "occlusion": "ao", "faces": "faces"}
    source = SKARA_PY.read_text()
    authored = load_authored(source)
    updates = {}
    for pack in _runtime_packs().values():
        def matches(tile):
            return tile.get("kind") == "static" and tile.get("graphic") == graphic

        if any(matches(t) for t in read_json(pack / "manifest.json")["tiles"]):
            raise ValueError(f"{code} 存在基础素材包登记，未撤销")
        path = pack / "world-statics.json"
        if not path.exists():
            continue
        manifest = read_json(path)
        if manifest.get("version") != 1 or not isinstance(manifest.get("tiles"), list):
            raise ValueError(f"{pack} 的全地图静态清单格式不匹配")
        entries = [t for t in manifest["tiles"] if matches(t)]
        if not entries:
            continue
        tile = entries[0]
        if len(entries) != 1 or tile.get("scale") != 4:
            raise ValueError(f"{code} 的世界静态登记异常，未撤销")
        for role, suffix in roles.items():
            name = f"{code}-{suffix}.png"
            image = pack / name
            if (tile.get(role) != name or not image.is_file()
                    or hashlib.sha256(image.read_bytes()).hexdigest() != hashes.get(name)):
                raise ValueError(f"{pack} 的 {name} 与审核版本不一致，未撤销")
        manifest["tiles"].remove(tile)
        updates[path] = json_bytes(manifest)

    if not updates and graphic not in authored:
        return f"{code} 无高清登记，使用原图"
    if WORLD_MANIFEST not in updates or graphic not in authored:
        raise ValueError(f"{code} 的源登记与运行清单不一致，未撤销")
    del authored[graphic]
    updates[SKARA_PY] = AUTHORED_RE.sub(lambda _: dump_authored(authored), source, count=1).encode()
    pending = build_pending(authored, removing=graphic)
    registry = build_registry(authored)
    updates[PENDING_JSON] = json_bytes(pending)
    updates[REGISTRY_JSON] = json_bytes(registry)
    updates[PENDING_MD] = render_pending_md(pending).encode()
    updates[REGISTRY_MD] = render_registry_md(registry).encode()
    commit_files(updates)
    return f"{code} 已撤销高清登记，重启客户端后使用原图"


def _install(code, review, item, candidate, paths=None):
    graphic = int(code, 16)
    roles = {
        "albedo": ("albedo", "RGBA"), "normal": ("normal", "RGB"),
        "roughness": ("roughness", "L"), "ao": ("occlusion", "L"), "faces": ("faces", "L"),
    }
    logical_size = item["width"], item["height"]
    dimensions = tuple(v * 4 for v in logical_size)
    files = {}
    for suffix, (role, mode) in roles.items():
        name = f"{code}-{suffix}.png"
        path = paths[name] if paths else candidate / name
        if not path.is_file():
            raise ValueError(f"缺少 {path.name}")
        with Image.open(path) as image:
            if (image.format, image.mode, image.size) != ("PNG", mode, dimensions):
                raise ValueError(f"{path.name} 的尺寸或通道不符合 4× 素材规范")
            image.verify()
        digest = item.get("channels", {}).get(suffix, {}).get("sha256")
        if item.get("worldStatic") and digest and hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"{path.name} 与待审核校验值不一致")
        files[role] = path

    material = str(item.get("material") or "detail")
    authored = load_authored()
    if graphic in authored and authored[graphic] != material:
        raise ValueError(f"{code} 的登记材质与审核材质不一致")
    packs = _runtime_packs()
    updates = {}
    world_tile = None
    if item.get("worldStatic"):
        face_normals = item.get("faceNormals") or [[0, 0, 1]]
        if not 1 <= len(face_normals) <= 3 or any(
            len(normal) != 3 or not math.isclose(math.hypot(*normal), 1, abs_tol=.01)
            for normal in face_normals
        ):
            raise ValueError(f"{code} 的分面法线无效")
        face_ids = {85 * (i + 1) for i in range(len(face_normals))}
        with Image.open(files["albedo"]) as albedo, Image.open(files["faces"]) as faces:
            if any((face not in face_ids if alpha else face != 0)
                   for face, alpha in zip(faces.getdata(), albedo.getchannel("A").getdata())):
                raise ValueError(f"{code} 的分面编号与底色覆盖不匹配")
    for pack in packs.values():
        skara_tile = next((entry for entry in read_json(pack / "manifest.json")["tiles"]
                           if entry.get("kind") == "static" and entry.get("graphic") == graphic), None)
        if item.get("worldStatic"):
            path = pack / "world-statics.json"
            manifest = read_json(path) if path.is_file() else {"version": 1, "tiles": []}
            if manifest.get("version") != 1 or not isinstance(manifest.get("tiles"), list):
                raise ValueError(f"{pack} 的全地图静态清单格式不匹配")
            existing = [tile for tile in manifest["tiles"] if tile.get("kind") == "static"
                        and tile.get("graphic") == graphic]
            if skara_tile is not None or len(existing) > 1 or (
                existing and existing[0].get("name") != item["name"]
            ):
                raise ValueError(f"{code} 与 {pack} 的现有静态登记冲突")
            width, height = logical_size
            if not (0 < width <= 500 and 0 < height <= 500):
                raise ValueError(f"{code} 的静态画布尺寸不合法")
            world_tile = dict(kind="static", graphic=graphic, name=item["name"], material=material,
                              width=width, height=height, scale=4, anchor=[22 - width // 2, 44 - height],
                              faceNormals=face_normals, **{role: f"{code}-{suffix}.png" for suffix, (role, _) in roles.items()})
            manifest["tiles"] = [tile for tile in manifest["tiles"] if tile not in existing]
            manifest["tiles"].append(world_tile)
            updates[path] = json_bytes(manifest)
        elif (skara_tile is None or (skara_tile["width"], skara_tile["height"], skara_tile["scale"]) != (*logical_size, 4)
              or any(skara_tile.get(role) != path.name for role, path in files.items())):
            raise ValueError(f"{code} 与 {pack} 的游戏清单不匹配")

    for suffix, (role, _) in roles.items():
        path = files[role]
        target = f"{code}-{suffix}.png"
        pixels = path.read_bytes()
        if paths and hashlib.sha256(pixels).hexdigest() != item["channels"][suffix]["sha256"]:
            raise ValueError("登记时文件已变化")
        for pack in packs.values():
            updates[pack / target] = pixels
        source_name = f"{code}.png" if role == "albedo" else target
        updates[SOURCE_DIR / source_name] = pixels

    backup = stage_rollback(code, packs, updates)

    authored[graphic] = material
    existing = SKARA_PY.read_text()
    updates[SKARA_PY] = AUTHORED_RE.sub(lambda _: dump_authored(authored), existing, count=1).encode()
    review["items"] = [entry for entry in review["items"] if entry.get("hex") != code]
    updates[REVIEW_JSON] = json_bytes(review)
    if candidate is not None:
        meta_path = candidate / "meta.json"
        meta = read_json(meta_path) if meta_path.exists() else dict(item)
        meta.update(quality="high", status="reviewed", runtime_imported=True)
        updates[meta_path] = json_bytes(meta)
    shelved = load_shelved()
    shelved["items"] = [entry for entry in shelved["items"] if entry.get("hex") != code]
    shelved["count"] = len(shelved["items"])
    if SHELVED_JSON.exists():
        updates[SHELVED_JSON] = json_bytes(shelved)
        updates[SHELVED_MD] = render_shelved_md(shelved).encode()
    pending = build_pending(authored, review)
    registry = build_registry(authored, world_tile)
    updates[PENDING_JSON] = json_bytes(pending)
    updates[REGISTRY_JSON] = json_bytes(registry)
    updates[PENDING_MD] = render_pending_md(pending).encode()
    updates[REGISTRY_MD] = render_registry_md(registry).encode()
    commit_files(updates)
    detail = f"旧文件已备份到 {backup.name}。" if backup else "没有需要备份的旧文件。"
    return f"{code} 已通过、登记和导入。{detail}"


def refuse_reviewed(hex_code: str) -> str:
    """Archive a rejected candidate and remove it from the active review page."""
    code, review, item = review_candidate(hex_code)
    source = REVIEW_DIR / code
    if not source.is_dir() or source.is_symlink():
        raise ValueError(f"{code} 缺少候选文件夹")
    REFUSE_DIR.mkdir(exist_ok=True)
    destination = REFUSE_DIR / code
    if destination.exists():
        destination = REFUSE_DIR / f"{code}_{datetime.now():%Y%m%d_%H%M%S_%f}"
    source.rename(destination)
    try:
        review["items"] = [entry for entry in review["items"] if entry.get("hex") != code]
        meta_path = destination / "meta.json"
        meta = read_json(meta_path) if meta_path.exists() else dict(item)
        meta.update(status="refused", refused_at=datetime.now().isoformat(timespec="seconds"))
        if (destination / "master-cell.png").is_file():
            meta["master"] = str(destination / "master-cell.png")
        commit_files({meta_path: json_bytes(meta), REVIEW_JSON: json_bytes(review)})
    except Exception:
        destination.rename(source)
        raise
    return f"{code} 已从审核页隐藏，文件已移到 refuse/{destination.name}。"


if __name__ == "__main__":
    result = write_lists()
    print(result)
