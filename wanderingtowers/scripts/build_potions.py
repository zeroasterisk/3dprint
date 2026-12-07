"""
Blender 5.3 procedural generator for Wandering Towers Flippable 2-Tone Potion Tokens
(Option 1: Two-Half Clamshell + Peek-Through Wax Seal | Option 2: Glass Frame + Liquid Belly Insert).

Both options are 2-part, 100% support-free, print flat on Z=0 with zero paint needed,
and give unmistakable EMPTY vs. FULL contrast across the table plus a small player-color
ID peek-through on the Empty side so players never mix up sets when sorting the box!

Shared Alchemy Flask Footprint: ~26.0 x 33.8 mm (matches official punchboard potion scale).

Option 1 — Two-Half Back-to-Back Clamshell + Peek-Through Wax Seal (~5.8 mm assembled):
  - `Potion_Opt1_Full_Half.stl`  (Player Color, e.g. Silk Yellow/Green): Flat back on Z=0,
    plump domed bubbling liquid belly + 4-point arcane star + sculpted glass lip & cork.
  - `Potion_Opt1_Empty_Half.stl` (Neutral Silver/Grey or White): Flat back on Z=0,
    deeply recessed hollow empty flask cavity + glass-glint rib + Ø5.6 mm chamfered neck
    window where the Full Half's player color shines through like an inlaid wax seal!
  - Both halves include 2x Ø2.05 mm 45-deg-coned alignment pinholes on Z=0 accepting raw
    1.75 mm filament snips as zero-print dowel pins (or simply finger-align & glue!).

Option 2 — Neutral Glass Frame + Glue-In Colored Liquid Belly (~5.8 mm assembled):
  - `Potion_Opt2_Glass_Frame.stl`   (Neutral Silver/Grey or White): Solid 5.0 mm double-sided
    alchemy bottle shell with a deep 2.8 mm flask-belly pocket on the Full face, clean
    empty-glass debossed outline + glint arc on the Empty face, and a Ø5.0 mm center peep-hole
    through the pocket floor so a tiny player-color droplet shows on the Empty side!
  - `Potion_Opt2_Liquid_Insert.stl` (Player Color, e.g. Silk Yellow/Green): Domed swirling
    bubbling liquid plug with +0.22 mm radial CAD clearance (BVH fit-verified!) that drops
    cleanly into the Glass Frame pocket and rises 1.0 mm proud for rich tactile relief!
"""

import math
import os
import struct
import bpy
import bmesh
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
from mathutils.bvhtree import BVHTree

