"""Bake an original patrol outfit as orthographic sprites in Blender."""
import json
import math
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

OUT = Path(sys.argv[sys.argv.index("--") + 1])
OUT.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 12
scene.cycles.use_denoising = True
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.resolution_x = 224
scene.render.resolution_y = 288
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
world = bpy.data.worlds.new("Slate ambient")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (.34, .44, .54, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = .55
scene.world = world

def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()

camera_data = bpy.data.cameras.new("Orthographic sprite camera")
camera = bpy.data.objects.new("Orthographic sprite camera", camera_data)
scene.collection.objects.link(camera)
camera.location = (6, -2.8, 4.4)
aim(camera, (0, 0, .91))
camera_data.type = "ORTHO"
camera_data.ortho_scale = 2.34
scene.camera = camera

for name, pos, power, color, size in [
    ("Key", (0, -4, 5.2), 375, (1, .91, .81), 3.2),
    ("Sky", (4, 1, 4), 205, (.64, .79, 1), 3),
    ("Rim", (-3, 1, 3), 160, (1, .88, .72), 2.4),
]:
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.color, data.shape, data.size = power, color, "DISK", size
    light = bpy.data.objects.new(name, data)
    scene.collection.objects.link(light)
    light.location = pos
    aim(light, (0, 0, .9))

def material(name, rgb, metallic=0, rough=.6):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = rough
    return mat

skin = material("Warm skin", (.50, .245, .135))
hair = material("Chestnut", (.064, .027, .016))
linen = material("Slate linen", (.105, .152, .187))
pants = material("Charcoal cloth", (.075, .097, .109))
leather = material("Oxblood leather", (.17, .060, .037))
trim = material("Aged brass", (.56, .34, .105), .67, .32)
steel = material("Blue steel", (.32, .40, .43), .50, .40)
edge = material("Polished steel", (.53, .59, .61), .58, .29)
cloth = material("Deep teal wool", (.051, .242, .227))
hem = material("Faded teal embroidery", (.26, .49, .36))
dark = material("Deep lining", (.038, .029, .024))
geometry = {}

def register(obj, group, mat):
    geometry.setdefault(group, []).append(obj)
    obj.data.materials.append(mat)
    return obj

def ellipsoid(group, pt, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, location=pt)
    obj = register(bpy.context.object, group, mat)
    obj.scale = scale
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj

def tapered(group, start, end, r1, r2, mat, vertices=12):
    start, end = Vector(start), Vector(end)
    axis = end - start
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=r1, radius2=r2,
                                  depth=axis.length, location=(start+end)/2)
    obj = register(bpy.context.object, group, mat)
    obj.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()
    for poly in obj.data.polygons:
        poly.use_smooth = len(poly.vertices) == 4
    return obj

def mesh(group, name, verts, faces, mat, thickness=0):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    register(obj, group, mat)
    if thickness:
        mod = obj.modifiers.new("Edge thickness", "SOLIDIFY")
        mod.thickness = thickness
    return obj

def plate(group, name, outline, center, normal, mat, edge_mat):
    verts = [tuple(Vector(center)+Vector(normal)*.04), *outline]
    faces = [(0, i+1, (i+1) % len(outline)+1) for i in range(len(outline))]
    mesh(group, name, verts, faces, mat, .025)
    for a, b in zip(outline, (*outline[1:], outline[0])):
        tapered(group, a, b, .013, .013, edge_mat, 8)

