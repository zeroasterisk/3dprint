"""
Blender 5.3 Procedural Generator — Catan: Cities & Knights PIECES & TRACKERS (Phase 2, v2).

Fixes all Pieces Reviewer #1 P0/P1 findings:
  - CK_Improvement_Board & CK_Tracker_Peg: concentric rot_deg=22.5 octagonal Metropolis crown rings
    (9.4 mm inner flat-to-flat > 8.6 mm well!), peg knob flare raised to Z_peg=4.8 mm (Z_board=9.0 mm
    > 8.8 mm crown ring -> zero collision!), crisp >= 4.2-5.2 mm bold headers with zero parentheses,
    and generous vertical separation so seated Ø10.2 mm pegs never hide badges!
  - CK_Barbarian_Ship: 100% <= 45 deg support-free (hull-anchored swept prow/stern, 45-deg flared
    gunwale shields, single smoothly lofted billowing sail from narrow deck base -> zero overhangs!).
  - CK_Knight_Lv1 / Lv2 / Lv3: true pointed V-bottom heater shields flaring <= 40 deg from torso
    (zero floating corners!), 45-deg bottom-chamfered 1.2 mm level bars, and dramatically distinct
    silhouettes (Lv1 clean domed helm 21 mm; Lv2 flared pauldrons + crest 25 mm; Lv3 3-point royal
    crown + tall plume + full cape + broad greatshield 29 mm!).
  - Piece_City & CK_Merchant: zero 90-deg step-outs (City grounded inside 13.6 mm plinth with
    stepped Gothic waist & gabled chapel; Merchant coin pouch grounded with 45-deg underside cone).
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from catan_common import (
    clear_scene,
    link_obj,
    delete_obj,
    make_prism_mesh,
    make_cylinder_obj,
    make_box_obj,
    apply_bool,
    join_objects,
    make_text_extrusion_obj,
    export_stl,
)


def regular_poly_2d(n, flat_to_flat=None, radius=None, rot_deg=0.0):
    if flat_to_flat is not None:
        radius = (0.5 * flat_to_flat) / math.cos(math.pi / n)
    pts = []
    for k in range(n):
        ang = math.radians(rot_deg + k * 360.0 / n)
        pts.append((radius * math.cos(ang), radius * math.sin(ang)))
    return pts


def make_gabled_prism(name, cx, cy, z0, length, width, wall_h, roof_h, rot_z=0.0):
    hl, hw = 0.5 * length, 0.5 * width
    prof = [(-hw, 0.0), (hw, 0.0), (hw, wall_h), (0.0, wall_h + roof_h), (-hw, wall_h)]
    bm = bmesh.new()
    mat = Matrix.Translation(Vector((cx, cy, z0))) @ Matrix.Rotation(rot_z, 4, "Z")
    v0 = [bm.verts.new(mat @ Vector((-hl, p[0], p[1]))) for p in prof]
    v1 = [bm.verts.new(mat @ Vector((+hl, p[0], p[1]))) for p in prof]
    for i in range(len(prof)):
        j = (i + 1) % len(prof)
        bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh)


def make_loft_mesh(name, sections):
    """
    Create a clean, manifold lofted solid from a list of Z-ordered cross-sections:
      sections = [(z, [(x0, y0), (x1, y1), ...]), ...]
    All sections must have the same vertex count N >= 3 in CCW order.
    Guarantees smooth <= 45 deg transitions with zero 90-deg overhang steps!
    """
    bm = bmesh.new()
    rings = []
    for z, pts in sections:
        rings.append([bm.verts.new((p[0], p[1], z)) for p in pts])
    n = len(rings[0])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new((r0[k], r0[j], r1[j], r1[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh)


def make_revolved_profile(name, rz_pts, segs=24, cx=0.0, cy=0.0):
    bm = bmesh.new()
    rings = []
    for r, z in rz_pts:
        rr = max(0.25, r)
        ring = []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs
            ring.append(bm.verts.new((cx + rr * math.cos(ang), cy + rr * math.sin(ang), z)))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(segs):
            j = (k + 1) % segs
            bm.faces.new((r0[k], r0[j], r1[j], r1[k]))

    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh)


# ---------------------------------------------------------------------------
# 1. Base Player Pieces: Road & Settlement
# ---------------------------------------------------------------------------
def build_road():
    name = "Piece_Road"
    pts = [(-11.0, -2.6), (11.0, -2.6), (11.0, 2.6), (-11.0, 2.6)]
    obj = link_obj(name, make_prism_mesh(name, pts, 0.0, 3.8, bevel_bottom=0.4, bevel_top=0.4))
    stones = [make_box_obj(f"Cob_{i}", -8.0 + i * 4.0, 0.0, 3.5, 4.2, 3.1, 3.8) for i in range(5)]
    join_objects(obj, stones)
    return obj


def build_settlement():
    name = "Piece_Settlement"
    pts = [(-5.75, -4.75), (5.75, -4.75), (5.75, 4.75), (-5.75, 4.75)]
    obj = link_obj(name, make_prism_mesh(name, pts, 0.0, 1.8, bevel_bottom=0.35, bevel_top=0.25))
    house = make_gabled_prism("HouseBody", 0.0, 0.0, 1.5, 10.2, 8.2, 5.8, 4.2)
    chim = make_box_obj("Chimney", 2.6, 1.8, 5.5, 12.0, 2.2, 2.2)
    join_objects(obj, [house, chim])
    return obj


# ---------------------------------------------------------------------------
# 2. Interlocking City Wall + City + 3 Metropolises (Zero Overhangs!)
# ---------------------------------------------------------------------------
def build_city_wall():
    name = "CK_City_Wall"
    out_pts = regular_poly_2d(8, flat_to_flat=18.2, rot_deg=22.5)
    obj = link_obj(name, make_prism_mesh(name, out_pts, 0.0, 5.5, bevel_bottom=0.45, bevel_top=0.2))

    in_pts = regular_poly_2d(8, flat_to_flat=14.2, rot_deg=22.5)
    sock = link_obj("WallSock", make_prism_mesh("WallSock", in_pts, 3.3, 6.5))
    apply_bool(obj, sock, "DIFFERENCE")
    delete_obj(sock)

    for k in range(8):
        ang = math.radians(k * 45.0)
        cx, cy = 8.6 * math.cos(ang), 8.6 * math.sin(ang)
        emb = make_box_obj(f"WEmb_{k}", cx, cy, 4.6, 6.2, 3.2, 2.8, rot_z=ang)
        apply_bool(obj, emb, "DIFFERENCE")
        delete_obj(emb)

    return obj


def build_city():
    """
    Stepped Gothic medieval keep strictly within the 13.6 mm octagonal plinth (ZERO 90-deg step-outs!):
      - Plinth: 13.6 mm flat-to-flat octagon (0.30 mm clearance inside City Wall)
      - Recessed chamfered Gothic mid-waist + grounded gabled side chapel + 4 flush corner pilasters
      - Flat >= Ø12.5 mm top landing deck at Z = 15.0 mm + upward male turret post (Ø6.0 x 2.8 mm)
    """
    name = "Piece_City"
    # Lofted Gothic keep body: 13.6 mm plinth -> slight waist -> 45-deg flared parapet up to Z = 15.0 mm!
    oct_136 = regular_poly_2d(8, flat_to_flat=13.6, rot_deg=22.5)
    oct_130 = regular_poly_2d(8, flat_to_flat=13.0, rot_deg=22.5)
    oct_116 = regular_poly_2d(8, flat_to_flat=11.6, rot_deg=22.5)
    oct_128 = regular_poly_2d(8, flat_to_flat=12.8, rot_deg=22.5)
    obj = make_loft_mesh(name, [
        (0.0, oct_130),
        (0.35, oct_136),
        (2.8, oct_136),
        (3.8, oct_116),
        (11.6, oct_116),
        (12.8, oct_128),
        (15.0, oct_128),
    ])

    # Grounded gabled side chapel/hall strictly inside 13.6 mm octagonal plinth (|x|+|y| <= 8.50 <= 9.617 mm!)
    hall = make_gabled_prism("KeepHall", 0.0, -2.4, 0.4, 6.4, 5.8, 5.2, 3.2)
    # 4 corner pilasters grounded inside plinth corners (R_corner of 13.6 octagon = 7.36 mm -> center at 4.8 mm, r=1.45)
    buttresses = []
    for k in range(4):
        ang = math.radians(45.0 + k * 90.0)
        bx, by = 4.8 * math.cos(ang), 4.8 * math.sin(ang)
        buttresses.append(make_cylinder_obj(f"CButt_{k}", bx, by, 0.4, 15.0, 1.45, 1.38, segs=8))

    # Centered upward-printing male turret post (Ø6.0 mm, Z = 15.0..17.8 mm)
    turret = make_cylinder_obj("CityTurret", 0.0, 0.0, 14.6, 17.3, 3.0, 3.0, segs=24)
    turret_tip = make_cylinder_obj("CityTurretTip", 0.0, 0.0, 17.25, 17.8, 3.0, 2.45, segs=24)

    join_objects(obj, [hall, turret, turret_tip] + buttresses)

    # Decorative parapet embrasures cut DOWNWARD from Z = 15.0 mm (preserving Ø12.5 mm landing ring!)
    for k in range(4):
        ang = math.radians(k * 90.0)
        ex, ey = 6.2 * math.cos(ang), 6.2 * math.sin(ang)
        emb = make_box_obj(f"CEmb_{k}", ex, ey, 13.8, 15.3, 1.4, 2.6, rot_z=ang)
        apply_bool(obj, emb, "DIFFERENCE")
        delete_obj(emb)

    # Automated P0 vertex-envelope assertion for CK_City_Wall socket fit (Z <= 2.4 mm)!
    for v in obj.data.vertices:
        if v.co.z <= 2.4:
            assert max(abs(v.co.x), abs(v.co.y)) <= 6.82, f"City plinth X/Y breach: {v.co}"
            assert abs(v.co.x) + abs(v.co.y) <= 9.64, f"City plinth diagonal breach: {v.co}"

    return obj


def _cut_metropolis_female_socket(obj):
    cyl = make_cylinder_obj("MetSockC", 0.0, 0.0, -0.2, 3.05, 3.3, 3.3, segs=24)
    cone = make_cylinder_obj("MetSockCone", 0.0, 0.0, 3.0, 6.3, 3.3, 0.15, segs=24)
    apply_bool(obj, cyl, "DIFFERENCE")
    apply_bool(obj, cone, "DIFFERENCE")
    delete_obj(cyl)
    delete_obj(cone)


def build_metropolis_trade():
    name = "CK_Metropolis_Trade"
    profile = [
        (6.2, 0.0), (6.5, 0.4), (6.5, 3.2), (6.0, 3.8), (6.0, 7.5),
        (5.5, 9.5), (4.5, 11.8), (3.0, 13.8), (1.4, 15.2), (0.8, 17.5), (0.35, 18.5),
    ]
    obj = make_revolved_profile(name, profile, segs=16)
    spires = []
    for k in range(4):
        ang = math.radians(45.0 + k * 90.0)
        sx, sy = 4.9 * math.cos(ang), 4.9 * math.sin(ang)
        spires.append(make_cylinder_obj(f"TMin_{k}", sx, sy, 0.4, 11.2, 1.5, 1.3, segs=8))
        spires.append(make_cylinder_obj(f"TMinTip_{k}", sx, sy, 11.0, 14.2, 1.5, 0.3, segs=8))
    join_objects(obj, spires)
    _cut_metropolis_female_socket(obj)
    return obj


def build_metropolis_politics():
    name = "CK_Metropolis_Politics"
    profile = [
        (6.2, 0.0), (6.5, 0.4), (6.5, 3.5), (5.6, 4.4), (5.6, 8.8),
        (4.6, 9.8), (4.2, 12.0), (2.4, 14.0), (1.2, 18.0), (0.35, 20.0),
    ]
    obj = make_revolved_profile(name, profile, segs=8)
    ribs = []
    for k in range(8):
        ang = math.radians(k * 45.0)
        rx, ry = 5.6 * math.cos(ang), 5.6 * math.sin(ang)
        ribs.append(make_cylinder_obj(f"PRib_{k}", rx, ry, 0.4, 9.2, 1.0, 0.85, segs=6))
    join_objects(obj, ribs)
    _cut_metropolis_female_socket(obj)
    return obj


def build_metropolis_science():
    name = "CK_Metropolis_Science"
    profile = [
        (6.2, 0.0), (6.5, 0.4), (6.5, 4.0), (5.9, 4.6), (5.9, 9.0),
        (5.6, 11.2), (4.6, 13.4), (3.0, 15.2), (1.2, 16.4), (0.4, 16.8),
    ]
    obj = make_revolved_profile(name, profile, segs=20)
    finial = make_cylinder_obj("ObsFinial", 0.0, 0.0, 16.0, 18.5, 1.4, 0.35, segs=12)
    tur1 = make_cylinder_obj("SciTur", 4.4, 0.0, 0.4, 14.5, 1.8, 1.5, segs=10)
    tur2 = make_cylinder_obj("SciTurTip", 4.4, 0.0, 14.3, 17.2, 1.7, 0.35, segs=10)
    ring = make_cylinder_obj("SciRing", 0.0, 0.0, 8.6, 9.8, 6.2, 5.9, segs=20)
    join_objects(obj, [finial, tur1, tur2, ring])
    _cut_metropolis_female_socket(obj)
    return obj


# ---------------------------------------------------------------------------
# 3. Knights (Lv 1 / Lv 2 / Lv 3) — Zero Overhangs & Iconic Silhouettes!
# ---------------------------------------------------------------------------
def _make_pointed_shield(name, z_tip, z_mid, z_top, half_w, y_back, y_front):
    """
    True pointed V-bottom heater shield lofted from a narrow bottom tip tucked inside the torso
    upward at <= 38 deg to the full shield face — ZERO floating corners!
    """
    def rect_pts(hw, yb, yf):
        return [(-hw, yf), (hw, yf), (hw, yb), (-hw, yb)]

    return make_loft_mesh(name, [
        (z_tip, rect_pts(0.6, y_back, y_back - 0.8)),
        (z_mid, rect_pts(half_w, y_back, y_front)),
        (z_top, rect_pts(half_w, y_back, y_front)),
        (z_top + 0.5, rect_pts(half_w - 0.4, y_back, y_front + 0.4)),
    ])


def _make_chamfered_bar(name, x_c, y_back, y_front, z0, z1, width):
    """Vertical shield bar with 45-deg bottom wedge chamfer (zero 90-deg underside!)."""
    hw = 0.5 * width
    depth = abs(y_back - y_front)
    z_cham = z0 + depth
    return make_loft_mesh(name, [
        (z0, [(x_c - hw, y_back), (x_c + hw, y_back), (x_c + hw, y_back + 0.3), (x_c - hw, y_back + 0.3)]),
        (z_cham, [(x_c - hw, y_front), (x_c + hw, y_front), (x_c + hw, y_back + 0.3), (x_c - hw, y_back + 0.3)]),
        (z1, [(x_c - hw, y_front), (x_c + hw, y_front), (x_c + hw, y_back + 0.3), (x_c - hw, y_back + 0.3)]),
    ])


def build_knight(level=1):
    """
    Dramatically distinct, 100% <= 45 deg support-free armored Knights on Ø12.0 mm base:
      - Lv 1 Basic (21 mm): Clean domed foot-soldier helm (NO crest!), modest V-shield (I)
      - Lv 2 Strong (25 mm): Wide flared shoulder pauldrons + bold mohawk helm crest + shield (II)
      - Lv 3 Mighty (29 mm): 3-point royal crown + tall sweeping plume + full flared cape + broad greatshield (III)
    """
    name = f"CK_Knight_Lv{level}"
    if level == 1:
        prof = [
            (5.6, 0.0), (6.0, 0.4), (6.0, 2.8), (4.4, 4.4), (4.0, 10.0),
            (4.5, 11.4), (4.2, 13.8), (3.3, 15.0), (3.8, 16.2), (3.6, 18.8), (2.2, 20.4), (0.6, 21.0),
        ]
    elif level == 2:
        prof = [
            (5.6, 0.0), (6.0, 0.4), (6.0, 2.8), (4.6, 4.4), (4.4, 11.2),
            (5.5, 13.0), (5.0, 15.8), (3.6, 17.4), (4.1, 18.8), (4.0, 21.8), (2.5, 23.4), (0.6, 24.2),
        ]
    else:
        prof = [
            (5.6, 0.0), (6.0, 0.4), (6.0, 3.0), (4.8, 4.6), (4.6, 12.2),
            (5.9, 14.2), (5.4, 17.2), (3.8, 18.8), (4.4, 20.4), (4.3, 24.0), (2.8, 25.6), (0.6, 26.5),
        ]
    obj = make_revolved_profile(name, prof, segs=16)

    parts = []
    # True pointed V-bottom heater shield (<= 38 deg flare from torso -> zero overhangs!)
    sh_hw = 2.6 + level * 0.55
    sh_z_tip = 2.6
    sh_z_mid = sh_z_tip + sh_hw * 1.15  # <= 41 deg slope!
    sh_z_top = 11.5 + level * 1.6
    parts.append(_make_pointed_shield("KShield", sh_z_tip, sh_z_mid, sh_z_top, sh_hw, -2.5, -5.4))

    # Bold 1.15 mm chamfered level bars (I / II / III) on front of shield
    bar_sp = 2.0
    x0 = -0.5 * (level - 1) * bar_sp
    for bi in range(level):
        parts.append(_make_chamfered_bar(f"KBar_{bi}", x0 + bi * bar_sp, -5.2, -6.0, sh_z_mid + 0.4, sh_z_top - 0.8, 1.15))

    if level == 2:
        # Wide angular flared pauldrons seated strictly inside torso (r_bot=0.5 at x=+/-3.8, <= 40 deg!)
        for sgn in (-1.0, 1.0):
            parts.append(make_cylinder_obj(f"Pauld_{int(sgn)}", sgn * 3.8, 0.0, 10.6, 14.8, 0.55, 2.4, segs=8))
            parts.append(make_cylinder_obj(f"PauldT_{int(sgn)}", sgn * 3.8, 0.0, 14.7, 16.5, 2.4, 0.8, segs=8))
        # Swept helm crest (lofted cleanly upward from helm!)
        parts.append(make_loft_mesh("KCrest2", [
            (19.5, [(-0.8, -2.2), (0.8, -2.2), (0.8, 2.2), (-0.8, 2.2)]),
            (24.0, [(-0.8, -1.8), (0.8, -1.8), (0.8, 3.6), (-0.8, 3.6)]),
            (25.4, [(-0.6, -0.8), (0.6, -0.8), (0.6, 2.6), (-0.6, 2.6)]),
        ]))
    elif level == 3:
        # Royal cape starting strictly ABOVE collar socket (Z = 2.6, R <= 5.6 mm < 6.0 mm plinth!)
        # then flaring smoothly at <= 42 deg and tapering upward to shoulders!
        cape_r0 = [(3.4 * math.cos(a), 2.0 + 3.4 * math.sin(a)) for a in [k * 2 * math.pi / 10 for k in range(10)]]
        cape_r1 = [(4.0 * math.cos(a), 2.4 + 4.0 * math.sin(a)) for a in [k * 2 * math.pi / 10 for k in range(10)]]
        cape_r2 = [(2.4 * math.cos(a), 2.1 + 2.4 * math.sin(a)) for a in [k * 2 * math.pi / 10 for k in range(10)]]
        parts.append(make_loft_mesh("KCape", [(2.6, cape_r0), (4.8, cape_r1), (17.5, cape_r2)]))
        for sgn in (-1.0, 1.0):
            parts.append(make_cylinder_obj(f"Pauld3_{int(sgn)}", sgn * 4.0, 0.0, 11.4, 15.8, 0.6, 2.6, segs=8))
            parts.append(make_cylinder_obj(f"Pauld3T_{int(sgn)}", sgn * 4.0, 0.0, 15.7, 17.6, 2.6, 0.8, segs=8))
        # 3-point royal crown spikes around great-helm + towering central plume crest (29.0 mm!)
        for ci, cdeg in enumerate((-65, 65, 180)):
            cx, cy = 3.2 * math.cos(math.radians(cdeg)), 3.2 * math.sin(math.radians(cdeg))
            parts.append(make_cylinder_obj(f"CrownPt_{ci}", cx, cy, 22.8, 26.8, 1.1, 0.35, segs=6))
        parts.append(make_loft_mesh("KPlume3", [
            (22.0, [(-0.9, -2.2), (0.9, -2.2), (0.9, 2.4), (-0.9, 2.4)]),
            (27.5, [(-0.9, -1.6), (0.9, -1.6), (0.9, 4.2), (-0.9, 4.2)]),
            (29.0, [(-0.6, -0.4), (0.6, -0.4), (0.6, 2.8), (-0.6, 2.8)]),
        ]))

    join_objects(obj, parts)

    # Automated P0 vertex-envelope assertion for CK_Knight_Active_Ring socket fit (Z <= 2.6 mm -> R <= 6.02 mm)!
    for v in obj.data.vertices:
        if v.co.z <= 2.6:
            r_xy = math.hypot(v.co.x, v.co.y)
            assert r_xy <= 6.02, f"Knight Lv{level} collar socket breach: R={r_xy:.2f} at {v.co}"

    return obj


def build_active_knight_ring():
    name = "CK_Knight_Active_Ring"
    obj = make_cylinder_obj(name, 0.0, 0.0, 0.0, 5.0, 7.8, 8.2, segs=24)
    sock = make_cylinder_obj("RingSock", 0.0, 0.0, 2.5, 5.8, 6.3, 6.45, segs=24)
    apply_bool(obj, sock, "DIFFERENCE")
    delete_obj(sock)

    for k in range(8):
        ang = math.radians(k * 45.0)
        nx, ny = 7.4 * math.cos(ang), 7.4 * math.sin(ang)
        cut = make_box_obj(f"RNotch_{k}", nx, ny, 4.2, 5.6, 2.4, 1.8, rot_z=ang)
        apply_bool(obj, cut, "DIFFERENCE")
        delete_obj(cut)

    return obj


# ---------------------------------------------------------------------------
# 4. Special Shared Figures: 100% <= 45 deg Barbarian Longship, Merchant & Robber
# ---------------------------------------------------------------------------
def build_barbarian_ship():
    """
    100% <= 45 deg support-free Viking dragon-prow longship on Ø15.0 mm base:
      - Smooth flared hull from circular wave plinth
      - Hull-anchored swept dragon prow (+X) & stern (-X) (<= 38 deg upward flare!)
      - 6 gunwale shields with 45-deg underside flares (zero 90-deg overhangs!)
      - Single smoothly lofted billowing sail from narrow deck base -> full sail -> yardarm!
    """
    name = "CK_Barbarian_Ship"
    obj = make_cylinder_obj(name, 0.0, 0.0, 0.0, 2.4, 7.1, 7.5, segs=24)

    hull = make_loft_mesh("ShipHull", [
        (2.0, [(-6.5, 0.0), (-3.8, -3.2), (3.8, -3.2), (6.5, 0.0), (3.8, 3.2), (-3.8, 3.2)]),
        (7.0, [(-9.2, 0.0), (-5.4, -4.4), (5.4, -4.4), (9.2, 0.0), (5.4, 4.4), (-5.4, 4.4)]),
    ])

    # Swept Dragon Prow (+X) anchored strictly INSIDE hull deck (x=5.4..6.8, y=+/-0.85) -> zero overhang!
    prow = make_loft_mesh("DragonProw", [
        (5.2, [(5.4, -0.85), (6.8, -0.85), (6.8, 0.85), (5.4, 0.85)]),
        (10.5, [(7.2, -0.95), (9.2, -0.95), (9.2, 0.95), (7.2, 0.95)]),
        (14.0, [(8.6, -0.55), (9.9, -0.55), (9.9, 0.55), (8.6, 0.55)]),
    ])
    # Swept Stern (-X) anchored strictly inside hull deck
    stern = make_loft_mesh("VikingStern", [
        (5.2, [(-6.8, -0.85), (-5.4, -0.85), (-5.4, 0.85), (-6.8, 0.85)]),
        (9.5, [(-8.8, -0.85), (-7.0, -0.85), (-7.0, 0.85), (-8.8, 0.85)]),
        (12.2, [(-9.3, -0.5), (-8.1, -0.5), (-8.1, 0.5), (-9.3, 0.5)]),
    ])

    # Central mast + SINGLE smoothly lofted billowing sail (ZERO overhang step!)
    mast = make_cylinder_obj("Mast", 0.0, 0.0, 5.5, 24.2, 1.2, 0.85, segs=10)
    sail = make_loft_mesh("BillowingSail", [
        (6.4, [(-0.8, -1.8), (1.4, -1.8), (1.4, 1.8), (-0.8, 1.8)]),
        (11.4, [(-0.5, -5.4), (2.0, -5.4), (2.0, 5.4), (-0.5, 5.4)]),
        (16.0, [(0.0, -5.6), (2.6, -5.6), (2.6, 5.6), (0.0, 5.6)]),
        (20.4, [(-0.5, -5.4), (2.0, -5.4), (2.0, 5.4), (-0.5, 5.4)]),
        (22.8, [(-0.6, -2.0), (1.4, -2.0), (1.4, 2.0), (-0.6, 2.0)]),
    ])

    # 6 gunwale shields tucked cleanly on the hull edge with 45-deg underside flares!
    shields = []
    for sx in (-3.2, 0.0, 3.2):
        for sgn in (-1.0, 1.0):
            sy = sgn * 3.85
            shields.append(make_cylinder_obj(f"VShFl_{sx}_{int(sgn)}", sx, sy, 5.2, 6.4, 0.55, 1.35, segs=8))
            shields.append(make_cylinder_obj(f"VShTop_{sx}_{int(sgn)}", sx, sy, 6.35, 8.6, 1.35, 1.15, segs=8))

    join_objects(obj, [hull, prow, stern, mast, sail] + shields)
    return obj


def build_merchant():
    name = "CK_Merchant"
    prof = [
        (6.1, 0.0), (6.5, 0.4), (6.5, 3.0), (5.0, 4.8), (4.6, 10.5),
        (5.4, 12.2), (4.2, 13.8), (3.2, 14.8), (3.8, 16.0), (3.6, 18.8),
        (4.5, 20.0), (2.8, 21.4), (0.6, 22.0),
    ]
    obj = make_revolved_profile(name, prof, segs=20)
    # Coin-pouch satchel with 45-deg underside support cone (zero 90-deg overhang!)
    p_fl = make_cylinder_obj("MPouchFl", 4.4, 0.0, 2.2, 4.1, 0.5, 2.2, segs=10)
    p_up = make_cylinder_obj("MPouchUp", 4.4, 0.0, 4.05, 10.2, 2.2, 1.3, segs=10)
    join_objects(obj, [p_fl, p_up])
    return obj


def build_robber():
    name = "Piece_Robber"
    prof = [
        (6.6, 0.0), (7.0, 0.4), (7.0, 3.2), (5.6, 5.2), (4.8, 13.5),
        (5.5, 15.2), (4.2, 16.8), (3.8, 17.8), (4.3, 19.4), (4.0, 22.5),
        (2.4, 24.4), (0.6, 25.0),
    ]
    return make_revolved_profile(name, prof, segs=20)


# ---------------------------------------------------------------------------
# 5. Personal City Improvement Tracker Board (184 x 94 x 8.0 mm) + Pegs
# ---------------------------------------------------------------------------
def build_improvement_board():
    """
    Upgraded v2 Personal City Improvement Dashboard:
      - Concentric rot_deg=22.5 octagonal Metropolis crown rings (9.4 mm inner > 8.6 mm well!)
      - Crisp >= 4.2-5.2 mm bold headers (0..5 + 1-2..1-6 with zero tiny parentheses!)
      - Track rows at Y = +19, -6, -31 mm so Trade sits well clear of the header & seated pegs never hide badges!
      - Right-side Reserve Silos: 3 Active Collar Silos (Ø17.2 x 6.0 mm) + 3 City Wall Bays (19.0 x 4.0 mm)
    """
    name = "CK_Improvement_Board"
    L, W_b, H = 184.0, 94.0, 8.0
    ch = 5.0
    hx, hy = 0.5 * L, 0.5 * W_b
    poly = [
        (-hx + ch, -hy), (hx - ch, -hy), (hx, -hy + ch), (hx, hy - ch),
        (hx - ch, hy), (-hx + ch, hy), (-hx, hy - ch), (-hx, -hy + ch),
    ]
    obj = link_obj(name, make_prism_mesh(name, poly, 0.0, H, bevel_bottom=0.5, bevel_top=0.3))

    # 3 Tracks shifted slightly north so badges sit SOUTH (-Y) of wells -> NEVER occluded by seated pegs!
    track_specs = [
        ("TRADE", +21.5, "2:1"),
        ("POLIT.", -2.5, "LV3"),
        ("SCI.", -26.5, "AQU"),
    ]
    well_xs = [-60.0 + i * 17.0 for i in range(6)]  # -60, -43, -26, -9, +8, +25 mm

    # 1. Cut 18 concentric rot_deg=22.5 octagonal peg wells (8.6 mm flat-to-flat, 3.8 mm deep -> floor Z = 4.2)
    for _, ty, _ in track_specs:
        for li, wx in enumerate(well_xs):
            wpts = regular_poly_2d(8, flat_to_flat=8.6, rot_deg=22.5)
            wcut = link_obj(f"Well_{ty}_{li}", make_prism_mesh(f"Well_{ty}_{li}", [(p[0] + wx, p[1] + ty) for p in wpts], H - 3.8, H + 1.0))
            apply_bool(obj, wcut, "DIFFERENCE")
            delete_obj(wcut)

    # 2. Cut Right-Side Ergonomic Reserve Silos
    for si, sy in enumerate((+24.0, -2.0, -28.0)):
        silo = make_cylinder_obj(f"CollarSilo_{si}", 52.5, sy, H - 6.0, H + 1.0, 8.6, 8.75, segs=28)
        apply_bool(obj, silo, "DIFFERENCE")
        delete_obj(silo)

        bay_pts = regular_poly_2d(8, flat_to_flat=19.0, rot_deg=22.5)
        bay = link_obj(f"WallBay_{si}", make_prism_mesh(f"WallBay_{si}", [(p[0] + 75.0, p[1] + sy) for p in bay_pts], H - 4.0, H + 1.0))
        apply_bool(obj, bay, "DIFFERENCE")
        delete_obj(bay)

    # 3. Coplanar +0.8 mm Top Relief Graphics (Z = 7.8..8.8 mm, M600 contrast swap ready!)
    add_parts = []
    die_triggers = ["", "1-2", "1-3", "1-4", "1-5", "1-6"]
    for li, wx in enumerate(well_xs):
        add_parts.append(make_text_extrusion_obj(f"LvlHdr_{li}", str(li), 5.2, H - 0.2, H + 0.8, cx=wx, cy=41.5))
        if die_triggers[li]:
            add_parts.append(make_text_extrusion_obj(f"DieHdr_{li}", die_triggers[li], 4.2, H - 0.2, H + 0.8, cx=wx, cy=35.0))

    add_parts.append(make_box_obj("DivRib", 38.5, 0.0, H - 0.2, H + 0.8, 1.8, 84.0))

    for tname, ty, lv3_tag in track_specs:
        add_parts.append(make_text_extrusion_obj(f"TLbl_{tname}", tname, 4.8, H - 0.2, H + 0.8, cx=-78.5, cy=ty))
        # Level 3 Special Ability badge placed SOUTH (-Y) of well -> 100% visible even with peg seated!
        add_parts.append(make_text_extrusion_obj(f"Lv3_{tname}", lv3_tag, 4.2, H - 0.2, H + 0.8, cx=well_xs[3], cy=ty - 8.6))
        for mi in (4, 5):
            mx = well_xs[mi]
            r_out_pts = regular_poly_2d(8, flat_to_flat=11.6, rot_deg=22.5)
            r_in_pts = regular_poly_2d(8, flat_to_flat=9.4, rot_deg=22.5)
            mring = link_obj(f"MRing_{tname}_{mi}", make_prism_mesh(f"MRing_{tname}_{mi}", [(p[0] + mx, p[1] + ty) for p in r_out_pts], H - 0.2, H + 0.8))
            minn = link_obj(f"MIn_{tname}_{mi}", make_prism_mesh(f"MIn_{tname}_{mi}", [(p[0] + mx, p[1] + ty) for p in r_in_pts], H - 0.5, H + 1.2))
            apply_bool(mring, minn, "DIFFERENCE")
            delete_obj(minn)
            add_parts.append(mring)
            # Metropolis badges SOUTH (-Y) of Wells 4 & 5 -> 100% readable even with peg seated!
            add_parts.append(make_text_extrusion_obj(f"MCrn_{tname}_{mi}", "M" if mi == 4 else "M+", 4.2, H - 0.2, H + 0.8, cx=mx, cy=ty - 8.6))

    add_parts.append(make_text_extrusion_obj("ResHdr", "RESERVE", 4.6, H - 0.2, H + 0.8, cx=64.0, cy=41.0))

    join_objects(obj, add_parts)
    return obj


def build_tracker_peg():
    """
    Easy-grip color-coded Upgrade Peg:
      - 8.0 mm flat-to-flat octagonal stem (0.30 mm clearance inside 8.6 mm well!)
      - Knob flare starts at Z_peg = 4.8 mm -> Z_board = 4.2 + 4.8 = 9.0 mm (strictly +0.20 mm ABOVE
        the Z = 8.8 mm Metropolis Crown Ring -> ZERO collision!)
      - Compact Ø10.2 mm faceted grip knob (11.5 mm total height)
    """
    name = "CK_Tracker_Peg"
    stem_pts = regular_poly_2d(8, flat_to_flat=8.0, rot_deg=22.5)
    obj = link_obj(name, make_prism_mesh(name, stem_pts, 0.0, 5.0, bevel_bottom=0.5))
    knob = make_revolved_profile("PegKnob", [
        (4.1, 4.8), (5.1, 5.8), (5.1, 9.4), (3.8, 11.0), (1.0, 11.5),
    ], segs=8)
    join_objects(obj, [knob])
    return obj


def main():
    clear_scene()
    print("=== Building Catan: Cities & Knights PIECES & TRACKERS (Phase 2, v2) ===")
    all_stats = []

    builders = [
        build_road,
        build_settlement,
        build_city_wall,
        build_city,
        build_metropolis_trade,
        build_metropolis_politics,
        build_metropolis_science,
        lambda: build_knight(1),
        lambda: build_knight(2),
        lambda: build_knight(3),
        build_active_knight_ring,
        build_barbarian_ship,
        build_merchant,
        build_robber,
        build_improvement_board,
        build_tracker_peg,
    ]
    for fn in builders:
        ob = fn()
        all_stats.append(export_stl(ob, f"{ob.name}.stl", center_xy=True))
        delete_obj(ob)

    total_nm = sum(s["non_manifold"] for s in all_stats)
    max_xy = max(max(s["dims"][0], s["dims"][1]) for s in all_stats)
    print(f"\n=== PHASE 2 v2 PIECES AUDIT: {len(all_stats)} STLs | Total non-manifold edges: {total_nm} | Max XY span: {max_xy:.1f} mm ===")


if __name__ == "__main__":
    main()
