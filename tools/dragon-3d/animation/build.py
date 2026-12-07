"""Build a skinned Dragon 0x003D motion study from the supplied Tripo FBX."""
import argparse
from collections import defaultdict
import hashlib
import json
from math import cos, pi, radians, sin
from pathlib import Path
import struct
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from poses import EVENTS, LOOPS, POSES

Z = Vector((0, 0, 1))
IDENTITY = (1, 0, 0, 0)
STEP = 2  # 2 Blender frames at 25 Hz = 80 ms per source slot.
FORWARD = Vector((-.941, -.338, 0)).normalized()
LEFT = Z.cross(FORWARD)
SOURCE_PREFIX = {
    0: "tripo::Root", 1: "tripo::Spine_0", 2: "tripo::Spine_1",
    4: "tripo::Head_0", 5: "tripo::Head_1", 6: "tripo::Head_2", 7: "tripo::Head_3",
    18: "tripo::Spine_2", 19: "tripo::Spine_3",
    **{60 + i: f"tripo::Tail_{i}" for i in range(6)},
}
NAMES = {
    0: "pelvis", 1: "spine", 2: "chest", 3: "neck_base", 4: "neck_lower",
    5: "neck_upper", 6: "skull", 7: "muzzle", 58: "sacrum",
    **{59 + i: f"tail_{i + 1:02}" for i in range(7)},
}
for side, indices, splits in (
    ("L", range(8, 18), (2, 2, 3)), ("R", range(32, 43), (2, 3, 3)),
):
    labels = ["wing_shoulder", "wing_forearm", "wing_wrist"]
    labels += [f"wing_ray_{digit}_{i + 1}" for digit, count in enumerate(splits, 1) for i in range(count)]
    NAMES.update(zip(indices, (f"{label}.{side}" for label in labels), strict=True))

LEGS = {
    "fore.L": (18, 19, 20, 21), "fore.R": (43, 44, 45, 46),
    "hind.L": (66, 67, 68, 69), "hind.R": (80, 81, 82, 83),
}
for part, ids in LEGS.items():
    limb, side = part.split(".")
    for index, name in zip(ids, ("girdle", "upper", "lower", "foot"), strict=True):
        NAMES[index] = f"{limb}_{name}.{side}"
for part, limbs in {
    "fore.L": ((22, 23, 24), (25, 26, 27), (28, 29, 30), (31,)),
    "fore.R": ((47, 48), (49, 50, 51), (52, 53, 54), (55, 56, 57)),
    "hind.L": ((70, 71, 72), (73, 74, 75), (76, 77, 78), (79,)),
    "hind.R": ((84, 85, 86), (87, 88), (89, 90)),
}.items():
    limb, side = part.split(".")
    for toe, joints in enumerate(limbs, 1):
        for i, index in enumerate(joints, 1):
            NAMES[index] = f"{limb}_toe_{toe}_{i}.{side}"

ANIMATED = ("motion", *(NAMES[i] for i in (1, 2, 3, 4, 5, 6, 8, 9, 10, 17, 32, 33, 34, 42)),
            *(NAMES[i] for ids in LEGS.values() for i in ids),
            *(NAMES[i] for i in range(59, 66)), "jaw")
WINGS = (
    ("L", 8, 9, 10, 17, LEFT), ("R", 32, 33, 34, 42, -LEFT),
)


def source_name(index):
    return SOURCE_PREFIX.get(index, f"bone_{index}")


def smoothstep(low, high, value):
    t = min(1, max(0, (value - low) / (high - low)))
    return t * t * (3 - 2 * t)


