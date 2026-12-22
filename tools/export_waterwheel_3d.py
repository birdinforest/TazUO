"""Export rigid 3D waterwheel models (3D6C & 3DD8) as GLB and .blend for TazUO's item model library.

Generates tileable PBR texture maps (sRGB albedo, tangent-space normal, linear ORM),
builds unskewed metric 3D geometry calibrated to UO scale (1 tile = 1.16 m, 1 Z = 0.126 m),
includes a rigid 360-degree linear rotation animation clip on the wheel rotor, and exports
self-contained GLBs ready for `tools/item-catalog/build.py register`.

Run via Blender:
  /Applications/Blender.app/Contents/MacOS/blender --background --factory-startup \
    --python tools/export_waterwheel_3d.py
"""

import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from art_storage import ensure_art_dir

OUT = ensure_art_dir(ROOT / "art/item/waterwheel-3d-v1")
TEX_DIR = OUT / "textures"

# Metric scale derived from native 3D6C/3DD8 (R_UZ = 57.6 px @ 4 px/Z = 1.8144 m radius, 1 tile = 1.16 m width)
WHEEL_RADIUS_M = 1.80
AXLE_SPAN_M = 1.16

# Normalized wheel geometry proportions matching tools/render_waterwheels.py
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

TEX_SIZE = 512


def _fbm_tileable(size, base_freq_x, base_freq_y, octaves=4, seed=42):
    """Deterministic tileable 2D fractional Brownian motion in [0, 1]."""
    rng = np.random.default_rng(seed)
    u = np.linspace(0.0, 2.0 * math.pi, size, endpoint=False)
    v = np.linspace(0.0, 2.0 * math.pi, size, endpoint=False)
    uu, vv = np.meshgrid(u, v, indexing="xy")
    acc = np.zeros((size, size), dtype=np.float32)
    amp = 0.5
    norm = 0.0
    for oct_i in range(octaves):
        fx = base_freq_x * (1 << oct_i)
        fy = base_freq_y * (1 << oct_i)
        for _ in range(3):
            kx = int(rng.integers(1, max(2, fx + 1))) * int(rng.choice([-1, 1]))
            ky = int(rng.integers(0, max(2, fy + 1))) * int(rng.choice([-1, 1]))
            phase = float(rng.uniform(0.0, 2.0 * math.pi))
            acc += amp * np.sin(kx * uu + ky * vv + phase)
            norm += amp
        amp *= 0.52
    acc = (acc / max(norm, 1e-6)) * 0.5 + 0.5
    return np.clip(acc, 0.0, 1.0)


def _height_to_normal(height, strength=2.2):
    """Convert tileable scalar height map [0, 1] to tangent-space RGB normal map [0, 1]."""
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = -dy
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack(
        [nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5], axis=-1
    )
    return np.clip(rgb, 0.0, 1.0)


def _linear_to_srgb(rgb):
    rgb = np.clip(rgb, 0.0, 1.0)
    return np.where(
        rgb <= 0.0031308, rgb * 12.92, 1.055 * np.power(rgb, 1.0 / 2.4) - 0.055
    )


