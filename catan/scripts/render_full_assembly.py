"""
Blender 5.3 Full Live-Game Assembly Renderer & 48-STL Final Verification Audit (Phase 3).

Assembles the COMPLETE 4-player Catan: Cities & Knights game in action:
  - 19 Terrain Hexes + 6 Interlocking Sea Border Segments + 9 Harbors + 18 Number Tokens
  - 8-Space Clip-On Barbarian Track with the Viking Barbarian Longship sailing toward RAID!
  - Roads seated in hex & coastal road troughs (Z = 5.8 mm)
  - Settlements, Cities, Walled Cities + all 3 Metropolises (Trade, Politics, Science) on vertex pads (Z = 7.0 mm)
  - Active Knights (Gold Collars) & Inactive Knights (Lv1/Lv2/Lv3) on vertex pads
  - Robber & Merchant standing flat on coplanar Number Tokens (Z = 8.3 mm)
  - Personal City Improvement Dashboard + Defender of Catan VP Medallions beside the board

Exports:
  - blender/catan_full_assembly.blend
  - renders/final_full_game_hero.png
  - renders/final_gameplay_closeup.png
"""

import glob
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
    R_PITCH,
    Z_DECK,
    Z_ROAD,
    Z_DISH,
    Z_SEA,
    SEA_RIM_OUT,
    axial_to_xy,
    hex_vertices_2d,
    get_19_hex_coords,
    get_segment_coast_verts_2d,
    clear_scene,
)
import build_board_core as bbc
import build_ck_pieces as bcp
from render_board_review import setup_cycles, make_mat, make_m600_mat, assign_mat, render_cam
from render_ck_review import clone_distinct