def import_rig(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path))
    arm, = (obj for obj in bpy.data.objects if obj.type == "ARMATURE")
    mesh, = (obj for obj in bpy.data.objects if obj.type == "MESH")
    assert set(arm.data.bones.keys()) == {source_name(i) for i in range(91)}
    assert set(mesh.vertex_groups.keys()) == set(arm.data.bones.keys())
    for obj in (arm, mesh):
        error = obj.matrix_world - Matrix.Identity(4)
        assert max(abs(value) for row in error for value in row) < 1e-6, obj.matrix_world
    arm.name, mesh.name = "Dragon 0x003D", "Red Dragon • Tripo mesh"
    for index, name in NAMES.items():
        old = source_name(index)
        arm.data.bones[old].name = name
        # Blender propagates bone renames into the bound mesh groups.
        assert mesh.vertex_groups.get(name) is not None, name

    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    bones = arm.data.edit_bones
    root = bones.new("motion")
    root.head, root.tail = (0, 0, 0), (0, 0, .12)
    root.use_deform = False
    bones["pelvis"].parent = root
    bones["pelvis"].head = bones["sacrum"].head
    bones["pelvis"].tail = bones["pelvis"].head + FORWARD * .075
    bones["sacrum"].tail = bones[NAMES[59]].head
    jaw = bones.new("jaw")
    jaw.parent = bones["skull"]
    jaw.head = bones["skull"].head + FORWARD * .025 + Z * .013
    jaw.tail = jaw.head + FORWARD * .083 + Z * .012
    # Align editable joint axes with the actual next joint without moving any
    # joint origins. Skip branched joints, which retain their own orientation.
    for start, end in ((1, 2), (2, 3), (58, 59)):
        bones[NAMES[start]].tail = bones[NAMES[end]].head
    bpy.ops.object.mode_set(mode="OBJECT")

    categories = {}
    for bone in arm.data.bones:
        name = bone.name
        collection, palette = (
            ("Motion", "THEME04") if name == "motion" else
            ("Face and neck", "THEME03") if name.startswith(("neck", "skull", "muzzle", "jaw")) else
            ("Wings", "THEME02") if name.startswith("wing") else
            ("Legs and paws", "THEME05") if name.startswith(("fore", "hind")) else
            ("Tail", "THEME06") if name.startswith("tail") else
            ("Torso", "THEME01")
        )
        if collection not in categories:
            categories[collection] = arm.data.collections.new(collection)
        categories[collection].assign(bone)
        bone.color.palette = palette
        arm.pose.bones[name].rotation_mode = "QUATERNION"
    arm.show_in_front = False
    arm.data.display_type = "STICK"
    mesh.modifiers[0].use_deform_preserve_volume = False
    return arm, mesh


def soften_skin(mesh, names):
    """Spread sharp auto-weight changes along the mesh, with more diffusion on membranes."""
    count = len(mesh.data.vertices)
    weights = np.zeros((count, len(names)), dtype=np.float32)
    positions = np.empty(count * 3, dtype=np.float32)
    mesh.data.vertices.foreach_get("co", positions)
    positions = positions.reshape(-1, 3)
    for vertex in mesh.data.vertices:
        for influence in vertex.groups:
            weights[vertex.index, influence.group] = influence.weight
    initial_sums = weights.sum(axis=1)

    links = np.empty(len(mesh.data.edges) * 2, dtype=np.int32)
    mesh.data.edges.foreach_get("vertices", links)
    links = links.reshape(-1, 2)
    links = np.concatenate((links, links[:, ::-1], np.repeat(np.arange(count)[:, None], 2, axis=1)))
    links = links[links[:, 0].argsort(kind="stable")]
    owners, adjacent = links.T
    first = np.searchsorted(owners, np.arange(count))
    lengths = np.linalg.norm(positions[owners] - positions[adjacent], axis=1)
    conductivity = np.reciprocal(np.sqrt(np.maximum(lengths, .0018)))
    normalizers = np.add.reduceat(conductivity, first)
    conductivity = (conductivity / normalizers[owners])[:, None]

    wing_columns = [index for index, name in names.items() if name.startswith("wing_")]
    leg_columns = [index for index, name in names.items() if name.startswith(("fore_", "hind_"))]
    wing = weights[:, wing_columns].sum(axis=1)
    leg = weights[:, leg_columns].sum(axis=1)
    rate = (.18 + .55 * np.minimum(1, wing * 2.8) + .18 * leg).astype(np.float32)[:, None]
    for _ in range(22):
        neighborhood = np.add.reduceat(weights[adjacent] * conductivity, first, axis=0)
        weights += rate * (neighborhood - weights)
    return weights, int((initial_sums < 1e-7).sum())