def build_pose(action, frame):
    move = action != "stand"
    run = action == "run"
    phase = frame * math.tau / 10
    wave, swing = math.cos(phase), math.sin(phase)
    bob = (.022 if run else .012) * math.cos(2 * phase) if move else 0
    ylean = -.12 if run else -.05 if move else 0
    hip_z = .92 + bob
    shoulder_z = 1.47 + bob
    ellipsoid("body", (0, ylean*.80, 1.23+bob), (.249, .132, .33), linen)
    ellipsoid("body", (0, 0, hip_z), (.180, .135, .125), pants)
    tapered("body", (0, ylean, 1.48+bob), (0, ylean-.025, 1.63+bob), .076, .073, skin)
    head = (0, ylean-.032, 1.713+bob)
    ellipsoid("body", head, (.104, .106, .139), skin)
    ellipsoid("body", (0, head[1]+.024, head[2]+.066), (.110, .103, .083), hair)
    ellipsoid("body", (.062, head[1]+.027, head[2]+.020), (.051, .076, .082), hair)
    ellipsoid("body", (.006, head[1]-.066, head[2]-.048), (.074, .033, .036), hair)
    ellipsoid("body", (.010, head[1]-.092, head[2]+.002), (.032, .027, .026), skin)
    ellipsoid("body", (.092, head[1]-.008, head[2]-.010), (.023, .032, .039), skin)
    ellipsoid("body", (.057, head[1]-.086, head[2]+.030), (.013, .006, .005), dark)
    ellipsoid("armor", (0, ylean-.024, 1.274+bob), (.226, .133, .248), steel)
    for i in range(3):
        z = 1.09+bob+i*.071
        ellipsoid("armor", (0, ylean-.044, z), (.229-i*.006, .127, .064), steel)
        tapered("armor", (-.158, ylean-.146, z-.018), (.158, ylean-.146, z-.018), .007, .007, edge)
    ellipsoid("armor", (0, -.013, .997+bob), (.206, .149, .047), leather)
    ellipsoid("armor", (.025, -.156, .999+bob), (.049, .020, .035), trim)
    tapered("armor", (.16, ylean-.106, 1.435+bob), (-.13, -.128, 1.13+bob), .025, .023, leather)
    anchors = {"root": (0, 0, 0)}
    for side in (-1, 1):
        leg_wave = wave * side
        leg_swing = swing * side
        reach = (.35 if run else .24) * leg_wave if move else -.037*side
        lift = (max(0, .15-leg_swing)*.32 if run else
                max(0, -leg_swing)*.17 if move else 0)
        hip = (.117*side, 0, hip_z)
        knee = (.129*side, reach*.54-.09-lift*.38, .53+lift*.42+bob)
        ankle = (.14*side, reach+.05*lift, .115+lift)
        tapered("body", hip, knee, .111, .079, pants)
        ellipsoid("body", knee, (.08, .080, .082), pants)
        tapered("body", knee, ankle, .076, .046, pants)
        cuff = tuple(Vector(knee).lerp(Vector(ankle), .38))
        tapered("boots", ankle, cuff, .058, .082, leather)
        ellipsoid("boots", (ankle[0], ankle[1]-.066, ankle[2]-.039), (.072, .146, .069), leather)
        ellipsoid("boots", (ankle[0], ankle[1]-.069, ankle[2]-.079), (.072, .146, .022), dark)
        tapered("boots", (cuff[0], cuff[1], cuff[2]-.025), cuff, .082, .087, dark)
        shoulder = (.218*side, ylean, shoulder_z)
        elbow = (.279*side, ylean+.061+(.086 if run else .047)*leg_wave, 1.247+bob)
        wrist = (.30*side, ylean-.203+(.108 if run else .064)*leg_wave, 1.165+bob+(.056 if run else .026)*leg_swing)
        tapered("body", shoulder, elbow, .082, .058, linen)
        tapered("body", elbow, wrist, .062, .038, linen)
        tapered("armor", tuple(Vector(elbow).lerp(Vector(wrist), .33)), wrist, .057, .046, leather)
        for band in range(3):
            pad = (shoulder[0]+side*(.027+band*.025), shoulder[1], shoulder[2]+.031-band*.029)
            ellipsoid("armor", pad, (.097-band*.013, .096-band*.012, .042), steel)
        anchors[f"shoulder_{side}"] = shoulder
        anchors[f"wrist_{side}"] = wrist
        anchors[f"ankle_{side}"] = ankle
        ellipsoid("body", wrist, (.047, .060, .044), skin)
        if side == -1:
            axis = Vector((-.05, -.48, .88 if move else .69)).normalized()
            hand = Vector(wrist)
            guard = hand + axis*.071
            tip = guard + axis*.56
            transverse = Vector((.96, 0, .09)).normalized()
            tapered("sword", hand-axis*.081, guard, .020, .025, dark)
            ellipsoid("sword", hand-axis*.077, (.028,.028,.028), trim)
            tapered("sword", guard-transverse*.092, guard+transverse*.092, .018, .018, trim, 8)
            root = guard + axis*.019
            mid = root + axis*.34
            ridge = Vector((0, -.014, .005))
            verts = [root-transverse*.034, root+ridge, root+transverse*.034,
                     mid-transverse*.025, mid+ridge, mid+transverse*.025, tip]
            mesh("sword", "Tempered leaf blade", [tuple(v) for v in verts],
                 [(0,1,4,3),(3,4,6)], edge, .013)
            mesh("sword", "Blade facet", [tuple(v) for v in verts],
                 [(1,2,5,4),(4,5,6)], steel, .013)
        else:
            sx, sy, sz = wrist
            face = lambda u, v: (sx+.084+u*.115, sy-.02+u, sz+v)
            outline = [face(-.15,.18), face(-.085,.23), face(.093,.21),
                       face(.153,.12), face(.128,-.097), face(.005,-.239),
                       face(-.127,-.127), face(-.16,.025)]
            plate("shield", "Patrol kite shield", outline, face(0,0), (1,0,0), cloth, trim)
            ellipsoid("shield", (sx+.133, sy-.02, sz+.020), (.046,.061,.061), steel)
            for sign in (-1,1):
                tapered("shield", (sx+.127,sy-.02,sz-.07),
                        (sx+.118,sy-.02+.084*sign,sz-.116), .011,.008, hem, 8)
    # A shared attachment line and the same cloth topology at every time sample.
    cols, rows = 10, 12
    verts = []
    for j in range(rows+1):
        t = j/rows
        for i in range(cols+1):
            u = (i/cols)*2-1
            x = u*(.183+.102*t) + (swing*.047*t*t if move else 0)
            billow = (.33 if run else .18 if move else .11) * t**1.4
            y = ylean+.076+.09*(1-u*u)+billow+.021*math.cos(8*u-phase)*t
            z = shoulder_z+.037-.94*t + (.14 if run else .045 if move else 0)*t*t
            z += u*u*.065*t
            verts.append((x,y,z))
    faces = [(j*(cols+1)+i, j*(cols+1)+i+1, (j+1)*(cols+1)+i+1, (j+1)*(cols+1)+i)
             for j in range(rows) for i in range(cols)]
    cape = mesh("cloak", "Wool mantle", verts, faces, cloth, .014)
    cape.data.materials.append(hem)
    for idx, poly in enumerate(cape.data.polygons):
        poly.use_smooth = True
        if idx//cols == rows-1:
            poly.material_index = 1
    for side in (-1,1):
        ellipsoid("cloak", (.143*side, ylean-.073, shoulder_z+.044), (.034,.026,.032), trim)

    return anchors

def bake(name):
    scene.render.filepath = str(OUT / (name + ".png"))
    bpy.ops.render.render(write_still=True)

metadata = {}
for action, count in (("stand", 1), ("walk", 10), ("run", 10)):
    for frame in range(count):
        name = f"{action}-{frame:02}"
        anchors = build_pose(action, frame)
        metadata[name] = {}
        for key, position in anchors.items():
            projection = world_to_camera_view(scene, camera, Vector(position))
            metadata[name][key] = [projection.x*224, (1-projection.y)*288]
        bake(name)
        for group in geometry:
            for other, objects in geometry.items():
                for obj in objects:
                    obj.hide_render = other != group
            bake(f"{name}-{group}")
        for objects in geometry.values():
            for obj in objects:
                bpy.data.objects.remove(obj, do_unlink=True)
        geometry.clear()
(OUT / "anchors.json").write_text(json.dumps(metadata, indent=2) + "\n")
