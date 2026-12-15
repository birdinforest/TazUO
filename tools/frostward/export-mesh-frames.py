"""Export the Frostward GLB's animated world-space triangles for TazUO.

Run inside Blender with --background --python FILE -- INPUT.glb OUTPUT.mesh.
The client projects these XYZ vertices through the UO world camera.
"""
import math
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Vector


source, destination = map(Path, sys.argv[sys.argv.index("--") + 1 :])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(source))
scene = bpy.context.scene
objects = [obj for obj in scene.objects if obj.type == "MESH"]
if not objects:
    raise ValueError("Frostward GLB contains no meshes")
light = Vector((-0.45, 0.3, 1)).normalized()
frames = []
for index in range(46):
    time = index / 30 * scene.render.fps
    scene.frame_set(math.floor(time), subframe=time % 1)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    triangles = []
    for obj in objects:
        evaluated = obj.evaluated_get(depsgraph)
        if evaluated.matrix_world.to_scale().length < 0.085:
            continue
        mesh = evaluated.to_mesh()
        mesh.calc_loop_triangles()
        warm = any(slot.material and "ember" in slot.material.name.lower() for slot in obj.material_slots)
        color = (255, 169, 81) if warm else (140, 219, 255)
        for triangle in mesh.loop_triangles:
            corners = [evaluated.matrix_world @ mesh.vertices[i].co for i in triangle.vertices]
            normal = (corners[1] - corners[0]).cross(corners[2] - corners[0]).normalized()
            strength = 0.57 + max(0, normal.dot(light)) * 0.43
            rgba = tuple(round(channel * strength) for channel in color) + (245,)
            triangles.append(struct.pack("<9f4B", *(c for corner in corners for c in corner), *rgba))
        evaluated.to_mesh_clear()
    frames.append(triangles)

destination.parent.mkdir(parents=True, exist_ok=True)
with destination.open("wb") as output:
    output.write(struct.pack("<4sHH", b"FRW1", 30, len(frames)))
    for triangles in frames:
        output.write(struct.pack("<H", len(triangles)))
        output.writelines(triangles)
