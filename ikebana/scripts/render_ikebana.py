"""
Blender 5.3 Cycles Studio Renderer for the Ikebana Vessel Collection (Matte Black PLA).

Generates 4 gallery-grade studio renders in `ikebana/renders/`:
  1. render_hero_trio.png      - All 3 Matte Black vessels side-by-side on a warm travertine/slate gallery surface
  2. render_concept_a_void.png - Concept A (Void Monolith): hero 3/4 + cutaway cross-section showing liner & ballast
  3. render_concept_b_spire.png - Concept B (Twisted Basalt Spire): hero 3/4 + cutaway cross-section
  4. render_concept_c_basin.png - Concept C (Topographic Canyon Basin): elevated 3/4 + cutaway cross-section
"""

import math
import os
import bpy
from mathutils import Vector

WORKSPACE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
STL_DIR = os.path.join(WORKSPACE, "stl")
RENDER_DIR = os.path.join(WORKSPACE, "renders")
os.makedirs(RENDER_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_cycles(res_x=1400, res_y=920, samples=48):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        scene.cycles.device = "GPU"
    except Exception as e:
        print("Metal fallback to CPU:", e)
        scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"

    world = bpy.data.worlds.new("GalleryWorld")
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.36, 0.37, 0.39, 1.0)
        bg.inputs[1].default_value = 0.75


def make_mat(name, rgba, roughness=0.48, metallic=0.05, spec=0.50):
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = spec
    return mat


def add_gallery_lights():
    """Raking architectural gallery lighting tailored for Matte Black sculptural relief."""
    configs = [
        # Strong raking warm key light from right-front to sculpt flutes, strata, and stone curvature
        ("KeyArea", "AREA", (520, -380, 420), (0, 0, 100), 1400000.0, 280.0, (1.0, 0.96, 0.91)),
        # Crisp cool rim light from back-left to separate matte black silhouette & flutes
        ("RimArea", "AREA", (-480, 340, 360), (0, 0, 110), 1100000.0, 300.0, (0.85, 0.92, 1.0)),
        # Overhead softbox to reveal basin interiors, rim bevels, and strata terraces
        ("TopFill", "AREA", (-40, -240, 640), (0, 0, 80), 650000.0, 480.0, (0.97, 0.97, 0.99)),
    ]
    for name, ltype, loc, target, energy, size, col in configs:
        ldata = bpy.data.lights.new(name=name, type=ltype)
        ldata.energy = energy
        ldata.size = size
        ldata.color = col
        lobj = bpy.data.objects.new(name, ldata)
        bpy.context.scene.collection.objects.link(lobj)
        lobj.location = Vector(loc)
        direction = Vector(target) - Vector(loc)
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def add_studio_floor(size=3600.0):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    plane = bpy.context.active_object
    plane.name = "GalleryPlinth"
    # Warm light limestone/travertine gallery plinth so Matte Black silhouettes read with crisp contrast
    plane.data.materials.append(make_mat("LimestonePlinth", (0.56, 0.54, 0.50, 1.0), roughness=0.82, metallic=0.0, spec=0.22))
    return plane


def add_camera(loc, target, lens=65.0):
    cdata = bpy.data.cameras.new("Cam")
    cdata.lens = lens
    cdata.clip_start = 1.0
    cdata.clip_end = 5000.0
    cam = bpy.data.objects.new("Cam", cdata)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam
    return cam


def import_vessel(stl_name, mat, loc=(0, 0, 0), rot_z_deg=0.0, smooth=False):
    bpy.ops.wm.stl_import(filepath=os.path.join(STL_DIR, stl_name))
    obj = bpy.context.selected_objects[0]
    obj.location = Vector(loc)
    obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    if smooth:
        for poly in obj.data.polygons:
            poly.use_smooth = True
    return obj