def repair_weights(arm, mesh):
    names = {group.index: group.name for group in mesh.vertex_groups}
    weights, initial_empty = soften_skin(mesh, names)
    jaw = mesh.vertex_groups.new(name="jaw")
    hinge = arm.data.bones["jaw"].head_local
    jaw_vertices = 0
    recovered = 0
    discarded = 0.0
    face = [index for index, name in names.items() if name in {"skull", "muzzle", "neck_upper"}]
    for vertex, row in zip(mesh.data.vertices, weights, strict=True):
        untrimmed_total = float(row.sum())
        local = vertex.co - hinge
        advance, height = local.dot(FORWARD), local.z
        jaw_factor = (
            .92 * smoothstep(-.013, .037, advance)
            * (1 - smoothstep(-.006, .006, height - (.12 * advance - .008)))
            * smoothstep(-.043, -.014, height)
        )
        top = sorted(np.argpartition(row, -4)[-4:], key=lambda index: -row[index])
        jaw_share = 0.0
        if jaw_factor > .005:
            jaw_share = sum(row[index] for index in face) * jaw_factor
            for index in face:
                row[index] *= 1 - jaw_factor
            top = sorted(np.argpartition(row, -4)[-4:], key=lambda index: -row[index])
            if jaw_share > row[top[-1]]:
                top = top[:3]
                jaw_vertices += 1
            else:
                jaw_share = 0.0
        selected = {int(index): float(row[index]) for index in top if row[index] > .0001}
        if jaw_share:
            selected[jaw.index] = jaw_share
        if not selected:
            recovered += 1
            nearest = min((bone for bone in arm.data.bones if bone.use_deform),
                          key=lambda b: (vertex.co - b.head_local).length_squared)
            selected[mesh.vertex_groups[nearest.name].index] = 1.0
        total = sum(selected.values())
        discarded = max(discarded, max(0.0, untrimmed_total - total))
        for index in {group.group for group in vertex.groups} - selected.keys():
            mesh.vertex_groups[index].remove([vertex.index])
        for index, weight in selected.items():
            mesh.vertex_groups[index].add([vertex.index], weight / total, "REPLACE")
    return {"jawVertices": jaw_vertices, "sourceUnweightedVertices": initial_empty,
            "fallbackBoundVertices": recovered, "maximumTruncatedWeight": round(discarded, 6),
            "weightSmoothingPasses": 22}


class RigPose:
    """Pure forward kinematics for pose authoring before keyframe insertion."""
    def __init__(self, arm):
        self.arm = arm
        self.bones = arm.data.bones
        self.rest = {}
        for bone in self.bones:
            parent = bone.parent
            self.rest[bone.name] = (
                parent.matrix_local.inverted() @ bone.matrix_local if parent else bone.matrix_local.copy()
            )
        self.rotations = defaultdict(Quaternion)
        self.motion = Vector((0, 0, 0))

    def matrix(self, name):
        bone = self.bones[name]
        basis = self.rotations[name].to_matrix().to_4x4()
        if name == "motion":
            basis.translation = self.rest[name].to_3x3().inverted() @ self.motion
        matrix = self.rest[name] @ basis
        return self.matrix(bone.parent.name) @ matrix if bone.parent else matrix

    def point(self, name, endpoint=False):
        bone = self.bones[name]
        matrix = self.matrix(name)
        if endpoint:
            return matrix @ Vector((0, bone.length, 0))
        return matrix.translation

    def rotate(self, name, axis, degrees):
        if degrees:
            local_axis = self.matrix(name).to_quaternion().inverted() @ axis
            self.rotations[name] @= Quaternion(local_axis, radians(degrees))

    def apply_delta(self, name, correction):
        world = self.matrix(name).to_quaternion()
        self.rotations[name] @= world.inverted() @ correction @ world

    def aim(self, name, current, target):
        if min(current.length_squared, target.length_squared) > 1e-10:
            self.apply_delta(name, current.rotation_difference(target))

    def body_axis(self, axis, name="motion"):
        r = self.matrix(name).to_quaternion()
        bind = self.bones[name].matrix_local.to_quaternion()
        return r @ (bind.inverted() @ axis)

    def leg_to(self, upper, lower, foot, target):
        hip, knee, ankle = (self.point(name) for name in (upper, lower, foot))
        upper_length, lower_length = (knee - hip).length, (ankle - knee).length
        delta = target - hip
        direction = delta.normalized()
        reach = min(max(delta.length, abs(upper_length - lower_length) + .0004),
                    upper_length + lower_length - .001)
        # Keep the original knee bend direction when the ankle moves.
        pole = (knee - hip) - direction * (knee - hip).dot(direction)
        if pole.length < 1e-5:
            pole = direction.cross(LEFT)
        pole.normalize()
        along = (upper_length ** 2 + reach ** 2 - lower_length ** 2) / (2 * reach)
        bend = max(0, upper_length ** 2 - along ** 2) ** .5
        desired_knee = hip + direction * along + pole * bend
        desired_ankle = hip + direction * reach
        foot_orientation = self.matrix(foot).to_quaternion()
        self.aim(upper, knee - hip, desired_knee - hip)
        self.aim(lower, self.point(foot) - self.point(lower), desired_ankle - desired_knee)
        return foot_orientation