def _save_png(path, rgb_float, colorspace="sRGB"):
    h, w, _ = rgb_float.shape
    img = bpy.data.images.new(
        path.name, width=w, height=h, alpha=False, float_buffer=False
    )
    img.colorspace_settings.name = colorspace
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(rgb_float, 0.0, 1.0)
    img.pixels.foreach_set(rgba[::-1].ravel())
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def generate_pbr_textures():
    """Generate tileable PBR albedo, normal, and ORM maps calibrated to render_waterwheels.py."""
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    u = np.linspace(0.0, 1.0, TEX_SIZE, endpoint=False)
    v = np.linspace(0.0, 1.0, TEX_SIZE, endpoint=False)
    uu, vv = np.meshgrid(u, v, indexing="xy")

    specs = [
        (
            "OakRim",
            "wood",
            (0.240, 0.112, 0.036),
            (0.125, 0.055, 0.017),
            (0.032, 0.013, 0.004),
            0.72,
            0.0,
            11,
        ),
        (
            "OakSpoke",
            "wood",
            (0.295, 0.148, 0.052),
            (0.165, 0.076, 0.025),
            (0.044, 0.019, 0.006),
            0.68,
            0.0,
            22,
        ),
        (
            "OakHub",
            "rings",
            (0.335, 0.175, 0.062),
            (0.185, 0.092, 0.032),
            (0.050, 0.022, 0.007),
            0.66,
            0.0,
            33,
        ),
        ("WetSlatePaddle", "metal", (0.125, 0.148, 0.172), None, None, 0.50, 0.35, 44),
        ("ForgedIron", "metal", (0.048, 0.052, 0.058), None, None, 0.42, 0.72, 55),
    ]

    paths = {}
    for name, kind, base_c, mid_c, dark_c, rough_base, metallic, seed in specs:
        if kind == "wood":
            n = _fbm_tileable(TEX_SIZE, 4, 16, octaves=4, seed=seed)
            bands = 0.5 + 0.5 * np.sin((vv * 14.0 + n * 2.2) * 2.0 * math.pi)
            fac = np.clip(0.5 * n + 0.5 * bands, 0.0, 1.0)
            height = fac
        elif kind == "rings":
            n = _fbm_tileable(TEX_SIZE, 6, 6, octaves=4, seed=seed)
            r = np.sqrt((uu - 0.5) ** 2 + (vv - 0.5) ** 2)
            rings = 0.5 + 0.5 * np.sin((r * 11.0 + n * 0.45) * 2.0 * math.pi)
            fac = np.clip(0.40 * n + 0.60 * rings, 0.0, 1.0)
            height = fac
        else:
            fac = _fbm_tileable(TEX_SIZE, 10, 10, octaves=4, seed=seed)
            height = fac

        if kind in ("wood", "rings"):
            c0 = np.array(dark_c, dtype=np.float32)
            c1 = np.array(mid_c, dtype=np.float32)
            c2 = np.array(base_c, dtype=np.float32)
            t = np.clip((fac - 0.14) / 0.72, 0.0, 1.0)
            low = c0[None, None, :] * (1.0 - t[:, :, None] * 2.0) + c1[
                None, None, :
            ] * (t[:, :, None] * 2.0)
            high = c1[None, None, :] * (1.0 - (t[:, :, None] - 0.5) * 2.0) + c2[
                None, None, :
            ] * ((t[:, :, None] - 0.5) * 2.0)
            albedo_lin = np.where(t[:, :, None] < 0.5, low, high)
            ao = np.clip(0.76 + 0.24 * fac, 0.0, 1.0)
            rough = np.clip(rough_base + (0.5 - fac) * 0.18, 0.25, 0.95)
            metal = np.full_like(ao, metallic)
            normal_strength = 2.4
        else:
            b = np.array(base_c, dtype=np.float32)
            t = np.clip((fac - 0.20) / 0.62, 0.0, 1.0)
            scale = 0.45 + 1.20 * t
            albedo_lin = np.clip(b[None, None, :] * scale[:, :, None], 0.0, 1.0)
            ao = np.clip(0.80 + 0.20 * fac, 0.0, 1.0)
            rough = np.clip(rough_base + (0.5 - fac) * 0.16, 0.18, 0.85)
            metal = np.full_like(ao, metallic)
            normal_strength = 1.8

        albedo_srgb = _linear_to_srgb(albedo_lin)
        normal = _height_to_normal(height, strength=normal_strength)
        orm = np.stack([ao, rough, metal], axis=-1)

        p_alb = TEX_DIR / f"{name}-albedo.png"
        p_nrm = TEX_DIR / f"{name}-normal.png"
        p_orm = TEX_DIR / f"{name}-orm.png"
        _save_png(p_alb, albedo_srgb, "sRGB")
        _save_png(p_nrm, normal, "Non-Color")
        _save_png(p_orm, orm, "Non-Color")
        paths[name] = (p_alb, p_nrm, p_orm)
    return paths


