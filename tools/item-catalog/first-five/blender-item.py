"""Build the first five queue slots as native Blender meshes and material variants."""
import argparse
import json
from math import cos, pi, radians, sin
from pathlib import Path
import re
from struct import unpack_from
import sys

import bmesh
import bpy

HERE = Path(__file__).absolute().parent
SPEC = json.loads((HERE / "spec.json").read_text())
PACKAGE = HERE.parents[2] / "art/item" / SPEC["assetVersion"]


def apply_uv(mesh):
    layer = mesh.uv_layers.new(name="Surface")
    for polygon in mesh.polygons:
        normal = polygon.normal
        depth_face = abs(normal.y) > .65
        for i in polygon.loop_indices:
            x, y, z = mesh.vertices[mesh.loops[i].vertex_index].co
            u = x if depth_face or abs(normal.z) > .65 else -y
            v = z if depth_face or abs(normal.z) < .65 else -y
            layer.data[i].uv = (u, v)


def profile(collection, name, points, side, depth, quality, family):
    size = len(points)
    vertices = [(side * x, y, z) for y in (-depth / 2, depth / 2) for x, z in points]
    faces = [list(range(size)), list(reversed(range(size, 2 * size)))]
    for i in range(size):
        j = (i + 1) % size
        faces.append([i, j, size + j, size + i])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    editor = bmesh.new()
    editor.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(editor, faces=list(editor.faces))
    editor.to_mesh(mesh)
    editor.free()
    apply_uv(mesh)
    join = mesh.attributes.new("bevel_weight_edge", "FLOAT", "EDGE")
    for i, edge in enumerate(mesh.edges):
        join.data[i].value = float(any(abs(mesh.vertices[v].co.x) > .00001 for v in edge.vertices))
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj["family"] = family
    bevel = obj.modifiers.new("Tool-cut arrises", "BEVEL")
    bevel.width = quality["bevelM"]
    bevel.segments = quality["bevelSegments"]
    bevel.limit_method = "WEIGHT"
    bevel.harden_normals = True
    return obj


def ring(data, segments):
    def contour(width, rise, indices):
        return [(width * sin(pi * i / segments) ** .82,
                data["centerY"] + rise * cos(pi * i / segments) - .030 * sin(pi * i / segments) ** 2)
                for i in indices]
    return contour(data["outerWidth"], data["outerRise"], range(segments + 1)) + contour(
        data["innerWidth"], data["innerRise"], range(segments, -1, -1))


def make_meshes(collection, item, lod):
    quality = SPEC["lod"][lod]
    if item["kind"] == "marker":
        width = item["markerWidth"] / 2
        profile(collection, "Editor-only allocation marker", [(-width, 0), (width, 0),
                (width, .008), (-width, .008)], 1, width * 2, {**quality, "bevelM": 0}, "marker")
        return
    geom = SPEC["ankh"]
    depth, side = geom["stoneDepth"], item["side"]
    profile(collection, "Chiseled half loop", ring(geom, quality["ringSegments"]),
            side, depth, quality, "stone")
    profile(collection, "Tapered upright", [(0, .003), (.118, .012), (.153, .80), (.113, 1.054), (0, 1.058)],
            side, depth, quality, "stone")
    profile(collection, "Raised cross arm", [(0, .727), (.382, .738), (.493, .797),
            (geom["armReach"], .902), (.455, .943), (.308, .852), (0, .841)],
            side, depth * .94, quality, "stone")
    profile(collection, "Bronze collar", [(0, .693), (.157, .693), (.164, .746), (0, .752)],
            side, depth + .040, quality, "bronze")
    if lod == "high":
        for face in (-1, 1):
            for x, z in ((.081, .72), (.34, .811), (.421, .85)):
                bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=.021,
                                                     location=(x * side, -.110 * face, z))
                boss = bpy.context.object
                collection.objects.link(boss)
                for owner in tuple(boss.users_collection):
                    if owner != collection:
                        owner.objects.unlink(boss)
                boss.name = "Inset gilt boss"
                boss.scale.y = .54
                boss["family"] = "bronze"
    angle = radians(item["yawDegrees"])
    for obj in collection.objects:
        x, y, z = obj.location
        obj.location = (x * cos(angle) - y * sin(angle), x * sin(angle) + y * cos(angle), z)
        obj.rotation_euler.z = angle


