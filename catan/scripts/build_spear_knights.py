"""
Catan: Cities & Knights — Ergonomic Spear-Knight Active Mechanic (Blender 5.3).

Designed around human table mechanics:
  1. CK_Knight_Active_Spear.stl (48.0 mm tall, universal Silk Gold, printed FLAT on Z=0):
     - Chunky 4.2 x 3.4 mm chamfered shaft (longitudinal grain -> unbreakable!)
     - Self-guiding dart-tapered butt (6 mm taper) for blind one-handed drop-in
     - Flared 6.8 mm crossguard collar that seats cleanly at the gauntlet funnel mouth
     - Broad 9.6 mm diamond spearhead + 12 mm swallowtail war-pennant (big 2-finger pinch tab,
       rises +19 to +28 mm ABOVE Knight helmets for instant cross-board readability!)
  2. CK_Knight_Lv1_Spear.stl / Lv2 / Lv3 (100% <= 45 deg support-free, wider Ø14.0 mm base):
     - Sculpted right-side vertical spear holster with 12 mm deep seated channel
     - Generous +0.35 mm/side clearance (4.9 x 4.1 mm bore) + wide 45 deg funnel mouth (7.5 x 6.7 mm)
     - Distinct Lv1/Lv2/Lv3 silhouettes + bold I / II / III front heater shields
  3. CK_Spear_Armory_Stand.stl (106 x 38 x 14.5 mm, holds 12x upright spears):
     - Medieval crenellated weapons rack with 12 funnel sockets (2x6 grid, 16 mm pitch)
     - Zero loose rolling spears on the table; instant visual pack-up check!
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
    make_loft_mesh,
    make_revolved_profile,
    _make_pointed_shield,
    _make_chamfered_bar,
)
from render_board_review import setup_cycles, make_mat, assign_mat, render_cam


def make_prism_obj(name, pts_2d, z0, z1, bevel_bottom=0.0, bevel_top=0.0):
    return link_obj(name, make_prism_mesh(name, pts_2d, z0, z1, bevel_bottom=bevel_bottom, bevel_top=bevel_top))


# ---------------------------------------------------------------------------
# Shared Dimensional Contract (Spear <-> Holster <-> Armory Rack)
# ---------------------------------------------------------------------------
SPEAR_LEN = 50.0          # Total spear length (mm) — 2-inch chunky lance, impossible to lose!
SHAFT_W = 3.6             # Shaft X width (mm) — sturdy 3.6 x 3.2 mm flat-printed core
SHAFT_T = 3.2             # Shaft Z thickness when lying flat (mm)
SOCKET_CLEAR = 0.35       # Generous per-side clearance for effortless Matte PLA slide-in
SOCK_W = SHAFT_W + 2 * SOCKET_CLEAR   # 4.30 mm
SOCK_T = SHAFT_T + 2 * SOCKET_CLEAR   # 3.90 mm
SOCK_DEPTH = 10.5         # Seated engagement depth (mm) — rock solid, hip-height holster!
HOLSTER_X = 7.7           # Center of right-side gauntlet holster (total X span ~18.5 mm!)
HOLSTER_Y = 0.7           # Slightly back of center so front shield stays unobstructed & zero knife-edge!
HOLSTER_Z_FLOOR = 2.0     # Solid 2.0 mm floor under spear butt -> low CoG!
HOLSTER_Z_TOP = HOLSTER_Z_FLOOR + SOCK_DEPTH  # 12.5 mm


def _chamfer_rect(hw, ht, ch=0.55):
    """8-vertex CCW chamfered rectangle centered at (0,0) for clean flat-bottomed extrusions."""
    c = min(ch, hw * 0.4, ht * 0.4)
    return [
        (-hw + c, -ht), (hw - c, -ht),
        (hw, -ht + c), (hw, ht - c),
        (hw - c, ht), (-hw + c, ht),
        (-hw, ht - c), (-hw, -ht + c),
    ]


def _flat_bottom_oct(hw, h_tot, ch_top=0.55):
    """8-vertex CCW cross-section lying FLAT on Z=0 (flat bottom at z=0, 45 deg chamfered top)."""
    c = min(ch_top, hw * 0.42, h_tot * 0.4)
    # Returned in (X, Z) coordinates for lofting along Y!
    return [
        (-hw, 0.0), (hw, 0.0),
        (hw, h_tot - c), (hw - c, h_tot),
        (-hw + c, h_tot), (-hw, h_tot - c),
    ]


def _make_y_loft(name, sections_y_xz):
    """Loft closed 2D (X, Z) loops along the Y axis into a watertight bmesh object."""
    bm = bmesh.new()
    rings = []
    for y_val, pts_xz in sections_y_xz:
        ring = [bm.verts.new((px, y_val, pz)) for (px, pz) in pts_xz]
        rings.append(ring)
    n = len(rings[0])
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh)


# ---------------------------------------------------------------------------
# 1. Chunky Ergonomic Active Spear + Swallowtail War-Pennant (Prints FLAT!)
# ---------------------------------------------------------------------------
def build_active_spear():
    """
    50.0 mm chunky universal Silk Gold war-spear printed FLAT on Z=0:
      - Y = 0..5.5 mm: self-guiding dart taper (blunt tip -> full 4.0 x 3.4 mm shaft)
      - Y = 5.5..12.0 mm: seated shaft inside Knight/Armory funnel socket
      - Y = 12.0..14.8 mm: flared 6.2 mm grip crossguard collar (tactile stop at holster rim)
      - Y = 14.8..36.5 mm: sturdy exposed shaft
      - Y = 27.5..38.8 mm (+X side): chunky 2.6 mm swallowtail war-pennant extending to X=+13.0 mm
        (huge 2-finger pinch tab; sits at world Z=29.5..40.8 mm -> clears ALL Lv1/Lv2/Lv3 helmets
        even if dropped in 180 deg backwards!)
      - Y = 36.5..50.0 mm: broad 9.4 mm leaf-shaped diamond spearhead (child-safe blunt tip)
    """
    hw = SHAFT_W * 0.5  # 2.0
    ht = SHAFT_T        # 3.4

    # Main continuous lofted spear body along Y (0 -> 50.0 mm), flat bottom at Z=0!
    sections = [
        (0.0,  _flat_bottom_oct(1.00, 2.0, 0.38)),   # Blunt self-guiding dart-taper butt tip
        (1.2,  _flat_bottom_oct(1.35, 2.5, 0.42)),
        (5.0,  _flat_bottom_oct(hw,   ht,  0.50)),   # Full 3.6 x 3.2 mm shaft enters socket cleanly
        (10.3, _flat_bottom_oct(hw,   ht,  0.50)),   # Top of seated zone (matches 10.5 mm depth)
        (11.1, _flat_bottom_oct(2.7,  3.8, 0.60)),   # Flared crossguard collar (5.4 mm wide tactile stop)
        (12.6, _flat_bottom_oct(2.7,  3.8, 0.60)),
        (13.5, _flat_bottom_oct(hw,   ht,  0.50)),   # Upper exposed shaft
        (34.2, _flat_bottom_oct(hw,   ht,  0.50)),   # Neck below spearhead
        (35.5, _flat_bottom_oct(2.7,  3.7, 0.55)),   # Spearhead socket collar ring
        (36.5, _flat_bottom_oct(2.2,  3.4, 0.50)),   # Crisp throat pinch before blade
        (39.2, _flat_bottom_oct(4.1,  4.1, 0.90)),   # Noble diamond lance blade shoulders (8.2 mm wide!)
        (43.2, _flat_bottom_oct(3.1,  3.6, 0.75)),   # Tapered faceted spear blade
        (47.6, _flat_bottom_oct(1.4,  2.7, 0.48)),
        (50.0, _flat_bottom_oct(0.65, 2.0, 0.30)),   # Child-safe bold blunt lance point
    ]
    spear = _make_y_loft("CK_Knight_Active_Spear", sections)

    # Chunky Swallowtail War-Pennant on +X side (Y = 26.8 .. 36.6 mm, X = 0.9 .. 12.6 mm, Z = 0 .. 2.5 mm)
    # World Z when seated = 28.8..38.6 mm -> clears even Lv3 Knight's 29.2 mm crest if dropped in backwards!
    pennant_pts = [
        (0.9,  26.8),
        (12.6, 27.9),   # Lower swallowtail tip
        (9.0,  31.7),   # Crisp V-swallowtail notch
        (12.6, 35.5),   # Upper swallowtail tip
        (0.9,  36.6),
    ]
    pennant = make_prism_obj("SpearPennant", pennant_pts, 0.0, 2.5, bevel_bottom=0.0, bevel_top=0.45)

    # Raised bold decorative chevron stripe on pennant top face for tactile grip & specular gleam
    stripe_pts = [
        (2.2, 30.4),
        (8.2, 30.4),
        (7.4, 31.7),
        (8.2, 33.0),
        (2.2, 33.0),
    ]
    stripe = make_prism_obj("PennantStripe", stripe_pts, 2.1, 3.0, bevel_bottom=0.0, bevel_top=0.25)

    join_objects(spear, [pennant, stripe])
    return spear


def _make_funnel_cutter(name, cx, cy, z_floor, z_top):
    """Watertight chamfered vertical socket + generous 45 deg top funnel mouth."""
    hw = SOCK_W * 0.5    # 2.15
    ht = SOCK_T * 0.5    # 1.95
    flare = 1.15         # Funnel opens +2.3 mm wider at top -> 6.6 x 6.2 mm mouth!
    z_fun_start = z_top - 2.0
    return make_loft_mesh(name, [
        (z_floor,       _chamfer_rect(hw - 0.15, ht - 0.15, 0.45)),
        (z_floor + 1.2, _chamfer_rect(hw,        ht,        0.50)),
        (z_fun_start,   _chamfer_rect(hw,        ht,        0.50)),
        (z_top + 0.6,   _chamfer_rect(hw + flare, ht + flare, 0.85)),
    ])


# ---------------------------------------------------------------------------
# 2. Upgraded Spear-Ready Knights Lv1 / Lv2 / Lv3 (Ø14 mm Stable Base + Funnel Holster)
# ---------------------------------------------------------------------------
def build_spear_knight(level=1):
    """
    Upgraded support-free C&K Knights on rock-stable Ø14.0 mm base with integrated
    right-side (+X) funnel spear holster (Z = 2.0..14.0 mm):
      - Lv 1 Basic (21.5 mm): Domed foot-soldier helm, V-shield (I)
      - Lv 2 Strong (25.5 mm): Flared pauldrons, swept mohawk crest, V-shield (II)
      - Lv 3 Mighty (29.2 mm): 3-point royal crown, towering plume, flared cape, greatshield (III)
    """
    name = f"CK_Knight_Lv{level}_Spear"
    if level == 1:
        prof = [
            (6.5, 0.0), (7.0, 0.5), (7.0, 3.0), (5.0, 4.8), (4.3, 10.2),
            (4.7, 11.6), (4.4, 14.0), (3.4, 15.2), (3.9, 16.4), (3.7, 19.2), (2.3, 20.8), (0.6, 21.5),
        ]
    elif level == 2:
        prof = [
            (6.5, 0.0), (7.0, 0.5), (7.0, 3.0), (5.0, 4.8), (4.4, 11.4),
            (4.8, 13.2), (4.5, 16.0), (3.5, 17.6), (4.0, 19.0), (3.9, 22.0), (2.4, 23.6), (0.6, 24.4),
        ]
    else:
        prof = [
            (6.5, 0.0), (7.0, 0.5), (7.0, 3.2), (5.2, 5.0), (4.5, 12.4),
            (4.9, 14.4), (4.6, 17.4), (3.7, 19.0), (4.3, 20.6), (4.2, 24.2), (2.7, 25.8), (0.6, 26.8),
        ]
    obj = make_revolved_profile(name, prof, segs=18)

    parts = []
    # Front heater shield (-Y face, bold I / II / III level bars)
    sh_hw = 2.8 + level * 0.55
    sh_z_tip = 2.8
    sh_z_mid = sh_z_tip + sh_hw * 1.15
    sh_z_top = 11.8 + level * 1.6
    parts.append(_make_pointed_shield("KShield", sh_z_tip, sh_z_mid, sh_z_top, sh_hw, -2.2, -5.8))

    bar_sp = 2.05
    x0 = -0.5 * (level - 1) * bar_sp
    for bi in range(level):
        parts.append(_make_chamfered_bar(f"KBar_{bi}", x0 + bi * bar_sp, -5.6, -6.5, sh_z_mid + 0.4, sh_z_top - 0.8, 1.15))

    # Sculpted Medieval Gauntlet / Quiver Holster Boss (+X side, grounded at Z=0 -> zero overhang!)
    # Matches Knight's Z=0..3.0 mm plinth skirt, tapers cleanly at the waist (>= 1.65 mm wall),
    # and flares into a medieval collar rim around the 45 deg funnel mouth!
    boss_hw = SOCK_W * 0.5 + 1.65  # 3.80 mm (7.6 mm waist X)
    boss_ht = SOCK_T * 0.5 + 1.65  # 3.60 mm (7.2 mm waist Y)
    holster_outer = make_loft_mesh("SpearHolsterBoss", [
        (0.0,                  [(HOLSTER_X + px, HOLSTER_Y + py) for px, py in _chamfer_rect(boss_hw + 0.15, boss_ht + 0.15, 1.3)]),
        (0.5,                  [(HOLSTER_X + px, HOLSTER_Y + py) for px, py in _chamfer_rect(boss_hw + 0.55, boss_ht + 0.55, 1.5)]),
        (2.9,                  [(HOLSTER_X + px, HOLSTER_Y + py) for px, py in _chamfer_rect(boss_hw + 0.55, boss_ht + 0.55, 1.5)]),
        (4.2,                  [(HOLSTER_X + px, HOLSTER_Y + py) for px, py in _chamfer_rect(boss_hw,        boss_ht,        1.35)]),
        (HOLSTER_Z_TOP - 2.3,  [(HOLSTER_X + px, HOLSTER_Y + py) for px, py in _chamfer_rect(boss_hw,        boss_ht,        1.35)]),
        (HOLSTER_Z_TOP - 0.6,  [(HOLSTER_X + px, HOLSTER_Y + py) for px, py in _chamfer_rect(boss_hw + 0.55, boss_ht + 0.55, 1.5)]),
        (HOLSTER_Z_TOP,        [(HOLSTER_X + px, HOLSTER_Y + py) for px, py in _chamfer_rect(boss_hw + 0.35, boss_ht + 0.35, 1.4)]),
    ])
    parts.append(holster_outer)

    # Tapered armored arm/hip gusset linking Knight base & torso cleanly to the holster boss
    # (Z=0.08..2.82 avoids coplanar boolean faces with Z=0.0/3.0 pedestal skirt!)
    bridge = make_loft_mesh("HolsterBridge", [
        (0.08, [(1.5, HOLSTER_Y - 3.5), (HOLSTER_X, HOLSTER_Y - 3.5), (HOLSTER_X, HOLSTER_Y + 3.5), (1.5, HOLSTER_Y + 3.5)]),
        (2.82, [(1.5, HOLSTER_Y - 3.5), (HOLSTER_X, HOLSTER_Y - 3.5), (HOLSTER_X, HOLSTER_Y + 3.5), (1.5, HOLSTER_Y + 3.5)]),
        (4.75, [(1.8, HOLSTER_Y - 2.7), (HOLSTER_X, HOLSTER_Y - 2.7), (HOLSTER_X, HOLSTER_Y + 2.7), (1.8, HOLSTER_Y + 2.7)]),
        (HOLSTER_Z_TOP - 1.5, [(2.0, HOLSTER_Y - 2.3), (HOLSTER_X, HOLSTER_Y - 2.3), (HOLSTER_X, HOLSTER_Y + 2.3), (2.0, HOLSTER_Y + 2.3)]),
    ])
    parts.append(bridge)

    if level == 2:
        # Left pauldron full size, right pauldron sculpted inward to keep >= 0.7 mm clearance from spear crossguard
        parts.append(make_cylinder_obj("Pauld_L", -4.1, 0.0, 10.8, 15.0, 0.6, 2.4, segs=8))
        parts.append(make_cylinder_obj("PauldT_L", -4.1, 0.0, 14.9, 16.7, 2.4, 0.8, segs=8))
        parts.append(make_cylinder_obj("Pauld_R", 3.1, 0.0, 12.6, 15.4, 0.7, 1.5, segs=8))
        parts.append(make_cylinder_obj("PauldT_R", 3.1, 0.0, 15.3, 16.7, 1.5, 0.6, segs=8))
        parts.append(make_loft_mesh("KCrest2", [
            (19.7, [(-0.85, -2.3), (0.85, -2.3), (0.85, 2.3), (-0.85, 2.3)]),
            (24.2, [(-0.85, -1.8), (0.85, -1.8), (0.85, 3.7), (-0.85, 3.7)]),
            (25.6, [(-0.65, -0.8), (0.65, -0.8), (0.65, 2.7), (-0.65, 2.7)]),
        ]))
    elif level == 3:
        cape_r0 = [(3.8 * math.cos(a), 2.1 + 3.8 * math.sin(a)) for a in [k * 2 * math.pi / 10 for k in range(10)]]
        cape_r1 = [(4.4 * math.cos(a), 2.5 + 4.4 * math.sin(a)) for a in [k * 2 * math.pi / 10 for k in range(10)]]
        cape_r2 = [(2.6 * math.cos(a), 2.2 + 2.6 * math.sin(a)) for a in [k * 2 * math.pi / 10 for k in range(10)]]
        parts.append(make_loft_mesh("KCape", [(2.8, cape_r0), (5.0, cape_r1), (17.8, cape_r2)]))
        parts.append(make_cylinder_obj("Pauld3_L", -4.2, 0.0, 11.6, 16.0, 0.65, 2.6, segs=8))
        parts.append(make_cylinder_obj("Pauld3T_L", -4.2, 0.0, 15.9, 17.8, 2.6, 0.8, segs=8))
        parts.append(make_cylinder_obj("Pauld3_R", 3.2, 0.0, 13.0, 16.2, 0.8, 1.5, segs=8))
        parts.append(make_cylinder_obj("Pauld3T_R", 3.2, 0.0, 16.1, 17.6, 1.5, 0.6, segs=8))
        for ci, cdeg in enumerate((-65, 65, 180)):
            cx, cy = 3.3 * math.cos(math.radians(cdeg)), 3.3 * math.sin(math.radians(cdeg))
            parts.append(make_cylinder_obj(f"CrownPt_{ci}", cx, cy, 23.0, 27.0, 1.15, 0.38, segs=6))
        parts.append(make_loft_mesh("KPlume3", [
            (22.2, [(-0.95, -2.3), (0.95, -2.3), (0.95, 2.5), (-0.95, 2.5)]),
            (27.7, [(-0.95, -1.6), (0.95, -1.6), (0.95, 4.3), (-0.95, 4.3)]),
            (29.2, [(-0.65, -0.4), (0.65, -0.4), (0.65, 2.9), (-0.65, 2.9)]),
        ]))

    join_objects(obj, parts)

    # Boolean-subtract the deep funnel spear socket cleanly from the holster boss!
    cutter = _make_funnel_cutter("SpearSocketCut", 0.0, 0.0, HOLSTER_Z_FLOOR, HOLSTER_Z_TOP)
    for v in cutter.data.vertices:
        v.co.x += HOLSTER_X
        v.co.y += HOLSTER_Y
    cutter.data.update()
    apply_bool(obj, cutter, "DIFFERENCE")
    delete_obj(cutter)

    return obj


# ---------------------------------------------------------------------------
# 3. Anti-Loss Medieval Spear Armory Stand (12x Upright Funnel Sockets!)
# ---------------------------------------------------------------------------
def build_spear_armory_stand():
    """
    Compact medieval tabletop weapons rack (106 x 38 x 13.0 mm) holding 12x Spears upright
    (2 rows x 6 columns, 16 mm pitch) so inactive spears never roll loose or go missing!
    """
    name = "CK_Spear_Armory_Stand"
    w, d, h = 106.0, 38.0, 13.0
    hw, hd = w * 0.5, d * 0.5
    base_poly = _chamfer_rect(hw, hd, 3.0)
    obj = make_prism_obj(name, base_poly, 0.0, h, bevel_bottom=0.5, bevel_top=0.8)

    # Decorative medieval stepped plinth skirt around bottom (0..3.5 mm)
    skirt_poly = _chamfer_rect(hw + 1.8, hd + 1.8, 3.6)
    skirt = make_prism_obj("ArmorySkirt", skirt_poly, 0.0, 3.5, bevel_bottom=0.5, bevel_top=0.8)
    join_objects(obj, [skirt])

    # Cut 12 identical funnel sockets (2 rows at Y = +/-8.5 mm, 6 cols at X = -40..+40 step 16 mm)
    # 16 mm pitch gives plenty of breathing room for the 12 mm swallowtail pennants!
    for row_i, sy in enumerate((-8.5, +8.5)):
        for col_i in range(6):
            sx = -40.0 + col_i * 16.0
            cut = _make_funnel_cutter(f"ArmorySock_{row_i}_{col_i}", 0.0, 0.0, 2.5, h)
            for v in cut.data.vertices:
                v.co.x += sx
                v.co.y += sy
            cut.data.update()
            apply_bool(obj, cut, "DIFFERENCE")
            delete_obj(cut)

    return obj


# ---------------------------------------------------------------------------
# Studio Cycles Showcase Renders (Hero + Ergonomic Fit Closeup)
# ---------------------------------------------------------------------------
def clone_upright_spear(spear_proto, name, loc, mat, rot_z_deg=0.0):
    """Clone the flat-printed spear and stand it upright (+Y becomes +Z) seated in a socket."""
    ob = bpy.data.objects.new(name, spear_proto.data.copy())
    bpy.context.scene.collection.objects.link(ob)
    # Rotate +90 deg around X so Y (length 0..50) points along +Z, and center shaft thickness (Z=0..SHAFT_T)!
    ob.rotation_euler = (math.radians(90.0), 0.0, math.radians(rot_z_deg))
    half_t = SHAFT_T * 0.5
    rad = math.radians(rot_z_deg)
    off_x = -half_t * math.sin(rad)
    off_y = half_t * math.cos(rad)
    ob.location = (loc[0] + off_x, loc[1] + off_y, loc[2])
    assign_mat(ob, mat)
    return ob


def clone_obj(src, name, loc=(0, 0, 0), rot_z_deg=0.0, mat=None):
    ob = bpy.data.objects.new(name, src.data.copy())
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    if mat:
        assign_mat(ob, mat)
    return ob


def setup_studio():
    setup_cycles(res_x=1440, res_y=1080, samples=48)
    world = bpy.data.worlds.new("SpearWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.91, 0.93, 0.96, 1.0)
    bg.inputs["Strength"].default_value = 0.78

    bpy.ops.mesh.primitive_plane_add(size=3000, location=(0, 0, -0.05))
    floor = bpy.context.active_object
    assign_mat(floor, make_mat("TableWood", (0.77, 0.69, 0.59), roughness=0.58))

    for cx in (0.0, 280.0):
        for name, loc, tgt, energy, col in [
            (f"Key_{int(cx)}", (cx + 120, -160, 210), (cx, 5, 20), 150000, (1.0, 0.97, 0.92)),
            (f"Fill_{int(cx)}", (cx - 150, -90, 160), (cx, 5, 20), 80000, (0.88, 0.93, 1.0)),
            (f"Rim_{int(cx)}", (cx + 20, 160, 130), (cx, 5, 20), 65000, (1.0, 0.98, 0.94)),
        ]:
            ld = bpy.data.lights.new(name, type="AREA")
            ld.energy = energy
            ld.size = 180
            ld.color = col
            lo = bpy.data.objects.new(name, ld)
            bpy.context.scene.collection.objects.link(lo)
            lo.location = loc
            lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()


def main():
    clear_scene()
    print("=== Building Ergonomic Spear-Knight Active Mechanic Suite ===")
    spear = build_active_spear()
    k1 = build_spear_knight(1)
    k2 = build_spear_knight(2)
    k3 = build_spear_knight(3)
    armory = build_spear_armory_stand()

    print("\n=== Auditing & Exporting Binary STLs ===")
    for ob, fname in [
        (spear,  "CK_Knight_Active_Spear.stl"),
        (k1,     "CK_Knight_Lv1_Spear.stl"),
        (k2,     "CK_Knight_Lv2_Spear.stl"),
        (k3,     "CK_Knight_Lv3_Spear.stl"),
        (armory, "CK_Spear_Armory_Stand.stl"),
    ]:
        st = export_stl(ob, fname)
        assert st["non_manifold"] == 0, f"Non-manifold edges in {fname}!"

    if "--stl-only" in sys.argv:
        blend_path = os.path.join(BLEND_DIR, "catan_spear_knights.blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        print(f"\nSaved Blender scene (STL-only): {blend_path}")
        return

    # Hide prototypes and compose Cycles showcase scenes!
    for p in (spear, k1, k2, k3, armory):
        p.hide_render = True
        p.hide_viewport = True

    setup_studio()
    m_blue = make_mat("MatteBlue", (0.07, 0.24, 0.65), roughness=0.45)
    m_red = make_mat("PlayerRed", (0.72, 0.10, 0.09), roughness=0.42)
    m_white = make_mat("PlayerWhite", (0.93, 0.91, 0.87), roughness=0.42)
    m_gold = make_mat("SilkGold", (0.92, 0.68, 0.14), roughness=0.22, metallic=0.82)
    m_charcoal = make_mat("Charcoal", (0.10, 0.11, 0.14), roughness=0.44)

    # SCENE 1 (Origin): Hero Showcase — cleanly separated rows, 100% uncropped!
    # Front-left: 3x Inactive Knights (Lv1, Lv2, Lv3 in Matte Blue)
    for i, kp in enumerate((k1, k2, k3)):
        clone_obj(kp, f"Inactive_{i+1}", (-56 + i * 24, -26, 0.0), rot_z_deg=-10, mat=m_blue)

    # Front-right: 1x Solo Spear lying FLAT (100% inside frame, showing flat print orientation & pennant!)
    clone_obj(spear, "SoloSpearFlat", (18, -32, 0.0), rot_z_deg=-82, mat=m_gold)

    # Middle row: 3x ACTIVE Knights (Lv1 Blue, Lv2 Red, Lv3 White) armed with towering Silk Gold Spears!
    for i, (kp, mat) in enumerate([(k1, m_blue), (k2, m_red), (k3, m_white)]):
        kx, ky = -40 + i * 38, 12.0
        clone_obj(kp, f"Active_{i+1}", (kx, ky, 0.0), rot_z_deg=0.0, mat=mat)
        clone_upright_spear(spear, f"ActiveSpear_{i+1}", (kx + HOLSTER_X, ky + HOLSTER_Y, HOLSTER_Z_FLOOR), mat=m_gold, rot_z_deg=0.0)

    # Back row: Anti-Loss Medieval Armory Stand loaded with 8x Silk Gold Spears (showing 4 open slots!)
    ax, ay = 0.0, 58.0
    clone_obj(armory, "ArmoryStand", (ax, ay, 0.0), mat=m_charcoal)
    for row_i, sy in enumerate((-8.5, +8.5)):
        for col_i in range(6):
            if row_i == 0 and col_i in (2, 3, 4, 5):
                continue  # Leave 4 open sockets visible so the 45-deg funnel mouths are unmistakable!
            sx = ax - 40.0 + col_i * 16.0
            clone_upright_spear(spear, f"RackSpear_{row_i}_{col_i}", (sx, ay + sy, 2.5), mat=m_gold, rot_z_deg=0.0)

    render_cam(
        "CamSpearHero",
        (2, -175, 96),
        (2, 14, 22),
        lens=42.0,
        filepath=os.path.join(RENDER_DIR, "pieces_spear_knights_showcase.png"),
    )

    # SCENE 2 (X = 280): Close-Up Ergonomics Shot (Lv2 Seated vs Lv3 Hovering-Drop — 100% uncropped!)
    cx = 280.0
    clone_obj(k2, "Close_Seated", (cx - 21, 0, 0.0), rot_z_deg=-15, mat=m_blue)
    rad15 = math.radians(-15)
    sx1 = cx - 21 + HOLSTER_X * math.cos(rad15) - HOLSTER_Y * math.sin(rad15)
    sy1 = HOLSTER_X * math.sin(rad15) + HOLSTER_Y * math.cos(rad15)
    clone_upright_spear(spear, "Close_SpearSeated", (sx1, sy1, HOLSTER_Z_FLOOR), mat=m_gold, rot_z_deg=-15)

    # Hovering/dropping spear right over funnel mouth to show self-guiding dart butt + 45 deg funnel!
    clone_obj(k3, "Close_Dropping", (cx + 19, 0, 0.0), rot_z_deg=15, mat=m_blue)
    rad15p = math.radians(15)
    sx2 = cx + 19 + HOLSTER_X * math.cos(rad15p) - HOLSTER_Y * math.sin(rad15p)
    sy2 = HOLSTER_X * math.sin(rad15p) + HOLSTER_Y * math.cos(rad15p)
    clone_upright_spear(spear, "Close_SpearHover", (sx2, sy2, HOLSTER_Z_TOP + 4.5), mat=m_gold, rot_z_deg=15)

    render_cam(
        "CamSpearClose",
        (cx + 3, -138, 56),
        (cx + 3, 0, 32),
        lens=46.0,
        filepath=os.path.join(RENDER_DIR, "pieces_spear_knights_closeup.png"),
    )

    blend_path = os.path.join(BLEND_DIR, "catan_spear_knights.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"\nSaved Blender scene: {blend_path}")


if __name__ == "__main__":
    main()
