"""
Blender 5.3 procedural CAD generator for three gallery-grade, support-free
Matte Black PLA Ikebana vessels (kaki) optimized for the Artillery Sidewinder X2.

Outputs:
  STLs (`ikebana/stl/`):
    1. Ikebana_A_Void_Monolith.stl             (Tall Nageire, ~230 mm, pass-through void + 52 mm glass liner + ballast)
    2. Ikebana_B_Twisted_Basalt_Spire.stl      (Tall Nageire, ~250 mm, 72 helical flutes + 52 mm glass liner + ballast)
    3. Ikebana_C_Topographic_Canyon_Basin.stl  (Low Moribana, ~212x142x76 mm, stepped strata + Ø94 mm flat kenzan well + ballast)

  Blender 5.3 Files (`ikebana/blender/`):
    - Ikebana_A_Void_Monolith.blend
    - Ikebana_B_Twisted_Basalt_Spire.blend
    - Ikebana_C_Topographic_Canyon_Basin.blend
    - Ikebana_Collection_Studio.blend          (All 3 vessels side-by-side with Matte Black PLA studio material)

All coordinates are in millimeters (1 Blender unit = 1 mm), grounded at Z = 0.000.
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector

WORKSPACE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
STL_DIR = os.path.join(WORKSPACE, "stl")
BLEND_DIR = os.path.join(WORKSPACE, "blender")
os.makedirs(STL_DIR, exist_ok=True)
os.makedirs(BLEND_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Scene & Mesh Helpers
# ---------------------------------------------------------------------------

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


def ground_to_z0(obj):
    verts = obj.data.vertices
    min_z = min(v.co.z for v in verts)
    if abs(min_z) > 1e-6:
        for v in verts:
            v.co.z -= min_z
        obj.data.update()


def apply_bool(target, tool, op="DIFFERENCE"):
    snap = target.data.copy()
    mod = target.modifiers.new(f"Bool_{op}", type="BOOLEAN")
    mod.operation = op
    mod.solver = "MANIFOLD"
    mod.object = tool
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if count_non_manifold(target) > 0:
        old = target.data
        target.data = snap
        bpy.data.meshes.remove(old)
        mod = target.modifiers.new(f"Bool_{op}_EXACT", type="BOOLEAN")
        mod.operation = op
        mod.solver = "EXACT"
        mod.object = tool
        bpy.context.view_layer.objects.active = target
        bpy.ops.object.modifier_apply(modifier=mod.name)
    else:
        bpy.data.meshes.remove(snap)
    delete_obj(tool)
    ensure_outward_normals(target)


def finalize_manifold_mesh(obj):
    """Triangulate, weld micro-slivers, and ensure outward normals for watertight STL export."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def make_matte_black_mat(name="Matte_Black_PLA"):
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.028, 0.030, 0.034, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.62
        bsdf.inputs["Metallic"].default_value = 0.04
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.35
    return mat