def animate_pose(arm, pose):
    r = RigPose(arm)
    get = pose.get
    body_pivot = arm.data.bones["pelvis"].head_local
    r.rotate("motion", LEFT, get("pitch", 0))
    r.rotate("motion", r.body_axis(FORWARD), get("roll", 0))
    r.motion = (
        body_pivot - r.point("pelvis") + Z * get("lift", 0) + FORWARD * get("slide", 0)
    )
    forward, left, up = (r.body_axis(axis) for axis in (FORWARD, LEFT, Z))
    pitch = get("neck", 0)
    for i, fraction in zip((3, 4, 5), (.42, .36, .22), strict=True):
        r.rotate(NAMES[i], left, pitch * fraction)
    r.rotate("skull", left, get("look", 0) - pitch * .83)
    r.rotate("jaw", left, get("jaw", 0) * .70)

    spread = get("wing", 0)
    extension = get("extension", min(1, max(0, (spread - 10) / 68)) * .65)
    for side, shoulder, forearm, wrist, ray, lateral in WINGS:
        side_sign = -1 if side == "L" else 1
        flare = spread + side_sign * get("lag", 0) * .72
        outward = r.body_axis(lateral)
        r.rotate(NAMES[shoulder], forward, side_sign * flare * .88)
        r.rotate(NAMES[forearm], forward, side_sign * flare * .12)
        r.rotate(NAMES[forearm], up, side_sign * get("wing_twist", 0) * -.62)
        r.rotate(NAMES[wrist], left, -get("wing_twist", 0) * .48)
        stack = get("stack", 0)
        upper_arm = r.point(NAMES[wrist]) - r.point(NAMES[shoulder])
        if stack:
            # The first death turns over with both wings piled on the same side.
            stacked_wrist = -LEFT + (FORWARD * (.44 if side == "L" else -.30)) + Z * (.22 if side == "L" else .04)
            r.aim(NAMES[shoulder], upper_arm, upper_arm.normalized().lerp(stacked_wrist.normalized(), stack))
        wrist_location = r.point(NAMES[wrist])
        outer_ray = r.point(NAMES[ray], endpoint=True) - wrist_location
        hand_angle = radians(get("hand", 0) + (3 if side == "R" else -3))
        spread_ray = outward * (cos(hand_angle) - get("inward", 0)) + up * sin(hand_angle) - forward * .29
        target_ray = outer_ray.normalized().lerp(spread_ray.normalized(), extension)
        if stack:
            stacked_tip = -LEFT * .95 - FORWARD * .46 + Z * (.10 if side == "L" else -.17)
            target_ray = target_ray.lerp(stacked_tip.normalized(), stack * .78)
        r.aim(NAMES[wrist], outer_ray, target_ray)
        r.rotate(NAMES[ray], forward, side_sign * get("hand", 0) * .045)

    air = get("air", 0)
    phase = get("gait")
    for limb, ids in LEGS.items():
        girdle, upper, lower, foot = (NAMES[i] for i in ids)
        side = 1 if limb.endswith(".L") else -1
        foreleg = limb.startswith("fore")
        r.rotate(girdle, forward, side * (-4 * air))
        ankle_bind = arm.data.bones[foot].head_local
        foot_anchor = ankle_bind.copy()
        # The supplied mesh is asymmetrically posed. Preserve its resting offsets,
        # moving the talon above the reference floor only during the swing phase.
        if phase is not None:
            stride = (phase + (.5 if side < 0 else 0) + (.34 if not foreleg else 0)) % 1
            if stride < .60:
                foot_anchor += FORWARD * (.055 - .118 * stride / .60)
            else:
                swing = (stride - .60) / .40
                foot_anchor += FORWARD * (-.063 + .118 * swing)
                foot_anchor += Z * (.038 if foreleg else .033) * sin(pi * swing)
        if foreleg and side < 0:
            foot_anchor += FORWARD * get("reach", 0) + Z * get("paw", 0)
        foot_anchor += Z * get("crouch", 0) * (.41 if foreleg else .26)
        local_anchor = r.matrix("motion") @ (r.bones["motion"].matrix_local.inverted() @ ankle_bind)
        tucked = local_anchor - forward * (.129 if foreleg else .147) + up * (.092 if foreleg else .086)
        target = foot_anchor.lerp(tucked, air)
        # During a roll let the paws follow the body enough to keep the shoulder
        # and hip joints on their own side, before solving the joint lengths.
        fall = smoothstep(12, 68, abs(get("roll", 0))) * (1 - air)
        target = target.lerp(local_anchor + up * .025, fall)
        foot_orientation = r.leg_to(upper, lower, foot, target)
        bind_orientation = r.bones[foot].matrix_local.to_quaternion()
        target_orientation = bind_orientation.slerp(foot_orientation, min(1, air + fall))
        r.apply_delta(foot, target_orientation @ r.matrix(foot).to_quaternion().inverted())
        r.rotate(foot, left, 22 * air)

    curl = get("tail_curl", 0)
    sweep = get("tail_sweep", 0)
    for i in range(7):
        name = NAMES[59 + i]
        r.rotate(name, up, sweep * (.10 + i * .028))
        r.rotate(name, left, curl * (-.16 + i * .074) + air * (8 if i < 2 else -2.5))
    return r


