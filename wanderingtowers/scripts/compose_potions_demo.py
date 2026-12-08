"""
Blender 5.3 builder for two dedicated COMPOSED Potion Assembly `.blend` scenes + Cycles diagrams:
  1. `blender/potion_opt1_composed.blend` + `renders/render_potion_opt1_assembly.png`
     Shows Option 1 (Two-Half Clamshell + Peek-Through Wax Seal) in 4 side-by-side stages:
       - Stage A (Exploded Stack): Full Half (Silk Yellow/Green) hovering above Empty Half
         (Matte Silver/Grey, flipped face-down) with 2 tiny 1.75 mm filament alignment pins between them!
       - Stage B (Assembled — FULL Side Up): Snapped/glued back-to-back, vibrant Silk face up.
       - Stage C (Assembled — EMPTY Side Up): Flipped 180°, recessed Silver/Grey empty glass with
         the Silk player color shining straight through the Ø5.6 mm neck wax-seal window!
       - Stage D (Cross-Section Cutaway): Sliced cleanly down X = 0 to prove solid floor clearance
         above the alignment holes and exact open sightline through the neck wax-seal window.

  2. `blender/potion_opt2_composed.blend` + `renders/render_potion_opt2_assembly.png`
     Shows Option 2 (Neutral Glass Frame + Colored Liquid Belly Insert) in 4 side-by-side stages:
       - Stage A (Exploded Stack): Silk Liquid Insert hovering 14 mm directly above the Glass
         Frame's deep recessed pocket!
       - Stage B (Assembled — FULL Side Up): Liquid Insert seated flush inside Silver/Grey frame,
         domed bubbles & star rising 1.0 mm proud.
       - Stage C (Assembled — EMPTY Side Up): Flipped 180°, clean matte Silver/Grey empty glass
         with debossed glint arcs + Ø5.2 mm center peep-hole showing a player-color droplet!
       - Stage D (Cross-Section Cutaway): Sliced cleanly down X = 0 to show the +0.24 mm radial
         clearance gap, seated bottom contact on the Z=2.1 mm pocket floor, and center peep-hole!
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix

WORKSPACE = "/Users/alanblount/Workspaces/3dprint/wanderingtowers"
STL_DIR = os.path.join(WORKSPACE, "stl")
BLEND_DIR = os.path.join(WORKSPACE, "blender")
RENDER_DIR = os.path.join(WORKSPACE, "renders")
os.makedirs(BLEND_DIR, exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_studio(samples=56, width=1680, height=960):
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
        bg.inputs[0].default_value = (0.08, 0.10, 0.14, 1.0)
        bg.inputs[1].default_value = 0.72

    bpy.ops.mesh.primitive_plane_add(size=800.0, location=(0, 0, -0.02))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    fmat = bpy.data.materials.new("FloorMat")
    fmat.use_nodes = True
    bsdf = fmat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.13, 0.15, 0.20, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.76
    floor.data.materials.append(fmat)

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

    add_light("KeyLight", (95, -125, 130), (44, 0, 36), 175000, 80, (1.0, 0.96, 0.90))
    add_light("FillLight", (-115, -80, 90), (54, 0, -48), 85000, 95, (0.86, 0.94, 1.0))
    add_light("RimLight", (0, 115, 95), (-48, 0, 0), 95000, 85, (0.94, 1.0, 0.92))


def make_silk_mat():
    mat = bpy.data.materials.new("Silk_YellowGreen_PLA")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.65
    mr.inputs["From Max"].default_value = 0.65
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (0.14, 0.78, 0.24, 1.0)
    mix.inputs[7].default_value = (0.98, 0.80, 0.10, 1.0)
    nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mix.inputs["Factor"])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.42
    bsdf.inputs["Roughness"].default_value = 0.24
    return mat


def make_silver_mat():
    mat = bpy.data.materials.new("Matte_SilverGrey_PLA")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.64, 0.68, 0.74, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.15
    bsdf.inputs["Roughness"].default_value = 0.42
    return mat


def make_pin_mat():
    mat = bpy.data.materials.new("Filament_Alignment_Pin")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.95, 0.35, 0.18, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.35
    return mat


def make_cut_mat(base_rgba):
    mat = bpy.data.materials.new("Cutaway_Interior")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = base_rgba
    bsdf.inputs["Roughness"].default_value = 0.45
    return mat


def ensure_col(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def import_stl_to_col(filename, obj_name, mat, col):
    path = os.path.join(STL_DIR, filename)
    bpy.ops.wm.stl_import(filepath=path)
    obj = bpy.context.active_object
    obj.name = obj_name
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    # Move from default scene collection into named collection
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def slice_half_x(obj, keep_neg_x=True):
    """
    Slice a composed object cleanly along local/world X=0 (after applying its transforms)
    to create a crisp engineering cross-section cutaway!
    """
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    # Create a large cutter cube on X > 0 (or X < 0) centered around obj's location
    bpy.ops.mesh.primitive_cube_add(size=100.0, location=(obj.location.x + (50.0 if keep_neg_x else -50.0), obj.location.y, obj.location.z))
    cutter = bpy.context.active_object
    mod = obj.modifiers.new("CutHalf", type="BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def add_cylinder_pin(name, loc, radius, height, mat, col):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=radius, depth=height, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def aim_camera(loc, target, lens=42.0):
    cd = bpy.data.cameras.new("Cam")
    cd.lens = lens
    cam = bpy.data.objects.new("Cam", cd)
    bpy.context.collection.objects.link(cam)
    cam.location = Vector(loc)
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam
    return cam


# ---------------------------------------------------------------------------
# COMPOSED BLENDER SCENE 1 — OPTION 1 (Two-Half Clamshell + Wax Seal)
# ---------------------------------------------------------------------------
def build_opt1_composed():
    clear_scene()
    setup_studio(samples=56, width=1680, height=940)
    silk = make_silk_mat()
    silver = make_silver_mat()
    pin_mat = make_pin_mat()

    # 1. Exploded Vertical Assembly (Far Left, X = -54):
    #    Bottom: Empty Half resting face-down (Z=0..3.55, mating back facing UP at Z=3.55!)
    #    Middle: Two 1.75mm raw filament alignment pins hovering between the halves!
    #    Top:    Full Half hovering +15 mm above, ready to press straight down!
    c_exp = ensure_col("1_Exploded_Assembly")
    e_bot = import_stl_to_col("Potion_Opt1_Empty_Half.stl", "Opt1_Exploded_EmptyHalf_Bot", silver, c_exp)
    e_bot.location = Vector((-54.0, 0.0, 3.55))
    e_bot.rotation_euler = (0.0, math.pi, 0.0)

    for idx, px in enumerate((-5.8, 5.8)):
        add_cylinder_pin(f"Opt1_FilamentPin_{idx+1}", (-54.0 + px, -3.5, 10.5), 0.875, 2.4, pin_mat, c_exp)

    e_top = import_stl_to_col("Potion_Opt1_Full_Half.stl", "Opt1_Exploded_FullHalf_Top", silk, c_exp)
    e_top.location = Vector((-54.0, 0.0, 17.5))

    # 2. Assembled — FULL Side Up (Center-Left, X = -18):
    c_full = ensure_col("2_Assembled_FULL_Up")
    af_bot = import_stl_to_col("Potion_Opt1_Empty_Half.stl", "Opt1_Assembled_EmptyHalf", silver, c_full)
    af_bot.location = Vector((-18.0, 0.0, 3.55))
    af_bot.rotation_euler = (0.0, math.pi, 0.0)
    af_top = import_stl_to_col("Potion_Opt1_Full_Half.stl", "Opt1_Assembled_FullHalf", silk, c_full)
    af_top.location = Vector((-18.0, 0.0, 3.55))

    # 3. Assembled — EMPTY Side Up (Center-Right, X = +18):
    #    Flipped 180 deg! Shows hollow Silver/Grey empty glass + Yellow/Green Silk neck Wax Seal!
    c_empty = ensure_col("3_Assembled_EMPTY_Up")
    ae_bot = import_stl_to_col("Potion_Opt1_Full_Half.stl", "Opt1_Flipped_FullHalf", silk, c_empty)
    ae_bot.location = Vector((18.0, 0.0, 4.20))
    ae_bot.rotation_euler = (0.0, math.pi, 0.0)
    ae_top = import_stl_to_col("Potion_Opt1_Empty_Half.stl", "Opt1_Flipped_EmptyHalf", silver, c_empty)
    ae_top.location = Vector((18.0, 0.0, 4.20))

    # 4. Cross-Section Cutaway (Far Right, X = +54, rotated so cut plane faces camera!):
    #    Sliced cleanly along the bottle centerline (X=0) to expose the mated backs & neck Wax Seal window!
    c_cut = ensure_col("4_CrossSection_Cutaway")
    cut_bot = import_stl_to_col("Potion_Opt1_Full_Half.stl", "Opt1_Cutaway_FullHalf", silk, c_cut)
    cut_bot.location = Vector((54.0, 0.0, 4.20))
    cut_bot.rotation_euler = (0.0, math.pi, 0.0)
    slice_half_x(cut_bot, keep_neg_x=True)

    cut_top = import_stl_to_col("Potion_Opt1_Empty_Half.stl", "Opt1_Cutaway_EmptyHalf", silver, c_cut)
    cut_top.location = Vector((54.0, 0.0, 4.20))
    slice_half_x(cut_top, keep_neg_x=True)

    # Angle the cutaway slightly so the viewer looks straight into the sliced cross-section!
    for o in (cut_bot, cut_top):
        o.rotation_euler = (0.0, 0.0, math.radians(-52.0))
        o.location.x += 2.0

    # Save composed Blender file!
    blend_path = os.path.join(BLEND_DIR, "potion_opt1_composed.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Saved: {blend_path}")

    # Render crisp 3/4 angled assembly diagram!
    aim_camera(loc=(0.0, -132.0, 82.0), target=(0.0, 0.0, 6.0), lens=32.0)
    out = os.path.join(RENDER_DIR, "render_potion_opt1_assembly.png")
    bpy.context.scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print(f"Rendered: {out}")


# ---------------------------------------------------------------------------
# COMPOSED BLENDER SCENE 2 — OPTION 2 (Glass Frame + Liquid Belly Insert)
# ---------------------------------------------------------------------------
def build_opt2_composed():
    clear_scene()
    setup_studio(samples=56, width=1680, height=940)
    silk = make_silk_mat()
    silver = make_silver_mat()

    # 1. Exploded Vertical Assembly (Far Left, X = -54):
    #    Bottom: Neutral Silver/Grey Glass Frame sitting flat on Z=0 (deep pocket facing UP!)
    #    Top:    Silk Yellow/Green Liquid Belly Insert hovering +16 mm directly over the pocket!
    c_exp = ensure_col("1_Exploded_Assembly")
    e_frame = import_stl_to_col("Potion_Opt2_Glass_Frame.stl", "Opt2_Exploded_GlassFrame", silver, c_exp)
    e_frame.location = Vector((-54.0, 0.0, 0.0))

    e_liq = import_stl_to_col("Potion_Opt2_Liquid_Insert.stl", "Opt2_Exploded_LiquidInsert", silk, c_exp)
    e_liq.location = Vector((-54.0, 0.0, 16.5))

    # 2. Assembled — FULL Side Up (Center-Left, X = -18):
    #    Liquid Insert seated cleanly on pocket floor (Z=2.12), domed liquid proud of Silver rim!
    c_full = ensure_col("2_Assembled_FULL_Up")
    af_frame = import_stl_to_col("Potion_Opt2_Glass_Frame.stl", "Opt2_Assembled_GlassFrame", silver, c_full)
    af_frame.location = Vector((-18.0, 0.0, 0.0))
    af_liq = import_stl_to_col("Potion_Opt2_Liquid_Insert.stl", "Opt2_Assembled_LiquidInsert", silk, c_full)
    af_liq.location = Vector((-18.0, 0.0, 2.12))

    # 3. Assembled — EMPTY Side Up (Center-Right, X = +18):
    #    Flipped 180 deg! Clean matte Silver/Grey empty glass + Ø5.2 mm Silk droplet in center!
    c_empty = ensure_col("3_Assembled_EMPTY_Up")
    ae_frame = import_stl_to_col("Potion_Opt2_Glass_Frame.stl", "Opt2_Flipped_GlassFrame", silver, c_empty)
    ae_frame.location = Vector((18.0, 0.0, 5.60))
    ae_frame.rotation_euler = (0.0, math.pi, 0.0)
    ae_liq = import_stl_to_col("Potion_Opt2_Liquid_Insert.stl", "Opt2_Flipped_LiquidInsert", silk, c_empty)
    ae_liq.location = Vector((18.0, 0.0, 5.60 - 2.12))
    ae_liq.rotation_euler = (0.0, math.pi, 0.0)

    # 4. Cross-Section Cutaway (Far Right, X = +54, rotated to face camera!):
    #    Sliced down X=0 showing how the Liquid Insert sits in the pocket directly above the Ø5.2 mm peep-hole!
    c_cut = ensure_col("4_CrossSection_Cutaway")
    cut_frame = import_stl_to_col("Potion_Opt2_Glass_Frame.stl", "Opt2_Cutaway_GlassFrame", silver, c_cut)
    cut_frame.location = Vector((54.0, 0.0, 0.0))
    slice_half_x(cut_frame, keep_neg_x=True)

    cut_liq = import_stl_to_col("Potion_Opt2_Liquid_Insert.stl", "Opt2_Cutaway_LiquidInsert", silk, c_cut)
    cut_liq.location = Vector((54.0, 0.0, 2.12))
    slice_half_x(cut_liq, keep_neg_x=True)

    for o in (cut_frame, cut_liq):
        o.rotation_euler = (0.0, 0.0, math.radians(-52.0))
        o.location.x += 2.0

    # Save composed Blender file!
    blend_path = os.path.join(BLEND_DIR, "potion_opt2_composed.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Saved: {blend_path}")

    # Render crisp 3/4 angled assembly diagram!
    aim_camera(loc=(0.0, -132.0, 82.0), target=(0.0, 0.0, 6.0), lens=32.0)
    out = os.path.join(RENDER_DIR, "render_potion_opt2_assembly.png")
    bpy.context.scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print(f"Rendered: {out}")


if __name__ == "__main__":
    build_opt1_composed()
    build_opt2_composed()
