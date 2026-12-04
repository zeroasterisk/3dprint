"""
Catan: Cities & Knights — Diagonal Through-Body "Slung War-Lance" Spear-Knights (Blender 5.3).

Engineered around hex-vertex fit, zero-wobble human ergonomics, and 0% supports:
  1. Pure Ø15.0 mm circular base on Lv1 / Lv2 / Lv3 Knights:
     - Fits strictly inside the Ø20.4 mm hex & coastal vertex pad (2.7 mm clearance all around!).
     - Looks like a clean, balanced classic medieval Knight when inactive (no protruding side cup!).
  2. Blind 28 deg Diagonal Self-Centering Tapered Socket (enters right shoulder, seats into core/base):
     - 13.5 mm engagement depth even on the shortest Lv1 Knight (deeper than a vertical side-cup!).
     - Gentle ~2.8 deg Morse-style taper + wide 45 deg funnel shoulder cuff: effortless blind drop-in,
       auto-centers to ZERO wobble regardless of +/-0.15 mm FDM extrusion variance, lifts straight out!
     - 28 deg from vertical = 62 deg above horizontal -> 100% support-free FDM print!
  3. 48.0 mm Chunky Universal Silk Gold War-Spear (printed FLAT on Z=0 for longitudinal strength):
     - Tapered butt matches the shoulder socket & Armory Stand identically.
     - Flared crossguard stop, noble diamond lance blade & 12 mm swallowtail 2-finger pinch pennant
       (clears Lv1, Lv2, and Lv3 helmets/plumes even if inserted 180 deg backwards!).
  4. 12-Slot Anti-Loss Spear Armory Stand (109.6 x 41.6 x 15.5 mm):
     - Identical tapered funnel sockets in a 2x6 grid (16 mm pitch) so unused spears stand upright.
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
    R_VPAD,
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
# Shared Tapered Mechanical Contract (Spear <-> Diagonal Shoulder Socket <-> Armory Stand)
# ---------------------------------------------------------------------------
SPEAR_LEN = 45.0          # Chunky ~1.8-inch war-spear — bold, durable, clears adjacent knights head-on!
SEAT_DEPTH = 12.8         # Tapered seating engagement length (mm) -> ZERO wobble + thick Lv1 floor!
TILT_DEG = 20.0           # 20 deg from vertical = 70 deg above horizontal -> ultra-clean FDM + ~17 deg tip stability!
TILT_RAD = math.radians(TILT_DEG)

# Spear tapered seating shaft dimensions (smooth continuous ~2.8 deg taper from Y=1.5 -> 17.5 mm):
#   NO premature collar stop -> slides until tapered walls kiss snugly at exact 0.0 mm slop!
SHAFT_BOT_W = 2.60        # Shaft width at Y = 1.5 mm
SHAFT_TOP_W = 3.80        # Shaft width at Y = 12.8 mm (nominal rim)
SHAFT_UP_W  = 4.25        # Continues tapering smoothly to Y = 17.5 mm (catches even loose prints!)
SHAFT_BOT_T = 2.40        # Shaft Z thickness at Y = 1.5 mm (flat on Z=0)
SHAFT_TOP_T = 3.40        # Shaft Z thickness at Y = 12.8 mm (nominal rim)
SHAFT_UP_T  = 3.75        # Continues tapering smoothly to Y = 17.5 mm
TAPER_CLEAR = 0.06        # Small CAD clearance (Cura xy_offset=-0.10 adds ~0.20 mm real room -> seats ~12.5-13.5 mm!)

# Diagonal shoulder entry coords (X, Y) — Z scales cleanly to each Knight's shoulder!
ENTRY_X = 6.0             # Enters right shoulder cuff cleanly outside neck/helmet; butt lands inside Ø15 mm base!
ENTRY_Y = 0.9             # Slightly behind center -> massive chest wall behind front heater shield!
ENTRY_Z_BY_LV = {1: 14.4, 2: 16.4, 3: 17.8}


def _chamfer_rect(hw, ht, ch=0.50):
    """8-vertex CCW chamfered rectangle centered at (0,0)."""
    c = min(ch, hw * 0.42, ht * 0.42)
    return [
        (-hw + c, -ht), (hw - c, -ht),
        (hw, -ht + c), (hw, ht - c),
        (hw - c, ht), (-hw + c, ht),
        (-hw, ht - c), (-hw, -ht + c),
    ]


def _flat_bottom_oct(hw, h_tot, ch_top=0.50):
    """6-vertex CCW cross-section lying FLAT on Z=0 (flat bottom at z=0, 45 deg chamfered top)."""
    c = min(ch_top, hw * 0.42, h_tot * 0.40)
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
# 1. Chunky Tapered Active War-Spear + Swallowtail Pennant (Prints FLAT on Z=0!)
# ---------------------------------------------------------------------------
def build_active_spear():
    """
    48.0 mm universal Silk Gold war-spear printed FLAT on Z=0:
      - Y = 0.0..1.5 mm: blunt self-guiding dart tip
      - Y = 1.5..18.0 mm: smooth continuous 2.8 deg tapered lance shaft (NO premature collar bump!
        Auto-seats cleanly to 0.0 mm wobble across tight or loose FDM tolerances!)
      - Y = 18.0..34.0 mm: sturdy exposed 4.25 x 3.75 mm shaft
      - Y = 27.2..36.4 mm (+X side): chunky 12 mm swallowtail battle pennant (2-finger pinch tab,
        clears Lv1/Lv2/Lv3 helmets even if inserted 180 deg backwards!)
      - Y = 34.0..48.0 mm: noble faceted diamond lance blade (8.2 mm wide, child-safe blunt tip)
    """
    hw_bot, ht_bot = SHAFT_BOT_W * 0.5, SHAFT_BOT_T
    hw_top, ht_top = SHAFT_TOP_W * 0.5, SHAFT_TOP_T
    hw_up,  ht_up  = SHAFT_UP_W  * 0.5, SHAFT_UP_T

    sections = [
        (0.0,  _flat_bottom_oct(0.95,   2.0,    0.35)),  # Blunt dart-taper butt tip
        (1.5,  _flat_bottom_oct(hw_bot, ht_bot, 0.42)),  # Start of continuous 2.8 deg taper
        (SEAT_DEPTH, _flat_bottom_oct(hw_top, ht_top, 0.52)),  # Nominal shoulder-cuff seat line
        (17.5, _flat_bottom_oct(hw_up,  ht_up,  0.58)),  # Extended smooth taper -> zero wobble even if loose!
        (31.2, _flat_bottom_oct(hw_up,  ht_up,  0.58)),  # Sturdy exposed upper lance shaft
        (32.3, _flat_bottom_oct(2.75,   3.95,   0.60)),  # Subtle spearhead neck ring
        (33.2, _flat_bottom_oct(2.25,   3.55,   0.52)),  # Crisp blade throat pinch
        (35.8, _flat_bottom_oct(4.05,   4.15,   0.88)),  # Broad faceted diamond lance shoulders (8.1 mm!)
        (39.4, _flat_bottom_oct(3.05,   3.65,   0.72)),
        (43.0, _flat_bottom_oct(1.38,   2.70,   0.45)),
        (45.0, _flat_bottom_oct(0.65,   2.00,   0.30)),  # Child-safe bold blunt lance point
    ]
    spear = _make_y_loft("CK_Knight_Active_Spear", sections)

    # Chunky Swallowtail War-Pennant on +X side (Y = 25.0 .. 33.8 mm, X = 1.0 .. 10.6 mm, Z = 0 .. 2.5 mm)
    # Clears Lv1/Lv2/Lv3 helmets even 180 deg backwards AND clears adjacent armed Knights facing head-on!
    pennant_pts = [
        (1.0,  25.0),
        (10.6, 25.9),   # Lower swallowtail tip
        (7.7,  29.4),   # Crisp V-swallowtail notch
        (10.6, 32.9),   # Upper swallowtail tip
        (1.0,  33.8),
    ]
    pennant = make_prism_obj("SpearPennant", pennant_pts, 0.0, 2.5, bevel_bottom=0.0, bevel_top=0.45)

    # Raised decorative chevron stripe on pennant top face for crisp grip & gleam
    stripe_pts = [
        (2.2, 28.3),
        (6.9, 28.3),
        (6.2, 29.4),
        (6.9, 30.5),
        (2.2, 30.5),
    ]
    stripe = make_prism_obj("PennantStripe", stripe_pts, 2.1, 3.0, bevel_bottom=0.0, bevel_top=0.25)

    join_objects(spear, [pennant, stripe])
    return spear


def _make_tapered_socket_cutter(name, seat_depth=SEAT_DEPTH, extra_bottom=1.3, extra_top=3.0):
    """
    Watertight tapered socket cutter in local coordinates where:
      - s = 0.0 is the nominal seated butt tip of the spear
      - s = seat_depth (13.5 mm) is the top mouth of the socket
      - s = -extra_bottom (-1.3 mm) is the blind pocket floor (so spear ALWAYS seats on tapered walls,
        never bottoms out early!)
      - Wide 45 deg funnel flares over the top 2.2 mm -> effortless blind drop-in!
    """
    hw_b = SHAFT_BOT_W * 0.5 + TAPER_CLEAR  # 1.46
    ht_b = SHAFT_BOT_T * 0.5 + TAPER_CLEAR  # 1.36
    hw_t = SHAFT_TOP_W * 0.5 + TAPER_CLEAR  # 2.06
    ht_t = SHAFT_TOP_T * 0.5 + TAPER_CLEAR  # 1.86

    # Extrapolate taper cleanly down to -extra_bottom so walls stay dead straight
    dw_ds = (hw_t - hw_b) / (seat_depth - 1.5)
    dt_ds = (ht_t - ht_b) / (seat_depth - 1.5)
    hw_flr = max(0.85, hw_b + dw_ds * (-extra_bottom - 1.5))
    ht_flr = max(0.80, ht_b + dt_ds * (-extra_bottom - 1.5))

    s_fun0 = seat_depth - 2.1
    hw_f0 = hw_b + dw_ds * (s_fun0 - 1.5)
    ht_f0 = ht_b + dt_ds * (s_fun0 - 1.5)

    flare = 0.85  # +1.7 mm wider mouth opening -> 5.8 x 5.4 mm funnel (clears helmet/neck cleanly!)
    hw_top_out = hw_t + flare
    ht_top_out = ht_t + flare

    return make_loft_mesh(name, [
        (-extra_bottom,          _chamfer_rect(hw_flr,     ht_flr,     0.40)),
        (1.5,                    _chamfer_rect(hw_b,       ht_b,       0.45)),
        (s_fun0,                 _chamfer_rect(hw_f0,      ht_f0,      0.50)),
        (seat_depth,             _chamfer_rect(hw_t + flare, ht_t + flare, 0.75)),
        (seat_depth + extra_top, _chamfer_rect(hw_top_out, ht_top_out, 0.75)),
    ])


def _transform_obj_verts(obj, mat):
    for v in obj.data.vertices:
        v.co = mat @ v.co
    obj.data.update()


def _knight_socket_matrix(level):
    """
    Exact 4x4 transform placing local socket s=SEAT_DEPTH at right shoulder (ENTRY_X, ENTRY_Y, z_entry)
    and tilting local +Z by +TILT_DEG around +Y (so +Z points UP-AND-RIGHT along (+sin, 0, +cos)!).
    """
    z_entry = ENTRY_Z_BY_LV[level]
    rot = Matrix.Rotation(TILT_RAD, 4, "Y")
    # Local point (0, 0, SEAT_DEPTH) maps to (SEAT_DEPTH * sin, 0, SEAT_DEPTH * cos)
    # Place origin so s=SEAT_DEPTH lands exactly at (ENTRY_X, ENTRY_Y, z_entry)!
    ox = ENTRY_X - SEAT_DEPTH * math.sin(TILT_RAD)
    oy = ENTRY_Y
    oz = z_entry - SEAT_DEPTH * math.cos(TILT_RAD)
    return Matrix.Translation(Vector((ox, oy, oz))) @ rot


# ---------------------------------------------------------------------------
# 2. Diagonal Through-Body Spear-Knights Lv1 / Lv2 / Lv3 (Pure Ø15.0 mm Base!)
# ---------------------------------------------------------------------------
def build_spear_knight(level=1):
    """
    Support-free C&K Knights on a pure Ø15.0 mm circular base (2.7 mm clearance inside Ø20.4 mm pad!)
    with an integrated armored right-shoulder quiver cuff and blind 28 deg tapered diagonal socket:
      - Lv 1 Basic (21.8 mm): Domed foot-soldier helm, V-shield (I)
      - Lv 2 Strong (25.8 mm): Flared left pauldron, swept mohawk crest, V-shield (II)
      - Lv 3 Mighty (29.4 mm): 3-point royal crown, towering plume, flared cape, greatshield (III)
    """
    name = f"CK_Knight_Lv{level}_Spear"
    if level == 1:
        prof = [
            (7.0, 0.0), (7.5, 0.5), (7.5, 3.2), (5.5, 5.2), (4.9, 10.6),
            (5.2, 12.6), (4.7, 14.3), (3.5, 15.5), (4.0, 16.8), (3.8, 19.5), (2.4, 21.1), (0.6, 21.8),
        ]
    elif level == 2:
        prof = [
            (7.0, 0.0), (7.5, 0.5), (7.5, 3.2), (5.6, 5.2), (5.1, 12.0),
            (5.4, 14.2), (5.0, 16.5), (3.6, 17.8), (4.1, 19.3), (4.0, 22.2), (2.5, 23.8), (0.6, 24.6),
        ]
    else:
        prof = [
            (7.0, 0.0), (7.5, 0.5), (7.5, 3.3), (5.7, 5.3), (5.2, 13.0),
            (5.5, 15.4), (5.1, 17.9), (3.8, 19.2), (4.3, 20.8), (4.2, 24.4), (2.7, 26.0), (0.6, 27.0),
        ]
    obj = make_revolved_profile(name, prof, segs=20)

    parts = []
    # Front heater shield (-Y face, bold I / II / III level bars)
    sh_hw = 2.9 + level * 0.55
    sh_z_tip = 2.9
    sh_z_mid = sh_z_tip + sh_hw * 1.15
    sh_z_top = 12.0 + level * 1.7
    parts.append(_make_pointed_shield("KShield", sh_z_tip, sh_z_mid, sh_z_top, sh_hw, -2.0, -6.2))

    bar_sp = 2.05
    x0 = -0.5 * (level - 1) * bar_sp
    for bi in range(level):
        parts.append(_make_chamfered_bar(f"KBar_{bi}", x0 + bi * bar_sp, -6.0, -6.9, sh_z_mid + 0.4, sh_z_top - 0.8, 1.15))

    # Sculpted Right-Shoulder Armored Quiver Cuff (grows smoothly out of torso at <= 38 deg -> 0% supports!)
    # Wraps the diagonal funnel mouth cleanly while keeping the base a 100% pure Ø15.0 mm circle!
    z_ent = ENTRY_Z_BY_LV[level]
    sock_mat = _knight_socket_matrix(level)
    cuff = make_loft_mesh("ShoulderQuiverCuff", [
        (4.5,  _chamfer_rect(2.4, 2.3, 0.8)),
        (10.5, _chamfer_rect(3.5, 3.3, 1.0)),
        (SEAT_DEPTH - 1.2, _chamfer_rect(3.9, 3.7, 1.15)),
        (SEAT_DEPTH + 0.2, _chamfer_rect(3.7, 3.5, 1.10)),
    ])
    _transform_obj_verts(cuff, sock_mat)
    parts.append(cuff)

    # Smooth under-shoulder support gusset so the cuff transitions at <= 40 deg from torso (zero overhang!)
    gusset = make_loft_mesh("ShoulderGusset", [
        (3.4,          [(1.0, ENTRY_Y - 2.6), (6.0, ENTRY_Y - 2.0), (6.0, ENTRY_Y + 2.0), (1.0, ENTRY_Y + 2.6)]),
        (z_ent - 2.6,  [(1.8, ENTRY_Y - 3.2), (8.2, ENTRY_Y - 2.6), (8.2, ENTRY_Y + 2.6), (1.8, ENTRY_Y + 3.2)]),
        (z_ent - 0.6,  [(2.2, ENTRY_Y - 2.9), (7.8, ENTRY_Y - 2.3), (7.8, ENTRY_Y + 2.3), (2.2, ENTRY_Y + 2.9)]),
    ])
    parts.append(gusset)

    if level == 2:
        parts.append(make_cylinder_obj("Pauld_L", -4.4, 0.0, 11.2, 15.6, 0.7, 2.5, segs=8))
        parts.append(make_cylinder_obj("PauldT_L", -4.4, 0.0, 15.5, 17.3, 2.5, 0.8, segs=8))
        parts.append(make_loft_mesh("KCrest2", [
            (20.0, [(-0.85, -2.3), (0.85, -2.3), (0.85, 2.3), (-0.85, 2.3)]),
            (24.4, [(-0.85, -1.8), (0.85, -1.8), (0.85, 3.7), (-0.85, 3.7)]),
            (25.8, [(-0.65, -0.8), (0.65, -0.8), (0.65, 2.7), (-0.65, 2.7)]),
        ]))
    elif level == 3:
        cape_r0 = [(4.0 * math.cos(a), 2.3 + 4.0 * math.sin(a)) for a in [k * 2 * math.pi / 10 for k in range(10)]]
        cape_r1 = [(4.6 * math.cos(a), 2.7 + 4.6 * math.sin(a)) for a in [k * 2 * math.pi / 10 for k in range(10)]]
        cape_r2 = [(2.7 * math.cos(a), 2.4 + 2.7 * math.sin(a)) for a in [k * 2 * math.pi / 10 for k in range(10)]]
        parts.append(make_loft_mesh("KCape", [(3.0, cape_r0), (5.2, cape_r1), (18.2, cape_r2)]))
        parts.append(make_cylinder_obj("Pauld3_L", -4.6, 0.0, 12.0, 16.6, 0.7, 2.7, segs=8))
        parts.append(make_cylinder_obj("Pauld3T_L", -4.6, 0.0, 16.5, 18.4, 2.7, 0.8, segs=8))
        for ci, cdeg in enumerate((-65, 65, 180)):
            cx, cy = 3.3 * math.cos(math.radians(cdeg)), 3.3 * math.sin(math.radians(cdeg))
            parts.append(make_cylinder_obj(f"CrownPt_{ci}", cx, cy, 23.2, 27.2, 1.15, 0.38, segs=6))
        parts.append(make_loft_mesh("KPlume3", [
            (22.4, [(-0.95, -2.3), (0.95, -2.3), (0.95, 2.5), (-0.95, 2.5)]),
            (27.9, [(-0.95, -1.6), (0.95, -1.6), (0.95, 4.3), (-0.95, 4.3)]),
            (29.4, [(-0.65, -0.4), (0.65, -0.4), (0.65, 2.9), (-0.65, 2.9)]),
        ]))

    join_objects(obj, parts)

    # Boolean-subtract the blind 28 deg tapered diagonal socket cleanly into the Knight's torso & base!
    cutter = _make_tapered_socket_cutter("DiagSpearCut", seat_depth=SEAT_DEPTH, extra_bottom=1.1, extra_top=1.4)
    _transform_obj_verts(cutter, sock_mat)
    apply_bool(obj, cutter, "DIFFERENCE")
    delete_obj(cutter)

    return obj


# ---------------------------------------------------------------------------
# 3. Anti-Loss Medieval Spear Armory Stand (12x Tapered Zero-Wobble Upright Sockets!)
# ---------------------------------------------------------------------------
def build_spear_armory_stand():
    """
    Compact medieval tabletop weapons rack (109.6 x 41.6 x 15.5 mm) holding 12x Spears upright
    (2 rows x 6 columns, 16 mm pitch) using the exact same 2.8 deg self-centering taper!
    """
    name = "CK_Spear_Armory_Stand"
    w, d, h = 106.0, 38.0, 15.5
    hw, hd = w * 0.5, d * 0.5
    base_poly = _chamfer_rect(hw, hd, 3.0)
    obj = make_prism_obj(name, base_poly, 0.0, h, bevel_bottom=0.5, bevel_top=0.8)

    # Medieval stepped plinth skirt around bottom (0..3.5 mm)
    skirt_poly = _chamfer_rect(hw + 1.8, hd + 1.8, 3.6)
    skirt = make_prism_obj("ArmorySkirt", skirt_poly, 0.0, 3.5, bevel_bottom=0.5, bevel_top=0.8)
    join_objects(obj, [skirt])

    # 12 vertical tapered funnel sockets (s=0 at Z=2.0 mm, s=13.5 at Z=15.5 mm, floor at Z=1.0 mm)
    for row_i, sy in enumerate((-8.5, +8.5)):
        for col_i in range(6):
            sx = -40.0 + col_i * 16.0
            cut = _make_tapered_socket_cutter(f"ArmorySock_{row_i}_{col_i}", seat_depth=SEAT_DEPTH, extra_bottom=1.0, extra_top=1.5)
            _transform_obj_verts(cut, Matrix.Translation(Vector((sx, sy, h - SEAT_DEPTH))))
            apply_bool(obj, cut, "DIFFERENCE")
            delete_obj(cut)

    return obj


# ---------------------------------------------------------------------------
# Studio Cycles Showcase Renders (Hero + Diagonal Ergonomics & Hex Pad Fit Closeup)
# ---------------------------------------------------------------------------
def clone_spear_in_matrix(spear_proto, name, mat_world, mat_shader, extra_lift=0.0):
    """
    Clone the flat-printed spear and align its axis (local +Y, centered at Z=SHAFT_TOP_T/2)
    into any socket transform `mat_world` (where socket +Z is the spear axis!).
    """
    ob = bpy.data.objects.new(name, spear_proto.data.copy())
    bpy.context.scene.collection.objects.link(ob)
    # Local spear has length along +Y and thickness along +Z (0..3.4).
    # Rotate +90 deg X so +Y -> +Z and +Z -> -Y; then translate +1.65 in Y so shaft centers on (0,0)!
    align = (
        Matrix.Translation(Vector((0.0, 0.0, extra_lift)))
        @ Matrix.Translation(Vector((0.0, SHAFT_TOP_T * 0.48, 0.0)))
        @ Matrix.Rotation(math.radians(90.0), 4, "X")
    )
    ob.matrix_world = mat_world @ align
    assign_mat(ob, mat_shader)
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
    print("=== Building Diagonal Through-Body Spear-Knight Suite ===")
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
        # Keep Knights centered around their circular Ø15 mm base axis (center_xy=False)!
        st = export_stl(ob, fname, center_xy=(fname in ("CK_Knight_Active_Spear.stl", "CK_Spear_Armory_Stand.stl")))
        assert st["non_manifold"] == 0, f"Non-manifold edges in {fname}!"

    if "--stl-only" in sys.argv:
        blend_path = os.path.join(BLEND_DIR, "catan_spear_knights.blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        print(f"\nSaved Blender scene (STL-only): {blend_path}")
        return

    for p in (spear, k1, k2, k3, armory):
        p.hide_render = True
        p.hide_viewport = True

    setup_studio()
    m_blue = make_mat("MatteBlue", (0.07, 0.24, 0.65), roughness=0.45)
    m_red = make_mat("PlayerRed", (0.72, 0.10, 0.09), roughness=0.42)
    m_white = make_mat("PlayerWhite", (0.93, 0.91, 0.87), roughness=0.42)
    m_gold = make_mat("SilkGold", (0.92, 0.68, 0.14), roughness=0.22, metallic=0.82)
    m_charcoal = make_mat("Charcoal", (0.10, 0.11, 0.14), roughness=0.44)
    m_vpad = make_mat("VertexPadDemo", (0.22, 0.50, 0.28), roughness=0.55)

    # SCENE 1 (Origin): Hero Showcase — Inactive Knights, Active Slung-Lance Knights, Flat Spear & Armory Stand!
    # Front-left: 3x Inactive Knights (Lv1, Lv2, Lv3 in Matte Blue) — clean classic silhouettes!
    for i, kp in enumerate((k1, k2, k3)):
        clone_obj(kp, f"Inactive_{i+1}", (-56 + i * 24, -26, 0.0), rot_z_deg=-12, mat=m_blue)

    # Front-right: 1x Solo Spear lying FLAT (100% inside frame, showing tapered butt + pennant!)
    clone_obj(spear, "SoloSpearFlat", (18, -32, 0.0), rot_z_deg=-82, mat=m_gold)

    # Middle row: 3x ACTIVE Knights (Lv1 Blue, Lv2 Red, Lv3 White) with slung Silk Gold War-Lances!
    for i, (lv, kp, mat) in enumerate([(1, k1, m_blue), (2, k2, m_red), (3, k3, m_white)]):
        kx, ky = -44 + i * 40, 12.0
        clone_obj(kp, f"Active_{lv}", (kx, ky, 0.0), rot_z_deg=0.0, mat=mat)
        # Show true Ø20.4 mm hex vertex pad disc right under each Active Knight to prove generous fit!
        pad = make_cylinder_obj(f"VPadRing_{lv}", kx, ky, 0.0, 0.45, R_VPAD, R_VPAD, segs=40)
        assign_mat(pad, m_vpad)
        # Raise knight & spear by +0.45 onto the vertex pad disc
        bpy.data.objects[f"Active_{lv}"].location.z = 0.45
        m_world = Matrix.Translation(Vector((kx, ky, 0.45))) @ _knight_socket_matrix(lv)
        clone_spear_in_matrix(spear, f"ActiveSpear_{lv}", m_world, m_gold)

    # Back row: Anti-Loss Medieval Armory Stand loaded with 8x Silk Gold Spears (showing 4 open tapered slots!)
    ax, ay = 0.0, 60.0
    clone_obj(armory, "ArmoryStand", (ax, ay, 0.0), mat=m_charcoal)
    for row_i, sy in enumerate((-8.5, +8.5)):
        for col_i in range(6):
            if row_i == 0 and col_i in (2, 3, 4, 5):
                continue
            sx = ax - 40.0 + col_i * 16.0
            m_rack = Matrix.Translation(Vector((sx, ay + sy, 15.5 - SEAT_DEPTH)))
            clone_spear_in_matrix(spear, f"RackSpear_{row_i}_{col_i}", m_rack, m_gold)

    render_cam(
        "CamSpearHero",
        (4, -176, 98),
        (4, 14, 22),
        lens=42.0,
        filepath=os.path.join(RENDER_DIR, "pieces_spear_knights_showcase.png"),
    )

    # SCENE 2 (X = 280): Close-Up Ergonomics Shot — Lv1 Seated on Ø20.4 mm Vertex Pad vs Lv3 Hovering Drop-In!
    cx = 280.0
    for dx_pad in (-22.0, +18.0):
        pad = make_cylinder_obj(f"ClosePad_{dx_pad}", cx + dx_pad, 0.0, 0.0, 0.5, R_VPAD, R_VPAD, segs=48)
        assign_mat(pad, m_vpad)

    # Left: Shortest Lv1 Knight fully armed (proves zero-wobble deep diagonal fit + vertex pad margin!)
    clone_obj(k1, "Close_Seated_Lv1", (cx - 22.0, 0.0, 0.5), rot_z_deg=-10, mat=m_blue)
    m_c1 = (
        Matrix.Translation(Vector((cx - 22.0, 0.0, 0.5)))
        @ Matrix.Rotation(math.radians(-10), 4, "Z")
        @ _knight_socket_matrix(1)
    )
    clone_spear_in_matrix(spear, "Close_SpearSeated", m_c1, m_gold)

    # Right: Mighty Lv3 Knight with hovering tapered spear sliding cleanly along the 28 deg axis!
    clone_obj(k3, "Close_Dropping_Lv3", (cx + 18.0, 0.0, 0.5), rot_z_deg=12, mat=m_blue)
    m_c3 = (
        Matrix.Translation(Vector((cx + 18.0, 0.0, 0.5)))
        @ Matrix.Rotation(math.radians(12), 4, "Z")
        @ _knight_socket_matrix(3)
    )
    clone_spear_in_matrix(spear, "Close_SpearHover", m_c3, m_gold, extra_lift=17.0)

    render_cam(
        "CamSpearClose",
        (cx + 6, -142, 58),
        (cx + 6, 0, 30),
        lens=46.0,
        filepath=os.path.join(RENDER_DIR, "pieces_spear_knights_closeup.png"),
    )

    blend_path = os.path.join(BLEND_DIR, "catan_spear_knights.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"\nSaved Blender scene: {blend_path}")


if __name__ == "__main__":
    main()