def write_clip(arm, label, group, poses):
    animation = arm.animation_data_create()
    clip = bpy.data.actions.new(label)
    clip.use_fake_user = True
    clip["graphic"] = "0x003D"
    clip["group"] = group
    clip["source_frames"] = len(poses)
    clip["source_frame_ms"] = 80
    clip["loop"] = group in LOOPS
    animation.action = clip
    previous = {}
    for index, parameters in enumerate([*poses, poses[0] if group in LOOPS else poses[-1]]):
        frame = 1 + index * STEP
        r = animate_pose(arm, parameters)
        root = arm.pose.bones["motion"]
        root.location = r.rest["motion"].to_3x3().inverted() @ r.motion
        root.keyframe_insert(data_path="location", frame=frame, group="Motion")
        for name in ANIMATED:
            bone = arm.pose.bones[name]
            rotation = r.rotations[name].normalized()
            if name in previous:
                rotation.make_compatible(previous[name])
            previous[name] = rotation.copy()
            bone.rotation_quaternion = rotation
            bone.keyframe_insert(data_path="rotation_quaternion", frame=frame, group=name)
    slot = animation.action_slot
    for layer in clip.layers:
        for strip in layer.strips:
            for curve in strip.channelbag(slot).fcurves:
                for sample in curve.keyframe_points:
                    sample.interpolation = "LINEAR"
    for name, source_frame in EVENTS.get(group, {}).items():
        clip.pose_markers.new(name).frame = 1 + source_frame * STEP
    clip.use_frame_range = True
    clip.frame_start = 1
    clip.frame_end = 1 + len(poses) * STEP
    animation.action = None
    track = animation.nla_tracks.new()
    track.name = label
    strip = track.strips.new(label, 1, clip)
    strip.action_slot = slot
    track.mute = True
    return clip, slot


