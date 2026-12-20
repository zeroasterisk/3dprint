"""
Blender 5.3 procedural CAD generator for 9 Sculptural Botanical-Ceramic Variations
of Concept A (Tall Nageire Ikebana, Matte Black PLA) — v4 Wide-Base & Wrapping Tendrils.

Design evolution from Alan's voice review:
  - Eliminated the accidental harsh knee overhang ledge by tapering every foot-tail
    into a smooth, rounded organic root/tendril (never a flat chopped cylinder cap!).
  - Widened the grounded base by ~45-50% in X/Y for rock-solid stability (27-44 deg
    wet-loaded tip angle, 1.8-2.4 lbs ballasted) while curving proportionally back into
    the exact same graceful upper lines by ~1/3 height (Z ~ 85-95 mm).
  - Evolved A8 into an organic, wind-slumped tri-root form where each foot loops a
    subtle tapered tendril halfway around the outside edge of the neighboring leg.
  - Expanded the beloved half-fluted (one carved satin stone trunk + one 12-rib fluted
    botanical trunk) and slumped low-belly aesthetics across the collection.
  - Preserved standardized Ø42.0 x 95.0 mm watertight glass liner socket + dead-flat
    horizontal flange counterbore ledge, and 43 deg pointed-cone underside ballast vaults.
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
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges)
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


def squircle_xy(theta, rx, ry, p_outer=3.0, p_inner=2.0, outer_sign=1.0, flute_amp=0.0, flute_n=12):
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


def build_bayonet_ballast_cutters(prefix, cx, cy, r_bore=16.5, z_wall=22.0, r_groove=18.7, vault_deg=43.0, cap_r=0.5, n_seg=72):
    """
    Build a 100% support-free Quarter-Turn Bayonet ("Post & Gap") ballast chamber:
      - Flush 45-deg countersink bevel at Z = 0..1.0 (R=17.5 -> 16.5)
      - Entry bore R=16.5 (Z=1.0..3.6) with 2 opposing vertical keyway slots (R=18.7, +/-25 deg)
      - Self-tightening 45-deg cam-lock ramp (Z=3.6..5.8, R=16.5 -> 18.7, 0% overhang > 45 deg!)
      - 360-deg locking channel (Z=5.8..8.4, R=18.7) -> 45-deg return to R=16.5 (Z=8.4..10.6)
      - Deep weight chamber (Z=10.6..z_wall, R=16.5) -> 43-deg pointed-cone vault ceiling!
    """
    tan_a = math.tan(math.radians(vault_deg))
    z_vault_h = max(4.0, (r_bore - cap_r) / tan_a)
    profile = [
        (-3.0, r_groove + 1.0),
        (0.0, r_bore + 1.0),
        (1.0, r_bore),
        (3.6, r_bore),
        (5.8, r_groove),
        (8.4, r_groove),
        (10.6, r_bore),
        (z_wall, r_bore),
    ]
    for k in range(1, 15):
        zz = z_wall + (k / 14.0) * z_vault_h
        rr = max(cap_r, r_bore - (zz - z_wall) * tan_a)
        profile.append((zz, rr))

    rings = [
        [Vector((cx + rr * math.cos(2.0 * math.pi * j / n_seg),
                 cy + rr * math.sin(2.0 * math.pi * j / n_seg), zz))
         for j in range(n_seg)]
        for zz, rr in profile
    ]
    cutters = [build_loft_solid(f"{prefix}_Main", rings)]

    # 2 opposing vertical entry keyways (width ~13.8 mm = +/-24 deg arc, Z = -3.0..8.4, 45-deg roof to 10.6)
    kw_half_w = 6.9
    for side in (-1.0, 1.0):
        # Box spanning from center out to r_groove along +X / -X, cleanly merging into main bore
        x0 = cx if side > 0 else cx - r_groove
        x1 = cx + r_groove if side > 0 else cx
        cutters.append(build_box(f"{prefix}_KW_{int(side)}", x0, x1, cy - kw_half_w, cy + kw_half_w, -3.0, 8.4))
    return cutters


def build_bayonet_plug(name="Ikebana_A5_Ballast_Plug", r_bore=16.5, r_groove=18.7, n_seg=72):
    """
    Build the matching 100% support-free Quarter-Turn Bayonet Twist-Lock Plug:
      - Prints flat on Z = 0 with a recessed coin-slot (16 x 2.8 x 2.2 mm)
      - Flush 45-deg rim (R=17.0 -> 16.1 mm, 0.4 mm radial clearance)
      - 2 opposing 45-deg cam-beveled locking lugs (R=18.2 mm, width=11.0 mm) that
        drop into the keyways and twist 90 deg to lock flush and snug!
    """
    r_body = r_bore - 0.4      # 16.1 mm (Ø32.2 mm, 0.4 mm radial clearance)
    r_lug = r_groove - 0.5     # 18.2 mm (0.5 mm radial clearance inside groove)
    r_inner = r_body - 2.6     # 13.5 mm hollow cup top

    # Main flush cylindrical body with 45-deg bottom bevel
    profile = [
        (0.0, r_body + 0.9),
        (0.9, r_body),
        (8.0, r_body),
    ]
    rings = [
        [Vector((rr * math.cos(2.0 * math.pi * j / n_seg),
                 rr * math.sin(2.0 * math.pi * j / n_seg), zz))
         for j in range(n_seg)]
        for zz, rr in profile
    ]
    plug = build_loft_solid(name, rings)

    # 2 opposing 45-deg self-supporting bayonet locking lugs (width 11.0 mm < 13.8 mm keyway)
    lug_half_w = 5.5
    for side in (-1.0, 1.0):
        # 45-deg sloped underside ramp from R=r_body at Z=3.8 to R=r_lug at Z=5.9, straight to Z=8.0
        bm = bmesh.new()
        xs = [0.0, side * r_body] if side > 0 else [side * r_body, 0.0]
        xs_top = [0.0, side * r_lug] if side > 0 else [side * r_lug, 0.0]
        # Build clean prism with 45-deg underside ramp
        x_in = 0.0
        x_bot = side * r_body
        x_out = side * r_lug
        pts_y0 = [
            Vector((x_in, -lug_half_w, 3.8)),
            Vector((x_bot, -lug_half_w, 3.8)),
            Vector((x_out, -lug_half_w, 5.9)),
            Vector((x_out, -lug_half_w, 8.0)),
            Vector((x_in, -lug_half_w, 8.0)),
        ]
        pts_y1 = [Vector((p.x, lug_half_w, p.z)) for p in pts_y0]
        v0 = [bm.verts.new(p) for p in pts_y0]
        v1 = [bm.verts.new(p) for p in pts_y1]
        bm.faces.new(v0)
        bm.faces.new(list(reversed(v1)))
        for k in range(len(v0)):
            kn = (k + 1) % len(v0)
            bm.faces.new([v0[k], v0[kn], v1[kn], v1[k]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"Lug_{int(side)}")
        bm.to_mesh(mesh)
        bm.free()
        apply_bool(plug, link_obj(f"Lug_{int(side)}", mesh), "UNION")

    # Hollow out upper cup (Z = 3.2..10.0) to maximize weight chamber space
    cup_rings = [
        [Vector((r_inner * math.cos(2.0 * math.pi * j / n_seg),
                 r_inner * math.sin(2.0 * math.pi * j / n_seg), zz))
         for j in range(n_seg)]
        for zz in (3.2, 10.0)
    ]
    apply_bool(plug, build_loft_solid("Cup_Cut", cup_rings), "DIFFERENCE")

    # Recessed coin-slot on bottom face (16.0 x 2.8 x 2.2 mm) for effortless quarter-turn twist
    apply_bool(plug, build_box("Coin_Slot", -8.0, 8.0, -1.4, 1.4, -1.0, 2.2), "DIFFERENCE")
    finalize_manifold_mesh(plug)
    plug.data.materials.append(make_matte_black_mat("MatteBlack_Plug"))
    return plug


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
# Unified Flowing-Solid Trunk Builder (Smooth Tapered Tail -> Wide Knee -> Chalice)
# ---------------------------------------------------------------------------

def build_flowing_solid_trunk(name, cfg, neck_cx, neck_cy, z_join, n_seg=72):
    """
    Build ONE continuous, parallel-transport flowing solid:
      - Segment A (s = 0..0.38): Grounded horizontal sweep/tendril starting from a
        smoothly rounded, tapered root tip (ZERO flat chopped cylinder ledge!) and
        swelling smoothly into the wide grounded knee.
      - Segment B (s = 0.38..1.0): C1-continuous swooping rise from the wide grounded
        knee, curving proportionally back inward by ~1/3 vase height (Z ~ 90 mm) and
        flowing tangentially into the chalice.
    """
    p_tail = Vector(cfg["p_tail"])
    p_shin = Vector(cfg["p_shin"])
    p_knee = Vector(cfg["p_knee"])
    h_in = Vector(cfg["h_knee_in"])
    h_out = Vector(cfg["h_knee_out"])
    p_upper = Vector(cfg["p_upper"])
    p_top = Vector((neck_cx, neck_cy, z_join + cfg.get("p3_dz", 46.0)))

    r_tail = cfg["r_tail"]
    r_knee = cfg["r_knee"]
    r_top = cfg["r_top"]
    twist_deg = cfg["twist_deg"]
    p_out = cfg.get("p_outer", 2.8)
    p_in = cfg.get("p_inner", 2.0)
    out_sign = cfg.get("outer_sign", 1.0)
    flute_amp = cfg.get("flute_amp", 0.0)
    flute_n = cfg.get("flute_n", 12)
    tip_taper = cfg.get("tip_taper", True)

    pts = []
    s_vals = []
    n_a, n_b = 48, 76
    for i in range(n_a):
        t = i / n_a
        pts.append(bezier_cubic(p_tail, p_shin, p_knee - h_in, p_knee, t))
        s_vals.append(0.38 * t)
    for i in range(n_b + 1):
        t = i / n_b
        pts.append(bezier_cubic(p_knee, p_knee + h_out, p_upper, p_top, t))
        s_vals.append(0.38 + 0.62 * t)

    # Parallel-transport (Bishop) frame so cross-sections NEVER pinch or flip around the knee
    tangents = []
    for i in range(len(pts)):
        pa = pts[max(0, i - 1)]
        pb = pts[min(len(pts) - 1, i + 1)]
        tangents.append((pb - pa).normalized())

    t0 = tangents[0]
    ref = Vector((0.0, 0.0, 1.0)) if abs(t0.z) < 0.85 else Vector((0.0, 1.0, 0.0))
    n_vec = (ref - t0 * ref.dot(t0)).normalized()
    b_vec = t0.cross(n_vec).normalized()

    rings = []
    for i, (pt, s) in enumerate(zip(pts, s_vals)):
        ti = tangents[i]
        if i > 0:
            t_prev = tangents[i - 1]
            axis = t_prev.cross(ti)
            sin_a = axis.length
            if sin_a > 1e-6:
                cos_a = max(-1.0, min(1.0, t_prev.dot(ti)))
                ang = math.atan2(sin_a, cos_a)
                axis.normalize()
                n_vec = (
                    n_vec * math.cos(ang)
                    + axis.cross(n_vec) * math.sin(ang)
                    + axis * axis.dot(n_vec) * (1.0 - math.cos(ang))
                ).normalized()
            b_vec = ti.cross(n_vec).normalized()
            n_vec = b_vec.cross(ti).normalized()

        # Organic radius profile: smoothly tapered rounded tendril tip -> wide grounded knee -> graceful upper taper
        if s < 0.38:
            u = smoothstep(0.0, 0.38, s)
            cur_rx = r_tail[0] + u * (r_knee[0] - r_tail[0])
            cur_ry = r_tail[1] + u * (r_knee[1] - r_tail[1])
            if tip_taper and s < 0.14:
                # Smooth rounded hemispherical root tip -> ZERO harsh flat-cap cliff or ledge!
                nose = math.sin(0.5 * math.pi * (s / 0.14)) ** 0.55
                scale_tip = 0.22 + 0.78 * nose
                cur_rx *= scale_tip
                cur_ry *= scale_tip
        else:
            u = smoothstep(0.38, 0.98, s)
            knee_bump = 1.0 + 0.05 * math.exp(-((s - 0.40) / 0.10) ** 2)
            cur_rx = (r_knee[0] + u * (r_top[0] - r_knee[0])) * knee_bump
            cur_ry = (r_knee[1] + u * (r_top[1] - r_knee[1])) * knee_bump

        tw = math.radians(twist_deg) * smoothstep(0.10, 0.94, s)
        ct, st = math.cos(tw), math.sin(tw)

        # Flutes wrap right around the knee & grounded sweep, dissolving cleanly into satin ceramic before the chalice
        f_amp = flute_amp * (1.0 - smoothstep(0.68, 0.90, s)) * smoothstep(0.0, 0.12, s)

        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            lx, ly = squircle_xy(th, cur_rx, cur_ry, p_outer=p_out, p_inner=p_in,
                                 outer_sign=out_sign, flute_amp=f_amp, flute_n=flute_n)
            rx_l = lx * ct - ly * st
            ry_l = lx * st + ly * ct
            ring.append(pt + b_vec * rx_l + n_vec * ry_l)
        rings.append(ring)

    return build_loft_solid(name, rings)


def build_variant(spec):
    H = spec["H"]
    z_join = spec["z_join"]
    neck_cx, neck_cy = spec["neck_xy"]
    neck_rx, neck_ry = spec.get("neck_r", (28.5, 28.0))
    rim_tilt = spec.get("rim_tilt_mm", 4.5)
    neck_flare = spec.get("neck_flare", 0.12)
    n_seg = 72

    # 1. Start directly from the FIRST continuous flowing-solid trunk
    vessel = build_flowing_solid_trunk(spec["name"], spec["trunks"][0], neck_cx, neck_cy, z_join, n_seg=n_seg)

    # 2. Union remaining crossed / wrapping-tendril flowing-solid trunks
    for idx, tr_cfg in enumerate(spec["trunks"][1:], start=1):
        tr = build_flowing_solid_trunk(f"Trunk_{idx}", tr_cfg, neck_cx, neck_cy, z_join, n_seg=n_seg)
        apply_bool(vessel, tr, "UNION")

    # 3. Seamless Chalice Loft (tucked inside converged trunks, zero stepped collar!)
    chalice_rings = []
    z_ch0 = z_join - 4.0
    z_ch_waist = z_join + 36.0
    for k in range(18):
        f = k / 17.0
        zz = z_ch0 + f * (z_ch_waist - z_ch0)
        blend = smoothstep(0.0, 1.0, f)
        rx = 16.0 + blend * (neck_rx * 0.96 - 16.0)
        ry = 16.0 + blend * (neck_ry * 0.96 - 16.0)
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            px, py = squircle_xy(th, rx, ry, p_outer=2.15, p_inner=2.0)
            ring.append(Vector((neck_cx + px, neck_cy + py, zz)))
        chalice_rings.append(ring)

    for k in range(1, 30):
        f = k / 29.0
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

    # 4. Liquid-Clay Ceramic Fusion: Voxel Remesh + Ceramic Smooth
    bpy.context.view_layer.objects.active = vessel
    rm = vessel.modifiers.new("OrganicRemesh", type="REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = spec.get("voxel_size", 1.30)
    rm.adaptivity = 0.0
    bpy.ops.object.modifier_apply(modifier=rm.name)

    sm = vessel.modifiers.new("CeramicSmooth", type="SMOOTH")
    sm.factor = 0.5
    sm.iterations = spec.get("smooth_iters", 22)
    bpy.ops.object.modifier_apply(modifier=sm.name)

    dec = vessel.modifiers.new("WebOptimize", type="DECIMATE")
    dec.ratio = spec.get("dec_ratio", 0.50)
    bpy.ops.object.modifier_apply(modifier=dec.name)
    ensure_outward_normals(vessel)

    # 5. Dead-flat Z = 0.000 glass-bed plane
    apply_bool(vessel, build_box("Cut_Z0", -260.0, 260.0, -260.0, 260.0, -70.0, 0.0), "DIFFERENCE")

    # 6. Standardized Built-in Ikebana Watertight Glass Liner Socket (Ø42.0 x 95.0 mm + flat flange ledge)
    TARGET_LINER_DEPTH = 95.0
    z_ledge = H - rim_tilt
    z_liner_floor = max(z_join + 8.0, z_ledge - TARGET_LINER_DEPTH)
    apply_bool(
        vessel,
        build_liner_socket_cutter("Cutter_Liner", cx=neck_cx, cy=neck_cy, radius=21.0, z_floor=z_liner_floor, z_top_extend=H + 30.0),
        "DIFFERENCE",
    )

    cham_rings = [
        [Vector((neck_cx + rr * math.cos(2.0 * math.pi * j / 72),
                 neck_cy + rr * math.sin(2.0 * math.pi * j / 72), zz))
         for j in range(72)]
        for zz, rr in [(z_ledge, 23.2), (H + 22.0, 23.2)]
    ]
    apply_bool(vessel, build_loft_solid("Cutter_RimCham", cham_rings), "DIFFERENCE")

    # 7. Support-free 43-deg Pointed-Cone Vaulted Underside Ballast Chambers (or Quarter-Turn Bayonet pockets)
    if spec.get("bayonet_ballast"):
        for b_idx, (bx, by, brx, _bry, bz_wall) in enumerate(spec["ballast_pockets"]):
            for cut_obj in build_bayonet_ballast_cutters(f"Cutter_Bayonet_{b_idx}", cx=bx, cy=by, r_bore=brx, z_wall=bz_wall):
                apply_bool(vessel, cut_obj, "DIFFERENCE")
    else:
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
# 9 Sculptural v4 Wide-Base & Wrapping-Tendril Variations (A9, A8, A7, A6, A4)
# ---------------------------------------------------------------------------

VARIANTS = [
    {
        "id": "A1",
        "slug": "Ikebana_A1_Calla_Swoop",
        "name": "A1 — Wide Half-Fluted Cross (A9 +50% Base)",
        "subtitle": "Ultra-Stable +50% Wide Grounded Base Curving into A9's Upper Lines",
        "H": 268.0, "z_join": 138.0, "smooth_iters": 18, "voxel_size": 1.28,
        "neck_xy": (4.0, 0.0), "neck_r": (28.5, 28.0), "rim_tilt_mm": 5.0, "neck_flare": 0.12,
        "trunks": [
            {
                "p_tail": (44.0, -24.0, -4.0), "p_shin": (-6.0, -8.0, -2.0),
                "p_knee": (-74.0, 26.0, 9.0),
                "h_knee_in": (-26.0, 16.0, 5.0), "h_knee_out": (-8.0, 4.0, 48.0),
                "p_upper": (-20.0, 8.0, 130.0),
                "r_tail": (24.0, 24.0), "r_knee": (38.0, 38.0), "r_top": (25.5, 26.0),
                "twist_deg": 80.0, "p_outer": 3.5, "p_inner": 2.0, "outer_sign": -1.0,
                "flute_amp": 0.0,
            },
            {
                "p_tail": (-42.0, 24.0, -4.0), "p_shin": (6.0, 8.0, -2.0),
                "p_knee": (70.0, -26.0, 10.0),
                "h_knee_in": (24.0, -16.0, 5.0), "h_knee_out": (8.0, -4.0, 50.0),
                "p_upper": (20.0, -8.0, 136.0),
                "r_tail": (22.5, 22.5), "r_knee": (35.5, 36.0), "r_top": (24.0, 24.5),
                "twist_deg": -90.0, "p_outer": 2.5, "p_inner": 2.0, "outer_sign": 1.0,
                "flute_amp": 0.15, "flute_n": 12,
            },
        ],
        "ballast_pockets": [(-60.0, 20.0, 22.0, 22.0, 12.0), (56.0, -20.0, 20.5, 20.5, 11.0), (0.0, 0.0, 15.0, 15.0, 9.0)],
    },
    {
        "id": "A2",
        "slug": "Ikebana_A2_Twinned_Tendril",
        "name": "A2 — Slumped Mother & Fluted Tendril",
        "subtitle": "Heavy Asymmetric Slumped Belly (A6 × A7) with Contrasting Fluted Partner",
        "H": 270.0, "z_join": 130.0, "smooth_iters": 18,
        "neck_xy": (-4.0, 0.0), "neck_r": (28.5, 28.0), "rim_tilt_mm": 5.5, "neck_flare": 0.13,
        "trunks": [
            {
                "p_tail": (44.0, -22.0, -4.0), "p_shin": (-8.0, -6.0, -2.0),
                "p_knee": (-72.0, 26.0, 9.0),
                "h_knee_in": (-28.0, 16.0, 5.0), "h_knee_out": (-8.0, 4.0, 46.0),
                "p_upper": (-22.0, 6.0, 122.0),
                "r_tail": (26.0, 26.0), "r_knee": (42.0, 41.0), "r_top": (26.5, 26.5),
                "twist_deg": 75.0, "p_outer": 2.8, "p_inner": 2.0, "outer_sign": -1.0,
                "flute_amp": 0.0,
            },
            {
                "p_tail": (-38.0, 22.0, -4.0), "p_shin": (8.0, 6.0, -2.0),
                "p_knee": (66.0, -26.0, 10.0),
                "h_knee_in": (24.0, -16.0, 5.0), "h_knee_out": (8.0, -4.0, 48.0),
                "p_upper": (20.0, -6.0, 128.0),
                "r_tail": (21.5, 21.5), "r_knee": (31.5, 32.0), "r_top": (22.5, 23.0),
                "twist_deg": -85.0, "p_outer": 2.5, "p_inner": 2.0, "outer_sign": 1.0,
                "flute_amp": 0.15, "flute_n": 12,
            },
        ],
        "ballast_pockets": [(-56.0, 20.0, 23.0, 23.0, 12.5), (54.0, -20.0, 18.5, 18.5, 10.5), (0.0, 0.0, 14.5, 14.5, 9.0)],
    },
    {
        "id": "A3",
        "slug": "Ikebana_A3_Noguchi_Bridge",
        "name": "A3 — Wrapping Tendril Twin",
        "subtitle": "Two Asymmetric Trunks Whose Tapered Root-Tails Hug the Outside of Each Other",
        "H": 268.0, "z_join": 136.0, "smooth_iters": 18,
        "neck_xy": (4.0, 0.0), "neck_r": (28.5, 28.0), "rim_tilt_mm": 5.0, "neck_flare": 0.12,
        "trunks": [
            {
                # Tail wraps smoothly around the BACK-RIGHT outside edge of Trunk 2 (+10 mm reveal!)
                "p_tail": (78.0, -40.0, -4.0), "p_shin": (22.0, -24.0, -2.0),
                "p_knee": (-68.0, 24.0, 9.0),
                "h_knee_in": (-34.0, 22.0, 5.0), "h_knee_out": (-8.0, 4.0, 48.0),
                "p_upper": (-20.0, 8.0, 128.0),
                "r_tail": (18.0, 18.0), "r_knee": (37.5, 37.5), "r_top": (25.5, 26.0),
                "twist_deg": 80.0, "p_outer": 3.0, "p_inner": 2.0, "outer_sign": -1.0,
                "flute_amp": 0.0,
            },
            {
                # Tail wraps smoothly around the FRONT-LEFT outside edge of Trunk 1 (+10 mm reveal!)
                "p_tail": (-74.0, 40.0, -4.0), "p_shin": (-20.0, 24.0, -2.0),
                "p_knee": (64.0, -24.0, 10.0),
                "h_knee_in": (32.0, -22.0, 5.0), "h_knee_out": (8.0, -4.0, 50.0),
                "p_upper": (20.0, -8.0, 134.0),
                "r_tail": (17.5, 17.5), "r_knee": (34.0, 34.5), "r_top": (24.0, 24.5),
                "twist_deg": -85.0, "p_outer": 2.5, "p_inner": 2.0, "outer_sign": 1.0,
                "flute_amp": 0.14, "flute_n": 12,
            },
        ],
        "ballast_pockets": [(-54.0, 20.0, 21.5, 21.5, 12.0), (52.0, -20.0, 20.0, 20.0, 11.0), (0.0, 0.0, 14.5, 14.5, 9.0)],
    },
    {
        "id": "A4",
        "slug": "Ikebana_A4_Leaning_Reed",
        "name": "A4 — Wind-Swept Wrapping Reed (v4)",
        "subtitle": "Fukinagashi Lean (+24 mm Crown) with Wide Expressive Wrapping Root-Tails",
        "H": 274.0, "z_join": 144.0, "smooth_iters": 18,
        "neck_xy": (24.0, 0.0), "neck_r": (28.5, 28.0), "rim_tilt_mm": 7.5, "neck_flare": 0.12,
        "trunks": [
            {
                "p_tail": (74.0, -34.0, -4.0), "p_shin": (8.0, -14.0, -2.0),
                "p_knee": (-74.0, 26.0, 9.0),
                "h_knee_in": (-30.0, 18.0, 5.0), "h_knee_out": (-6.0, 4.0, 48.0),
                "p_upper": (-4.0, 6.0, 136.0),
                "r_tail": (19.0, 19.0), "r_knee": (38.5, 38.5), "r_top": (26.0, 26.0),
                "twist_deg": 80.0, "p_outer": 2.8, "p_inner": 2.0, "outer_sign": -1.0,
                "flute_amp": 0.0,
            },
            {
                "p_tail": (-68.0, 38.0, -4.0), "p_shin": (-4.0, 16.0, -2.0),
                "p_knee": (66.0, -24.0, 10.0),
                "h_knee_in": (28.0, -18.0, 5.0), "h_knee_out": (8.0, -4.0, 50.0),
                "p_upper": (42.0, -6.0, 140.0),
                "r_tail": (18.0, 18.0), "r_knee": (34.5, 34.5), "r_top": (23.5, 24.0),
                "twist_deg": 55.0, "p_outer": 2.5, "p_inner": 2.0, "outer_sign": 1.0,
                "flute_amp": 0.14, "flute_n": 12,
            },
        ],
        "ballast_pockets": [(-58.0, 20.0, 22.0, 22.0, 12.5), (54.0, -18.0, 20.0, 20.0, 11.5), (0.0, 0.0, 14.5, 14.5, 9.5)],
    },
    {
        "id": "A5",
        "slug": "Ikebana_A5_Rooted_Fork",
        "name": "A5 — Wind-Slumped Tri-Root (All-Smooth)",
        "subtitle": "All-Smooth Organic 3-Trunk Slump · Wrapping Root-Tails · Stoneware Fuzzy-Skin Ready",
        "H": 272.0, "z_join": 140.0, "smooth_iters": 18,
        "neck_xy": (14.0, -6.0), "neck_r": (29.0, 29.0), "rim_tilt_mm": 6.0, "neck_flare": 0.13,
        "trunks": [
            {
                # Heavy smooth foreground root wrapping slightly around Trunk 2's outside
                "p_tail": (42.0, -64.0, -4.0), "p_shin": (-24.0, -56.0, -2.0),
                "p_knee": (-74.0, -10.0, 9.0),
                "h_knee_in": (-18.0, 22.0, 5.0), "h_knee_out": (-8.0, 4.0, 48.0),
                "p_upper": (-10.0, -8.0, 134.0),
                "r_tail": (18.0, 18.0), "r_knee": (37.5, 37.5), "r_top": (24.5, 25.0),
                "twist_deg": 75.0, "p_outer": 2.9, "p_inner": 2.0, "outer_sign": -1.0,
                "flute_amp": 0.0,
            },
            {
                # Smooth right root wrapping slightly around Trunk 3's outside
                "p_tail": (46.0, 62.0, -4.0), "p_shin": (68.0, 8.0, -2.0),
                "p_knee": (44.0, -54.0, 10.0),
                "h_knee_in": (-8.0, -24.0, 5.0), "h_knee_out": (6.0, -6.0, 48.0),
                "p_upper": (26.0, -18.0, 138.0),
                "r_tail": (17.0, 17.0), "r_knee": (33.5, 34.0), "r_top": (22.5, 23.0),
                "twist_deg": 80.0, "p_outer": 2.6, "p_inner": 2.0, "outer_sign": 1.0,
                "flute_amp": 0.0,
            },
            {
                # Smooth rear root wrapping slightly around Trunk 1's outside
                "p_tail": (-78.0, 16.0, -4.0), "p_shin": (-40.0, 58.0, -2.0),
                "p_knee": (26.0, 66.0, 9.0),
                "h_knee_in": (24.0, 6.0, 5.0), "h_knee_out": (4.0, 8.0, 48.0),
                "p_upper": (16.0, 18.0, 136.0),
                "r_tail": (17.5, 17.5), "r_knee": (34.5, 34.5), "r_top": (23.0, 23.5),
                "twist_deg": -70.0, "p_outer": 2.6, "p_inner": 2.0, "outer_sign": 1.0,
                "flute_amp": 0.0,
            },
        ],
        "bayonet_ballast": True,
        "ballast_pockets": [(-60.0, -10.0, 16.5, 16.5, 42.0), (38.0, -44.0, 16.5, 16.5, 42.0), (20.0, 54.0, 16.5, 16.5, 42.0)],
    },
    {
        "id": "A6",
        "slug": "Ikebana_A6_Ribbon_Twist",
        "name": "A6 — Deep Slumped Half-Fluted Belly (v4)",
        "subtitle": "Heavy Weight Slumped Low into a +45% Wider Base · Half Fluted / Half Satin",
        "H": 268.0, "z_join": 122.0, "smooth_iters": 18,
        "neck_xy": (4.0, 0.0), "neck_r": (28.5, 28.0), "rim_tilt_mm": 5.0, "neck_flare": 0.14,
        "trunks": [
            {
                "p_tail": (46.0, -22.0, -4.0), "p_shin": (-8.0, -8.0, -2.0),
                "p_knee": (-74.0, 24.0, 8.0),
                "h_knee_in": (-26.0, 14.0, 4.0), "h_knee_out": (-8.0, 4.0, 42.0),
                "p_upper": (-20.0, 6.0, 112.0),
                "r_tail": (24.0, 24.0), "r_knee": (41.0, 41.0), "r_top": (26.0, 26.5),
                "twist_deg": 85.0, "p_outer": 2.8, "p_inner": 2.0, "outer_sign": -1.0,
                "flute_amp": 0.0,
            },
            {
                "p_tail": (-44.0, 22.0, -4.0), "p_shin": (8.0, 8.0, -2.0),
                "p_knee": (70.0, -24.0, 9.0),
                "h_knee_in": (24.0, -14.0, 4.0), "h_knee_out": (8.0, -4.0, 44.0),
                "p_upper": (20.0, -6.0, 118.0),
                "r_tail": (23.0, 23.0), "r_knee": (37.5, 38.0), "r_top": (24.0, 24.5),
                "twist_deg": -80.0, "p_outer": 2.5, "p_inner": 2.0, "outer_sign": 1.0,
                "flute_amp": 0.15, "flute_n": 12,
            },
        ],
        "ballast_pockets": [(-60.0, 18.0, 23.0, 23.0, 12.5), (56.0, -18.0, 21.5, 21.5, 11.5), (0.0, 0.0, 15.0, 15.0, 9.5)],
    },
    {
        "id": "A7",
        "slug": "Ikebana_A7_Canyon_Loop",
        "name": "A7 — Wide Asymmetric Mother Knee (v4)",
        "subtitle": "Monumental Smooth Trunk + Slender Partner · +45% Wider Base · Zero Knee Ledge",
        "H": 270.0, "z_join": 130.0, "smooth_iters": 24,
        "neck_xy": (-4.0, 0.0), "neck_r": (28.5, 28.0), "rim_tilt_mm": 5.5, "neck_flare": 0.13,
        "trunks": [
            {
                "p_tail": (46.0, -20.0, -4.0), "p_shin": (-6.0, -6.0, -2.0),
                "p_knee": (-72.0, 24.0, 9.0),
                "h_knee_in": (-28.0, 14.0, 5.0), "h_knee_out": (-8.0, 4.0, 46.0),
                "p_upper": (-22.0, 5.0, 120.0),
                "r_tail": (24.0, 24.0), "r_knee": (43.0, 42.0), "r_top": (26.5, 26.5),
                "twist_deg": 70.0, "p_outer": 2.7, "p_inner": 2.0, "outer_sign": -1.0,
            },
            {
                "p_tail": (-38.0, 20.0, -4.0), "p_shin": (8.0, 6.0, -2.0),
                "p_knee": (64.0, -22.0, 10.0),
                "h_knee_in": (24.0, -14.0, 5.0), "h_knee_out": (8.0, -4.0, 48.0),
                "p_upper": (22.0, -5.0, 126.0),
                "r_tail": (19.5, 19.5), "r_knee": (31.0, 31.5), "r_top": (21.5, 22.0),
                "twist_deg": -80.0, "p_outer": 2.9, "p_inner": 2.0, "outer_sign": 1.0,
            },
        ],
        "ballast_pockets": [(-56.0, 18.0, 23.5, 23.5, 12.5), (52.0, -16.0, 18.0, 18.0, 10.5), (0.0, 2.0, 14.0, 14.0, 9.0)],
    },
    {
        "id": "A8",
        "slug": "Ikebana_A8_Tri_Root_Arch",
        "name": "A8 — Organic Tri-Knee Wrapping Tendrils (v4)",
        "subtitle": "Slumped Organic 3-Trunk Flow · Subtle Foot-Tendrils Wrapping Around Each Leg",
        "H": 270.0, "z_join": 146.0, "smooth_iters": 20, "voxel_size": 1.28,
        "neck_xy": (10.0, 4.0), "neck_r": (29.0, 29.0), "rim_tilt_mm": 5.5, "neck_flare": 0.13,
        "trunks": [
            {
                # Trunk 1: grounded foot tendril wraps subtly halfway around the OUTSIDE of Trunk 2 (+10 mm reveal)
                "p_tail": (54.0, -56.0, -4.0), "p_shin": (-18.0, -52.0, -2.0),
                "p_knee": (-68.0, -14.0, 9.0),
                "h_knee_in": (-18.0, 20.0, 5.0), "h_knee_out": (-6.0, 4.0, 50.0),
                "p_upper": (-14.0, -4.0, 136.0),
                "r_tail": (16.5, 16.5), "r_knee": (36.5, 36.5), "r_top": (24.0, 24.5),
                "twist_deg": 75.0, "p_outer": 2.8, "p_inner": 2.0, "outer_sign": -1.0,
                "flute_amp": 0.0,
            },
            {
                # Trunk 2: grounded foot tendril wraps subtly halfway around the OUTSIDE of Trunk 3 (+10 mm reveal)
                "p_tail": (42.0, 68.0, -4.0), "p_shin": (64.0, 14.0, -2.0),
                "p_knee": (42.0, -48.0, 10.0),
                "h_knee_in": (-6.0, -22.0, 5.0), "h_knee_out": (6.0, -6.0, 50.0),
                "p_upper": (22.0, -10.0, 140.0),
                "r_tail": (15.5, 15.5), "r_knee": (32.5, 33.0), "r_top": (22.5, 23.0),
                "twist_deg": 80.0, "p_outer": 2.9, "p_inner": 2.0, "outer_sign": 1.0,
                "flute_amp": 0.0,
            },
            {
                # Trunk 3: smooth rear trunk whose foot tendril wraps around the OUTSIDE of Trunk 1
                "p_tail": (-78.0, 6.0, -4.0), "p_shin": (-42.0, 54.0, -2.0),
                "p_knee": (20.0, 64.0, 9.0),
                "h_knee_in": (22.0, 8.0, 5.0), "h_knee_out": (4.0, 8.0, 50.0),
                "p_upper": (12.0, 20.0, 138.0),
                "r_tail": (16.0, 16.0), "r_knee": (34.0, 34.0), "r_top": (23.0, 23.5),
                "twist_deg": -70.0, "p_outer": 2.8, "p_inner": 2.0, "outer_sign": 1.0,
                "flute_amp": 0.0,
            },
        ],
        "ballast_pockets": [(-56.0, -14.0, 19.5, 19.5, 11.5), (36.0, -40.0, 17.5, 17.5, 11.0), (16.0, 54.0, 18.5, 18.5, 11.5)],
    },
    {
        "id": "A9",
        "slug": "Ikebana_A9_Fluted_Stalk",
        "name": "A9 — Wide Carved Stone × Fluted Plant (v4)",
        "subtitle": "Your Favorite A9 Style · +50% Wider Base Curving Back In by 1/3 Height · Zero Ledge",
        "H": 268.0, "z_join": 138.0, "smooth_iters": 18, "voxel_size": 1.28, "dec_ratio": 0.55,
        "neck_xy": (4.0, 0.0), "neck_r": (28.5, 28.0), "rim_tilt_mm": 5.0, "neck_flare": 0.12,
        "trunks": [
            {
                "p_tail": (46.0, -26.0, -4.0), "p_shin": (-8.0, -8.0, -2.0),
                "p_knee": (-76.0, 28.0, 9.0),
                "h_knee_in": (-26.0, 16.0, 5.0), "h_knee_out": (-6.0, 4.0, 50.0),
                "p_upper": (-20.0, 8.0, 130.0),
                "r_tail": (23.0, 23.0), "r_knee": (39.0, 39.0), "r_top": (25.5, 26.0),
                "twist_deg": 80.0, "p_outer": 3.5, "p_inner": 2.0, "outer_sign": -1.0,
                "flute_amp": 0.0,
            },
            {
                "p_tail": (-44.0, 26.0, -4.0), "p_shin": (8.0, 8.0, -2.0),
                "p_knee": (72.0, -28.0, 10.0),
                "h_knee_in": (24.0, -16.0, 5.0), "h_knee_out": (6.0, -4.0, 52.0),
                "p_upper": (20.0, -8.0, 136.0),
                "r_tail": (22.0, 22.0), "r_knee": (36.5, 37.0), "r_top": (24.0, 24.5),
                "twist_deg": -90.0, "p_outer": 2.5, "p_inner": 2.0, "outer_sign": 1.0,
                "flute_amp": 0.15, "flute_n": 12,
            },
        ],
        "ballast_pockets": [(-60.0, 22.0, 22.5, 22.5, 12.0), (58.0, -22.0, 21.0, 21.0, 11.0), (0.0, 0.0, 15.0, 15.0, 9.0)],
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

    # Export matching Quarter-Turn Bayonet Ballast Plug (for A5's 3 convertible weight chambers)
    clear_scene()
    plug = build_bayonet_plug("Ikebana_A5_Ballast_Plug")
    plug_stl = os.path.join(STL_DIR, "Ikebana_A5_Ballast_Plug.stl")
    bpy.ops.object.select_all(action="DESELECT")
    plug.select_set(True)
    bpy.context.view_layer.objects.active = plug
    bpy.ops.wm.stl_export(filepath=plug_stl, export_selected_objects=True, global_scale=1.0, ascii_format=False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_DIR, "Ikebana_A5_Ballast_Plug.blend"))
    pd = plug.dimensions
    print(f"[PLUG] Ikebana_A5_Ballast_Plug.stl | {pd.x:.1f} x {pd.y:.1f} x {pd.z:.1f} mm | tris={len(plug.data.polygons)} | nm={count_non_manifold(plug)}")

    clear_scene()
    mat = make_matte_black_mat("Matte_Black_PLA")
    for idx, spec in enumerate(VARIANTS):
        row, col = divmod(idx, 3)
        bpy.ops.wm.stl_import(filepath=os.path.join(STL_DIR, f"{spec['slug']}.stl"))
        obj = bpy.context.selected_objects[0]
        obj.name = spec["slug"]
        obj.location = Vector(((col - 1) * 260.0, (1 - row) * 240.0, 0.0))
        obj.data.materials.append(mat)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_DIR, "Ikebana_A_9_Gallery.blend"))
    print("Saved Ikebana_A_9_Gallery.blend")


if __name__ == "__main__":
    build_all()