def material(family, lod, condition, tint=None):
    name = f"{family}-{condition}-{lod}"
    mat = bpy.data.materials.new(name)
    mat.use_fake_user = True
    mat.use_nodes = True
    tree = mat.node_tree
    shader = tree.nodes.get("Principled BSDF")
    mat["hueEditable"] = family != "marker"
    if family == "marker":
        shader.inputs["Alpha"].default_value = 0
        mat.diffuse_color = (.7, .45, .05, 0)
        mat.surface_render_method = "BLENDED"
        return mat
    textures = {}
    for channel in ("albedo", "normal", "orm"):
        path = PACKAGE / "textures" / lod / f"{name.removesuffix('-' + lod)}-{channel}.png"
        node = tree.nodes.new("ShaderNodeTexImage")
        node.label = channel
        node.image = bpy.data.images.load(str(path), check_existing=True)
        node.image.colorspace_settings.name = "sRGB" if channel == "albedo" else "Non-Color"
        node.image.pack()
        textures[channel] = node
    hue = tree.nodes.new("ShaderNodeMix")
    hue.data_type = "RGBA"
    hue.name = hue.label = "Hue Tint"
    hue.blend_type = "MULTIPLY"
    hue.inputs[0].default_value = 1
    input_a = next(socket for socket in hue.inputs if socket.identifier == "A_Color")
    input_b = next(socket for socket in hue.inputs if socket.identifier == "B_Color")
    input_b.default_value = (*tint, 1) if tint else (1, 1, 1, 1)
    tree.links.new(textures["albedo"].outputs["Color"], input_a)
    tree.links.new(next(socket for socket in hue.outputs if socket.identifier == "Result_Color"), shader.inputs["Base Color"])
    normal = tree.nodes.new("ShaderNodeNormalMap")
    tree.links.new(textures["normal"].outputs["Color"], normal.inputs["Color"])
    tree.links.new(normal.outputs["Normal"], shader.inputs["Normal"])
    orm = tree.nodes.new("ShaderNodeSeparateColor")
    tree.links.new(textures["orm"].outputs["Color"], orm.inputs["Color"])
    tree.links.new(orm.outputs["Green"], shader.inputs["Roughness"])
    tree.links.new(orm.outputs["Blue"], shader.inputs["Metallic"])
    group = bpy.data.node_groups.get("glTF Material Output")
    if group is None:
        group = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        group.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    output = tree.nodes.new("ShaderNodeGroup")
    output.node_tree = group
    tree.links.new(orm.outputs["Red"], output.inputs["Occlusion"])
    for node, xy in ((textures["albedo"], (-700, 280)), (textures["normal"], (-700, -80)),
                     (textures["orm"], (-700, -410)), (hue, (-360, 300)), (normal, (-360, -75)),
                     (orm, (-360, -410)), (output, (-70, -410)), (shader, (-60, 300))):
        node.location = xy
    return mat


def export_collection(collection, filename):
    bpy.ops.object.select_all(action="DESELECT")
    for mesh in collection.objects:
        mesh.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(filename), export_format="GLB", use_selection=True,
                            export_apply=True, export_animations=False, export_extras=True)


def build(graphic, output, tint):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    item = SPEC["items"][graphic]
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene["Graphic"] = graphic
    scene["Product"] = SPEC["assetVersion"]
    scene["MarkerOnly"] = item["kind"] == "marker"
    output.mkdir(parents=True, exist_ok=True)
    for lod in SPEC["lod"]:
        collection = bpy.data.collections.new(lod.upper())
        scene.collection.children.link(collection)
        make_meshes(collection, item, lod)
        families = {mesh["family"] for mesh in collection.objects}
        variants = {condition: {family: material(family, lod, condition, tint) for family in sorted(families)}
                    for condition in ("new", "aged")}
        for condition in ("aged", "new"):
            for mesh in collection.objects:
                mesh.data.materials.clear()
                mesh.data.materials.append(variants[condition][mesh["family"]])
            suffix = "-hue" if tint else ""
            export_collection(collection, output / f"{graphic}-blender-{lod}-{condition}{suffix}.glb")
    bpy.data.collections["LOW"].hide_viewport = bpy.data.collections["LOW"].hide_render = True
    bpy.ops.object.select_all(action="DESELECT")
    if not tint:
        bpy.ops.wm.save_as_mainfile(filepath=str(output / f"{graphic}.blend"))


def uo_tint(path, choice):
    text = choice.strip()
    if not re.fullmatch(r"(?:[0-9]+|0[xX][a-fA-F0-9]+)", text):
        raise ValueError("Invalid Hue number")
    raw = int(text, 16 if text.lower().startswith("0x") else 10)
    index = (raw & 0x7fff) - 1
    data = path.read_bytes()
    offset = 4 + index // 8 * 708 + index % 8 * 88
    if not 0 <= raw <= 65535 or index < 0 or offset + 88 > len(data):
        raise ValueError("Hue number outside this palette")
    color = unpack_from("<H", data, offset + 48)[0]
    rgb = [round((color >> shift & 31) * 255 / 31) / 255 for shift in (10, 5, 0)]
    return [channel / 12.92 if channel <= .04045 else ((channel + .055) / 1.055) ** 2.4 for channel in rgb]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=PACKAGE / "exports" / "blender")
    parser.add_argument("--only", choices=SPEC["items"])
    parser.add_argument("--tint-linear", nargs=3, type=float, metavar=("R", "G", "B"))
    parser.add_argument("--hues-file", type=Path)
    parser.add_argument("--hue-id")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if bool(args.hues_file) != bool(args.hue_id) or (args.hues_file and args.tint_linear):
        parser.error("Supply --hues-file and --hue-id together, or --tint-linear")
    tint = uo_tint(args.hues_file, args.hue_id) if args.hues_file else args.tint_linear
    if tint and not all(0 <= c <= 1 for c in tint):
        parser.error("Linear RGB color channels must be in [0, 1]")
    for graphic in [args.only] if args.only else SPEC["items"]:
        build(graphic, args.output, tint)