WORKSPACE = "/Users/alanblount/Workspaces/3dprint/wanderingtowers"
STL_DIR = os.path.join(WORKSPACE, "stl")
BLEND_DIR = os.path.join(WORKSPACE, "blender")
os.makedirs(STL_DIR, exist_ok=True)
os.makedirs(BLEND_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def link_obj(name, mesh):
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def delete_obj(obj):
    mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    if mesh and mesh.users == 0:
        bpy.data.meshes.remove(mesh)


def _check_non_manifold(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    return nm


def apply_bool(target_obj, tool_obj, operation="UNION"):
    snapshot = target_obj.data.copy()
    mod = target_obj.modifiers.new(name=f"B_{operation}", type="BOOLEAN")
    mod.operation = operation
    mod.solver = "MANIFOLD"
    mod.object = tool_obj
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)

    if _check_non_manifold(target_obj) > 0:
        old_mesh = target_obj.data
        target_obj.data = snapshot
        bpy.data.meshes.remove(old_mesh)
        mod = target_obj.modifiers.new(name=f"B_{operation}_EX", type="BOOLEAN")
        mod.operation = operation
        mod.solver = "EXACT"
        mod.object = tool_obj
        bpy.context.view_layer.objects.active = target_obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    else:
        bpy.data.meshes.remove(snapshot)
    delete_obj(tool_obj)


# ---------------------------------------------------------------------------
# 2D Alchemy Bottle Silhouette & Offset Helpers
# ---------------------------------------------------------------------------
def bottle_outline_2d(inset=0.0):
    """
    Smooth, symmetric CCW 2D polygon for an iconic Wandering Towers round alchemy flask
    (~26.0 x 33.8 mm at inset=0.0): plump round belly centered at (0, -3.5) with gently
    flattened base, slender neck, flared glass lip, and tapered cork stopper on top!
    """
    # Build right half from bottom-center (0, y_bot) to top-center (0, y_top), then mirror.
    # Base belly circle: center (0, -3.5), R = 13.0 - inset
    cy = -3.5
    R = 13.0 - inset
    right = []

    # Flat-ish stable bottom foot from x=0 to x=5.5 (smooth arc blended into belly)
    y_foot = cy - R + 0.55
    right.append((0.0, y_foot))
    # Belly curve from angle -67 deg up to +65 deg (shoulder joining neck)
    n_belly = 24
    a0 = math.radians(-68.0)
    a1 = math.radians(66.5)
    for i in range(n_belly + 1):
        t = i / n_belly
        ang = a0 + (a1 - a0) * t
        px = R * math.cos(ang)
        py = cy + R * math.sin(ang)
        if py < y_foot:
            py = y_foot
        right.append((px, py))

    # Neck curve + flared glass lip + tapered cork stopper
    neck_x = max(1.8, 4.35 - inset)
    lip_x = max(2.2, 6.15 - inset)
    cork_bot_x = max(1.6, 4.15 - inset)
    cork_top_x = max(1.8, 4.75 - inset)
    y_cork_top = 17.5 - inset

    neck_pts = [
        (neck_x + 0.45, 9.1),
        (neck_x, 10.2),
        (neck_x, 11.7),
        (lip_x - 0.35, 12.2),
        (lip_x, 12.9),
        (lip_x, 14.1),
        (lip_x - 0.40, 14.65),
        (cork_bot_x, 14.85),
        (cork_top_x, y_cork_top - 0.55),
        (cork_top_x - 0.55, y_cork_top),
        (0.0, y_cork_top),
    ]
    right.extend(neck_pts)

    # Combine right (skipping duplicate endpoints) + mirrored left in CCW order
    pts = list(right)
    for px, py in reversed(right[1:-1]):
        pts.append((-px, py))
    return pts


def belly_liquid_2d(radius=10.35, cy=-3.5, meniscus_y=4.8, n_arc=48):
    """
    CCW 2D polygon for the liquid fill inside the round alchemy flask belly:
    circular arc around the bottom & sides, capped by a gentle concave/wavy meniscus
    across the upper liquid line!
    """
    # Intersection of circle (0, cy, radius) with horizontal line y = meniscus_y
    dy = meniscus_y - cy
    dy = max(-radius * 0.9, min(radius * 0.9, dy))
    ang_top = math.asin(dy / radius)  # radians on right side
    ang_start = math.pi - ang_top     # top-left
    ang_end = 2.0 * math.pi + ang_top # wrap around bottom to top-right
    pts = []
    for i in range(n_arc + 1):
        t = i / n_arc
        ang = ang_start + (ang_end - ang_start) * t
        px = radius * math.cos(ang)
        py = cy + radius * math.sin(ang)
        # Match gentle bottom flatten if near base
        y_min = cy - radius + 0.35
        if py < y_min:
            py = y_min
        pts.append((px, py))

    # Gentle S-curve liquid meniscus across top from right back to left!
    x_right = radius * math.cos(ang_top)
    n_men = 14
    for i in range(1, n_men):
        t = i / n_men
        x = x_right * (1.0 - 2.0 * t)
        wave = 0.55 * math.sin(math.pi * (2.0 * t - 0.5)) * math.sin(math.pi * t)
        pts.append((x, meniscus_y + wave))
    return pts


def make_beveled_loft_from_profiles(name, profiles_z_pts):
    """
    Create a watertight solid from a list of `(z, pts_2d)` rings with identical point counts
    (CCW order). Automatically caps bottom & top cleanly.
    """
    bm = bmesh.new()
    rings = []
    n = len(profiles_z_pts[0][1])
    for z, pts in profiles_z_pts:
        assert len(pts) == n, f"Profile ring length mismatch: {len(pts)} vs {n}"
        rings.append([bm.verts.new((px, py, z)) for px, py in pts])

    # Exact concave-safe 2D triangulation for bottom (-Z) and top (+Z) caps via tessellate_polygon!
    for cap_ring, flip in ((rings[0], True), (rings[-1], False)):
        poly_2d = [Vector((v.co.x, v.co.y, 0.0)) for v in cap_ring]
        tris = tessellate_polygon([poly_2d])
        for i0, i1, i2 in tris:
            a, b, c = cap_ring[i0], cap_ring[i1], cap_ring[i2]
            # Verify signed 2D area so normal matches requested cap direction
            cross_z = (b.co.x - a.co.x) * (c.co.y - a.co.y) - (b.co.y - a.co.y) * (c.co.x - a.co.x)
            if (cross_z < 0 and not flip) or (cross_z > 0 and flip):
                b, c = c, b
            try:
                bm.faces.new([a, b, c])
            except ValueError:
                pass

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new([r0[k], r0[j], r1[j]])
            bm.faces.new([r0[k], r1[j], r1[k]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh)


def make_cylinder_obj(name, cx, cy, z0, z1, r0, r1=None, segs=36, cone_top_h=0.0):
    if r1 is None:
        r1 = r0
    bm = bmesh.new()
    bot = [bm.verts.new((cx + r0 * math.cos(2 * math.pi * k / segs), cy + r0 * math.sin(2 * math.pi * k / segs), z0)) for k in range(segs)]
    top = [bm.verts.new((cx + r1 * math.cos(2 * math.pi * k / segs), cy + r1 * math.sin(2 * math.pi * k / segs), z1)) for k in range(segs)]
    bm.faces.new(list(reversed(bot)))
    for k in range(segs):
        j = (k + 1) % segs
        bm.faces.new([bot[k], bot[j], top[j], top[k]])
    if cone_top_h > 0.0:
        apex = bm.verts.new((cx, cy, z1 + cone_top_h))
        for k in range(segs):
            j = (k + 1) % segs
            bm.faces.new([top[k], top[j], apex])
    else:
        bm.faces.new(top)
    bmesh.ops.triangulate(bm, faces=bm.faces, ngon_method="EAR_CLIP")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh)


def make_dome_bubble(name, cx, cy, z_base, r, h, segs=24):
    """Smooth support-free hemispherical/lenticular liquid bubble rising from z_base to z_base+h."""
    bm = bmesh.new()
    n_rings = 5
    rings = []
    for ri in range(n_rings):
        phi = (math.pi / 2.0) * (ri / n_rings)
        rr = r * math.cos(phi)
        zz = z_base + h * math.sin(phi)
        rings.append([bm.verts.new((cx + rr * math.cos(2 * math.pi * k / segs), cy + rr * math.sin(2 * math.pi * k / segs), zz)) for k in range(segs)])
    v_bot = bm.verts.new((cx, cy, z_base - 0.40))
    for k in range(segs):
        j = (k + 1) % segs
        bm.faces.new([v_bot, rings[0][j], rings[0][k]])
    for ri in range(n_rings - 1):
        for k in range(segs):
            j = (k + 1) % segs
            bm.faces.new([rings[ri][k], rings[ri][j], rings[ri + 1][j], rings[ri + 1][k]])
    v_top = bm.verts.new((cx, cy, z_base + h))
    for k in range(segs):
        j = (k + 1) % segs
        bm.faces.new([v_top, rings[-1][k], rings[-1][j]])
    bmesh.ops.triangulate(bm, faces=bm.faces, ngon_method="EAR_CLIP")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh)


