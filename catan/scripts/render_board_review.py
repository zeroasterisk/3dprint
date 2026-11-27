"""
Blender 5.3 Cycles Studio Renderer for Board Core Visual Review (Phase 1, v2).

Upgrades:
  - Bright, crisp studio lighting + 4500 mm seamless warm oak tabletop
  - All 8 biomes framed cleanly uncropped in `board_biomes_closeup.png`
  - True 2-color top-layer M600 preview materials on Number Tokens, Harbors & Defender VP
  - Exact harbor trapezoid alignment in Sea Border bays (narrow edge toward coast)
"""

import math
import os
import sys
import bpy
from mathutils import Vector, Matrix

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from catan_common import (
    BLEND_DIR,
    RENDER_DIR,
    Z_DISH,
    SEA_RIM_OUT,
    axial_to_xy,
    get_19_hex_coords,
    get_segment_coast_verts_2d,
    clear_scene,
)
import build_board_core as bbc


def setup_cycles(res_x=1440, res_y=1080, samples=40):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        scene.cycles.device = "GPU"
    except Exception:
        scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.35


def make_mat(name, color, roughness=0.45, metallic=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def make_m600_mat(name, base_color, top_color, z_swap, roughness=0.42, metallic=0.0):
    """Shader that previews a real single-pause M600 filament swap at local Z = z_swap!"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    tex = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    cmp = nodes.new("ShaderNodeMath")
    cmp.operation = "GREATER_THAN"
    cmp.inputs[1].default_value = z_swap
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (*base_color, 1.0)
    mix.inputs[7].default_value = (*top_color, 1.0)

    links.new(tex.outputs["Object"], sep.inputs["Vector"])
    links.new(sep.outputs["Z"], cmp.inputs[0])
    links.new(cmp.outputs["Value"], mix.inputs["Factor"])
    links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    return mat


def assign_mat(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def setup_studio_lights():
    world = bpy.data.worlds.new("StudioWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.90, 0.92, 0.95, 1.0)
    bg.inputs["Strength"].default_value = 0.70

    bpy.ops.mesh.primitive_plane_add(size=5000, location=(0, 0, -0.2))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    assign_mat(floor, make_mat("TableOak", (0.76, 0.67, 0.56), roughness=0.62))

    def add_area(name, loc, target, energy, size, color=(1, 1, 1)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        bpy.context.scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return lo

    # Bright studio lighting covering all 3 scene zones (X = -950, 0, +950)
    for cx in (-950, 0, 950):
        add_area(f"Key_{cx}", (cx + 260, -320, 440), (cx, 0, 10), 260000, 300, (1.0, 0.97, 0.92))
        add_area(f"Fill_{cx}", (cx - 300, 220, 360), (cx, 0, 10), 130000, 340, (0.88, 0.93, 1.0))


def render_cam(name, loc, target, lens=50.0, filepath=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_end = 6000.0
    co = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(co)
    co.location = loc
    co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = co
    if filepath:
        bpy.context.scene.render.filepath = filepath
        bpy.ops.render.render(write_still=True)
        print(f"  Rendered: {os.path.basename(filepath)}")
    return co


def clone_obj(src, name, loc=(0, 0, 0), rot_z_deg=0.0, mat=None):
    obj = bpy.data.objects.new(name, src.data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    if mat:
        assign_mat(obj, mat)
    return obj


def main():
    clear_scene()
    setup_cycles(res_x=1440, res_y=1080, samples=40)
    setup_studio_lights()

    m_sea = make_mat("OceanBlue", (0.10, 0.36, 0.62), roughness=0.38)
    m_forest = make_mat("ForestGreen", (0.11, 0.34, 0.16), roughness=0.52)
    m_pasture = make_mat("PastureLime", (0.44, 0.66, 0.24), roughness=0.52)
    m_fields = make_mat("FieldsGold", (0.86, 0.67, 0.16), roughness=0.48)
    m_hills = make_mat("HillsTerra", (0.68, 0.26, 0.16), roughness=0.55)
    m_mtn = make_mat("MountainGray", (0.38, 0.40, 0.44), roughness=0.58)
    m_desert = make_mat("DesertSand", (0.82, 0.72, 0.50), roughness=0.60)
    m_gold = make_mat("GoldRiver", (0.82, 0.65, 0.22), roughness=0.32, metallic=0.4)
    # Real M600 2-color top-layer swap preview materials!
    m_tok_blk = make_m600_mat("TokM600Black", (0.93, 0.89, 0.79), (0.08, 0.08, 0.09), z_swap=2.25)
    m_tok_red = make_m600_mat("TokM600Red", (0.93, 0.89, 0.79), (0.78, 0.11, 0.10), z_swap=2.25)
    m_harb_m600 = make_m600_mat("HarbM600", (0.93, 0.89, 0.79), (0.09, 0.24, 0.45), z_swap=3.45)
    m_vp_m600 = make_m600_mat("VPM600", (0.20, 0.18, 0.16), (0.88, 0.70, 0.20), z_swap=2.95, roughness=0.32, metallic=0.5)
    m_mag = make_mat("SilkCopper", (0.72, 0.42, 0.22), roughness=0.32, metallic=0.45)

    sb_a = bbc.build_sea_border_segment("A")
    sb_b = bbc.build_sea_border_segment("B")
    barb = bbc.build_barbarian_track()

    biomes = {
        "Forest": (bbc.build_hex_forest(), m_forest),
        "Pasture": (bbc.build_hex_pasture(), m_pasture),
        "Fields": (bbc.build_hex_fields(), m_fields),
        "Hills": (bbc.build_hex_hills(), m_hills),
        "Mountains": (bbc.build_hex_mountains(), m_mtn),
        "Desert": (bbc.build_hex_desert(), m_desert),
        "Ocean": (bbc.build_hex_ocean(), m_sea),
        "Gold_River": (bbc.build_hex_gold_river(), m_gold),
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
    rm_base, rm_cap = bbc.build_rolling_magnet_test()

    for p in [sb_a, sb_b, barb, vp_proto, rm_base, rm_cap] + [v[0] for v in biomes.values()] + list(num_protos.values()) + list(harbor_protos.values()):
        p.hide_render = True
        p.hide_viewport = True

    # -----------------------------------------------------------------------
    # SCENE 1: Full Assembled 4-Player Board
    # -----------------------------------------------------------------------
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
        clone_obj(proto, f"BoardHex_{idx}_{bname}", (pos.x, pos.y, 0.0), rot_z_deg=(idx * 60) % 360, mat=mat)
        num = layout_nums[idx]
        if num is not None:
            tmat = m_tok_red if num in (6, 8) else m_tok_blk
            clone_obj(num_protos[num], f"BoardNum_{idx}_{num}", (pos.x, pos.y, Z_DISH), mat=tmat)

    harbor_order = ["3to1", "Wood", "Brick", "3to1", "Wool", "3to1", "Wheat", "Ore", "3to1"]
    h_idx = 0
    for seg in range(6):
        is_a = (seg % 2 == 0)
        proto = sb_a if is_a else sb_b
        clone_obj(proto, f"BoardSea_{seg}_{'A' if is_a else 'B'}", (0.0, 0.0, 0.0), rot_z_deg=seg * 60.0, mat=m_sea)

        cv = get_segment_coast_verts_2d(seg)
        h_edges = [1, 4] if is_a else [2]
        for ei in h_edges:
            p0, p1 = cv[ei], cv[ei + 1]
            edir = (p1 - p0).normalized()
            enorm = Vector((edir.y, -edir.x))  # outward into ocean (+Y of harbor token!)
            mid = 0.5 * (p0 + p1)
            bay_center = mid + enorm * (5.0 + 9.0)
            # Harbor token has +Y = outward (wide edge), +X = (-enorm.y, enorm.x) = -edir!
            ang_deg = math.degrees(math.atan2(enorm.y, enorm.x)) - 90.0
            hkey = harbor_order[h_idx % len(harbor_order)]
            h_idx += 1
            clone_obj(harbor_protos[hkey], f"BoardHarbor_{seg}_{ei}", (bay_center.x, bay_center.y, 5.5), rot_z_deg=ang_deg, mat=m_harb_m600)

    # Clip-on 8-Space Barbarian Track attached to Segment 5 (Type B, bottom-right)
    cv0 = get_segment_coast_verts_2d(0)
    n0 = Vector((math.cos(math.radians(30)), math.sin(math.radians(30))))
    n1 = Vector((math.cos(math.radians(90)), math.sin(math.radians(90))))
    p_out0 = cv0[0] + n0 * SEA_RIM_OUT
    p_out5 = cv0[5] + n1 * SEA_RIM_OUT
    d0, d1 = p_out0.dot(n0), p_out5.dot(n1)
    det = n0.x * n1.y - n0.y * n1.x
    p_corner = Vector(((d0 * n1.y - d1 * n0.y) / det, (n0.x * d1 - n1.x * d0) / det))
    p_c0 = p_corner + (p_out0 - p_corner).normalized() * 14.0
    dock_local = 0.5 * (p_out0 + p_c0)
    rot5 = Matrix.Rotation(math.radians(300.0), 4, "Z")
    dock_world = rot5 @ Vector((dock_local.x, dock_local.y, 0.0))
    n_world = Vector((math.cos(math.radians(330.0)), math.sin(math.radians(330.0)), 0.0))
    track_pos = dock_world + n_world * 23.0  # half of W_tr=46 mm
    clone_obj(barb, "BoardBarbarianTrack", (track_pos.x, track_pos.y, 0.0), rot_z_deg=240.0, mat=m_sea)

    render_cam("CamOverview", (110, -520, 490), (25, -15, 0), lens=42.0,
               filepath=os.path.join(RENDER_DIR, "board_full_overview.png"))

    render_cam("CamJoints", (265, -340, 175), (175, -140, 6), lens=58.0,
               filepath=os.path.join(RENDER_DIR, "board_joints_closeup.png"))

    # -----------------------------------------------------------------------
    # SCENE 2: Uncropped 8-Biome Showcase (X = +950)
    # -----------------------------------------------------------------------
    bx0 = 950.0
    grid_pos = [
        ("Forest", -138, 52), ("Pasture", -46, 52), ("Fields", 46, 52), ("Hills", 138, 52),
        ("Mountains", -138, -52), ("Desert", -46, -52), ("Ocean", 46, -52), ("Gold_River", 138, -52),
    ]
    for bname, gx, gy in grid_pos:
        proto, mat = biomes[bname]
        clone_obj(proto, f"Show_{bname}", (bx0 + gx, gy, 0.0), mat=mat)

    render_cam("CamBiomes", (bx0, -330, 310), (bx0, 0, 6), lens=44.0,
               filepath=os.path.join(RENDER_DIR, "board_biomes_closeup.png"))

    # -----------------------------------------------------------------------
    # SCENE 3: Uncropped Tokens, Harbors, Defender VP & Rolling-Magnet Test (X = -950)
    # -----------------------------------------------------------------------
    tx0 = -950.0
    for i, num in enumerate((2, 3, 4, 5, 6, 8, 9, 10, 11, 12)):
        col = i % 5
        row = i // 5
        tmat = m_tok_red if num in (6, 8) else m_tok_blk
        clone_obj(num_protos[num], f"ShowNum_{num}", (tx0 - 115 + col * 32, 52 - row * 32, 0.0), mat=tmat)

    for i, hkey in enumerate(("3to1", "Wood", "Brick", "Wool", "Wheat", "Ore")):
        col = i % 3
        row = i // 3
        clone_obj(harbor_protos[hkey], f"ShowHarb_{hkey}", (tx0 - 95 + col * 34, -22 - row * 26, 0.0), rot_z_deg=180.0, mat=m_harb_m600)

    clone_obj(vp_proto, "ShowVP", (tx0 + 25, -35, 0.0), mat=m_vp_m600)
    rm_b = clone_obj(rm_base, "ShowRMBase", (tx0 + 100, 30, 10.6), mat=m_mag)
    rm_b.rotation_euler = (math.pi, 0.0, 0.0)
    clone_obj(rm_cap, "ShowRMCap", (tx0 + 100, -64, 0.0), mat=m_mag)

    render_cam("CamTokens", (tx0 - 5, -260, 290), (tx0 - 5, -6, 2), lens=46.0,
               filepath=os.path.join(RENDER_DIR, "board_tokens_and_magnet.png"))

    blend_path = os.path.join(BLEND_DIR, "catan_board_core.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Saved Blender assembly: {blend_path}")


if __name__ == "__main__":
    main()