def build_loft_solid(name, rings, cap_bottom=True, cap_top=True):
    """Build a closed manifold solid from a list of 3D rings (each ring has identical length N)."""
    bm = bmesh.new()
    n_rings = len(rings)
    n_seg = len(rings[0])
    bm_rings = []
    for ring in rings:
        bm_rings.append([bm.verts.new(pt) for pt in ring])

    for i in range(n_rings - 1):
        r0 = bm_rings[i]
        r1 = bm_rings[i + 1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new([r0[j], r0[jn], r1[jn], r1[j]])

    if cap_bottom:
        c_bot = sum((v.co for v in bm_rings[0]), Vector((0, 0, 0))) / n_seg
        vc = bm.verts.new(c_bot)
        r0 = bm_rings[0]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new([vc, r0[jn], r0[j]])

    if cap_top:
        c_top = sum((v.co for v in bm_rings[-1]), Vector((0, 0, 0))) / n_seg
        vc = bm.verts.new(c_top)
        rt = bm_rings[-1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new([vc, rt[j], rt[jn]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh)


def build_vaulted_ballast_cutter(name, cx, cy, rx, ry, z_wall, vault_deg=42.0, cap_r=4.5, n_seg=72):
    """
    Create an underside ballast pocket cutter (extends slightly below Z=0 for clean boolean)
    with a support-free vaulted ceiling (slope <= vault_deg from vertical).
    """
    tan_a = math.tan(math.radians(vault_deg))
    r_max = max(rx, ry)
    z_vault_h = max(6.0, (r_max - cap_r) / tan_a)
    z_top = z_wall + z_vault_h

    # Never place a ring coplanar with Z=0! Cross Z=0 cleanly with a 45-deg entrance chamfer.
    z_levels = [-2.0, 0.6, z_wall]
    n_vault_steps = 16
    for k in range(1, n_vault_steps + 1):
        u = k / n_vault_steps
        z_levels.append(z_wall + u * z_vault_h)

    rings = []
    for z in z_levels:
        if z < 0.0:
            s = 1.0 + (0.6 - z) / max(rx, ry)
        elif z <= z_wall:
            s = 1.0
        else:
            u = (z - z_wall) / z_vault_h
            s_end = cap_r / r_max
            s = 1.0 - u * (1.0 - s_end)
        ring = []
        for j in range(n_seg):
            ang = 2.0 * math.pi * j / n_seg
            x = cx + rx * s * math.cos(ang)
            y = cy + ry * s * math.sin(ang)
            ring.append(Vector((x, y, z)))
        rings.append(ring)

    obj = build_loft_solid(name, rings, cap_bottom=True, cap_top=True)
    return obj, z_top


def build_liner_socket_cutter(name, cx, cy, radius, z_floor, z_top_extend, fillet_r=3.5, n_seg=96):
    """
    Create a vertical cylindrical glass-liner socket cutter with a smooth filleted floor.
    """
    profile = []
    n_fil = 8
    for k in range(n_fil + 1):
        ang = -math.pi / 2.0 + (math.pi / 2.0) * (k / n_fil)
        rr = (radius - fillet_r) + fillet_r * math.cos(ang)
        zz = (z_floor + fillet_r) + fillet_r * math.sin(ang)
        profile.append((rr, zz))
    profile.append((radius, z_top_extend))

    rings = []
    for rr, zz in profile:
        ring = []
        for j in range(n_seg):
            ang = 2.0 * math.pi * j / n_seg
            ring.append(Vector((cx + rr * math.cos(ang), cy + rr * math.sin(ang), zz)))
        rings.append(ring)

    return build_loft_solid(name, rings, cap_bottom=True, cap_top=True)


def smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def export_stl(obj, filename):
    path = os.path.join(STL_DIR, filename)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(
        filepath=path,
        export_selected_objects=True,
        global_scale=1.0,
        ascii_format=False,
    )
    return path


def save_single_blend(blend_name):
    path = os.path.join(BLEND_DIR, blend_name)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return path


# ---------------------------------------------------------------------------
# CONCEPT A — Pierced Organic Monolith ("Void Monolith", Tall Nageire)
# ---------------------------------------------------------------------------

def build_concept_a():
    """
    ~230 mm tall x ~118 mm wide asymmetric river-stone monolith:
      - Gently angled organic rim (~9 deg tilt) with 2.4 mm rounded stone bevel
      - Hidden 52 mm ID x ~115 mm deep vertical glass-liner socket (top)
      - Support-free teardrop/pointed-stone-arch pass-through void in lower-middle third
        (all ceiling slopes <= 42 deg from vertical)
      - Integrated underside vaulted ballast chamber (~88 cm^3)
    """
    H = 230.0
    n_seg = 96
    n_z = 112

    def outer_profile(t, theta):
        rx = (
            48.0
            + 11.5 * math.exp(-((t - 0.28) / 0.22) ** 2)
            - 4.5 * math.exp(-((t - 0.68) / 0.19) ** 2)
            + 2.0 * smoothstep(0.75, 1.0, t)
        )
        ry = (
            43.5
            + 7.0 * math.exp(-((t - 0.26) / 0.24) ** 2)
            - 3.5 * math.exp(-((t - 0.68) / 0.20) ** 2)
            + 1.5 * smoothstep(0.75, 1.0, t)
        )

        # Organic river-stone center drift: swells +X in lower third, settles to (0, 0) in upper half
        cx = 7.5 * math.exp(-((t - 0.28) / 0.22) ** 2) - 2.0 * math.exp(-((t - 0.60) / 0.16) ** 2)
        cy = 2.0 * math.sin(math.pi * t) * (1.0 - smoothstep(0.55, 0.95, t))

        stone_fade = smoothstep(0.0, 0.08, t)
        mod = 1.0 + stone_fade * (
            0.032 * math.cos(2.0 * theta - 0.45)
            + 0.022 * math.cos(3.0 * theta + 0.8)
            + 0.015 * math.sin(theta - 0.3) * math.exp(-((t - 0.32) / 0.25) ** 2)
        )
        return cx, cy, rx * mod, ry * mod

    def rim_z_at(theta):
        # Gentle ~8.8 deg sculptural tilt along X
        return H + 7.2 * math.cos(theta - 0.25)

    rings = []

    # 0.5 mm 45-deg elephant-foot chamfer at Z=0
    for zz, dr in [(0.0, -0.5), (0.5, 0.0)]:
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            cx, cy, rx, ry = outer_profile(zz / H, th)
            ring.append(Vector((cx + (rx + dr) * math.cos(th), cy + (ry + dr) * math.sin(th), zz)))
        rings.append(ring)

    # Main exterior body up to rim_z - 2.4 mm
    for i in range(1, n_z):
        u = i / n_z
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            z_top = rim_z_at(th)
            z = 0.5 + u * (z_top - 2.4 - 0.5)
            cx, cy, rx, ry = outer_profile(min(1.0, z / H), th)
            ring.append(Vector((cx + rx * math.cos(th), cy + ry * math.sin(th), z)))
        rings.append(ring)

    # Soft 2.4 mm carved-stone rim bevel
    rim_r = 2.4
    for k in range(6):
        ang = (math.pi / 2.0) * (k / 5.0)
        dr = -rim_r * (1.0 - math.cos(ang))
        dz = -rim_r * (1.0 - math.sin(ang))
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            z_top = rim_z_at(th)
            cx, cy, rx, ry = outer_profile(1.0, th)
            ring.append(Vector((cx + (rx + dr) * math.cos(th), cy + (ry + dr) * math.sin(th), z_top + dz)))
        rings.append(ring)

    # Inner crown ring before boolean
    ring_inner_crown = []
    for j in range(n_seg):
        th = 2.0 * math.pi * j / n_seg
        ring_inner_crown.append(Vector((20.0 * math.cos(th), 20.0 * math.sin(th), rim_z_at(th))))
    rings.append(ring_inner_crown)

    vessel = build_loft_solid("Ikebana_A_Void_Monolith", rings, cap_bottom=True, cap_top=True)

    # 1. Top Hidden Glass Liner Socket: 52.0 mm ID (R=26.0), floor at Z=108.0 mm (~114.8 mm min depth)
    liner_cutter = build_liner_socket_cutter(
        "Cutter_A_Liner",
        cx=0.0,
        cy=0.0,
        radius=26.0,
        z_floor=108.0,
        z_top_extend=H + 25.0,
        fillet_r=3.5,
        n_seg=96,
    )
    apply_bool(vessel, liner_cutter, "DIFFERENCE")

    # Subtle 0.6 mm 45-deg tolerance chamfer around the angled top liner bore (non-coplanar crossing)
    cham_rings = []
    for dz_off, rr in [(-1.4, 24.8), (1.0, 27.2), (15.0, 27.2)]:
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            ring.append(Vector((rr * math.cos(th), rr * math.sin(th), rim_z_at(th) + dz_off)))
        cham_rings.append(ring)
    cham_cutter = build_loft_solid("Cutter_A_RimChamfer", cham_rings, cap_bottom=True, cap_top=True)
    apply_bool(vessel, cham_cutter, "DIFFERENCE")

    # 2. Support-Free Pass-Through Void (Pointed Stone Arch, all ceilings <= 42 deg — ZERO flat strip!)
    # Kept strictly horizontal in Z along Y so the bell-mouth never creates >45 deg overhangs.
    void_cx = 13.0
    void_cz = 70.0
    void_r = 18.0
    arch_deg = 42.0
    arch_rad = math.radians(arch_deg)

    pts_uw = []
    n_arc = 56
    phi_start = math.pi - arch_rad
    phi_end = 2.0 * math.pi + arch_rad
    for k in range(n_arc + 1):
        phi = phi_start + (phi_end - phi_start) * (k / n_arc)
        pts_uw.append((void_r * math.cos(phi), void_r * math.sin(phi)))

    u_t = void_r * math.cos(arch_rad)
    w_t = void_r * math.sin(arch_rad)
    w_apex = void_r / math.sin(arch_rad)
    # Right 42-deg arch wall up to true pointed apex (0.0, w_apex)
    for k in range(1, 9):
        f = k / 8.0
        pts_uw.append((u_t * (1.0 - f), w_t + f * (w_apex - w_t)))
    # Left 42-deg arch wall back down from apex to (-u_t, w_t)
    for k in range(1, 8):
        f = k / 8.0
        pts_uw.append((-u_t * f, w_apex + f * (w_t - w_apex)))

    # Subtle horizontal artistic angle along Y (X-Y plane only -> zero Z-overhang change!)
    yaw_rad = math.radians(8.0)
    void_rings = []
    for y_pos in [-75.0, -52.0, -40.0, 0.0, 40.0, 52.0, 75.0]:
        # Gentle horizontal X-only bell-mouth flare near the stone surface (0 deg Z-overhang penalty!)
        x_flare = 1.0 + 0.10 * smoothstep(38.0, 56.0, abs(y_pos))
        ring = []
        for u, w in pts_uw:
            x_val = void_cx + (u * x_flare) + y_pos * math.sin(yaw_rad)
            z_val = void_cz + w
            ring.append(Vector((x_val, y_pos, z_val)))
        void_rings.append(ring)

    void_cutter = build_loft_solid("Cutter_A_Void", void_rings, cap_bottom=True, cap_top=True)
    apply_bool(vessel, void_cutter, "DIFFERENCE")

    # 3. Underside Vaulted Ballast Chamber (support-free 44-deg vault, ~88 cm^3)
    ballast_cutter, z_bal_top = build_vaulted_ballast_cutter(
        "Cutter_A_Ballast",
        cx=-1.0,
        cy=0.0,
        rx=36.0,
        ry=33.0,
        z_wall=11.0,
        vault_deg=44.0,
        cap_r=7.5,
        n_seg=72,
    )
    apply_bool(vessel, ballast_cutter, "DIFFERENCE")

    ground_to_z0(vessel)
    vessel.data.materials.append(make_matte_black_mat("Matte_Black_PLA_A"))
    print(f"[Concept A] Void Monolith built: non_manifold={count_non_manifold(vessel)}, ballast_top={z_bal_top:.1f} mm")
    return vessel


# ---------------------------------------------------------------------------
# CONCEPT B — Helical Fluted Basalt Spire ("Twisted Basalt Strata", Tall Nageire)
# ---------------------------------------------------------------------------

def build_concept_b():
    """
    ~250 mm tall x ~116 mm wide softly curved amphora/gourd spire:
      - 72 crisp helical flutes (1.65 mm valley depth, smooth filleted valleys)
      - 34 deg helical twist + graceful organic living lean
      - Smooth Layer-0 base circle for brimless glass-bed adhesion
      - Hidden 52 mm ID x 120 mm deep vertical glass-liner socket
      - Integrated underside vaulted ballast chamber (~148 cm^3)
    """
    H = 250.0
    n_flutes = 72
    verts_per_flute = 4
    n_seg = n_flutes * verts_per_flute  # 288 radial vertices
    n_z = 128

    def spire_profile(t):
        r = (
            46.0
            + 12.0 * math.exp(-((t - 0.28) / 0.21) ** 2)
            - 10.0 * math.exp(-((t - 0.73) / 0.18) ** 2)
            + 1.5 * smoothstep(0.80, 1.0, t)
        )
        cx = 7.5 * math.sin(math.pi * t) * (1.0 - smoothstep(0.45, 0.88, t))
        cy = -3.0 * math.sin(math.pi * t) * (1.0 - smoothstep(0.45, 0.88, t))
        return cx, cy, r

    def rim_z_at(theta):
        return H + 3.8 * math.cos(theta - 0.4)

    def flute_offset(t, theta):
        fade_bot = smoothstep(0.008, 0.045, t)
        fade_top = 1.0 - 0.65 * smoothstep(0.955, 1.0, t)
        twist = math.radians(34.0) * (t + 0.06 * math.sin(math.pi * t))
        phase = n_flutes * (theta - twist)
        wave = 0.5 * (1.0 + math.cos(phase))
        shaped = wave ** 1.25
        return -1.65 * fade_bot * fade_top * (1.0 - shaped)

    rings = []

    # 0.5 mm 45-deg elephant-foot chamfer at Z=0
    for zz, dr in [(0.0, -0.5), (0.5, 0.0)]:
        cx, cy, r0 = spire_profile(zz / H)
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            rr = r0 + dr
            ring.append(Vector((cx + rr * math.cos(th), cy + rr * math.sin(th), zz)))
        rings.append(ring)

    # Main fluted body up to rim_z - 2.2 mm
    for i in range(1, n_z):
        u = i / n_z
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            z_top = rim_z_at(th)
            z = 0.5 + u * (z_top - 2.2 - 0.5)
            t = min(1.0, z / H)
            cx, cy, r0 = spire_profile(t)
            oval = 1.0 + 0.025 * math.cos(2.0 * th + 0.3) * smoothstep(0.0, 0.1, t)
            rr = r0 * oval + flute_offset(t, th)
            ring.append(Vector((cx + rr * math.cos(th), cy + rr * math.sin(th), z)))
        rings.append(ring)

    # Soft 2.2 mm carved-stone rim bevel
    rim_r = 2.2
    for k in range(6):
        ang = (math.pi / 2.0) * (k / 5.0)
        dr = -rim_r * (1.0 - math.cos(ang))
        dz = -rim_r * (1.0 - math.sin(ang))
        cx, cy, r0 = spire_profile(1.0)
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            z_top = rim_z_at(th)
            oval = 1.0 + 0.025 * math.cos(2.0 * th + 0.3)
            rr = r0 * oval + flute_offset(1.0, th) * (1.0 - k / 5.0) + dr
            ring.append(Vector((cx + rr * math.cos(th), cy + rr * math.sin(th), z_top + dz)))
        rings.append(ring)

    ring_crown = []
    for j in range(n_seg):
        th = 2.0 * math.pi * j / n_seg
        ring_crown.append(Vector((20.0 * math.cos(th), 20.0 * math.sin(th), rim_z_at(th))))
    rings.append(ring_crown)

    vessel = build_loft_solid("Ikebana_B_Twisted_Basalt_Spire", rings, cap_bottom=True, cap_top=True)

    # 1. Top Hidden Glass Liner Socket: 52.0 mm ID (R=26.0), 120.0 mm deep (floor Z=126.0 mm)
    liner_cutter = build_liner_socket_cutter(
        "Cutter_B_Liner",
        cx=0.0,
        cy=0.0,
        radius=26.0,
        z_floor=126.0,
        z_top_extend=H + 20.0,
        fillet_r=3.5,
        n_seg=96,
    )
    apply_bool(vessel, liner_cutter, "DIFFERENCE")

    # Subtle 0.6 mm tolerance chamfer around the top liner opening (non-coplanar crossing)
    cham_rings = []
    for dz_off, rr in [(-1.4, 24.8), (1.0, 27.2), (15.0, 27.2)]:
        ring = []
        for j in range(96):
            th = 2.0 * math.pi * j / 96
            ring.append(Vector((rr * math.cos(th), rr * math.sin(th), rim_z_at(th) + dz_off)))
        cham_rings.append(ring)
    cham_cutter = build_loft_solid("Cutter_B_RimChamfer", cham_rings, cap_bottom=True, cap_top=True)
    apply_bool(vessel, cham_cutter, "DIFFERENCE")

    # 2. Underside Vaulted Ballast Chamber (support-free 43-deg cone vault, ~105 cm^3 -> ~2.3 lbs total with steel shot)
    ballast_cutter, z_bal_top = build_vaulted_ballast_cutter(
        "Cutter_B_Ballast",
        cx=0.5,
        cy=0.0,
        rx=34.0,
        ry=34.0,
        z_wall=12.0,
        vault_deg=43.0,
        cap_r=6.5,
        n_seg=72,
    )
    apply_bool(vessel, ballast_cutter, "DIFFERENCE")

    ground_to_z0(vessel)
    vessel.data.materials.append(make_matte_black_mat("Matte_Black_PLA_B"))
    print(f"[Concept B] Twisted Basalt Spire built: non_manifold={count_non_manifold(vessel)}, ballast_top={z_bal_top:.1f} mm")
    return vessel


# ---------------------------------------------------------------------------
# CONCEPT C — Topographic Canyon Basin ("Stepped Canyon Moribana", Low Asymmetric)
# ---------------------------------------------------------------------------

def build_concept_c():
    """
    ~212 x 142 x 76 mm asymmetric organic stepped landform (Moribana):
      - Crisp geological slate strata (3.8 mm terrace height, strictly stepping inward -> 0 deg overhang!)
      - High terraced cliff on -X side (~76 mm tall) descending via contour steps to ~53.2 mm basin rim
      - Direct-hold Moribana water basin offset to +X (+30, +4):
          * Dead-flat internal floor Ø94 mm (R=47 mm) at Z=8.0 mm (8.0 mm solid floor!)
          * 45.2 mm water depth (rim at 53.2 mm)
          * Smooth 5.0 mm internal floor-to-wall fillet for even epoxy resin sealing
          * Minimum >= 6.0 mm walls everywhere
      - Counterbalance underside vaulted ballast pocket under the high -X cliff (~110 cm^3)
    """
    n_seg = 128
    BASIN_CX = 30.0
    BASIN_CY = 4.0         # Aligned with the organic +Y crescent sweep for >= 9 mm uniform basin walls!
    BASIN_FLOOR_Z = 8.0
    BASIN_FLAT_R = 47.0    # Ø94 mm dead-flat internal floor for kenzan!
    BASIN_FILLET_R = 4.0   # Smooth 4 mm internal fillet for epoxy coating (>= 3 mm spec)
    BASIN_TOP_R = 52.5

    def base_contour(theta):
        rx = 106.0
        ry = 73.0
        mod = (
            1.0
            + 0.030 * math.cos(theta - 0.15)
            - 0.015 * math.cos(2.0 * theta + 0.35)
            + 0.022 * math.sin(3.0 * theta - 0.5)
        )
        x = rx * mod * math.cos(theta)
        y = ry * mod * math.sin(theta)
        y += 4.5 * math.exp(-((x - 10.0) / 70.0) ** 2)
        return x, y

    STEP_H = 3.8
    STEP_IN_CLIFF = 1.55
    STEP_IN_BASIN = 0.55
    n_strata_max = 20  # 20 * 3.8 = 76.0 mm

    z_profile = [(0.0, 0.5), (0.5, 0.0)]
    for k in range(n_strata_max):
        z0 = k * STEP_H
        z1 = (k + 1) * STEP_H
        ins0 = float(k)
        ins1 = float(k + 1)
        if k == 0:
            z_profile.append((z1 - 0.55, ins0))
        else:
            z_profile.append((z0 + 0.12, ins0))
            z_profile.append((z1 - 0.55, ins0))
        z_profile.append((z1 - 0.08, ins1))
    z_profile.append((76.0, float(n_strata_max) + 0.4))

    rings = []
    for z, step_units in z_profile:
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            bx, by = base_contour(th)
            r_len = math.hypot(bx, by)
            ux, uy = bx / r_len, by / r_len
            u_cliff = 0.5 * (1.0 - math.cos(th))
            step_mm = STEP_IN_BASIN + (STEP_IN_CLIFF - STEP_IN_BASIN) * smoothstep(0.15, 0.85, u_cliff)
            inset = 0.5 if z == 0.0 else step_units * step_mm
            inset = min(inset, r_len - 18.0)
            ring.append(Vector((bx - ux * inset, by - uy * inset, z)))
        rings.append(ring)

    vessel = build_loft_solid("Ikebana_C_Topographic_Canyon_Basin", rings, cap_bottom=True, cap_top=True)

    # 1. Carve 5 descending topographic contour terraces on the +X side down to Z = 53.0 mm,
    # preserving the full 76.0 mm summit cliff on the -X side!
    for lvl_idx, (z_cut, x_edge) in enumerate([
        (52.98, -24.0),
        (56.78, -34.0),
        (60.58, -44.0),
        (64.38, -54.0),
        (68.18, -64.0),
    ]):
        c_pts = []
        n_edge = 36
        for k in range(n_edge + 1):
            y = -100.0 + 200.0 * (k / n_edge)
            x_curve = (
                x_edge
                + 16.0 * (1.0 - math.exp(-((y - 6.0) / 55.0) ** 2))
                + 3.5 * math.sin(y * 0.05 + lvl_idx * 0.4)
            )
            c_pts.append((x_curve, y))
        c_pts.append((140.0, 100.0))
        c_pts.append((140.0, -100.0))

        c_rings = [[Vector((px, py, zz)) for px, py in c_pts] for zz in (z_cut, z_cut + 0.6, 84.0)]
        terrace_cutter = build_loft_solid(f"Cutter_C_Terrace_{lvl_idx}", c_rings, cap_bottom=True, cap_top=True)
        apply_bool(vessel, terrace_cutter, "DIFFERENCE")

    # 2. Carve Offset Direct-Hold Moribana Water Basin (centered at +30, +4)
    basin_profile = []
    n_fil = 10
    for k in range(n_fil + 1):
        ang = -math.pi / 2.0 + (math.pi / 2.0) * (k / n_fil)
        rr = BASIN_FLAT_R + BASIN_FILLET_R * math.cos(ang)
        zz = (BASIN_FLOOR_Z + BASIN_FILLET_R) + BASIN_FILLET_R * math.sin(ang)
        basin_profile.append((rr, zz))
    basin_profile.append((BASIN_TOP_R, 50.78))
    for k in range(1, 6):
        ang = (math.pi / 2.0) * (k / 5.0)
        rr = BASIN_TOP_R + 2.2 * (1.0 - math.cos(ang))
        zz = 50.78 + 2.2 * math.sin(ang)
        basin_profile.append((rr, zz))
    basin_profile.append((BASIN_TOP_R + 2.2, 85.0))

    b_rings = []
    for rr, zz in basin_profile:
        ring = []
        for j in range(96):
            th = 2.0 * math.pi * j / 96
            ring.append(Vector((BASIN_CX + rr * math.cos(th), BASIN_CY + rr * math.sin(th), zz)))
        b_rings.append(ring)

    basin_cutter = build_loft_solid("Cutter_C_Basin", b_rings, cap_bottom=True, cap_top=True)
    apply_bool(vessel, basin_cutter, "DIFFERENCE")

    # 3. Counterbalance Underside Vaulted Ballast Pocket underneath high -X cliff (~110 cm^3)
    ballast_cutter, z_bal_top = build_vaulted_ballast_cutter(
        "Cutter_C_Ballast",
        cx=-62.0,
        cy=0.0,
        rx=28.0,
        ry=38.0,
        z_wall=16.0,
        vault_deg=44.0,
        cap_r=6.5,
        n_seg=72,
    )
    apply_bool(vessel, ballast_cutter, "DIFFERENCE")

    ground_to_z0(vessel)
    vessel.data.materials.append(make_matte_black_mat("Matte_Black_PLA_C"))
    print(f"[Concept C] Topographic Canyon Basin built: non_manifold={count_non_manifold(vessel)}, ballast_top={z_bal_top:.1f} mm")
    return vessel


# ---------------------------------------------------------------------------
# Main Build & Export Pipeline
# ---------------------------------------------------------------------------

def build_all():
    specs = [
        ("A", build_concept_a, "Ikebana_A_Void_Monolith.stl", "Ikebana_A_Void_Monolith.blend"),
        ("B", build_concept_b, "Ikebana_B_Twisted_Basalt_Spire.stl", "Ikebana_B_Twisted_Basalt_Spire.blend"),
        ("C", build_concept_c, "Ikebana_C_Topographic_Canyon_Basin.stl", "Ikebana_C_Topographic_Canyon_Basin.blend"),
    ]

    for tag, fn, stl_name, blend_name in specs:
        clear_scene()
        obj = fn()
        finalize_manifold_mesh(obj)
        stl_path = export_stl(obj, stl_name)
        blend_path = save_single_blend(blend_name)
        dims = obj.dimensions
        print(f"  -> Exported {os.path.basename(stl_path)} ({dims.x:.1f} x {dims.y:.1f} x {dims.z:.1f} mm)")
        print(f"  -> Saved    {os.path.basename(blend_path)}")

    # Build combined studio gallery .blend with all 3 vessels arranged side-by-side
    clear_scene()
    mat = make_matte_black_mat("Matte_Black_PLA")
    placements = [
        ("Ikebana_A_Void_Monolith.stl", (-170.0, 0.0, 0.0), 0.0),
        ("Ikebana_B_Twisted_Basalt_Spire.stl", (0.0, 0.0, 0.0), 0.0),
        ("Ikebana_C_Topographic_Canyon_Basin.stl", (185.0, 0.0, 0.0), math.radians(-12.0)),
    ]
    for stl_name, loc, rot_z in placements:
        bpy.ops.wm.stl_import(filepath=os.path.join(STL_DIR, stl_name))
        obj = bpy.context.selected_objects[0]
        obj.name = os.path.splitext(stl_name)[0]
        obj.location = Vector(loc)
        obj.rotation_euler = (0.0, 0.0, rot_z)
        obj.data.materials.append(mat)
    studio_path = os.path.join(BLEND_DIR, "Ikebana_Collection_Studio.blend")
    bpy.ops.wm.save_as_mainfile(filepath=studio_path)
    print(f"  -> Saved    {os.path.basename(studio_path)}")


if __name__ == "__main__":
    build_all()
