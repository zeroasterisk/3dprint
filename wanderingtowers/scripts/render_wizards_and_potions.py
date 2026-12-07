"""
Blender 5.3 Cycles showcase renderer for Wandering Towers:
  1. `renders/render_wizards_v3_silk.png` — All 5 Silk-PLA hardened Wizard poses (front hero row
     + rear 3/4 reference row in dual-tone Yellow/Green Silk PLA).
  2. `renders/render_potions_opt1_vs_opt2.png` — Side-by-side comparison of Option 1 (Clamshell +
     Peek-Through Wax Seal) vs Option 2 (Glass Frame + Liquid Belly Insert), each shown
     Assembled FULL, Assembled EMPTY, and Exploded in Yellow/Green Silk + Matte Silver/Grey PLA!
"""

import math
import os
import bpy
from mathutils import Vector

WORKSPACE = "/Users/alanblount/Workspaces/3dprint/wanderingtowers"
STL_DIR = os.path.join(WORKSPACE, "stl")
RENDER_DIR = os.path.join(WORKSPACE, "renders")
os.makedirs(RENDER_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_cycles(samples=48, width=1600, height=960):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.09, 0.11, 0.15, 1.0)
        bg.inputs[1].default_value = 0.75

    # Studio backdrop floor
    bpy.ops.mesh.primitive_plane_add(size=800.0, location=(0, 0, -0.02))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    fmat = bpy.data.materials.new("FloorMat")
    fmat.use_nodes = True
    bsdf = fmat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.14, 0.16, 0.21, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.78
    floor.data.materials.append(fmat)

    # 3-point warm/cool studio lighting
    def add_light(name, loc, rot_deg, energy, size, color=(1, 1, 1)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        return lo

    add_light("KeyLight", (90, -110, 140), (42, 0, 38), 160000, 75, (1.0, 0.96, 0.88))
    add_light("FillLight", (-110, -70, 95), (52, 0, -52), 75000, 90, (0.85, 0.93, 1.0))
    add_light("RimLight", (0, 110, 105), (-48, 0, 0), 90000, 85, (0.95, 1.0, 0.92))


def make_silk_yellow_green_mat(name="SilkYellowGreen"):
    """Realistic co-extruded Yellow/Gold + Emerald-Green Silk PLA shader!"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    # Blend warm yellow-gold on +X side with vibrant silk lime-green on -X side via Geometry Normal
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.65
    mr.inputs["From Max"].default_value = 0.65
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (0.14, 0.78, 0.24, 1.0)  # vibrant silk green
    mix.inputs[7].default_value = (0.98, 0.80, 0.10, 1.0)  # luminous silk yellow-gold
    nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mix.inputs["Factor"])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.42
    bsdf.inputs["Roughness"].default_value = 0.24
    return mat


def make_silver_grey_mat(name="SilverGreyPLA"):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.62, 0.66, 0.72, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.16
    bsdf.inputs["Roughness"].default_value = 0.42
    return mat


def import_stl(filename, name, mat):
    path = os.path.join(STL_DIR, filename)
    bpy.ops.wm.stl_import(filepath=path)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj


def aim_camera(loc, target, lens=55.0):
    cd = bpy.data.cameras.new("Cam")
    cd.lens = lens
    cam = bpy.data.objects.new("Cam", cd)
    bpy.context.collection.objects.link(cam)
    cam.location = Vector(loc)
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam
    return cam


def render_wizards_showcase():
    clear_scene()
    setup_cycles(samples=48, width=1600, height=900)
    silk = make_silk_yellow_green_mat()

    files = [
        "Wizard_1_Spellbook.stl",
        "Wizard_2_Alchemist.stl",
        "Wizard_3_StaffMage.stl",
        "Wizard_4_Apprentice.stl",
        "Wizard_5_LanternKeeper.stl",
    ]
    # Front hero row facing camera (-Y)
    for i, fn in enumerate(files):
        obj = import_stl(fn, f"Hero_{i}", silk)
        obj.location = Vector(((i - 2.0) * 18.0, -7.0, 0.0))
        obj.rotation_euler = (0.0, 0.0, math.radians(180.0 - (i - 2) * 8.0))

    # Elevated rear 3/4 row slightly behind so Alan sees backpacks, cloaks & curved hat silhouettes!
    for i, fn in enumerate(files):
        obj = import_stl(fn, f"Back_{i}", silk)
        obj.location = Vector(((i - 2.0) * 18.0 + 3.0, 15.0, 0.0))
        obj.rotation_euler = (0.0, 0.0, math.radians(28.0))

    aim_camera(loc=(0.0, -98.0, 46.0), target=(0.0, 2.0, 11.0), lens=40.0)
    out = os.path.join(RENDER_DIR, "render_wizards_v3_silk.png")
    bpy.context.scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print(f"Rendered: {out}")


def render_potions_showcase():
    clear_scene()
    setup_cycles(samples=56, width=1600, height=980)
    silk = make_silk_yellow_green_mat()
    silver = make_silver_grey_mat()

    # =========================================================================
    # LEFT HALF (X < 0): OPTION 1 — Two-Half Clamshell + Peek-Through Wax Seal
    # =========================================================================
    # 1A. Assembled FULL side UP (front-left)
    o1_full_a = import_stl("Potion_Opt1_Full_Half.stl", "O1_AssemFull_Top", silk)
    o1_full_a.location = Vector((-54.0, -18.0, 3.55))
    o1_empty_a = import_stl("Potion_Opt1_Empty_Half.stl", "O1_AssemFull_Bot", silver)
    o1_empty_a.location = Vector((-54.0, -18.0, 3.55))
    o1_empty_a.rotation_euler = (0.0, math.pi, 0.0)

    # 1B. Assembled EMPTY side UP (front-center-left) — shows Silk Wax Seal peeking through neck!
    o1_empty_b = import_stl("Potion_Opt1_Empty_Half.stl", "O1_AssemEmpty_Top", silver)
    o1_empty_b.location = Vector((-21.0, -18.0, 4.20))
    o1_full_b = import_stl("Potion_Opt1_Full_Half.stl", "O1_AssemEmpty_Bot", silk)
    o1_full_b.location = Vector((-21.0, -18.0, 4.20))
    o1_full_b.rotation_euler = (0.0, math.pi, 0.0)

    # 1C. Exploded Option 1 (back-left) — both halves face up side-by-side as printed!
    o1_exp_f = import_stl("Potion_Opt1_Full_Half.stl", "O1_Exp_Full", silk)
    o1_exp_f.location = Vector((-54.0, 24.0, 0.0))
    o1_exp_e = import_stl("Potion_Opt1_Empty_Half.stl", "O1_Exp_Empty", silver)
    o1_exp_e.location = Vector((-21.0, 24.0, 0.0))

    # =========================================================================
    # RIGHT HALF (X > 0): OPTION 2 — Neutral Glass Frame + Colored Liquid Belly
    # =========================================================================
    # 2A. Assembled FULL side UP (front-center-right)
    o2_frame_a = import_stl("Potion_Opt2_Glass_Frame.stl", "O2_AssemFull_Frame", silver)
    o2_frame_a.location = Vector((21.0, -18.0, 0.0))
    o2_liq_a = import_stl("Potion_Opt2_Liquid_Insert.stl", "O2_AssemFull_Liq", silk)
    o2_liq_a.location = Vector((21.0, -18.0, 2.12))

    # 2B. Assembled EMPTY side UP (front-right) — flipped 180 deg! Shows center Silk droplet!
    o2_frame_b = import_stl("Potion_Opt2_Glass_Frame.stl", "O2_AssemEmpty_Frame", silver)
    o2_frame_b.location = Vector((54.0, -18.0, 5.60))
    o2_frame_b.rotation_euler = (0.0, math.pi, 0.0)
    o2_liq_b = import_stl("Potion_Opt2_Liquid_Insert.stl", "O2_AssemEmpty_Liq", silk)
    o2_liq_b.location = Vector((54.0, -18.0, 5.60 - 2.12))
    o2_liq_b.rotation_euler = (0.0, math.pi, 0.0)

    # 2C. Exploded Option 2 (back-right) — Glass Frame + hovering Liquid Insert!
    o2_exp_f = import_stl("Potion_Opt2_Glass_Frame.stl", "O2_Exp_Frame", silver)
    o2_exp_f.location = Vector((21.0, 24.0, 0.0))
    o2_exp_l = import_stl("Potion_Opt2_Liquid_Insert.stl", "O2_Exp_Liq", silk)
    o2_exp_l.location = Vector((54.0, 24.0, 0.0))

    # Subtle center divider strip on floor separating Option 1 (Left) vs Option 2 (Right)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 3.0, 0.15))
    div = bpy.context.active_object
    div.scale = (1.2, 86.0, 0.3)
    dmat = bpy.data.materials.new("DivMat")
    dmat.use_nodes = True
    dmat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.35, 0.42, 0.54, 1.0)
    div.data.materials.append(dmat)

    aim_camera(loc=(0.0, -118.0, 138.0), target=(0.0, 3.0, 2.0), lens=36.0)
    out = os.path.join(RENDER_DIR, "render_potions_opt1_vs_opt2.png")
    bpy.context.scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print(f"Rendered: {out}")


if __name__ == "__main__":
    render_wizards_showcase()
    render_potions_showcase()
