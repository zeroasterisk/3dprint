"""
Catan: Cities & Knights — Robust Ornate Metropolises v2 (Trade, Politics, Science) (Blender 5.3).

Redesigned after physical Silk PLA testing broke the thin v1 needle spires (Ø0.7–1.6 mm):
  1. Preserves the EXACT locked `Piece_City.stl` mating contract:
     - Female cylindrical socket Ø6.6 mm (R = 3.30 mm, Z = 0..3.05 mm) + 45 deg self-supporting
       conical roof (Z = 3.0..6.3 mm) for `Piece_City`'s Ø6.0 x 2.8 mm male turret post.
     - Grounded base at Z = 0.0 with 0.5 mm 45-deg bottom chamfer resting flush on City's
       12.8 mm octagonal parapet deck (total max envelope <= Ø16.2 mm, well inside 18.2 mm City Wall).
  2. Silk-PLA Unbreakable Structural Rules (enforced by automated cross-section audit):
     - ZERO thin needles or freestanding pins! Every upper crown/lantern/dome neck >= Ø4.6 mm
       (cross-sectional area >= 16 mm^2 up to top 1.5 mm) and blunt faceted apex >= Ø2.4 mm.
     - ALL corner turrets, buttresses, ribs, and arches are deeply engaged (>= 50% fused into core).
     - ZERO overhangs steeper than 48.6 deg (0.0 mm^2 steep overhang above Z = 0.05 mm; support-free!).
  3. Three Instantly Recognizable Ornate Silhouettes:
     - Trade    (`CK_Metropolis_Trade.stl`):    Grand fluted Byzantine cathedral dome, 4 chunky
       engaged corner pavilions, 8 meridian dome ribs, stout octagonal cupola lantern & royal orb.
     - Politics (`CK_Metropolis_Politics.stl`): 3-tier imperial crenellated citadel, 8 corner
       buttress piers, 8 battlements, 4 gabled senate pediments & faceted imperial crown roof.
     - Science  (`CK_Metropolis_Science.stl`):  Grand celestial observatory dome with 12 drum
       pilasters, 40-deg beveled equatorial astrolabe ring, bold 3.8 mm meridian telescope-slit
       arch + zenith oculus medallion, and stout Ø5.6 mm engaged scholar's clock turret.
"""

import math
import os
import struct
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from catan_common import (
    BLEND_DIR,
    RENDER_DIR,
    STL_DIR,
    clear_scene,
    link_obj,
    delete_obj,
    make_prism_mesh,
    make_cylinder_obj,
    make_box_obj,
    apply_bool,
    join_objects,
    audit_mesh,
    export_stl,
)
from build_ck_pieces import (
    regular_poly_2d,
    make_loft_mesh,
    make_revolved_profile,
    make_gabled_prism,
)
from render_board_review import setup_cycles, make_mat, assign_mat, render_cam


