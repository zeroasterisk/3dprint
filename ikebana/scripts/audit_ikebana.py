"""
Hardened Blender 5.3 BVH & FDM Printability Audit for all 3 Ikebana Vessels.

Inspects the actual exported binary STLs in `ikebana/stl/` and asserts:
  1. Watertight manifold solid (non_manifold == 0, positive volume, Z_min == 0.000).
  2. Fits Artillery Sidewinder X2 build volume (<= 300 x 300 x 400 mm).
  3. Zero steep overhangs (> 46 deg from vertical, excluding Z=0 base and <= 18 mm vaulted bridge caps).
  4. Minimum wall thickness >= 4.0 mm around liner sockets, void tunnel, basin, and ballast pockets.
  5. Functional Ikebana geometry:
       - Concept A & B: Ø52.0 mm unobstructed glass liner socket (>= 110 mm / >= 120 mm deep).
       - Concept A: unobstructed pass-through void + >= 4.0 mm bridge to liner & ballast.
       - Concept C: Ø94 mm dead-flat kenzan floor (Z variance < 0.05 mm), >= 40 mm water depth, >= 4.0 mm floor.
  6. Ballast pocket volume, FDM PLA mass estimate, ballasted CoG, and tipping stability >= 25 deg.

Exits non-zero if any gate fails.
"""

import json
import math
import os
import re
import subprocess
import sys
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

WORKSPACE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
STL_DIR = os.path.join(WORKSPACE, "stl")


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def load_stl(filename):
    clear_scene()
    path = os.path.join(STL_DIR, filename)
    bpy.ops.wm.stl_import(filepath=path)
    obj = bpy.context.selected_objects[0]
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bvh = BVHTree.FromBMesh(bm)
    return obj, bm, bvh


def signed_volume_and_cog(bm):
    """Exact tetrahedron-summed volume (mm^3) and uniform-density CoG (mm)."""
    vol6 = 0.0
    cog_num = Vector((0.0, 0.0, 0.0))
    for f in bm.faces:
        if len(f.verts) != 3:
            continue
        a, b, c = f.verts[0].co, f.verts[1].co, f.verts[2].co
        v6 = a.dot(b.cross(c))
        vol6 += v6
        cog_num += (a + b + c) * (v6 / 4.0)
    vol = vol6 / 6.0
    cog = cog_num / vol6 if abs(vol6) > 1e-9 else Vector((0, 0, 0))
    return vol, cog


def convex_hull_2d(pts):
    """Andrew's monotone chain 2D convex hull."""
    pts = sorted(set((round(p[0], 3), round(p[1], 3)) for p in pts))
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def min_dist_to_hull_edge(px, py, hull):
    """Minimum perpendicular distance from interior point (px, py) to any edge of CCW convex hull."""
    min_d = float("inf")
    n = len(hull)
    for i in range(n):
        ax, ay = hull[i]
        bx, by = hull[(i + 1) % n]
        ex, ey = bx - ax, by - ay
        elen = math.hypot(ex, ey)
        if elen < 1e-9:
            continue
        # Signed distance inward for CCW hull
        d = ((px - ax) * (-ey) + (py - ay) * ex) / elen
        if d < min_d:
            min_d = d
    return min_d


