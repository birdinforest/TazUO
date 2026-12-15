"""Export a static GLB with its albedo textures for the registered world model loader."""
import json
import struct
import sys
from pathlib import Path

import bpy


source, destination = map(Path, sys.argv[sys.argv.index("--") + 1 :])
destination.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(source))

edge_specular = {"Raised bronze edging": 0.21, "Lower bronze perimeter": 0.12}
parts = []
for obj in sorted(bpy.context.scene.objects, key=lambda item: item.name):
    if obj.type != "MESH":
        continue
    mesh = obj.data
    mesh.calc_loop_triangles()
    if not mesh.uv_layers.active:
        continue
    uv = mesh.uv_layers.active.data
    normal_matrix = obj.matrix_world.to_3x3().inverted().transposed()
    for slot, material in enumerate(mesh.materials):
        triangles = [tri for tri in mesh.loop_triangles if tri.material_index == slot]
        if not triangles:
            continue
        shader = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        texture = shader.inputs["Base Color"].links[0].from_node.image
        if not texture.packed_file:
            raise ValueError(f"Expected packed albedo in {material.name}")
        part_id = f"medallion-{len(parts)}"
        (destination / f"{part_id}.png").write_bytes(bytes(texture.packed_file.data))
        vertices = []
        indices = []
        lookup = {}
        for triangle in triangles:
            for loop_id in triangle.loops:
                loop = mesh.loops[loop_id]
                position = obj.matrix_world @ mesh.vertices[loop.vertex_index].co
                normal = (normal_matrix @ mesh.corner_normals[loop_id].vector).normalized()
                u, v = uv[loop_id].uv
                vertex = (position.x, position.z, -position.y, normal.x, normal.z, -normal.y, u, 1 - v)
                if vertex not in lookup:
                    lookup[vertex] = len(vertices)
                    vertices.append(vertex)
                indices.append(lookup[vertex])
        if len(vertices) > 32767 or len(indices) > 196605:
            raise ValueError(f"Part is too large: {material.name}")
        geometry = destination / f"{part_id}.bin"
        with geometry.open("wb") as output:
            output.write(struct.pack("<4sII", b"WST1", len(vertices), len(indices)))
            for vertex in vertices:
                output.write(struct.pack("<8f", *vertex))
            output.write(struct.pack(f"<{len(indices)}H", *indices))
        part = {"mesh": geometry.name, "albedo": f"{part_id}.png"}
        if material.name == "bright-low-aged" and obj.name in edge_specular:
            part["specular"] = edge_specular[obj.name]
        parts.append(part)

if not parts:
    raise ValueError("No textured parts were exported.")
(destination / "manifest.json").write_text(json.dumps({
    "version": 1,
    "models": [{"graphic": graphic, "yaw": yaw, "scale": 2, "parts": parts}
               for graphic, yaw in ((0x7818, 0), (0x7819, 90))],
}, indent=2) + "\n")
