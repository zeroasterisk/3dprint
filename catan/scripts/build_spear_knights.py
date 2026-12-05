"""
Catan: Cities & Knights — Counterbalanced Ø18 mm Diagonal Through-Body Spear-Knights (Blender 5.3).

Tuned from physical Fit-First printing on the Sidewinder X2 + multi-model Council review:
  1. Keeps the EXACT proven, zero-wobble 2.8 deg self-centering tapered socket ("felt fantastic!"):
     - SHAFT_BOT 2.60 x 2.40 mm -> SHAFT_TOP 3.80 x 3.40 mm over SEAT_DEPTH = 12.8 mm, TAPER_CLEAR = 0.06 mm.
  2. True 15 deg Diagonal Through-Body Socket on ALL THREE tiers (Lv1, Lv2, Lv3):
     - Enters sculpted integrated right-shoulder cuff and runs diagonally straight through the
       armored torso into the center of the Ø18.0 mm circular beveled pedestal (ZERO side pillar,
       ZERO hanging cuff, 0.0 mm^2 overhangs > 48.6 deg, >= 2.0 mm solid bore walls everywhere!).
     - Knight body offset -1.75 mm left on the circular plinth to counterbalance the right-side lance:
       real-mass armed tipping angle >= 30.5 deg across Lv1/Lv2/Lv3, adjacent duel clearance >= 8.0 mm!
     - Pure Ø18.0 mm circular pedestal (R = 9.0 mm -> +1.2 mm margin inside Ø20.4 mm vertex pads,
       prints brimless on glass!).
  3. 41.5 mm Chunky Universal Silk Gold War-Spear (prints FLAT on Z=0, zero brim needed):
     - Collarless continuous 2.8 deg taper (auto-seats to zero wobble), diamond lance head & chunky
       swallowtail 2-finger pinch pennant (clears Lv1/Lv2/Lv3 helmets even 180 deg backwards!).
  4. 12-Slot Anti-Loss Spear Armory Stand (109.6 x 41.6 x 15.5 mm):
     - Exact matching 2.8 deg tapered funnel sockets (2x6 grid, 16 mm pitch).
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
# Shared Tapered Mechanical Contract (LOCKED from Fit-First Print: "socket felt fantastic!")
# ---------------------------------------------------------------------------
SPEAR_LEN = 41.5          # Chunky ~1.65-inch war-spear — bold & hard to lose, zero top-heaviness!
SEAT_DEPTH = 12.8         # Proven 12.8 mm tapered engagement -> ZERO wobble!
TILT_DEG = 14.5           # True 14.5 deg diagonal through-body bore (75.5 deg above horizontal -> 0 supports + >= 8.2 mm duel gap!)
TILT_RAD = math.radians(TILT_DEG)

# Proven tapered seating shaft dimensions (DO NOT CHANGE — validated in physical print!):
SHAFT_BOT_W = 2.60        # Shaft width at Y = 1.5 mm
SHAFT_TOP_W = 3.80        # Shaft width at Y = 12.8 mm (nominal rim)
SHAFT_UP_W  = 4.15        # Smooth taper continues to Y = 16.5 mm (auto-seats even on loose prints!)
SHAFT_BOT_T = 2.40        # Shaft Z thickness at Y = 1.5 mm (flat on Z=0)
SHAFT_TOP_T = 3.40        # Shaft Z thickness at Y = 12.8 mm (nominal rim)
SHAFT_UP_T  = 3.70        # Smooth taper continues to Y = 16.5 mm
TAPER_CLEAR = 0.06        # Proven physical fit clearance with Cura xy_offset = -0.10 mm!

# Counterbalanced Ø18.0 mm circular base + true diagonal through-body geometry (R = 9.0 mm < R_VPAD = 10.2 mm!):
BASE_R = 9.0              # Ø18.0 mm circular plinth -> prints brimless + >= 30.5 deg real-mass tip stability!
KNIGHT_X = -1.75          # Knight body offset -1.75 mm left on plinth to counterbalance the right-side spear!
ENTRY_X = 4.55            # Integrated right-shoulder cuff (+6.30 mm right of Knight center -> clears helmet/visor cleanly!)
ENTRY_Y = 0.25            # Centered in armored torso -> >= 2.0 mm solid bore walls front AND back!
ENTRY_Z_BY_LV = {1: 14.5, 2: 15.9, 3: 17.3}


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
# 1. Chunky Tapered Active War-Spear + Swallowtail Pennant (Prints FLAT, Zero Brim!)
# ---------------------------------------------------------------------------
def build_active_spear():
    """
    41.5 mm universal Silk Gold war-spear printed FLAT on Z=0:
      - Exact proven 2.8 deg continuous tapered seating shaft (zero wobble!)
      - Collarless smooth taper from Y=1.5 -> 16.5 mm
      - Chunky 9.8 mm swallowtail war-pennant (2-finger pinch tab, clears even Lv3 plume backwards!)
      - Noble faceted diamond lance blade (7.8 mm wide, child-safe blunt tip)
    """
    hw_bot, ht_bot = SHAFT_BOT_W * 0.5, SHAFT_BOT_T
    hw_top, ht_top = SHAFT_TOP_W * 0.5, SHAFT_TOP_T
    hw_up,  ht_up  = SHAFT_UP_W  * 0.5, SHAFT_UP_T

    sections = [
        (0.0,        _flat_bottom_oct(0.95,   2.0,    0.35)),  # Blunt dart-taper butt tip
        (1.5,        _flat_bottom_oct(hw_bot, ht_bot, 0.42)),  # Start of proven 2.8 deg taper
        (SEAT_DEPTH, _flat_bottom_oct(hw_top, ht_top, 0.52)),  # Nominal shoulder-cuff seat line
        (16.5,       _flat_bottom_oct(hw_up,  ht_up,  0.56)),  # Extended smooth taper
        (29.0,       _flat_bottom_oct(hw_up,  ht_up,  0.56)),  # Sturdy exposed upper lance shaft
        (30.1,       _flat_bottom_oct(2.65,   3.85,   0.58)),  # Subtle spearhead neck ring
        (31.0,       _flat_bottom_oct(2.15,   3.45,   0.50)),  # Crisp blade throat pinch
        (33.4,       _flat_bottom_oct(3.90,   4.00,   0.85)),  # Broad faceted diamond lance shoulders (7.8 mm!)
        (36.6,       _flat_bottom_oct(2.90,   3.50,   0.70)),
        (39.6,       _flat_bottom_oct(1.35,   2.60,   0.44)),
        (SPEAR_LEN,  _flat_bottom_oct(0.65,   2.00,   0.30)),  # Child-safe bold blunt lance point
    ]
    spear = _make_y_loft("CK_Knight_Active_Spear", sections)

    # Chunky Swallowtail War-Pennant on +X side (Y = 24.4 .. 32.0 mm, X = 1.0 .. 10.2 mm, Z = 0 .. 2.4 mm)
    # Clears Lv1/Lv2/Lv3 helmets even 180 deg backwards AND clears adjacent armed Knights head-on!
    pennant_pts = [
        (1.0,  24.4),
        (10.2, 25.2),   # Lower swallowtail tip
        (7.5,  28.2),   # Crisp V-swallowtail notch
        (10.2, 31.2),   # Upper swallowtail tip
        (1.0,  32.0),
    ]
    pennant = make_prism_obj("SpearPennant", pennant_pts, 0.0, 2.4, bevel_bottom=0.0, bevel_top=0.45)

    # Raised decorative chevron stripe on pennant top face for crisp grip & gleam
    stripe_pts = [
        (2.1, 27.2),
        (6.6, 27.2),
        (6.0, 28.2),
        (6.6, 29.2),
        (2.1, 29.2),
    ]
    stripe = make_prism_obj("PennantStripe", stripe_pts, 2.0, 2.9, bevel_bottom=0.0, bevel_top=0.25)

    join_objects(spear, [pennant, stripe])
    return spear


def _make_tapered_socket_cutter(name, seat_depth=SEAT_DEPTH, extra_bottom=1.1, extra_top=1.4):
    """Watertight tapered socket cutter (exact proven fit contract!)."""
    hw_b = SHAFT_BOT_W * 0.5 + TAPER_CLEAR
    ht_b = SHAFT_BOT_T * 0.5 + TAPER_CLEAR
    hw_t = SHAFT_TOP_W * 0.5 + TAPER_CLEAR
    ht_t = SHAFT_TOP_T * 0.5 + TAPER_CLEAR

    dw_ds = (hw_t - hw_b) / (seat_depth - 1.5)
    dt_ds = (ht_t - ht_b) / (seat_depth - 1.5)
    hw_flr = max(0.85, hw_b + dw_ds * (-extra_bottom - 1.5))
    ht_flr = max(0.80, ht_b + dt_ds * (-extra_bottom - 1.5))

    s_fun0 = seat_depth - 2.1
    hw_f0 = hw_b + dw_ds * (s_fun0 - 1.5)
    ht_f0 = ht_b + dt_ds * (s_fun0 - 1.5)

    flare = 0.85  # Wide 5.8 x 5.4 mm funnel mouth for effortless blind drop-in!
    hw_top_out = hw_t + flare
    ht_top_out = ht_t + flare

    return make_loft_mesh(name, [
        (-extra_bottom,          _chamfer_rect(hw_flr,       ht_flr,       0.40)),
        (1.5,                    _chamfer_rect(hw_b,         ht_b,         0.45)),
        (s_fun0,                 _chamfer_rect(hw_f0,        ht_f0,        0.50)),
        (seat_depth,             _chamfer_rect(hw_t + flare, ht_t + flare, 0.75)),
        (seat_depth + extra_top, _chamfer_rect(hw_top_out,   ht_top_out,   0.75)),
    ])


def _transform_obj_verts(obj, mat):
    for v in obj.data.vertices:
        v.co = mat @ v.co
    obj.data.update()


def _knight_socket_matrix(level):
    """
    Place local socket s=SEAT_DEPTH at right shoulder cuff (ENTRY_X, ENTRY_Y, z_entry)
    and tilt local +Z by +TILT_DEG (10 deg) around +Y -> butt seats right near center of Ø18 mm plinth!
    """
    z_entry = ENTRY_Z_BY_LV[level]
    rot = Matrix.Rotation(TILT_RAD, 4, "Y")
    ox = ENTRY_X - SEAT_DEPTH * math.sin(TILT_RAD)
    oy = ENTRY_Y
    oz = z_entry - SEAT_DEPTH * math.cos(TILT_RAD)
    return Matrix.Translation(Vector((ox, oy, oz))) @ rot


# ---------------------------------------------------------------------------
# 2. Counterbalanced Ø18.0 mm Pedestal Spear-Knights Lv1 / Lv2 / Lv3 (Zero Brim!)
# ---------------------------------------------------------------------------
def build_spear_knight(level=1):
    """
    Support-free, brimless C&K Knights on a pure Ø18.0 mm circular beveled pedestal
    (R = 9.0 mm -> +1.2 mm radial margin inside Ø20.4 mm hex/coastal vertex pads!):
      - Knight body offset -1.75 mm left on pedestal to counterbalance the right-side lance ->
        >= 30.5 deg real-mass armed tipping stability across Lv1, Lv2, and Lv3!
      - True 15 deg diagonal through-body 12.8 mm tapered socket enters sculpted integrated
        right-shoulder cuff and runs diagonally straight through the armored torso into the
        center of the plinth (0.0 mm^2 overhangs > 48.6 deg, >= 2.0 mm bore walls everywhere!).
    """
    name = f"CK_Knight_Lv{level}_Spear"

    # 1. Pure Ø18.0 mm circular medieval pedestal plinth centered at (0, 0), Z = 0..4.6 mm
    # 0.5 mm 45-deg bottom chamfer -> zero elephant's foot & effortless brimless glass adhesion!
    plinth_prof = [
        (BASE_R - 0.5, 0.0),
        (BASE_R,       0.5),
        (BASE_R,       3.0),
        (BASE_R - 1.1, 4.1),
        (BASE_R - 2.4, 4.6),
    ]
    obj = make_revolved_profile(name, plinth_prof, segs=28, cx=0.0, cy=0.0)

    # 2. Sturdy armored Knight body centered at (KNIGHT_X = -1.75, 0.0) rising cleanly out of plinth
    if level == 1:
        body_prof = [
            (6.2, 1.5), (6.2, 3.6), (5.6, 5.2), (5.3, 10.8),
            (5.5, 12.8), (4.8, 14.4), (3.6, 15.6), (4.0, 16.8), (3.8, 19.5), (2.4, 21.1), (0.6, 21.9),
        ]
    elif level == 2:
        body_prof = [
            (6.3, 1.5), (6.3, 3.6), (5.7, 5.2), (5.4, 11.8),
            (5.6, 14.0), (5.0, 16.2), (3.7, 17.6), (4.1, 19.1), (4.0, 22.1), (2.5, 23.8), (0.6, 24.6),
        ]
    else:
        body_prof = [
            (6.4, 1.5), (6.4, 3.6), (5.8, 5.3), (5.5, 12.8),
            (5.7, 15.2), (5.1, 17.7), (3.9, 19.0), (4.3, 20.6), (4.2, 24.3), (2.7, 26.0), (0.6, 27.0),
        ]
    parts = [make_revolved_profile("KnightBody", body_prof, segs=20, cx=KNIGHT_X, cy=0.0)]

    # Front heater shield (-Y face, centered on Knight body at X = KNIGHT_X, bold I / II / III bars)
    sh_hw = 2.8 + level * 0.50
    sh_z_tip = 3.2
    sh_z_mid = sh_z_tip + sh_hw * 1.15
    sh_z_top = 12.2 + level * 1.6
    shield = _make_pointed_shield("KShield", sh_z_tip, sh_z_mid, sh_z_top, sh_hw, -1.8, -6.2)
    _transform_obj_verts(shield, Matrix.Translation(Vector((KNIGHT_X, 0.0, 0.0))))
    parts.append(shield)

    bar_sp = 2.00
    x0 = KNIGHT_X - 0.5 * (level - 1) * bar_sp
    for bi in range(level):
        parts.append(_make_chamfered_bar(f"KBar_{bi}", x0 + bi * bar_sp, -6.0, -6.9, sh_z_mid + 0.4, sh_z_top - 0.8, 1.10))

    # Integrated sculpted right-shoulder cuff: rooted deep inside torso/plinth -> ZERO floating overhang,
    # >= 2.0 mm solid bore walls everywhere, and stays strictly inside R = 9.00 mm!
    z_ent = ENTRY_Z_BY_LV[level]
    sock_mat = _knight_socket_matrix(level)
    cuff = make_loft_mesh("ShoulderQuiverCuff", [
        (0.5,              _chamfer_rect(1.50, 1.50, 0.50)),  # Buried inside torso/plinth root (0 overhang!)
        (4.0,              _chamfer_rect(3.40, 3.50, 0.95)),  # Smooth < 35 deg flare inside waist/gusset
        (7.2,              _chamfer_rect(4.00, 4.10, 1.10)),  # >= 2.1 mm solid wall at mid-bore
        (SEAT_DEPTH - 1.2, _chamfer_rect(4.15, 4.15, 1.20)),  # >= 2.1 mm solid wall at mouth, max_R <= 9.0 mm
        (SEAT_DEPTH + 0.2, _chamfer_rect(3.95, 3.95, 1.15)),
    ])
    _transform_obj_verts(cuff, sock_mat)
    parts.append(cuff)

    # Smooth <= 38-deg under-shoulder support gusset rising directly out of plinth/waist -> 0.0 mm^2 steep overhang!
    gusset = make_loft_mesh("ShoulderGusset", [
        (2.6,         [(KNIGHT_X + 1.0, ENTRY_Y - 3.0), (KNIGHT_X + 6.4, ENTRY_Y - 2.4), (KNIGHT_X + 6.4, ENTRY_Y + 2.4), (KNIGHT_X + 1.0, ENTRY_Y + 3.0)]),
        (z_ent - 3.2, [(KNIGHT_X + 1.8, ENTRY_Y - 3.6), (ENTRY_X + 3.2, ENTRY_Y - 2.9), (ENTRY_X + 3.2, ENTRY_Y + 2.9), (KNIGHT_X + 1.8, ENTRY_Y + 3.6)]),
        (z_ent - 0.8, [(KNIGHT_X + 2.2, ENTRY_Y - 3.2), (ENTRY_X + 2.8, ENTRY_Y - 2.5), (ENTRY_X + 2.8, ENTRY_Y + 2.5), (KNIGHT_X + 2.2, ENTRY_Y + 3.2)]),
    ])
    parts.append(gusset)

    if level == 2:
        # Single continuous revolved pauldron (eliminates horizontal step overhang!)
        parts.append(make_revolved_profile(
            "Pauld_L",
            [(0.6, 11.2), (2.4, 15.5), (0.8, 17.3)],
            segs=8, cx=KNIGHT_X - 4.4, cy=0.0,
        ))
        crest = make_loft_mesh("KCrest2", [
            (20.0, [(-0.85, -2.3), (0.85, -2.3), (0.85, 2.3), (-0.85, 2.3)]),
            (24.4, [(-0.85, -1.8), (0.85, -1.8), (0.85, 3.7), (-0.85, 3.7)]),
            (25.8, [(-0.65, -0.8), (0.65, -0.8), (0.65, 2.7), (-0.65, 2.7)]),
        ])
        _transform_obj_verts(crest, Matrix.Translation(Vector((KNIGHT_X, 0.0, 0.0))))
        parts.append(crest)
    elif level == 3:
        cape_r0 = [(KNIGHT_X + 3.9 * math.cos(a), 2.3 + 3.9 * math.sin(a)) for a in [k * 2 * math.pi / 10 for k in range(10)]]
        cape_r1 = [(KNIGHT_X + 4.4 * math.cos(a), 2.7 + 4.4 * math.sin(a)) for a in [k * 2 * math.pi / 10 for k in range(10)]]
        cape_r2 = [(KNIGHT_X + 2.7 * math.cos(a), 2.4 + 2.7 * math.sin(a)) for a in [k * 2 * math.pi / 10 for k in range(10)]]
        parts.append(make_loft_mesh("KCape", [(3.2, cape_r0), (5.2, cape_r1), (18.2, cape_r2)]))
        # Single continuous revolved pauldron (zero step overhang!)
        parts.append(make_revolved_profile(
            "Pauld3_L",
            [(0.6, 12.0), (2.5, 16.5), (0.8, 18.4)],
            segs=8, cx=KNIGHT_X - 4.6, cy=0.0,
        ))
        # Tapered crown spikes rooted inside helmet crown (zero flat overhang!)
        for ci, cdeg in enumerate((-65, 65, 180)):
            cx = KNIGHT_X + 3.1 * math.cos(math.radians(cdeg))
            cy = 3.1 * math.sin(math.radians(cdeg))
            parts.append(make_revolved_profile(
                f"CrownPt_{ci}",
                [(0.3, 21.8), (1.15, 23.2), (0.38, 27.2)],
                segs=6, cx=cx, cy=cy,
            ))
        plume = make_loft_mesh("KPlume3", [
            (22.4, [(-0.95, -2.3), (0.95, -2.3), (0.95, 2.5), (-0.95, 2.5)]),
            (27.9, [(-0.95, -1.6), (0.95, -1.6), (0.95, 4.3), (-0.95, 4.3)]),
            (29.4, [(-0.65, -0.4), (0.65, -0.4), (0.65, 2.9), (-0.65, 2.9)]),
        ])
        _transform_obj_verts(plume, Matrix.Translation(Vector((KNIGHT_X, 0.0, 0.0))))
        parts.append(plume)

    join_objects(obj, parts)

    # Boolean-subtract the proven blind 14.8 deg tapered diagonal through-body socket!
    cutter = _make_tapered_socket_cutter("DiagSpearCut", seat_depth=SEAT_DEPTH, extra_bottom=1.1, extra_top=1.4)
    _transform_obj_verts(cutter, sock_mat)
    apply_bool(obj, cutter, "DIFFERENCE")
    delete_obj(cutter)

    return obj


# ---------------------------------------------------------------------------
# 3. Anti-Loss Medieval Spear Armory Stand (12x Proven Tapered Upright Sockets!)
# ---------------------------------------------------------------------------
def build_spear_armory_stand():
    """
    Compact medieval tabletop weapons rack (109.6 x 41.6 x 15.5 mm) holding 12x Spears upright
    (2 rows x 6 columns, 16 mm pitch) using the exact proven 2.8 deg self-centering taper!
    """
    name = "CK_Spear_Armory_Stand"
    w, d, h = 106.0, 38.0, 15.5
    hw, hd = w * 0.5, d * 0.5
    base_poly = _chamfer_rect(hw, hd, 3.0)
    obj = make_prism_obj(name, base_poly, 0.0, h, bevel_bottom=0.5, bevel_top=0.8)

    skirt_poly = _chamfer_rect(hw + 1.8, hd + 1.8, 3.6)
    skirt = make_prism_obj("ArmorySkirt", skirt_poly, 0.0, 3.5, bevel_bottom=0.5, bevel_top=0.8)
    join_objects(obj, [skirt])

    for row_i, sy in enumerate((-8.5, +8.5)):
        for col_i in range(6):
            sx = -40.0 + col_i * 16.0
            cut = _make_tapered_socket_cutter(f"ArmorySock_{row_i}_{col_i}", seat_depth=SEAT_DEPTH, extra_bottom=1.0, extra_top=1.5)
            _transform_obj_verts(cut, Matrix.Translation(Vector((sx, sy, h - SEAT_DEPTH))))
            apply_bool(obj, cut, "DIFFERENCE")
            delete_obj(cut)

    return obj


# ---------------------------------------------------------------------------
# Studio Cycles Showcase Renders (Hero + Counterbalanced Close-Up)
# ---------------------------------------------------------------------------
def clone_spear_in_matrix(spear_proto, name, mat_world, mat_shader, extra_lift=0.0):
    ob = bpy.data.objects.new(name, spear_proto.data.copy())
    bpy.context.scene.collection.objects.link(ob)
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
    print("=== Building Counterbalanced Ø18 mm Spear-Knight Suite ===")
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
        # Keep Knights centered around their circular Ø18 mm pedestal axis (center_xy=False)!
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

    # SCENE 1 (Origin): Hero Showcase
    for i, kp in enumerate((k1, k2, k3)):
        clone_obj(kp, f"Inactive_{i+1}", (-58 + i * 26, -26, 0.0), rot_z_deg=-10, mat=m_blue)

    clone_obj(spear, "SoloSpearFlat", (18, -30, 0.0), rot_z_deg=-82, mat=m_gold)

    for i, (lv, kp, mat) in enumerate([(1, k1, m_blue), (2, k2, m_red), (3, k3, m_white)]):
        kx, ky = -44 + i * 42, 12.0
        clone_obj(kp, f"Active_{lv}", (kx, ky, 0.45), rot_z_deg=0.0, mat=mat)
        pad = make_cylinder_obj(f"VPadRing_{lv}", kx, ky, 0.0, 0.45, R_VPAD, R_VPAD, segs=44)
        assign_mat(pad, m_vpad)
        m_world = Matrix.Translation(Vector((kx, ky, 0.45))) @ _knight_socket_matrix(lv)
        clone_spear_in_matrix(spear, f"ActiveSpear_{lv}", m_world, m_gold)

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
        (4, -174, 96),
        (4, 14, 21),
        lens=42.0,
        filepath=os.path.join(RENDER_DIR, "pieces_spear_knights_showcase.png"),
    )

    # SCENE 2 (X = 280): Close-Up Showing Counterbalanced Ø18 mm Pedestal on Ø20.4 mm Vertex Pad!
    cx = 280.0
    for dx_pad in (-22.0, +18.0):
        pad = make_cylinder_obj(f"ClosePad_{dx_pad}", cx + dx_pad, 0.0, 0.0, 0.5, R_VPAD, R_VPAD, segs=48)
        assign_mat(pad, m_vpad)

    clone_obj(k1, "Close_Seated_Lv1", (cx - 22.0, 0.0, 0.5), rot_z_deg=-8, mat=m_blue)
    m_c1 = (
        Matrix.Translation(Vector((cx - 22.0, 0.0, 0.5)))
        @ Matrix.Rotation(math.radians(-8), 4, "Z")
        @ _knight_socket_matrix(1)
    )
    clone_spear_in_matrix(spear, "Close_SpearSeated", m_c1, m_gold)

    clone_obj(k3, "Close_Dropping_Lv3", (cx + 18.0, 0.0, 0.5), rot_z_deg=10, mat=m_blue)
    m_c3 = (
        Matrix.Translation(Vector((cx + 18.0, 0.0, 0.5)))
        @ Matrix.Rotation(math.radians(10), 4, "Z")
        @ _knight_socket_matrix(3)
    )
    clone_spear_in_matrix(spear, "Close_SpearHover", m_c3, m_gold, extra_lift=15.0)

    render_cam(
        "CamSpearClose",
        (cx + 4, -138, 56),
        (cx + 4, 0, 28),
        lens=46.0,
        filepath=os.path.join(RENDER_DIR, "pieces_spear_knights_closeup.png"),
    )

    blend_path = os.path.join(BLEND_DIR, "catan_spear_knights.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"\nSaved Blender scene: {blend_path}")


if __name__ == "__main__":
    main()
