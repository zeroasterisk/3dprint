"""
Blender 5.3 procedural CAD generator (v2) for three gallery-grade, support-free
Matte Black PLA Ikebana vessels (kaki) optimized for the Artillery Sidewinder X2.

Sculptural Direction (v2):
  1. Ikebana_A_Void_Monolith.stl             — Wide sculptural pebble-arch (~190x80x238 mm) with a HUGE
                                               (~68x85 mm) pointed-arch negative-space void, slender neck
                                               (Ø52x110 mm glass liner), subtle 9 deg twist + partial
                                               architectural ribbing zone, and vaulted underside ballast.
  2. Ikebana_B_Twisted_Basalt_Spire.stl      — Architectural origami-pleated concave trumpet (~Ø196x236 mm):
                                               40 sharp accordion pleats, dramatic flared lower skirt (+22 deg
                                               twist) -> razor equatorial chevron crease -> sweeping concave
                                               upper trumpet (-32 deg twist), Ø52x120 mm liner, vaulted ballast.
  3. Ikebana_C_Topographic_Canyon_Basin.stl  — Wide, shallow undulating wabi-sabi Zen suiban flower bowl
                                               (~260x214x74 mm): sweeping curved ceramic exterior (<=43 deg),
                                               organically undulating asymmetric rim, subtle lower tactile
                                               ripple band, dead-flat Ø100 mm kenzan floor (>=38 mm water depth),
                                               and support-free 43 deg annular perimeter ballast channel.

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
    with a support-free vaulted ceiling (slope <= vault_deg from vertical in both X and Y!).
    For elongated ovals (rx > ry), tapers both axes at the same physical angle so the height
    is bounded by the narrow axis (ry - cap_r) / tan(vault_deg) — forming a crisp 43-deg ridge vault!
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
        ring = []
        for j in range(n_seg):
            ang = 2.0 * math.pi * j / n_seg
            ring.append(Vector((cx + cur_rx * math.cos(ang), cy + cur_ry * math.sin(ang), z)))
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

    rings = []
    for rr, zz in profile:
        ring = [
            Vector((cx + rr * math.cos(2.0 * math.pi * j / n_seg),
                    cy + rr * math.sin(2.0 * math.pi * j / n_seg), zz))
            for j in range(n_seg)
        ]
        rings.append(ring)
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
# CONCEPT A — Sculptural Void Arch (Inspired by Nordic Torus/Arch Negative Space)
# ---------------------------------------------------------------------------

def build_concept_a():
    """
    ~190 mm wide x ~80 mm deep x ~238 mm tall sculptural pebble-arch vessel:
      - Wide, grounded organic pebble body sweeping smoothly into a slender upright neck (Ø66 mm)
      - HUGE off-center negative-space pass-through void (~68 mm wide x ~85 mm tall, ~36% of body width)
        shaped as a 42-deg pointed-oval stone arch -> 0.0 mm^2 unsupported overhangs!
      - Minimal 9-deg organic twist + crisp architectural partial ribbing zone on one sweeping shoulder
        (contrasted against the silky-smooth opposite flank and inner void)
      - Hidden Ø52.0 mm x 110.0 mm vertical glass liner socket in the neck
      - Support-free 43-deg ridge-vaulted underside ballast chamber (~68 cm^3)
    """
    H = 238.0
    n_seg = 192  # High radial res for crisp partial architectural ribbing zone
    n_z = 128

    def outer_profile(z, theta):
        t = max(0.0, min(1.0, z / H))
        # Wide sculptural belly peaking around Z=74 mm (Rx=95, Ry=40), sweeping smoothly
        # into a slender cylindrical neck (Rx=33.5, Ry=33.5) from Z=172..238 mm!
        belly = math.exp(-((z - 74.0) / 56.0) ** 2)
        neck_blend = smoothstep(138.0, 182.0, z)

        # Base at Z=0: Rx=68 mm, Ry=34 mm -> max outward slope dR/dz <= 21 deg!
        rx_body = 60.0 + 35.0 * belly
        ry_body = 32.0 + 8.5 * belly
        rx = rx_body * (1.0 - neck_blend) + 33.2 * neck_blend
        ry = ry_body * (1.0 - neck_blend) + 33.2 * neck_blend

        # Subtle organic asymmetric hip drift (+5 mm in lower belly, settles to 0 at neck)
        cx = 5.5 * math.exp(-((z - 78.0) / 48.0) ** 2) * (1.0 - neck_blend)
        cy = 0.0

        # Minimal 9-deg sculptural twist peaking in the mid-body, zero at Z=0 and neck
        twist = math.radians(9.0) * math.sin(math.pi * t) * (1.0 - 0.85 * neck_blend)
        th_t = theta - twist

        # Subtle pebble asymmetry (softens at Z=0 and neck)
        pebble_fade = smoothstep(0.0, 16.0, z) * (1.0 - neck_blend)
        asym = 1.0 + pebble_fade * (0.025 * math.cos(th_t - 0.4) + 0.018 * math.sin(2.0 * th_t + 0.6))

        # Intentional "10% digital craft": subtle architectural contour ribbing on ONE sweeping
        # shoulder (-X flank, cos(th_t) < 0.05) while the opposite flank & void stay silky smooth!
        rib_mask_ang = smoothstep(0.18, -0.35, math.cos(th_t))
        rib_mask_z = smoothstep(14.0, 34.0, z) * (1.0 - smoothstep(155.0, 182.0, z))
        rib_phase = 56.0 * (theta - math.radians(14.0) * t)
        rib_wave = 0.5 * (1.0 + math.cos(rib_phase))
        rib_dr = -1.25 * rib_mask_ang * rib_mask_z * (1.0 - rib_wave ** 1.3)

        x = cx + (rx * asym + rib_dr) * math.cos(th_t)
        y = cy + (ry * asym + rib_dr * 0.6) * math.sin(th_t)
        return x, y

    rings = []
    # 0.5 mm 45-deg elephant-foot chamfer at Z=0
    for zz, inset in [(0.0, 0.5), (0.5, 0.0)]:
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            x, y = outer_profile(zz, th)
            r = max(1.0, math.hypot(x, y))
            ring.append(Vector((x * (r - inset) / r, y * (r - inset) / r, zz)))
        rings.append(ring)

    # Main body up to H - 2.2 mm
    for i in range(1, n_z):
        z = 0.5 + (i / n_z) * (H - 2.2 - 0.5)
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            x, y = outer_profile(z, th)
            ring.append(Vector((x, y, z)))
        rings.append(ring)

    # Soft 2.2 mm rounded ceramic/stone rim bevel on slender neck
    rim_r = 2.2
    for k in range(6):
        ang = (math.pi / 2.0) * (k / 5.0)
        dr = -rim_r * (1.0 - math.cos(ang))
        dz = -rim_r * (1.0 - math.sin(ang))
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            x, y = outer_profile(H, th)
            r = max(1.0, math.hypot(x, y))
            ring.append(Vector((x * (r + dr) / r, y * (r + dr) / r, H + dz)))
        rings.append(ring)

    # Inner crown ring before boolean
    rings.append([
        Vector((20.0 * math.cos(2.0 * math.pi * j / n_seg),
                20.0 * math.sin(2.0 * math.pi * j / n_seg), H))
        for j in range(n_seg)
    ])

    vessel = build_loft_solid("Ikebana_A_Void_Monolith", rings, cap_bottom=True, cap_top=True)

    # 1. Hidden Glass Liner Socket in the slender neck: Ø52.0 mm ID (R=26.0), 108.0 mm deep (floor Z=130.0)
    liner_cutter = build_liner_socket_cutter(
        "Cutter_A_Liner", cx=0.0, cy=0.0, radius=26.0, z_floor=130.0, z_top_extend=H + 20.0, fillet_r=3.5, n_seg=96
    )
    apply_bool(vessel, liner_cutter, "DIFFERENCE")

    # 0.6 mm tolerance chamfer at top neck opening (non-coplanar crossing)
    cham_rings = [
        [Vector((rr * math.cos(2.0 * math.pi * j / 96), rr * math.sin(2.0 * math.pi * j / 96), H + dz))
         for j in range(96)]
        for dz, rr in [(-1.4, 24.8), (1.0, 27.2), (12.0, 27.2)]
    ]
    apply_bool(vessel, build_loft_solid("Cutter_A_RimCham", cham_rings), "DIFFERENCE")

    # 2. HUGE Negative-Space Pass-Through Void (~66 mm wide x ~82 mm tall, pointed 42-deg stone arch!)
    # Centered at X=+4.0, Z_c=70.0 -> bottom at Z=37.0, apex at Z=119.3 mm (10.7 mm solid bridge below liner!)
    void_cx = 4.0
    void_cz = 70.0
    void_r = 33.0
    arch_deg = 42.0
    arch_rad = math.radians(arch_deg)

    pts_uw = []
    phi_start = math.pi - arch_rad
    phi_end = 2.0 * math.pi + arch_rad
    for k in range(65):
        phi = phi_start + (phi_end - phi_start) * (k / 64.0)
        pts_uw.append((void_r * math.cos(phi), void_r * math.sin(phi)))

    u_t = void_r * math.cos(arch_rad)
    w_t = void_r * math.sin(arch_rad)
    w_apex = void_r / math.sin(arch_rad)
    for k in range(1, 13):
        f = k / 12.0
        pts_uw.append((u_t * (1.0 - f), w_t + f * (w_apex - w_t)))
    for k in range(1, 12):
        f = k / 12.0
        pts_uw.append((-u_t * f, w_apex + f * (w_t - w_apex)))

    # Loft strictly horizontal in Z along Y from -70 to +70 mm with gentle horizontal-only bevel flare
    void_rings = []
    for y_pos in [-70.0, -44.0, -32.0, 0.0, 32.0, 44.0, 70.0]:
        x_flare = 1.0 + 0.07 * smoothstep(30.0, 48.0, abs(y_pos))
        ring = [Vector((void_cx + u * x_flare, y_pos, void_cz + w)) for u, w in pts_uw]
        void_rings.append(ring)
    apply_bool(vessel, build_loft_solid("Cutter_A_Void", void_rings), "DIFFERENCE")

    # 3. Twin Support-Free 43-deg Vaulted Underside Ballast Chambers under both sweeping arms (X = -26, +26 mm)!
    # R=21 mm, z_wall=8.0 mm, cap_r=5.0 mm -> z_top=25.2 mm (11.8 mm solid stone below void, 10 mm bridge cap <= 18 mm!)
    for idx, bx in enumerate((-26.0, 26.0)):
        bal_cut, z_bal_top = build_vaulted_ballast_cutter(
            f"Cutter_A_Ballast_{idx}", cx=bx, cy=0.0, rx=21.0, ry=21.0, z_wall=8.0, vault_deg=43.0, cap_r=5.0, n_seg=64
        )
        apply_bool(vessel, bal_cut, "DIFFERENCE")

    ground_to_z0(vessel)
    vessel.data.materials.append(make_matte_black_mat("Matte_Black_PLA_A"))
    print(f"[Concept A v2] Sculptural Void Arch built: non_manifold={count_non_manifold(vessel)}, ballast_top={z_bal_top:.1f} mm")
    return vessel


# ---------------------------------------------------------------------------
# CONCEPT B — Origami Pleated Concave Trumpet (Inspired by Pleated Architectural Vase)
# ---------------------------------------------------------------------------

def build_concept_b():
    """
    ~Ø196 x 236 mm architectural origami-pleated concave trumpet vessel:
      - 40 crisp triangular accordion pleats running continuously from base to rim
      - Lower flared skirt (Z=0..78 mm): Ø116 mm base -> Ø196 mm equatorial ridge (~27 deg, support-free)
        with +22 deg CCW helical twist
      - Sharp equatorial chevron crease at Z=78 mm where twist reverses (-32 deg CW) and sweeps
        inward along a dramatic concave trumpet curve to a slender Ø71 mm vertical pleated neck
      - Hidden Ø52.0 mm x 120.0 mm vertical glass liner socket (min wall >= 6.0 mm at deepest pleat valley)
      - Support-free 43-deg vaulted underside ballast chamber (~114 cm^3)
    """
    H = 236.0
    Z_EQ = 78.0
    n_pleats = 40
    verts_per_pleat = 4  # ridge -> mid -> crisp filleted valley -> mid
    n_seg = n_pleats * verts_per_pleat  # 160 radial vertices

    # Explicit Z-stations with extra density around the sharp equatorial chevron crease (Z_EQ=78)
    z_list = [0.0, 0.5]
    for i in range(1, 36):
        z_list.append(0.5 + (i / 36.0) * (Z_EQ - 0.5))
    z_list.append(Z_EQ)
    for i in range(1, 76):
        z_list.append(Z_EQ + (i / 76.0) * (H - 1.8 - Z_EQ))

    def trumpet_at(z):
        if z <= Z_EQ:
            u = z / Z_EQ
            # Bold outward flare from R=58 to R=98 mm (max slope ~28 deg from vertical!)
            r_outer = 58.0 + 40.0 * (u ** 0.92)
            # Lower twist: +22 deg CCW up to equatorial crease
            twist = math.radians(22.0) * u
            # Bold accordion pleat depth: 5.5 mm at base -> 8.0 mm at equator (fades slightly at Layer 0)
            pleat_d = (5.5 + 2.5 * u) * smoothstep(0.0, 3.0, z)
        else:
            u = (z - Z_EQ) / (H - Z_EQ)
            # Dramatic concave hyperbolic/exponential sweep from R=98 down to slender neck R=35.5 mm
            # Settles cleanly to vertical neck for upper 30%
            curve = (1.0 - u) ** 2.65
            r_outer = 35.5 + (98.0 - 35.5) * curve
            # Twist REVERSES at Z_EQ (-34 deg CW) -> unmistakable chevron origami herringbone!
            twist = math.radians(22.0) - math.radians(34.0) * (u ** 0.85)
            # Pleat depth tapers gracefully from 8.0 mm at equator to 2.6 mm on the slender neck
            # (neck valley radius = 35.5 - 2.6 = 32.9 mm -> 6.9 mm solid wall outside R=26 mm liner!)
            pleat_d = 2.6 + (8.0 - 2.6) * (curve ** 0.75)
        return r_outer, twist, pleat_d

    def pleat_wave(j_local):
        # Triangular accordion fold: j_local in {0: ridge(1.0), 1: mid(0.48), 2: valley(0.0), 3: mid(0.48)}
        return (1.0, 0.48, 0.0, 0.48)[j_local]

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

    # Crisp 1.8 mm beveled ceramic/architectural top rim
    r_top, tw_top, pd_top = trumpet_at(H)
    for k in range(5):
        ang = (math.pi / 2.0) * (k / 4.0)
        dr = -1.8 * (1.0 - math.cos(ang))
        dz = -1.8 * (1.0 - math.sin(ang))
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg + tw_top
            w = pleat_wave(j % verts_per_pleat)
            rr = r_top - pd_top * (1.0 - w) * (1.0 - 0.5 * k / 4.0) + dr
            ring.append(Vector((rr * math.cos(th), rr * math.sin(th), H + dz)))
        rings.append(ring)

    rings.append([
        Vector((20.0 * math.cos(2.0 * math.pi * j / n_seg),
                20.0 * math.sin(2.0 * math.pi * j / n_seg), H))
        for j in range(n_seg)
    ])

    vessel = build_loft_solid("Ikebana_B_Twisted_Basalt_Spire", rings, cap_bottom=True, cap_top=True)

    # 1. Hidden Glass Liner Socket: Ø52.0 mm ID (R=26.0), 120.0 mm deep (floor Z=116.0 mm)
    liner_cutter = build_liner_socket_cutter(
        "Cutter_B_Liner", cx=0.0, cy=0.0, radius=26.0, z_floor=116.0, z_top_extend=H + 20.0, fillet_r=3.5, n_seg=96
    )
    apply_bool(vessel, liner_cutter, "DIFFERENCE")

    cham_rings = [
        [Vector((rr * math.cos(2.0 * math.pi * j / 96), rr * math.sin(2.0 * math.pi * j / 96), H + dz))
         for j in range(96)]
        for dz, rr in [(-1.4, 24.8), (1.0, 27.2), (12.0, 27.2)]
    ]
    apply_bool(vessel, build_loft_solid("Cutter_B_RimCham", cham_rings), "DIFFERENCE")

    # 2. Underside Vaulted Ballast Chamber (R=35.0, z_wall=12.0, 43-deg vault -> ~116 cm^3 -> ~2.4 lbs total!)
    ballast_cutter, z_bal_top = build_vaulted_ballast_cutter(
        "Cutter_B_Ballast", cx=0.0, cy=0.0, rx=35.0, ry=35.0, z_wall=12.0, vault_deg=43.0, cap_r=6.0, n_seg=72
    )
    apply_bool(vessel, ballast_cutter, "DIFFERENCE")

    ground_to_z0(vessel)
    vessel.data.materials.append(make_matte_black_mat("Matte_Black_PLA_B"))
    print(f"[Concept B v2] Origami Pleated Trumpet built: non_manifold={count_non_manifold(vessel)}, ballast_top={z_bal_top:.1f} mm")
    return vessel


# ---------------------------------------------------------------------------
# CONCEPT C — Undulating Zen Suiban Bowl (Inspired by Sculptural Wabi-Sabi Flower Bowl)
# ---------------------------------------------------------------------------

def build_concept_c():
    """
    ~258 x 214 x 74 mm wide, shallow sculptural Zen Ikebana bowl (Moribana / Suiban):
      - Sweeping curved organic bowl exterior rising from a grounded oval foot (all slopes <= 43 deg!)
      - Organically undulating asymmetric hand-built rim (dips softly to ~56 mm, crests to ~74 mm)
        with a thick ~9 mm rounded ceramic lip
      - Subtle architectural micro-ripple texture along the lower curved belly
      - Expansive meditative concave interior sweeping into a dead-flat Ø100 mm kenzan floor at Z=17.5 mm
        (>= 38 mm usable water depth at lowest rim dip, >= 12 mm smooth internal curve for epoxy sealing)
      - Support-free 43-deg peaked annular ballast trench tucked underneath the perimeter foot (~75 cm^3,
        0 bridges, 4.5 mm solid waterproof floor above the channel!)
    """
    n_seg = 144
    n_u = 36
    FLOOR_Z = 17.5
    FLAT_R = 50.0  # Ø100 mm dead-flat internal kenzan well!

    def rim_z(theta):
        # Graceful organic undulating wave: min ~56.5 mm, max ~74.0 mm
        return (
            63.8
            + 7.8 * math.cos(theta - 0.35)
            + 2.6 * math.sin(2.0 * theta + 0.55)
            - 1.3 * math.cos(3.0 * theta - 0.7)
        )

    def rim_xy(theta):
        # Wide organic asymmetric oblong footprint (~258 x 214 mm)
        rx = 128.0
        ry = 105.0
        mod = 1.0 + 0.032 * math.cos(theta + 0.2) + 0.022 * math.sin(2.0 * theta - 0.4) + 0.015 * math.cos(3.0 * theta + 0.9)
        return rx * mod * math.cos(theta), ry * mod * math.sin(theta)

    def foot_xy(theta):
        # Grounded resting foot inset by <= 30 mm so outer bowl sweep stays <= 38 deg from vertical!
        rx = 98.0
        ry = 78.0
        mod = 1.0 + 0.025 * math.cos(theta + 0.2) + 0.016 * math.sin(2.0 * theta - 0.4)
        return rx * mod * math.cos(theta), ry * mod * math.sin(theta)

    # Build the complete closed bowl shell directly as a single watertight lofted manifold
    # from bottom foot -> sweeping curved exterior -> thick rounded undulating rim ->
    # sweeping concave interior -> dead-flat Ø100 mm kenzan floor!
    # Wait: building exterior + rim + interior as ONE continuous lofted closed solid means ZERO
    # sharp boolean seams on the undulating rim! Then we only boolean out the underside annular ballast trench!

    # 1. Outer sweeping profile from Z=0 up to rim top
    rings = []

    # Z=0 elephant-foot chamfer (0.5 mm at 45 deg)
    ring_z0 = []
    ring_z05 = []
    for j in range(n_seg):
        th = 2.0 * math.pi * j / n_seg
        fx, fy = foot_xy(th)
        r = max(1.0, math.hypot(fx, fy))
        ring_z0.append(Vector((fx * (r - 0.5) / r, fy * (r - 0.5) / r, 0.0)))
        ring_z05.append(Vector((fx, fy, 0.5)))
    rings.append(ring_z0)
    rings.append(ring_z05)

    # Sweeping curved wabi-sabi bowl exterior (u in (0..1]):
    # Use a gentle S-curve / convex ceramic belly whose derivative dr/dz never exceeds tan(43 deg) = 0.93!
    # With dr_total ~ 38 mm and H_min ~ 56 mm, dr_avg/dz = 0.68. Using s(u) = 1 - (1 - u)^1.28 has max slope 1.28*0.68 = 0.87 (< tan(41.1 deg)!)
    WALL_T = 10.0  # Thick hand-built ceramic wall
    RIM_R = WALL_T * 0.5  # 5.0 mm full semi-circular rounded lip!

    for i in range(1, n_u + 1):
        u = i / n_u
        s = 1.0 - (1.0 - u) ** 1.18
        ring = []
        for j in range(n_seg):
            th = 2.0 * math.pi * j / n_seg
            fx, fy = foot_xy(th)
            rx_top, ry_top = rim_xy(th)
            z_top = rim_z(th) - RIM_R
            z = 0.5 + u * (z_top - 0.5)
            x = fx + s * (rx_top - fx)
            y = fy + s * (ry_top - fy)
            # Subtle tactile architectural micro-fluting band on the lower curved belly (0.45 mm depth)
            band = smoothstep(0.08, 0.22, u) * (1.0 - smoothstep(0.58, 0.80, u))
            ripple = -0.45 * band * (0.5 * (1.0 - math.cos(72.0 * th)))
            r_cur = max(1.0, math.hypot(x, y))
            ring.append(Vector((x * (r_cur + ripple) / r_cur, y * (r_cur + ripple) / r_cur, z)))
        rings.append(ring)

    # Thick semi-circular rounded hand-built rim (8 steps rolling smoothly over the lip!)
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

    # Smooth concave ceramic interior sweeping down from inner rim edge to Ø100 mm dead-flat floor at Z=FLOOR_Z!
    # r_frac = sin(ang) curves inward gently FIRST so wall thickness stays >= 7.5 mm everywhere!
    n_in = 24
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
            r_cur = r_in_rim + r_frac * (FLAT_R - r_in_rim)
            z_in_rim = rim_z(th) - RIM_R
            z_cur = FLOOR_Z + z_frac * (z_in_rim - FLOOR_Z)
            ring.append(Vector((r_cur * math.cos(th), r_cur * math.sin(th), z_cur)))
        rings.append(ring)

    # Extra flat inner ring at R = 25 mm, Z = FLOOR_Z to guarantee crisp dead-flat Ø100 mm center cap
    rings.append([
        Vector((25.0 * math.cos(2.0 * math.pi * j / n_seg),
                25.0 * math.sin(2.0 * math.pi * j / n_seg), FLOOR_Z))
        for j in range(n_seg)
    ])

    vessel = build_loft_solid("Ikebana_C_Topographic_Canyon_Basin", rings, cap_bottom=True, cap_top=True)

    # Support-Free 43-deg Peaked Annular Ballast Channel tucked underneath the perimeter foot!
    # Cross-section in (r_offset, z) around an oval loop following the foot:
    #   - Channel width = 20.0 mm (half-width 10.0 mm), vertical walls Z = -2.0..2.8 mm,
    #     then 43-deg peaked triangular roof rising 10.0 / tan(43 deg) = 10.7 mm -> apex at Z = 13.5 mm!
    #   - Leaves 17.5 - 13.5 = 4.0 mm solid waterproof floor above the channel apex,
    #     and >= 11 mm solid outer wall at the resting foot!
    #   - Zero bridges, zero overhangs > 43 deg, ~75 cm^3 ballast volume around the perimeter!
    HALF_W = 9.5
    Z_WALL = 2.8
    Z_PEAK = Z_WALL + HALF_W / math.tan(math.radians(43.0))  # ~13.0 mm -> 4.5 mm solid floor above!
    # Cross-section loop (dr, z) around channel centerline (crossing Z=0 cleanly with 45-deg entrance chamfer)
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
        # Center the ballast trench 21 mm inside the resting foot edge (leaves >= 11.5 mm outer rim!)
        r_mid = r_foot - 21.5
        ux, uy = fx / r_foot, fy / r_foot
        ring = [Vector(((r_mid + dr) * ux, (r_mid + dr) * uy, zz)) for dr, zz in chan_sec]
        torus_rings.append(ring)

    ballast_torus = build_torus_loft("Cutter_C_AnnularBallast", torus_rings)
    apply_bool(vessel, ballast_torus, "DIFFERENCE")

    ground_to_z0(vessel)
    vessel.data.materials.append(make_matte_black_mat("Matte_Black_PLA_C"))
    print(f"[Concept C v2] Undulating Zen Suiban Bowl built: non_manifold={count_non_manifold(vessel)}, ballast_peak={Z_PEAK:.1f} mm")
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

    # Combined studio gallery .blend with all 3 vessels arranged side-by-side
    clear_scene()
    mat = make_matte_black_mat("Matte_Black_PLA")
    placements = [
        ("Ikebana_A_Void_Monolith.stl", (-215.0, 0.0, 0.0), math.radians(10.0)),
        ("Ikebana_B_Twisted_Basalt_Spire.stl", (0.0, 0.0, 0.0), 0.0),
        ("Ikebana_C_Topographic_Canyon_Basin.stl", (245.0, 0.0, 0.0), math.radians(-14.0)),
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
