#!/usr/bin/env python3
"""Reconstructed CAD for Alan's Custom Office Backlight Support Brace.

Harvested from `ASX1_office-backlight-support-brace-office-backlight-support-brace.20260207.gcode`
(exact 56-vertex prismatic profile + 2 circular through-holes, extruded Z=0..19.0 mm).

Run with:
  blender --background --python tools/office_backlight_brace/scripts/build_brace.py
"""
import math
from pathlib import Path
import bpy
import bmesh

HEIGHT_MM = 19.0
# Compensate 0.20mm Cura outer-wall inset on circular holes (stored as nominal diameters)
OUTER_LOOP = [[6.47, 120.197], [43.912, 130.327], [58.886, 98.008], [58.034, 92.798], [56.99, 92.736], [37.582, 119.675], [37.427, 119.709], [37.309, 119.661], [6.702, 85.15], [6.655, 84.984], [12.316, 59.278], [1.251, 52.71], [1.173, 52.605], [1.174, 52.459], [36.429, -7.052], [36.587, -7.139], [36.666, -7.132], [52.66, 1.377], [96.329, -23.09], [96.435, -27.115], [74.644, -43.495], [-3.704, -22.038], [-3.844, -22.057], [-20.897, -30.441], [-20.981, -30.542], [-28.659, -68.95], [-26.475, -73.46], [-26.329, -73.553], [0.689, -74.521], [0.962, -75.895], [-1.391, -78.587], [-54.593, -125.721], [-60.76, -129.452], [-66.218, -130.327], [-47.49, -37.668], [-37.793, 1.376], [-30.71, 36.368], [-30.737, 36.502], [-30.843, 36.596], [-41.692, 39.962], [-53.392, 40.322], [-53.549, 40.167], [-60.162, 5.208], [-69.703, -33.822], [-87.291, -126.811], [-91.516, -127.197], [-96.435, -124.111], [-80.917, -30.864], [-71.636, 8.196], [-69.689, 19.922], [-69.736, 32.105], [-64.21, 57.121], [-50.115, 68.572], [-32.974, 81.988], [-4.007, 117.363]]
HOLES = [{'cx': -26.93, 'cy': 62.08, 'diam_toolpath': 14.21, 'diam_nominal': 13.81}, {'cx': -10.69, 'cy': 13.8, 'diam_toolpath': 25.46, 'diam_nominal': 25.06}]

ROOT = Path(__file__).resolve().parent.parent
STL_OUT = ROOT / "stl" / "Office_Backlight_Support_Brace.stl"
BLEND_OUT = ROOT / "blender" / "office_backlight_support_brace.blend"

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 0.001

# 1. Build exact outer prism via 2D filled curve -> mesh -> Solidify/Extrude (clean triangulation for concave polygons!)
curve_data = bpy.data.curves.new("BraceCurve", type="CURVE")
curve_data.dimensions = "2D"
curve_data.fill_mode = "BOTH"
curve_data.extrude = HEIGHT_MM / 2.0  # centered +/- H/2

spline = curve_data.splines.new("POLY")
spline.points.add(len(OUTER_LOOP) - 1)
for i, (x, y) in enumerate(OUTER_LOOP):
    spline.points[i].co = (x, y, 0.0, 1.0)
spline.use_cyclic_u = True

obj = bpy.data.objects.new("Office_Backlight_Support_Brace", curve_data)
scene.collection.objects.link(obj)
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
bpy.ops.object.convert(target="MESH")

# Shift Z so base sits flush on Z = 0.0
obj.location.z = HEIGHT_MM / 2.0
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# Merge duplicate vertices & recalculate normals cleanly
bm = bmesh.new()
bm.from_mesh(obj.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.01)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(obj.data)
bm.free()

# 2. Boolean-cut the 2 circular through-holes (exact centers & toolpath-compensated diameters)
for idx, h in enumerate(HOLES):
    r = h["diam_nominal"] / 2.0
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=64, radius=r, depth=HEIGHT_MM + 4.0, location=(h["cx"], h["cy"], HEIGHT_MM / 2.0)
    )
    cyl = bpy.context.active_object
    cyl.name = f"Hole_{idx}"
    mod = obj.modifiers.new(name=f"CutHole_{idx}", type="BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cyl
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cyl, do_unlink=True)

# Final clean normals + Z=0 verify
bm = bmesh.new()
bm.from_mesh(obj.data)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(obj.data)
bm.free()

STL_OUT.parent.mkdir(parents=True, exist_ok=True)
BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
bpy.context.view_layer.objects.active = obj
bpy.ops.wm.stl_export(filepath=str(STL_OUT), export_selected_objects=True, ascii_format=False)
bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
print(f"Exported {STL_OUT} and {BLEND_OUT}")