def make_cutaway_copy(stl_name, mat_outer, mat_cut, cut_y=0.0, loc=(0, 0, 0), rot_z_deg=0.0, smooth=False):
    """Import vessel and slice off the front (-Y) half cleanly to expose liner socket & ballast chamber."""
    obj = import_vessel(stl_name, mat_outer, loc=(0, 0, 0), rot_z_deg=0.0, smooth=smooth)
    obj.data.materials.append(mat_cut)

    # Box cutter covering Y < cut_y
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, cut_y - 200.0, 150.0))
    cutter = bpy.context.active_object
    cutter.scale = (400.0, 400.0, 400.0)
    bpy.ops.object.transform_apply(scale=True)
    cutter.data.materials.append(mat_cut)

    mod = obj.modifiers.new("Cutaway", type="BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)

    obj.location = Vector(loc)
    obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    return obj


def render_to(filename):
    path = os.path.join(RENDER_DIR, filename)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print(f"Rendered {path}")


def render_all():
    black_rgba = (0.048, 0.050, 0.055, 1.0)
    cut_rgba = (0.76, 0.60, 0.28, 1.0)

    # 1. Hero Trio Lineup (all 3 v2 vessels in Matte Black PLA)
    clear_scene()
    setup_cycles(1600, 960, samples=48)
    add_gallery_lights()
    add_studio_floor()
    mat_black = make_mat("MatteBlackPLA", black_rgba, roughness=0.46, metallic=0.05, spec=0.52)

    import_vessel("Ikebana_A_Void_Monolith.stl", mat_black, loc=(-230.0, 12.0, 0.0), rot_z_deg=14.0, smooth=False)
    import_vessel("Ikebana_B_Twisted_Basalt_Spire.stl", mat_black, loc=(-10.0, -10.0, 0.0), rot_z_deg=-8.0, smooth=False)
    import_vessel("Ikebana_C_Topographic_Canyon_Basin.stl", mat_black, loc=(245.0, 18.0, 0.0), rot_z_deg=-18.0, smooth=True)
    add_camera(loc=(12.0, -1240.0, 390.0), target=(12.0, 0.0, 108.0), lens=50.0)
    render_to("render_hero_trio.png")

    # 2. Concept A — Sculptural Void Arch (Hero + Cutaway)
    clear_scene()
    setup_cycles(1400, 920, samples=48)
    add_gallery_lights()
    add_studio_floor()
    mat_black = make_mat("MatteBlackPLA", black_rgba, roughness=0.46, metallic=0.05, spec=0.50)
    mat_cut = make_mat("CutSection", cut_rgba, roughness=0.42, metallic=0.08, spec=0.35)

    import_vessel("Ikebana_A_Void_Monolith.stl", mat_black, loc=(-118.0, 0.0, 0.0), rot_z_deg=16.0, smooth=False)
    make_cutaway_copy("Ikebana_A_Void_Monolith.stl", mat_black, mat_cut, cut_y=0.0, loc=(118.0, 0.0, 0.0), rot_z_deg=-6.0, smooth=False)
    add_camera(loc=(0.0, -860.0, 260.0), target=(0.0, 0.0, 118.0), lens=50.0)
    render_to("render_concept_a_void.png")

    # 3. Concept B — Origami Pleated Trumpet (Hero + Cutaway)
    clear_scene()
    setup_cycles(1400, 920, samples=48)
    add_gallery_lights()
    add_studio_floor()
    mat_black = make_mat("MatteBlackPLA", black_rgba, roughness=0.40, metallic=0.06, spec=0.58)
    mat_cut = make_mat("CutSection", cut_rgba, roughness=0.42, metallic=0.08, spec=0.35)

    import_vessel("Ikebana_B_Twisted_Basalt_Spire.stl", mat_black, loc=(-122.0, 0.0, 0.0), rot_z_deg=10.0, smooth=False)
    make_cutaway_copy("Ikebana_B_Twisted_Basalt_Spire.stl", mat_black, mat_cut, cut_y=0.0, loc=(122.0, 0.0, 0.0), rot_z_deg=-8.0, smooth=False)
    add_camera(loc=(0.0, -900.0, 280.0), target=(0.0, 0.0, 118.0), lens=50.0)
    render_to("render_concept_b_spire.png")

    # 4. Concept C — Undulating Zen Suiban Bowl (Elevated 3/4 Hero + Cutaway)
    clear_scene()
    setup_cycles(1400, 920, samples=48)
    add_gallery_lights()
    add_studio_floor()
    mat_black = make_mat("MatteBlackPLA", black_rgba, roughness=0.48, metallic=0.04, spec=0.48)
    mat_cut = make_mat("CutSection", cut_rgba, roughness=0.42, metallic=0.08, spec=0.35)

    import_vessel("Ikebana_C_Topographic_Canyon_Basin.stl", mat_black, loc=(-152.0, 16.0, 0.0), rot_z_deg=-16.0, smooth=True)
    make_cutaway_copy("Ikebana_C_Topographic_Canyon_Basin.stl", mat_black, mat_cut, cut_y=0.0, loc=(152.0, -8.0, 0.0), rot_z_deg=-6.0, smooth=True)
    add_camera(loc=(0.0, -860.0, 440.0), target=(0.0, 0.0, 36.0), lens=50.0)
    render_to("render_concept_c_basin.png")


if __name__ == "__main__":
    render_all()
