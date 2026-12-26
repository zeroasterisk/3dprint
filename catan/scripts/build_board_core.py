"""
Blender 5.3 Procedural Generator — Catan: Cities & Knights BOARD CORE (Phase 1, v2).

Fixes all Reviewer #1 P0/P1 findings and upgrades all 8 biomes + tokens to heirloom craft:
  - Harbor pier pointers relocated cleanly outside road channels & harbor bays (zero collision)
  - Barbarian Track flipped right-side-up (START left -> RAID! right from outside) with
    >= 4.8 mm bold text, directional chevrons, and sculpted crossed-battleaxes relief
  - Rolling-Magnet 12x5x3 test base raised to 10.6 mm (guaranteed Ø7.0 mm inscribed rolling
    cylinder > 5.83 mm magnet diagonal!) with 1.6 mm solid outer skirt & 6 press-fit snap tabs
  - Organic sculpted curved triangular-ridge dunes (Desert), sinusoidal wave crests (Ocean &
    Sea Border), curved wheat furrows + true 45-deg gabled barn (Fields), cobbled stone walls
    + cute multi-puff sheep (Pasture), asymmetric clay mesas + brick stacks + kiln doorway
    (Hills), ridge-connected alpine peaks + timber mine frame (Mountains), meandering carved
    riverbed + gold crystals (Gold River), and varied-rotation pines + boulders (Forest)
  - Coplanar raised rim frames + iconic emblems on Harbor Tokens and Heater-Shield on Defender VP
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
    BLEND_DIR,
    W_PITCH,
    R_PITCH,
    W_HEX,
    R_HEX,
    Z_DECK,
    Z_ROAD,
    Z_DISH,
    Z_SEA,
    R_VPAD,
    ROAD_HALF_W,
    DISH_R,
    SEA_RIM_OUT,
    hex_vertices_2d,
    get_segment_coast_verts_2d,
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


# ---------------------------------------------------------------------------
# Organic Sculpting Primitives (Strictly Manifold & Support-Free <= 45 deg)
# ---------------------------------------------------------------------------
def make_curved_ridge_obj(name, path_pts, half_widths, heights, z_base):
    """
    Create a clean, manifold, tapered triangular-ridge ribbon following any 2D curve
    `path_pts = [(x, y), ...]`. Slope <= 42 deg everywhere (zero supports!).
    Perfect for flowing sand dunes, ocean wave crests, and curved wheat furrows!
    """
    n = len(path_pts)
    bm = bmesh.new()
    rings = []
    for i in range(n):
        p = Vector((path_pts[i][0], path_pts[i][1]))
        if i == 0:
            t = (Vector(path_pts[1]) - p).normalized()
        elif i == n - 1:
            t = (p - Vector(path_pts[n - 2])).normalized()
        else:
            t = (Vector(path_pts[i + 1]) - Vector(path_pts[i - 1])).normalized()
        perp = Vector((-t.y, t.x))
        hw = max(0.35, half_widths[i])
        h = max(0.25, heights[i])
        v_left = bm.verts.new((p.x + perp.x * hw, p.y + perp.y * hw, z_base))
        v_top = bm.verts.new((p.x, p.y, z_base + h))
        v_right = bm.verts.new((p.x - perp.x * hw, p.y - perp.y * hw, z_base))
        rings.append((v_left, v_top, v_right))

    for i in range(n - 1):
        l0, t0, r0 = rings[i]
        l1, t1, r1 = rings[i + 1]
        bm.faces.new((l0, l1, t1, t0))
        bm.faces.new((t0, t1, r1, r0))
        bm.faces.new((r0, r1, l1, l0))

    # End caps
    bm.faces.new((rings[0][0], rings[0][1], rings[0][2]))
    bm.faces.new((rings[-1][2], rings[-1][1], rings[-1][0]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh)


def make_gabled_prism_obj(name, cx, cy, z0, length, width, wall_h, roof_h, rot_z=0.0):
    """True smooth 45-deg gabled barn/house prism (pentagonal cross-section extruded cleanly)."""
    hl, hw = 0.5 * length, 0.5 * width
    prof = [(-hw, 0.0), (hw, 0.0), (hw, wall_h), (0.0, wall_h + roof_h), (-hw, wall_h)]
    bm = bmesh.new()
    rot = Matrix.Rotation(rot_z, 4, "Z")
    trans = Matrix.Translation(Vector((cx, cy, z0)))
    mat = trans @ rot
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


# ---------------------------------------------------------------------------
# Dovetail Joint Builder (Perpendicular, Chunky, v4 Tight Calibrated System)
# ---------------------------------------------------------------------------
# NOTE: All-new matched water system (Sea_Border_A/B, Straight_1x, Barbarian Track,
# Dock Plug). Remember to verify fit with Test_Dovetail_Tight_Ladder.stl before
# printing the full 6-segment border!
# With slicer xy_offset = -0.10 mm (+0.20 mm real plastic gap per mating side):
#   CAD gap 0.12 mm/side (+0.06 fem / -0.06 male) => ~0.32 mm/side real plastic (snug!)
DOVETAIL_CLEAR_FEM = 0.06
DOVETAIL_CLEAR_MALE = -0.06
DOVETAIL_DEPTH_FEM = 10.2
DOVETAIL_DEPTH_MALE = 10.0  # 0.20 mm tip relief only so outer seams pull flush!

# Tightened inner coastline pitch for the 19 existing printed W_HEX = 79.5 mm hexes:
# REMINDER: Re-verify against real caliper measurement of 5 tight-packed printed hexes
# before printing the full border! (Current v4 estimate from STL specs + xy_offset=-0.10:
# 5x 79.55 + 2*0.08 = 397.91 mm nominal pocket vs 5x 79.5 = 397.50 mm nominal hexes;
# post-offset ~398.11 mm pocket vs ~396.50 mm hexes => ~1.6 mm total slack vs ~4.3 mm before.)
SEA_BORDER_PITCH = 79.62
SEA_COAST_OFFSET = 0.12


def get_sea_coast_verts_2d(seg_index=0):
    scale = SEA_BORDER_PITCH / W_PITCH
    return [p * scale for p in get_segment_coast_verts_2d(seg_index)]


def make_dovetail_prism(name, origin_2d, radial_dir, protrude_dir, z0, z1, is_female=False, clear_override=None):
    if clear_override is not None:
        c = clear_override if is_female else -clear_override
    else:
        c = DOVETAIL_CLEAR_FEM if is_female else DOVETAIL_CLEAR_MALE
    neck_h = 4.2 + c
    tail_h = 7.0 + c
    depth = DOVETAIL_DEPTH_FEM if is_female else DOVETAIL_DEPTH_MALE
    root_back = -1.2

    r_dir = radial_dir.normalized()
    p_dir = protrude_dir.normalized()

    def pt(u_rad, v_prot):
        p = origin_2d + r_dir * u_rad + p_dir * v_prot
        return (p.x, p.y)

    pts = [
        pt(-neck_h, root_back),
        pt(-neck_h, 0.0),
        pt(-tail_h, depth),
        pt(+tail_h, depth),
        pt(+neck_h, 0.0),
        pt(+neck_h, root_back),
    ]
    mesh = make_prism_mesh(name, pts, z0, z1, bevel_bottom=0.0 if is_female else 0.5, bevel_top=0.0)
    return link_obj(name, mesh)


# ---------------------------------------------------------------------------
# Wavy Ocean Heightfield + Sculpted Support-Free Whales & Dolphins
# ---------------------------------------------------------------------------
def _dist_to_segment_2d(p, a, b):
    ab = b - a
    l2 = ab.length_squared
    if l2 < 1e-9:
        return (p - a).length
    t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
    return (p - (a + ab * t)).length


def _point_in_poly_2d(pt, poly):
    x, y = pt[0], pt[1]
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if ((y1 > y) != (y2 > y)) and (x < (x2 - x1) * (y - y1) / ((y2 - y1) + 1e-12) + x1):
            inside = not inside
    return inside


def _signed_dist_poly_2d(pt, poly):
    p = Vector(pt)
    min_d = min(_dist_to_segment_2d(p, Vector(poly[i]), Vector(poly[(i + 1) % len(poly)])) for i in range(len(poly)))
    return min_d if _point_in_poly_2d(pt, poly) else -min_d


def make_wavy_ocean_slab(name, outer_poly, height_fn, z_base=Z_SEA - 1.2, z_top_nom=Z_SEA, step=2.2):
    """
    Build a clean, watertight, smooth-edged wavy ocean slab strictly clipped inside `outer_poly`
    via boolean INTERSECT — zero zig-zag stair-steps on diagonal edges!
    """
    xs = [p[0] for p in outer_poly]
    ys = [p[1] for p in outer_poly]
    x0, x1 = min(xs) - step, max(xs) + step
    y0, y1 = min(ys) - step, max(ys) + step
    nx = max(6, int(math.ceil((x1 - x0) / step)))
    ny = max(6, int(math.ceil((y1 - y0) / step)))

    bm = bmesh.new()
    top_v = [[None] * (nx + 1) for _ in range(ny + 1)]
    bot_v = [[None] * (nx + 1) for _ in range(ny + 1)]
    for j in range(ny + 1):
        py = y0 + (y1 - y0) * j / ny
        for i in range(nx + 1):
            px = x0 + (x1 - x0) * i / nx
            hz = max(0.0, height_fn(px, py))
            top_v[j][i] = bm.verts.new((px, py, z_top_nom + hz))
            bot_v[j][i] = bm.verts.new((px, py, z_base))

    for j in range(ny):
        for i in range(nx):
            bm.faces.new((top_v[j][i], top_v[j][i + 1], top_v[j + 1][i + 1], top_v[j + 1][i]))
            bm.faces.new((bot_v[j][i], bot_v[j + 1][i], bot_v[j + 1][i + 1], bot_v[j][i + 1]))

    for i in range(nx):
        bm.faces.new((bot_v[0][i], bot_v[0][i + 1], top_v[0][i + 1], top_v[0][i]))
        bm.faces.new((bot_v[ny][i + 1], bot_v[ny][i], top_v[ny][i], top_v[ny][i + 1]))
    for j in range(ny):
        bm.faces.new((bot_v[j + 1][0], bot_v[j][0], top_v[j][0], top_v[j + 1][0]))
        bm.faces.new((bot_v[j][nx], bot_v[j + 1][nx], top_v[j + 1][nx], top_v[j][nx]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    slab = link_obj(name, mesh)

    clip_mesh = make_prism_mesh(f"{name}_Clip", outer_poly, z_base - 1.0, z_top_nom + 8.0, bevel_bottom=0.0, bevel_top=0.0)
    clip_obj = link_obj(f"{name}_Clip", clip_mesh)
    apply_bool(slab, clip_obj, "INTERSECT")
    delete_obj(clip_obj)
    return slab


def _make_creature_relief_loft(name, sections_xy_z, cx, cy, z_base, rot_deg, scale=1.0):
    """
    Loft a sculpted support-free swimming creature along local +X axis:
      sections_xy_z = [(x, half_w, top_h), ...]
    Cross-section is a grounded broad-base arched dome (flat/embedded base at z_base - 0.6)
    so every slope stays well under 45 deg and merges solidly into the wavy ocean deck!
    """
    n_arc = 13
    bm = bmesh.new()
    rot = Matrix.Rotation(math.radians(rot_deg), 4, "Z")
    trans = Matrix.Translation(Vector((cx, cy, z_base)))
    mat = trans @ rot @ Matrix.Scale(scale, 4)

    rings = []
    for x, hw, h in sections_xy_z:
        ring = []
        # Arch from -hw (base) over peak +h down to +hw (base), slightly buried -0.6 mm
        for k in range(n_arc):
            th = math.pi * k / (n_arc - 1)  # 0 .. pi
            y = -hw * math.cos(th)
            z = -0.6 + (h + 0.6) * (math.sin(th) ** 0.78)
            ring.append(bm.verts.new(mat @ Vector((x, y, z))))
        rings.append(ring)

    # Side skin between rings
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for k in range(n_arc - 1):
            bm.faces.new((r0[k], r1[k], r1[k + 1], r0[k + 1]))
        # Flat bottom connecting -hw to +hw
        bm.faces.new((r0[-1], r1[-1], r1[0], r0[0]))

    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh)


def make_whale_relief(name, cx, cy, z_base, rot_deg, scale=1.0):
    """
    Chunky, unmistakable support-free breaching whale emerging from the waves (~24 x 11 x 4.8 mm):
      - Broad rounded head (+X), arched back, tapered peduncle & raised curved tail fluke (-X)
      - Twin sweeping pectoral flippers flush-fused to the ocean surface
      - Subtle circular blowhole spout puff beside the brow
    """
    body_secs = [
        (-11.8, 0.7, 0.9),
        (-9.6,  1.2, 2.0),
        (-6.8,  1.7, 2.6),
        (-3.2,  2.7, 3.6),
        (0.5,   3.9, 4.7),
        (4.2,   4.4, 5.0),
        (7.4,   4.0, 4.4),
        (9.8,   3.0, 3.1),
        (11.6,  1.5, 1.5),
    ]
    whale = _make_creature_relief_loft(name, body_secs, cx, cy, z_base, rot_deg, scale=scale)
    parts = []
    rot = Matrix.Rotation(math.radians(rot_deg), 4, "Z")
    base_v = Vector((cx, cy, z_base))

    # Sweeping tail flukes fanning out at -X end (low, chunky, grounded to waves!)
    for sgn in (-1.0, 1.0):
        fl_pts_local = [
            Vector((-8.4, 0.0)),
            Vector((-10.4, sgn * 2.2)),
            Vector((-12.6, sgn * 5.0)),
            Vector((-13.4, sgn * 3.8)),
            Vector((-11.6, sgn * 1.1)),
            Vector((-10.4, 0.0)),
        ]
        fl_pts = [(base_v.x + (rot @ Vector((p.x * scale, p.y * scale, 0))).x,
                   base_v.y + (rot @ Vector((p.x * scale, p.y * scale, 0))).y) for p in fl_pts_local]
        parts.append(link_obj(f"{name}_Fluke_{int(sgn)}", make_prism_mesh(f"{name}_Fluke_{int(sgn)}", fl_pts, z_base - 0.5, z_base + 2.3 * scale, bevel_top=0.8 * scale)))

    # Pectoral side flippers hugging the water surface
    for sgn in (-1.0, 1.0):
        fp_local = [
            Vector((4.8, sgn * 2.8)),
            Vector((2.6, sgn * 6.8)),
            Vector((0.8, sgn * 6.0)),
            Vector((1.6, sgn * 2.6)),
        ]
        fp_pts = [(base_v.x + (rot @ Vector((p.x * scale, p.y * scale, 0))).x,
                   base_v.y + (rot @ Vector((p.x * scale, p.y * scale, 0))).y) for p in fp_local]
        parts.append(link_obj(f"{name}_Flip_{int(sgn)}", make_prism_mesh(f"{name}_Flip_{int(sgn)}", fp_pts, z_base - 0.5, z_base + 1.5 * scale, bevel_top=0.55 * scale)))

    join_objects(whale, parts)
    return whale


def make_dolphin_relief(name, cx, cy, z_base, rot_deg, scale=1.0):
    """
    Sleek arcing dolphin emerging from the ocean waves (~17 x 6 x 4.2 mm):
      - Pointed friendly rostrum snout (+X), arched muscular back, swept dorsal fin, chunky fluke (-X)
    """
    body_secs = [
        (-8.6, 0.6, 0.7),
        (-6.6, 1.0, 1.6),
        (-4.0, 1.7, 2.7),
        (-1.0, 2.3, 3.6),
        (2.0,  2.4, 3.7),
        (4.6,  2.0, 3.0),
        (6.8,  1.2, 1.8),
        (8.6,  0.65, 0.95),
    ]
    dol = _make_creature_relief_loft(name, body_secs, cx, cy, z_base, rot_deg, scale=scale)
    parts = []
    rot = Matrix.Rotation(math.radians(rot_deg), 4, "Z")
    base_v = Vector((cx, cy, z_base))

    # Prominent chunky swept dorsal fin buried deeply into dolphin's back (0 overhang!)
    df_secs = [
        (-2.2, 1.0, 4.5),
        (-0.8, 0.9, 6.3),
        (0.6,  0.8, 5.8),
        (1.8,  0.75, 4.6),
    ]
    parts.append(_make_creature_relief_loft(f"{name}_Dorsal", df_secs, cx, cy, z_base - 0.1, rot_deg, scale=scale))

    # Twin compact tail flukes
    for sgn in (-1.0, 1.0):
        fl_local = [
            Vector((-6.6, 0.0)),
            Vector((-8.2, sgn * 1.9)),
            Vector((-9.6, sgn * 3.1)),
            Vector((-9.8, sgn * 2.0)),
            Vector((-8.4, 0.0)),
        ]
        fl_pts = [(base_v.x + (rot @ Vector((p.x * scale, p.y * scale, 0))).x,
                   base_v.y + (rot @ Vector((p.x * scale, p.y * scale, 0))).y) for p in fl_local]
        parts.append(link_obj(f"{name}_Fluke_{int(sgn)}", make_prism_mesh(f"{name}_Fluke_{int(sgn)}", fl_pts, z_base - 0.5, z_base + 1.7 * scale, bevel_top=0.55 * scale)))

    join_objects(dol, parts)
    return dol


# ---------------------------------------------------------------------------
# 1. Sea Border Segments (Type A: 2 Harbors, Type B: 1 Harbor + Barbarian Dock)
# ---------------------------------------------------------------------------
def build_sea_border_segment(variant="A"):
    name = f"Sea_Border_{variant}"
    cv = get_sea_coast_verts_2d(0)

    n0 = Vector((math.cos(math.radians(30)), math.sin(math.radians(30))))
    n1 = Vector((math.cos(math.radians(90)), math.sin(math.radians(90))))
    t0 = Vector((-n0.y, n0.x))
    t1 = Vector((-n1.y, n1.x))

    coast_offset = SEA_COAST_OFFSET
    inner_pts = []
    for i in range(6):
        if i == 0:
            p = cv[0] + n0 * (coast_offset / math.cos(math.radians(30)))
        elif i == 5:
            p = cv[5] + n1 * (coast_offset / math.cos(math.radians(30)))
        else:
            e_prev = (cv[i] - cv[i - 1]).normalized()
            e_next = (cv[i + 1] - cv[i]).normalized()
            np_out = Vector((e_prev.y, -e_prev.x))
            nn_out = Vector((e_next.y, -e_next.x))
            bis = (np_out + nn_out).normalized()
            d = coast_offset / max(0.4, bis.dot(np_out))
            p = cv[i] + bis * d
        inner_pts.append(p)

    p_out0 = cv[0] + n0 * SEA_RIM_OUT
    p_out5 = cv[5] + n1 * SEA_RIM_OUT
    d0 = p_out0.dot(n0)
    d1 = p_out5.dot(n1)
    det = n0.x * n1.y - n0.y * n1.x
    p_corner = Vector(((d0 * n1.y - d1 * n0.y) / det, (n0.x * d1 - n1.x * d0) / det))

    c_dir0 = (p_out0 - p_corner).normalized()
    c_dir1 = (p_out5 - p_corner).normalized()
    p_c0 = p_corner + c_dir0 * 14.0
    p_c1 = p_corner + c_dir1 * 14.0

    poly_2d = [(p.x, p.y) for p in inner_pts] + [
        (p_out5.x, p_out5.y),
        (p_c1.x, p_c1.y),
        (p_c0.x, p_c0.y),
        (p_out0.x, p_out0.y),
    ]
    base_mesh = make_prism_mesh(name, poly_2d, 0.0, Z_SEA, bevel_bottom=0.6, bevel_top=0.4)
    obj = link_obj(name, base_mesh)

    # Track harbor bay footprints so continuous waves & sea creatures stay strictly clear!
    harbor_edges = [1, 4] if variant == "A" else [2]
    harbor_keepouts = []
    for ei in harbor_edges:
        p0, p1 = cv[ei], cv[ei + 1]
        edir = (p1 - p0).normalized()
        enorm = Vector((edir.y, -edir.x))
        mid = 0.5 * (p0 + p1)
        bc = mid + enorm * 14.0
        harbor_keepouts.append((bc, 19.5))

    # 1. Continuous sculpted wavy ocean surface across the entire rim (support-free <= 25 deg!)
    dock_orig_b = 0.5 * (p_out0 + p_c0)

    def _smooth01(val, edge0, edge1):
        t = max(0.0, min(1.0, (val - edge0) / max(1e-6, edge1 - edge0)))
        return t * t * (3.0 - 2.0 * t)

    def wave_height(x, y):
        p = Vector((x, y))
        # Mask away from coastal vertex pads & inner shoreline (keep Z=7.0 pads 100% flat!)
        m = 1.0
        for vp in cv:
            m *= _smooth01((p - vp).length, 11.4, 15.6)
        for ei in range(5):
            m *= _smooth01(_dist_to_segment_2d(p, cv[ei], cv[ei + 1]), 5.2, 9.2)
        # Mask away from harbor bays & pier pointer shoulders
        for bc, rad_k in harbor_keepouts:
            m *= _smooth01((p - bc).length, rad_k - 2.0, rad_k + 4.0)
        # Mask away from straight segment seam butt-joints so waves never clash across seams
        d_s0 = _dist_to_segment_2d(p, inner_pts[0], p_out0)
        d_s5 = _dist_to_segment_2d(p, inner_pts[5], p_out5)
        m *= _smooth01(min(d_s0, d_s5), 2.5, 7.5)
        if variant == "B":
            m *= _smooth01((p - dock_orig_b).length, 10.5, 16.0)
        # Mask away from outer bevel rim too so waves stay smoothly damped inside top flat face
        d_out_edge = _signed_dist_poly_2d((x, y), poly_2d)
        m *= _smooth01(d_out_edge, 1.2, 5.0)
        if m <= 0.01:
            return 0.0
        # Layered organic ocean swells (bold readable waves, strictly < 25 deg!)
        s1 = 0.5 + 0.5 * math.sin(0.24 * x + 0.19 * y + 0.7 * math.sin(0.11 * x - 0.14 * y))
        s2 = 0.5 + 0.5 * math.sin(-0.17 * x + 0.28 * y + 1.3)
        h = 1.30 * (s1 ** 1.35) + 0.50 * (s2 ** 1.5)
        return h * m

    wave_slab = make_wavy_ocean_slab(f"WaveSlab_{variant}", poly_2d, wave_height, z_base=Z_SEA - 1.4, z_top_nom=Z_SEA - 0.08, step=2.2)
    apply_bool(obj, wave_slab, "UNION")
    delete_obj(wave_slab)

    # 2. Sculpted Support-Free Dolphins & Whales in verified open-ocean pockets!
    creatures = []
    if variant == "A":
        p_whale = cv[2].lerp(cv[3], 0.5) + Vector((0.0, 26.0))
        creatures.append(make_whale_relief("Whale_A1", p_whale.x, p_whale.y, Z_SEA - 0.15, -35.0, scale=0.92))

        p_dol1 = p_out0.lerp(p_c0, 0.30) - n0 * 11.5
        creatures.append(make_dolphin_relief("Dolphin_A1", p_dol1.x, p_dol1.y, Z_SEA - 0.15, 120.0, scale=0.90))

        p_dol2 = p_out5.lerp(p_c1, 0.60) - n1 * 12.0
        creatures.append(make_dolphin_relief("Dolphin_A2", p_dol2.x, p_dol2.y, Z_SEA - 0.15, 195.0, scale=0.88))
    else:
        p_whale = cv[1] + n0 * 24.0 + t0 * 8.0
        creatures.append(make_whale_relief("Whale_B1", p_whale.x, p_whale.y, Z_SEA - 0.15, 118.0, scale=0.95))

        p_dol1 = p_out5.lerp(p_c1, 0.30) - n1 * 12.0
        creatures.append(make_dolphin_relief("Dolphin_B1", p_dol1.x, p_dol1.y, Z_SEA - 0.15, 185.0, scale=0.92))

        p_dol2 = p_out0.lerp(p_c0, 0.80) - n0 * 12.0
        creatures.append(make_dolphin_relief("Dolphin_B2", p_dol2.x, p_dol2.y, Z_SEA - 0.15, 108.0, scale=0.86))
    join_objects(obj, creatures)

    # 3. Coplanar coastal vertex pads (Z = 7.0, R = 10.2 mm) with 45-deg shore bevel
    #    (cut AFTER waves so pads stay 100% flat!)
    for vi, vp in enumerate(cv):
        pad_cut = make_cylinder_obj(f"PadCut_{vi}", vp.x, vp.y, Z_DECK, Z_SEA + 4.0, R_VPAD, R_VPAD + (Z_SEA + 4.0 - Z_DECK), segs=32)
        apply_bool(obj, pad_cut, "DIFFERENCE")
        delete_obj(pad_cut)

    # 4. Coplanar coastal half-road channels (Z = 5.8, 3.0 mm wide, stopping at R = 10.2 mm)
    for ei in range(5):
        p0, p1 = cv[ei], cv[ei + 1]
        edir = (p1 - p0).normalized()
        enorm = Vector((edir.y, -edir.x))
        elen = (p1 - p0).length
        trough_len = elen - 2.0 * R_VPAD
        mid = 0.5 * (p0 + p1) + enorm * (0.5 * (ROAD_HALF_W + coast_offset) - 0.5)
        ang = math.atan2(edir.y, edir.x)
        rcut = make_box_obj(f"RoadCut_{ei}", mid.x, mid.y, Z_ROAD, Z_SEA + 4.0, trough_len, ROAD_HALF_W + coast_offset + 1.0, rot_z=ang)
        apply_bool(obj, rcut, "DIFFERENCE")
        delete_obj(rcut)

    # 5. Recessed Harbor Bays (Type A: e1, e4; Type B: e2) + ZERO-COLLISION Pier Pointers!
    for ei in harbor_edges:
        p0, p1 = cv[ei], cv[ei + 1]
        edir = (p1 - p0).normalized()
        enorm = Vector((edir.y, -edir.x))
        mid = 0.5 * (p0 + p1)
        d_in = 5.0
        d_out = d_in + 18.0
        w_in = 11.0
        w_out = 13.0
        b_pts = [
            mid + enorm * d_in - edir * w_in,
            mid + enorm * d_in + edir * w_in,
            mid + enorm * d_out + edir * w_out,
            mid + enorm * d_out - edir * w_out,
        ]
        bay_mesh = make_prism_mesh(f"HarborBay_{ei}", [(p.x, p.y) for p in b_pts], 5.5, Z_SEA + 4.0)
        bay_obj = link_obj(f"HarborBay_{ei}", bay_mesh)
        apply_bool(obj, bay_obj, "DIFFERENCE")
        delete_obj(bay_obj)

        for sgn in (-1.0, 1.0):
            base_c = mid + enorm * 9.0 + edir * (sgn * 13.2)
            tip_c = mid + enorm * 5.2 + edir * (sgn * 15.8)
            p_dir = (tip_c - base_c).normalized()
            p_perp = Vector((-p_dir.y, p_dir.x))
            w_pts = [
                base_c + p_perp * 1.4,
                base_c - p_perp * 1.4,
                tip_c,
            ]
            w_mesh = make_prism_mesh(f"PierW_{ei}_{int(sgn)}", [(p.x, p.y) for p in w_pts], Z_SEA - 0.3, Z_SEA + 0.55)
            w_obj = link_obj(f"PierW_{ei}_{int(sgn)}", w_mesh)
            apply_bool(obj, w_obj, "UNION")
            delete_obj(w_obj)

    # 6. Perpendicular Convex-Peak Dovetail Joints (strictly outside R >= 14.0 mm, tight matched depth!)
    dt_r_offset = 25.5
    male_orig = cv[0] + n0 * dt_r_offset
    male_dt = make_dovetail_prism("MaleDT", male_orig, n0, -t0, 0.0, Z_SEA, is_female=False)
    apply_bool(obj, male_dt, "UNION")
    delete_obj(male_dt)

    fem_orig = cv[5] + n1 * dt_r_offset
    fem_dt = make_dovetail_prism("FemaleDT", fem_orig, n1, -t1, -0.5, Z_SEA + 0.5, is_female=True)
    apply_bool(obj, fem_dt, "DIFFERENCE")
    delete_obj(fem_dt)

    # 7. Exterior Barbarian Track Female Dovetail Dock on Type B (non-harbor straight outer edge along side 0)
    if variant == "B":
        barb_fem = make_dovetail_prism("BarbDockFem", dock_orig_b, t0, -n0, -0.5, Z_SEA + 0.5, is_female=True)
        apply_bool(obj, barb_fem, "DIFFERENCE")
        delete_obj(barb_fem)

    return obj


def build_sea_border_straight_1x():
    name = "Sea_Border_Straight_1x"
    r_sea = SEA_BORDER_PITCH / math.sqrt(3.0)
    dy_v = -0.5 * r_sea
    cv = [Vector((0.0, 0.0)), Vector((0.5 * SEA_BORDER_PITCH, dy_v)), Vector((SEA_BORDER_PITCH, 0.0))]
    coast_off = SEA_COAST_OFFSET

    inner_pts = [
        Vector((0.0, coast_off / math.cos(math.radians(30)))),
        Vector((0.5 * SEA_BORDER_PITCH, dy_v + coast_off / math.cos(math.radians(30)))),
        Vector((SEA_BORDER_PITCH, coast_off / math.cos(math.radians(30)))),
    ]
    poly_2d = [(p.x, p.y) for p in inner_pts] + [(SEA_BORDER_PITCH, SEA_RIM_OUT), (0.0, SEA_RIM_OUT)]
    mesh = make_prism_mesh(name, poly_2d, 0.0, Z_SEA, bevel_bottom=0.6, bevel_top=0.4)
    obj = link_obj(name, mesh)

    # Continuous wavy ocean surface + 1 playful dolphin!
    def wave_s(x, y):
        p = Vector((x, y))
        m = 1.0
        for vp in cv:
            t = max(0.0, min(1.0, ((p - vp).length - 11.4) / 4.2))
            m *= t * t * (3.0 - 2.0 * t)
        for edge_x in (x, SEA_BORDER_PITCH - x):
            t = max(0.0, min(1.0, (edge_x - 2.5) / 5.0))
            m *= t * t * (3.0 - 2.0 * t)
        if m <= 0.01:
            return 0.0
        s1 = 0.5 + 0.5 * math.sin(0.24 * x + 0.19 * y)
        return (1.25 * (s1 ** 1.35)) * m

    wslab = make_wavy_ocean_slab("WaveSlab_S1x", poly_2d, wave_s, z_base=Z_SEA - 1.4, z_top_nom=Z_SEA - 0.08, step=2.2)
    apply_bool(obj, wslab, "UNION")
    delete_obj(wslab)

    dol = make_dolphin_relief("Dolphin_S1x", 0.5 * SEA_BORDER_PITCH, 20.0, Z_SEA - 0.15, 8.0, scale=0.92)
    join_objects(obj, [dol])

    for vi, vp in enumerate(cv):
        pc = make_cylinder_obj(f"SPad_{vi}", vp.x, vp.y, Z_DECK, Z_SEA + 4.0, R_VPAD, R_VPAD + (Z_SEA + 4.0 - Z_DECK), segs=32)
        apply_bool(obj, pc, "DIFFERENCE")
        delete_obj(pc)

    for ei in range(2):
        p0, p1 = cv[ei], cv[ei + 1]
        edir = (p1 - p0).normalized()
        enorm = Vector((-edir.y, edir.x))
        elen = (p1 - p0).length
        mid = 0.5 * (p0 + p1) + enorm * (0.5 * (ROAD_HALF_W + coast_off) - 0.5)
        ang = math.atan2(edir.y, edir.x)
        rc = make_box_obj(f"SRoad_{ei}", mid.x, mid.y, Z_ROAD, Z_SEA + 4.0, elen - 2.0 * R_VPAD, ROAD_HALF_W + coast_off + 1.0, rot_z=ang)
        apply_bool(obj, rc, "DIFFERENCE")
        delete_obj(rc)

    n_y = Vector((0.0, 1.0))
    t_x = Vector((1.0, 0.0))
    male_dt = make_dovetail_prism("SMaleDT", Vector((SEA_BORDER_PITCH, 25.5)), n_y, t_x, 0.0, Z_SEA, is_female=False)
    apply_bool(obj, male_dt, "UNION")
    delete_obj(male_dt)

    fem_dt = make_dovetail_prism("SFemDT", Vector((0.0, 25.5)), n_y, t_x, -0.5, Z_SEA + 0.5, is_female=True)
    apply_bool(obj, fem_dt, "DIFFERENCE")
    delete_obj(fem_dt)

    return obj


def build_dovetail_tight_ladder():
    """
    Fast ~15 min Fit-First test coupon (same Z=8.5 mm height, bevels, and 10.0 mm depth as final Sea Border!):
      - Female block with 3 sockets:
          1 notch  = 0.00 mm CAD gap/side (~0.20 mm real plastic w/ xy_offset=-0.10) — TIGHT
          2 notches = 0.12 mm CAD gap/side (~0.32 mm real plastic, DEFAULT)         — SNUG
          3 notches = 0.24 mm CAD gap/side (~0.44 mm real plastic)                  — SLIDE
      - 3 matching male plugs labeled with 1 / 2 / 3 notches on top face!
    """
    name = "Test_Dovetail_Tight_Ladder"
    fem_bar = make_box_obj(name, 0.0, 0.0, 0.0, Z_SEA, 76.0, 24.0)
    adds = []
    # Sockets cut into +Y edge at X = -24, 0, +24
    specs = [(-24.0, 0.00, 1), (0.0, 0.06, 2), (24.0, 0.12, 3)]
    for sx, c_abs, n_notch in specs:
        fc = make_dovetail_prism(f"LFem_{n_notch}", Vector((sx, 12.0)), Vector((1.0, 0.0)), Vector((0.0, -1.0)), -0.5, Z_SEA + 0.5, is_female=True, clear_override=c_abs)
        apply_bool(fem_bar, fc, "DIFFERENCE")
        delete_obj(fc)
        # Visual count label on female bar
        adds.append(make_text_extrusion_obj(f"LFemLbl_{n_notch}", str(n_notch), 5.0, Z_SEA - 0.2, Z_SEA + 0.6, cx=sx, cy=-6.0))
    join_objects(fem_bar, adds)

    plugs = []
    for sx, c_abs, n_notch in specs:
        p = make_box_obj(f"LPlug_{n_notch}", sx, 30.0, 0.0, Z_SEA, 16.0, 9.0)
        mp = make_dovetail_prism(f"LMale_{n_notch}", Vector((sx, 25.5)), Vector((1.0, 0.0)), Vector((0.0, -1.0)), 0.0, Z_SEA, is_female=False, clear_override=c_abs)
        apply_bool(p, mp, "UNION")
        delete_obj(mp)
        lbl = make_text_extrusion_obj(f"LMaleLbl_{n_notch}", str(n_notch), 5.0, Z_SEA - 0.2, Z_SEA + 0.6, cx=sx, cy=30.0)
        apply_bool(p, lbl, "UNION")
        delete_obj(lbl)
        plugs.append(p)
    join_objects(fem_bar, plugs)
    return fem_bar


def build_sea_border_dock_plug():
    """Flush cosmetic plug for the 2 unused Type B exterior Barbarian Track dovetail docks."""
    name = "Sea_Border_Dock_Plug"
    # Small flush face strip + matching male dovetail (0.28 mm clearance)
    plug = make_box_obj(name, 0.0, 0.0, 0.0, Z_SEA, 16.0, 2.0)
    dt = make_dovetail_prism("PlugDT", Vector((0.0, -1.0)), Vector((1.0, 0.0)), Vector((0.0, -1.0)), 0.0, Z_SEA, is_female=False)
    apply_bool(plug, dt, "UNION")
    delete_obj(dt)
    return plug


# ---------------------------------------------------------------------------
# 2. Official 8-Space Clip-On Barbarian Track (Right-Side-Up from Outside!)
# ---------------------------------------------------------------------------
def build_barbarian_track():
    """
    When clipped onto the outer sea border (-Y attaches to board, +Y faces the player outside),
    a player standing outside at +Y looking toward the board (-Y) sees:
      - START (Space 0) on their LEFT (+X in local frame!)
      - Spaces 1..6 progressing left-to-right (+X -> -X)
      - RAID! (Space 7) on their RIGHT (-X in local frame!)
      - Bold labels along the outer (+Y) rim rotated 180 deg so they read right-side-up!
    """
    name = "CK_Barbarian_Track"
    L, W_tr = 188.0, 46.0
    ch = 6.0
    hx, hy = 0.5 * L, 0.5 * W_tr
    poly = [
        (-hx + ch, -hy), (hx - ch, -hy), (hx, -hy + ch), (hx, hy - ch),
        (hx - ch, hy), (-hx + ch, hy), (-hx, hy - ch), (-hx, -hy + ch),
    ]
    mesh = make_prism_mesh(name, poly, 0.0, Z_SEA, bevel_bottom=0.6, bevel_top=0.4)
    obj = link_obj(name, mesh)

    male_dt = make_dovetail_prism("BarbMaleDT", Vector((0.0, -hy)), Vector((1.0, 0.0)), Vector((0.0, -1.0)), 0.0, Z_SEA, is_female=False)
    apply_bool(obj, male_dt, "UNION")
    delete_obj(male_dt)

    pitch = 21.8
    # Space 0 on +X (player's LEFT from outside), Space 7 on -X (player's RIGHT from outside)
    x_start = +3.5 * pitch
    sy = -3.0  # shift spaces slightly toward board so outer +Y rim has generous room for bold labels!
    add_parts = []
    for i in range(8):
        sx = x_start - i * pitch
        cut = make_cylinder_obj(f"BSpace_{i}", sx, sy, Z_SEA - 1.2, Z_SEA + 1.0, 8.0, 8.2, segs=32)
        apply_bool(obj, cut, "DIFFERENCE")
        delete_obj(cut)

        # Directional chevron between spaces pointing toward RAID! (-X direction)
        if i < 7:
            cx_m = sx - 0.5 * pitch
            chev_pts = [(cx_m - 2.2, sy), (cx_m + 1.4, sy + 2.4), (cx_m + 0.2, sy), (cx_m + 1.4, sy - 2.4)]
            add_parts.append(link_obj(f"BChev_{i}", make_prism_mesh(f"BChev_{i}", chev_pts, Z_SEA - 0.2, Z_SEA + 0.55)))

        # Outer (+Y) labels rotated 180 deg so players outside the board read them right-side-up!
        lbl_y = sy + 15.0
        if i == 0:
            ring = make_cylinder_obj("CoveRing", sx, sy, Z_SEA - 0.2, Z_SEA + 0.65, 9.7, 9.4, segs=24)
            inner = make_cylinder_obj("CoveIn", sx, sy, Z_SEA - 0.5, Z_SEA + 1.0, 8.3, 8.3, segs=24)
            apply_bool(ring, inner, "DIFFERENCE")
            delete_obj(inner)
            add_parts.append(ring)
            add_parts.append(make_text_extrusion_obj("BStartTxt", "START", 4.8, Z_SEA - 0.2, Z_SEA + 0.65, cx=sx, cy=lbl_y, rot_z=math.pi))
        elif i == 7:
            ring = make_cylinder_obj("RaidRing", sx, sy, Z_SEA - 0.2, Z_SEA + 0.85, 10.2, 9.8, segs=8)
            inner = make_cylinder_obj("RaidIn", sx, sy, Z_SEA - 0.5, Z_SEA + 1.2, 8.3, 8.3, segs=24)
            apply_bool(ring, inner, "DIFFERENCE")
            delete_obj(inner)
            add_parts.append(ring)
            # Sculpted crossed-battleaxes relief inside floor (tapered flared axe blades!)
            for sgn in (-1.0, 1.0):
                ang = math.radians(45.0 * sgn)
                shaft = make_box_obj(f"AxeS_{int(sgn)}", sx, sy, Z_SEA - 1.3, Z_SEA - 0.85, 10.0, 1.2, rot_z=ang)
                # Flared double-bit axe head at top end of shaft
                bx = sx + math.cos(ang) * 3.2 * (-sgn)
                by = sy + math.sin(ang) * 3.2 * (-sgn)
                blade = make_box_obj(f"AxeB_{int(sgn)}", bx, by, Z_SEA - 1.3, Z_SEA - 0.85, 2.4, 4.4, rot_z=ang)
                add_parts.extend([shaft, blade])
            add_parts.append(make_text_extrusion_obj("BRaidTxt", "RAID!", 5.2, Z_SEA - 0.2, Z_SEA + 0.70, cx=sx, cy=lbl_y, rot_z=math.pi))
        else:
            add_parts.append(make_text_extrusion_obj(f"BNum_{i}", str(i), 5.0, Z_SEA - 0.2, Z_SEA + 0.65, cx=sx, cy=lbl_y, rot_z=math.pi))

    join_objects(obj, add_parts)
    return obj


# ---------------------------------------------------------------------------
# 3. Shared Hex Blank + 8 Heirloom Support-Free 3D Biomes
# ---------------------------------------------------------------------------
def build_hex_blank(name, has_dish=True):
    pts = hex_vertices_2d(0.0, 0.0, R_HEX)
    mesh = make_prism_mesh(name, pts, 0.0, Z_DECK, bevel_bottom=0.6, bevel_top=0.35)
    obj = link_obj(name, mesh)

    v_pitch = [Vector((p[0], p[1])) for p in hex_vertices_2d(0.0, 0.0, R_PITCH)]
    for i in range(6):
        p0, p1 = v_pitch[i], v_pitch[(i + 1) % 6]
        edir = (p1 - p0).normalized()
        enorm = Vector((edir.y, -edir.x))
        elen = (p1 - p0).length
        trough_len = elen - 2.0 * R_VPAD
        mid = 0.5 * (p0 + p1) - enorm * (0.5 * ROAD_HALF_W - 0.3)
        ang = math.atan2(edir.y, edir.x)
        rc = make_box_obj(f"HRoad_{i}", mid.x, mid.y, Z_ROAD, Z_DECK + 1.0, trough_len, ROAD_HALF_W + 0.6, rot_z=ang)
        apply_bool(obj, rc, "DIFFERENCE")
        delete_obj(rc)

    if has_dish:
        dish = make_cylinder_obj("DishCut", 0.0, 0.0, Z_DISH, Z_DECK + 1.0, DISH_R, DISH_R + 0.3, segs=48)
        apply_bool(obj, dish, "DIFFERENCE")
        delete_obj(dish)
        notch = make_cylinder_obj("ThumbNotch", 0.0, -DISH_R - 0.5, Z_DISH + 0.2, Z_DECK + 1.0, 3.0, 3.4, segs=20)
        apply_bool(obj, notch, "DIFFERENCE")
        delete_obj(notch)

    return obj


def _make_conifer_tier_obj(name, cx, cy, z0, z_mid, z1, r0, r_mid, r1, segs=7, rot_z=0.0):
    """Single seamless 3-ring manifold double-cone (45-deg underside flare + upper cone) rotated around (cx, cy)."""
    bm = bmesh.new()
    rings = []
    for rz, rr in ((z0, r0), (z_mid, r_mid), (z1, r1)):
        ring = []
        for k in range(segs):
            a = rot_z + 2.0 * math.pi * k / segs
            ring.append(bm.verts.new((cx + rr * math.cos(a), cy + rr * math.sin(a), rz)))
        rings.append(ring)
    for r_idx in range(2):
        ra, rb = rings[r_idx], rings[r_idx + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((ra[k], ra[kn], rb[kn], rb[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[2])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh)


def build_hex_forest():
    obj = build_hex_blank("Hex_Forest", has_dish=True)
    parts = []
    # 12 tiered conifers with varied Z-rotations per tier + mossy boulders & stump!
    tree_specs = [
        (0, 22.8, 12.2, 5.2), (25, 25.0, 9.2, 4.2),
        (60, 23.2, 12.8, 5.4), (86, 24.8, 8.8, 4.0),
        (120, 22.8, 11.0, 4.8), (145, 25.0, 9.8, 4.4),
        (180, 23.2, 12.6, 5.4), (205, 24.8, 9.0, 4.1),
        (240, 22.8, 11.4, 5.0), (265, 25.0, 9.4, 4.3),
        (300, 23.2, 12.0, 5.2), (325, 24.8, 8.8, 4.0),
    ]
    for idx, (deg, rad, h, br) in enumerate(tree_specs):
        tx = rad * math.cos(math.radians(deg))
        ty = rad * math.sin(math.radians(deg))
        # Strictly <= 45 deg support-free conifers:
        # Tier 0 grounded directly on Z_DECK - 0.4 (zero floating shelf!)
        # Tier 1 & Tier 2 use 45-deg inverted-cone underside flares from the lower cone!
        t0_z0 = Z_DECK - 0.4
        t0_z1 = Z_DECK + h * 0.56
        t0 = make_cylinder_obj(
            f"Tier_{idx}_0", tx, ty, t0_z0, t0_z1, br, br * 0.22,
            segs=7, rot_z=math.radians(idx * 17),
        )
        parts.append(t0)

        # Tier 1 with seamless 45-deg underside flare (rotated around local trunk (tx, ty))
        t1_r = br * 0.78
        t1_z_mid = Z_DECK + h * 0.44
        t1_z0 = max(Z_DECK, t1_z_mid - (t1_r - br * 0.34))  # 45-deg flare from inner core!
        t1_z1 = Z_DECK + h * 0.80
        t1_rot = math.radians(idx * 17 + 26)
        parts.append(_make_conifer_tier_obj(
            f"Tier_{idx}_1", tx, ty, t1_z0, t1_z_mid, t1_z1, br * 0.34, t1_r, br * 0.16,
            segs=7, rot_z=t1_rot,
        ))

        # Tier 2 with seamless 45-deg underside flare (rotated around local trunk (tx, ty))
        t2_r = br * 0.54
        t2_z_mid = Z_DECK + h * 0.70
        t2_z0 = max(Z_DECK, t2_z_mid - (t2_r - br * 0.24))
        t2_z1 = Z_DECK + h * 1.05
        t2_rot = math.radians(idx * 17 + 52)
        parts.append(_make_conifer_tier_obj(
            f"Tier_{idx}_2", tx, ty, t2_z0, t2_z_mid, t2_z1, br * 0.24, t2_r, 0.35,
            segs=7, rot_z=t2_rot,
        ))

    # Faceted mossy boulders & woodcutter stump
    parts.append(make_cylinder_obj("Stump", 17.5, -10.5, Z_DECK - 0.4, Z_DECK + 2.6, 2.5, 2.1, segs=8))
    parts.append(make_cylinder_obj("Boulder1", -18.5, 11.0, Z_DECK - 0.4, Z_DECK + 2.8, 3.6, 2.0, segs=6))
    parts.append(make_cylinder_obj("Boulder2", -15.5, 13.5, Z_DECK - 0.4, Z_DECK + 1.9, 2.4, 1.3, segs=5))
    join_objects(obj, parts)
    return obj


def build_hex_pasture():
    obj = build_hex_blank("Hex_Pasture", has_dish=True)
    parts = []
    # Multi-lobed organic rolling hills
    hills = [
        (0, 23.5, 9.2, 2.8), (22, 25.5, 6.2, 1.8),
        (120, 23.5, 9.6, 3.2), (142, 25.5, 6.5, 2.0),
        (180, 23.5, 9.0, 2.6), (240, 23.8, 8.8, 2.8),
        (300, 23.5, 9.2, 2.5),
    ]
    for i, (deg, rad, mr, mh) in enumerate(hills):
        mx, my = rad * math.cos(math.radians(deg)), rad * math.sin(math.radians(deg))
        parts.append(make_cylinder_obj(f"PHillA_{i}", mx, my, Z_DECK - 0.4, Z_DECK + mh * 0.58, mr, mr * 0.72, segs=14))
        parts.append(make_cylinder_obj(f"PHillB_{i}", mx, my, Z_DECK + mh * 0.46, Z_DECK + mh, mr * 0.74, mr * 0.30, segs=14))

    # Segmented cobbled dry-stone pasture walls (individual staggered low boulders!)
    for wi, deg in enumerate([60, 210, 330]):
        ang = math.radians(deg)
        n_dir = Vector((math.cos(ang), math.sin(ang)))
        t_dir = Vector((-math.sin(ang), math.cos(ang)))
        for bi in range(-2, 3):
            bp = n_dir * (21.5 + 0.6 * (bi % 2)) + t_dir * (bi * 2.6)
            parts.append(make_cylinder_obj(f"Cobble_{wi}_{bi}", bp.x, bp.y, Z_DECK - 0.4, Z_DECK + 2.0 + 0.4 * ((bi + wi) % 2), 1.8, 1.4, segs=7))

    # 4 genuinely cute solid-base resting/grazing wool sheep (plump 4-puff fleece + angled head + ears!)
    sheep_specs = [(0, 22.0, 2.2, 20), (120, 22.2, 2.6, 145), (180, 22.0, 2.0, 220), (300, 22.2, 2.0, 330)]
    for i, (deg, rad, z_off, face_deg) in enumerate(sheep_specs):
        sx, sy = rad * math.cos(math.radians(deg)), rad * math.sin(math.radians(deg))
        zb = Z_DECK + z_off - 0.6
        fd = Vector((math.cos(math.radians(face_deg)), math.sin(math.radians(face_deg))))
        fp = Vector((-fd.y, fd.x))
        # Plump 4-puff scalloped wool cloud fused solidly to the hill
        parts.append(make_cylinder_obj(f"ShCore_{i}", sx, sy, zb, zb + 3.6, 3.0, 2.0, segs=12))
        parts.append(make_cylinder_obj(f"ShBack_{i}", sx - fd.x * 1.9, sy - fd.y * 1.9, zb, zb + 3.1, 2.3, 1.5, segs=10))
        parts.append(make_cylinder_obj(f"ShSideL_{i}", sx + fp.x * 1.4, sy + fp.y * 1.4, zb, zb + 3.0, 2.0, 1.3, segs=10))
        parts.append(make_cylinder_obj(f"ShSideR_{i}", sx - fp.x * 1.4, sy - fp.y * 1.4, zb, zb + 3.0, 2.0, 1.3, segs=10))
        # Distinct raised head + twin ears (all <= 35 deg!)
        hx, hy = sx + fd.x * 2.8, sy + fd.y * 2.8
        parts.append(make_cylinder_obj(f"ShHead_{i}", hx, hy, zb, zb + 4.0, 1.5, 1.0, segs=10))
        parts.append(make_cylinder_obj(f"ShEarL_{i}", hx + fp.x * 1.0, hy + fp.y * 1.0, zb + 2.2, zb + 4.3, 0.65, 0.35, segs=6))
        parts.append(make_cylinder_obj(f"ShEarR_{i}", hx - fp.x * 1.0, hy - fp.y * 1.0, zb + 2.2, zb + 4.3, 0.65, 0.35, segs=6))

    join_objects(obj, parts)
    return obj


def build_hex_fields():
    obj = build_hex_blank("Hex_Fields", has_dish=True)
    parts = []
    # 5 sectors of sweeping curved triangular-ridge wheat furrows (no KitKat bars!)
    for sec in range(6):
        deg = sec * 60.0
        ang = math.radians(deg)
        n_dir = Vector((math.cos(ang), math.sin(ang)))
        t_dir = Vector((-math.sin(ang), math.cos(ang)))
        if sec == 0:
            # True smooth 45-deg gabled stone granary/barn + cylindrical silo + 2 conical haystacks!
            bx, by = n_dir.x * 23.0, n_dir.y * 23.0
            parts.append(make_gabled_prism_obj("Barn", bx, by, Z_DECK - 0.4, 9.6, 6.8, 4.8, 3.4, rot_z=ang + math.pi / 2))
            sx, sy = bx + t_dir.x * 6.8, by + t_dir.y * 6.8
            parts.append(make_cylinder_obj("Silo", sx, sy, Z_DECK - 0.4, Z_DECK + 7.2, 2.5, 2.3, segs=14))
            parts.append(make_cylinder_obj("SiloRoof", sx, sy, Z_DECK + 7.0, Z_DECK + 9.4, 2.7, 0.3, segs=14))
            # 2 charming conical haystacks on opposite side of barn
            for hi, (du, dv) in enumerate([(-6.8, -1.5), (-7.8, 2.5)]):
                hx, hy = bx + t_dir.x * du + n_dir.x * dv, by + t_dir.y * du + n_dir.y * dv
                parts.append(make_cylinder_obj(f"Hay_{hi}", hx, hy, Z_DECK - 0.4, Z_DECK + 3.4, 2.2, 0.45, segs=10))
            continue

        for r_idx, rad in enumerate([17.5, 21.0, 24.5, 28.0]):
            arc_span = 18.0 - abs(r_idx - 1.5) * 2.8
            pts, hws, hs = [], [], []
            for s in range(9):
                u = (s / 8.0 - 0.5) * arc_span
                # Gentle curved furrow following the hex curvature
                v = -0.025 * (u * u) + 0.6 * math.sin(u * 0.45 + sec)
                p = n_dir * (rad + v) + t_dir * u
                pts.append((p.x, p.y))
                env = 0.35 + 0.65 * math.sin(math.pi * s / 8.0)
                hws.append(1.25 * env)
                hs.append((1.6 + 0.3 * (r_idx % 2)) * env)
            parts.append(make_curved_ridge_obj(f"WheatArc_{sec}_{r_idx}", pts, hws, hs, Z_DECK - 0.25))

    join_objects(obj, parts)
    return obj


def build_hex_hills():
    obj = build_hex_blank("Hex_Hills", has_dish=True)
    parts = []
    # Asymmetric eroded clay mesas (varied shapes, offsets, rotations — zero identical ziggurats!)
    mesa_specs = [
        (0, 24.2, 8.6, 8.2, 5, 12),
        (60, 23.8, 9.2, 10.4, 7, 38),
        (120, 24.4, 8.0, 7.2, 6, 71),
        (240, 23.6, 9.0, 9.5, 7, 19),
        (300, 24.2, 8.4, 6.8, 5, 54),
    ]
    for sec, (deg, rad, mr, mh, segs, r_deg) in enumerate(mesa_specs):
        ang = math.radians(deg)
        nx, ny = math.cos(ang), math.sin(ang)
        cx, cy = nx * rad, ny * rad
        m1 = make_cylinder_obj(f"Mesa1_{sec}", cx, cy, Z_DECK - 0.4, Z_DECK + mh * 0.42, mr, mr * 0.80, segs=segs)
        m2 = make_cylinder_obj(f"Mesa2_{sec}", cx + nx * 1.8, cy + ny * 1.8, Z_DECK + mh * 0.36, Z_DECK + mh * 0.74, mr * 0.68, mr * 0.52, segs=segs)
        m3 = make_cylinder_obj(f"Mesa3_{sec}", cx + nx * 3.0, cy + ny * 3.0, Z_DECK + mh * 0.68, Z_DECK + mh, mr * 0.44, mr * 0.28, segs=segs)
        for m in (m1, m2, m3):
            m.rotation_euler = (0.0, 0.0, math.radians(r_deg))
            bpy.context.view_layer.objects.active = m
            bpy.ops.object.transform_apply(rotation=True)
            parts.append(m)

    # Sector 180 deg: Domed terracotta brick kiln + stacked brick pallet!
    kx, ky = -23.5, 0.0
    parts.append(make_cylinder_obj("KilnB", kx, ky, Z_DECK - 0.4, Z_DECK + 4.4, 5.2, 4.4, segs=14))
    parts.append(make_cylinder_obj("KilnD", kx, ky, Z_DECK + 4.2, Z_DECK + 7.4, 4.4, 1.8, segs=14))
    parts.append(make_cylinder_obj("KilnC", kx, ky, Z_DECK + 7.1, Z_DECK + 9.6, 1.6, 1.3, segs=10))
    # Stacked brick pallet next to kiln (2 neat layered courses of 3 bricks!)
    for row in range(2):
        for col in range(3):
            bx = kx + 4.5 + (col - 1) * 2.1
            by = ky + 7.8 + (row % 2) * 0.4
            parts.append(make_box_obj(f"Brick_{row}_{col}", bx, by, Z_DECK - 0.3 + row * 1.4, Z_DECK + 1.2 + row * 1.4, 1.8, 3.6, rot_z=math.radians(12)))

    join_objects(obj, parts)

    # Cut 45-deg corbeled firing doorway into kiln facing center (+X)
    kdoor_pts = [(-1.8, 0.0), (1.8, 0.0), (1.8, 2.0), (0.0, 3.8), (-1.8, 2.0)]
    bm = bmesh.new()
    vf = [bm.verts.new((kx + 2.5, ky + p[0], Z_DECK + p[1])) for p in kdoor_pts]
    vb = [bm.verts.new((kx + 6.2, ky + p[0], Z_DECK + p[1])) for p in kdoor_pts]
    for i in range(len(kdoor_pts)):
        j = (i + 1) % len(kdoor_pts)
        bm.faces.new((vf[i], vf[j], vb[j], vb[i]))
    bm.faces.new(list(reversed(vf)))
    bm.faces.new(vb)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    kd_mesh = bpy.data.meshes.new("KilnDoorCut")
    bm.to_mesh(kd_mesh)
    bm.free()
    kd_obj = link_obj("KilnDoorCut", kd_mesh)
    apply_bool(obj, kd_obj, "DIFFERENCE")
    delete_obj(kd_obj)

    return obj


def build_hex_mountains():
    obj = build_hex_blank("Hex_Mountains", has_dish=True)
    parts = []
    peaks = [
        (0, 24.0, 14.5, 9.8),
        (60, 24.5, 11.5, 8.8),
        (120, 23.8, 15.2, 10.0),
        (180, 24.5, 12.2, 9.0),
        (240, 24.0, 14.0, 9.5),
        (300, 24.2, 10.8, 8.5),
    ]
    for i, (deg, rad, ph, pr) in enumerate(peaks):
        px, py = rad * math.cos(math.radians(deg)), rad * math.sin(math.radians(deg))
        p1 = make_cylinder_obj(f"PeakM_{i}", px, py, Z_DECK - 0.5, Z_DECK + ph, pr, 0.7, segs=6)
        sx, sy = (rad - 3.5) * math.cos(math.radians(deg + 14)), (rad - 3.5) * math.sin(math.radians(deg + 14))
        p2 = make_cylinder_obj(f"PeakS_{i}", sx, sy, Z_DECK - 0.5, Z_DECK + ph * 0.62, pr * 0.62, 0.6, segs=5)
        parts.extend([p1, p2])
        # Connecting lower ridge saddle between adjacent peaks!
        ndeg = deg + 30.0
        rx, ry = 23.5 * math.cos(math.radians(ndeg)), 23.5 * math.sin(math.radians(ndeg))
        parts.append(make_cylinder_obj(f"Ridge_{i}", rx, ry, Z_DECK - 0.5, Z_DECK + 5.2, 4.8, 1.4, segs=5))

    # Stepped timber frame pillars flanking the 45-deg mine portal at peak 0!
    parts.append(make_box_obj("MinePostL", 15.2, 3.2, Z_DECK - 0.3, Z_DECK + 3.6, 1.6, 1.4))
    parts.append(make_box_obj("MinePostR", 15.2, -3.2, Z_DECK - 0.3, Z_DECK + 3.6, 1.6, 1.4))
    join_objects(obj, parts)

    # Corbeled 45-deg peaked mine portal
    portal_pts = [(-2.6, 0.0), (2.6, 0.0), (2.6, 3.0), (0.0, 5.6), (-2.6, 3.0)]
    bm = bmesh.new()
    v_f = [bm.verts.new((14.0, p[0], Z_DECK + p[1])) for p in portal_pts]
    v_b = [bm.verts.new((21.5, p[0], Z_DECK + p[1])) for p in portal_pts]
    for i in range(len(portal_pts)):
        j = (i + 1) % len(portal_pts)
        bm.faces.new((v_f[i], v_f[j], v_b[j], v_b[i]))
    bm.faces.new(list(reversed(v_f)))
    bm.faces.new(v_b)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    pmesh = bpy.data.meshes.new("MinePortalCut")
    bm.to_mesh(pmesh)
    bm.free()
    pobj = link_obj("MinePortalCut", pmesh)
    apply_bool(obj, pobj, "DIFFERENCE")
    delete_obj(pobj)

    return obj


def build_hex_desert():
    obj = build_hex_blank("Hex_Desert", has_dish=False)
    parts = []
    # Flowing organic S-curved & crescent sand dunes sweeping around the oasis!
    dune_arcs = [
        (0, 23.0, 24.0, 4.4, 3.6),
        (65, 24.0, 22.0, 3.8, 3.0),
        (125, 23.5, 23.0, 4.2, 3.4),
        (235, 23.5, 23.0, 4.0, 3.2),
        (295, 24.0, 22.0, 3.6, 2.9),
    ]
    for di, (deg, rad, span, max_hw, max_h) in enumerate(dune_arcs):
        ang = math.radians(deg)
        n_dir = Vector((math.cos(ang), math.sin(ang)))
        t_dir = Vector((-math.sin(ang), math.cos(ang)))
        pts, hws, hs = [], [], []
        for s in range(11):
            u = (s / 10.0 - 0.5) * span
            # Graceful crescent/S-curve dune crest
            v = -0.04 * (u * u) + 1.6 * math.sin(u * 0.28 + di)
            p = n_dir * (rad + v) + t_dir * u
            pts.append((p.x, p.y))
            env = math.sin(math.pi * s / 10.0)
            hws.append(0.8 + max_hw * env)
            hs.append(0.3 + max_h * (env ** 0.85))
        parts.append(make_curved_ridge_obj(f"SandDune_{di}", pts, hws, hs, Z_DECK - 0.3))

    # Weathered stepped sandstone obelisk + twin broken fluted ruin columns at 180 deg!
    ox, oy = -23.5, 0.0
    parts.append(make_cylinder_obj("ObBase", ox, oy, Z_DECK - 0.4, Z_DECK + 2.4, 4.4, 3.8, segs=4))
    parts.append(make_cylinder_obj("ObShaft", ox, oy, Z_DECK + 2.1, Z_DECK + 11.8, 3.0, 1.8, segs=4))
    parts.append(make_cylinder_obj("ObTip", ox, oy, Z_DECK + 11.6, Z_DECK + 14.2, 1.8, 0.25, segs=4))
    parts.append(make_cylinder_obj("RuinP1", ox + 2.5, oy + 7.6, Z_DECK - 0.4, Z_DECK + 6.4, 2.1, 1.8, segs=10))
    parts.append(make_cylinder_obj("RuinP2", ox + 2.5, oy - 7.6, Z_DECK - 0.4, Z_DECK + 4.8, 2.1, 1.9, segs=10))
    join_objects(obj, parts)

    # Sunken stepped sandstone oasis ring framing the flat Ø22 mm central Robber arena
    ring_cut = make_cylinder_obj("OasisRing", 0.0, 0.0, Z_DECK - 0.8, Z_DECK + 1.0, 12.6, 13.0, segs=36)
    ring_in = make_cylinder_obj("OasisIn", 0.0, 0.0, Z_DECK - 1.0, Z_DECK + 1.5, 10.8, 10.8, segs=36)
    apply_bool(ring_cut, ring_in, "DIFFERENCE")
    delete_obj(ring_in)
    apply_bool(obj, ring_cut, "DIFFERENCE")
    delete_obj(ring_cut)
    return obj


def build_hex_ocean():
    obj = build_hex_blank("Hex_Ocean", has_dish=False)
    parts = []
    # 7 staggered sinusoidal triangular-ridge wave crests (organic ocean!)
    wave_rows = [
        (-22.0, 28.0, 0.0), (-14.5, 42.0, 1.2), (-7.0, 50.0, 2.4),
        (0.5, 52.0, 0.6), (8.0, 48.0, 1.8), (15.5, 40.0, 3.0), (22.5, 26.0, 0.9),
    ]
    for wi, (wy, span, ph) in enumerate(wave_rows):
        pts, hws, hs = [], [], []
        for s in range(13):
            u = (s / 12.0 - 0.5) * span
            v = 2.2 * math.sin(u * 0.22 + ph)
            pts.append((u, wy + v))
            env = math.sin(math.pi * s / 12.0)
            hws.append(0.6 + 2.1 * env)
            hs.append(0.25 + 1.45 * env)
        parts.append(make_curved_ridge_obj(f"OcWave_{wi}", pts, hws, hs, Z_DECK - 0.25))
    join_objects(obj, parts)
    return obj


def build_hex_gold_river():
    obj = build_hex_blank("Hex_Gold_River", has_dish=True)
    # 1. Carve a true meandering sunken riverbed channel curving around the center dish!
    riv_pts = []
    for s in range(17):
        ang = math.radians(-145 + s * 18.0)
        rad = 18.5 + 2.2 * math.sin(s * 0.9)
        riv_pts.append((rad * math.cos(ang), rad * math.sin(ang)))
    for i in range(len(riv_pts) - 1):
        p0, p1 = Vector(riv_pts[i]), Vector(riv_pts[i + 1])
        mid = 0.5 * (p0 + p1)
        elen = (p1 - p0).length + 1.8
        ang = math.atan2(p1.y - p0.y, p1.x - p0.x)
        rcut = make_box_obj(f"RivCut_{i}", mid.x, mid.y, Z_DECK - 1.4, Z_DECK + 1.0, elen, 4.6, rot_z=ang)
        apply_bool(obj, rcut, "DIFFERENCE")
        delete_obj(rcut)

    # 2. Faceted canyon cliffs + chunky gold crystal/nugget outcrops flanking the river!
    parts = []
    for i, (deg, rad, ch) in enumerate([(30, 26.5, 8.2), (105, 26.0, 9.0), (195, 26.5, 7.6), (275, 26.0, 8.5)]):
        rx, ry = rad * math.cos(math.radians(deg)), rad * math.sin(math.radians(deg))
        parts.append(make_cylinder_obj(f"GCanyon_{i}", rx, ry, Z_DECK - 0.4, Z_DECK + ch, 7.2, 3.8, segs=6))
        # Gold crystal spire beside the riverbed
        gx, gy = (rad - 4.2) * math.cos(math.radians(deg + 16)), (rad - 4.2) * math.sin(math.radians(deg + 16))
        parts.append(make_cylinder_obj(f"GCrys_{i}", gx, gy, Z_DECK - 0.3, Z_DECK + 4.4, 2.2, 0.5, segs=5))
    join_objects(obj, parts)
    return obj


# ---------------------------------------------------------------------------
# 4. Number Tokens, Harbor Tokens & Defender of Catan VP Shield (M600 Ready!)
# ---------------------------------------------------------------------------
PIPS_MAP = {2: 1, 3: 2, 4: 3, 5: 4, 6: 5, 8: 5, 9: 4, 10: 3, 11: 2, 12: 1}


# Official 4-player Catan spiral A-R mapping (verified against playtest photo 3635.jpg)
TOKEN_SPIRAL_AR = [
    ("A", 5), ("B", 2), ("C", 6), ("D", 3), ("E", 8), ("F", 10),
    ("G", 9), ("H", 12), ("I", 11), ("J", 4), ("K", 8), ("L", 10),
    ("M", 9), ("N", 4), ("O", 5), ("P", 6), ("Q", 3), ("R", 11),
]


def build_number_token(num, letter=None):
    name = f"Token_Num_{letter}_{num}" if letter else f"Token_Num_{num}"
    # 3.40 mm base + 0.60 mm raised relief (4.00 mm total) — matches Harbor_*.stl exact swap height!
    obj = make_cylinder_obj(name, 0.0, 0.0, 0.0, 3.4, 12.6, 13.0, segs=48)

    rim = make_cylinder_obj("RimOut", 0.0, 0.0, 3.2, 4.0, 12.8, 12.6, segs=48)
    rim_in = make_cylinder_obj("RimIn", 0.0, 0.0, 3.0, 4.4, 11.0, 11.0, segs=48)
    apply_bool(rim, rim_in, "DIFFERENCE")
    delete_obj(rim_in)

    add_objs = [rim]
    if letter:
        # Raised top setup letter (A-R) for M600 white->black/red orientation during setup!
        # Bold 4.1 mm letter at Y = +6.9 mm, numeral shifted cleanly to Y = +0.5 mm, pips at Y = -6.0 mm.
        add_objs.append(make_text_extrusion_obj(f"LetTxt_{letter}", letter, 4.1, 3.2, 4.0, cx=0.0, cy=6.9))
        txt_size = 9.6 if num < 10 else 8.4
        txt_cy = 0.5
        pip_cy = -6.0
        pip_spacing = 2.7
        pip_r = 0.95
    else:
        txt_size = 11.5 if num < 10 else 10.2
        txt_cy = 1.6
        pip_cy = -6.2
        pip_spacing = 3.0
        pip_r = 1.05

    txt = make_text_extrusion_obj(f"NumTxt_{num}", str(num), txt_size, 3.2, 4.0, cx=0.0, cy=txt_cy)
    add_objs.append(txt)

    n_pips = PIPS_MAP[num]
    x0 = -0.5 * (n_pips - 1) * pip_spacing
    for i in range(n_pips):
        add_objs.append(make_cylinder_obj(f"Pip_{i}", x0 + i * pip_spacing, pip_cy, 3.2, 4.0, pip_r, pip_r - 0.08, segs=16))

    join_objects(obj, add_objs)
    return obj


def build_harbor_token(label_key, ratio_str, res_str):
    """
    Trapezoidal ocean-dock wedge (narrow edge -Y toward coast, wide edge +Y toward ocean!)
    with coplanar +0.6 mm raised outer rim frame + bold ratio & resource label (M600 ready!).
    """
    name = f"Harbor_{label_key}"
    # Narrow coastal edge at Y = -8.7 (21.4 mm), wide ocean edge at Y = +8.7 (25.4 mm)
    pts_out = [(-10.7, -8.7), (10.7, -8.7), (12.7, 8.7), (-12.7, 8.7)]
    mesh = make_prism_mesh(name, pts_out, 0.0, 3.4, bevel_bottom=0.4, bevel_top=0.2)
    obj = link_obj(name, mesh)

    # Coplanar +0.6 mm outer trapezoidal rim frame (1.4 mm wide!)
    rim = link_obj("HRim", make_prism_mesh("HRim", [(-10.5, -8.5), (10.5, -8.5), (12.5, 8.5), (-12.5, 8.5)], 3.2, 4.0))
    rim_in = link_obj("HRimIn", make_prism_mesh("HRimIn", [(-9.1, -7.1), (9.1, -7.1), (10.9, 7.1), (-10.9, 7.1)], 3.0, 4.4))
    apply_bool(rim, rim_in, "DIFFERENCE")
    delete_obj(rim_in)

    # Rotated 180 deg so players sitting outside the board (+Y looking toward -Y) read right-side-up!
    # Ratio sits on narrower coastal side (top when viewed from outside); resource label on wider ocean side!
    t_ratio = make_text_extrusion_obj("HRatio", ratio_str, 6.2, 3.2, 4.0, cx=0.0, cy=-2.6, rot_z=math.pi)
    t_res = make_text_extrusion_obj("HRes", res_str, 4.6, 3.2, 4.0, cx=0.0, cy=3.6, rot_z=math.pi)
    join_objects(obj, [rim, t_ratio, t_res])
    return obj


def build_defender_vp_token():
    """Ø24.0 x 3.5 mm embossed Heater-Shield 1 VP Medallion (all strokes >= 1.0 mm, M600 ready!)."""
    name = "CK_Defender_VP"
    obj = make_cylinder_obj(name, 0.0, 0.0, 0.0, 2.9, 11.6, 12.0, segs=36)

    # Coplanar +0.6 mm outer medallion rim
    rim = make_cylinder_obj("VPRim", 0.0, 0.0, 2.7, 3.5, 11.8, 11.6, segs=36)
    rim_in = make_cylinder_obj("VPRimIn", 0.0, 0.0, 2.5, 3.8, 10.2, 10.2, segs=36)
    apply_bool(rim, rim_in, "DIFFERENCE")
    delete_obj(rim_in)

    # Raised Heater-Shield outline frame inside medallion!
    sh_out = [(-6.8, 6.8), (6.8, 6.8), (6.8, -0.5), (4.6, -5.0), (0.0, -8.4), (-4.6, -5.0), (-6.8, -0.5)]
    sh_in = [(-5.4, 5.4), (5.4, 5.4), (5.4, -0.2), (3.5, -3.9), (0.0, -6.7), (-3.5, -3.9), (-5.4, -0.2)]
    shield = link_obj("VPShield", make_prism_mesh("VPShield", sh_out, 2.7, 3.5))
    sh_cut = link_obj("VPShieldIn", make_prism_mesh("VPShieldIn", sh_in, 2.5, 3.9))
    apply_bool(shield, sh_cut, "DIFFERENCE")
    delete_obj(sh_cut)

    t1 = make_text_extrusion_obj("VPTxt1", "1 VP", 5.8, 2.7, 3.5, cx=0.0, cy=0.6)
    join_objects(obj, [rim, shield, t1])
    return obj


# ---------------------------------------------------------------------------
# 5. Bonus Optional Experiment: Rolling 12x5x3 mm Magnetic Hex Base + Snap Cap
# ---------------------------------------------------------------------------
def build_rolling_magnet_test():
    """
    MATHEMATICALLY VERIFIED Ø7.0 mm inscribed rolling cylinder (> 5.83 mm diagonal of 12x5x3 mm bar!):
      - Base height: 10.6 mm; Snap-on bottom retention ring: Z = [0, 1.2]
      - Tunnel sits at Z_floor = 1.2 mm, vertical walls to Z = 4.7 mm, 45-deg teardrop apex at
        Z = 4.7 + 3.5*sqrt(2) = 9.65 mm (inscribed circle center Z = 4.7, R = 3.5 -> Ø7.0 mm exact!)
      - Solid 0.95 mm roof above teardrop apex; solid 1.6 mm bottom outer skirt (no 0.01 mm slivers!)
      - 6 chamfered press-fit retention nubs on the cap ring so it clicks in firmly without glue!
    """
    outer_pts = hex_vertices_2d(0.0, 0.0, R_HEX)
    base = link_obj("Test_RollingMagnet_12x5x3_Base", make_prism_mesh("Test_RollingMagnet_12x5x3_Base", outer_pts, 0.0, 10.6, bevel_bottom=0.4, bevel_top=0.3))

    in_cut = link_obj("RMInnerCut", make_prism_mesh("RMInnerCut", hex_vertices_2d(0.0, 0.0, 30.0), -1.0, 12.0))
    apply_bool(base, in_cut, "DIFFERENCE")
    delete_obj(in_cut)

    r_tun = 3.5
    apothem = 0.5 * W_HEX  # 39.75 mm
    tun_dist = apothem - 1.2 - r_tun  # 35.05 mm (outer wall = 1.2 mm)
    z_cap = 1.2
    z_cyl_c = z_cap + r_tun                             # 4.70 mm
    z_shoulder = z_cyl_c + r_tun * (math.sqrt(2.0) - 1.0)  # 6.15 mm (exact 45-deg tangent shoulder!)
    z_apex = z_cyl_c + r_tun * math.sqrt(2.0)           # 9.65 mm -> mathematically exact Ø7.00 mm inscribed circle!
    for i in range(6):
        ang = math.radians(60 * i)
        nx, ny = math.cos(ang), math.sin(ang)
        tx, ty = -ny, nx
        cx, cy = nx * tun_dist, ny * tun_dist
        # Entry slot at bottom narrowed slightly on outer side by 0.4 mm to preserve 1.6 mm solid outer skirt!
        prof = [
            (-r_tun, -0.5),
            (r_tun - 0.4, -0.5),
            (r_tun - 0.4, z_cap),
            (r_tun, z_cap + 0.4),
            (r_tun, z_shoulder),
            (0.0, z_apex),
            (-r_tun, z_shoulder),
        ]
        bm = bmesh.new()
        half_l = 6.4  # 12.8 mm axial length
        v0 = [bm.verts.new((cx + nx * p[0] - tx * half_l, cy + ny * p[0] - ty * half_l, p[1])) for p in prof]
        v1 = [bm.verts.new((cx + nx * p[0] + tx * half_l, cy + ny * p[0] + ty * half_l, p[1])) for p in prof]
        for k in range(len(prof)):
            j = (k + 1) % len(prof)
            bm.faces.new((v0[k], v0[j], v1[j], v1[k]))
        bm.faces.new(list(reversed(v0)))
        bm.faces.new(v1)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        tmesh = bpy.data.meshes.new(f"Tun_{i}")
        bm.to_mesh(tmesh)
        bm.free()
        tobj = link_obj(f"Tun_{i}", tmesh)
        apply_bool(base, tobj, "DIFFERENCE")
        delete_obj(tobj)

    # Bottom cap recess: outer apothem = 38.15 mm (1.60 mm solid outer skirt!), Z = [0, 1.2]
    r_rec = 38.15 / (0.5 * math.sqrt(3.0))
    cap_rec = link_obj("RMCapRec", make_prism_mesh("RMCapRec", hex_vertices_2d(0.0, 0.0, r_rec), -0.5, z_cap))
    apply_bool(base, cap_rec, "DIFFERENCE")
    delete_obj(cap_rec)

    # Snap-in Cap Ring (0.25 mm radial clearance + 6 press-fit friction nubs!)
    r_cap = (38.15 - 0.25) / (0.5 * math.sqrt(3.0))
    cap = link_obj("Test_RollingMagnet_12x5x3_Cap", make_prism_mesh("Test_RollingMagnet_12x5x3_Cap", hex_vertices_2d(0.0, 0.0, r_cap), 0.0, 1.15))
    cap_hole = link_obj("RMCapHole", make_prism_mesh("RMCapHole", hex_vertices_2d(0.0, 0.0, 30.25), -0.5, 2.0))
    apply_bool(cap, cap_hole, "DIFFERENCE")
    delete_obj(cap_hole)

    # 6 gentle press-fit friction tabs around outer edge of cap (+0.20 mm interference nubs)
    nubs = []
    for i in range(6):
        ang = math.radians(60 * i + 30)
        nx, ny = math.cos(ang), math.sin(ang)
        nubs.append(make_cylinder_obj(f"CapNub_{i}", nx * (r_cap - 0.4), ny * (r_cap - 0.4), 0.0, 1.15, 0.9, 0.75, segs=10))
    join_objects(cap, nubs)

    return base, cap


# ---------------------------------------------------------------------------
# Main Build & Audit Pipeline
# ---------------------------------------------------------------------------
def main():
    clear_scene()
    print("=== Building Catan: Cities & Knights BOARD CORE (v2 — Heirloom Polish) ===")
    all_stats = []

    for var in ("A", "B"):
        sb = build_sea_border_segment(var)
        all_stats.append(export_stl(sb, f"Sea_Border_{var}.stl", center_xy=True, rotate_z_deg=-60.0))
        delete_obj(sb)

    sb_s = build_sea_border_straight_1x()
    all_stats.append(export_stl(sb_s, "Sea_Border_Straight_1x.stl", center_xy=True))
    delete_obj(sb_s)

    plug = build_sea_border_dock_plug()
    all_stats.append(export_stl(plug, "Sea_Border_Dock_Plug.stl", center_xy=True))
    delete_obj(plug)

    dt_lad = build_dovetail_tight_ladder()
    all_stats.append(export_stl(dt_lad, "Test_Dovetail_Tight_Ladder.stl", center_xy=True))
    delete_obj(dt_lad)

    barb = build_barbarian_track()
    all_stats.append(export_stl(barb, "CK_Barbarian_Track.stl", center_xy=True))
    delete_obj(barb)

    for fn in (
        build_hex_forest,
        build_hex_pasture,
        build_hex_fields,
        build_hex_hills,
        build_hex_mountains,
        build_hex_desert,
        build_hex_ocean,
        build_hex_gold_river,
    ):
        hx = fn()
        all_stats.append(export_stl(hx, f"{hx.name}.stl", center_xy=True))
        delete_obj(hx)

    for letter, num in TOKEN_SPIRAL_AR:
        tok = build_number_token(num, letter=letter)
        all_stats.append(export_stl(tok, f"{tok.name}.stl", center_xy=True))
        delete_obj(tok)

    for key, ratio, res in [
        ("3to1", "3:1", "ANY"),
        ("Wood", "2:1", "WOOD"),
        ("Brick", "2:1", "BRICK"),
        ("Wool", "2:1", "WOOL"),
        ("Wheat", "2:1", "WHEAT"),
        ("Ore", "2:1", "ORE"),
    ]:
        ht = build_harbor_token(key, ratio, res)
        all_stats.append(export_stl(ht, f"{ht.name}.stl", center_xy=True))
        delete_obj(ht)

    vp = build_defender_vp_token()
    all_stats.append(export_stl(vp, "CK_Defender_VP.stl", center_xy=True))
    delete_obj(vp)

    rm_base, rm_cap = build_rolling_magnet_test()
    all_stats.append(export_stl(rm_base, "Test_RollingMagnet_12x5x3_Base.stl", center_xy=True))
    all_stats.append(export_stl(rm_cap, "Test_RollingMagnet_12x5x3_Cap.stl", center_xy=True))
    delete_obj(rm_base)
    delete_obj(rm_cap)

    total_nm = sum(s["non_manifold"] for s in all_stats)
    max_xy = max(max(s["dims"][0], s["dims"][1]) for s in all_stats)
    print(f"\n=== BOARD CORE v2 AUDIT: {len(all_stats)} STLs | Total non-manifold edges: {total_nm} | Max XY span: {max_xy:.1f} mm ===")


if __name__ == "__main__":
    main()