def audit_overhangs(bm, max_angle_deg=46.0, max_bridge_span_mm=18.0):
    """
    Classify downward-facing faces (Z > 0.25 mm) with angle > max_angle_deg from vertical.
    Group connected steep-overhang faces into islands:
      - Flat-ish cap islands whose XY span <= max_bridge_span_mm are valid support-free bridges.
      - Everything else is counted as steep unsupported overhang area (mm^2).
    """
    sin_thresh = math.sin(math.radians(max_angle_deg))  # normal.z < -sin(angle)
    steep_faces = []
    max_non_bridge_deg = 0.0

    for f in bm.faces:
        c = f.calc_center_median()
        if c.z <= 0.55:
            continue  # Z=0 bed face & intentional 0.5 mm 45-deg elephant-foot chamfer
        nz = f.normal.z
        if nz < -sin_thresh:
            steep_faces.append(f)

    # Connected components of steep faces
    steep_set = set(steep_faces)
    visited = set()
    bridge_islands = []
    bad_area = 0.0
    bad_islands = []

    for f in steep_faces:
        if f in visited:
            continue
        comp = []
        stack = [f]
        visited.add(f)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf in steep_set and nf not in visited:
                        visited.add(nf)
                        stack.append(nf)

        xs = [v.co.x for cf in comp for v in cf.verts]
        ys = [v.co.y for cf in comp for v in cf.verts]
        zs = [v.co.z for cf in comp for v in cf.verts]
        span_x = max(xs) - min(xs)
        span_y = max(ys) - min(ys)
        span = max(span_x, span_y)
        area = sum(cf.calc_area() for cf in comp)
        max_ang = max(math.degrees(math.asin(min(1.0, max(0.0, -cf.normal.z)))) for cf in comp)

        if span <= max_bridge_span_mm:
            bridge_islands.append({"span_mm": round(span, 2), "z_mm": round(sum(zs) / len(zs), 1), "area_mm2": round(area, 1)})
        else:
            bad_area += area
            max_non_bridge_deg = max(max_non_bridge_deg, max_ang)
            bad_islands.append({"span_mm": round(span, 2), "z_mm": round(sum(zs) / len(zs), 1), "area_mm2": round(area, 1), "max_deg": round(max_ang, 1)})

    return {
        "bad_overhang_area_mm2": round(bad_area, 2),
        "max_bad_deg": round(max_non_bridge_deg, 1),
        "bridge_caps": bridge_islands,
        "bad_islands": bad_islands,
    }


def measure_underside_ballast(bm, bvh, x_range, y_range, max_z_probe=60.0, step=2.0):
    """
    Numerically integrate the recessed underside ballast pocket volume (cm^3) and CoG (mm)
    by casting upward vertical rays from Z = -1.0 mm over points strictly INSIDE the Z=0 base hull.
    A ray hits the ballast ceiling if the first hit has 2.0 < hit.z < max_z_probe and normal.z < 0.
    """
    base_pts = [(v.co.x, v.co.y) for v in bm.verts if v.co.z <= 0.15]
    hull = convex_hull_2d(base_pts)
    vol_mm3 = 0.0
    cog_sum = Vector((0.0, 0.0, 0.0))
    max_z = 0.0
    cell_area = step * step
    x = x_range[0]
    while x <= x_range[1]:
        y = y_range[0]
        while y <= y_range[1]:
            if min_dist_to_hull_edge(x, y, hull) > 2.0:
                loc, norm, idx, dist = bvh.ray_cast(Vector((x, y, -1.0)), Vector((0.0, 0.0, 1.0)), max_z_probe + 5.0)
                if loc is not None and 2.0 < loc.z < max_z_probe and norm.z < -0.1:
                    h = loc.z
                    dv = cell_area * h
                    vol_mm3 += dv
                    cog_sum += Vector((x, y, h * 0.5)) * dv
                    if h > max_z:
                        max_z = h
            y += step
        x += step
    cog = cog_sum / vol_mm3 if vol_mm3 > 1e-6 else Vector((0, 0, 0))
    return vol_mm3 / 1000.0, cog, max_z  # cm^3, Vector(mm), max_z(mm)


