"""Render rigid, zero-deformation 4x 5-channel HD waterwheel animations (3D6C-3D6F & 3DD8-3DDB) in Blender.

Applies the exact UO oblique orthographic projection directly to mesh vertices and uses
a shader-based waterline plane clip + Apple Metal Cycles for physically rigid 11.25-deg
per-frame 8-spoke rotation, eliminating rim morphing, vanishing spokes, and slime flickering.
"""

import math
import os
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

OUT = Path(
    "/Users/forrrest/projects/TazUO/art/item/animated-statics-fix/wheels/blender"
)
OUT.mkdir(parents=True, exist_ok=True)

W1, H1 = 178, 162
SCALE = 4
W4, H4 = W1 * SCALE, H1 * SCALE

# Exact fitted oblique projection parameters from native 3D6C..3D6F (in native 1x px units)
CX, CY = 124.5, 91.5
R_X = 52.2
R_UY = -41.2
R_UZ = 57.6
AX_X = 16.8
AX_Y = 18.6
WATERLINE_SUM = 250.5

# Tightened normalized wheel geometry matching native 3D6C..3D6F rims & hub
R_OUT = 0.968
R_IN = 0.818
RIM_THICK = 0.255
HUB_R = 0.270
HUB_LEN = 1.24
SPOKE_COUNT = 8
SPOKE_W = 0.086
SPOKE_T = 0.165
PADDLE_DEPTH = 0.205
PADDLE_THICK = 0.048
THETA_BASE = float(os.environ.get("WW_THETA0", "22.0"))
THETA_STEP = float(os.environ.get("WW_STEP", "11.25"))


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def enable_metal_gpu(scene):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        gpu_ok = False
        for d in prefs.devices:
            if d.type == "METAL":
                d.use = True
                gpu_ok = True
            else:
                d.use = False
        if gpu_ok:
            scene.cycles.device = "GPU"
            print("Using Cycles METAL GPU", flush=True)
            return
    except (RuntimeError, AttributeError, KeyError, TypeError) as e:
        print("Metal GPU init fallback to CPU:", e, flush=True)
    scene.cycles.device = "CPU"


def make_oblique_matrix():
    tx = CX - W1 / 2.0
    ty = H1 / 2.0 - CY
    return Matrix(
        (
            (AX_X, R_X, 0.0, tx),
            (-AX_Y, -R_UY, R_UZ, ty),
            (28.0, -14.0, 8.0, 0.0),
            (0.0, 0.0, 0.0, 1.0),
        )
    )


