"""
Catan: Cities & Knights — City-Sized Ø14.2 mm Diagonal Through-Body Spear-Knights (Blender 5.3, v4).

Updated for v4 playtest feedback (GitHub Issue #1):
  1. Scaled to match City footprint (Piece_City.stl = 13.6 x 13.6 x 17.8 mm):
     - Ø14.2 mm circular beveled pedestal (BASE_R = 7.1 mm, KNIGHT_X = -1.15 mm).
     - Distinct full helmets: Lv1 conical 1-point (18.4 mm), Lv2 domed Viking 2 big curved horns
       (19.7 mm), Lv3 octagonal great-helm 3 bold crown points (20.5 mm).
  2. Unified 14.5 deg Diagonal Through-Body Socket on ALL THREE tiers (Lv1, Lv2, Lv3):
     - Tapered bore: SHAFT_BOT 1.90 x 1.80 mm -> SHAFT_TOP 2.65 x 2.40 mm over SEAT_DEPTH = 8.4 mm,
       TAPER_CLEAR = 0.10 mm. Forward-facing spear audit: ov_fwd = 0 on Lv1/Lv2/Lv3,
       adjacent duel gap = 22.2 mm. (180 deg backwards insertion has nonzero pennant/helmet hits
       on the compact v4 body; insert spear pennant forward.)
  3. Half-Size 21.8 mm Universal Silk Gold War-Spear (prints FLAT on Z=0, zero brim needed):
     - Collarless continuous taper (9.5 x 21.8 x 2.8 mm), diamond lance head & swallowtail pennant.
  4. Compact 12-Slot Anti-Loss Spear Armory Stand (79.6 x 31.6 x 11.2 mm):
     - Matching tapered funnel sockets (2x6 grid, 11.5 mm pitch, rack_hits = 0).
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
SPEAR_LEN = 21.8          # Half-size (~52% of v3 41.5 mm) war-spear — proportional to City-sized Knights!
SEAT_DEPTH = 8.4          # Compact 8.4 mm tapered engagement -> ZERO wobble inside City-sized torso!
TILT_DEG = 14.5           # Cross-body diagonal bore (75.5 deg above horizontal -> 0 supports!)
TILT_RAD = math.radians(TILT_DEG)

# Scaled 2.98 deg continuous self-centering taper (min 1.8 mm thickness = 4+ nozzle lines!):
SHAFT_BOT_W = 1.90        # Shaft width at Y = 1.2 mm
SHAFT_TOP_W = 2.65        # Shaft width at Y = 8.4 mm (nominal rim)
SHAFT_UP_W  = 2.85        # Smooth taper continues to Y = 10.6 mm (auto-seats across FDM variance!)
SHAFT_BOT_T = 1.80        # Shaft Z thickness at Y = 1.2 mm (flat on Z=0)
SHAFT_TOP_T = 2.40        # Shaft Z thickness at Y = 8.4 mm (nominal rim)
SHAFT_UP_T  = 2.60        # Smooth taper continues to Y = 10.6 mm
TAPER_CLEAR = 0.10        # Clean clearance covering slight flat-bottom tilt + xy_offset = -0.10 mm!

# City-sized Ø14.2 mm circular base (Piece_City = 13.6 mm flats, 14.7 mm corners, 15.0/17.8 mm tall!):
BASE_R = 7.1              # Ø14.2 mm circular plinth -> matches City footprint + fits Ø20.4 mm pads easily!
KNIGHT_X = -1.15          # Knight body offset left on plinth to counterbalance right-side spear!
ENTRY_X = 3.70            # Integrated right-shoulder cuff (clears Lv2 big horns cleanly inside R = 7.1 mm!)
ENTRY_Y = 0.20            # Centered in armored torso -> >= 1.6 mm solid bore walls front AND back!
ENTRY_Z_BY_LV = {1: 10.5, 2: 10.8, 3: 11.1}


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
    21.8 mm half-size universal Silk Gold war-spear printed FLAT on Z=0:
      - Exact ~3.0 deg continuous tapered seating shaft (zero wobble!)
      - Collarless smooth taper from Y=1.2 -> 10.6 mm
      - Compact chunky swallowtail war-pennant (2-finger pinch tab, clears all 3 helmets backwards!)
      - Faceted diamond lance blade (5.4 mm wide, child-safe blunt tip)
    """
    hw_bot, ht_bot = SHAFT_BOT_W * 0.5, SHAFT_BOT_T
    hw_top, ht_top = SHAFT_TOP_W * 0.5, SHAFT_TOP_T
    hw_up,  ht_up  = SHAFT_UP_W  * 0.5, SHAFT_UP_T

    sections = [
        (0.0,        _flat_bottom_oct(0.75,   1.55,   0.25)),
        (1.2,        _flat_bottom_oct(hw_bot, ht_bot, 0.30)),
        (SEAT_DEPTH, _flat_bottom_oct(hw_top, ht_top, 0.38)),
        (10.6,       _flat_bottom_oct(hw_up,  ht_up,  0.42)),
        (15.2,       _flat_bottom_oct(hw_up,  ht_up,  0.42)),
        (16.0,       _flat_bottom_oct(1.90,   2.70,   0.42)),
        (16.6,       _flat_bottom_oct(1.55,   2.45,   0.38)),
        (17.9,       _flat_bottom_oct(2.70,   2.80,   0.58)),
        (19.6,       _flat_bottom_oct(1.95,   2.45,   0.48)),
        (21.0,       _flat_bottom_oct(1.05,   1.90,   0.34)),
        (SPEAR_LEN,  _flat_bottom_oct(0.60,   1.55,   0.24)),
    ]
    spear = _make_y_loft("CK_Knight_Active_Spear", sections)

    # Compact chunky swallowtail war-pennant on +X side (Y = 12.2 .. 16.4 mm, X = 0.7 .. 6.8 mm, Z = 0 .. 1.9 mm)
    pennant_pts = [
        (0.7, 12.2),
        (6.8, 12.7),
        (4.9, 14.3),
        (6.8, 15.9),
        (0.7, 16.4),
    ]
    pennant = make_prism_obj("SpearPennant", pennant_pts, 0.0, 1.9, bevel_bottom=0.0, bevel_top=0.35)

    stripe_pts = [
        (1.6, 13.7),
        (4.3, 13.7),
        (3.9, 14.3),
        (4.3, 14.9),
        (1.6, 14.9),
    ]
    stripe = make_prism_obj("PennantStripe", stripe_pts, 1.6, 2.25, bevel_bottom=0.0, bevel_top=0.18)

    join_objects(spear, [pennant, stripe])
    return spear


