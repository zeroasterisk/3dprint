#!/usr/bin/env python3
"""Build three remastered Catan Fields (Wheat) Tile options on the exact calibrated Hex blank:

  1. Hex_Fields_Opt_Windmill.stl      — Octagonal stone/timber windmill tower with fused 45-deg
                                        X-sails + clustered hourglass wheat sheaves + deep
                                        patchwork plowed furrows.
  2. Hex_Fields_Opt_Patchwork.stl     — Pure aerial patchwork farmland (zero buildings so player
                                        Settlements/Cities pop): 5 contrasting-angle deep furrow
                                        plots, raised dirt lanes, stacked rolled hay bale pyramids,
                                        and bundled wheat sheaves.
  3. Hex_Fields_Opt_BarnFarmstead.stl — Bold gabled granary barn (embossed X-brace door) +
                                        domed banded grain silo + rolled hay bales + wheat sheaves
                                        + deep angled wheat plots.

Leaves original `Hex_Fields.stl` untouched for side-by-side comparison on the GitHub Pages viewer.

Run with:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python catan/scripts/build_fields_options.py
"""
import math
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, Matrix

SCRIPT_DIR = Path(__file__).resolve().parent
CATAN_DIR = SCRIPT_DIR.parent
STL_DIR = CATAN_DIR / "stl"
RENDER_OUT = CATAN_DIR / "renders" / "fields_options_comparison.png"

sys.path.insert(0, str(SCRIPT_DIR))
import build_board_core as core

Z_DECK = core.Z_DECK


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.001