def add_waterline_clip(nt, shader_out):
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sub = nt.nodes.new("ShaderNodeMath")
    sub.operation = "SUBTRACT"
    thresh = WATERLINE_SUM - (W1 + H1) / 2.0
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = thresh

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")

    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], sub.inputs[0])
    nt.links.new(sep.outputs["Y"], sub.inputs[1])
    nt.links.new(sub.outputs["Value"], gt.inputs[0])
    nt.links.new(gt.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(shader_out, mix.inputs["1"] if "1" in mix.inputs else mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    return mix.outputs["Shader"]


def make_wood_material(
    name, base_col, mid_col, dark_col, rough_base=0.72, grain_scale=0.11, rings=False
):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough_base
    bsdf.inputs["Specular IOR Level"].default_value = 0.35

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    if rings:
        mp.inputs["Scale"].default_value = (1.0, 3.0, 3.0)
    else:
        mp.inputs["Scale"].default_value = (
            grain_scale * 24.0,
            grain_scale * 5.0,
            grain_scale * 24.0,
        )

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 5.5
    noise.inputs["Detail"].default_value = 12.0
    noise.inputs["Roughness"].default_value = 0.70
    noise.inputs["Distortion"].default_value = 1.5

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "RINGS" if rings else "BANDS"
    wave.rings_direction = "X"
    wave.bands_direction = "Y"
    wave.inputs["Scale"].default_value = 4.2 if rings else 3.4
    wave.inputs["Distortion"].default_value = 3.2 if rings else 6.0
    wave.inputs["Detail"].default_value = 8.0

    mix_f = nt.nodes.new("ShaderNodeMix")
    mix_f.data_type = "FLOAT"
    mix_f.inputs["Factor"].default_value = 0.60 if rings else 0.50

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.14
    ramp.color_ramp.elements[0].color = (*dark_col, 1.0)
    mid_el = ramp.color_ramp.elements.new(0.50)
    mid_el.color = (*mid_col, 1.0)
    ramp.color_ramp.elements[-1].position = 0.86
    ramp.color_ramp.elements[-1].color = (*base_col, 1.0)

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 26.0
    ao_mix = nt.nodes.new("ShaderNodeMix")
    ao_mix.data_type = "RGBA"
    ao_mix.blend_type = "MULTIPLY"
    ao_mix.inputs["Factor"].default_value = 0.62

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.55

    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], mix_f.inputs["A"])
    nt.links.new(wave.outputs["Fac"], mix_f.inputs["B"])
    nt.links.new(mix_f.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], ao_mix.inputs["A"])
    nt.links.new(ao.outputs["Color"], ao_mix.inputs["B"])
    nt.links.new(ao_mix.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(mix_f.outputs["Result"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    clipped = add_waterline_clip(nt, bsdf.outputs["BSDF"])
    nt.links.new(clipped, out.inputs["Surface"])
    return mat


def make_iron_material(
    name, base_col=(0.095, 0.115, 0.135), rough_base=0.48, metallic=0.45
):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough_base
    bsdf.inputs["Specular IOR Level"].default_value = 0.45

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 14.0
    noise.inputs["Detail"].default_value = 8.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.20
    ramp.color_ramp.elements[0].color = (
        base_col[0] * 0.45,
        base_col[1] * 0.45,
        base_col[2] * 0.45,
        1.0,
    )
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = (
        base_col[0] * 1.65,
        base_col[1] * 1.65,
        base_col[2] * 1.65,
        1.0,
    )

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 22.0
    ao_mix = nt.nodes.new("ShaderNodeMix")
    ao_mix.data_type = "RGBA"
    ao_mix.blend_type = "MULTIPLY"
    ao_mix.inputs["Factor"].default_value = 0.55

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.45

    nt.links.new(tc.outputs["Generated"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], ao_mix.inputs["A"])
    nt.links.new(ao.outputs["Color"], ao_mix.inputs["B"])
    nt.links.new(ao_mix.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    clipped = add_waterline_clip(nt, bsdf.outputs["BSDF"])
    nt.links.new(clipped, out.inputs["Surface"])
    return mat


def make_bevel_ring_mesh(name, r_out, r_in, thick, x_center, segments=64, chamf=0.014):
    """Chamfered 8-point cross-section wooden rim for crisp bevel highlights."""
    mesh = bpy.data.meshes.new(name)
    x0, x1 = x_center - thick * 0.5, x_center + thick * 0.5
    # 8-vertex chamfered rectangle profile in (x, r)
    prof = [
        (x0 + chamf, r_out),
        (x1 - chamf, r_out),
        (x1, r_out - chamf),
        (x1, r_in + chamf),
        (x1 - chamf, r_in),
        (x0 + chamf, r_in),
        (x0, r_in + chamf),
        (x0, r_out - chamf),
    ]
    n_p = len(prof)
    verts, faces = [], []
    for i in range(segments):
        a = 2.0 * math.pi * i / segments
        ca, sa = math.cos(a), math.sin(a)
        for px, pr in prof:
            verts.append((px, pr * ca, pr * sa))
    for i in range(segments):
        j = (i + 1) % segments
        for k in range(n_p):
            kn = (k + 1) % n_p
            faces.append((i * n_p + k, i * n_p + kn, j * n_p + kn, j * n_p + k))
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    return mesh


def make_box_mesh(name, size, loc, rot_x):
    sx, sy, sz = size
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    raw = [
        (-hx, -hy, -hz),
        (hx, -hy, -hz),
        (hx, hy, -hz),
        (-hx, hy, -hz),
        (-hx, -hy, hz),
        (hx, -hy, hz),
        (hx, hy, hz),
        (-hx, hy, hz),
    ]
    R = Matrix.Rotation(rot_x, 3, "X")
    L = Vector(loc)
    verts = [tuple(R @ Vector(v) + L) for v in raw]
    faces = [
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (2, 3, 7, 6),
        (0, 4, 7, 3),
        (1, 2, 6, 5),
    ]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    return mesh


def make_cyl_mesh(name, radius, depth, x_center, segments=48):
    mesh = bpy.data.meshes.new(name)
    x0, x1 = x_center - depth * 0.5, x_center + depth * 0.5
    verts, faces = [], []
    for i in range(segments):
        a = 2.0 * math.pi * i / segments
        ca, sa = math.cos(a), math.sin(a)
        verts.append((x0, radius * ca, radius * sa))
        verts.append((x1, radius * ca, radius * sa))
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((2 * i, 2 * i + 1, 2 * j + 1, 2 * j))
    faces.append(tuple(2 * i for i in range(segments - 1, -1, -1)))
    faces.append(tuple(2 * i + 1 for i in range(segments)))
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    return mesh


def build_and_render():
    clear_scene()
    scene = bpy.context.scene
    enable_metal_gpu(scene)
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.render.film_transparent = True
    scene.render.resolution_x = W4
    scene.render.resolution_y = H4
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.05

    # Rich warm medieval oak calibrated to native 3D6F & SkaraHD warm timber aesthetic
    mat_rim = make_wood_material(
        "OakRim",
        base_col=(0.240, 0.112, 0.036),
        mid_col=(0.125, 0.055, 0.017),
        dark_col=(0.032, 0.013, 0.004),
        rough_base=0.72,
    )
    mat_spoke = make_wood_material(
        "OakSpoke",
        base_col=(0.295, 0.148, 0.052),
        mid_col=(0.165, 0.076, 0.025),
        dark_col=(0.044, 0.019, 0.006),
        rough_base=0.68,
    )
    mat_hub = make_wood_material(
        "OakHub",
        base_col=(0.335, 0.175, 0.062),
        mid_col=(0.185, 0.092, 0.032),
        dark_col=(0.050, 0.022, 0.007),
        rough_base=0.66,
        rings=True,
    )
    mat_paddle = make_iron_material(
        "WetSlatePaddle", base_col=(0.125, 0.148, 0.172), rough_base=0.50, metallic=0.35
    )
    mat_iron = make_iron_material(
        "ForgedIron", base_col=(0.048, 0.052, 0.058), rough_base=0.42, metallic=0.72
    )

    P = make_oblique_matrix()

    def add_part(name, mesh, mat, rotating=False):
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.data.materials.append(mat)
        base_verts = [v.co.copy() for v in mesh.vertices]
        return obj, base_verts, rotating

    parts = []
    # Double chamfered wooden oak rims (warm wood top edge visible, no dull grey band covering top!)
    parts.append(
        add_part(
            "FrontRim",
            make_bevel_ring_mesh("FrontRim", R_OUT, R_IN, RIM_THICK, 0.0),
            mat_rim,
            False,
        )
    )
    parts.append(
        add_part(
            "BackRim",
            make_bevel_ring_mesh("BackRim", R_OUT, R_IN, RIM_THICK, -1.0),
            mat_rim,
            False,
        )
    )
    # Inner recessed wooden groove ring on front face for laminated plank realism
    parts.append(
        add_part(
            "FrontTrim",
            make_bevel_ring_mesh(
                "FrontTrim",
                R_IN + 0.028,
                R_IN + 0.002,
                RIM_THICK * 1.06,
                0.0,
                chamf=0.006,
            ),
            mat_spoke,
            False,
        )
    )

    # Central carved wooden axle hub with end-grain rings + crisp dark forged iron collar & pin
    parts.append(
        add_part(
            "HubDrum", make_cyl_mesh("HubDrum", HUB_R, HUB_LEN, -0.5), mat_rim, False
        )
    )
    parts.append(
        add_part(
            "HubCollar",
            make_cyl_mesh("HubCollar", HUB_R + 0.014, 0.15, 0.08),
            mat_iron,
            False,
        )
    )
    parts.append(
        add_part(
            "HubFace",
            make_cyl_mesh("HubFace", HUB_R * 0.80, 0.12, 0.18),
            mat_hub,
            False,
        )
    )
    parts.append(
        add_part(
            "HubPin", make_cyl_mesh("HubPin", HUB_R * 0.28, 0.14, 0.24), mat_iron, False
        )
    )

    # Rotating 8 spokes (front + back) + 8 transverse angled paddles + forged iron rim straps/bolts
    spoke_len = (R_IN + 0.04) - (HUB_R - 0.04)
    spoke_r_mid = (R_IN + 0.04 + HUB_R - 0.04) * 0.5
    paddle_r = (R_OUT + R_IN) * 0.5 - 0.015
    for i in range(SPOKE_COUNT):
        ang = 2.0 * math.pi * i / SPOKE_COUNT
        ca, sa = math.cos(ang), math.sin(ang)
        parts.append(
            add_part(
                f"SpokeF_{i}",
                make_box_mesh(
                    f"SpokeF_{i}",
                    (SPOKE_T, spoke_len, SPOKE_W),
                    (0.0, spoke_r_mid * ca, spoke_r_mid * sa),
                    ang,
                ),
                mat_spoke,
                True,
            )
        )
        parts.append(
            add_part(
                f"SpokeB_{i}",
                make_box_mesh(
                    f"SpokeB_{i}",
                    (SPOKE_T, spoke_len, SPOKE_W),
                    (-1.0, spoke_r_mid * ca, spoke_r_mid * sa),
                    ang,
                ),
                mat_spoke,
                True,
            )
        )
        # Forged iron rim-joint strap + rivets at each spoke junction
        parts.append(
            add_part(
                f"StrapF_{i}",
                make_box_mesh(
                    f"StrapF_{i}",
                    (RIM_THICK + 0.045, 0.135, 0.045),
                    (0.0, (R_OUT - 0.075) * ca, (R_OUT - 0.075) * sa),
                    ang,
                ),
                mat_iron,
                True,
            )
        )
        # Transverse wet slate-iron water paddle/bucket between front & back rims
        p_ang = ang + math.pi / SPOKE_COUNT
        pca, psa = math.cos(p_ang), math.sin(p_ang)
        parts.append(
            add_part(
                f"Paddle_{i}",
                make_box_mesh(
                    f"Paddle_{i}",
                    (1.0 - RIM_THICK * 0.45, PADDLE_DEPTH, PADDLE_THICK),
                    (-0.5, paddle_r * pca, paddle_r * psa),
                    p_ang + 0.32,
                ),
                mat_paddle,
                True,
            )
        )
        parts.append(
            add_part(
                f"Bucket_{i}",
                make_box_mesh(
                    f"Bucket_{i}",
                    (1.0 - RIM_THICK * 0.48, PADDLE_DEPTH * 0.62, PADDLE_THICK * 0.85),
                    (-0.5, (R_IN + 0.025) * pca, (R_IN + 0.025) * psa),
                    p_ang - 0.52,
                ),
                mat_rim,
                True,
            )
        )

    cam_data = bpy.data.cameras.new("IsoCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = float(W1)
    cam_data.clip_start = 1.0
    cam_data.clip_end = 1000.0
    cam = bpy.data.objects.new("IsoCam", cam_data)
    bpy.context.collection.objects.link(cam)
    cam.location = (0.0, 0.0, 300.0)
    cam.rotation_euler = (0.0, 0.0, 0.0)
    scene.camera = cam

    world = bpy.data.worlds.new("World")
    scene.world = world
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.58, 0.54, 0.49, 1.0)
    bg.inputs["Strength"].default_value = 1.05

    key_data = bpy.data.lights.new("KeyLight", type="SUN")
    key_data.energy = 3.1
    key_data.angle = math.radians(16.0)
    key = bpy.data.objects.new("KeyLight", key_data)
    bpy.context.collection.objects.link(key)
    key.rotation_euler = (math.radians(34), math.radians(-32), math.radians(16))

    fill_data = bpy.data.lights.new("FillLight", type="SUN")
    fill_data.energy = 0.72
    fill_data.angle = math.radians(52.0)
    fill = bpy.data.objects.new("FillLight", fill_data)
    bpy.context.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(54), math.radians(38), math.radians(-26))

    frame_map = [
        ("3D6C", THETA_BASE + 0.0 * THETA_STEP),
        ("3D6D", THETA_BASE + 1.0 * THETA_STEP),
        ("3D6E", THETA_BASE + 2.0 * THETA_STEP),
        ("3D6F", THETA_BASE + 3.0 * THETA_STEP),
    ]
    for code, deg in frame_map:
        R = Matrix.Rotation(math.radians(deg), 4, "X")
        for obj, base_verts, rotating in parts:
            M = P @ R if rotating else P
            mesh = obj.data
            for v, bco in zip(mesh.vertices, base_verts):
                v.co = M @ bco
            mesh.update()
        scene.render.filepath = str(OUT / f"{code}-render.png")
        bpy.ops.render.render(write_still=True)
        print(f"Rendered {code} at {deg:.2f} deg", flush=True)


if __name__ == "__main__":
    build_and_render()