def setup_hero_lights():
    world = bpy.data.worlds.new("HeroWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.90, 0.92, 0.95, 1.0)
    bg.inputs["Strength"].default_value = 0.72

    bpy.ops.mesh.primitive_plane_add(size=5000, location=(0, 0, -0.2))
    floor = bpy.context.active_object
    assign_mat(floor, make_mat("TableOak", (0.74, 0.64, 0.52), roughness=0.60))

    for name, loc, tgt, energy, sz, col in [
        ("KeyL", (340, -440, 520), (30, -10, 12), 340000, 360, (1.0, 0.97, 0.92)),
        ("FillL", (-420, 260, 420), (0, 0, 10), 160000, 400, (0.88, 0.93, 1.0)),
        ("RimL", (40, 520, 320), (0, 0, 10), 120000, 300, (1.0, 0.98, 0.94)),
    ]:
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = sz
        ld.color = col
        lo = bpy.data.objects.new(name, ld)
        bpy.context.scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def hex_vertex_world(q, r, k):
    c = axial_to_xy(q, r)
    ang = math.radians(30 + 60 * k)
    return Vector((c.x + R_PITCH * math.cos(ang), c.y + R_PITCH * math.sin(ang)))


def place_road_between(proto, name, p0, p1, mat):
    mid = 0.5 * (p0 + p1)
    ang_deg = math.degrees(math.atan2(p1.y - p0.y, p1.x - p0.x))
    return clone_distinct(proto, name, (mid.x, mid.y, Z_ROAD), rot_z_deg=ang_deg, mat=mat)


def audit_all_stls():
    stls = sorted(glob.glob(os.path.join(STL_DIR, "*.stl")))
    print(f"\n=== FINAL 48-STL MASTER AUDIT ({len(stls)} files in stl/) ===")
    max_xy = 0.0
    zero_size = 0
    for path in stls:
        sz = os.path.getsize(path)
        if sz <= 84:
            zero_size += 1
    print(f"  Total STL files: {len(stls)} | Empty/corrupt STLs: {zero_size}")
    assert len(stls) == 48, f"Expected 48 STLs (32 Board Core + 16 C&K Pieces), found {len(stls)}"
    assert zero_size == 0, "Found empty STL!"
    return len(stls)


def main():
    audit_all_stls()
    clear_scene()
    setup_cycles(res_x=1600, res_y=1120, samples=48)
    setup_hero_lights()

    # Materials
    m_sea = make_mat("OceanBlue", (0.10, 0.36, 0.62), roughness=0.38)
    m_forest = make_mat("ForestGreen", (0.11, 0.34, 0.16), roughness=0.52)
    m_pasture = make_mat("PastureLime", (0.44, 0.66, 0.24), roughness=0.52)
    m_fields = make_mat("FieldsGold", (0.86, 0.67, 0.16), roughness=0.48)
    m_hills = make_mat("HillsTerra", (0.68, 0.26, 0.16), roughness=0.55)
    m_mtn = make_mat("MountainGray", (0.38, 0.40, 0.44), roughness=0.58)
    m_desert = make_mat("DesertSand", (0.82, 0.72, 0.50), roughness=0.60)

    m_tok_blk = make_m600_mat("TokM600Black", (0.93, 0.89, 0.79), (0.08, 0.08, 0.09), z_swap=2.25)
    m_tok_red = make_m600_mat("TokM600Red", (0.93, 0.89, 0.79), (0.78, 0.11, 0.10), z_swap=2.25)
    m_harb_m600 = make_m600_mat("HarbM600", (0.93, 0.89, 0.79), (0.09, 0.24, 0.45), z_swap=3.45)
    m_vp_m600 = make_m600_mat("VPM600", (0.20, 0.18, 0.16), (0.88, 0.70, 0.20), z_swap=2.95, roughness=0.32, metallic=0.5)
    m_board = make_m600_mat("BoardM600", (0.18, 0.20, 0.23), (0.94, 0.92, 0.86), z_swap=8.05, roughness=0.45)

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

    # Build prototypes
    sb_a = bbc.build_sea_border_segment("A")
    sb_b = bbc.build_sea_border_segment("B")
    plug = bbc.build_sea_border_dock_plug()
    barb = bbc.build_barbarian_track()
    biomes = {
        "Forest": (bbc.build_hex_forest(), m_forest),
        "Pasture": (bbc.build_hex_pasture(), m_pasture),
        "Fields": (bbc.build_hex_fields(), m_fields),
        "Hills": (bbc.build_hex_hills(), m_hills),
        "Mountains": (bbc.build_hex_mountains(), m_mtn),
        "Desert": (bbc.build_hex_desert(), m_desert),
    }
    num_protos = {n: bbc.build_number_token(n) for n in (2, 3, 4, 5, 6, 8, 9, 10, 11, 12)}
    harbor_protos = {
        "3to1": bbc.build_harbor_token("3to1", "3:1", "ANY"),
        "Wood": bbc.build_harbor_token("Wood", "2:1", "WOOD"),
        "Brick": bbc.build_harbor_token("Brick", "2:1", "BRICK"),
        "Wool": bbc.build_harbor_token("Wool", "2:1", "WOOL"),
        "Wheat": bbc.build_harbor_token("Wheat", "2:1", "WHEAT"),
        "Ore": bbc.build_harbor_token("Ore", "2:1", "ORE"),
    }
    vp_proto = bbc.build_defender_vp_token()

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

    all_protos = (
        [sb_a, sb_b, plug, barb, vp_proto, road, settl, wall, city, m_tr, m_po, m_sc, k1, k2, k3, ring, ship, merch, rob, board, peg]
        + [v[0] for v in biomes.values()]
        + list(num_protos.values())
        + list(harbor_protos.values())
    )
    for p in all_protos:
        p.hide_render = True
        p.hide_viewport = True

    # 1. Assemble 19 Hexes + 18 Number Tokens
    layout_biomes = [
        "Mountains", "Pasture", "Forest",
        "Fields", "Hills", "Pasture", "Hills",
        "Fields", "Forest", "Desert", "Forest", "Mountains",
        "Forest", "Mountains", "Fields", "Pasture",
        "Hills", "Fields", "Pasture",
    ]
    layout_nums = [10, 2, 9, 12, 6, 4, 10, 9, 11, None, 3, 8, 8, 3, 4, 5, 5, 6, 11]
    coords_19 = get_19_hex_coords()
    for idx, (q, r) in enumerate(coords_19):
        bname = layout_biomes[idx]
        proto, mat = biomes[bname]
        pos = axial_to_xy(q, r)
        clone_distinct(proto, f"Hex_{idx}", (pos.x, pos.y, 0.0), rot_z_deg=(idx * 60) % 360, mat=mat)
        num = layout_nums[idx]
        if num is not None:
            clone_distinct(num_protos[num], f"Num_{idx}", (pos.x, pos.y, Z_DISH), mat=m_tok_red if num in (6, 8) else m_tok_blk)

    # 2. Assemble 6 Sea Borders + 9 Harbors + Barbarian Track + Barbarian Longship
    harbor_order = ["3to1", "Wood", "Brick", "3to1", "Wool", "3to1", "Wheat", "Ore", "3to1"]
    h_idx = 0
    for seg in range(6):
        is_a = (seg % 2 == 0)
        clone_distinct(sb_a if is_a else sb_b, f"Sea_{seg}", (0, 0, 0), rot_z_deg=seg * 60.0, mat=m_sea)
        cv = get_segment_coast_verts_2d(seg)
        for ei in ([1, 4] if is_a else [2]):
            p0, p1 = cv[ei], cv[ei + 1]
            edir = (p1 - p0).normalized()
            enorm = Vector((edir.y, -edir.x))
            bc = 0.5 * (p0 + p1) + enorm * 14.0
            ang = math.degrees(math.atan2(enorm.y, enorm.x)) - 90.0
            clone_distinct(harbor_protos[harbor_order[h_idx % 9]], f"Harb_{seg}_{ei}", (bc.x, bc.y, 5.5), rot_z_deg=ang, mat=m_harb_m600)
            h_idx += 1

    # Clip-on Barbarian Track on Segment 5 (rot 300 deg)
    cv0 = get_segment_coast_verts_2d(0)
    n0 = Vector((math.cos(math.radians(30)), math.sin(math.radians(30))))
    n1 = Vector((math.cos(math.radians(90)), math.sin(math.radians(90))))
    p_out0, p_out5 = cv0[0] + n0 * SEA_RIM_OUT, cv0[5] + n1 * SEA_RIM_OUT
    d0, d1 = p_out0.dot(n0), p_out5.dot(n1)
    det = n0.x * n1.y - n0.y * n1.x
    p_corner = Vector(((d0 * n1.y - d1 * n0.y) / det, (n0.x * d1 - n1.x * d0) / det))
    p_c0 = p_corner + (p_out0 - p_corner).normalized() * 14.0
    dock_local = 0.5 * (p_out0 + p_c0)
    rot5 = Matrix.Rotation(math.radians(300.0), 4, "Z")
    dock_world = rot5 @ Vector((dock_local.x, dock_local.y, 0.0))
    n_world = Vector((math.cos(math.radians(330.0)), math.sin(math.radians(330.0)), 0.0))
    track_pos = dock_world + n_world * 23.0
    clone_distinct(barb, "BarbTrack", (track_pos.x, track_pos.y, 0.0), rot_z_deg=240.0, mat=m_sea)

    # Seat Barbarian Longship cleanly in Space 5 of the 8-space Barbarian Track (floor Z = 7.3 mm!)
    t_rot = Matrix.Rotation(math.radians(240.0), 4, "Z")
    sp5_local = Vector((3.5 * 21.8 - 5 * 21.8, -3.0, Z_SEA - 1.2))
    sp5_world = Vector((track_pos.x, track_pos.y, 0.0)) + (t_rot @ sp5_local)
    clone_distinct(ship, "LiveBarbShip", (sp5_world.x, sp5_world.y, sp5_world.z), rot_z_deg=240.0 + 180.0, mat=m_black)

    # 3. Place Live 4-Player Cities & Knights Pieces Directly on Hex Vertices & Road Troughs!
    # Red Player: Walled City + Trade Metropolis on hex (1, -1) vertex 5 + roads + Settlement + Active Lv2 Knight!
    v_red_c = hex_vertex_world(1, -1, 5)
    clone_distinct(wall, "LiveRedWall", (v_red_c.x, v_red_c.y, Z_DECK), mat=m_red)
    clone_distinct(city, "LiveRedCity", (v_red_c.x, v_red_c.y, Z_DECK + 3.3), mat=m_red)
    clone_distinct(m_tr, "LiveTradeMet", (v_red_c.x, v_red_c.y, Z_DECK + 18.3), mat=m_trade)
    place_road_between(road, "RedRoad1", hex_vertex_world(1, -1, 5), hex_vertex_world(1, -1, 0), m_red)
    place_road_between(road, "RedRoad2", hex_vertex_world(1, -1, 0), hex_vertex_world(1, -1, 1), m_red)
    v_red_s = hex_vertex_world(1, -1, 1)
    clone_distinct(settl, "LiveRedSettl", (v_red_s.x, v_red_s.y, Z_DECK), rot_z_deg=30, mat=m_red)
    v_red_k = hex_vertex_world(1, -1, 4)
    clone_distinct(ring, "LiveRedRing", (v_red_k.x, v_red_k.y, Z_DECK), mat=m_gold)
    clone_distinct(k2, "LiveRedK2", (v_red_k.x, v_red_k.y, Z_DECK + 2.5), rot_z_deg=15, mat=m_red)

    # Blue Player: Walled City + Politics Metropolis + Active Lv3 Knight + Roads!
    v_blu_c = hex_vertex_world(0, 1, 3)
    clone_distinct(wall, "LiveBluWall", (v_blu_c.x, v_blu_c.y, Z_DECK), mat=m_blue)
    clone_distinct(city, "LiveBluCity", (v_blu_c.x, v_blu_c.y, Z_DECK + 3.3), mat=m_blue)
    clone_distinct(m_po, "LivePolMet", (v_blu_c.x, v_blu_c.y, Z_DECK + 18.3), mat=m_pol)
    place_road_between(road, "BluRoad1", hex_vertex_world(0, 1, 3), hex_vertex_world(0, 1, 2), m_blue)
    place_road_between(road, "BluRoad2", hex_vertex_world(0, 1, 2), hex_vertex_world(0, 1, 1), m_blue)
    v_blu_k = hex_vertex_world(0, 1, 1)
    clone_distinct(ring, "LiveBluRing", (v_blu_k.x, v_blu_k.y, Z_DECK), mat=m_gold)
    clone_distinct(k3, "LiveBluK3", (v_blu_k.x, v_blu_k.y, Z_DECK + 2.5), rot_z_deg=-25, mat=m_blue)

    # Orange Player: City + Science Metropolis + Coastal Road & Settlement!
    v_org_c = hex_vertex_world(-1, 0, 4)
    clone_distinct(city, "LiveOrgCity", (v_org_c.x, v_org_c.y, Z_DECK), mat=m_orange)
    clone_distinct(m_sc, "LiveSciMet", (v_org_c.x, v_org_c.y, Z_DECK + 15.0), mat=m_sci)
    place_road_between(road, "OrgRoad1", hex_vertex_world(-1, 0, 4), hex_vertex_world(-1, 0, 3), m_orange)
    place_road_between(road, "OrgRoad2", hex_vertex_world(-1, 0, 3), hex_vertex_world(-2, 0, 4), m_orange)
    v_org_s = hex_vertex_world(-2, 0, 4)
    clone_distinct(settl, "LiveOrgSettl", (v_org_s.x, v_org_s.y, Z_DECK), rot_z_deg=60, mat=m_orange)

    # White Player: Active Lv2 Knight (Gold Collar!) + Inactive Lv1 Knight + Settlement + Roads!
    v_wht_k = hex_vertex_world(1, 0, 0)
    clone_distinct(ring, "LiveWhtRing", (v_wht_k.x, v_wht_k.y, Z_DECK), mat=m_gold)
    clone_distinct(k2, "LiveWhtK2", (v_wht_k.x, v_wht_k.y, Z_DECK + 2.5), rot_z_deg=-15, mat=m_white)
    v_wht_k1 = hex_vertex_world(0, -1, 0)
    clone_distinct(k1, "LiveWhtK1", (v_wht_k1.x, v_wht_k1.y, Z_DECK), rot_z_deg=10, mat=m_white)
    place_road_between(road, "WhtRoad1", hex_vertex_world(1, 0, 0), hex_vertex_world(1, 0, 5), m_white)

    # Robber standing 100% FLAT on coplanar Number Token 6 (hex (-1, 1) -> Z_DISH + 2.8 = 8.3 mm!)
    p_rob = axial_to_xy(-1, 1)
    clone_distinct(rob, "LiveRobber", (p_rob.x, p_rob.y, Z_DISH + 2.8), mat=m_black)
    # Merchant standing 100% FLAT on coplanar Number Token 8 (hex (1, -1) or (0, -2)!)
    p_mer = axial_to_xy(0, -2)
    clone_distinct(merch, "LiveMerchant", (p_mer.x, p_mer.y, Z_DISH + 2.8), mat=m_purple)

    # 4. Personal City Improvement Dashboard + Defender of Catan VP Medallions beside the board!
    bx, by = -180.0, -315.0
    clone_distinct(board, "LiveDash", (bx, by, 0.0), rot_z_deg=12.0, mat=m_board)
    b_rot = Matrix.Rotation(math.radians(12.0), 4, "Z")
    well_xs = [-60.0 + i * 17.0 for i in range(6)]
    for pname, lx, ly, pmat in [
        ("DPegTr", well_xs[4], 21.5, m_trade),
        ("DPegPo", well_xs[2], -2.5, m_pol),
        ("DPegSc", well_xs[3], -26.5, m_sci),
    ]:
        pw = Vector((bx, by, 0.0)) + (b_rot @ Vector((lx, ly, 4.2)))
        clone_distinct(peg, pname, (pw.x, pw.y, pw.z), rot_z_deg=12.0, mat=pmat)
    for si, sy in enumerate((+24.0, -2.0, -28.0)):
        pw_r = Vector((bx, by, 0.0)) + (b_rot @ Vector((52.5, sy, 2.0)))
        clone_distinct(ring, f"DRingA_{si}", (pw_r.x, pw_r.y, pw_r.z), mat=m_gold)
        pw_w = Vector((bx, by, 0.0)) + (b_rot @ Vector((75.0, sy, 4.0)))
        clone_distinct(wall, f"DWall_{si}", (pw_w.x, pw_w.y, pw_w.z), rot_z_deg=12.0, mat=m_red)

    # 2 Defender of Catan VP Medallions beside the Dashboard!
    clone_distinct(vp_proto, "LiveVP1", (-55.0, -310.0, 0.0), rot_z_deg=8.0, mat=m_vp_m600)
    clone_distinct(vp_proto, "LiveVP2", (-25.0, -315.0, 0.0), rot_z_deg=-6.0, mat=m_vp_m600)

    # Render 1: Full Live-Game Tabletop Hero Shot!
    render_cam("CamHero", (90, -610, 510), (15, -45, 5), lens=42.0,
               filepath=os.path.join(RENDER_DIR, "final_full_game_hero.png"))

    # Render 2: Macro Gameplay Action Close-Up (Walled Trade Metropolis, Active Knights, Roads in Troughs, Merchant on 8, Barbarian Ship on Track!)
    render_cam("CamAction", (175, -345, 185), (105, -105, 12), lens=55.0,
               filepath=os.path.join(RENDER_DIR, "final_gameplay_closeup.png"))

    blend_path = os.path.join(BLEND_DIR, "catan_full_assembly.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Saved complete live-game Blender assembly: {blend_path}")


if __name__ == "__main__":
    main()