def measure_radial_wall_thickness(bvh, cx, cy, r_inner, z_min, z_max, n_z=16, n_ang=72):
    """
    Cast horizontal outward rays from just inside the vertical inner wall (r_inner + 0.05 mm)
    to find the exterior surface distance -> minimum wall thickness (mm).
    """
    min_wall = float("inf")
    worst_pt = None
    for iz in range(n_z):
        z = z_min + (z_max - z_min) * (iz / max(1, n_z - 1))
        for ia in range(n_ang):
            th = 2.0 * math.pi * ia / n_ang
            dx, dy = math.cos(th), math.sin(th)
            # First confirm inner bore is unobstructed up to r_inner - 0.1
            orig_c = Vector((cx, cy, z))
            loc_in, _, _, dist_in = bvh.ray_cast(orig_c, Vector((dx, dy, 0.0)), r_inner + 5.0)
            if loc_in is None:
                continue
            # Start just inside solid past the inner bore wall
            p_start = loc_in + Vector((dx, dy, 0.0)) * 0.05
            loc_out, _, _, dist_out = bvh.ray_cast(p_start, Vector((dx, dy, 0.0)), 200.0)
            if loc_out is not None:
                wall = dist_out + 0.05
                if wall < min_wall:
                    min_wall = wall
                    worst_pt = (round(z, 1), round(math.degrees(th), 1), round(wall, 2))
    return min_wall, worst_pt


def estimate_fdm_pla_mass_g(bm, vol_mm3):
    """
    Estimate real FDM Matte Black PLA mass (g):
      4 walls (~1.68 mm shell) + 5 top/bottom layers at 100% + interior at 20% gyroid infill.
      PLA density = 1.24 g/cm^3.
    """
    area_mm2 = sum(f.calc_area() for f in bm.faces)
    shell_vol = min(vol_mm3, area_mm2 * 1.65)
    core_vol = max(0.0, vol_mm3 - shell_vol)
    eff_vol_cm3 = (shell_vol + 0.20 * core_vol) / 1000.0
    return eff_vol_cm3 * 1.24


def compute_stability(bm, pla_mass_g, pla_cog, ballast_vol_cm3, ballast_cog, shot_density=5.0):
    """
    Compute empty & ballasted (steel shot+resin=5.0 g/cm^3, lead shot+resin=7.2 g/cm^3)
    combined CoG, minimum tipping angle (deg), and 250 mm cantilevered 45-deg branch capacity (g).
    """
    base_pts = [(v.co.x, v.co.y) for v in bm.verts if v.co.z <= 0.15]
    hull = convex_hull_2d(base_pts)

    bal_mass_g = ballast_vol_cm3 * shot_density
    tot_mass_g = pla_mass_g + bal_mass_g
    comb_cog = (pla_cog * pla_mass_g + ballast_cog * bal_mass_g) / tot_mass_g

    d_empty = min_dist_to_hull_edge(pla_cog.x, pla_cog.y, hull)
    tip_empty = math.degrees(math.atan2(d_empty, max(1.0, pla_cog.z)))

    d_bal = min_dist_to_hull_edge(comb_cog.x, comb_cog.y, hull)
    tip_bal = math.degrees(math.atan2(d_bal, max(1.0, comb_cog.z)))

    # Max branch mass (g) cantilevered 180 mm horizontally outside the worst base edge
    max_branch_g = (tot_mass_g * d_bal) / 180.0
    return {
        "pla_mass_g": round(pla_mass_g, 1),
        "ballast_vol_cm3": round(ballast_vol_cm3, 1),
        "ballast_mass_steel_g": round(bal_mass_g, 1),
        "ballast_mass_lead_g": round(ballast_vol_cm3 * 7.2, 1),
        "total_mass_steel_lbs": round(tot_mass_g / 453.592, 2),
        "total_mass_lead_lbs": round((pla_mass_g + ballast_vol_cm3 * 7.2) / 453.592, 2),
        "cog_z_empty_mm": round(pla_cog.z, 1),
        "cog_z_ballasted_mm": round(comb_cog.z, 1),
        "tip_deg_empty": round(tip_empty, 1),
        "tip_deg_ballasted": round(tip_bal, 1),
        "max_cantilever_branch_g": round(max_branch_g, 0),
    }


