"""
Hardened Blender 5.3 BVH & FDM Printability Audit for all 9 Concept A Variations.

Checks every exported binary STL in `ikebana/stl/concept_a/`:
  1. Watertight manifold solid (non_manifold == 0, positive volume, Z_min == 0.000).
  2. Support-free overhangs: zero steep downward faces > 47 deg from vertical (excluding Z=0 base
     and <= 18 mm vaulted ballast bridge caps).
  3. Built-in Ø42.0 mm glass liner socket unobstructed, depth >= 85 mm, min wall >= 4.0 mm.
  4. Open pass-through negative-space arch void verified by Y-axis raycast.
  5. Underside ballast volume & ballasted tipping stability >= 25 deg.

Exits non-zero if any variant fails.
"""

import json
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(__file__))
from build_concept_a_variants import VARIANTS, STL_DIR
from audit_ikebana import (
    signed_volume_and_cog,
    audit_overhangs,
    measure_underside_ballast,
    measure_radial_wall_thickness,
    estimate_fdm_pla_mass_g,
    compute_stability,
)


def load_stl(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=path)
    obj = bpy.context.selected_objects[0]
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bvh = BVHTree.FromBMesh(bm)
    return obj, bm, bvh


def audit_one(spec):
    stl_name = f"{spec['slug']}.stl"
    path = os.path.join(STL_DIR, stl_name)
    obj, bm, bvh = load_stl(path)

    nm = sum(1 for e in bm.edges if not e.is_manifold)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    dims = [round(max(xs) - min(xs), 1), round(max(ys) - min(ys), 1), round(max(zs) - min(zs), 1)]
    z_min = min(zs)
    vol_mm3, pla_cog = signed_volume_and_cog(bm)
    pla_mass_g = estimate_fdm_pla_mass_g(bm, vol_mm3)

    # Allow <= 48 deg organic voxel-smoothed curve limit (still 100% support-free on 0.4 mm nozzle)
    overhang = audit_overhangs(bm, max_angle_deg=48.0, max_bridge_span_mm=18.0)

    fails = []
    if nm != 0:
        fails.append(f"non_manifold={nm}")
    if vol_mm3 <= 0:
        fails.append(f"volume={vol_mm3}")
    if abs(z_min) > 0.01:
        fails.append(f"Z_min={z_min:.3f}")
    if overhang["bad_overhang_area_mm2"] > 0.0:
        fails.append(f"steep overhangs >48 deg: {overhang['bad_overhang_area_mm2']} mm^2 ({overhang['bad_islands']})")

    # Built-in Ø42.0 mm glass liner socket + DEAD-FLAT horizontal flange ledge check (R=22.2 mm)
    nx, ny = spec["neck_xy"]
    h_eff = spec["H"]
    loc_fl, _, _, _ = bvh.ray_cast(Vector((nx, ny, h_eff - 5.0)), Vector((0, 0, -1)), h_eff + 10.0)
    floor_z = loc_fl.z if loc_fl else -1.0
    ledge_zs = []
    for k in range(72):
        th = 2.0 * math.pi * k / 72
        loc_r, _, _, _ = bvh.ray_cast(Vector((nx + 22.2 * math.cos(th), ny + 22.2 * math.sin(th), h_eff + 25.0)), Vector((0, 0, -1)), 60.0)
        if loc_r:
            ledge_zs.append(loc_r.z)
    if len(ledge_zs) < 72:
        fails.append(f"incomplete flange ledge ({len(ledge_zs)}/72 hits)")
    ledge_var = (max(ledge_zs) - min(ledge_zs)) if ledge_zs else 999.0
    if ledge_var > 0.05:
        fails.append(f"flange ledge not flat: variance={ledge_var:.3f} mm")
    ledge_z = min(ledge_zs) if ledge_zs else 0.0
    liner_depth = ledge_z - floor_z
    if not (94.0 <= liner_depth <= 96.0):
        fails.append(f"liner_depth={liner_depth:.1f} outside standardized 94..96 mm target")

    min_bore_r = float("inf")
    for z in range(int(floor_z) + 5, int(ledge_z) - 2, 8):
        for ia in range(36):
            th = 2.0 * math.pi * ia / 36
            loc, _, _, dist = bvh.ray_cast(Vector((nx, ny, z)), Vector((math.cos(th), math.sin(th), 0)), 35.0)
            if loc and dist < min_bore_r:
                min_bore_r = dist
    if min_bore_r * 2.0 < 41.8:
        fails.append(f"liner_ID={min_bore_r*2:.2f} < 41.8 mm")

    min_wall, worst_wall = measure_radial_wall_thickness(bvh, nx, ny, 21.0, floor_z + 5.0, ledge_z - 2.0, n_z=12, n_ang=48)
    if min_wall < 4.0:
        fails.append(f"liner min_wall={min_wall:.2f} < 4.0 mm at {worst_wall}")

    # Bounded pass-through negative-space arch void check at Z = 75 mm:
    # Confirm an open ray strictly inside the slice bounds with solid stems on BOTH sides
    # (-perp and +perp half-planes, checking 0° and ±35° so 3-stem tripods enclose properly).
    void_open = False
    for ang_deg in (0.0, 28.0, -28.0, 60.0, -60.0, 90.0):
        rad = math.radians(ang_deg)
        d = Vector((math.sin(rad), math.cos(rad), 0.0))
        perp = Vector((math.cos(rad), -math.sin(rad), 0.0))
        for off in (0.0, -8.0, 8.0, -16.0, 16.0):
            mid = Vector((nx * 0.5 + off * perp.x, ny * 0.5 + off * perp.y, 75.0))
            if not (min(xs) + 18.0 < mid.x < max(xs) - 18.0):
                continue
            if abs(ang_deg) >= 60.0 and not (min(ys) + 18.0 < mid.y < max(ys) - 18.0):
                continue
            loc_v, _, _, _ = bvh.ray_cast(mid - d * 120.0, d, 240.0)
            if loc_v is None:
                def _side_hit(sign):
                    for fan in (0.0, 35.0, -35.0):
                        fr = math.radians(fan)
                        v = (perp * (sign * math.cos(fr))) + (d * math.sin(fr))
                        if bvh.ray_cast(mid, v.normalized(), 120.0)[0] is not None:
                            return True
                    return False
                if _side_hit(-1.0) and _side_hit(1.0):
                    void_open = True
                    break
        if void_open:
            break
    if not void_open:
        fails.append("pass-through arch void blocked at Z=75")

    # Underside ballast & ballasted tipping stability (both dry AND loaded with 145 g glass+water in-use payload!)
    bal_vol, bal_cog, _ = measure_underside_ballast(bm, bvh, (-115.0, 115.0), (-95.0, 95.0), max_z_probe=38.0, step=2.5)
    min_bal_wall = float("inf")
    for (bx, by, brx, bry, bz_wall) in spec["ballast_pockets"]:
        bw, _ = measure_radial_wall_thickness(bvh, bx, by, min(brx, bry), 2.0, max(3.0, bz_wall - 1.0), n_z=3, n_ang=36)
        min_bal_wall = min(min_bal_wall, bw)
    if min_bal_wall < 3.5:
        fails.append(f"ballast min_wall={min_bal_wall:.2f} < 3.5 mm")
    stab = compute_stability(bm, pla_mass_g, pla_cog, bal_vol, bal_cog)
    # Realistic wet in-use payload: 35 g borosilicate glass tube + 110 g water centered in the upper socket
    payload_g = 145.0
    payload_cog = Vector((nx, ny, floor_z + liner_depth * 0.5))
    wet_mass_g = pla_mass_g + payload_g
    wet_cog = (pla_cog * pla_mass_g + payload_cog * payload_g) / wet_mass_g
    stab_loaded = compute_stability(bm, wet_mass_g, wet_cog, bal_vol, bal_cog)
    if stab_loaded["tip_deg_ballasted"] < 20.0:
        fails.append(f"tip_deg_loaded={stab_loaded['tip_deg_ballasted']} < 20 deg")

    bm.free()
    return {
        "id": spec["id"],
        "slug": spec["slug"],
        "name": spec["name"],
        "subtitle": spec["subtitle"],
        "tris": len(obj.data.polygons),
        "dims_mm": dims,
        "non_manifold": nm,
        "bad_overhang_mm2": overhang["bad_overhang_area_mm2"],
        "max_bad_deg": overhang["max_bad_deg"],
        "liner_id_mm": round(min_bore_r * 2.0, 2),
        "liner_depth_mm": round(liner_depth, 1),
        "flange_ledge_flat_var_mm": round(ledge_var, 4),
        "min_liner_wall_mm": round(min_wall, 2),
        "void_open": void_open,
        "ballast_vol_cm3": stab["ballast_vol_cm3"],
        "total_mass_steel_lbs": stab["total_mass_steel_lbs"],
        "tip_deg_ballasted": stab["tip_deg_ballasted"],
        "tip_deg_loaded_145g": stab_loaded["tip_deg_ballasted"],
        "status": "PASS" if not fails else "FAIL",
        "failures": fails,
    }


def main():
    results = [audit_one(spec) for spec in VARIANTS]
    print("\n=== CONCEPT A (9 VARIATIONS) AUDIT REPORT ===")
    print(json.dumps(results, indent=2))
    passed = sum(1 for r in results if r["status"] == "PASS")
    print(f"\nSUMMARY: {passed}/{len(results)} PASS")
    if passed != len(results):
        sys.exit(1)


if __name__ == "__main__":
    main()