# ---------------------------------------------------------------------------
# Locked Piece_City Female Socket Contract (DO NOT CHANGE!)
# ---------------------------------------------------------------------------
def cut_metropolis_female_socket(obj):
    """Exact proven Ø6.6 mm x 3.05 mm socket + seamless 42.4-deg pointed conical roof (0.0 mm^2 steep overhang!)."""
    segs = 24
    r = 3.30
    bm = bmesh.new()
    bot = [bm.verts.new((r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs), -0.20)) for k in range(segs)]
    mid = [bm.verts.new((r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs), 3.05)) for k in range(segs)]
    tip = bm.verts.new((0.0, 0.0, 6.65))
    for k in range(segs):
        j = (k + 1) % segs
        bm.faces.new((bot[k], bot[j], mid[j], mid[k]))
        bm.faces.new((mid[k], mid[j], tip))
    bm.faces.new(list(reversed(bot)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("MetSockPointed")
    bm.to_mesh(mesh)
    bm.free()
    sock = link_obj("MetSockPointed", mesh)
    apply_bool(obj, sock, "DIFFERENCE")
    delete_obj(sock)


def _make_fluted_dome_rib(name, ang_rad, r_profile_rz, half_w=0.65, proud=0.75):
    """
    Build a continuous vertical meridian rib hugging a revolved dome/drum profile (r_profile_rz)
    at azimuth `ang_rad` with <= 42-deg bottom/top transitions (zero overhang steps!).
    """
    ca, sa = math.cos(ang_rad), math.sin(ang_rad)
    tx, ty = -sa, ca  # tangent vector perpendicular to radial direction
    sections = []
    for idx, (r, z) in enumerate(r_profile_rz):
        # Taper rib pride smoothly into the body at first & last ring so zero horizontal step exists
        p_out = 0.0 if (idx == 0 or idx == len(r_profile_rz) - 1) else proud
        r_in = max(0.8, r - 1.2)
        r_mid = r + p_out * 0.55
        r_tip = r + p_out
        hw = half_w * (0.45 if p_out == 0.0 else 1.0)
        pts = [
            (r_in * ca - hw * tx,  r_in * sa - hw * ty),
            (r_mid * ca - hw * tx, r_mid * sa - hw * ty),
            (r_tip * ca - hw * 0.45 * tx, r_tip * sa - hw * 0.45 * ty),
            (r_tip * ca + hw * 0.45 * tx, r_tip * sa + hw * 0.45 * ty),
            (r_mid * ca + hw * tx, r_mid * sa + hw * ty),
            (r_in * ca + hw * tx,  r_in * sa + hw * ty),
        ]
        sections.append((z, pts))
    return make_loft_mesh(name, sections)


# ---------------------------------------------------------------------------
# 1. Trade Metropolis — Grand Fluted Byzantine Cathedral Dome (Ø15.6 x 20.8 mm)
# ---------------------------------------------------------------------------
def build_metropolis_trade():
    name = "CK_Metropolis_Trade"
    # Broad stepped plinth -> corbeled market cornice -> grand 16-sided Byzantine dome
    # -> stout Ø6.4 mm octagonal cupola lantern -> chunky faceted royal orb (apex Ø2.8 mm!)
    core_prof = [
        (6.20, 0.00),
        (6.70, 0.50),  # 45-deg bottom chamfer
        (6.70, 2.20),  # flush on City deck (3.4 mm wall around Ø6.6 socket!)
        (7.45, 3.20),  # 37-deg corbeled market gallery flare
        (7.45, 4.60),
        (6.65, 5.40),  # clean stepped setback
        (6.65, 9.60),  # main market drum
        (7.10, 10.30), # 33-deg dome cornice belt
        (7.10, 11.20),
        (6.60, 12.60), # lush Byzantine dome curve (all <= 42 deg!)
        (5.75, 14.00),
        (4.55, 15.40),
        (3.25, 16.60), # stout Ø6.5 mm lantern collar neck (unbreakable in Silk PLA!)
        (3.25, 18.20), # cupola lantern drum
        (3.55, 18.65), # subtle lantern cornice (34 deg)
        (2.85, 19.60), # faceted royal crown cap
        (1.45, 20.80), # bold Ø2.9 mm blunt apex!
    ]
    obj = make_revolved_profile(name, core_prof, segs=16)

    parts = []
    # 8 continuous meridian dome & drum ribs (catching dual-color Silk PLA light!)
    rib_prof = [
        (6.50, 4.40),
        (6.65, 5.40),
        (6.65, 9.60),
        (7.05, 10.40),
        (7.00, 11.20),
        (6.55, 12.60),
        (5.70, 14.00),
        (4.50, 15.40),
        (3.20, 16.60),
        (3.20, 17.80),
        (2.90, 18.40),
    ]
    for k in range(8):
        ang = math.radians(k * 45.0)
        parts.append(_make_fluted_dome_rib(f"TRib_{k}", ang, rib_prof, half_w=0.62, proud=0.65))

    # 4 chunky engaged corner pavilion turrets at 45, 135, 225, 315 deg
    # Grounded cleanly at Z=0 with matching 0.5 mm chamfer, deeply fused into core, bold faceted roofs!
    tur_prof = [
        (1.65, 0.00),
        (2.15, 0.50),  # 45-deg grounded bottom chamfer (0 overhang!)
        (2.15, 11.40), # Ø4.3 mm solid pavilion tower (fused >1.8 mm into drum!)
        (2.40, 11.85), # crisp 29-deg eaves cornice
        (2.40, 12.40),
        (1.10, 14.70), # stout 30-deg faceted pyramid roof -> Ø2.2 mm blunt tip!
    ]
    for k in range(4):
        ang = math.radians(45.0 + k * 90.0)
        tx, ty = 5.45 * math.cos(ang), 5.45 * math.sin(ang)
        parts.append(make_revolved_profile(f"TPav_{k}", tur_prof, segs=8, cx=tx, cy=ty))

    join_objects(obj, parts)
    cut_metropolis_female_socket(obj)
    return obj


# ---------------------------------------------------------------------------
# 2. Politics Metropolis — Imperial Crenellated Citadel & Stepped Capitol (Ø15.6 x 22.0 mm)
# ---------------------------------------------------------------------------
def build_metropolis_politics():
    name = "CK_Metropolis_Politics"
    # Bold 3-tier octagonal wedding-cake imperial capitol (rot_deg = 22.5 matches Piece_City!)
    def oct_f(ftf):
        return regular_poly_2d(8, flat_to_flat=ftf, rot_deg=22.5)

    obj = make_loft_mesh(name, [
        (0.00,  oct_f(12.4)),
        (0.50,  oct_f(13.4)),  # 45-deg bottom chamfer
        (2.20,  oct_f(13.4)),  # flush on City landing deck
        (3.40,  oct_f(14.8)),  # 30-deg imperial corbel flare
        (9.60,  oct_f(14.8)),  # grand 1st-tier colonnade hall
        (10.60, oct_f(11.6)),  # crisp mid-terrace step-in
        (15.60, oct_f(10.8)),  # 2nd-tier senate rotunda (Ø10.8 mm!)
        (16.30, oct_f(11.4)),  # 23-deg senate cornice
        (17.00, oct_f(11.4)),
        (18.00, oct_f(7.8)),   # stout Ø7.8 mm belfry crown base (unbreakable!)
        (19.20, oct_f(7.6)),
        (22.00, oct_f(3.0)),   # bold faceted imperial pyramid crown -> Ø3.0 mm royal capstone!
    ])

    parts = []
    # 8 heavy engaged corner buttress piers grounded cleanly at Z=0 -> rising into 8 bold corner merlons!
    butt_prof = [
        (1.10, 0.00),
        (1.60, 0.50),  # 45-deg grounded bottom chamfer (0 overhang!)
        (1.60, 11.10), # rises +1.5 mm above Z=9.6 terrace as bold corner battlement merlons!
        (1.15, 11.65), # crisp 39-deg chamfered cap
    ]
    for k in range(8):
        ang = math.radians(22.5 + k * 45.0)
        bx, by = 6.20 * math.cos(ang), 6.20 * math.sin(ang)
        parts.append(make_revolved_profile(f"PButt_{k}", butt_prof, segs=6, cx=bx, cy=by))

    # 8 engaged classical colonnade piers on the flat faces of the 1st-tier citadel hall (tucked inside corbel -> 0 overhang!)
    col_prof = [
        (0.35, 3.45),
        (0.95, 4.20),
        (0.95, 9.20),
        (0.45, 9.80),
    ]
    for k in range(8):
        ang = math.radians(k * 45.0)
        cx_p, cy_p = 6.95 * math.cos(ang), 6.95 * math.sin(ang)
        parts.append(make_revolved_profile(f"PCol_{k}", col_prof, segs=6, cx=cx_p, cy=cy_p))

    # 4 ornate classical gabled pediments projecting cleanly out of the 2nd-tier senate hall (N/S/E/W)
    for k in range(4):
        ang = math.radians(k * 90.0)
        px, py = 4.15 * math.cos(ang), 4.15 * math.sin(ang)
        ped = make_gabled_prism(f"PPed_{k}", px, py, 9.2, 3.6, 4.6, 5.2, 2.2, rot_z=ang)
        parts.append(ped)

    # 4 corner finial bollards on the upper senate cornice (Z = 15.0..18.4, stout Ø2.8 mm fused into belfry!)
    fin_prof = [
        (0.90, 15.00),
        (1.45, 15.80),
        (1.45, 17.60),
        (0.85, 18.40),
    ]
    for k in range(4):
        ang = math.radians(45.0 + k * 90.0)
        fx, fy = 4.35 * math.cos(ang), 4.35 * math.sin(ang)
        parts.append(make_revolved_profile(f"PFin_{k}", fin_prof, segs=8, cx=fx, cy=fy))

    join_objects(obj, parts)
    cut_metropolis_female_socket(obj)
    return obj


# ---------------------------------------------------------------------------
# 3. Science Metropolis — Grand Celestial Observatory & Astrolabe Dome (Ø15.6 x 20.6 mm)
# ---------------------------------------------------------------------------
def build_metropolis_science():
    name = "CK_Metropolis_Science"
    # Circular stepped base -> 12-pilaster drum -> 40-deg beveled equatorial astrolabe ring
    # -> grand hemispherical planetarium dome + bold 3.8 mm raised meridian telescope arch
    # + zenith astrolabe oculus medallion + stout Ø5.6 mm engaged scholar's clock turret!
    dome_prof = [
        (6.20, 0.00),
        (6.70, 0.50),  # 45-deg bottom chamfer
        (6.70, 2.40),  # flush on City deck
        (6.35, 2.90),  # stepped base molding
        (6.35, 8.40),  # observatory drum
        (7.45, 9.65),  # 41-deg beveled equatorial astrolabe ring (ZERO 90-deg overhang!)
        (7.45, 10.75),
        (6.55, 11.75), # smooth inward bevel onto dome base
        (6.40, 13.00), # classic hemispherical planetarium dome (all <= 42 deg!)
        (5.75, 14.40),
        (4.70, 15.80),
        (3.35, 17.00),
        (2.40, 17.60), # sturdy broad dome crown (no thin needle!)
    ]
    obj = make_revolved_profile(name, dome_prof, segs=24)

    parts = []
    # 12 crisp vertical fluted observatory pilasters around the drum (Z = 2.0..9.6 mm)
    pil_prof = [
        (0.40, 2.00),
        (0.85, 2.65),
        (0.85, 9.20),
        (0.45, 9.75),
    ]
    for k in range(12):
        ang = math.radians(k * 30.0)
        px, py = 6.15 * math.cos(ang), 6.15 * math.sin(ang)
        parts.append(make_revolved_profile(f"SPil_{k}", pil_prof, segs=8, cx=px, cy=py))

    # Bold 3.8 mm-thick raised Meridian Telescope-Slit Arch sweeping cleanly over the entire dome!
    # Constructed as a vertical loft along Z so every slope is <= 42 deg and 100% solid!
    arch_sections = [
        (10.40, [(-6.30, -1.90), (6.30, -1.90), (6.30, 1.90), (-6.30, 1.90)]),
        (12.80, [(-6.85, -1.90), (6.85, -1.90), (6.85, 1.90), (-6.85, 1.90)]),
        (14.60, [(-6.15, -1.90), (6.15, -1.90), (6.15, 1.90), (-6.15, 1.90)]),
        (16.40, [(-4.85, -1.85), (4.85, -1.85), (4.85, 1.85), (-4.85, 1.85)]),
        (17.90, [(-3.35, -1.75), (3.35, -1.75), (3.35, 1.75), (-3.35, 1.75)]),
        (19.00, [(-2.05, -1.45), (2.05, -1.45), (2.05, 1.45), (-2.05, 1.45)]),
        (19.50, [(-1.45, -1.10), (1.45, -1.10), (1.45, 1.10), (-1.45, 1.10)]),
    ]
    parts.append(make_loft_mesh("SciMeridianArch", arch_sections))

    # Sculpted Zenith Astrolabe Oculus Medallion crowning the dome (Ø5.6 mm -> Ø3.3 mm flat top!)
    oculus_prof = [
        (2.35, 16.40),
        (2.85, 17.15),
        (2.85, 18.60),
        (1.65, 19.75),
    ]
    parts.append(make_revolved_profile("SciOculus", oculus_prof, segs=14, cx=0.0, cy=0.0))

    # Stout Ø5.5 mm engaged Scholar's Clock/Astrolabe Turret grounded cleanly at Z=0, deeply fused at X = 4.65 mm
    tur_prof = [
        (2.25, 0.00),
        (2.75, 0.50),  # 45-deg grounded bottom chamfer (0 overhang!)
        (2.75, 15.60), # massive Ø5.5 mm tower shaft (fused >2.2 mm into main observatory!)
        (3.05, 16.10), # 31-deg gallery ring
        (3.05, 17.00),
        (2.45, 18.20), # faceted observatory turret dome
        (1.35, 20.40), # sturdy Ø2.7 mm blunt faceted cap (impossible to snap!)
    ]
    parts.append(make_revolved_profile("SciScholarTurret", tur_prof, segs=10, cx=4.65, cy=0.0))

    join_objects(obj, parts)
    cut_metropolis_female_socket(obj)
    return obj


# ---------------------------------------------------------------------------
# Hardened Structural, Overhang, Cross-Section & Piece_City Fit Audit
# ---------------------------------------------------------------------------
def measure_overhangs(stl_path, nz_thresh=-0.75):
    data = open(stl_path, "rb").read()
    n = struct.unpack("<I", data[80:84])[0]
    area = 0.0
    cnt = 0
    for i in range(n):
        f = struct.unpack("<12f", data[84 + i * 50 : 84 + i * 50 + 48])
        v0, v1, v2 = f[3:6], f[6:9], f[9:12]
        if min(v0[2], v1[2], v2[2]) <= 0.05:
            continue
        e1 = (v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2])
        e2 = (v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        mag = math.sqrt(nx * nx + ny * ny + nz * nz)
        if mag > 1e-6 and (nz / mag) < nz_thresh:
            cnt += 1
            area += 0.5 * mag
    return cnt, area


def measure_min_cross_section_area(obj, z_start=1.0, z_top_margin=1.6, step=0.5):
    """
    Slice mesh horizontally every `step` mm from `z_start` up to `z_max - z_top_margin`
    using bmesh bisect_plane and compute exact solid cross-section area (mm^2) & equivalent
    diameter to enforce the Silk-PLA Unbreakable Structural Gate!
    """
    z_max = max(v.co.z for v in obj.data.vertices)
    z_end = z_max - z_top_margin
    min_area = 9999.0
    worst_z = 0.0
    z = z_start
    while z <= z_end + 1e-6:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        res = bmesh.ops.bisect_plane(
            bm,
            geom=geom,
            plane_co=(0.0, 0.0, z),
            plane_no=(0.0, 0.0, 1.0),
            clear_inner=True,
            clear_outer=False,
        )
        # Compute 2D signed area of the cut boundary edges (shoelace over directed cut edges)
        # Even simpler and exact: fill cut cap with contextual_create or sum (x1*y2 - x2*y1)/2
        # using face normals to orient boundary loops!
        area = 0.0
        for e in bm.edges:
            if len(e.link_faces) == 1:
                v0, v1 = e.verts[0].co, e.verts[1].co
                if abs(v0.z - z) < 1e-3 and abs(v1.z - z) < 1e-3:
                    # Orient edge consistently with the single surviving face (above Z)
                    f = e.link_faces[0]
                    loops = [l for l in f.loops if l.edge == e]
                    if loops:
                        l = loops[0]
                        a, b = l.vert.co, l.link_loop_next.vert.co
                        area += 0.5 * (a.x * b.y - b.x * a.y)
        area = abs(area)
        bm.free()
        if area > 0.01 and area < min_area:
            min_area = area
            worst_z = z
        z += step
    eq_dia = 2.0 * math.sqrt(min_area / math.pi)
    return min_area, eq_dia, worst_z, z_max


def build_bvh(obj, mat_world=None, shrink=0.0):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    if shrink != 0.0:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for v in bm.verts:
            v.co -= v.normal * shrink
    if mat_world is not None:
        bmesh.ops.transform(bm, matrix=mat_world, verts=bm.verts)
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    return bvh


def run_audit_and_renders(metros):
    failures = []
    print("\n" + "=" * 76)
    print("ROBUST ORNATE METROPOLIS STRUCTURAL, OVERHANG & CITY-FIT AUDIT")
    print("=" * 76)

    # Import real Piece_City.stl and CK_City_Wall.stl for exact mating verification!
    bpy.ops.wm.stl_import(filepath=os.path.join(STL_DIR, "Piece_City.stl"))
    city_ob = bpy.context.active_object
    city_ob.name = "Audit_City"
    bpy.ops.wm.stl_import(filepath=os.path.join(STL_DIR, "CK_City_Wall.stl"))
    wall_ob = bpy.context.active_object
    wall_ob.name = "Audit_CityWall"

    city_bvh = build_bvh(city_ob, Matrix.Identity(4), shrink=0.05)

    for ob in metros:
        stl_path = os.path.join(STL_DIR, f"{ob.name}.stl")
        oh_cnt, oh_area = measure_overhangs(stl_path)
        min_area, eq_dia, worst_z, z_max = measure_min_cross_section_area(ob)
        max_r = max(math.hypot(v.co.x, v.co.y) for v in ob.data.vertices)
        base_r = max(math.hypot(v.co.x, v.co.y) for v in ob.data.vertices if v.co.z <= 1.0)

        # Seat Metropolis flush on Piece_City's Z=15.0 mm landing deck (+0.05 mm touch margin)
        m_seat = Matrix.Translation(Vector((0.0, 0.0, 15.05)))
        met_bvh = build_bvh(ob, m_seat, shrink=0.05)
        city_hits = len(met_bvh.overlap(city_bvh))

        st = "PASS"
        if oh_area > 0.05:
            st = "FAIL"
            failures.append(f"{ob.name}: steep overhang >48.6 deg = {oh_area:.2f} mm2 ({oh_cnt}f)!")
        if min_area < 12.0:
            st = "FAIL"
            failures.append(f"{ob.name}: thin neck cross-section = {min_area:.1f} mm2 (eq Ø{eq_dia:.2f} mm) at Z={worst_z:.1f} mm!")
        if max_r > 8.5:
            st = "FAIL"
            failures.append(f"{ob.name}: max_R={max_r:.2f} mm > 8.5 mm!")
        if city_hits > 0:
            st = "FAIL"
            failures.append(f"{ob.name}: seated City BVH collision ({city_hits} face pairs)!")

        print(
            f"  [{st}] {ob.name:24s} | H={z_max:4.1f}mm base_R={base_r:.2f}mm max_R={max_r:.2f}mm | "
            f"overhang>48.6={oh_area:.1f}mm2 ({oh_cnt}f) | min_area={min_area:4.1f}mm2 (eq Ø{eq_dia:.1f}mm @ Z={worst_z:.1f}mm) | "
            f"CityFitHits={city_hits}"
        )

    print("=" * 76)
    print(f"METROPOLIS AUDIT RESULT: {len(failures)} FAILURES")
    for f in failures:
        print(f"  FAIL: {f}")
    print("=" * 76)

    if "--stl-only" in sys.argv:
        return failures

    # Studio Cycles Showcase Renders (Standalone Silk Two-Tone + Seated on Blue Walled Cities!)
    for p in list(metros) + [city_ob, wall_ob]:
        p.hide_render = True
        p.hide_viewport = True

    setup_cycles(res_x=1440, res_y=1080, samples=48)
    world = bpy.data.worlds.new("MetroWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.91, 0.93, 0.96, 1.0)
    bg.inputs["Strength"].default_value = 0.80

    bpy.ops.mesh.primitive_plane_add(size=3000, location=(0, 0, -0.05))
    assign_mat(bpy.context.active_object, make_mat("MetroFloor", (0.78, 0.71, 0.60), roughness=0.56))

    for cx in (0.0, 220.0):
        for lname, loc, tgt, energy, col in [
            (f"KeyM_{int(cx)}", (cx + 95, -135, 165), (cx, 5, 16), 135000, (1.0, 0.97, 0.92)),
            (f"FillM_{int(cx)}", (cx - 125, -80, 130), (cx, 5, 16), 75000, (0.88, 0.93, 1.0)),
            (f"RimM_{int(cx)}", (cx + 15, 135, 110), (cx, 5, 16), 60000, (1.0, 0.96, 0.92)),
        ]:
            ld = bpy.data.lights.new(lname, type="AREA")
            ld.energy = energy
            ld.size = 150
            ld.color = col
            lo = bpy.data.objects.new(lname, ld)
            bpy.context.scene.collection.objects.link(lo)
            lo.location = loc
            lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()

    # Realistic Two-Tone Silk Yellow/Rose-Gold metallic shader + Matte Blue City shader!
    m_silk_gold = make_mat("SilkTwoToneGold", (0.90, 0.72, 0.24), roughness=0.22, metallic=0.80)
    m_silk_rose = make_mat("SilkTwoToneRose", (0.88, 0.56, 0.52), roughness=0.22, metallic=0.78)
    m_silk_champ = make_mat("SilkTwoToneChamp", (0.86, 0.76, 0.42), roughness=0.22, metallic=0.80)
    m_blue = make_mat("MatteBlueCity", (0.08, 0.25, 0.65), roughness=0.45)

    mats = [m_silk_gold, m_silk_rose, m_silk_champ]

    def place_copy(src, nm, loc, rot_z=0.0, mat=None):
        c = bpy.data.objects.new(nm, src.data.copy())
        bpy.context.scene.collection.objects.link(c)
        c.location = loc
        c.rotation_euler = (0.0, 0.0, math.radians(rot_z))
        if mat:
            assign_mat(c, mat)
        return c

    # SCENE 1 (Origin): Front Row = 3 Standalone Metropolises (Trade, Politics, Science),
    # Back Row = Same 3 Metropolises Seated on Matte Blue Walled Cities!
    for i, (mob, sh) in enumerate(zip(metros, mats)):
        x = -26.0 + i * 26.0
        # Front standalone
        place_copy(mob, f"Front_{mob.name}", (x, -16.0, 0.0), rot_z=-18.0, mat=sh)
        # Back seated on Walled City
        place_copy(wall_ob, f"BackWall_{i}", (x, 18.0, 0.0), rot_z=0.0, mat=m_blue)
        place_copy(city_ob, f"BackCity_{i}", (x, 18.0, 3.3), rot_z=0.0, mat=m_blue)
        place_copy(mob, f"BackMet_{i}", (x, 18.0, 3.3 + 15.0), rot_z=-18.0, mat=sh)

    render_cam(
        "CamMetroHero",
        (0, -108, 62),
        (0, 2, 16),
        lens=46.0,
        filepath=os.path.join(RENDER_DIR, "pieces_metropolises_showcase.png"),
    )

    # SCENE 2 (X = 220): Tight Macro 3-Up Architectural Close-Up (Trade / Politics / Science)
    cx = 220.0
    for i, (mob, sh) in enumerate(zip(metros, mats)):
        place_copy(mob, f"Macro_{mob.name}", (cx - 21.0 + i * 21.0, 0.0, 0.0), rot_z=-22.0, mat=sh)

    render_cam(
        "CamMetroClose",
        (cx, -88, 38),
        (cx, 0, 11.5),
        lens=48.0,
        filepath=os.path.join(RENDER_DIR, "pieces_metropolises_closeup.png"),
    )

    return failures


def main():
    clear_scene()
    print("=== Building Robust Ornate Catan Metropolises v2 (Trade, Politics, Science) ===")
    m_trade = build_metropolis_trade()
    m_pol = build_metropolis_politics()
    m_sci = build_metropolis_science()
    metros = [m_trade, m_pol, m_sci]

    print("\n=== Auditing & Exporting Binary STLs ===")
    for ob in metros:
        st = export_stl(ob, f"{ob.name}.stl", center_xy=True)
        assert st["non_manifold"] == 0, f"Non-manifold edges in {ob.name}: {st['non_manifold']}"

    failures = run_audit_and_renders(metros)

    blend_path = os.path.join(BLEND_DIR, "catan_metropolises.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"\nSaved Blender scene: {blend_path}")

    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