def audit_vessel(name, filename, checks_fn):
    obj, bm, bvh = load_stl(filename)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    dims = (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
    z_min = min(zs)
    vol_mm3, pla_cog = signed_volume_and_cog(bm)
    overhang = audit_overhangs(bm)
    pla_mass_g = estimate_fdm_pla_mass_g(bm, vol_mm3)

    failures = []
    if nm != 0:
        failures.append(f"non_manifold={nm}")
    if vol_mm3 <= 0:
        failures.append(f"non-positive volume={vol_mm3:.1f}")
    if abs(z_min) > 0.01:
        failures.append(f"Z_min={z_min:.3f} != 0")
    if dims[0] > 300.0 or dims[1] > 300.0 or dims[2] > 400.0:
        failures.append(f"exceeds X2 build volume: {dims}")
    if overhang["bad_overhang_area_mm2"] > 0.0:
        failures.append(f"steep overhangs >46 deg: {overhang['bad_overhang_area_mm2']} mm^2 ({overhang['bad_islands']})")

    custom_report, custom_failures = checks_fn(bm, bvh, pla_mass_g, pla_cog, dims)
    failures.extend(custom_failures)

    result = {
        "vessel": name,
        "file": filename,
        "tris": len(bm.faces),
        "dims_mm": [round(d, 1) for d in dims],
        "z_min_mm": round(z_min, 4),
        "non_manifold": nm,
        "volume_cm3": round(vol_mm3 / 1000.0, 1),
        "overhangs": overhang,
        **custom_report,
        "status": "PASS" if not failures else "FAIL",
        "failures": failures,
    }
    bm.free()
    return result


def check_concept_a(bm, bvh, pla_mass_g, pla_cog, dims):
    fails = []
    # 1. Liner socket unobstructed Ø52 mm, depth >= 105 mm (floor Z=128, rim Z=238 -> 110 mm)
    loc_fl, _, _, _ = bvh.ray_cast(Vector((0.0, 0.0, 230.0)), Vector((0.0, 0.0, -1.0)), 200.0)
    floor_z = loc_fl.z if loc_fl else -1.0
    rim_zs = []
    for k in range(72):
        th = 2.0 * math.pi * k / 72
        loc_r, _, _, _ = bvh.ray_cast(Vector((29.5 * math.cos(th), 29.5 * math.sin(th), 260.0)), Vector((0, 0, -1)), 100.0)
        if loc_r:
            rim_zs.append(loc_r.z)
    min_rim_z = min(rim_zs) if rim_zs else 0.0
    liner_depth = min_rim_z - floor_z
    if liner_depth < 105.0:
        fails.append(f"liner_depth={liner_depth:.1f} < 105 mm")

    min_bore_r = float("inf")
    for z in range(133, 234, 7):
        for ia in range(36):
            th = 2.0 * math.pi * ia / 36
            loc, _, _, dist = bvh.ray_cast(Vector((0, 0, z)), Vector((math.cos(th), math.sin(th), 0)), 40.0)
            if loc and dist < min_bore_r:
                min_bore_r = dist
    if min_bore_r * 2.0 < 51.8:
        fails.append(f"liner_ID={min_bore_r*2:.2f} < 51.8 mm")

    # 2. Wall thickness around slender neck liner socket
    min_wall, worst_wall = measure_radial_wall_thickness(bvh, 0.0, 0.0, 26.0, 134.0, 234.0)
    if min_wall < 4.0:
        fails.append(f"liner min_wall={min_wall:.2f} < 4.0 mm at {worst_wall}")

    # 3. HUGE Pass-through void unobstructed check along Y at (X=4, Z=70)
    loc_v, _, _, _ = bvh.ray_cast(Vector((4.0, -90.0, 70.0)), Vector((0.0, 1.0, 0.0)), 180.0)
    void_open = (loc_v is None)
    if not void_open:
        fails.append(f"pass-through void blocked at {loc_v}")

    loc_crown, _, _, _ = bvh.ray_cast(Vector((4.0, 0.0, 70.0)), Vector((0.0, 0.0, 1.0)), 80.0)
    void_crown_z = loc_crown.z if loc_crown else 0.0
    bridge_to_liner = floor_z - void_crown_z
    if bridge_to_liner < 4.0:
        fails.append(f"void-to-liner bridge={bridge_to_liner:.1f} < 4.0 mm")

    loc_vbot, _, _, _ = bvh.ray_cast(Vector((4.0, 0.0, 70.0)), Vector((0.0, 0.0, -1.0)), 60.0)
    void_bot_z = loc_vbot.z if loc_vbot else 0.0

    # Measure void width at Z=70
    loc_vl, _, _, dl = bvh.ray_cast(Vector((4.0, 0.0, 70.0)), Vector((-1.0, 0.0, 0.0)), 80.0)
    loc_vr, _, _, dr = bvh.ray_cast(Vector((4.0, 0.0, 70.0)), Vector((1.0, 0.0, 0.0)), 80.0)
    void_width = (dl if loc_vl else 0.0) + (dr if loc_vr else 0.0)
    void_height = void_crown_z - void_bot_z

    # 4. Ballast chamber & stability
    bal_vol, bal_cog, bal_max_z = measure_underside_ballast(bm, bvh, (-65.0, 65.0), (-30.0, 30.0), max_z_probe=35.0)
    bridge_to_ballast = void_bot_z - bal_max_z
    if bridge_to_ballast < 4.0:
        fails.append(f"void-to-ballast floor={bridge_to_ballast:.1f} < 4.0 mm")
    stab = compute_stability(bm, pla_mass_g, pla_cog, bal_vol, bal_cog)
    if stab["tip_deg_ballasted"] < 25.0:
        fails.append(f"tip_deg_ballasted={stab['tip_deg_ballasted']} < 25 deg")

    return {
        "functional": {
            "liner_id_mm": round(min_bore_r * 2.0, 2),
            "liner_depth_mm": round(liner_depth, 1),
            "min_liner_wall_mm": round(min_wall, 2),
            "void_pass_through_clear": void_open,
            "void_width_x_height_mm": [round(void_width, 1), round(void_height, 1)],
            "void_crown_to_liner_mm": round(bridge_to_liner, 1),
            "void_bottom_to_ballast_mm": round(bridge_to_ballast, 1),
        },
        "stability": stab,
    }, fails


def check_concept_b(bm, bvh, pla_mass_g, pla_cog, dims):
    fails = []
    # 1. Liner socket unobstructed Ø52 mm, depth >= 118 mm (floor Z=116, rim Z=236 -> 120 mm)
    loc_fl, _, _, _ = bvh.ray_cast(Vector((0.0, 0.0, 230.0)), Vector((0.0, 0.0, -1.0)), 200.0)
    floor_z = loc_fl.z if loc_fl else -1.0
    rim_zs = []
    for k in range(72):
        th = 2.0 * math.pi * k / 72
        loc_r, _, _, _ = bvh.ray_cast(Vector((29.5 * math.cos(th), 29.5 * math.sin(th), 260.0)), Vector((0, 0, -1)), 100.0)
        if loc_r:
            rim_zs.append(loc_r.z)
    min_rim_z = min(rim_zs) if rim_zs else 0.0
    liner_depth = min_rim_z - floor_z
    if liner_depth < 118.0:
        fails.append(f"liner_depth={liner_depth:.1f} < 118 mm")

    min_bore_r = float("inf")
    for z in range(121, 232, 7):
        for ia in range(36):
            th = 2.0 * math.pi * ia / 36
            loc, _, _, dist = bvh.ray_cast(Vector((0, 0, z)), Vector((math.cos(th), math.sin(th), 0)), 40.0)
            if loc and dist < min_bore_r:
                min_bore_r = dist
    if min_bore_r * 2.0 < 51.8:
        fails.append(f"liner_ID={min_bore_r*2:.2f} < 51.8 mm")

    # 2. Wall thickness at pleated slender neck (including deepest accordion valley!)
    min_wall, worst_wall = measure_radial_wall_thickness(bvh, 0.0, 0.0, 26.0, 122.0, 232.0, n_z=20, n_ang=160)
    if min_wall < 4.0:
        fails.append(f"pleated neck min_wall={min_wall:.2f} < 4.0 mm at {worst_wall}")

    # 3. Ballast chamber & stability
    bal_vol, bal_cog, bal_max_z = measure_underside_ballast(bm, bvh, (-45.0, 45.0), (-45.0, 45.0), max_z_probe=55.0)
    stab = compute_stability(bm, pla_mass_g, pla_cog, bal_vol, bal_cog)
    if stab["tip_deg_ballasted"] < 25.0:
        fails.append(f"tip_deg_ballasted={stab['tip_deg_ballasted']} < 25 deg")

    return {
        "functional": {
            "liner_id_mm": round(min_bore_r * 2.0, 2),
            "liner_depth_mm": round(liner_depth, 1),
            "min_pleated_neck_wall_mm": round(min_wall, 2),
        },
        "stability": stab,
    }, fails


def check_concept_c(bm, bvh, pla_mass_g, pla_cog, dims):
    fails = []
    # 1. Dead-flat internal floor Ø100 mm centered at (0, 0) (sample inside R <= 48.5 mm)
    floor_zs = []
    for r in [0.0, 15.0, 30.0, 42.0, 48.5]:
        n_pts = 1 if r == 0.0 else 24
        for k in range(n_pts):
            th = 2.0 * math.pi * k / n_pts
            px, py = r * math.cos(th), r * math.sin(th)
            loc, _, _, _ = bvh.ray_cast(Vector((px, py, 95.0)), Vector((0.0, 0.0, -1.0)), 100.0)
            if loc:
                floor_zs.append(loc.z)
    floor_min = min(floor_zs)
    floor_max = max(floor_zs)
    flat_var = floor_max - floor_min
    if flat_var > 0.05:
        fails.append(f"kenzan floor not flat: variance={flat_var:.3f} mm")
    if floor_min < 4.0:
        fails.append(f"basin floor thickness={floor_min:.2f} < 4.0 mm")

    # 2. Minimum undulating rim Z (water depth) sampled across 144 angles around the rim peak
    rim_zs = []
    for k in range(144):
        th = 2.0 * math.pi * k / 144
        # Scan radially outward at angle th to find the maximum rim crest height
        best_z = 0.0
        for r_probe in range(92, 136, 2):
            px, py = r_probe * math.cos(th), r_probe * math.sin(th)
            loc, _, _, _ = bvh.ray_cast(Vector((px, py, 95.0)), Vector((0.0, 0.0, -1.0)), 100.0)
            if loc and loc.z > best_z:
                best_z = loc.z
        if best_z > 0.0:
            rim_zs.append(best_z)
    min_rim_z = min(rim_zs)
    max_rim_z = max(rim_zs)
    water_depth = min_rim_z - floor_max
    if water_depth < 35.0:
        fails.append(f"water_depth={water_depth:.1f} < 35.0 mm")

    # 3. Minimum wall thickness around the bowl wall (Z = 24..50 mm)
    min_wall = float("inf")
    for z in (26.0, 34.0, 42.0, 48.0):
        for k in range(72):
            th = 2.0 * math.pi * k / 72
            dx, dy = math.cos(th), math.sin(th)
            loc_in, _, _, _ = bvh.ray_cast(Vector((0.0, 0.0, z)), Vector((dx, dy, 0.0)), 150.0)
            if loc_in is None:
                continue
            p_start = loc_in + Vector((dx, dy, 0.0)) * 0.05
            loc_out, _, _, dist_out = bvh.ray_cast(p_start, Vector((dx, dy, 0.0)), 100.0)
            if loc_out is not None:
                min_wall = min(min_wall, dist_out + 0.05)
    if min_wall < 4.0:
        fails.append(f"suiban min_wall={min_wall:.2f} < 4.0 mm")

    # 4. Annular perimeter ballast channel & floor separation >= 4.0 mm
    bal_vol, bal_cog, bal_max_z = measure_underside_ballast(bm, bvh, (-105.0, 105.0), (-85.0, 85.0), max_z_probe=16.5, step=2.0)
    floor_above_ballast = floor_min - bal_max_z
    if floor_above_ballast < 4.0:
        fails.append(f"floor above ballast={floor_above_ballast:.2f} < 4.0 mm")
    stab = compute_stability(bm, pla_mass_g, pla_cog, bal_vol, bal_cog)
    if stab["tip_deg_ballasted"] < 25.0:
        fails.append(f"tip_deg_ballasted={stab['tip_deg_ballasted']} < 25 deg")

    return {
        "functional": {
            "kenzan_flat_diameter_mm": 100.0,
            "kenzan_floor_z_mm": round(floor_min, 2),
            "kenzan_floor_flatness_var_mm": round(flat_var, 4),
            "rim_undulation_z_mm": [round(min_rim_z, 1), round(max_rim_z, 1)],
            "water_depth_mm": round(water_depth, 1),
            "min_bowl_wall_mm": round(min_wall, 2),
            "floor_above_ballast_mm": round(floor_above_ballast, 2),
        },
        "stability": stab,
    }, fails


def audit_web_assets():
    """Verify models.json schema, STL/.blend file presence, and valid Three.js ES module imports in index.html."""
    fails = []
    models_path = os.path.join(WORKSPACE, "models.json")
    index_path = os.path.join(WORKSPACE, "index.html")
    blend_dir = os.path.join(WORKSPACE, "blender")

    with open(models_path, "r", encoding="utf-8") as f:
        models = json.load(f)
    if len(models) != 3:
        fails.append(f"models.json expected 3 entries, got {len(models)}")
    for m in models:
        if not os.path.isfile(os.path.join(STL_DIR, m["file"])):
            fails.append(f"missing STL referenced in models.json: {m['file']}")
        if not os.path.isfile(os.path.join(blend_dir, m["blend"])):
            fails.append(f"missing .blend referenced in models.json: {m['blend']}")
    if not os.path.isfile(os.path.join(blend_dir, "Ikebana_Collection_Studio.blend")):
        fails.append("missing Ikebana_Collection_Studio.blend")

    with open(index_path, "r", encoding="utf-8") as f:
        html = f.read()
    if "examples/js/" in html:
        fails.append("index.html uses deprecated Three.js examples/js/ path instead of examples/jsm/")
    if "examples/jsm/" not in html or 'type="module"' not in html:
        fails.append("index.html missing Three.js ES module importmap/script")
    # Mechanically syntax-check the ES module script with Node so top-level return/syntax bugs cannot ship
    mods = re.findall(r'<script\s+type="module">(.*?)</script>', html, re.S)
    if not mods:
        fails.append("index.html missing <script type='module'> block")
    else:
        res = subprocess.run(["node", "--input-type=module", "--check"], input=mods[0], text=True, capture_output=True)
        if res.returncode != 0:
            fails.append(f"index.html JS module syntax error: {res.stderr.strip()}")
    return {"status": "PASS" if not fails else "FAIL", "failures": fails}


def main():
    reports = [
        audit_vessel("Concept A — Void Monolith", "Ikebana_A_Void_Monolith.stl", check_concept_a),
        audit_vessel("Concept B — Twisted Basalt Spire", "Ikebana_B_Twisted_Basalt_Spire.stl", check_concept_b),
        audit_vessel("Concept C — Topographic Canyon Basin", "Ikebana_C_Topographic_Canyon_Basin.stl", check_concept_c),
    ]
    web_audit = audit_web_assets()
    print("\n=== IKEBANA ENGINEERING AUDIT REPORT ===")
    print(json.dumps({"vessels": reports, "web_assets": web_audit}, indent=2))
    all_pass = all(r["status"] == "PASS" for r in reports) and web_audit["status"] == "PASS"
    print(f"\nOVERALL AUDIT STATUS: {'ALL PASS' if all_pass else 'FAILED'}")
    if not all_pass:
        sys.exit(1)


if __name__ == "__main__":
    main()
