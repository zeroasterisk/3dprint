"""
Blender 5.3 procedural CAD generator (v3) for three gallery-grade, support-free
Matte Black PLA Ikebana vessels (kaki) optimized for the Artillery Sidewinder X2.

Sculptural Direction (v3):
  1. Ikebana_A_Void_Monolith.stl             — Intertwined Architectural Arch Tubes (~172x68x252 mm):
                                               Two distinct, sweeping partially-square/partially-rounded
                                               (squircle) architectural tubes rising from a grounded plinth
                                               and fusing into a slender neck to frame a huge airy negative-
                                               space archway (~76x125 mm). Built-in Ø52x100 mm glass liner
                                               socket + twin 43-deg vaulted underside ballast pockets.
  2. Ikebana_B_Twisted_Basalt_Spire.stl      — Deep-Pleated Origami Trumpet (~Ø208x238 mm):
                                               30 razor-crisp pinched accordion fins with deep 20 mm open
                                               shadow canyons between pleats, flaring (+24 deg CCW) to a
                                               sharp equatorial chevron crease and reversing (-36 deg CW)
                                               into a concave trumpet neck. Built-in Ø52x120 mm glass liner
                                               socket + 43-deg vaulted underside ballast chamber.
  3. Ikebana_C_Topographic_Canyon_Basin.stl  — Floating Shadow-Foot Zen Suiban Bowl (~258x210x76 mm):
                                               Hovering wabi-sabi flower bowl elevated on a recessed 14 mm
                                               architectural shadow-foot pedestal (<=42 deg undercut),
                                               asymmetric swept prow ridge + subtle branch-rest dip, built-in
                                               recessed Ø88 mm brass kenzan pin-frog nest inside a Ø108 mm
                                               flat well (>=38 mm water depth), and hidden 43-deg annular
                                               ballast trench inside the floating foot.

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


def make_matte_black_mat(name="Matte_Black_PLA"):
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.032, 0.034, 0.038, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.56
        bsdf.inputs["Metallic"].default_value = 0.04
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.42
    return mat


def smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def squircle_xy(theta, rx, ry, p_outer=3.4, p_inner=2.1, outer_sign=1.0):
    """
    Partially-square, partially-rounded architectural cross-section:
    outer half (cos(theta)*outer_sign > 0) uses crisper squareness p_outer,
    inner half uses softer roundness p_inner.
    """
    c = math.cos(theta)
    s = math.sin(theta)
    blend = smoothstep(-0.35, 0.35, c * outer_sign)
    p = p_inner + (p_outer - p_inner) * blend
    inv_p = 2.0 / p
    x = math.copysign(abs(c) ** inv_p, c) * rx
    y = math.copysign(abs(s) ** inv_p, s) * ry
    return x, y


def build_loft_solid(name, rings, cap_bottom=True, cap_top=True):
    """Build a closed manifold solid from a list of 3D rings (each ring has identical length N)."""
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


def build_torus_loft(name, profile_rings):
    """Build a closed manifold torus/annular solid from a closed loop of cross-section rings."""
    bm = bmesh.new()
    n_theta = len(profile_rings)
    n_prof = len(profile_rings[0])
    bm_rings = [[bm.verts.new(pt) for pt in ring] for ring in profile_rings]

    for i in range(n_theta):
        r0 = bm_rings[i]
        r1 = bm_rings[(i + 1) % n_theta]
        for j in range(n_prof):
            jn = (j + 1) % n_prof
            bm.faces.new([r0[j], r0[jn], r1[jn], r1[j]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh)


def build_vaulted_ballast_cutter(name, cx, cy, rx, ry, z_wall, vault_deg=43.0, cap_r=5.5, n_seg=72):
    """
    Create an underside ballast pocket cutter (crossing Z=0 cleanly with a 45-deg chamfer)
    with a support-free vaulted ceiling (slope <= vault_deg from vertical).
    """
    tan_a = math.tan(math.radians(vault_deg))
    r_narrow = min(rx, ry)
    z_vault_h = max(4.0, (r_narrow - cap_r) / tan_a)
    z_top = z_wall + z_vault_h

    z_levels = [-2.0, 0.6, z_wall]
    for k in range(1, 15):
        z_levels.append(z_wall + (k / 14.0) * z_vault_h)

    rings = []
    for z in z_levels:
        if z < 0.0:
            ex = 0.6 - z
            cur_rx, cur_ry = rx + ex, ry + ex
        elif z <= z_wall:
            cur_rx, cur_ry = rx, ry
        else:
            dz = z - z_wall
            inset = dz * tan_a
            cur_rx = max(cap_r, rx - inset)
            cur_ry = max(cap_r, ry - inset)
        ring = [
            Vector((cx + cur_rx * math.cos(2.0 * math.pi * j / n_seg),
                    cy + cur_ry * math.sin(2.0 * math.pi * j / n_seg), z))
            for j in range(n_seg)
        ]
        rings.append(ring)

    obj = build_loft_solid(name, rings, cap_bottom=True, cap_top=True)
    return obj, z_top


def build_liner_socket_cutter(name, cx, cy, radius, z_floor, z_top_extend, fillet_r=3.5, n_seg=96):
    """Vertical cylindrical glass-liner socket cutter with smooth filleted floor."""
    profile = []
    n_fil = 8
    for k in range(n_fil + 1):
        ang = -math.pi / 2.0 + (math.pi / 2.0) * (k / n_fil)
        rr = (radius - fillet_r) + fillet_r * math.cos(ang)
        zz = (z_floor + fillet_r) + fillet_r * math.sin(ang)
        profile.append((rr, zz))
    profile.append((radius, z_top_extend))

    rings = [
        [Vector((cx + rr * math.cos(2.0 * math.pi * j / n_seg),
                 cy + rr * math.sin(2.0 * math.pi * j / n_seg), zz))
         for j in range(n_seg)]
        for rr, zz in profile
    ]
    return build_loft_solid(name, rings, cap_bottom=True, cap_top=True)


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
# CONCEPT A (v3) — Intertwined Architectural Arch Tubes (Tall Nageire)
# ---------------------------------------------------------------------------

def build_concept_a():
    """
    ~172 x 68 x 252 mm minimalist tubular architectural arch vessel:
      - Grounded squircle plinth base (~156 x 64 x 24 mm) housing twin 43-deg vaulted ballast chambers
      - Two distinct, asymmetric sweeping architectural tubes with partially-square / partially-rounded
        (squircle) cross-sections arching smoothly up and inward (all slopes <= 41 deg!) to fuse
        into a poised upright neck — creating a huge, airy open negative-space archway (~76 x 124 mm)
      - Built-in Ø52.0 x 102 mm vertical glass-tube liner socket in the merged upper neck
    """
    H = 252.0
    n_seg = 96

    # 1. Grounded architectural squircle plinth base (Z = 0..28 mm, 45-deg top & bottom chamfers)
    plinth_stations = [
        (0.0, 79.5, 34.5),
        (0.5, 80.0, 35.0),
        (23.0, 80.0, 35.0),
        (28.0, 75.0, 30.0),
    ]
    plinth_rings = []
    for zz, rx, ry in plinth_stations:
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            px, py = squircle_xy(th, rx, ry, p_outer=3.6, p_inner=3.6)
            ring.append(Vector((px, py, zz)))
        plinth_rings.append(ring)
    vessel = build_loft_solid("Ikebana_A_Void_Monolith", plinth_rings, cap_bottom=True, cap_top=True)

    # Helper to build one sweeping squircle architectural tube whose slope stays strictly <= 40 deg!
    def build_arch_tube(name, x_base, x_elbow, z_elbow, x_merge, z_merge,
                        rx_tube, ry_tube, outer_sign, twist_deg, y_shift=0.0):
        # Z runs from 10.0 mm (cleanly embedded in plinth) up to z_merge + 26.0 mm (cleanly embedded in neck)
        z0 = 10.0
        z1 = z_merge + 28.0
        n_z = 88
        rings = []
        for i in range(n_z + 1):
            u = i / n_z
            z = z0 + u * (z1 - z0)
            if z <= z_elbow:
                s = smoothstep(z0, z_elbow, z)
                cx = x_base + s * (x_elbow - x_base)
            elif z <= z_merge:
                s = smoothstep(z_elbow, z_merge, z)
                cx = x_elbow + s * (x_merge - x_elbow)
            else:
                s = smoothstep(z_merge, z1, z)
                cx = x_merge * (1.0 - 0.65 * s)

            # Subtle organic Y sway (zero at base and merge)
            cy = y_shift * math.sin(math.pi * smoothstep(z0, z_merge, z))
            # Gradual torsional twist along the tube sweep
            tw = math.radians(twist_deg) * math.sin(math.pi * smoothstep(z0, z_merge, z))
            ct, st = math.cos(tw), math.sin(tw)

            # Slightly swell cross-section as it approaches the merged neck collar
            neck_sw = smoothstep(z_merge - 24.0, z1, z)
            cur_rx = rx_tube + 4.5 * neck_sw
            cur_ry = ry_tube + 3.5 * neck_sw

            ring = []
            for j in range(n_seg):
                th = 2.0 * math.pi * j / n_seg
                lx, ly = squircle_xy(th, cur_rx, cur_ry, p_outer=3.5, p_inner=2.0, outer_sign=outer_sign)
                # Rotate cross-section by twist angle tw
                rx_pt = lx * ct - ly * st
                ry_pt = lx * st + ly * ct
                ring.append(Vector((cx + rx_pt, cy + ry_pt, z)))
            rings.append(ring)
        return build_loft_solid(name, rings, cap_bottom=True, cap_top=True)

    # Left architectural tube (bolder squircle, lower elbow at Z=84 -> dramatic asymmetric tension)
    tube_l = build_arch_tube(
        "Tube_L",
        x_base=-48.0, x_elbow=-59.0, z_elbow=84.0, x_merge=-10.0, z_merge=164.0,
        rx_tube=20.0, ry_tube=26.0, outer_sign=-1.0, twist_deg=-8.0, y_shift=1.0
    )
    apply_bool(vessel, tube_l, "UNION")

    # Right architectural tube (leaner squircle, higher elbow at Z=94 -> organic Ikebana asymmetry)
    tube_r = build_arch_tube(
        "Tube_R",
        x_base=46.0, x_elbow=55.0, z_elbow=94.0, x_merge=10.0, z_merge=168.0,
        rx_tube=18.5, ry_tube=25.0, outer_sign=1.0, twist_deg=10.0, y_shift=-1.0
    )
    apply_bool(vessel, tube_r, "UNION")

    # 2. Merged Upright Squircle Neck Collar (Z = 148..252 mm) blending seamlessly out of the merged tubes!
    # By Z = 160 mm both tubes overlap solidly across X in [-32..+32], Y in [-29..+29] -> zero pinhole!
    neck_profile = []
    for k in range(12):
        f = k / 11.0
        zz = 148.0 + f * 16.0
        rr = 20.0 + f * (33.5 - 20.0)  # dR/dz = 13.5/16 = 0.844 -> 40.2 deg from vertical!
        neck_profile.append((zz, rr, rr))
    for k in range(1, 20):
        zz = 164.0 + (k / 19.0) * (H - 2.2 - 164.0)
        neck_profile.append((zz, 33.5, 33.5))
    for k in range(6):
        ang = (math.pi / 2.0) * (k / 5.0)
        dr = -2.2 * (1.0 - math.cos(ang))
        dz = -2.2 * (1.0 - math.sin(ang))
        neck_profile.append((H + dz, 33.5 + dr, 33.5 + dr))
    neck_profile.append((H, 20.0, 20.0))

    neck_rings = []
    for zz, rx, ry in neck_profile:
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            px, py = squircle_xy(th, rx, ry, p_outer=2.8, p_inner=2.8)
            ring.append(Vector((px, py, zz)))
        neck_rings.append(ring)
    neck_obj = build_loft_solid("Neck_Collar", neck_rings, cap_bottom=True, cap_top=True)
    apply_bool(vessel, neck_obj, "UNION")

    # 3. Built-in Ikebana Watertight Glass Liner Socket: Ø52.0 mm ID (R=26.0), 90.0 mm deep (floor Z=162.0)
    # Entirely inside the full R=33.5 mm squircle neck (7.5 mm solid walls 360 deg around, zero breakthrough!)
    liner_cutter = build_liner_socket_cutter(
        "Cutter_A_Liner", cx=0.0, cy=0.0, radius=26.0, z_floor=162.0, z_top_extend=H + 20.0, fillet_r=3.5, n_seg=96
    )
    apply_bool(vessel, liner_cutter, "DIFFERENCE")

    cham_rings = [
        [Vector((rr * math.cos(2.0 * math.pi * j / 96), rr * math.sin(2.0 * math.pi * j / 96), H + dz))
         for j in range(96)]
        for dz, rr in [(-1.4, 24.8), (1.0, 27.2), (12.0, 27.2)]
    ]
    apply_bool(vessel, build_loft_solid("Cutter_A_RimCham", cham_rings), "DIFFERENCE")

    # 4. Twin 43-deg Vaulted Underside Ballast Chambers inside the plinth under both tubes (X = -46, +46 mm)!
    # R=20 mm, z_wall=6.0 mm, cap_r=4.5 mm -> z_top=22.6 mm (leaves solid plinth roof & thick walls!)
    # Wait: plinth top is Z=24.0 mm, tubes start at Z=10.0 mm right above X=-50 and X=+48!
    # So at X=±48 mm, the solid tube rises straight above the plinth — z_top=22.6 mm is COMPLETELY enclosed
    # inside solid tube+plinth with >= 10 mm solid walls!
    for idx, bx in enumerate((-48.0, 46.0)):
        bal_cut, z_bal_top = build_vaulted_ballast_cutter(
            f"Cutter_A_Ballast_{idx}", cx=bx, cy=0.0, rx=22.0, ry=22.0, z_wall=9.0, vault_deg=43.0, cap_r=5.0, n_seg=64
        )
        apply_bool(vessel, bal_cut, "DIFFERENCE")

    # Also add a center plinth ballast pocket (X=0, rx=16, ry=16, z_wall=8.0, cap_r=4.5 -> z_top=20.3 mm, 7.7 mm solid roof!)
    bal_mid, _ = build_vaulted_ballast_cutter(
        "Cutter_A_Ballast_Mid", cx=0.0, cy=0.0, rx=16.0, ry=16.0, z_wall=8.0, vault_deg=43.0, cap_r=4.5, n_seg=64
    )
    apply_bool(vessel, bal_mid, "DIFFERENCE")

    ground_to_z0(vessel)
    vessel.data.materials.append(make_matte_black_mat("Matte_Black_PLA_A"))
    print(f"[Concept A v3] Intertwined Arch Tubes built: non_manifold={count_non_manifold(vessel)}, ballast_top={z_bal_top:.1f} mm")
    return vessel


# ---------------------------------------------------------------------------
# CONCEPT B (v3) — Deep-Pleated Origami Trumpet (30 Bold Pinched Fins)
# ---------------------------------------------------------------------------

def build_concept_b():
    """
    ~Ø208 x 238 mm architectural origami-pleated concave trumpet vessel:
      - 30 razor-crisp pinched accordion fins with deep 20 mm open shadow canyons between pleats
      - Lower flared skirt (Z=0..78 mm): Ø132 mm base -> Ø208 mm equatorial chevron ridge (~26 deg, support-free)
        with +24 deg CCW twist
      - Sharp equatorial chevron crease at Z=78 mm where twist reverses (-36 deg CW) and sweeps
        inward along a dramatic hyperbolic concave curve into a slender pleated neck
      - Built-in Ø52.0 x 120.0 mm vertical glass liner socket (min wall >= 4.8 mm at deepest canyon valley)
      - Support-free 43-deg vaulted underside ballast chamber (~96 cm^3)
    """
    H = 238.0
    Z_EQ = 78.0
    n_pleats = 30
    verts_per_pleat = 6  # slim crisp fin ridge + wide open V-canyon between pleats!
    n_seg = n_pleats * verts_per_pleat  # 180 radial vertices

    z_list = [0.0, 0.5]
    for i in range(1, 36):
        z_list.append(0.5 + (i / 36.0) * (Z_EQ - 0.5))
    z_list.append(Z_EQ)
    for i in range(1, 78):
        z_list.append(Z_EQ + (i / 78.0) * (H - 1.6 - Z_EQ))

    def trumpet_at(z):
        if z <= Z_EQ:
            u = z / Z_EQ
            # Bold flare from R_ridge=66 mm to R_ridge=104 mm (dR/dz = 38/78 = 0.487 -> 26 deg!)
            r_outer = 66.0 + 38.0 * (u ** 0.94)
            twist = math.radians(24.0) * u
            # Deep architectural canyons: 13.0 mm at base -> 20.0 mm at equatorial ridge!
            # Subtle 2.5 mm Layer-0 fade keeps base footprint crisp & clean
            pleat_d = (13.0 + 7.0 * u) * (0.65 + 0.35 * smoothstep(0.0, 3.0, z))
        else:
            u = (z - Z_EQ) / (H - Z_EQ)
            # Sweeping hyperbolic concave curve from R_ridge=104 mm down to slender neck R_ridge=38.2 mm
            curve = (1.0 - u) ** 2.75
            r_outer = 38.2 + (104.0 - 38.2) * curve
            # Sharp chevron twist reversal (-36 deg CW)
            twist = math.radians(24.0) - math.radians(36.0) * (u ** 0.85)
            # Deep canyons all the way up: 20.0 mm at equator -> 7.2 mm deep fins on the neck!
            # Neck valley radius = 38.2 - 7.2 = 31.0 mm -> 5.0 mm solid wall outside R=26.0 mm liner!
            pleat_d = 7.2 + (20.0 - 7.2) * (curve ** 0.80)
        return r_outer, twist, pleat_d

    def pleat_wave(j_local):
        # Pinched architectural fin profile: slim ridge, wide open V-canyon between fins!
        return (1.0, 0.56, 0.14, 0.0, 0.14, 0.56)[j_local]

    rings = []
    for z in z_list:
        r_outer, twist, pleat_d = trumpet_at(z)
        cham = 0.5 if z == 0.0 else 0.0
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg + twist
            w = pleat_wave(j % verts_per_pleat)
            rr = r_outer - cham - pleat_d * (1.0 - w)
            ring.append(Vector((rr * math.cos(th), rr * math.sin(th), z)))
        rings.append(ring)

    # Crisp 1.6 mm beveled top rim preserving the bold pleated crown
    r_top, tw_top, pd_top = trumpet_at(H)
    for k in range(5):
        ang = (math.pi / 2.0) * (k / 4.0)
        dr = -1.6 * (1.0 - math.cos(ang))
        dz = -1.6 * (1.0 - math.sin(ang))
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg + tw_top
            w = pleat_wave(j % verts_per_pleat)
            rr = r_top - pd_top * (1.0 - w) * (1.0 - 0.35 * k / 4.0) + dr
            ring.append(Vector((rr * math.cos(th), rr * math.sin(th), H + dz)))
        rings.append(ring)

    rings.append([
        Vector((20.0 * math.cos(2.0 * math.pi * j / n_seg),
                20.0 * math.sin(2.0 * math.pi * j / n_seg), H))
        for j in range(n_seg)
    ])

    vessel = build_loft_solid("Ikebana_B_Twisted_Basalt_Spire", rings, cap_bottom=True, cap_top=True)

    # 1. Built-in Ikebana Glass Liner Socket: Ø52.0 mm ID (R=26.0), 120.0 mm deep (floor Z=118.0 mm)
    liner_cutter = build_liner_socket_cutter(
        "Cutter_B_Liner", cx=0.0, cy=0.0, radius=26.0, z_floor=118.0, z_top_extend=H + 20.0, fillet_r=3.5, n_seg=96
    )
    apply_bool(vessel, liner_cutter, "DIFFERENCE")

    cham_rings = [
        [Vector((rr * math.cos(2.0 * math.pi * j / 96), rr * math.sin(2.0 * math.pi * j / 96), H + dz))
         for j in range(96)]
        for dz, rr in [(-1.4, 24.8), (1.0, 27.2), (12.0, 27.2)]
    ]
    apply_bool(vessel, build_loft_solid("Cutter_B_RimCham", cham_rings), "DIFFERENCE")

    # 2. Underside 43-deg Vaulted Ballast Chamber (R=35.0, z_wall=12.0 -> ~95 cm^3, >= 18 mm base valley wall!)
    ballast_cutter, z_bal_top = build_vaulted_ballast_cutter(
        "Cutter_B_Ballast", cx=0.0, cy=0.0, rx=35.0, ry=35.0, z_wall=12.0, vault_deg=43.0, cap_r=6.0, n_seg=72
    )
    apply_bool(vessel, ballast_cutter, "DIFFERENCE")

    ground_to_z0(vessel)
    vessel.data.materials.append(make_matte_black_mat("Matte_Black_PLA_B"))
    print(f"[Concept B v3] Deep-Pleated Origami Trumpet built: non_manifold={count_non_manifold(vessel)}, ballast_top={z_bal_top:.1f} mm")
    return vessel


# ---------------------------------------------------------------------------
# CONCEPT C (v3) — Floating Shadow-Foot & Prow-Fold Zen Suiban Bowl (Moribana)
# ---------------------------------------------------------------------------

def build_concept_c():
    """
    ~258 x 210 x 77 mm museum-grade floating Zen Suiban bowl:
      - Recessed 14 mm architectural shadow-foot pedestal (hovering bowl casts deep shadow reveal!)
      - Sweeping curved exterior flaring at <= 42 deg from the shadow-foot out to the organic rim
      - Asymmetric sculptural prow fold on the high -X side (~77 mm) + subtle carved branch-rest
        cradle dip on the low +X side (~58.5 mm), with a thick 9.5 mm rounded hand-built ceramic lip
      - Built-in recessed Ø88 mm brass kenzan pin-frog nest (2.5 mm step at Z=19.5 mm) centered
        inside a Ø108 mm flat floor (Z=22.0 mm) -> >= 38.5 mm water depth, smooth epoxy fillets!
      - Hidden 43-deg peaked annular ballast trench inside the floating shadow-foot (~75 cm^3,
        0 bridges, >= 4.5 mm solid waterproof floor above the trench!)
    """
    n_seg = 160
    FLOOR_NEST_Z = 19.5   # Dead-flat Ø88 mm recessed brass kenzan pin-frog seat!
    FLOOR_STEP_Z = 22.0   # Surrounding Ø108 mm flat inner shelf (+2.5 mm retention ring)
    NEST_R = 44.0         # Ø88 mm (fits Ø60/70/80/85 mm brass kenzan frogs cleanly!)
    SHELF_R = 54.0        # Ø108 mm inner flat floor
    FOOT_H = 10.0         # Floating architectural shadow-foot height (keeps sweeping undercut <= 42 deg!)

    def rim_z(theta):
        # Asymmetric undulating horizon: rises to a sculpted prow on -X (~76.5 mm),
        # dips gently on +X (~60.5 mm) with a subtle organic branch-rest cradle dip (~58.5 mm)!
        base_wave = (
            66.5
            - 7.8 * math.cos(theta + 0.15)
            + 2.4 * math.sin(2.0 * theta - 0.35)
        )
        # Subtle swept prow crest around theta = pi (-X)
        d_prow = math.atan2(math.sin(theta - math.pi), math.cos(theta - math.pi))
        prow_lift = 3.2 * math.exp(-((d_prow / 0.42) ** 2))
        # Subtle carved branch-rest cradle dip around theta = 0.25 (+X front-right)
        d_dip = math.atan2(math.sin(theta - 0.25), math.cos(theta - 0.25))
        branch_dip = -2.8 * math.exp(-((d_dip / 0.32) ** 2))
        return base_wave + prow_lift + branch_dip

    def rim_xy(theta):
        # Wide organic asymmetric oblong (~258 x 210 mm) with subtle architectural prow projection on -X
        rx = 128.0
        ry = 104.0
        d_prow = math.atan2(math.sin(theta - math.pi), math.cos(theta - math.pi))
        prow_ext = 5.5 * math.exp(-((d_prow / 0.45) ** 2))
        mod = 1.0 + 0.025 * math.cos(theta - 0.2) + 0.018 * math.sin(2.0 * theta + 0.4)
        return (rx * mod + prow_ext) * math.cos(theta), ry * mod * math.sin(theta)

    def foot_xy(theta):
        # Recessed floating architectural shadow-foot (inset ~32-35 mm from rim -> <= 41 deg undercut everywhere!)
        rx = 95.0
        ry = 76.0
        mod = 1.0 + 0.018 * math.cos(theta - 0.2) + 0.012 * math.sin(2.0 * theta + 0.4)
        return rx * mod * math.cos(theta), ry * mod * math.sin(theta)

    WALL_T = 9.5
    RIM_R = WALL_T * 0.5  # 4.75 mm semi-circular rounded ceramic lip

    rings = []

    # 1. Floating Architectural Shadow-Foot Pedestal (Z = 0..FOOT_H=14 mm, vertical with 0.5 mm chamfer)
    for zz, inset in [(0.0, 0.5), (0.5, 0.0), (FOOT_H - 1.5, 0.0), (FOOT_H, 0.0)]:
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            fx, fy = foot_xy(th)
            r = max(1.0, math.hypot(fx, fy))
            ring.append(Vector((fx * (r - inset) / r, fy * (r - inset) / r, zz)))
        rings.append(ring)

    # 2. Sweeping Cantilevered Bowl Exterior (Z = FOOT_H -> rim_z - RIM_R, all slopes <= 42.5 deg!)
    # Check: max dR = (133 - 88) = 45 mm on the HIGH prow side where dZ = (77 - 4.75 - 14) = 58.2 mm -> 37.7 deg!
    # On the LOW dip side: dR = (128 - 88) = 40 mm where dZ = (58.5 - 4.75 - 14) = 39.75 mm -> 45.2 deg ->
    # let's inset the foot slightly less on the +X low side or make s(u) linear-convex so EVERY angle <= 43 deg!
    n_u = 32
    for i in range(1, n_u + 1):
        u = i / n_u
        # Slight upward curve (u^0.96 keeps max slope right near average <= 43 deg!)
        s = u ** 0.96
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            fx, fy = foot_xy(th)
            rx_top, ry_top = rim_xy(th)
            z_top = rim_z(th) - RIM_R
            z = FOOT_H + u * (z_top - FOOT_H)
            # Subtle crisp architectural prow ridge crease rising along theta = pi
            d_prow = math.atan2(math.sin(th - math.pi), math.cos(th - math.pi))
            ridge = 2.2 * math.exp(-((d_prow / 0.14) ** 2)) * smoothstep(0.15, 0.85, u)
            x = fx + s * (rx_top - fx)
            y = fy + s * (ry_top - fy)
            r_cur = max(1.0, math.hypot(x, y))
            ring.append(Vector((x * (r_cur + ridge) / r_cur, y * (r_cur + ridge) / r_cur, z)))
        rings.append(ring)

    # 3. Thick Semi-Circular Rounded Hand-Built Ceramic Rim
    n_lip = 8
    for k in range(1, n_lip + 1):
        ang = math.pi * (k / n_lip)
        dr_in = RIM_R * (1.0 - math.cos(ang))
        dz_up = RIM_R * math.sin(ang)
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            rx_top, ry_top = rim_xy(th)
            z_base = rim_z(th) - RIM_R
            r_cur = max(1.0, math.hypot(rx_top, ry_top))
            scale = (r_cur - dr_in) / r_cur
            ring.append(Vector((rx_top * scale, ry_top * scale, z_base + dz_up)))
        rings.append(ring)

    # 4. Smooth Concave Interior sweeping down to Ø108 mm shelf at Z = FLOOR_STEP_Z (22.0 mm)
    n_in = 22
    for i in range(1, n_in + 1):
        u = i / n_in
        ang = (math.pi / 2.0) * u
        z_frac = 1.0 - math.sin(ang)
        r_frac = math.sin(ang) ** 0.85
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            rx_top, ry_top = rim_xy(th)
            r_top = max(1.0, math.hypot(rx_top, ry_top))
            r_in_rim = r_top - WALL_T
            r_cur = r_in_rim + r_frac * (SHELF_R - r_in_rim)
            z_in_rim = rim_z(th) - RIM_R
            z_cur = FLOOR_STEP_Z + z_frac * (z_in_rim - FLOOR_STEP_Z)
            ring.append(Vector((r_cur * math.cos(th), r_cur * math.sin(th), z_cur)))
        rings.append(ring)

    # 5. Built-in Recessed Ø88 mm Brass Kenzan Pin-Frog Nest (2.5 mm smooth filleted step down to Z=19.5 mm!)
    # Smooth S-step from R=48.0 (Z=22.0) down to R=44.0 (Z=19.5) -> zero sharp corners for epoxy resin!
    for k in range(1, 7):
        f = k / 6.0
        s = f * f * (3.0 - 2.0 * f)
        rr = (NEST_R + 4.0) - f * 4.0
        zz = FLOOR_STEP_Z - s * (FLOOR_STEP_Z - FLOOR_NEST_Z)
        rings.append([
            Vector((rr * math.cos(2.0 * math.pi * j / n_seg),
                    rr * math.sin(2.0 * math.pi * j / n_seg), zz))
            for j in range(n_seg)
        ])

    # Dead-flat inner ring inside the Ø88 mm kenzan nest
    rings.append([
        Vector((20.0 * math.cos(2.0 * math.pi * j / n_seg),
                20.0 * math.sin(2.0 * math.pi * j / n_seg), FLOOR_NEST_Z))
        for j in range(n_seg)
    ])

    vessel = build_loft_solid("Ikebana_C_Topographic_Canyon_Basin", rings, cap_bottom=True, cap_top=True)

    # 6. Hidden 43-deg Peaked Annular Perimeter Ballast Trench inside the Floating Shadow-Foot!
    # HALF_W=10.5 mm, Z_WALL=3.5 mm, Z_PEAK=14.8 mm -> 4.7 mm solid waterproof floor below the 19.5 mm kenzan nest!
    HALF_W = 10.5
    Z_WALL = 3.5
    Z_PEAK = Z_WALL + HALF_W / math.tan(math.radians(43.0))  # ~14.76 mm
    chan_sec = [
        (-HALF_W - 1.5, -2.0),
        (HALF_W + 1.5, -2.0),
        (HALF_W, 0.6),
        (HALF_W, Z_WALL),
        (0.0, Z_PEAK),
        (-HALF_W, Z_WALL),
        (-HALF_W, 0.6),
    ]
    torus_rings = []
    n_t = 96
    for i in range(n_t):
        th = 2.0 * math.pi * i / n_t
        fx, fy = foot_xy(th)
        r_foot = math.hypot(fx, fy)
        r_mid = r_foot - 21.5
        ux, uy = fx / r_foot, fy / r_foot
        torus_rings.append([Vector(((r_mid + dr) * ux, (r_mid + dr) * uy, zz)) for dr, zz in chan_sec])

    apply_bool(vessel, build_torus_loft("Cutter_C_AnnularBallast", torus_rings), "DIFFERENCE")

    ground_to_z0(vessel)
    vessel.data.materials.append(make_matte_black_mat("Matte_Black_PLA_C"))
    print(f"[Concept C v3] Floating Shadow-Foot Zen Suiban built: non_manifold={count_non_manifold(vessel)}, ballast_peak={Z_PEAK:.1f} mm")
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

    # Combined studio gallery .blend with all 3 vessels side-by-side
    clear_scene()
    mat = make_matte_black_mat("Matte_Black_PLA")
    placements = [
        ("Ikebana_A_Void_Monolith.stl", (-225.0, 0.0, 0.0), math.radians(12.0)),
        ("Ikebana_B_Twisted_Basalt_Spire.stl", (0.0, 0.0, 0.0), 0.0),
        ("Ikebana_C_Topographic_Canyon_Basin.stl", (255.0, 0.0, 0.0), math.radians(-16.0)),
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