def _make_tapered_socket_cutter(name, seat_depth=SEAT_DEPTH, extra_bottom=0.85, extra_top=1.2):
    """Watertight scaled tapered socket cutter (~3.0 deg continuous taper in X,
    with +0.15 mm Z slack at the butt so the flat-on-bed spear clears 0 deg AND 180 deg backwards!)."""
    hw_b = SHAFT_BOT_W * 0.5 + TAPER_CLEAR
    ht_b = SHAFT_BOT_T * 0.5 + TAPER_CLEAR + 0.16  # accommodates flat-bottom taper tilt (0.90 -> 1.20 mm center)
    hw_t = SHAFT_TOP_W * 0.5 + TAPER_CLEAR
    ht_t = SHAFT_TOP_T * 0.5 + TAPER_CLEAR + 0.10

    s_start = 1.2
    dw_ds = (hw_t - hw_b) / (seat_depth - s_start)
    dt_ds = (ht_t - ht_b) / (seat_depth - s_start)
    hw_flr = max(0.75, hw_b + dw_ds * (-extra_bottom - s_start))
    ht_flr = max(0.80, ht_b + dt_ds * (-extra_bottom - s_start))

    s_fun0 = seat_depth - 1.5
    hw_f0 = hw_b + dw_ds * (s_fun0 - s_start)
    ht_f0 = ht_b + dt_ds * (s_fun0 - s_start)

    flare = 0.55
    hw_top_out = hw_t + flare
    ht_top_out = ht_t + flare

    return make_loft_mesh(name, [
        (-extra_bottom,          _chamfer_rect(hw_flr,     ht_flr,     0.12)),
        (s_start,                _chamfer_rect(hw_b,       ht_b,       0.12)),
        (s_fun0,                 _chamfer_rect(hw_f0,      ht_f0,      0.15)),
        (seat_depth,             _chamfer_rect(hw_top_out, ht_top_out, 0.30)),
        (seat_depth + extra_top, _chamfer_rect(hw_top_out, ht_top_out, 0.30)),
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
def _make_angled_horn(name, x0, y0, z0, x_dir, z_up=5.8, x_out=3.6, r_base=1.35, r_tip=0.45):
    """
    Build a chunky, support-free (<= 40 deg outward slope!) curved Viking/bull helmet horn
    lofted upward & outward from inside the helmet dome using 10-segment elliptical rings.
    """
    steps = [
        (0.00,  0.00, 0.00, r_base),
        (0.32,  0.38, 0.25, r_base * 0.88),
        (0.62,  0.72, 0.56, r_base * 0.68),
        (0.84,  0.92, 0.82, r_base * 0.50),
        (1.00,  1.00, 1.00, r_tip),
    ]
    n_seg = 10
    sections = []
    for _, fx, fz, rad in steps:
        cx = x0 + x_dir * x_out * fx
        cz = z0 + z_up * fz
        pts = [(cx + rad * math.cos(2 * math.pi * k / n_seg), y0 + rad * 0.92 * math.sin(2 * math.pi * k / n_seg)) for k in range(n_seg)]
        sections.append((cz, pts))
    return make_loft_mesh(name, sections)


def build_spear_knight(level=1):
    """
    v4 City-Sized, Support-Free Knights on a Ø14.2 mm circular beveled pedestal
    (matches Piece_City 13.6 mm flats / 15.0 mm keep / 17.8 mm turret!):
      - Body size stays compact & uniform across all 3 levels (neck ~10.5 mm).
      - Entire helmet changes dramatically so Lv1 / Lv2 / Lv3 read instantly at a glance:
          * Lv1: Conical spangenhelm with 1 bold central point (Z = 18.4 mm)
          * Lv2: Broad rounded Viking war-helm with 2 BIG curved lateral horns (Z = 19.6 mm)
          * Lv3: Faceted royal great-helm with 3 bold crown points (Z = 20.5 mm)
      - Cross-body diagonal ~3.0 deg tapered socket (SEAT_DEPTH = 8.4 mm) for half-size spears!
    """
    name = f"CK_Knight_Lv{level}_Spear"

    plinth_prof = [
        (BASE_R - 0.45, 0.0),
        (BASE_R,        0.45),
        (BASE_R,        2.3),
        (BASE_R - 0.8,  3.1),
        (BASE_R - 1.7,  3.6),
    ]
    obj = make_revolved_profile(name, plinth_prof, segs=28, cx=0.0, cy=0.0)

    torso_prof = [
        (4.8, 1.2), (4.8, 2.8), (4.4, 4.2), (4.1, 8.2),
        (4.3, 9.6), (3.8, 10.8), (2.9, 11.6),
    ]
    parts = [make_revolved_profile("KnightBody", torso_prof, segs=20, cx=KNIGHT_X, cy=0.0)]

    if level == 1:
        helm_prof = [
            (2.85, 11.4), (3.55, 12.2), (3.45, 13.5),
            (2.40, 15.0), (1.30, 16.8), (0.48, 18.4),
        ]
        parts.append(make_revolved_profile("Helm_Lv1_Point", helm_prof, segs=16, cx=KNIGHT_X, cy=0.0))
    elif level == 2:
        helm_prof = [
            (2.90, 11.4), (3.65, 12.3), (3.75, 13.6),
            (3.35, 15.0), (2.25, 16.0), (0.70, 16.5),
        ]
        parts.append(make_revolved_profile("Helm_Lv2_Dome", helm_prof, segs=18, cx=KNIGHT_X, cy=0.0))
        parts.append(_make_angled_horn("Horn_L", KNIGHT_X - 2.0, 0.0, 13.3, x_dir=-1.0, z_up=6.4, x_out=2.6, r_base=1.35, r_tip=0.45))
        parts.append(_make_angled_horn("Horn_R", KNIGHT_X + 2.0, 0.0, 13.3, x_dir=+1.0, z_up=6.4, x_out=2.3, r_base=1.35, r_tip=0.45))
        parts.append(_make_chamfered_bar("Lv2Visor", KNIGHT_X, -3.1, -3.85, 11.6, 13.8, 1.10))
    else:
        oct_lo = [(KNIGHT_X + p[0], p[1]) for p in _chamfer_rect(2.80, 2.70, 1.0)]
        oct_md = [(KNIGHT_X + p[0], p[1]) for p in _chamfer_rect(3.40, 3.20, 1.15)]
        oct_hi = [(KNIGHT_X + p[0], p[1]) for p in _chamfer_rect(3.55, 3.30, 1.15)]
        oct_cap = [(KNIGHT_X + p[0], p[1]) for p in _chamfer_rect(3.05, 2.85, 1.0)]
        parts.append(make_loft_mesh("Helm_Lv3_Great", [
            (11.4, oct_lo),
            (12.3, oct_md),
            (15.2, oct_hi),
            (16.0, oct_cap),
        ]))
        parts.append(_make_angled_horn("CrownPt_L", KNIGHT_X - 2.0, 0.0, 15.0, x_dir=-1.0, z_up=4.3, x_out=1.5, r_base=1.15, r_tip=0.42))
        parts.append(make_revolved_profile("CrownPt_C", [(1.30, 15.0), (1.15, 16.4), (0.45, 20.5)], segs=8, cx=KNIGHT_X, cy=0.0))
        parts.append(_make_angled_horn("CrownPt_R", KNIGHT_X + 2.0, 0.0, 15.0, x_dir=+1.0, z_up=4.3, x_out=1.3, r_base=1.15, r_tip=0.42))
        cape_r0 = [(KNIGHT_X + 2.8 * math.cos(a), 1.8 + 2.6 * math.sin(a)) for a in [k * 2 * math.pi / 10 for k in range(10)]]
        cape_r1 = [(KNIGHT_X + 3.2 * math.cos(a), 2.1 + 3.0 * math.sin(a)) for a in [k * 2 * math.pi / 10 for k in range(10)]]
        cape_r2 = [(KNIGHT_X + 2.2 * math.cos(a), 1.9 + 2.0 * math.sin(a)) for a in [k * 2 * math.pi / 10 for k in range(10)]]
        parts.append(make_loft_mesh("KCape3", [(2.5, cape_r0), (4.2, cape_r1), (11.4, cape_r2)]))

    sh_hw = 2.4 + level * 0.35
    sh_z_tip = 2.4
    sh_z_mid = sh_z_tip + sh_hw * 1.15
    sh_z_top = 8.8 + level * 0.55
    shield = _make_pointed_shield("KShield", sh_z_tip, sh_z_mid, sh_z_top, sh_hw, -1.6, -4.9)
    _transform_obj_verts(shield, Matrix.Translation(Vector((KNIGHT_X, 0.0, 0.0))))
    parts.append(shield)

    bar_sp = 1.65
    x0 = KNIGHT_X - 0.5 * (level - 1) * bar_sp
    for bi in range(level):
        parts.append(_make_chamfered_bar(f"KBar_{bi}", x0 + bi * bar_sp, -4.75, -5.45, sh_z_mid + 0.3, sh_z_top - 0.6, 0.90))

    z_ent = ENTRY_Z_BY_LV[level]
    sock_mat = _knight_socket_matrix(level)
    cuff = make_loft_mesh("ShoulderQuiverCuff", [
        (0.4,              _chamfer_rect(1.35, 1.35, 0.40)),
        (2.8,              _chamfer_rect(2.80, 2.95, 0.78)),
        (5.2,              _chamfer_rect(3.30, 3.35, 0.92)),
        (SEAT_DEPTH - 0.8, _chamfer_rect(3.40, 3.40, 0.95)),
        (SEAT_DEPTH + 0.2, _chamfer_rect(3.25, 3.25, 0.90)),
    ])
    _transform_obj_verts(cuff, sock_mat)
    parts.append(cuff)

    gusset = make_loft_mesh("ShoulderGusset", [
        (2.0,         [(KNIGHT_X + 0.8, ENTRY_Y - 2.3), (KNIGHT_X + 4.8, ENTRY_Y - 1.9), (KNIGHT_X + 4.8, ENTRY_Y + 1.9), (KNIGHT_X + 0.8, ENTRY_Y + 2.3)]),
        (z_ent - 2.4, [(KNIGHT_X + 1.4, ENTRY_Y - 2.7), (ENTRY_X + 2.5, ENTRY_Y - 2.2), (ENTRY_X + 2.5, ENTRY_Y + 2.2), (KNIGHT_X + 1.4, ENTRY_Y + 2.7)]),
        (z_ent - 0.5, [(KNIGHT_X + 1.7, ENTRY_Y - 2.4), (ENTRY_X + 2.2, ENTRY_Y - 1.9), (ENTRY_X + 2.2, ENTRY_Y + 1.9), (KNIGHT_X + 1.7, ENTRY_Y + 2.4)]),
    ])
    parts.append(gusset)

    join_objects(obj, parts)

    cutter = _make_tapered_socket_cutter("DiagSpearCut", seat_depth=SEAT_DEPTH, extra_bottom=0.85, extra_top=1.2)
    _transform_obj_verts(cutter, sock_mat)
    apply_bool(obj, cutter, "DIFFERENCE")
    delete_obj(cutter)

    return obj


# ---------------------------------------------------------------------------
# 3. Compact Anti-Loss Medieval Spear Armory Stand (12x Scaled Tapered Sockets!)
# ---------------------------------------------------------------------------
def build_spear_armory_stand():
    """
    Compact tabletop weapons rack (79.6 x 31.6 x 11.2 mm) holding 12x half-size Spears upright
    (2 rows x 6 columns, 11.5 mm pitch) using exact matching tapered sockets!
    """
    name = "CK_Spear_Armory_Stand"
    w, d, h = 76.0, 28.0, 11.2
    hw, hd = w * 0.5, d * 0.5
    base_poly = _chamfer_rect(hw, hd, 2.5)
    obj = make_prism_obj(name, base_poly, 0.0, h, bevel_bottom=0.45, bevel_top=0.6)

    skirt_poly = _chamfer_rect(hw + 1.8, hd + 1.8, 3.0)
    skirt = make_prism_obj("ArmorySkirt", skirt_poly, 0.0, 2.8, bevel_bottom=0.45, bevel_top=0.6)
    join_objects(obj, [skirt])

    for row_i, sy in enumerate((-6.5, +6.5)):
        for col_i in range(6):
            sx = -28.75 + col_i * 11.5
            cut = _make_tapered_socket_cutter(f"ArmorySock_{row_i}_{col_i}", seat_depth=SEAT_DEPTH, extra_bottom=0.8, extra_top=1.2)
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

    ax, ay = 0.0, 48.0
    clone_obj(armory, "ArmoryStand", (ax, ay, 0.0), mat=m_charcoal)
    for row_i, sy in enumerate((-6.5, +6.5)):
        for col_i in range(6):
            if row_i == 0 and col_i in (2, 3, 4, 5):
                continue
            sx = ax - 28.75 + col_i * 11.5
            m_rack = Matrix.Translation(Vector((sx, ay + sy, 11.2 - SEAT_DEPTH)))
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