def prepare_scene(arm):
    scene = bpy.context.scene
    scene.render.fps = 25
    scene.frame_start = 1
    camera = bpy.data.objects.new("Review · direction 2", bpy.data.cameras.new("Orthographic"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = "ORTHO"
    set_camera(camera, 2)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 10
    scene.world = bpy.data.worlds.new("Review")
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (.58, .58, .58, 1)
    bg.inputs[1].default_value = .85
    scene.view_settings.view_transform = "Standard"
    scene.render.film_transparent = True
    scene.render.resolution_x = 450
    scene.render.resolution_y = 380
    scene.render.resolution_percentage = 100
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    return scene


def frame_viewport(scene):
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                view = area.spaces.active
                view.region_3d.view_perspective = "ORTHO"
                view.region_3d.view_rotation = scene.camera.rotation_euler.to_quaternion()
                view.region_3d.view_location = (0, 0, .29)
                view.region_3d.view_distance = 1.42
                view.shading.color_type = "MATERIAL"


def set_camera(camera, direction):
    yaw = radians((2 - direction) * 45)
    offset = LEFT * cos(yaw) + FORWARD * sin(yaw) + Z * .42
    focus = Vector((0, 0, .31))
    camera.location = focus + offset.normalized() * 3
    camera.rotation_euler = (focus - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = 1.82 if direction != 2 else 1.36


def verify_skin(arm, mesh):
    weights = [tuple(weight.weight for weight in vertex.groups) for vertex in mesh.data.vertices]
    for index, values in enumerate(weights):
        assert 0 < len(values) <= 4 and abs(sum(values) - 1) < 1e-5, (index, values)
    arm.data.pose_position = "REST"
    evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    error = max((a.co - b.co).length for a, b in zip(mesh.data.vertices, evaluated.vertices, strict=True))
    arm.data.pose_position = "POSE"
    assert error < 1e-6, error
    return {"vertexCount": len(weights), "boneCount": len(arm.data.bones), "maxInfluences": max(map(len, weights)),
            "maximumRestVertexDelta": error}


def verify_glb(path, records, bone_count):
    with path.open("rb") as data:
        magic, version, length = struct.unpack("<4sII", data.read(12))
        chunk_size, chunk_type = struct.unpack("<I4s", data.read(8))
        assert magic == b"glTF" and version == 2 and length == path.stat().st_size
        assert chunk_type == b"JSON"
        gltf = json.loads(data.read(chunk_size))
    skin, = gltf["skins"]
    assert len(skin["joints"]) == bone_count
    clips = {animation["name"]: animation for animation in gltf["animations"]}
    assert set(clips) == {record["name"] for record in records}
    for record in records:
        clip = clips[record["name"]]
        times = [gltf["accessors"][sampler["input"]] for sampler in clip["samplers"]]
        assert min(sample["min"][0] for sample in times) == 0, record["name"]
        assert abs(max(sample["max"][0] for sample in times) * 1000 - record["durationMs"]) < .01, record["name"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("fbx", type=Path)
    parser.add_argument("reference", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    reference = json.loads((args.reference / "manifest.json").read_text())
    arm, mesh = import_rig(args.fbx.resolve())
    skin = repair_weights(arm, mesh)
    scene = prepare_scene(arm)
    skin.update(verify_skin(arm, mesh))
    for mat in mesh.data.materials:
        mat.diffuse_color = (.37, .075, .039, 1)
        for node in mat.node_tree.nodes:
            if node.type == "TEX_IMAGE" and node.image:
                colorspace = "sRGB" if "basecolor" in node.image.name else "Non-Color"
                node.image.colorspace_settings.name = colorspace
    bpy.ops.file.pack_all()
    records, actions = [], {}
    assert set(POSES) == {entry["group"] for entry in reference["actions"]}
    for entry in reference["actions"]:
        group = entry["group"]
        poses = POSES[group]
        assert set(entry["framesByDirection"].values()) == {len(poses)}, entry
        name = f"{group:02d} {entry['clip']}"
        actions[group] = write_clip(arm, name, group, poses)
        records.append({
            "name": name, "group": group, "label": entry["label"], "sourceFrames": len(poses),
            "durationMs": 80 * len(poses), "loop": group in LOOPS,
            "events": dict(EVENTS.get(group, {})), "referenceDirections": list(range(5)),
        })
    arm.animation_data.action = None
    scene.frame_end = int(actions[0][0].frame_end)
    scene.frame_set(1)
    bpy.ops.export_scene.gltf(
        filepath=str(output / "dragon-0x003D.glb"), export_format="GLB",
        export_animations=True, export_animation_mode="NLA_TRACKS", export_frame_range=False,
        export_force_sampling=True, export_optimize_animation_size=True, export_cameras=False,
        export_lights=False, export_all_influences=False, export_rest_position_armature=True,
        export_anim_slide_to_zero=True, export_yup=True,
    )
    verify_glb(output / "dragon-0x003D.glb", records, skin["boneCount"])
    clip, slot = actions[0]
    arm.animation_data.action, arm.animation_data.action_slot = clip, slot
    scene.frame_set(1)
    frame_viewport(scene)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output / "dragon-0x003D.blend"), compress=True)
    (output / "motions.json").write_text(json.dumps({
        "graphic": "0x003D", "sourceModel": args.fbx.name,
        "sourceModelSha256": hashlib.sha256(args.fbx.read_bytes()).hexdigest(),
        "sourceFrameMs": 80, "referenceFrameCount": reference["frameCount"],
        "references": reference["headings"], "skin": skin, "clips": records,
    }, ensure_ascii=False, indent=2) + "\n")
    print(f"Exported {len(records)} clips, {sum(r['sourceFrames'] for r in records)} unique pose slots, {skin}", flush=True)


if __name__ == "__main__":
    main()