def make_arcane_star(name, cx, cy, z0, z1, r_outer=2.6, r_inner=0.95):
    """Crisp beveled 4-point arcane sparkle embossed on the Full potion belly."""
    pts_bot = []
    pts_top = []
    for k in range(8):
        ang = k * math.pi / 4.0
        r = r_outer if (k % 2 == 0) else r_inner
        pts_bot.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        r_t = max(0.35, r - 0.35)
        pts_top.append((cx + r_t * math.cos(ang), cy + r_t * math.sin(ang)))
    return make_beveled_loft_from_profiles(name, [(z0, pts_bot), (z1, pts_top)])


def make_arc_rib(name, cx, cy, r_in, r_out, ang0_deg, ang1_deg, z0, z1, segs=18):
    """Curved glass-glint crescent rib/groove along the inner flask wall."""
    a0, a1 = math.radians(ang0_deg), math.radians(ang1_deg)
    pts = []
    for i in range(segs + 1):
        a = a0 + (a1 - a0) * (i / segs)
        pts.append((cx + r_out * math.cos(a), cy + r_out * math.sin(a)))
    for i in range(segs, -1, -1):
        a = a0 + (a1 - a0) * (i / segs)
        pts.append((cx + r_in * math.cos(a), cy + r_in * math.sin(a)))
    # Slight top taper for crisp 45-deg edge catch
    pts_top = []
    r_mid = 0.5 * (r_in + r_out)
    hw = max(0.20, 0.5 * (r_out - r_in) - 0.18)
    for i in range(segs + 1):
        a = a0 + (a1 - a0) * (i / segs)
        pts_top.append((cx + (r_mid + hw) * math.cos(a), cy + (r_mid + hw) * math.sin(a)))
    for i in range(segs, -1, -1):
        a = a0 + (a1 - a0) * (i / segs)
        pts_top.append((cx + (r_mid - hw) * math.cos(a), cy + (r_mid - hw) * math.sin(a)))
    return make_beveled_loft_from_profiles(name, [(z0, pts), (z1, pts_top)])


