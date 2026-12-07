"""Read catalog evidence from Memento Item.cs v5 and v14 saves without loading a server."""
from collections import Counter, defaultdict
from mmap import ACCESS_READ, mmap
import re
from struct import Struct, unpack_from

INDEX = Struct("<iiqi")


class Record:
    def __init__(self, data, pos, end):
        self.data, self.pos, self.end = data, pos, end

    def skip(self, count):
        self.pos += count
        if self.pos > self.end or count < 0:
            raise ValueError("truncated item record")

    def read(self, fmt):
        shape = Struct("<" + fmt)
        pos = self.pos
        self.skip(shape.size)
        values = shape.unpack_from(self.data, pos)
        return values[0] if len(values) == 1 else values

    def encoded(self):
        number = 0
        for shift in range(0, 35, 7):
            byte = self.read("B")
            number |= (byte & 127) << shift
            if byte < 128:
                return number
        raise ValueError("invalid encoded integer")

    def string(self, nullable=True, decode=False):
        if nullable and not self.read("B"):
            return None
        size = self.encoded()
        pos = self.pos
        self.skip(size)
        return self.data[pos:self.pos].decode("utf-8", errors="replace") if decode else None


def current_prefix(reader):
    reader.skip(5)  # Purchased + EnchantMod
    for _ in range(10):
        reader.string()  # color metadata
    reader.skip(11)
    for _ in range(3):
        reader.encoded()
    reader.skip(4)
    reader.encoded()
    reader.encoded()
    reader.string()
    reader.skip(6)
    for _ in range(6):
        reader.string()
    reader.skip(8)
    reader.string()
    reader.skip(6)
    reader.encoded()
    reader.skip(8)
    graphic_override, override_hue = reader.read("ii")
    reader.skip(4)
    reader.string()

    return graphic_override, override_hue


def saved_item(reader, version):
    graphic_override, override_hue = current_prefix(reader) if version == 14 else (0, 0)
    flags = reader.read("I")
    if flags & ~0x7FFFFFF:
        raise ValueError("unknown Item.SaveFlag")
    if version == 5:
        reader.skip(8)  # last moved delta ticks
    else:
        reader.encoded()  # last moved minutes
    if flags & 1:
        reader.skip(1)
    if flags & 2 and reader.read("B"):
        reader.skip(29)  # map, two Point3D, parent serial
    if flags & 4:
        reader.skip(1)
    x = y = z = 0
    if flags & 8 and version == 5:
        x, y, z = reader.read("iii")
    elif flags & 8:
        x, y, z = (reader.encoded() for _ in range(3))
        x, y, z = (value - 2**32 if value & 2**31 else value for value in (x, y, z))
    else:
        if flags & 0x80000:
            x, y = reader.read("BB")
        elif flags & 0x40000:
            x, y = reader.read("hh")
        if flags & 0x20000:
            z = reader.read("b")
    number = reader.encoded if version == 14 else lambda: reader.read("i")
    item_id = number() if flags & 0x10 else 0
    hue = number() if flags & 0x20 else 0
    if flags & 0x40:
        number()
    if flags & 0x80:
        reader.skip(1)
    if flags & 0x100:
        reader.string()
    parented = bool(flags & 0x200)
    if parented:
        reader.skip(4)
    if flags & 0x400:
        reader.skip(reader.read("i") * 4)
    if flags & 0x1000000:
        reader.encoded()
    elif flags & 0x800:
        reader.skip(8)
    facet = reader.read("B") if flags & 0x1000 else 255
    if version == 5:
        visible = reader.read("B") if flags & 0x2000 else 1
        movable = reader.read("B") if flags & 0x4000 else 1
        impl_flags = visible | (movable << 1)
    else:
        impl_flags = reader.encoded() if flags & 0x100000 else 3
    return item_id, graphic_override, override_hue, facet, (x, y, z), hue, parented, impl_flags


