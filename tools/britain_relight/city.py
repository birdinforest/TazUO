"""Freeze the Britain v3 backlog. Only raw MUL anchors and de-lit concept crops enter the model."""

import argparse
import concurrent.futures
import json
import os
import re

import generate as g

ROOT = g.ROOT
CITY = g.OUT.parent / "relight-native"
TECH = {"17F3", "3400", "576F", "6519"}
INV = ROOT / "art/item/britain-hd-inventory/inventory.json"


def read(p):
    return json.loads(p.read_bytes())


def material(name):
    n = name.lower()
    if "ground" == n:
        return (
            "water",
            [1155, 355, 1260, 485],
            "blue green liquid ripples following the original ground fragment, broken glints, tileable edges",
        )
    if "slate" in n:
        return "slate", [590, 365, 655, 436], "overlapping blue gray slate courses"
    if "tile roof" in n:
        return "clay", [8, 252, 93, 310], "weathered terracotta tiles"
    if "palm" in n:
        return "straw", [57, 28, 200, 104], "interwoven dry golden thatch"
    if "tent" in n:
        return (
            "cloth",
            [1105, 135, 1148, 213],
            "muted heavy canvas, seams and wood fittings",
        )
    if "plaster" in n or "window" in n:
        return "plaster", [498, 522, 555, 570], "aged plaster, timber framing"
    if re.search(
        "iron|weapon|armor|mail|helm|shield|sword|axe|plate|scales|tinker|ore|light|torch|cand|lantern",
        n,
    ):
        return (
            "metal",
            [192, 351, 247, 408],
            "dark forged iron, steel, restrained brass and aged leather",
        )
    if re.search("rock|stone|dungeon|brick|ruin|chimney|fireplace|paver|floor tile", n):
        return (
            "stone",
            [642, 410, 690, 487],
            "rough cut masonry, subtle beveled edges and thin joints",
        )
    if re.search("leather|backpack|carcass", n):
        return (
            "leather",
            [148, 309, 182, 353],
            "worn leather and fine seams, match the original colors",
        )
    if "cart" in n:
        return "wood", [241, 378, 302, 437], "oak boards, iron axles and wooden wheels"
    if "barrel" in n or "crate" in n:
        return (
            "wood",
            [1175, 574, 1244, 659],
            "oak staves, wood grain and metal fittings, reproduce the specific visible contents",
        )
    if "gate" in n or "fence" in n:
        return "wood", [264, 269, 312, 350], "warm chestnut rails, keep gaps open"
    return (
        "wood",
        [499, 513, 603, 602],
        "worn warm timber, subtle end grain and joinery",
    )


def plan():
    import uo_comfy_ids as batch
    from uo_extract import placements

    os.environ["UO_CITY_ALL"] = "1"
    base, rows, audit = batch.inventory()
    frozen = CITY / "ids.txt"
    if not frozen.exists():
        frozen.write_text("".join(k + "\n" for k in audit["ids"]))
    ids = frozen.read_text().split()
    if (
        ids != audit["ids"]
        or audit["registryWithoutRuntime"]
        or audit["runtimeWithoutRegistry"]
    ):
        raise ValueError("Changed coverage")
    city = read(INV)["scans"]["base"]["city"]
    server = [
        [k, *p[:4]]
        for k, row in rows.items()
        for p in row["placements"]
        if "server" in p[4]
    ]
    actual = placements(
        base, set(rows), {"mask": city["maskInclusiveIntervalsByY"], "server": server}
    )
    for k in ids:
        if sorted(actual[k]) != sorted(rows[k]["placements"]):
            raise ValueError("Map mismatch: " + k)
    units = {}
    todo = set(ids) - TECH

    def add(pts):
        out = sorted({p[0] for p in pts} & todo)
        if not out:
            return
        names = list(dict.fromkeys(rows[p[0]]["name"] for p in pts))
        mat, box, style = material(names[0])
        name = "-".join(out)
        desc = (
            ("an assembled set of " if len(pts) > 1 else "one ")
            + " and ".join(names)
            + ", "
            + style
            + ". Match the exact projected sides, silhouette, original colors and pattern of image 1. Keep every opening, span and joint."
        )
        units[name] = {
            "points": pts,
            "box": box,
            "description": desc,
            "material": mat,
            "ids": out,
        }
        todo.difference_update(out)

    for group in read(CITY.parent / "families.json").values():
        add([[k, *v["mapXYZ"]] for k, v in group["items"].items()])
    if "1E79" in todo:
        add([[k, *actual[k][0][:3]] for k in ["1E79", "1E7A"]])
    # Prefer contiguous occurrences on one building, keeping groups compact.
    grid = {}
    for k in sorted(todo):
        if (
            rows[k]["category"] == "建筑与铺面"
            or k.startswith("5C")
            or rows[k]["name"] in ["chimney", "fireplace"]
        ):
            for x, y, z, *_ in actual[k]:
                grid.setdefault((x, y), []).append((k, x, y, z))
    for k in sorted(todo):
        if k not in todo:
            continue

        def neighbours(p, k=k):
            _, x, y, z = p
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                for q in grid.get((x + a, y + b), []):
                    if (
                        q[0] in todo
                        and abs(q[3] - z) <= 5
                        and rows[q[0]]["name"] == rows[k]["name"]
                    ):
                        yield q

        pos = [(k, *p[:3]) for p in actual[k]]
        start = max(pos, key=lambda p: len({t[0] for t in neighbours(p)}))
        pts = [start]
        for point in pts:
            for t in neighbours(point):
                if len(pts) < 5 and t[0] not in {q[0] for q in pts}:
                    pts.append(t)
        if len(pts) == 1:
            for t in neighbours(start):
                if t[0] == k:
                    pts.append(t)
                    break
        add(pts)
    assert not todo
    g.write(
        CITY / "plan.json",
        {
            "scope": audit["scope"],
            "inventorySHA": g.sha(INV.read_bytes()),
            "technical": sorted(TECH),
            "units": units,
            "ids": ids,
        },
    )
    print(len(ids), len(units), flush=True)