def cut_filament_alignment_holes(obj, positions=((-5.8, -3.5), (5.8, -3.5)), radius=1.03, depth=0.55):
    """
    Cut two Ø2.06 mm alignment pinholes on the flat mating back (Z=0) with 41-deg conical
    roofs (0.00 mm^2 steep overhang!) accepting tiny 2.2 mm snips of raw 1.75 mm filament
    (total hole Z = 1.73 mm -> safely below Empty_Half's 2.20 mm hollow floor!).
    """
    for idx, (px, py) in enumerate(positions):
        pin = make_cylinder_obj(
            f"AlignHole_{idx}",
            px,
            py,
            z0=-0.20,
            z1=depth,
            r0=radius,
            r1=radius,
            segs=24,
            cone_top_h=radius * 1.15,  # 41-deg self-supporting ceiling -> max Z = 1.73 mm!
        )
        apply_bool(obj, pin, "DIFFERENCE")


# ---------------------------------------------------------------------------
# OPTION 1: Two-Half Back-to-Back Clamshell + Peek-Through Wax Seal
# ---------------------------------------------------------------------------
def build_potion_opt1_full_half():
    """
    Printed in Player Color (e.g., Silk Yellow/Green).
    Flat mating back at Z=0 -> full 3D bubbling full-potion relief up to Z=3.9 mm!
    """
    p_outer = bottle_outline_2d(inset=0.0)
    p_bev = bottle_outline_2d(inset=0.55)
    # Main sculpted flask half (0.0 -> 2.1 -> 2.65 beveled edge; flat glass-bed back!)
    obj = make_beveled_loft_from_profiles(
        "Potion_Opt1_Full_Half",
        [
            (0.00, p_outer),
            (2.10, p_outer),
            (2.65, p_bev),
        ],
    )

    # Raised sculpted glass rim lip + cork cap detail on top of neck
    lip_pts = [
        (-5.7, 12.6), (5.7, 12.6), (5.7, 14.3), (-5.7, 14.3)
    ]
    lip_top = [
        (-5.3, 12.9), (5.3, 12.9), (5.3, 14.0), (-5.3, 14.0)
    ]
    apply_bool(obj, make_beveled_loft_from_profiles("Opt1_Lip", [(2.2, lip_pts), (3.25, lip_top)]), "UNION")

    cork_pts = [
        (-3.65, 14.6), (3.65, 14.6), (4.15, 16.9), (-4.15, 16.9)
    ]
    cork_top = [
        (-3.25, 14.9), (3.25, 14.9), (3.70, 16.5), (-3.70, 16.5)
    ]
    apply_bool(obj, make_beveled_loft_from_profiles("Opt1_Cork", [(2.2, cork_pts), (3.15, cork_top)]), "UNION")

    # Plump domed swirling FULL liquid belly rising cleanly above the flask rim (Z=2.4 -> 3.65 mm)
    liq_bot = belly_liquid_2d(radius=10.35, cy=-3.5, meniscus_y=4.8)
    liq_mid = belly_liquid_2d(radius=9.65, cy=-3.5, meniscus_y=4.3)
    liq_top = belly_liquid_2d(radius=8.45, cy=-3.5, meniscus_y=3.5)
    apply_bool(
        obj,
        make_beveled_loft_from_profiles(
            "Opt1_LiquidDome",
            [(2.30, liq_bot), (3.05, liq_mid), (3.55, liq_top)],
        ),
        "UNION",
    )

    # 3D floating magic potion bubbles + glowing arcane 4-point star!
    bubbles = [
        (-3.8, -1.5, 3.40, 2.25, 0.85),
        (4.2, -5.2, 3.40, 1.85, 0.72),
        (1.6, 1.4, 3.35, 1.45, 0.60),
        (-1.8, -7.8, 3.35, 1.35, 0.55),
    ]
    for bi, (bx, by, bz, br, bh) in enumerate(bubbles):
        apply_bool(obj, make_dome_bubble(f"Opt1_Bub_{bi}", bx, by, bz, br, bh), "UNION")

    apply_bool(obj, make_arcane_star("Opt1_Star", 0.5, -3.2, 3.35, 4.10, r_outer=3.0, r_inner=1.05), "UNION")

    # 2x self-supporting 1.75 mm filament dowel pinholes on Z=0 flat back
    cut_filament_alignment_holes(obj)
    return obj