def house_foundation(reader):
    # HouseFoundation writes its design states before the base Item header.
    reader.skip(20)
    reader.skip(4 * reader.read("i"))
    current_components = Counter()
    for state in range(3):
        design_version, component_version = reader.read("ii")
        if design_version != 0 or component_version not in {0, 1}:
            raise ValueError("unsupported house design state")
        reader.skip(32)
        length = reader.read("i")
        if length < 0:
            raise ValueError("invalid house component count")
        if state == 0:
            for _ in range(length):
                graphic, _, _, _, flags = reader.read("HhhhI")
                if component_version == 0 and graphic >= 0x4000:
                    graphic -= 0x4000
                if flags:
                    current_components[graphic] += 1
        else:
            reader.skip(length * 12)
        reader.skip(12 * reader.read("i"))
        reader.skip(4)
    return current_components


def multi_types(source):
    if source is None:
        return {"Server.Multis.HouseFoundation"}
    graph = defaultdict(set)
    for area in ("Scripts/Items/Houses", "Scripts/Items/Boats", "System/Items"):
        directory = source / area
        if not directory.is_dir():
            raise ValueError(f"Missing server source directory {directory}")
        for path in directory.rglob("*.cs"):
            content = path.read_text(encoding="utf-8-sig", errors="replace")
            if not re.search(r"\bnamespace\s+Server\.Multis\b", content):
                continue
            for child, parent in re.findall(r"\bclass\s+(\w+)\s*:\s*(?:Server\.Multis\.)?(\w+)", content):
                graph[parent].add(child)
    descendants = {"BaseMulti", "BaseHouse", "BaseBoat"}
    remaining = list(descendants)
    while remaining:
        for name in graph[remaining.pop()] - descendants:
            descendants.add(name)
            remaining.append(name)
    return {"Server.Multis." + name for name in descendants}


def usage(root, region=None, server_source=None):
    index = (root / "Items.idx").read_bytes()
    declared = unpack_from("<i", index)[0]
    if declared * INDEX.size + 4 != len(index):
        raise ValueError("Memento Items.idx record count mismatch")
    types = Record((root / "Items.tdb").read_bytes(), 0, (root / "Items.tdb").stat().st_size)
    names = [types.string(nullable=False, decode=True) for _ in range(types.read("i"))]
    observed, overrides, coverage = defaultdict(Counter), defaultdict(Counter), Counter()
    region_items = []
    multi_observed, custom_components = defaultdict(Counter), Counter()
    multi_classes = multi_types(server_source)
    with (root / "Items.bin").open("rb") as stream, mmap(stream.fileno(), 0, access=ACCESS_READ) as data:
        for type_id, _, start, length in INDEX.iter_unpack(memoryview(index)[4:]):
            coverage["indexed"] += 1
            if start < 0 or length < 4 or start + length > len(data) or not 0 <= type_id < len(names):
                coverage["invalidIndex"] += 1
                continue
            reader = Record(data, start, start + length)
            version = reader.read("i")
            custom = None
            try:
                if version == 5 and names[type_id] == "Server.Multis.HouseFoundation":
                    custom = house_foundation(reader)
                    version = reader.read("i")
                if version not in {5, 14}:
                    coverage[f"unsupportedVersion:{version}"] += 1
                    continue
                graphic, override, override_hue, facet, (x, y, z), hue, parented, properties = saved_item(reader, version)
                if not 0 <= graphic <= 0xFFFF or not 0 <= override <= 0xFFFF:
                    raise ValueError("unexpected graphic range")
            except (ValueError, IndexError):
                coverage["invalidItem"] += 1
                continue
            coverage["decoded"] += 1
            movable = bool(properties & 2)
            is_multi = names[type_id] in multi_classes
            if is_multi:
                coverage["multis"] += 1
            if custom is not None:
                coverage["customHouseDesigns"] += 1
                custom_components.update(custom)
            target = multi_observed if is_multi else observed
            target[graphic].update(["instances", "movable" if movable else "immovable",
                                      "contained" if parented else "world" if facet != 255 else "internal"])
            if not is_multi and override and override != graphic:
                overrides[graphic][override] += 1
            if region and not is_multi and not parented and facet == region[0] and region[1] <= x <= region[3] and region[2] <= y <= region[4]:
                region_items.append((graphic, x, y, z, hue, names[type_id]))
    return observed, overrides, coverage, region_items, multi_observed, custom_components