def configure():
    doc = read(CITY / "plan.json")
    if doc["inventorySHA"] != g.sha(INV.read_bytes()):
        raise ValueError("Inventory changed")
    g.OUT = CITY
    g.units = {
        k: (v["points"], v["box"], v["description"]) for k, v in doc["units"].items()
    }
    return doc


REPAIRS = {
    "19B7": "several separate scattered tiny brown hematite ore rocks with metallic facets. Empty magenta gaps between them. No containers, no tools.",
    "19B8": "a small pile of raw red-brown iron ore rocks with crystalline facets. Uneven rocks only. No holes or containers.",
    "18C7": "empty medieval tournament plate armor on a wooden horse shaped practice stand with a metal horse head, closed helmet, red plume, lance and shield, completely hollow, no face or person",
    "1E6E": "one solid flat pale sawn timber board with plain continuous grain and a slim rectangular edge, no panels or fittings",
    "1BD7": "one long narrow single plain oak board, fine linear orange wood grain, a solid strip without decoration, no frames",
    "1BDA": "one thin long smooth oak board, simple single rectangular solid plank with continuous orange woodgrain, no seams or fittings",
    "1B9B": "small loose pile of thin chopped sticks and rough dark wood branches, casual arrangement, no metal",
    "508D": "a wooden crate containing red cuts of raw steak and smoked ham hocks, visible bone and marbling",
    "50C6": "open square wooden crate filled to the top with fresh little green limes, every fruit is green. No bottles",
    "50C7": "open square wooden crate filled with ripe yellow lemons, only fruit and wood",
}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--plan", action="store_true")
    a.add_argument("--variant", default="b", choices=["a", "b", "c", "d"])
    a.add_argument("groups", nargs="*")
    args = a.parse_args()
    g.ensure_art_dir(CITY)
    if args.plan:
        plan()
    doc = configure()

    def job(k):
        try:
            info = doc["units"][k]
            direction = REPAIRS.get(k, info["description"])
            direction = re.sub(
                r"\b(blue green|blue gray|warm|dark|pale|orange|red-brown|brown|red|green|yellow|chestnut|golden)\b",
                "",
                direction,
            )
            g.run(k, args.variant, direction, native_color=True)
        except (OSError, RuntimeError, ValueError, KeyError) as e:
            print("FAILED", k, repr(e), flush=True)
            return k

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        errors = list(
            filter(
                None,
                pool.map(
                    job,
                    args.groups or (REPAIRS if args.variant == "d" else doc["units"]),
                ),
            )
        )
    if errors:
        raise SystemExit("Unfinished: " + ",".join(errors))


if __name__ == "__main__":
    main()