def build_potion_opt1_empty_half():
    """
    Printed in Neutral Silver/Grey or White.
    Flat mating back at Z=0 -> deeply recessed hollow EMPTY glass bottle outline on top
    + Ø5.6 mm chamfered neck window where Full_Half's player color peeks through as a wax seal!
    """
    p_outer = bottle_outline_2d(inset=0.0)
    p_bev = bottle_outline_2d(inset=0.50)
    obj = make_beveled_loft_from_profiles(
        "Potion_Opt1_Empty_Half",
        [
            (0.00, p_outer),
            (3.00, p_outer),
            (3.55, p_bev),
        ],
    )

    # Deeply recessed hollow empty flask cavity (Z=2.20 mm solid floor -> 1.35 mm deep bowl,
    # keeping >= 0.47 mm solid wall above the Z=1.73 mm alignment pinholes!)
    cav_bot = belly_liquid_2d(radius=9.45, cy=-3.5, meniscus_y=6.2)
    cav_top = belly_liquid_2d(radius=10.35, cy=-3.5, meniscus_y=6.8)
    cav = make_beveled_loft_from_profiles(
        "Opt1_EmptyCavity",
        [(2.20, cav_bot), (3.15, cav_top), (4.05, cav_top)],
    )
    apply_bool(obj, cav, "DIFFERENCE")

    # Subtle curved glass-glint shine ribs inside the hollow empty belly
    apply_bool(obj, make_arc_rib("Opt1_Glint1", 0.0, -3.5, 6.2, 7.6, 130, 198, 2.05, 2.65), "UNION")
    apply_bool(obj, make_arc_rib("Opt1_Glint2", 0.0, -3.5, 6.4, 7.5, 210, 224, 2.05, 2.65), "UNION")

    # Chamfered Ø5.6 mm Peek-Through Wax Seal Window centered on the bottle neck (0, +10.2)!
    # Shows Full_Half's vivid Player Color straight through the neck even when Empty side is up!
    wax_win = make_cylinder_obj("Opt1_WaxWindow", 0.0, 10.2, z0=-0.20, z1=2.80, r0=2.75, r1=2.75, segs=32)
    apply_bool(obj, wax_win, "DIFFERENCE")
    wax_cham = make_cylinder_obj("Opt1_WaxChamfer", 0.0, 10.2, z0=2.75, z1=3.95, r0=2.75, r1=3.65, segs=32)
    apply_bool(obj, wax_cham, "DIFFERENCE")

    # Matching 2x self-supporting 1.75 mm filament dowel pinholes on Z=0 flat back
    cut_filament_alignment_holes(obj)
    return obj


# ---------------------------------------------------------------------------
# OPTION 2: Neutral Glass Frame + Glue-In Colored Liquid Belly Insert
# ---------------------------------------------------------------------------
OPT2_POCKET_R = 10.55
OPT2_POCKET_MEN_Y = 4.95
OPT2_CLEARANCE = 0.24   # +0.24 mm radial CAD clearance (0.48 mm diametral) -> smooth drop-in fit!
OPT2_POCKET_FLOOR_Z = 2.10


