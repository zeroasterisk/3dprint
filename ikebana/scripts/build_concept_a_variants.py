"""
Blender 5.3 procedural CAD generator for 9 Organic Botanical-Ceramic Variations
of Concept A (Intertwined Architectural Arch Tubes, Tall Nageire, Matte Black PLA).

Upgraded with true C2 Cubic Bezier stem splines (zero kinked elbows!), seamless
organic liquid-clay joins (Voxel Remesh + Smooth, zero hard neck-collar step),
bold asymmetric silhouette diversity across all 9 variants, built-in Ø42.0 mm
watertight glass-tube liner sockets, and 43-deg vaulted underside ballast pockets.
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


def build_vaulted_ballast_cutter(name, cx, cy, rx, ry, z_wall, vault_deg=43.0, cap_r=4.5, n_seg=64):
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
# Smooth C2 Cubic Bezier Botanical-Ceramic Stem Builder
# ---------------------------------------------------------------------------

def build_bezier_stem(name, cfg, neck_cx, neck_cy, z_join, n_seg=72):
    """
    Build a fluid, swoopy, C2-smooth cubic Bezier botanical stem (ZERO kinked elbows!):
      - P0 = rooted base at Z = -6 mm
      - P1 = wide swooping lower belly control point
      - P2 = graceful inward curving upper shoulder control point
      - P3 = organic tangent entry into the merged neck at Z = z_join + 28 mm
    Thicker at the bottom, gracefully thinning as it rises, twisting up to 90 deg (25%).
    """
    p0 = Vector((cfg["p0"][0], cfg["p0"][1], -6.0))
    p1 = Vector((cfg["p1"][0], cfg["p1"][1], cfg["p1"][2]))
    p2 = Vector((cfg["p2"][0], cfg["p2"][1], cfg["p2"][2]))
    # Blend smoothly right into the neck centerline with vertical arrival
    p3 = Vector((neck_cx, neck_cy, z_join + 32.0))

    rx0, ry0 = cfg["r_bot"]
    rx1, ry1 = cfg["r_top"]
    twist_deg = cfg["twist_deg"]
    p_out = cfg.get("p_outer", 3.2)
    p_in = cfg.get("p_inner", 2.0)
    out_sign = cfg.get("outer_sign", 1.0)
    flute_amp = cfg.get("flute_amp", 0.0)
    flute_n = cfg.get("flute_n", 10)

    n_z = 92
    rings = []
    for i in range(n_z + 1):
        t = i / n_z
        pt = bezier_cubic(p0, p1, p2, p3, t)

        # Thicker grounded botanical root tapering smoothly thinner as it rises
        root_flare = 1.0 + 0.14 * math.exp(-((max(0.0, pt.z)) / 26.0) ** 2)
        taper = smoothstep(0.0, 0.92, t)
        cur_rx = (rx0 + taper * (rx1 - rx0)) * root_flare
        cur_ry = (ry0 + taper * (ry1 - ry0)) * root_flare

        # Continuous twist up to 90 deg (25% rotation)
        tw = math.radians(twist_deg) * smoothstep(0.0, 0.95, t)
        ct, st = math.cos(tw), math.sin(tw)

        f_amp = flute_amp * (1.0 - smoothstep(0.55, 0.88, t))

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


def build_variant(spec):
    H = spec["H"]
    z_join = spec["z_join"]
    neck_cx, neck_cy = spec["neck_xy"]
    neck_rx, neck_ry = spec.get("neck_r", (29.0, 28.5))
    rim_tilt = spec.get("rim_tilt_mm", 4.0)
    neck_flare = spec.get("neck_flare", 0.06)
    n_seg = 72

    # 1. Soft organic swollen root-foot (Z = -6..28 mm) — blends seamlessly into stem roots
    foot_cx, foot_cy = spec["foot_xy"]
    foot_rx, foot_ry = spec["foot_r"]
    foot_rings = []
    for zz, scale in [(-6.0, 1.0), (0.0, 1.0), (12.0, 0.95), (22.0, 0.80), (28.0, 0.58)]:
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            px, py = squircle_xy(th, foot_rx * scale, foot_ry * scale, p_outer=2.3, p_inner=2.3)
            ring.append(Vector((foot_cx + px, foot_cy + py, zz)))
        foot_rings.append(ring)
    vessel = build_loft_solid(spec["name"], foot_rings)

    # 2. Union all fluid C2 Cubic Bezier botanical stems
    for idx, st_cfg in enumerate(spec["stems"]):
        stem = build_bezier_stem(f"Stem_{idx}", st_cfg, neck_cx, neck_cy, z_join, n_seg=n_seg)
        apply_bool(vessel, stem, "UNION")

    # 3. Seamless organic ceramic neck emerging smoothly out of the joined stems (ZERO hard step!)
    # Starts as a slender 36-deg pointed botanical node cone tucked inside the merging stems,
    # then swells smoothly into an organic tapered/flared ceramic mouth!
    neck_rings = []
    cone_z0 = z_join - 16.0
    cone_z1 = z_join + 16.0
    for k in range(16):
        f = k / 15.0
        zz = cone_z0 + f * (cone_z1 - cone_z0)
        rx = 2.0 + (f ** 0.90) * (neck_rx - 2.0)
        ry = 2.0 + (f ** 0.90) * (neck_ry - 2.0)
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            px, py = squircle_xy(th, rx, ry, p_outer=2.4, p_inner=2.1)
            ring.append(Vector((neck_cx + px, neck_cy + py, zz)))
        neck_rings.append(ring)

    # Organic ceramic throat rising from cone_z1 to H with subtle botanical waist & graceful lip flare
    for k in range(1, 28):
        f = k / 27.0
        # Gentle organic ceramic waist then graceful calla/ceramic lip flare
        waist = 1.0 - 0.035 * math.sin(math.pi * f) + neck_flare * (f ** 2.2)
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            z_top = H + rim_tilt * math.cos(th - 0.4)
            zz = cone_z1 + f * (z_top - cone_z1)
            px, py = squircle_xy(th, neck_rx * waist, neck_ry * waist, p_outer=2.3, p_inner=2.0)
            ring.append(Vector((neck_cx + px, neck_cy + py, zz)))
        neck_rings.append(ring)

    apply_bool(vessel, build_loft_solid("Organic_Neck", neck_rings), "UNION")

    # 4. Liquid-Clay Organic Join: Voxel Remesh (1.25 mm) + Smooth (12 iters -> silky ceramic blend!)
    bpy.context.view_layer.objects.active = vessel
    rm = vessel.modifiers.new("OrganicRemesh", type="REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = 1.25
    rm.adaptivity = 0.0
    bpy.ops.object.modifier_apply(modifier=rm.name)

    sm = vessel.modifiers.new("CeramicSmooth", type="SMOOTH")
    sm.factor = 0.5
    sm.iterations = 12
    bpy.ops.object.modifier_apply(modifier=sm.name)

    dec = vessel.modifiers.new("WebOptimize", type="DECIMATE")
    dec.ratio = 0.55
    bpy.ops.object.modifier_apply(modifier=dec.name)
    ensure_outward_normals(vessel)

    # 5. Dead-flat Z = 0.000 glass-bed plane
    apply_bool(vessel, build_box("Cut_Z0", -220.0, 220.0, -220.0, 220.0, -40.0, 0.0), "DIFFERENCE")

    # 6. Standardized Built-in Ikebana Watertight Glass Liner Socket:
    # Ø42.0 mm ID (R=21.0, fits standard Ø38-40 mm x 100 mm borosilicate glass flower tubes)
    # Standardized to EXACT 95.0 mm depth below the FLAT horizontal flange ledge (Z_ledge = H - rim_tilt)!
    TARGET_LINER_DEPTH = 95.0
    z_ledge = H - rim_tilt
    z_liner_floor = max(z_join + 8.0, z_ledge - TARGET_LINER_DEPTH)
    apply_bool(
        vessel,
        build_liner_socket_cutter("Cutter_Liner", cx=neck_cx, cy=neck_cy, radius=21.0, z_floor=z_liner_floor, z_top_extend=H + 30.0),
        "DIFFERENCE",
    )

    # TRUE DEAD-FLAT horizontal glass-flange counterbore seat at Z_ledge = H - rim_tilt:
    # Vertical cylinder R=23.2 mm starting flat at Z = z_ledge up past the cosmetic tilted rim,
    # creating a 2.2 mm wide horizontal annular shelf (R=21.0..23.2) so flat borosilicate glass flanges sit 100% level!
    cham_rings = [
        [Vector((neck_cx + rr * math.cos(2.0 * math.pi * j / 72),
                 neck_cy + rr * math.sin(2.0 * math.pi * j / 72), zz))
         for j in range(72)]
        for zz, rr in [(z_ledge, 23.2), (H + 22.0, 23.2)]
    ]
    apply_bool(vessel, build_loft_solid("Cutter_RimCham", cham_rings), "DIFFERENCE")

    # 7. Support-free 43-deg Pointed-Cone Vaulted Underside Ballast Chambers (cap_r=0.5 mm -> ZERO flat circular bridge!)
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
# 9 Truly Distinct Organic Botanical-Ceramic Concept A Variations (C2 Bezier!)
# ---------------------------------------------------------------------------

VARIANTS = [
    {
        "id": "A1",
        "slug": "Ikebana_A1_Calla_Swoop",
        "name": "A1 — Calla Swoop",
        "subtitle": "Lush S-Curved Botanical Arch & Flared Calla Lip (+75° / -45° Twist)",
        "H": 266.0, "z_join": 152.0,
        "neck_xy": (6.0, 0.0), "neck_r": (29.0, 28.5), "rim_tilt_mm": 6.0, "neck_flare": 0.14,
        "foot_xy": (-2.0, 0.0), "foot_r": (72.0, 36.0),
        "stems": [
            {"p0": (-42.0, 2.0), "p1": (-74.0, 8.0, 56.0), "p2": (-48.0, 4.0, 128.0), "r_bot": (26.0, 27.0), "r_top": (17.0, 18.5), "twist_deg": 75.0, "p_outer": 3.0, "p_inner": 2.0, "outer_sign": -1.0},
            {"p0": (38.0, -2.0), "p1": (56.0, -8.0, 72.0), "p2": (36.0, -4.0, 138.0), "r_bot": (21.0, 22.0), "r_top": (14.5, 16.0), "twist_deg": -45.0, "p_outer": 2.6, "p_inner": 2.0, "outer_sign": 1.0},
        ],
        "ballast_pockets": [(-38.0, 0.0, 19.5, 19.5, 9.0), (35.0, 0.0, 18.0, 18.0, 8.0), (-1.0, 0.0, 11.5, 11.5, 6.0)],
    },
    {
        "id": "A2",
        "slug": "Ikebana_A2_Twinned_Tendril",
        "name": "A2 — Helical Embrace",
        "subtitle": "3D Spiraling Vines (90° Twist, Opposing Front/Back Depth)",
        "H": 270.0, "z_join": 158.0,
        "neck_xy": (0.0, 0.0), "neck_r": (29.0, 29.0), "rim_tilt_mm": 3.5, "neck_flare": 0.06,
        "foot_xy": (0.0, 0.0), "foot_r": (68.0, 44.0),
        "stems": [
            {"p0": (-38.0, 14.0), "p1": (-62.0, 32.0, 62.0), "p2": (-30.0, 18.0, 138.0), "r_bot": (24.5, 24.5), "r_top": (16.0, 17.0), "twist_deg": 90.0, "p_outer": 3.2, "p_inner": 2.0, "outer_sign": -1.0},
            {"p0": (38.0, -14.0), "p1": (60.0, -32.0, 74.0), "p2": (30.0, -18.0, 144.0), "r_bot": (21.5, 22.0), "r_top": (14.5, 15.5), "twist_deg": 90.0, "p_outer": 3.2, "p_inner": 2.0, "outer_sign": 1.0},
        ],
        "ballast_pockets": [(-32.0, 10.0, 21.0, 21.0, 9.0), (32.0, -10.0, 20.0, 20.0, 8.5)],
    },
    {
        "id": "A3",
        "slug": "Ikebana_A3_Noguchi_Bridge",
        "name": "A3 — Noguchi Bone-Arch",
        "subtitle": "Planar Squircle Outer Facets / Soft Liquid Inner Void",
        "H": 262.0, "z_join": 148.0,
        "neck_xy": (10.0, 0.0), "neck_r": (29.0, 28.5), "rim_tilt_mm": 5.5, "neck_flare": 0.02,
        "foot_xy": (-4.0, 0.0), "foot_r": (74.0, 36.0),
        "stems": [
            {"p0": (-46.0, 0.0), "p1": (-76.0, 0.0, 52.0), "p2": (-38.0, 0.0, 126.0), "r_bot": (27.5, 28.0), "r_top": (18.0, 19.0), "twist_deg": 55.0, "p_outer": 4.2, "p_inner": 2.0, "outer_sign": -1.0},
            {"p0": (36.0, 0.0), "p1": (44.0, 0.0, 68.0), "p2": (28.0, 0.0, 134.0), "r_bot": (20.5, 22.0), "r_top": (14.5, 16.0), "twist_deg": -35.0, "p_outer": 4.0, "p_inner": 2.0, "outer_sign": 1.0},
        ],
        "ballast_pockets": [(-40.0, 0.0, 20.0, 20.0, 9.5), (34.0, 0.0, 17.5, 17.5, 8.5), (-1.0, 0.0, 11.5, 11.5, 6.0)],
    },
    {
        "id": "A4",
        "slug": "Ikebana_A4_Leaning_Reed",
        "name": "A4 — Wind-Swept Reed",
        "subtitle": "Fukinagashi Asymmetric Lean (+24 mm Swept Crown)",
        "H": 274.0, "z_join": 158.0,
        "neck_xy": (24.0, 0.0), "neck_r": (29.0, 28.5), "rim_tilt_mm": 7.5, "neck_flare": 0.08,
        "foot_xy": (-4.0, 0.0), "foot_r": (78.0, 36.0),
        "stems": [
            {"p0": (-48.0, 0.0), "p1": (-54.0, 6.0, 56.0), "p2": (-16.0, 3.0, 134.0), "r_bot": (27.5, 27.5), "r_top": (17.5, 18.5), "twist_deg": 80.0, "p_outer": 2.9, "p_inner": 2.0, "outer_sign": -1.0},
            {"p0": (34.0, 0.0), "p1": (68.0, -6.0, 70.0), "p2": (52.0, -3.0, 140.0), "r_bot": (22.0, 23.0), "r_top": (14.5, 16.0), "twist_deg": 45.0, "p_outer": 2.9, "p_inner": 2.0, "outer_sign": 1.0},
        ],
        "ballast_pockets": [(-42.0, 0.0, 20.5, 20.5, 10.0), (30.0, 0.0, 17.5, 17.5, 8.0), (-4.0, 0.0, 11.5, 11.5, 6.5)],
    },
    {
        "id": "A5",
        "slug": "Ikebana_A5_Rooted_Fork",
        "name": "A5 — Mother & Tendril",
        "subtitle": "Massive Sculpted Primary Trunk + Delicate Looping Tendril",
        "H": 270.0, "z_join": 156.0,
        "neck_xy": (-8.0, 0.0), "neck_r": (29.0, 28.5), "rim_tilt_mm": 5.0, "neck_flare": 0.10,
        "foot_xy": (0.0, 0.0), "foot_r": (74.0, 38.0),
        "stems": [
            {"p0": (-34.0, 0.0), "p1": (-56.0, 4.0, 60.0), "p2": (-34.0, 2.0, 134.0), "r_bot": (31.0, 30.0), "r_top": (21.5, 21.5), "twist_deg": 65.0, "p_outer": 2.8, "p_inner": 2.0, "outer_sign": -1.0},
            {"p0": (44.0, 0.0), "p1": (72.0, -8.0, 68.0), "p2": (36.0, -4.0, 138.0), "r_bot": (16.0, 17.5), "r_top": (11.0, 12.5), "twist_deg": -85.0, "p_outer": 3.2, "p_inner": 2.0, "outer_sign": 1.0},
        ],
        "ballast_pockets": [(-34.0, 0.0, 20.0, 20.0, 10.0), (36.0, 0.0, 16.5, 16.5, 7.5), (3.0, 0.0, 11.0, 11.0, 6.0)],
    },
    {
        "id": "A6",
        "slug": "Ikebana_A6_Ribbon_Twist",
        "name": "A6 — Ceramic Ribbons",
        "subtitle": "Wide 2:1 Architectural Ribbons with Full 90° (25%) Twist",
        "H": 266.0, "z_join": 152.0,
        "neck_xy": (2.0, 0.0), "neck_r": (29.0, 28.5), "rim_tilt_mm": 3.5, "neck_flare": 0.04,
        "foot_xy": (0.0, 0.0), "foot_r": (74.0, 38.0),
        "stems": [
            {"p0": (-42.0, 0.0), "p1": (-68.0, 6.0, 58.0), "p2": (-38.0, 3.0, 132.0), "r_bot": (17.0, 33.0), "r_top": (12.5, 23.0), "twist_deg": 90.0, "p_outer": 3.6, "p_inner": 2.4, "outer_sign": -1.0},
            {"p0": (42.0, 0.0), "p1": (64.0, -6.0, 68.0), "p2": (36.0, -3.0, 138.0), "r_bot": (15.5, 29.5), "r_top": (11.5, 20.5), "twist_deg": -90.0, "p_outer": 3.6, "p_inner": 2.4, "outer_sign": 1.0},
        ],
        "ballast_pockets": [(-38.0, 0.0, 19.5, 19.5, 9.0), (38.0, 0.0, 19.0, 19.0, 8.5), (0.0, 0.0, 11.5, 11.5, 6.0)],
    },
    {
        "id": "A7",
        "slug": "Ikebana_A7_Canyon_Loop",
        "name": "A7 — Low-Belly Amphora Loop",
        "subtitle": "Grounded Low-Slung Loop Sweeping into Tall Slender Throat",
        "H": 268.0, "z_join": 132.0,
        "neck_xy": (4.0, 0.0), "neck_r": (28.5, 28.0), "rim_tilt_mm": 5.0, "neck_flare": 0.12,
        "foot_xy": (-2.0, 0.0), "foot_r": (78.0, 40.0),
        "stems": [
            {"p0": (-46.0, 0.0), "p1": (-74.0, 5.0, 42.0), "p2": (-42.0, 2.0, 108.0), "r_bot": (29.0, 30.5), "r_top": (17.0, 18.5), "twist_deg": 70.0, "p_outer": 2.9, "p_inner": 2.0, "outer_sign": -1.0},
            {"p0": (40.0, 0.0), "p1": (60.0, -5.0, 52.0), "p2": (34.0, -2.0, 114.0), "r_bot": (24.5, 26.0), "r_top": (15.0, 16.5), "twist_deg": -55.0, "p_outer": 2.9, "p_inner": 2.0, "outer_sign": 1.0},
        ],
        "ballast_pockets": [(-40.0, 0.0, 20.5, 20.5, 10.0), (36.0, 0.0, 19.0, 19.0, 9.0), (-1.0, 0.0, 11.5, 11.5, 6.5)],
    },
    {
        "id": "A8",
        "slug": "Ikebana_A8_Tri_Root_Arch",
        "name": "A8 — Tri-Root Chalice",
        "subtitle": "Three Asymmetric Tapering Stems (360° Shifting Windows)",
        "H": 270.0, "z_join": 156.0,
        "neck_xy": (0.0, 0.0), "neck_r": (29.5, 29.5), "rim_tilt_mm": 3.5, "neck_flare": 0.10,
        "foot_xy": (0.0, 0.0), "foot_r": (68.0, 66.0),
        "stems": [
            {"p0": (-42.0, -14.0), "p1": (-68.0, -22.0, 56.0), "p2": (-38.0, -12.0, 134.0), "r_bot": (23.5, 24.5), "r_top": (15.5, 16.5), "twist_deg": 65.0, "p_outer": 3.1, "p_inner": 2.0, "outer_sign": -1.0},
            {"p0": (40.0, -18.0), "p1": (60.0, -26.0, 70.0), "p2": (34.0, -14.0, 140.0), "r_bot": (20.0, 21.0), "r_top": (13.5, 14.5), "twist_deg": -60.0, "p_outer": 3.1, "p_inner": 2.0, "outer_sign": 1.0},
            {"p0": (4.0, 42.0), "p1": (8.0, 66.0, 62.0), "p2": (4.0, 36.0, 136.0), "r_bot": (21.5, 22.0), "r_top": (14.5, 15.5), "twist_deg": 75.0, "p_outer": 3.0, "p_inner": 2.0, "outer_sign": 1.0},
        ],
        "ballast_pockets": [(-30.0, -10.0, 18.0, 18.0, 8.5), (28.0, -12.0, 17.5, 17.5, 8.5), (2.0, 30.0, 18.0, 18.0, 8.5)],
    },
    {
        "id": "A9",
        "slug": "Ikebana_A9_Fluted_Stalk",
        "name": "A9 — Botanical Fluted Stalks",
        "subtitle": "Ribbed Bamboo-Like Stems Melting into Satin Ceramic Join",
        "H": 266.0, "z_join": 152.0,
        "neck_xy": (4.0, 0.0), "neck_r": (29.0, 28.5), "rim_tilt_mm": 4.5, "neck_flare": 0.08,
        "foot_xy": (-2.0, 0.0), "foot_r": (74.0, 38.0),
        "stems": [
            {"p0": (-42.0, 0.0), "p1": (-70.0, 6.0, 58.0), "p2": (-40.0, 3.0, 130.0), "r_bot": (27.5, 28.5), "r_top": (17.5, 19.0), "twist_deg": 75.0, "p_outer": 2.6, "p_inner": 2.0, "outer_sign": -1.0, "flute_amp": 0.13, "flute_n": 10},
            {"p0": (38.0, 0.0), "p1": (58.0, -6.0, 72.0), "p2": (34.0, -3.0, 138.0), "r_bot": (22.5, 23.5), "r_top": (14.5, 16.0), "twist_deg": -65.0, "p_outer": 2.6, "p_inner": 2.0, "outer_sign": 1.0, "flute_amp": 0.13, "flute_n": 10},
        ],
        "ballast_pockets": [(-38.0, 0.0, 19.5, 19.5, 9.5), (36.0, 0.0, 18.0, 18.0, 8.5), (-1.0, 0.0, 11.5, 11.5, 6.0)],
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