def make_pbr_material(name, tex_paths):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Specular IOR Level"].default_value = 0.40
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    p_alb, p_nrm, p_orm = tex_paths

    n_alb = nt.nodes.new("ShaderNodeTexImage")
    n_alb.image = bpy.data.images.load(str(p_alb), check_existing=True)
    n_alb.image.colorspace_settings.name = "sRGB"
    n_alb.image.pack()
    nt.links.new(n_alb.outputs["Color"], bsdf.inputs["Base Color"])

    n_nrm = nt.nodes.new("ShaderNodeTexImage")
    n_nrm.image = bpy.data.images.load(str(p_nrm), check_existing=True)
    n_nrm.image.colorspace_settings.name = "Non-Color"
    n_nrm.image.pack()
    nrm_map = nt.nodes.new("ShaderNodeNormalMap")
    nrm_map.inputs["Strength"].default_value = 0.85
    nt.links.new(n_nrm.outputs["Color"], nrm_map.inputs["Color"])
    nt.links.new(nrm_map.outputs["Normal"], bsdf.inputs["Normal"])

    n_orm = nt.nodes.new("ShaderNodeTexImage")
    n_orm.image = bpy.data.images.load(str(p_orm), check_existing=True)
    n_orm.image.colorspace_settings.name = "Non-Color"
    n_orm.image.pack()
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(n_orm.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    # Standard glTF 2.0 Occlusion output group recognized by Blender glTF exporter
    group = bpy.data.node_groups.get("glTF Material Output")
    if group is None:
        group = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        group.interface.new_socket(
            name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat"
        )
    gltf_out = nt.nodes.new("ShaderNodeGroup")
    gltf_out.node_tree = group
    nt.links.new(sep.outputs["Red"], gltf_out.inputs["Occlusion"])

    return mat


def apply_box_uv(mesh, scale=0.85, radial_endgrain=False):
    """Assign clean box-projected UVs (or radial end-grain UVs for hub face)."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()

    uv_layer = mesh.uv_layers.new(name="UVMap")
    if radial_endgrain:
        max_r = max((math.hypot(v.co.y, v.co.z) for v in mesh.vertices), default=1.0)
        for poly in mesh.polygons:
            for li in poly.loop_indices:
                co = mesh.vertices[mesh.loops[li].vertex_index].co
                if abs(poly.normal.x) > 0.65:
                    uv_layer.data[li].uv = (
                        0.5 + 0.45 * co.y / max_r,
                        0.5 + 0.45 * co.z / max_r,
                    )
                else:
                    ang = math.atan2(co.z, co.y) / (2.0 * math.pi) + 0.5
                    uv_layer.data[li].uv = (co.x * scale, ang * 2.0)
        return

    for poly in mesh.polygons:
        nx, ny, nz = abs(poly.normal.x), abs(poly.normal.y), abs(poly.normal.z)
        for li in poly.loop_indices:
            x, y, z = mesh.vertices[mesh.loops[li].vertex_index].co
            if nx >= ny and nx >= nz:
                uv_layer.data[li].uv = (y * scale, z * scale)
            elif ny >= nx and ny >= nz:
                uv_layer.data[li].uv = (x * scale, z * scale)
            else:
                uv_layer.data[li].uv = (x * scale, y * scale)


def scale_pt(pt):
    """Convert normalized wheel coordinates (x along axle, y-z wheel plane) to meters."""
    x, y, z = pt
    # Center axle midpoint (-0.5) at X = 0
    return ((x + 0.5) * AXLE_SPAN_M, y * WHEEL_RADIUS_M, z * WHEEL_RADIUS_M)


def make_bevel_ring_mesh(name, r_out, r_in, thick, x_center, segments=64, chamf=0.014):
    mesh = bpy.data.meshes.new(name)
    x0, x1 = x_center - thick * 0.5, x_center + thick * 0.5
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
            verts.append(scale_pt((px, pr * ca, pr * sa)))
    for i in range(segments):
        j = (i + 1) % segments
        for k in range(n_p):
            kn = (k + 1) % n_p
            faces.append((i * n_p + k, i * n_p + kn, j * n_p + kn, j * n_p + k))
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    apply_box_uv(mesh, scale=0.65)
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
    verts = [scale_pt(tuple(R @ Vector(v) + L)) for v in raw]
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
    apply_box_uv(mesh, scale=0.80)
    return mesh


def make_cyl_mesh(name, radius, depth, x_center, segments=48, radial_endgrain=False):
    mesh = bpy.data.meshes.new(name)
    x0, x1 = x_center - depth * 0.5, x_center + depth * 0.5
    verts, faces = [], []
    for i in range(segments):
        a = 2.0 * math.pi * i / segments
        ca, sa = math.cos(a), math.sin(a)
        verts.append(scale_pt((x0, radius * ca, radius * sa)))
        verts.append(scale_pt((x1, radius * ca, radius * sa)))
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((2 * i, 2 * i + 1, 2 * j + 1, 2 * j))
    faces.append(tuple(2 * i for i in range(segments - 1, -1, -1)))
    faces.append(tuple(2 * i + 1 for i in range(segments)))
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    apply_box_uv(mesh, scale=0.90, radial_endgrain=radial_endgrain)
    return mesh


def build_variant(graphic, yaw_deg, tex_paths):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.render.fps = 24
    scene.frame_start = 0
    scene.frame_end = 96
    scene["Graphic"] = graphic
    scene["Product"] = "waterwheel-rigid-3d-v1"

    mats = {name: make_pbr_material(name, paths) for name, paths in tex_paths.items()}

    # Root anchored at ground center (bottom rim sits at Blender Z = 0 -> glTF Y = 0)
    hub_z = R_OUT * WHEEL_RADIUS_M
    root = bpy.data.objects.new(f"Waterwheel_{graphic}", None)
    root.empty_display_type = "PLAIN_AXES"
    root.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    scene.collection.objects.link(root)

    # Stationary central axle pin mounted at hub center
    pin_obj = bpy.data.objects.new(
        "HubPin", make_cyl_mesh("HubPin", HUB_R * 0.28, HUB_LEN + 0.36, -0.5)
    )
    pin_obj.data.materials.append(mats["ForgedIron"])
    pin_obj.location = (0.0, 0.0, hub_z)
    pin_obj.parent = root
    scene.collection.objects.link(pin_obj)

    # Rigid rotating wheel assembly parented to root at hub center
    rotor = bpy.data.objects.new("WheelRotor", None)
    rotor.empty_display_type = "ARROWS"
    rotor.location = (0.0, 0.0, hub_z)
    rotor.parent = root
    scene.collection.objects.link(rotor)

    def add_rotor_part(name, mesh, mat_name):
        obj = bpy.data.objects.new(name, mesh)
        obj.data.materials.append(mats[mat_name])
        obj.parent = rotor
        scene.collection.objects.link(obj)
        return obj

    add_rotor_part(
        "FrontRim",
        make_bevel_ring_mesh("FrontRim", R_OUT, R_IN, RIM_THICK, 0.0),
        "OakRim",
    )
    add_rotor_part(
        "BackRim",
        make_bevel_ring_mesh("BackRim", R_OUT, R_IN, RIM_THICK, -1.0),
        "OakRim",
    )
    add_rotor_part(
        "FrontTrim",
        make_bevel_ring_mesh(
            "FrontTrim", R_IN + 0.028, R_IN + 0.002, RIM_THICK * 1.06, 0.0, chamf=0.006
        ),
        "OakSpoke",
    )
    add_rotor_part(
        "BackTrim",
        make_bevel_ring_mesh(
            "BackTrim", R_IN + 0.028, R_IN + 0.002, RIM_THICK * 1.06, -1.0, chamf=0.006
        ),
        "OakSpoke",
    )
    add_rotor_part("HubDrum", make_cyl_mesh("HubDrum", HUB_R, HUB_LEN, -0.5), "OakRim")
    add_rotor_part(
        "HubCollarFront",
        make_cyl_mesh("HubCollarFront", HUB_R + 0.014, 0.15, 0.08),
        "ForgedIron",
    )
    add_rotor_part(
        "HubCollarBack",
        make_cyl_mesh("HubCollarBack", HUB_R + 0.014, 0.15, -1.08),
        "ForgedIron",
    )
    add_rotor_part(
        "HubFaceFront",
        make_cyl_mesh("HubFaceFront", HUB_R * 0.80, 0.12, 0.18, radial_endgrain=True),
        "OakHub",
    )
    add_rotor_part(
        "HubFaceBack",
        make_cyl_mesh("HubFaceBack", HUB_R * 0.80, 0.12, -1.18, radial_endgrain=True),
        "OakHub",
    )

    spoke_len = (R_IN + 0.04) - (HUB_R - 0.04)
    spoke_r_mid = (R_IN + 0.04 + HUB_R - 0.04) * 0.5
    paddle_r = (R_OUT + R_IN) * 0.5 - 0.015

    for i in range(SPOKE_COUNT):
        ang = 2.0 * math.pi * i / SPOKE_COUNT
        ca, sa = math.cos(ang), math.sin(ang)
        add_rotor_part(
            f"SpokeF_{i}",
            make_box_mesh(
                f"SpokeF_{i}",
                (SPOKE_T, spoke_len, SPOKE_W),
                (0.0, spoke_r_mid * ca, spoke_r_mid * sa),
                ang,
            ),
            "OakSpoke",
        )
        add_rotor_part(
            f"SpokeB_{i}",
            make_box_mesh(
                f"SpokeB_{i}",
                (SPOKE_T, spoke_len, SPOKE_W),
                (-1.0, spoke_r_mid * ca, spoke_r_mid * sa),
                ang,
            ),
            "OakSpoke",
        )
        add_rotor_part(
            f"StrapF_{i}",
            make_box_mesh(
                f"StrapF_{i}",
                (RIM_THICK + 0.045, 0.135, 0.045),
                (0.0, (R_OUT - 0.075) * ca, (R_OUT - 0.075) * sa),
                ang,
            ),
            "ForgedIron",
        )
        add_rotor_part(
            f"StrapB_{i}",
            make_box_mesh(
                f"StrapB_{i}",
                (RIM_THICK + 0.045, 0.135, 0.045),
                (-1.0, (R_OUT - 0.075) * ca, (R_OUT - 0.075) * sa),
                ang,
            ),
            "ForgedIron",
        )
        p_ang = ang + math.pi / SPOKE_COUNT
        pca, psa = math.cos(p_ang), math.sin(p_ang)
        add_rotor_part(
            f"Paddle_{i}",
            make_box_mesh(
                f"Paddle_{i}",
                (1.0 - RIM_THICK * 0.45, PADDLE_DEPTH, PADDLE_THICK),
                (-0.5, paddle_r * pca, paddle_r * psa),
                p_ang + 0.32,
            ),
            "WetSlatePaddle",
        )
        add_rotor_part(
            f"Bucket_{i}",
            make_box_mesh(
                f"Bucket_{i}",
                (1.0 - RIM_THICK * 0.48, PADDLE_DEPTH * 0.62, PADDLE_THICK * 0.85),
                (-0.5, (R_IN + 0.025) * pca, (R_IN + 0.025) * psa),
                p_ang - 0.52,
            ),
            "OakRim",
        )

    # Smooth rigid 360-degree linear rotation clip on WheelRotor (4-second cycle at 24 fps)
    rotor.rotation_mode = "XYZ"
    for frame, deg in ((0, 0.0), (24, 90.0), (48, 180.0), (72, 270.0), (96, 360.0)):
        rotor.rotation_euler = (math.radians(deg), 0.0, 0.0)
        rotor.keyframe_insert(data_path="rotation_euler", frame=frame)
    if rotor.animation_data and rotor.animation_data.action:
        action = rotor.animation_data.action
        action.name = "WaterwheelSpin"
        # Blender 5.x slotted actions or legacy fcurves
        curves = []
        if hasattr(action, "layers") and action.layers:
            for layer in action.layers:
                for strip in layer.strips:
                    for cb in getattr(strip, "channelbags", []):
                        curves.extend(cb.fcurves)
        elif hasattr(action, "fcurves"):
            curves.extend(action.fcurves)
        for fc in curves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"

    blend_path = OUT / f"{graphic}-waterwheel-rigid-v1.blend"
    glb_path = OUT / f"{graphic}-waterwheel-rigid-v1.glb"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        use_selection=False,
        export_apply=False,
        export_animations=True,
        export_extras=True,
        export_yup=True,
    )
    print(
        f"Exported {glb_path} ({glb_path.stat().st_size} bytes) and {blend_path}",
        flush=True,
    )


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tex_paths = generate_pbr_textures()
    build_variant("3D6C", 0.0, tex_paths)
    build_variant("3DD8", 90.0, tex_paths)


if __name__ == "__main__":
    main()