def make_box(name, cx, cy, z0, z1, sx, sy, rot_z=0.0, taper=1.0):
    bm = bmesh.new()
    hx, hy = sx / 2.0, sy / 2.0
    tx, ty = hx * taper, hy * taper
    b = [
        bm.verts.new((-hx, -hy, z0)),
        bm.verts.new((hx, -hy, z0)),
        bm.verts.new((hx, hy, z0)),
        bm.verts.new((-hx, hy, z0)),
    ]
    t = [
        bm.verts.new((-tx, -ty, z1)),
        bm.verts.new((tx, -ty, z1)),
        bm.verts.new((tx, ty, z1)),
        bm.verts.new((-tx, ty, z1)),
    ]
    bm.faces.new((b[3], b[2], b[1], b[0]))
    bm.faces.new((t[0], t[1], t[2], t[3]))
    for i in range(4):
        ni = (i + 1) % 4
        bm.faces.new((b[i], b[ni], t[ni], t[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if rot_z != 0.0:
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(rot_z, 3, "Z"))
    bmesh.ops.translate(bm, verts=bm.verts, vec=(cx, cy, 0.0))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def make_wheat_sheaf(name, cx, cy, z_base, height=7.2, r_base=2.5, rot_z=0.0):
    """Chunky FDM-safe hourglass bundled wheat sheaf (stook) with cinched waist & fluted crown.
    Every flare angle is <= 42 deg so zero steep overhangs!"""
    bm = bmesh.new()
    segs = 12
    # (z_frac, r_scale, flute_amp)
    rings_spec = [
        (0.00, 1.00, 0.08),
        (0.30, 0.86, 0.08),
        (0.52, 0.68, 0.04),  # cinched twine waist
        (0.58, 0.74, 0.02),  # twine band
        (0.76, 0.90, 0.14),  # flared grain head (dr <= 0.45mm over dz=1.3mm -> ~19 deg!)
        (0.92, 0.65, 0.12),
        (1.00, 0.18, 0.00),
    ]
    rings = []
    for zf, rs, fa in rings_spec:
        z = z_base + zf * height
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs + rot_z
            flute = 1.0 + fa * math.cos(6.0 * a)
            r = r_base * rs * flute
            ring.append(bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), z)))
        rings.append(ring)
    # Cap bottom & top
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def make_hay_bale(name, cx, cy, z_base, radius=2.7, length=5.0, rot_z=0.0):
    """Horizontal rolled hay bale with 45-deg self-supporting bottom cradle (zero overhangs!)."""
    bm = bmesh.new()
    # Cross section in YZ plane, extruded along X in [-length/2, +length/2]
    # Bottom flat + 45-deg lower flanks up to equator, then rounded top arch
    prof = [
        (-radius * 0.58, 0.0),
        (radius * 0.58, 0.0),
        (radius, radius * 0.42),
    ]
    # Upper circular arc from angle 0 to pi
    arc_steps = 10
    for i in range(1, arc_steps):
        a = math.pi * i / arc_steps
        prof.append((radius * math.cos(a), radius * 0.42 + radius * 0.88 * math.sin(a)))
    prof.append((-radius, radius * 0.42))

    hx = length / 2.0
    r_left = [bm.verts.new((-hx, py, z_base + pz)) for (py, pz) in prof]
    r_right = [bm.verts.new((hx, py, z_base + pz)) for (py, pz) in prof]
    bm.faces.new(list(reversed(r_left)))
    bm.faces.new(r_right)
    n = len(prof)
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((r_left[i], r_right[i], r_right[ni], r_left[ni]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if rot_z != 0.0:
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(rot_z, 3, "Z"))
    bmesh.ops.translate(bm, verts=bm.verts, vec=(cx, cy, 0.0))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def make_hay_pyramid(prefix, cx, cy, z_base, rot_z=0.0):
    """2-on-1 stacked rolled hay bale pyramid — unmistakable harvest silhouette!"""
    parts = []
    c, s = math.cos(rot_z), math.sin(rot_z)
    # Two bottom bales side-by-side along local Y
    off = 2.85
    for idx, dy in enumerate([-off, off]):
        bx = cx - s * dy
        by = cy + c * dy
        parts.append(make_hay_bale(f"{prefix}_B{idx}", bx, by, z_base - 0.35, radius=2.65, length=5.0, rot_z=rot_z))
    # Top bale nestled solidly into the saddle of the two bottom bales (zero floating underside)
    parts.append(make_hay_bale(f"{prefix}_Top", cx, cy, z_base + 2.15, radius=2.55, length=4.8, rot_z=rot_z))
    return parts


def make_patchwork_sector(prefix, sec, furrow_angle_deg=0.0, ridge_h=3.6, spacing=3.3):
    """Fill one 60-deg hex sector (centered on flat edge sec*60 deg) with bold, deep
    triangular-ridge wheat furrows clipped cleanly to the safe terrain ring (R=16.5..29.5mm)."""
    parts = []
    ang = math.radians(sec * 60.0)
    n_dir = Vector((math.cos(ang), math.sin(ang)))
    t_dir = Vector((-math.sin(ang), math.cos(ang)))

    # Local furrow direction rotated by furrow_angle_deg relative to sector tangent
    fa = math.radians(furrow_angle_deg)
    f_dir = t_dir * math.cos(fa) + n_dir * math.sin(fa)
    f_perp = -t_dir * math.sin(fa) + n_dir * math.cos(fa)

    # Sector center for sampling
    sc = n_dir * 23.0

    # Safe inclusion test: inside R=[16.6, 29.8], within +-23 deg of sector centerline,
    # and outside the bottom thumb-notch zone (0, -13.8, r=5.0)
    def in_sector(p):
        r = p.length
        if r < 16.6 or r > 29.8:
            return False
        if (p - Vector((0.0, -13.8))).length < 5.2:
            return False
        dot_n = (p.x * n_dir.x + p.y * n_dir.y) / r
        return dot_n > math.cos(math.radians(23.0))

    # Sweep parallel furrow lines across the sector
    for li, off in enumerate(range(-4, 5)):
        line_c = sc + f_perp * (off * spacing)
        pts_valid = []
        for si in range(-18, 19):
            p = line_c + f_dir * (si * 0.95)
            if in_sector(p):
                pts_valid.append(p)
        if len(pts_valid) < 3:
            continue
        # Subsample to 7-9 smooth points
        n_pts = min(9, len(pts_valid))
        pts, hws, hs = [], [], []
        for k in range(n_pts):
            idx = int(round(k * (len(pts_valid) - 1) / (n_pts - 1)))
            p = pts_valid[idx]
            pts.append((p.x, p.y))
            env = 0.40 + 0.60 * math.sin(math.pi * k / (n_pts - 1))
            hws.append(1.50 * env)
            hs.append((ridge_h + 0.35 * (li % 2)) * env)
        ob = core.make_curved_ridge_obj(f"{prefix}_S{sec}_R{li}", pts, hws, hs, Z_DECK - 0.35)
        bm_f = bmesh.new()
        bm_f.from_mesh(ob.data)
        bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
        bm_f.to_mesh(ob.data)
        bm_f.free()
        parts.append(ob)
    return parts


def make_lane_divider(name, deg, r0=15.8, r1=30.0, width=1.6, height=1.5):
    """Low raised stone/dirt farm lane dividing adjacent patchwork field plots."""
    ang = math.radians(deg)
    cx = math.cos(ang) * (r0 + r1) / 2.0
    cy = math.sin(ang) * (r0 + r1) / 2.0
    return make_box(name, cx, cy, Z_DECK - 0.3, Z_DECK + height, r1 - r0, width, rot_z=ang, taper=0.65)


def make_windmill(prefix, cx, cy, face_ang):
    """Chunky, 100% support-free octagonal windmill tower with conical cap and thick
    45-deg embossed X-sails fused cleanly onto a sloped front hub facing `face_ang`."""
    parts = []
    # Tapered octagonal tower body (14.5 mm tall above deck)
    parts.append(core.make_cylinder_obj(f"{prefix}_Base", cx, cy, Z_DECK - 0.4, Z_DECK + 2.2, 6.4, 5.8, segs=8))
    parts.append(core.make_cylinder_obj(f"{prefix}_Tower", cx, cy, Z_DECK + 1.8, Z_DECK + 13.8, 5.8, 4.1, segs=8))
    # Crisp 45-deg roof overhang collar (flares gently from 4.1 -> 4.8 over 1.2 mm -> 30 deg!)
    parts.append(core.make_cylinder_obj(f"{prefix}_Eave", cx, cy, Z_DECK + 13.4, Z_DECK + 14.6, 4.1, 4.8, segs=8))
    parts.append(core.make_cylinder_obj(f"{prefix}_Cap", cx, cy, Z_DECK + 14.5, Z_DECK + 19.2, 4.8, 0.55, segs=8))

    # Front sloped sail-plate + embossed X-sails fused solidly to the tower front (zero overhang!)
    # Sail plane sits on the front face (facing inward toward hex center)
    nx, ny = math.cos(face_ang), math.sin(face_ang)
    tx, ty = -ny, nx
    # Build a tapered buttress/sail-backing & 4 chunky diagonal sails as a single clean bmesh
    # oriented in local coords (+X = outward along face_ang, +Y = tangent, +Z = up)
    bm = bmesh.new()

    def add_sail_arm(ang_deg, length=6.8, width=2.2):
        # Embossed X-sail arm protruding cleanly from the front buttress with a 45-deg lower
        # chamfer so every downward-facing surface prints 100% support-free!
        a = math.radians(ang_deg)
        uy, uz = math.cos(a), math.sin(a)
        vy, vz = -uz, uy
        hw = width / 2.0
        x_back = 1.6
        x_front = 5.6
        p0 = (0.0, 10.6)
        p1 = (uy * length, 10.6 + uz * length)
        c_yz = [
            (p0[0] - vy * hw, p0[1] - vz * hw),
            (p1[0] - vy * hw, p1[1] - vz * hw),
            (p1[0] + vy * hw, p1[1] + vz * hw),
            (p0[0] + vy * hw, p0[1] + vz * hw),
        ]
        # Raise front face Z by +1.4mm relative to back face -> every bottom edge slopes >= 45 deg!
        bv = [bm.verts.new((x_back, y, Z_DECK + max(0.0, z - 1.2))) for (y, z) in c_yz]
        fv = [bm.verts.new((x_front, y * 0.92, Z_DECK + z + 0.5)) for (y, z) in c_yz]
        bm.faces.new(list(reversed(bv)))
        bm.faces.new(fv)
        for i in range(4):
            ni = (i + 1) % 4
            bm.faces.new((bv[i], bv[ni], fv[ni], fv[i]))

    # Central tapered pedestal/buttress on front face so lower sails rest on a 45-deg slope
    # Runs from Z_DECK-0.4 (x=5.8) up to Z_DECK+13.0 (x=4.6)
    pb = [
        bm.verts.new((1.0, -3.8, Z_DECK - 0.4)),
        bm.verts.new((6.0, -3.0, Z_DECK - 0.4)),
        bm.verts.new((6.0, 3.0, Z_DECK - 0.4)),
        bm.verts.new((1.0, 3.8, Z_DECK - 0.4)),
    ]
    pt = [
        bm.verts.new((1.0, -2.6, Z_DECK + 13.0)),
        bm.verts.new((5.2, -2.2, Z_DECK + 13.0)),
        bm.verts.new((5.2, 2.2, Z_DECK + 13.0)),
        bm.verts.new((1.0, 2.6, Z_DECK + 13.0)),
    ]
    bm.faces.new(list(reversed(pb)))
    bm.faces.new(pt)
    for i in range(4):
        ni = (i + 1) % 4
        bm.faces.new((pb[i], pb[ni], pt[ni], pt[i]))

    # Add 4 chunky X-sails at 45, 135, 225, 315 deg — because they protrude only ~1.0mm
    # past the tapered front buttress and slope up at 45 deg, every single face is FDM-safe!
    for a_deg in (45.0, 135.0, 225.0, 315.0):
        add_sail_arm(a_deg, length=6.8, width=2.1)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(face_ang, 3, "Z"))
    bmesh.ops.translate(bm, verts=bm.verts, vec=(cx, cy, 0.0))
    mesh = bpy.data.meshes.new(f"{prefix}_Sails")
    bm.to_mesh(mesh)
    bm.free()
    sail_obj = bpy.data.objects.new(f"{prefix}_Sails", mesh)
    bpy.context.scene.collection.objects.link(sail_obj)
    parts.append(sail_obj)
    return parts


