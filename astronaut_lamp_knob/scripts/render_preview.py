"""
Blender 5.3 Studio & Lamp-Mount Preview Renderer for the Floating Astronaut Lamp Knob.

Renders 3 high-resolution Cycles studio views:
  1. render_front_3quarter.png  - Hero 3/4 view of the Astronaut Knob + Fit Test Gauge
  2. render_back_socket.png     - Back/underside view showing flat Z=0 bed & T18 knurled socket
  3. render_on_lamp_pole.png    - Realistic mockup mounted on a ~38 mm black tubular lamp pole
"""

import math
import os
import bpy
from mathutils import Vector

WORKSPACE = "/Users/alanblount/Workspaces/3dprint/astronaut_lamp_knob"
STL_DIR = os.path.join(WORKSPACE, "stl")
RENDER_DIR = os.path.join(WORKSPACE, "renders")
os.makedirs(RENDER_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_cycles(res_x=1400, res_y=1050, samples=48):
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
    scene.cycles.use_denoising = False
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.film_transparent = False

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.12, 0.14, 0.19, 1.0)
        bg.inputs[1].default_value = 0.75


def make_mat(name, rgba, roughness=0.38, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
    return mat


def add_studio_lights():
    for name, rot_deg, energy, angle_deg, col in [
        ("SunKey", (40, 20, 35), 3.6, 12.0, (1.0, 0.97, 0.92)),
        ("SunFill", (50, -38, -50), 1.5, 32.0, (0.82, 0.91, 1.0)),
        ("SunRim", (-40, 15, 160), 1.8, 16.0, (1.0, 0.92, 0.80)),
    ]:
        ldata = bpy.data.lights.new(name=name, type="SUN")
        ldata.energy = energy
        ldata.angle = math.radians(angle_deg)
        ldata.color = col
        lobj = bpy.data.objects.new(name, ldata)
        bpy.context.scene.collection.objects.link(lobj)
        lobj.rotation_euler = tuple(math.radians(a) for a in rot_deg)


def add_camera(loc, target, lens=55.0):
    cdata = bpy.data.cameras.new("Cam")
    cdata.lens = lens
    cdata.clip_start = 0.5
    cdata.clip_end = 2000.0
    cam = bpy.data.objects.new("Cam", cdata)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam
    return cam


def import_stl(filename, mat):
    path = os.path.join(STL_DIR, filename)
    bpy.ops.wm.stl_import(filepath=path)
    obj = bpy.context.selected_objects[0]
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    mod = obj.modifiers.new("EdgeSplit", type="EDGE_SPLIT")
    mod.split_angle = math.radians(38.0)
    return obj


def add_backdrop(z=0.0):
    bpy.ops.mesh.primitive_plane_add(size=600.0, location=(0.0, 0.0, z))
    plane = bpy.context.active_object
    plane.data.materials.append(make_mat("Floor", (0.16, 0.18, 0.23, 1.0), roughness=0.75))
    return plane


def render_front_hero():
    clear_scene()
    setup_cycles(1400, 1050, samples=48)
    add_studio_lights()
    add_backdrop(z=-0.05)

    mat_white = make_mat("PLA_White", (0.91, 0.92, 0.94, 1.0), roughness=0.35)
    mat_silver = make_mat("PLA_Silver", (0.68, 0.72, 0.78, 1.0), roughness=0.32, metallic=0.25)

    astro = import_stl("astronaut_knob_standard.stl", mat_white)
    astro.location = (-8.0, 2.0, 0.0)

    gauge = import_stl("shaft_fit_test_gauge.stl", mat_silver)
    gauge.location = (24.0, -2.0, 0.0)
    gauge.rotation_euler = (0.0, 0.0, math.radians(90.0))

    add_camera(loc=(10.0, -86.0, 86.0), target=(4.0, -1.0, 5.0), lens=52.0)
    out = os.path.join(RENDER_DIR, "render_front_3quarter.png")
    bpy.context.scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("Rendered:", out)


def render_back_socket():
    clear_scene()
    setup_cycles(1200, 1000, samples=48)
    add_studio_lights()
    add_backdrop(z=-26.0)

    mat_white = make_mat("PLA_White", (0.91, 0.92, 0.94, 1.0), roughness=0.35)
    astro = import_stl("astronaut_knob_standard.stl", mat_white)
    astro.rotation_euler = (math.radians(180.0), 0.0, 0.0)
    astro.location = (0.0, 0.0, 0.0)

    add_camera(loc=(20.0, -82.0, 92.0), target=(0.0, 2.0, -4.0), lens=50.0)
    out = os.path.join(RENDER_DIR, "render_back_socket.png")
    bpy.context.scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("Rendered:", out)


def render_on_lamp_pole():
    clear_scene()
    setup_cycles(1400, 1050, samples=48)
    add_studio_lights()

    mat_pole = make_mat("BlackLampPole", (0.05, 0.055, 0.065, 1.0), roughness=0.28, metallic=0.65)
    mat_nut = make_mat("MetalCollar", (0.55, 0.54, 0.52, 1.0), roughness=0.32, metallic=0.85)
    mat_white = make_mat("PLA_White", (0.92, 0.93, 0.95, 1.0), roughness=0.34)

    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=19.0, depth=260.0, location=(0.0, 0.0, 0.0))
    pole = bpy.context.active_object
    pole.data.materials.append(mat_pole)
    for p in pole.data.polygons:
        p.use_smooth = True

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=6.4, depth=7.0, location=(0.0, -19.5, 0.0))
    nut = bpy.context.active_object
    nut.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    nut.data.materials.append(mat_nut)

    astro = import_stl("astronaut_knob_standard.stl", mat_white)
    astro.rotation_euler = (math.radians(90.0), math.radians(-18.0), 0.0)
    astro.location = (0.0, -23.0, 0.0)

    add_camera(loc=(56.0, -118.0, 18.0), target=(0.0, -20.0, -1.0), lens=55.0)
    out = os.path.join(RENDER_DIR, "render_on_lamp_pole.png")
    bpy.context.scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("Rendered:", out)


def main():
    render_front_hero()
    render_back_socket()
    render_on_lamp_pole()


if __name__ == "__main__":
    main()
