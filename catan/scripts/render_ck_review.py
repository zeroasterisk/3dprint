"""
Blender 5.3 Cycles Studio Renderer for Phase 2 Cities & Knights Pieces Visual Review (v2).

Fixes:
  - Uses per-object mesh copies (`src.data.copy()`) so each cloned piece keeps its own distinct color
    (Trade=Yellow, Politics=Blue, Science=Green pegs; Red/Blue/Orange/White player pieces)!
  - Pulls all 3 cameras back cleanly so EVERY piece (Road, Settlement, Wall, City, all 3 Metropolises,
    Lv1-3 Knights inactive & active, Barbarian Ship, Merchant, Robber, and the entire 184x94 mm
    Improvement Board from TRADE/POLIT./SCI. through all 3 City Wall bays) is 100% uncropped!
"""

import math
import os
import sys
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from catan_common import BLEND_DIR, RENDER_DIR, clear_scene
import build_ck_pieces as bcp
from render_board_review import setup_cycles, make_mat, make_m600_mat, assign_mat, render_cam


def clone_distinct(src, name, loc=(0, 0, 0), rot_z_deg=0.0, mat=None):
    obj = bpy.data.objects.new(name, src.data.copy())
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    if mat:
        assign_mat(obj, mat)
    return obj


def setup_lights():
    world = bpy.data.worlds.new("PieceWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.90, 0.92, 0.95, 1.0)
    bg.inputs["Strength"].default_value = 0.72

    bpy.ops.mesh.primitive_plane_add(size=4500, location=(0, 0, -0.1))
    floor = bpy.context.active_object
    assign_mat(floor, make_mat("Oak", (0.76, 0.67, 0.56), roughness=0.60))

    for cx in (-400, 0, 400):
        ld = bpy.data.lights.new(f"Key_{cx}", type="AREA")
        ld.energy = 175000
        ld.size = 220
        ld.color = (1.0, 0.97, 0.92)
        lo = bpy.data.objects.new(f"Key_{cx}", ld)
        bpy.context.scene.collection.objects.link(lo)
        lo.location = (cx + 150, -210, 270)
        lo.rotation_euler = (Vector((cx, 0, 12)) - lo.location).to_track_quat("-Z", "Y").to_euler()

        ld2 = bpy.data.lights.new(f"Fill_{cx}", type="AREA")
        ld2.energy = 90000
        ld2.size = 260
        ld2.color = (0.88, 0.93, 1.0)
        lo2 = bpy.data.objects.new(f"Fill_{cx}", ld2)
        bpy.context.scene.collection.objects.link(lo2)
        lo2.location = (cx - 180, 150, 220)
        lo2.rotation_euler = (Vector((cx, 0, 12)) - lo2.location).to_track_quat("-Z", "Y").to_euler()


def main():
    clear_scene()
    setup_cycles(res_x=1440, res_y=1080, samples=44)
    setup_lights()

    m_red = make_mat("PlayerRed", (0.78, 0.14, 0.12), roughness=0.40)
    m_blue = make_mat("PlayerBlue", (0.12, 0.34, 0.74), roughness=0.40)
    m_orange = make_mat("PlayerOrange", (0.88, 0.44, 0.10), roughness=0.40)
    m_white = make_mat("PlayerWhite", (0.93, 0.92, 0.89), roughness=0.42)
    m_gold = make_mat("SilkGold", (0.88, 0.68, 0.18), roughness=0.26, metallic=0.68)
    m_trade = make_mat("MetTrade", (0.92, 0.74, 0.14), roughness=0.34, metallic=0.25)
    m_pol = make_mat("MetPol", (0.14, 0.38, 0.78), roughness=0.38)
    m_sci = make_mat("MetSci", (0.16, 0.62, 0.28), roughness=0.38)
    m_black = make_mat("BarbBlack", (0.14, 0.14, 0.16), roughness=0.45)
    m_purple = make_mat("MerchPurple", (0.48, 0.16, 0.62), roughness=0.40)
    m_board = make_m600_mat("BoardM600", (0.18, 0.20, 0.23), (0.94, 0.92, 0.86), z_swap=8.05, roughness=0.45)

    road = bcp.build_road()
    settl = bcp.build_settlement()
    wall = bcp.build_city_wall()
    city = bcp.build_city()
    m_tr = bcp.build_metropolis_trade()
    m_po = bcp.build_metropolis_politics()
    m_sc = bcp.build_metropolis_science()
    k1 = bcp.build_knight(1)
    k2 = bcp.build_knight(2)
    k3 = bcp.build_knight(3)
    ring = bcp.build_active_knight_ring()
    ship = bcp.build_barbarian_ship()
    merch = bcp.build_merchant()
    rob = bcp.build_robber()
    board = bcp.build_improvement_board()
    peg = bcp.build_tracker_peg()

    for p in (road, settl, wall, city, m_tr, m_po, m_sc, k1, k2, k3, ring, ship, merch, rob, board, peg):
        p.hide_render = True
        p.hide_viewport = True

    # -----------------------------------------------------------------------
    # SCENE 1 (X = 0): Uncropped Road, Settlement, Wall, City, 3 Solo Metropolises & 3 Stacked Assemblies
    # -----------------------------------------------------------------------
    clone_distinct(road, "S_Road", (-56, -16, 0.0), mat=m_red)
    clone_distinct(settl, "S_Settl", (-33, -16, 0.0), mat=m_red)
    clone_distinct(wall, "S_WallSolo", (-12, -16, 0.0), mat=m_red)
    clone_distinct(city, "S_CitySolo", (11, -16, 0.0), mat=m_red)
    clone_distinct(m_tr, "S_MetTrSolo", (31, -16, 0.0), mat=m_trade)
    clone_distinct(m_po, "S_MetPoSolo", (49, -16, 0.0), mat=m_pol)
    clone_distinct(m_sc, "S_MetScSolo", (67, -16, 0.0), mat=m_sci)

    for idx, (mproto, mmat, pmat, xp) in enumerate([
        (m_tr, m_trade, m_red, -30),
        (m_po, m_pol, m_blue, 6),
        (m_sc, m_sci, m_orange, 42),
    ]):
        clone_distinct(wall, f"StackWall_{idx}", (xp, 20, 0.0), mat=pmat)
        clone_distinct(city, f"StackCity_{idx}", (xp, 20, 3.3), mat=pmat)
        clone_distinct(mproto, f"StackMet_{idx}", (xp, 20, 18.3), mat=mmat)

    render_cam("CamCityStack", (6, -155, 98), (6, 2, 12), lens=44.0,
               filepath=os.path.join(RENDER_DIR, "pieces_city_stack_showcase.png"))

    # -----------------------------------------------------------------------
    # SCENE 2 (X = -400): Uncropped Knights Lv1/2/3 (Inactive & Gold Active) + Ship, Merchant & Robber
    # -----------------------------------------------------------------------
    x2 = -400.0
    for i, kp in enumerate((k1, k2, k3)):
        clone_distinct(kp, f"KInact_{i}", (x2 - 52 + i * 22, -16, 0.0), mat=m_white)
    for i, kp in enumerate((k1, k2, k3)):
        clone_distinct(ring, f"KActRing_{i}", (x2 - 52 + i * 22, 14, 0.0), mat=m_gold)
        clone_distinct(kp, f"KAct_{i}", (x2 - 52 + i * 22, 14, 2.5), mat=m_white)
    clone_distinct(ship, "S_Ship", (x2 + 18, 2, 0.0), rot_z_deg=-25.0, mat=m_black)
    clone_distinct(merch, "S_Merch", (x2 + 42, 2, 0.0), mat=m_purple)
    clone_distinct(rob, "S_Rob", (x2 + 64, 2, 0.0), mat=m_black)

    render_cam("CamKnights", (x2 + 6, -155, 92), (x2 + 6, 0, 12), lens=44.0,
               filepath=os.path.join(RENDER_DIR, "pieces_knights_and_figures.png"))

    # -----------------------------------------------------------------------
    # SCENE 3 (X = +400): Uncropped Full Improvement Board with Yellow/Blue/Green Pegs, Collars & Walls!
    # -----------------------------------------------------------------------
    x3 = 400.0
    clone_distinct(board, "S_Board", (x3, 0, 0.0), mat=m_board)
    well_xs = [-60.0 + i * 17.0 for i in range(6)]
    # Trade (Yellow) at Lv3, Politics (Blue) at Lv4, Science (Green) at Lv2 — proving zero occlusion of SOUTH badges!
    clone_distinct(peg, "PegTrade", (x3 + well_xs[3], +21.5, 4.2), mat=m_trade)
    clone_distinct(peg, "PegPol", (x3 + well_xs[4], -2.5, 4.2), mat=m_pol)
    clone_distinct(peg, "PegSci", (x3 + well_xs[2], -26.5, 4.2), mat=m_sci)

    for si, sy in enumerate((+24.0, -2.0, -28.0)):
        clone_distinct(ring, f"SiloRingA_{si}", (x3 + 52.5, sy, 2.0), mat=m_gold)
        clone_distinct(ring, f"SiloRingB_{si}", (x3 + 52.5, sy, 7.0), mat=m_gold)
        clone_distinct(wall, f"BayWall_{si}", (x3 + 75.0, sy, 4.0), mat=m_red)

    render_cam("CamBoard", (x3, -195, 205), (x3, 0, 4), lens=44.0,
               filepath=os.path.join(RENDER_DIR, "pieces_improvement_board.png"))

    blend_path = os.path.join(BLEND_DIR, "catan_ck_pieces.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Saved Blender pieces assembly: {blend_path}")


if __name__ == "__main__":
    main()