def finalize_and_audit(obj, label):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.005)
    bmesh.ops.dissolve_degenerate(bm, dist=0.005, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    min_z = min(v.co.z for v in bm.verts)
    if abs(min_z) > 1e-4:
        for v in bm.verts:
            v.co.z -= min_z
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    steep_area = sum(
        f.calc_area()
        for f in bm.faces
        if f.normal.z < -math.cos(math.radians(48.0)) and f.calc_center_median().z > Z_DECK + 0.5
    )
    print(f"[OVERHANG AUDIT] {label} steep overhangs (>48 deg above deck): {steep_area:.2f} mm^2")
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def build_opt_windmill():
    """Option 1: Windmill + Clustered Wheat Sheaves + Deep Patchwork Furrows."""
    obj = core.build_hex_blank("Hex_Fields_Opt_Windmill", has_dish=True)
    parts = []
    # Sector 1 (60 deg): Hero Windmill facing inward toward center dish
    ang = math.radians(60.0)
    wx, wy = math.cos(ang) * 23.2, math.sin(ang) * 23.2
    parts.extend(make_windmill("Windmill", wx, wy, ang + math.pi))

    # Sector 3 (180 deg): Cluster of 4 hourglass wheat sheaves (stooks)
    for idx, (r, ddeg, h) in enumerate([(20.5, 168, 7.6), (25.5, 179, 8.2), (21.5, 192, 7.2), (26.5, 193, 6.8)]):
        a = math.radians(ddeg)
        parts.append(make_wheat_sheaf(f"WSheafA_{idx}", math.cos(a) * r, math.sin(a) * r, Z_DECK - 0.35, height=h, r_base=2.55, rot_z=idx * 0.7))

    # Sector 5 (300 deg): 2-on-1 Rolled Hay Bale Pyramid + 2 wheat sheaves
    a5 = math.radians(300.0)
    parts.extend(make_hay_pyramid("WHay", math.cos(a5) * 23.2, math.sin(a5) * 23.2, Z_DECK, rot_z=a5 + 0.3))
    for idx, (r, ddeg, h) in enumerate([(22.5, 280, 7.0), (24.0, 318, 7.4)]):
        a = math.radians(ddeg)
        parts.append(make_wheat_sheaf(f"WSheafB_{idx}", math.cos(a) * r, math.sin(a) * r, Z_DECK - 0.35, height=h, r_base=2.45, rot_z=idx))

    # Sectors 0, 2, 4: Deep contrasting-angle patchwork wheat furrows (3.6mm tall!)
    parts.extend(make_patchwork_sector("WFur", 0, furrow_angle_deg=25.0, ridge_h=3.6))
    parts.extend(make_patchwork_sector("WFur", 2, furrow_angle_deg=-30.0, ridge_h=3.8))
    parts.extend(make_patchwork_sector("WFur", 4, furrow_angle_deg=15.0, ridge_h=3.6))

    # Raised farm-lane dividers between sectors
    for d in (30.0, 90.0, 150.0, 210.0, 330.0):
        parts.append(make_lane_divider(f"WLane_{int(d)}", d))

    core.join_objects(obj, parts)
    return finalize_and_audit(obj, "Hex_Fields_Opt_Windmill")


def build_opt_patchwork():
    """Option 2: Pure Aerial Patchwork Farmland + Stacked Rolled Hay Bales & Sheaves (No Buildings)."""
    obj = core.build_hex_blank("Hex_Fields_Opt_Patchwork", has_dish=True)
    parts = []

    # 4 Deep contrasting-angle patchwork wheat plots (sectors 0, 2, 3, 5)
    for sec, fang, rh in [(0, 35.0, 3.8), (2, -25.0, 4.0), (3, 40.0, 3.7), (5, -35.0, 3.9)]:
        parts.extend(make_patchwork_sector("PFur", sec, furrow_angle_deg=fang, ridge_h=rh))

    # Sector 1 (60 deg): Hero 2-on-1 Rolled Hay Bale Pyramid + 2 companion sheaves
    a1 = math.radians(60.0)
    parts.extend(make_hay_pyramid("PHay1", math.cos(a1) * 23.0, math.sin(a1) * 23.0, Z_DECK, rot_z=a1 + 0.4))
    for idx, (r, ddeg, h) in enumerate([(22.5, 40, 7.6), (23.5, 80, 7.2)]):
        a = math.radians(ddeg)
        parts.append(make_wheat_sheaf(f"PSheaf1_{idx}", math.cos(a) * r, math.sin(a) * r, Z_DECK - 0.35, height=h, r_base=2.55, rot_z=idx))

    # Sector 4 (240 deg): Second Rolled Hay Bale Pyramid + 3 tall wheat sheaves
    a4 = math.radians(240.0)
    parts.extend(make_hay_pyramid("PHay2", math.cos(a4) * 23.8, math.sin(a4) * 23.8, Z_DECK, rot_z=a4 - 0.35))
    for idx, (r, ddeg, h) in enumerate([(22.5, 222, 8.0), (25.0, 258, 7.4), (21.0, 254, 6.8)]):
        a = math.radians(ddeg)
        parts.append(make_wheat_sheaf(f"PSheaf2_{idx}", math.cos(a) * r, math.sin(a) * r, Z_DECK - 0.35, height=h, r_base=2.5, rot_z=idx * 0.9))

    # Crisp raised dirt/stone lane dividers separating all 6 plots
    for d in (30.0, 90.0, 150.0, 210.0, 330.0):
        parts.append(make_lane_divider(f"PLane_{int(d)}", d, width=1.8, height=1.7))

    core.join_objects(obj, parts)
    return finalize_and_audit(obj, "Hex_Fields_Opt_Patchwork")


def build_opt_barn_farmstead():
    """Option 3: Bold Gabled Granary Barn + Banded Domed Silo + Rolled Hay Bales + Deep Furrows."""
    obj = core.build_hex_blank("Hex_Fields_Opt_BarnFarmstead", has_dish=True)
    parts = []

    # Sector 0 (0 deg): Hero Gabled Barn + Banded Tall Grain Silo
    ang = math.radians(0.0)
    n_dir = Vector((math.cos(ang), math.sin(ang)))
    t_dir = Vector((-math.sin(ang), math.cos(ang)))
    bx, by = n_dir.x * 23.0 - t_dir.x * 2.2, n_dir.y * 23.0 - t_dir.y * 2.2
    parts.append(core.make_gabled_prism_obj("BigBarn", bx, by, Z_DECK - 0.4, 12.8, 8.8, 6.4, 4.6, rot_z=ang + math.pi / 2))
    # Embossed barn door frame on inward-facing wall
    dx, dy = bx - n_dir.x * 4.5, by - n_dir.y * 4.5
    parts.append(make_box("BarnDoor", dx, dy, Z_DECK - 0.3, Z_DECK + 4.8, 1.2, 4.0, rot_z=ang, taper=0.92))

    # Tall banded grain silo right beside barn
    sx, sy = bx + t_dir.x * 8.2 - n_dir.x * 0.6, by + t_dir.y * 8.2 - n_dir.y * 0.6
    parts.append(core.make_cylinder_obj("BigSilo", sx, sy, Z_DECK - 0.4, Z_DECK + 11.4, 3.4, 3.1, segs=16))
    for bi, bz in enumerate([3.5, 7.0, 10.2]):
        parts.append(core.make_cylinder_obj(f"SiloBand_{bi}", sx, sy, Z_DECK + bz, Z_DECK + bz + 0.8, 3.55 - bi * 0.08, 3.50 - bi * 0.08, segs=16))
    parts.append(core.make_cylinder_obj("SiloDome", sx, sy, Z_DECK + 11.2, Z_DECK + 14.8, 3.5, 0.45, segs=16))

    # Sector 3 (180 deg): 2-on-1 Hay Bale Pyramid + 3 Wheat Sheaves
    a3 = math.radians(180.0)
    parts.extend(make_hay_pyramid("BHay", math.cos(a3) * 23.2, math.sin(a3) * 23.2, Z_DECK, rot_z=a3 + 0.25))
    for idx, (r, ddeg, h) in enumerate([(22.5, 160, 7.8), (24.0, 200, 7.4), (20.0, 197, 6.8)]):
        a = math.radians(ddeg)
        parts.append(make_wheat_sheaf(f"BSheaf_{idx}", math.cos(a) * r, math.sin(a) * r, Z_DECK - 0.35, height=h, r_base=2.5, rot_z=idx))

    # Sectors 1, 2, 4, 5: Deep angled wheat furrow plots
    for sec, fang, rh in [(1, 28.0, 3.7), (2, -32.0, 3.9), (4, 30.0, 3.7), (5, -24.0, 3.8)]:
        parts.extend(make_patchwork_sector("BFur", sec, furrow_angle_deg=fang, ridge_h=rh))

    for d in (30.0, 90.0, 150.0, 210.0, 330.0):
        parts.append(make_lane_divider(f"BLane_{int(d)}", d))

    core.join_objects(obj, parts)
    return finalize_and_audit(obj, "Hex_Fields_Opt_BarnFarmstead")


def render_comparison():
    """Render side-by-side 3/4 comparison of all 3 new Wheat options + original Hex_Fields."""
    clear_scene()
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.studio_light = "studio.sl"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 1080
    scene.render.filepath = str(RENDER_OUT)

    mat_tan = bpy.data.materials.new("TanPLA")
    mat_tan.diffuse_color = (0.84, 0.72, 0.44, 1.0)
    mat_old = bpy.data.materials.new("OldTanPLA")
    mat_old.diffuse_color = (0.76, 0.66, 0.46, 1.0)

    # 2x2 grid: Top-Left=Original, Top-Right=Opt 1 Windmill, Bot-Left=Opt 2 Patchwork, Bot-Right=Opt 3 BarnFarmstead
    layout = [
        ("Hex_Fields.stl", -52.0, 52.0, mat_old),
        ("Hex_Fields_Opt_Windmill.stl", 52.0, 52.0, mat_tan),
        ("Hex_Fields_Opt_Patchwork.stl", -52.0, -52.0, mat_tan),
        ("Hex_Fields_Opt_BarnFarmstead.stl", 52.0, -52.0, mat_tan),
    ]
    for fname, xoff, yoff, mat in layout:
        bpy.ops.wm.stl_import(filepath=str(STL_DIR / fname))
        ob = bpy.context.active_object
        ob.location = (xoff, yoff, 0.0)
        ob.data.materials.append(mat)

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 45
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = (0.0, -235.0, 215.0)
    direction = Vector((0.0, 4.0, 6.0)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    RENDER_OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)
    print(f"Rendered comparison to {RENDER_OUT}")


if __name__ == "__main__":
    clear_scene()
    for builder, fname in [
        (build_opt_windmill, "Hex_Fields_Opt_Windmill.stl"),
        (build_opt_patchwork, "Hex_Fields_Opt_Patchwork.stl"),
        (build_opt_barn_farmstead, "Hex_Fields_Opt_BarnFarmstead.stl"),
    ]:
        clear_scene()
        ob = builder()
        st = core.export_stl(ob, fname, center_xy=True)
        print("Exported:", fname, st)
    render_comparison()