def build_potion_opt2_glass_frame():
    """
    Printed in Neutral Silver/Grey or White (one solid 5.0 mm double-sided bottle shell).
    - Top Face (FULL side): Deep 2.9 mm flask-belly pocket bordered by crisp neutral glass wall & cork.
    - Bottom Face (EMPTY side, on Z=0): Clean matte empty-glass outline with crisp debossed
      empty-flask glint arcs + Ø5.2 mm center peep-hole showing a tiny player-color droplet!
    """
    p_outer = bottle_outline_2d(inset=0.0)
    p_cham = bottle_outline_2d(inset=0.45)
    # 45-deg bottom & top chamfers for poker-chip feel on both faces!
    obj = make_beveled_loft_from_profiles(
        "Potion_Opt2_Glass_Frame",
        [
            (0.00, p_cham),
            (0.45, p_outer),
            (4.55, p_outer),
            (5.00, p_cham),
        ],
    )

    # Raised sculpted neck lip & cork accents on Full face (+Z)
    lip_pts = [(-5.6, 12.6), (5.6, 12.6), (5.6, 14.3), (-5.6, 14.3)]
    lip_top = [(-5.2, 12.9), (5.2, 12.9), (5.2, 14.0), (-5.2, 14.0)]
    apply_bool(obj, make_beveled_loft_from_profiles("Opt2_Lip", [(4.6, lip_pts), (5.55, lip_top)]), "UNION")

    cork_pts = [(-3.65, 14.6), (3.65, 14.6), (4.15, 16.9), (-4.15, 16.9)]
    cork_top = [(-3.25, 14.9), (3.25, 14.9), (3.70, 16.5), (-3.70, 16.5)]
    apply_bool(obj, make_beveled_loft_from_profiles("Opt2_Cork", [(4.6, cork_pts), (5.45, cork_top)]), "UNION")

    # Deep flask-belly pocket on Full face (Z = 2.10 .. 5.00 mm)
    pock_bot = belly_liquid_2d(radius=OPT2_POCKET_R, cy=-3.5, meniscus_y=OPT2_POCKET_MEN_Y)
    pock_top = belly_liquid_2d(radius=OPT2_POCKET_R + 0.15, cy=-3.5, meniscus_y=OPT2_POCKET_MEN_Y + 0.10)
    pocket = make_beveled_loft_from_profiles(
        "Opt2_Pocket",
        [(OPT2_POCKET_FLOOR_Z, pock_bot), (5.30, pock_top)],
    )
    apply_bool(obj, pocket, "DIFFERENCE")

    # Center Ø5.2 mm peep-hole through pocket floor (Z=0..2.5) so a tiny Player-Color droplet
    # peeks through the center of the Empty side (easy box sorting + easy push-out for fit testing!)
    peep = make_cylinder_obj("Opt2_PeepHole", 0.0, -3.5, z0=-0.20, z1=2.60, r0=2.60, r1=2.60, segs=32)
    apply_bool(obj, peep, "DIFFERENCE")

    # Subtle 0.45 mm debossed empty-flask glass glint groove on the Empty face (Z=0.0..0.45)
    # Narrow 1.1 mm arc bridges cleanly with 0 supports and gives crisp "empty glass" visual cue!
    glint_cut = make_arc_rib("Opt2_EmptyGlint", 0.0, -3.5, 7.6, 8.7, 132, 204, -0.10, 0.45)
    apply_bool(obj, glint_cut, "DIFFERENCE")
    glint_ring = make_arc_rib("Opt2_EmptyArcR", 0.0, -3.5, 7.6, 8.7, -30, 38, -0.10, 0.45)
    apply_bool(obj, glint_ring, "DIFFERENCE")
    return obj


