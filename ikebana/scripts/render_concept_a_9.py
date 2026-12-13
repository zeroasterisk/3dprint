"""
Blender 5.3 Cycles Studio Renderer for the 9 Organic Botanical-Ceramic Concept A Variations.

Generates 2 gallery contact sheets in `ikebana/renders/`:
  1. render_concept_a_9_grid.png     — All 9 Matte Black vessels arranged in a tiered 3x3 gallery showcase
  2. render_concept_a_9_cutaways.png — Cutaway cross-section lineup verifying organic joins, Ø42 mm liners & ballast
"""

import math
import os
import sys
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(__file__))
from build_concept_a_variants import VARIANTS, STL_DIR
from render_ikebana import clear_scene, setup_cycles, make_mat, add_gallery_lights, add_studio_floor, add_camera, RENDER_DIR


def import_v(stl_path, mat, loc, rot_z_deg=0.0):
    bpy.ops.wm.stl_import(filepath=stl_path)
    obj = bpy.context.selected_objects[0]
    obj.location = Vector(loc)
    obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def import_cutaway(stl_path, mat_outer, mat_cut, loc):
    bpy.ops.wm.stl_import(filepath=stl_path)
    obj = bpy.context.selected_objects[0]
    obj.data.materials.clear()
    obj.data.materials.append(mat_outer)
    obj.data.materials.append(mat_cut)
    for p in obj.data.polygons:
        p.use_smooth = True

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -200.0, 140.0))
    cutter = bpy.context.active_object
    cutter.scale = (400.0, 400.0, 400.0)
    bpy.ops.object.transform_apply(scale=True)
    cutter.data.materials.append(mat_cut)

    mod = obj.modifiers.new("Cut", type="BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)
    obj.location = Vector(loc)
    return obj


def render_sheets():
    black_rgba = (0.048, 0.050, 0.055, 1.0)
    cut_rgba = (0.76, 0.60, 0.28, 1.0)

    # 1. Tiered 3x3 Gallery Hero Showcase (3 rows x 3 cols on gentle museum risers so all 9 read clearly!)
    clear_scene()
    setup_cycles(1800, 1200, samples=48)
    add_gallery_lights()
    add_studio_floor(size=5000.0)
    mat_black = make_mat("MatteBlackPLA", black_rgba, roughness=0.45, metallic=0.05, spec=0.52)
    mat_riser = make_mat("StoneRiser", (0.52, 0.50, 0.46, 1.0), roughness=0.80, metallic=0.0, spec=0.22)

    # 3 stepped gallery shelves: front row Z=0, mid row Z=250, back row Z=500 -> ZERO overlap!
    for row_idx, (y_pos, z_base) in enumerate([(-230.0, 0.0), (0.0, 250.0), (230.0, 500.0)]):
        if z_base > 0.0:
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, y_pos, z_base * 0.5))
            riser = bpy.context.active_object
            riser.scale = (960.0, 190.0, z_base)
            bpy.ops.object.transform_apply(scale=True)
            riser.data.materials.append(mat_riser)

    for idx, spec in enumerate(VARIANTS):
        row, col = divmod(idx, 3)  # row 0 = A1-A3 (back/top), row 1 = A4-A6 (mid), row 2 = A7-A9 (front/bottom)
        y_pos = (1 - row) * 230.0
        z_base = (2 - row) * 250.0
        x_pos = (col - 1) * 270.0
        rot = 18.0 if spec["id"] in ("A2", "A8") else 10.0
        import_v(os.path.join(STL_DIR, f"{spec['slug']}.stl"), mat_black, (x_pos, y_pos, z_base), rot_z_deg=rot)

    add_camera(loc=(0.0, -1950.0, 620.0), target=(0.0, 0.0, 360.0), lens=55.0)
    out1 = os.path.join(RENDER_DIR, "render_concept_a_9_grid.png")
    bpy.context.scene.render.filepath = out1
    bpy.ops.render.render(write_still=True)
    print("Rendered", out1)

    # 2. Cutaway Verification Lineup (A1, A2, A4, A6, A8 — representative cross-sections)
    clear_scene()
    setup_cycles(1800, 760, samples=40)
    add_gallery_lights()
    add_studio_floor(size=4000.0)
    mat_black = make_mat("MatteBlackPLA", black_rgba, roughness=0.45, metallic=0.05, spec=0.52)
    mat_cut = make_mat("CutSection", cut_rgba, roughness=0.42, metallic=0.08, spec=0.35)

    sample_ids = ["A1", "A2", "A4", "A6", "A8"]
    picks = [s for s in VARIANTS if s["id"] in sample_ids]
    for i, spec in enumerate(picks):
        x_pos = (i - 2) * 205.0
        import_cutaway(os.path.join(STL_DIR, f"{spec['slug']}.stl"), mat_black, mat_cut, (x_pos, 0.0, 0.0))

    add_camera(loc=(0.0, -1380.0, 210.0), target=(0.0, 0.0, 128.0), lens=58.0)
    out2 = os.path.join(RENDER_DIR, "render_concept_a_9_cutaways.png")
    bpy.context.scene.render.filepath = out2
    bpy.ops.render.render(write_still=True)
    print("Rendered", out2)


if __name__ == "__main__":
    render_sheets()
