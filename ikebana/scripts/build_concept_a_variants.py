"""
Blender 5.3 procedural CAD generator for 9 Sculptural Botanical-Ceramic Variations
of Concept A (Tall Nageire Ikebana, Matte Black PLA) — v2 Trunk-First Edition.

Design evolution from Alan's feedback (favorites A7, A8, A9, A4):
  - Trunks ARE the entire structure save for the chalice (ZERO flat base bar/plinth).
  - Seamless liquid-clay transition from converging trunks into the chalice (ZERO stepped collar).
  - Thicker, heavier sculptural trunks forming the grounded foot — including continuous
    under-looping root cradles with smaller, intimate negative-space voids.
  - Up to 90 deg (25%) twists, squircle/fluted botanical-ceramic cross-sections,
    standardized Ø42.0 x 95.0 mm watertight glass liner sockets with dead-flat horizontal
    flange counterbore ledge, and 43 deg pointed-cone underside ballast vaults.
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector

WORKSPACE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
STL_DIR = os.path.join(WORKSPACE, "stl", "concept_a")
BLEND_DIR = os.path.join(WORKSPACE, "blender", "concept_a")
os.makedirs(STL_DIR, exist_ok=True)
os.makedirs(BLEND_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.001
    scene.unit_settings.length_unit = "MILLIMETERS"


def link_obj(name, mesh):
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def delete_obj(obj):
    mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    if mesh and mesh.users == 0:
        bpy.data.meshes.remove(mesh)


def count_non_manifold(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    return nm


def ensure_outward_normals(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def finalize_manifold_mesh(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def apply_bool(target, tool, op="DIFFERENCE"):
    snap = target.data.copy()
    mod = target.modifiers.new(f"B_{op}", type="BOOLEAN")
    mod.operation = op
    mod.solver = "MANIFOLD"
    mod.object = tool
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if count_non_manifold(target) > 0:
        old = target.data
        target.data = snap
        bpy.data.meshes.remove(old)
        mod = target.modifiers.new(f"B_{op}_EX", type="BOOLEAN")
        mod.operation = op
        mod.solver = "EXACT"
        mod.object = tool
        bpy.context.view_layer.objects.active = target
        bpy.ops.object.modifier_apply(modifier=mod.name)
    else:
        bpy.data.meshes.remove(snap)
    delete_obj(tool)
    ensure_outward_normals(target)


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def bezier_cubic(p0, p1, p2, p3, t):
    u = 1.0 - t
    return (u ** 3) * p0 + 3.0 * (u ** 2) * t * p1 + 3.0 * u * (t ** 2) * p2 + (t ** 3) * p3


def make_matte_black_mat(name="Matte_Black_PLA"):
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.032, 0.034, 0.038, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.56
        bsdf.inputs["Metallic"].default_value = 0.04
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.42
    return mat


def squircle_xy(theta, rx, ry, p_outer=3.3, p_inner=2.0, outer_sign=1.0, flute_amp=0.0, flute_n=10):
    c = math.cos(theta)
    s = math.sin(theta)
    blend = smoothstep(-0.35, 0.35, c * outer_sign)
    p = p_inner + (p_outer - p_inner) * blend
    inv_p = 2.0 / p
    mod = 1.0 - flute_amp * (0.5 * (1.0 - math.cos(flute_n * theta))) if flute_amp > 0.0 else 1.0
    x = math.copysign(abs(c) ** inv_p, c) * rx * mod
    y = math.copysign(abs(s) ** inv_p, s) * ry * mod
    return x, y


def build_loft_solid(name, rings, cap_bottom=True, cap_top=True):
    bm = bmesh.new()
    n_rings = len(rings)
    n_seg = len(rings[0])
    bm_rings = [[bm.verts.new(pt) for pt in ring] for ring in rings]
    for i in range(n_rings - 1):
        r0, r1 = bm_rings[i], bm_rings[i + 1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new([r0[j], r0[jn], r1[jn], r1[j]])
    if cap_bottom:
        c_bot = sum((v.co for v in bm_rings[0]), Vector((0, 0, 0))) / n_seg
        vc = bm.verts.new(c_bot)
        r0 = bm_rings[0]
        for j in range(n_seg):
            bm.faces.new([vc, r0[(j + 1) % n_seg], r0[j]])
    if cap_top:
        c_top = sum((v.co for v in bm_rings[-1]), Vector((0, 0, 0))) / n_seg
        vc = bm.verts.new(c_top)
        rt = bm_rings[-1]
        for j in range(n_seg):
            bm.faces.new([vc, rt[j], rt[(j + 1) % n_seg]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh)


def build_vaulted_ballast_cutter(name, cx, cy, rx, ry, z_wall, vault_deg=43.0, cap_r=0.5, n_seg=64):
    tan_a = math.tan(math.radians(vault_deg))
    r_narrow = min(rx, ry)
    z_vault_h = max(4.0, (r_narrow - cap_r) / tan_a)
    z_top = z_wall + z_vault_h
    z_levels = [-3.0, 0.6, z_wall] + [z_wall + (k / 14.0) * z_vault_h for k in range(1, 15)]
    rings = []
    for z in z_levels:
        if z < 0.0:
            ex = 0.6 - z
            cur_rx, cur_ry = rx + ex, ry + ex
        elif z <= z_wall:
            cur_rx, cur_ry = rx, ry
        else:
            inset = (z - z_wall) * tan_a
            cur_rx = max(cap_r, rx - inset)
            cur_ry = max(cap_r, ry - inset)
        rings.append([
            Vector((cx + cur_rx * math.cos(2.0 * math.pi * j / n_seg),
                    cy + cur_ry * math.sin(2.0 * math.pi * j / n_seg), z))
            for j in range(n_seg)
        ])
    return build_loft_solid(name, rings), z_top


def build_liner_socket_cutter(name, cx, cy, radius, z_floor, z_top_extend, fillet_r=3.0, n_seg=80):
    profile = []
    for k in range(9):
        ang = -math.pi / 2.0 + (math.pi / 2.0) * (k / 8.0)
        profile.append(((radius - fillet_r) + fillet_r * math.cos(ang),
                        (z_floor + fillet_r) + fillet_r * math.sin(ang)))
    profile.append((radius, z_top_extend))
    rings = [
        [Vector((cx + rr * math.cos(2.0 * math.pi * j / n_seg),
                 cy + rr * math.sin(2.0 * math.pi * j / n_seg), zz))
         for j in range(n_seg)]
        for rr, zz in profile
    ]
    return build_loft_solid(name, rings)


def build_box(name, x0, x1, y0, y1, z0, z1):
    bm = bmesh.new()
    vs = [
        bm.verts.new((x0, y0, z0)), bm.verts.new((x1, y0, z0)),
        bm.verts.new((x1, y1, z0)), bm.verts.new((x0, y1, z0)),
        bm.verts.new((x0, y0, z1)), bm.verts.new((x1, y0, z1)),
        bm.verts.new((x1, y1, z1)), bm.verts.new((x0, y1, z1)),
    ]
    for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7)]:
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh)


# ---------------------------------------------------------------------------
# Smooth C2 Cubic Bezier Trunk & Under-Looping Root Builders
# ---------------------------------------------------------------------------

def build_bezier_trunk(name, cfg, neck_cx, neck_cy, z_join, n_seg=72):
    """
    Build a heavy, sculptural C2 cubic Bezier botanical trunk that sweeps
    tangentially all the way into the chalice throat (ZERO shoulder step!).
    """
    p0 = Vector((cfg["p0"][0], cfg["p0"][1], cfg["p0"][2] if len(cfg["p0"]) > 2 else -8.0))
    p1 = Vector((cfg["p1"][0], cfg["p1"][1], cfg["p1"][2]))
    p2 = Vector((cfg["p2"][0], cfg["p2"][1], cfg["p2"][2]))
    p3 = Vector((neck_cx, neck_cy, z_join + cfg.get("p3_dz", 46.0)))

    rx0, ry0 = cfg["r_bot"]
    rx1, ry1 = cfg["r_top"]
    twist_deg = cfg["twist_deg"]
    p_out = cfg.get("p_outer", 2.9)
    p_in = cfg.get("p_inner", 2.0)
    out_sign = cfg.get("outer_sign", 1.0)
    flute_amp = cfg.get("flute_amp", 0.0)
    flute_n = cfg.get("flute_n", 12)
    root_flare_amp = cfg.get("root_flare", 0.16)

    n_z = 96
    rings = []
    for i in range(n_z + 1):
        t = i / n_z
        pt = bezier_cubic(p0, p1, p2, p3, t)

        # Organic grounded root swell tapering continuously upward into the chalice
        root_flare = 1.0 + root_flare_amp * math.exp(-((max(0.0, pt.z)) / 30.0) ** 2)
        taper = smoothstep(0.0, 0.96, t)
        cur_rx = (rx0 + taper * (rx1 - rx0)) * root_flare
        cur_ry = (ry0 + taper * (ry1 - ry0)) * root_flare

        tw = math.radians(twist_deg) * smoothstep(0.0, 0.92, t)
        ct, st = math.cos(tw), math.sin(tw)

        # Flutes dissolve seamlessly into smooth satin ceramic before the chalice
        f_amp = flute_amp * (1.0 - smoothstep(0.55, 0.86, t))

        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            lx, ly = squircle_xy(th, cur_rx, cur_ry, p_outer=p_out, p_inner=p_in,
                                 outer_sign=out_sign, flute_amp=f_amp, flute_n=flute_n)
            px = lx * ct - ly * st
            py = lx * st + ly * ct
            ring.append(Vector((pt.x + px, pt.y + py, pt.z)))
        rings.append(ring)

    return build_loft_solid(name, rings)


def build_under_loop_root(name, cfg, n_seg=64):
    """
    Build a thick, curved organic root-trunk that LOOPS UNDERNEATH along the floor
    (connecting the two rising trunks as one continuous sweeping sculptural body).
    When trimmed at Z = 0, this sweeping under-loop IS the grounded ceramic foot —
    zero flat mechanical bar or plinth!
    """
    p0 = Vector(cfg["p0"])
    p1 = Vector(cfg["p1"])
    p2 = Vector(cfg["p2"])
    p3 = Vector(cfg["p3"])
    r_mid_x, r_mid_y = cfg["r_mid"]
    r_end_x, r_end_y = cfg["r_end"]
    flute_amp = cfg.get("flute_amp", 0.0)
    flute_n = cfg.get("flute_n", 10)
    p_val = cfg.get("p_val", 2.4)

    n_s = 56
    rings = []
    for i in range(n_s + 1):
        t = i / n_s
        pt = bezier_cubic(p0, p1, p2, p3, t)
        # Tangent along the under-loop curve
        dt = 0.005
        pt_a = bezier_cubic(p0, p1, p2, p3, max(0.0, t - dt))
        pt_b = bezier_cubic(p0, p1, p2, p3, min(1.0, t + dt))
        tang = (pt_b - pt_a).normalized()
        # Orthonormal frame (keep up-ish normal stable)
        ref = Vector((0.0, 1.0, 0.0)) if abs(tang.y) < 0.85 else Vector((1.0, 0.0, 0.0))
        binorm = tang.cross(ref).normalized()
        norm = binorm.cross(tang).normalized()

        # Swell thickest through the bottom belly of the loop
        belly = math.sin(math.pi * t)
        rx = r_end_x + (r_mid_x - r_end_x) * (belly ** 0.7)
        ry = r_end_y + (r_mid_y - r_end_y) * (belly ** 0.7)

        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            lx, ly = squircle_xy(th, rx, ry, p_outer=p_val, p_inner=2.0,
                                 flute_amp=flute_amp, flute_n=flute_n)
            ring.append(pt + binorm * lx + norm * ly)
        rings.append(ring)

    return build_loft_solid(name, rings)


def build_variant(spec):
    H = spec["H"]
    z_join = spec["z_join"]
    neck_cx, neck_cy = spec["neck_xy"]
    neck_rx, neck_ry = spec.get("neck_r", (28.5, 28.0))
    rim_tilt = spec.get("rim_tilt_mm", 4.5)
    neck_flare = spec.get("neck_flare", 0.08)
    n_seg = 72

    # 1. Start directly from the FIRST primary trunk (NO mechanical flat base bar!)
    vessel = build_bezier_trunk(spec["name"], spec["stems"][0], neck_cx, neck_cy, z_join, n_seg=n_seg)

    # 2. Union remaining sculptural trunks
    for idx, st_cfg in enumerate(spec["stems"][1:], start=1):
        stem = build_bezier_trunk(f"Stem_{idx}", st_cfg, neck_cx, neck_cy, z_join, n_seg=n_seg)
        apply_bool(vessel, stem, "UNION")

    # 3. Optional continuous under-looping root cradle (trunk looping right under along the ground!)
    for l_idx, loop_cfg in enumerate(spec.get("under_loops", [])):
        loop_obj = build_under_loop_root(f"UnderLoop_{l_idx}", loop_cfg, n_seg=64)
        apply_bool(vessel, loop_obj, "UNION")

    # 4. Seamless Chalice Loft:
    # Starts tucked cleanly inside the converged trunks (z_join + 8 mm) at a radius that
    # matches the merged trunk waist, then flows continuously upward into the flared chalice lip!
    # Zero stepped collar or overhang lip!
    chalice_rings = []
    z_ch0 = z_join - 4.0
    z_ch_waist = z_join + 36.0
    for k in range(18):
        f = k / 17.0
        zz = z_ch0 + f * (z_ch_waist - z_ch0)
        # Gentle organic taper tucked inside the merging trunks -> seamless tangent match
        blend = smoothstep(0.0, 1.0, f)
        rx = 16.0 + blend * (neck_rx * 0.96 - 16.0)
        ry = 16.0 + blend * (neck_ry * 0.96 - 16.0)
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            px, py = squircle_xy(th, rx, ry, p_outer=2.2, p_inner=2.0)
            ring.append(Vector((neck_cx + px, neck_cy + py, zz)))
        chalice_rings.append(ring)

    # Continuous chalice throat rising from z_ch_waist to H with graceful botanical flare
    for k in range(1, 30):
        f = k / 29.0
        # Smooth continuous curve from 0.96 -> graceful lip flare (1.0 + neck_flare)
        profile_scale = 0.96 + 0.04 * smoothstep(0.0, 0.55, f) + neck_flare * (f ** 2.0)
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            z_top = H + rim_tilt * math.cos(th - 0.45)
            zz = z_ch_waist + f * (z_top - z_ch_waist)
            px, py = squircle_xy(th, neck_rx * profile_scale, neck_ry * profile_scale, p_outer=2.15, p_inner=2.0)
            ring.append(Vector((neck_cx + px, neck_cy + py, zz)))
        chalice_rings.append(ring)

    apply_bool(vessel, build_loft_solid("Organic_Chalice", chalice_rings), "UNION")

    # 5. Liquid-Clay Ceramic Fusion: Voxel Remesh (1.25 mm) + Deep Smooth (24 iters)
    # Melts the converging trunks, under-loop, and chalice into one continuous hand-thrown stoneware form!
    bpy.context.view_layer.objects.active = vessel
    rm = vessel.modifiers.new("OrganicRemesh", type="REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = 1.25
    rm.adaptivity = 0.0
    bpy.ops.object.modifier_apply(modifier=rm.name)

    sm = vessel.modifiers.new("CeramicSmooth", type="SMOOTH")
    sm.factor = 0.5
    sm.iterations = spec.get("smooth_iters", 24)
    bpy.ops.object.modifier_apply(modifier=sm.name)

    dec = vessel.modifiers.new("WebOptimize", type="DECIMATE")
    dec.ratio = 0.52
    bpy.ops.object.modifier_apply(modifier=dec.name)
    ensure_outward_normals(vessel)

    # 6. Dead-flat Z = 0.000 glass-bed plane (slices the heavy root trunks & under-loops cleanly flat)
    apply_bool(vessel, build_box("Cut_Z0", -220.0, 220.0, -220.0, 220.0, -60.0, 0.0), "DIFFERENCE")

    # 7. Standardized Built-in Ikebana Watertight Glass Liner Socket:
    # Ø42.0 mm ID (R=21.0, fits standard Ø38-40 mm x 100 mm borosilicate glass flower tubes)
    # Exact 95.0 mm depth below the dead-flat horizontal flange ledge (Z_ledge = H - rim_tilt)!
    TARGET_LINER_DEPTH = 95.0
    z_ledge = H - rim_tilt
    z_liner_floor = max(z_join + 8.0, z_ledge - TARGET_LINER_DEPTH)
    apply_bool(
        vessel,
        build_liner_socket_cutter("Cutter_Liner", cx=neck_cx, cy=neck_cy, radius=21.0, z_floor=z_liner_floor, z_top_extend=H + 30.0),
        "DIFFERENCE",
    )

    # Dead-flat horizontal glass-flange counterbore seat at Z_ledge = H - rim_tilt (R=21.0..23.2 mm)
    cham_rings = [
        [Vector((neck_cx + rr * math.cos(2.0 * math.pi * j / 72),
                 neck_cy + rr * math.sin(2.0 * math.pi * j / 72), zz))
         for j in range(72)]
        for zz, rr in [(z_ledge, 23.2), (H + 22.0, 23.2)]
    ]
    apply_bool(vessel, build_loft_solid("Cutter_RimCham", cham_rings), "DIFFERENCE")

    # 8. Support-free 43-deg Pointed-Cone Vaulted Underside Ballast Chambers (cap_r=0.5 mm)
    for b_idx, (bx, by, brx, bry, bz_wall) in enumerate(spec["ballast_pockets"]):
        bal_cut, _ = build_vaulted_ballast_cutter(
            f"Cutter_Ballast_{b_idx}", cx=bx, cy=by, rx=brx, ry=bry, z_wall=bz_wall, vault_deg=43.0, cap_r=0.5
        )
        apply_bool(vessel, bal_cut, "DIFFERENCE")

    finalize_manifold_mesh(vessel)
    min_z = min(v.co.z for v in vessel.data.vertices)
    if abs(min_z) > 1e-6:
        for v in vessel.data.vertices:
            v.co.z -= min_z
        vessel.data.update()

    vessel.data.materials.append(make_matte_black_mat(f"MatteBlack_{spec['id']}"))
    return vessel


# ---------------------------------------------------------------------------
# 9 Sculptural Trunk-First Botanical-Ceramic Variations (Evolved from A7, A8, A9, A4)
# ---------------------------------------------------------------------------

VARIANTS = [
    {
        "id": "A1",
        "slug": "Ikebana_A1_Calla_Swoop",
        "name": "A1 — Under-Looping River Root",
        "subtitle": "Massive Trunk Looping Underneath as the Foot · Tight Eye Void",
        "H": 266.0, "z_join": 134.0,
        "neck_xy": (6.0, 0.0), "neck_r": (28.5, 28.0), "rim_tilt_mm": 6.0, "neck_flare": 0.14,
        "stems": [
            {"p0": (-42.0, 2.0, -8.0), "p1": (-74.0, 6.0, 56.0), "p2": (-22.0, 2.0, 126.0), "r_bot": (34.0, 35.0), "r_top": (25.5, 26.0), "twist_deg": 75.0, "p_outer": 2.9, "p_inner": 2.0, "outer_sign": -1.0, "root_flare": 0.14},
            {"p0": (38.0, -2.0, -8.0), "p1": (54.0, -6.0, 66.0), "p2": (22.0, -2.0, 132.0), "r_bot": (28.5, 30.0), "r_top": (23.0, 24.0), "twist_deg": -55.0, "p_outer": 2.6, "p_inner": 2.0, "outer_sign": 1.0, "root_flare": 0.14},
        ],
        "under_loops": [
            {"p0": (-44.0, 2.0, 26.0), "p1": (-20.0, 4.0, 4.0), "p2": (20.0, -4.0, 4.0), "p3": (40.0, -2.0, 26.0), "r_mid": (31.0, 32.0), "r_end": (27.0, 28.0), "p_val": 2.3},
        ],
        "ballast_pockets": [(-38.0, 0.0, 20.0, 20.0, 11.0), (35.0, 0.0, 18.5, 18.5, 10.0), (-2.0, 0.0, 11.0, 11.0, 8.0)],
    },
    {
        "id": "A2",
        "slug": "Ikebana_A2_Twinned_Tendril",
        "name": "A2 — Coiled Under-Loop Helix",
        "subtitle": "3D Spiraling Trunks Looping Underneath in Opposing Depth (90° Twist)",
        "H": 270.0, "z_join": 140.0,
        "neck_xy": (0.0, 0.0), "neck_r": (28.5, 28.5), "rim_tilt_mm": 4.0, "neck_flare": 0.10,
        "stems": [
            {"p0": (-38.0, 14.0, -8.0), "p1": (-58.0, 26.0, 62.0), "p2": (-16.0, 10.0, 134.0), "r_bot": (32.0, 32.0), "r_top": (25.0, 25.0), "twist_deg": 90.0, "p_outer": 3.0, "p_inner": 2.0, "outer_sign": -1.0, "root_flare": 0.14},
            {"p0": (38.0, -14.0, -8.0), "p1": (54.0, -26.0, 72.0), "p2": (16.0, -10.0, 140.0), "r_bot": (29.0, 29.5), "r_top": (23.5, 24.0), "twist_deg": 90.0, "p_outer": 3.0, "p_inner": 2.0, "outer_sign": 1.0, "root_flare": 0.14},
        ],
        "under_loops": [
            {"p0": (-40.0, 14.0, 26.0), "p1": (-16.0, 16.0, 4.0), "p2": (16.0, -16.0, 4.0), "p3": (40.0, -14.0, 26.0), "r_mid": (30.0, 30.0), "r_end": (26.0, 26.0), "p_val": 2.2},
        ],
        "ballast_pockets": [(-36.0, 12.0, 20.5, 20.5, 10.5), (36.0, -12.0, 19.5, 19.5, 10.0)],
    },
    {
        "id": "A3",
        "slug": "Ikebana_A3_Noguchi_Bridge",
        "name": "A3 — Heavy Stone Eye",
        "subtitle": "Ultra-Chunky Pebble-Faceted Trunks Hugging an Intimate Oval Void",
        "H": 262.0, "z_join": 130.0,
        "neck_xy": (8.0, 0.0), "neck_r": (28.5, 28.0), "rim_tilt_mm": 5.5, "neck_flare": 0.06,
        "stems": [
            {"p0": (-40.0, 0.0, -8.0), "p1": (-68.0, 0.0, 52.0), "p2": (-22.0, 0.0, 124.0), "r_bot": (37.5, 37.5), "r_top": (26.5, 26.5), "twist_deg": 55.0, "p_outer": 3.8, "p_inner": 2.0, "outer_sign": -1.0, "root_flare": 0.12},
            {"p0": (34.0, 0.0, -8.0), "p1": (48.0, 0.0, 64.0), "p2": (20.0, 0.0, 130.0), "r_bot": (31.0, 32.0), "r_top": (24.0, 24.5), "twist_deg": -35.0, "p_outer": 3.6, "p_inner": 2.0, "outer_sign": 1.0, "root_flare": 0.12},
        ],
        "under_loops": [
            {"p0": (-44.0, 0.0, 28.0), "p1": (-20.0, 0.0, 6.0), "p2": (18.0, 0.0, 6.0), "p3": (38.0, 0.0, 28.0), "r_mid": (34.0, 35.0), "r_end": (29.0, 30.0), "p_val": 2.6},
        ],
        "ballast_pockets": [(-38.0, 0.0, 20.5, 20.5, 11.5), (33.0, 0.0, 18.0, 18.0, 10.5), (-3.0, 0.0, 10.0, 10.0, 8.5)],
    },
    {
        "id": "A4",
        "slug": "Ikebana_A4_Leaning_Reed",
        "name": "A4 — Wind-Swept Reed (v2)",
        "subtitle": "Fukinagashi Asymmetric Lean (+26 mm Crown) · Sweeping Under-Heel",
        "H": 274.0, "z_join": 144.0,
        "neck_xy": (26.0, 0.0), "neck_r": (28.5, 28.0), "rim_tilt_mm": 7.5, "neck_flare": 0.12,
        "stems": [
            {"p0": (-46.0, 0.0, -8.0), "p1": (-56.0, 6.0, 56.0), "p2": (-4.0, 3.0, 136.0), "r_bot": (35.5, 35.5), "r_top": (26.0, 26.5), "twist_deg": 80.0, "p_outer": 2.8, "p_inner": 2.0, "outer_sign": -1.0, "root_flare": 0.14},
            {"p0": (34.0, 0.0, -8.0), "p1": (66.0, -6.0, 68.0), "p2": (44.0, -3.0, 142.0), "r_bot": (29.5, 30.5), "r_top": (23.5, 24.5), "twist_deg": 45.0, "p_outer": 2.8, "p_inner": 2.0, "outer_sign": 1.0, "root_flare": 0.14},
        ],
        "under_loops": [
            {"p0": (-48.0, 0.0, 26.0), "p1": (-22.0, 4.0, 4.0), "p2": (18.0, -4.0, 4.0), "p3": (38.0, 0.0, 26.0), "r_mid": (31.5, 32.0), "r_end": (27.5, 28.0), "p_val": 2.3},
        ],
        "ballast_pockets": [(-42.0, 0.0, 21.0, 21.0, 11.5), (32.0, 0.0, 18.5, 18.5, 10.0), (-5.0, 0.0, 12.0, 12.0, 8.0)],
    },
    {
        "id": "A5",
        "slug": "Ikebana_A5_Rooted_Fork",
        "name": "A5 — Banyan Mother & Under-Loop",
        "subtitle": "Monumental Sculpted Trunk + Secondary Root Looping Under the Belly",
        "H": 270.0, "z_join": 138.0,
        "neck_xy": (-8.0, 0.0), "neck_r": (28.5, 28.0), "rim_tilt_mm": 5.5, "neck_flare": 0.12,
        "stems": [
            {"p0": (-34.0, 0.0, -8.0), "p1": (-56.0, 4.0, 58.0), "p2": (-24.0, 2.0, 130.0), "r_bot": (39.0, 38.0), "r_top": (27.0, 27.0), "twist_deg": 65.0, "p_outer": 2.7, "p_inner": 2.0, "outer_sign": -1.0, "root_flare": 0.14},
            {"p0": (42.0, 0.0, -8.0), "p1": (64.0, -8.0, 64.0), "p2": (22.0, -4.0, 136.0), "r_bot": (23.5, 24.5), "r_top": (19.5, 20.5), "twist_deg": -85.0, "p_outer": 3.0, "p_inner": 2.0, "outer_sign": 1.0, "root_flare": 0.14},
        ],
        "under_loops": [
            {"p0": (-38.0, 0.0, 28.0), "p1": (-14.0, 4.0, 6.0), "p2": (22.0, -4.0, 4.0), "p3": (44.0, -2.0, 26.0), "r_mid": (31.0, 32.0), "r_end": (24.0, 25.0), "p_val": 2.2},
        ],
        "ballast_pockets": [(-34.0, 0.0, 21.5, 21.5, 12.0), (39.0, 0.0, 16.5, 16.5, 9.0), (4.0, 0.0, 12.0, 12.0, 8.0)],
    },
    {
        "id": "A6",
        "slug": "Ikebana_A6_Ribbon_Twist",
        "name": "A6 — Fluted Under-Loop (7 × 9 Hybrid)",
        "subtitle": "Low-Slung Looping Trunk + Deep 12-Rib Bamboo Fluting (90° Twist)",
        "H": 266.0, "z_join": 130.0,
        "neck_xy": (4.0, 0.0), "neck_r": (28.5, 28.0), "rim_tilt_mm": 5.0, "neck_flare": 0.12,
        "smooth_iters": 16,
        "stems": [
            {"p0": (-44.0, 0.0, -8.0), "p1": (-74.0, 6.0, 48.0), "p2": (-24.0, 2.0, 122.0), "r_bot": (35.5, 36.5), "r_top": (26.0, 26.5), "twist_deg": 90.0, "p_outer": 2.6, "p_inner": 2.0, "outer_sign": -1.0, "flute_amp": 0.14, "flute_n": 12, "root_flare": 0.14},
            {"p0": (38.0, 0.0, -8.0), "p1": (58.0, -6.0, 56.0), "p2": (22.0, -2.0, 128.0), "r_bot": (30.5, 31.5), "r_top": (23.5, 24.5), "twist_deg": -75.0, "p_outer": 2.6, "p_inner": 2.0, "outer_sign": 1.0, "flute_amp": 0.14, "flute_n": 12, "root_flare": 0.14},
        ],
        "under_loops": [
            {"p0": (-48.0, 0.0, 26.0), "p1": (-22.0, 4.0, 4.0), "p2": (20.0, -4.0, 4.0), "p3": (42.0, 0.0, 26.0), "r_mid": (32.5, 33.5), "r_end": (28.0, 29.0), "flute_amp": 0.10, "flute_n": 12, "p_val": 2.3},
        ],
        "ballast_pockets": [(-40.0, 0.0, 20.5, 20.5, 11.0), (35.0, 0.0, 19.0, 19.0, 10.0), (-2.0, 0.0, 12.0, 12.0, 8.0)],
    },
    {
        "id": "A7",
        "slug": "Ikebana_A7_Canyon_Loop",
        "name": "A7 — Deep Belly Under-Loop (v2)",
        "subtitle": "Massive Low-Slung Loop Forming the Entire Foot · Seamless Tall Chalice",
        "H": 270.0, "z_join": 122.0,
        "neck_xy": (4.0, 0.0), "neck_r": (28.5, 28.0), "rim_tilt_mm": 5.0, "neck_flare": 0.14,
        "stems": [
            {"p0": (-46.0, 0.0, -8.0), "p1": (-78.0, 5.0, 42.0), "p2": (-24.0, 2.0, 114.0), "r_bot": (38.0, 38.5), "r_top": (26.5, 26.5), "twist_deg": 70.0, "p_outer": 2.8, "p_inner": 2.0, "outer_sign": -1.0, "root_flare": 0.14},
            {"p0": (40.0, 0.0, -8.0), "p1": (62.0, -5.0, 50.0), "p2": (22.0, -2.0, 118.0), "r_bot": (32.5, 33.5), "r_top": (24.0, 24.5), "twist_deg": -55.0, "p_outer": 2.8, "p_inner": 2.0, "outer_sign": 1.0, "root_flare": 0.14},
        ],
        "under_loops": [
            {"p0": (-50.0, 0.0, 26.0), "p1": (-24.0, 4.0, 4.0), "p2": (22.0, -4.0, 4.0), "p3": (44.0, 0.0, 26.0), "r_mid": (35.0, 36.0), "r_end": (30.0, 31.0), "p_val": 2.3},
        ],
        "ballast_pockets": [(-42.0, 0.0, 21.5, 21.5, 12.0), (37.0, 0.0, 20.0, 20.0, 11.0), (-2.0, 0.0, 12.5, 12.5, 9.0)],
    },
    {
        "id": "A8",
        "slug": "Ikebana_A8_Tri_Root_Arch",
        "name": "A8 — Tri-Root Banyan Chalice (v2)",
        "subtitle": "Three Massive Independent Grounded Trunks · Zero Base Bar · 360° Voids",
        "H": 270.0, "z_join": 144.0,
        "neck_xy": (0.0, 0.0), "neck_r": (29.0, 29.0), "rim_tilt_mm": 4.0, "neck_flare": 0.13,
        "stems": [
            {"p0": (-42.0, -16.0, -8.0), "p1": (-66.0, -24.0, 56.0), "p2": (-22.0, -8.0, 136.0), "r_bot": (31.5, 32.5), "r_top": (24.0, 24.5), "twist_deg": 65.0, "p_outer": 3.0, "p_inner": 2.0, "outer_sign": -1.0, "root_flare": 0.22},
            {"p0": (40.0, -18.0, -8.0), "p1": (58.0, -26.0, 68.0), "p2": (20.0, -10.0, 142.0), "r_bot": (28.0, 29.0), "r_top": (22.0, 22.5), "twist_deg": -60.0, "p_outer": 3.0, "p_inner": 2.0, "outer_sign": 1.0, "root_flare": 0.22},
            {"p0": (4.0, 44.0, -8.0), "p1": (8.0, 66.0, 62.0), "p2": (2.0, 22.0, 138.0), "r_bot": (29.5, 30.0), "r_top": (23.0, 23.5), "twist_deg": 75.0, "p_outer": 2.9, "p_inner": 2.0, "outer_sign": 1.0, "root_flare": 0.22},
        ],
        "ballast_pockets": [(-40.0, -15.0, 21.0, 21.0, 11.0), (38.0, -17.0, 19.0, 19.0, 10.5), (4.0, 42.0, 20.0, 20.0, 11.0)],
    },
    {
        "id": "A9",
        "slug": "Ikebana_A9_Fluted_Stalk",
        "name": "A9 — Botanical Fluted Trunks (v2)",
        "subtitle": "Thick 12-Rib Bamboo Stalks Melting Continuously into Satin Ceramic Chalice",
        "H": 268.0, "z_join": 140.0,
        "neck_xy": (4.0, 0.0), "neck_r": (28.5, 28.0), "rim_tilt_mm": 4.5, "neck_flare": 0.11,
        "smooth_iters": 16,
        "stems": [
            {"p0": (-42.0, 0.0, -8.0), "p1": (-68.0, 6.0, 56.0), "p2": (-24.0, 2.0, 132.0), "r_bot": (34.5, 35.5), "r_top": (25.5, 26.0), "twist_deg": 75.0, "p_outer": 2.5, "p_inner": 2.0, "outer_sign": -1.0, "flute_amp": 0.14, "flute_n": 12, "root_flare": 0.18},
            {"p0": (38.0, 0.0, -8.0), "p1": (56.0, -6.0, 68.0), "p2": (22.0, -2.0, 138.0), "r_bot": (29.5, 30.5), "r_top": (23.0, 24.0), "twist_deg": -65.0, "p_outer": 2.5, "p_inner": 2.0, "outer_sign": 1.0, "flute_amp": 0.14, "flute_n": 12, "root_flare": 0.18},
        ],
        "under_loops": [
            {"p0": (-44.0, 0.0, 26.0), "p1": (-18.0, 3.0, 4.0), "p2": (18.0, -3.0, 4.0), "p3": (40.0, 0.0, 26.0), "r_mid": (28.0, 29.0), "r_end": (25.0, 26.0), "flute_amp": 0.10, "flute_n": 12, "p_val": 2.2},
        ],
        "ballast_pockets": [(-40.0, 0.0, 21.0, 21.0, 11.0), (36.0, 0.0, 19.0, 19.0, 10.0), (-2.0, 0.0, 11.5, 11.5, 7.5)],
    },
]


def build_all():
    for spec in VARIANTS:
        clear_scene()
        obj = build_variant(spec)
        stl_path = os.path.join(STL_DIR, f"{spec['slug']}.stl")
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.wm.stl_export(filepath=stl_path, export_selected_objects=True, global_scale=1.0, ascii_format=False)

        blend_path = os.path.join(BLEND_DIR, f"{spec['slug']}.blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        d = obj.dimensions
        print(f"[{spec['id']}] {spec['slug']}.stl | {d.x:.1f} x {d.y:.1f} x {d.z:.1f} mm | tris={len(obj.data.polygons)} | nm={count_non_manifold(obj)}")

    clear_scene()
    mat = make_matte_black_mat("Matte_Black_PLA")
    for idx, spec in enumerate(VARIANTS):
        row, col = divmod(idx, 3)
        bpy.ops.wm.stl_import(filepath=os.path.join(STL_DIR, f"{spec['slug']}.stl"))
        obj = bpy.context.selected_objects[0]
        obj.name = spec["slug"]
        obj.location = Vector(((col - 1) * 240.0, (1 - row) * 220.0, 0.0))
        obj.data.materials.append(mat)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_DIR, "Ikebana_A_9_Gallery.blend"))
    print("Saved Ikebana_A_9_Gallery.blend")


if __name__ == "__main__":
    build_all()
