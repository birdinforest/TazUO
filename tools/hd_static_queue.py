"""Build and update the Skara HD static review queue.

Registration source of truth is ``authored_statics`` in ``tools/skara-hd.py``.
A static in the SkaraHD manifest is pending until that map contains its graphic.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKARA_PY = ROOT / "tools/skara-hd.py"
MANIFEST = ROOT / "src/ClassicUO.Client/Data/WorldMaterials/SkaraHD/manifest.json"
CATALOG = Path("/Users/forrrest/projects/UO-Memento/art/skara-resource-catalog/catalog.json")
DOCS = ROOT / "docs"
PENDING_JSON = DOCS / "hd-static-pending.json"
REGISTRY_JSON = DOCS / "hd-static-registry.json"
REVIEW_JSON = DOCS / "hd-static-review.json"
PENDING_MD = DOCS / "高清素材待完成.md"
REGISTRY_MD = DOCS / "高清素材登记.md"
REVIEW_DIR = ROOT / "art/hd-static-review"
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
    return [tile for tile in payload["tiles"] if tile.get("kind") == "static"]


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


def build_pending(authored: dict[int, str] | None = None) -> dict:
    authored = load_authored() if authored is None else authored
    catalog = load_catalog()
    items = []
    for tile in load_manifest_statics():
        graphic = int(tile["graphic"])
        if graphic in authored:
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
    items.sort(key=lambda item: (BUCKET_ORDER[item["bucket"]], item["graphic"]))
    for index, item in enumerate(items, start=1):
        item["queue"] = index
        if index <= BATCH_SIZE:
            item["batch"] = 1
    return {
        "generatedAt": datetime.now().isoformat(timespec="seconds"),
        "order": "物体、建筑、地表与特效；组内按 Graphic 升序",
        "source": "SkaraHD manifest static tiles minus tools/skara-hd.py authored_statics",
        "count": len(items),
        "batchSize": BATCH_SIZE,
        "items": items,
    }


def build_registry(authored: dict[int, str] | None = None) -> dict:
    authored = load_authored() if authored is None else authored
    catalog = load_catalog()
    manifest = {int(tile["graphic"]): tile for tile in load_manifest_statics()}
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
        name = catalog_item.get("name") or known_names.get(graphic, "")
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
        "SkaraHD 清单中的静态精灵，尚未写入 `tools/skara-hd.py` 的 `authored_statics`。",
        "地表四档、共用材质色板和过渡遮罩不在这张登记表里，因此不进入本名单。",
        "",
        f"- 生成时间：{pending['generatedAt']}",
        f"- 总数：{pending['count']}",
        f"- 物体：{counts['物体']}，建筑：{counts['建筑']}，地表与特效：{counts['地表与特效']}",
        "- 排序：先物体，再建筑，再地表与特效；同一组内按 Graphic 升序。",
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


def register_reviewed(hex_code: str) -> str:
    """Copy a reviewed candidate into the authored set and drop it from the queues."""
    code = hex_code.strip().upper()
    if not re.fullmatch(r"[0-9A-F]{4}", code):
        raise ValueError("Graphic 需要是四位十六进制")
    graphic = int(code, 16)
    review = read_json(REVIEW_JSON)
    matches = [item for item in review.get("items", []) if item.get("hex") == code]
    if not matches:
        raise ValueError(f"{code} 不在待审核列表中")
    item = matches[0]
    candidate = REVIEW_DIR / code
    required = {
        "albedo": candidate / f"{code}-albedo.png",
        "normal": candidate / f"{code}-normal.png",
        "roughness": candidate / f"{code}-roughness.png",
        "ao": candidate / f"{code}-ao.png",
        "faces": candidate / f"{code}-faces.png",
    }
    missing = [name for name, path in required.items() if not path.is_file()]
    if missing:
        raise ValueError(f"{code} 缺少贴图：" + ", ".join(missing))

    material = str(item.get("material") or "detail")
    authored = load_authored()
    if graphic in authored and authored[graphic] != material:
        raise ValueError(f"{code} 已登记为 {authored[graphic]}，与待审核材质 {material} 不一致")

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = SKARA_DIR.parent / f"SkaraHD_backup_{code}_{stamp}"
    backup.mkdir(parents=True, exist_ok=False)
    for name, path in required.items():
        runtime_name = f"{code}-albedo.png" if name == "albedo" else path.name
        runtime = SKARA_DIR / runtime_name
        if runtime.is_file():
            (backup / runtime_name).write_bytes(runtime.read_bytes())
        runtime.write_bytes(path.read_bytes())
        source_name = f"{code}.png" if name == "albedo" else path.name
        (SOURCE_DIR / source_name).write_bytes(path.read_bytes())

    authored[graphic] = material
    save_authored(authored)
    review["items"] = [entry for entry in review["items"] if entry.get("hex") != code]
    write_json(REVIEW_JSON, review)
    refresh_documents()
    return f"{code} 已登记为 {material}，并从待完成名单移除。替换前的运行时贴图在 {backup.name}。"


if __name__ == "__main__":
    result = write_lists()
    print(result)