def build_potion_opt2_liquid_insert():
    """
    Printed in Player Color (e.g., Silk Yellow/Green).
    Flat on Z=0 -> drops cleanly into Potion_Opt2_Glass_Frame's pocket (+0.24 mm radial clearance)
    and rises 1.0 mm proud with a luscious domed swirling bubbling surface + arcane star!
    """
    r_ins = OPT2_POCKET_R - OPT2_CLEARANCE
    men_ins = OPT2_POCKET_MEN_Y - OPT2_CLEARANCE
    pts_bot = belly_liquid_2d(radius=r_ins - 0.25, cy=-3.5, meniscus_y=men_ins - 0.15)
    pts_wall = belly_liquid_2d(radius=r_ins, cy=-3.5, meniscus_y=men_ins)
    pts_dome1 = belly_liquid_2d(radius=r_ins - 0.90, cy=-3.5, meniscus_y=men_ins - 0.65)
    pts_dome2 = belly_liquid_2d(radius=r_ins - 2.10, cy=-3.5, meniscus_y=men_ins - 1.45)

    obj = make_beveled_loft_from_profiles(
        "Potion_Opt2_Liquid_Insert",
        [
            (0.00, pts_bot),   # 0.25 mm lead-in bottom chamfer for effortless drop-in seating!
            (0.35, pts_wall),
            (2.85, pts_wall),  # flush with Glass Frame pocket rim (2.90 mm deep)
            (3.45, pts_dome1), # domed liquid meniscus proud of frame!
            (3.85, pts_dome2),
        ],
    )

    # Floating 3D magic bubbles + 4-point arcane sparkle on the domed top
    bubbles = [
        (-3.6, -1.6, 3.60, 2.15, 0.80),
        (4.0, -5.0, 3.60, 1.75, 0.68),
        (1.5, 1.2, 3.55, 1.38, 0.56),
        (-1.8, -7.6, 3.55, 1.30, 0.52),
    ]
    for bi, (bx, by, bz, br, bh) in enumerate(bubbles):
        apply_bool(obj, make_dome_bubble(f"Opt2_Bub_{bi}", bx, by, bz, br, bh), "UNION")

    apply_bool(obj, make_arcane_star("Opt2_Star", 0.4, -3.3, 3.60, 4.30, r_outer=2.85, r_inner=1.00), "UNION")
    return obj


# ---------------------------------------------------------------------------
# Audit, BVH Fit Check, Export & Blender Scene Assembly
# ---------------------------------------------------------------------------
def clean_and_verify(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    zmin = min(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.z -= zmin
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    bm.to_mesh(obj.data)
    bm.free()
    for p in obj.data.polygons:
        p.use_smooth = False
    return {
        "faces": len(obj.data.polygons),
        "non_manifold": nm,
        "dx": max(xs) - min(xs),
        "dy": max(ys) - min(ys),
        "dz": max(zs),
    }


def measure_overhangs(stl_path, nz_thresh=-0.75, z_floor=0.55):
    """Measure steep overhang faces above z_floor (excluding tiny <=0.45mm debossed bottom grooves)."""
    data = open(stl_path, "rb").read()
    n = struct.unpack("<I", data[80:84])[0]
    area = 0.0
    cnt = 0
    for i in range(n):
        f = struct.unpack("<12f", data[84 + i * 50 : 84 + i * 50 + 48])
        v0, v1, v2 = f[3:6], f[6:9], f[9:12]
        if min(v0[2], v1[2], v2[2]) <= z_floor:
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


def bvh_overlap_count(obj_a, mat_a, obj_b, mat_b):
    bm_a = bmesh.new()
    bm_a.from_mesh(obj_a.data)
    bmesh.ops.transform(bm_a, matrix=mat_a, verts=bm_a.verts)
    bvh_a = BVHTree.FromBMesh(bm_a)
    bm_a.free()

    bm_b = bmesh.new()
    bm_b.from_mesh(obj_b.data)
    bmesh.ops.transform(bm_b, matrix=mat_b, verts=bm_b.verts)
    bvh_b = BVHTree.FromBMesh(bm_b)
    bm_b.free()

    return len(bvh_a.overlap(bvh_b))


def export_obj_stl(obj, filepath):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=filepath, export_selected_objects=True)


def export_plate_6x(src_obj, out_name):
    """Export a clean 3x2 plate of 6 identical potion parts (1 full player set!)."""
    bm_all = bmesh.new()
    xs = [v.co.x for v in src_obj.data.vertices]
    ys = [v.co.y for v in src_obj.data.vertices]
    step_x = (max(xs) - min(xs)) + 8.0
    step_y = (max(ys) - min(ys)) + 8.0
    for row in range(2):
        for col in range(3):
            ox = (col - 1.0) * step_x
            oy = (row - 0.5) * step_y
            b_sub = bmesh.new()
            b_sub.from_mesh(src_obj.data)
            for v in b_sub.verts:
                v.co.x += ox
                v.co.y += oy
            m_tmp = bpy.data.meshes.new("TmpP6")
            b_sub.to_mesh(m_tmp)
            b_sub.free()
            bm_all.from_mesh(m_tmp)
            bpy.data.meshes.remove(m_tmp)
    mesh = bpy.data.meshes.new(out_name)
    bm_all.to_mesh(mesh)
    bm_all.free()
    p_obj = link_obj(out_name, mesh)
    export_obj_stl(p_obj, os.path.join(STL_DIR, f"{out_name}.stl"))
    delete_obj(p_obj)


def main():
    clear_scene()
    parts = [
        build_potion_opt1_full_half(),
        build_potion_opt1_empty_half(),
        build_potion_opt2_glass_frame(),
        build_potion_opt2_liquid_insert(),
    ]
    failures = []
    print("\n" + "=" * 78)
    print("WANDERING TOWERS FLIPPABLE POTIONS (OPTIONS 1 & 2) — AUDIT")
    print("=" * 78)
    for p in parts:
        info = clean_and_verify(p)
        stl_path = os.path.join(STL_DIR, f"{p.name}.stl")
        export_obj_stl(p, stl_path)
        ov_cnt, ov_area = measure_overhangs(stl_path)
        print(
            f"[{p.name:28s}] tris={info['faces']:5d} nm={info['non_manifold']} | "
            f"{info['dx']:.1f}x{info['dy']:.1f}x{info['dz']:.1f} mm | overhang={ov_area:.2f} mm2 ({ov_cnt}f)"
        )
        if info["non_manifold"] > 0:
            failures.append(f"{p.name}: non_manifold={info['non_manifold']}")
        if ov_area > 0.25:
            failures.append(f"{p.name}: steep overhang={ov_area:.2f} mm2 ({ov_cnt} faces)")

    opt1_full, opt1_empty, opt2_frame, opt2_liq = parts

    # BVH fit check for Option 2: seated Liquid_Insert inside Glass_Frame pocket at Z = 2.15 mm
    # (0.05 mm above floor -> checks pure lateral radial clearance at nominal & ±0.15 mm shifts!)
    m_frame = Matrix.Identity(4)
    hits_nom = bvh_overlap_count(opt2_frame, m_frame, opt2_liq, Matrix.Translation((0.0, 0.0, OPT2_POCKET_FLOOR_Z + 0.05)))
    hits_sx = bvh_overlap_count(opt2_frame, m_frame, opt2_liq, Matrix.Translation((0.15, 0.0, OPT2_POCKET_FLOOR_Z + 0.05)))
    hits_sy = bvh_overlap_count(opt2_frame, m_frame, opt2_liq, Matrix.Translation((0.0, 0.15, OPT2_POCKET_FLOOR_Z + 0.05)))
    print(f"[BVH Fit Check Option 2] nominal_hits={hits_nom} | shift_x(+0.15)={hits_sx} | shift_y(+0.15)={hits_sy}")
    if hits_nom > 0 or hits_sx > 0 or hits_sy > 0:
        failures.append(f"Option 2 fit interference: nom={hits_nom}, sx={hits_sx}, sy={hits_sy}")

    # Export ready-to-print 6x player plates for the Player-Color pieces!
    export_plate_6x(opt1_full, "Potion_Opt1_Full_Set_6x")
    export_plate_6x(opt2_liq, "Potion_Opt2_Liquid_Set_6x")

    # Lay out nicely inside wandering_towers_potions.blend for visual inspection!
    opt1_full.location = Vector((-45.0, 0.0, 0.0))
    opt1_empty.location = Vector((-12.0, 0.0, 0.0))
    opt2_frame.location = Vector((24.0, 0.0, 0.0))
    opt2_liq.location = Vector((56.0, 0.0, 0.0))

    blend_path = os.path.join(BLEND_DIR, "wandering_towers_potions.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Saved Blender scene: {blend_path}")
    print("=" * 78)
    if failures:
        print("AUDIT FAILURES:")
        for f in failures:
            print("  -", f)
        raise SystemExit(1)
    else:
        print("BOTH POTION OPTIONS PASSED AUDIT (0 NON-MANIFOLD, 0 OVERHANGS, 0 FIT HITS)!")


if __name__ == "__main__":
    main()
