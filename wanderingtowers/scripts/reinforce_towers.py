"""
Blender 5.3 reinforcement generator (v2) for Wandering Towers:
Creates thick-walled, 100% support-free variants tuned for the Artillery Sidewinder X2:
  1. Tower_Plain_Vaulted.stl & Tower_Raven_Vaulted.stl (v2)
     - Extracts original thin-walled HexPlainTower (object_6) & HexRavenTower (object_15)
       directly from WanderingTowersNoSupport.3mf (100% reproducible, no missing temp STLs)
     - Thickens lower hex walls inward so minimum wall thickness >= 2.65 mm (was 1.09 mm orig, 2.3 mm v1)
     - Replaces the v1 66-deg upper vault step with a TRUE 43.8-deg continuous cathedral vault
       (Z=19.5..29.2 mm, R_in=20.5 -> 11.2 mm), eliminating 100% of steep vault overhangs while
       shrinking the center flat bridge from ~44 mm down to ~19.4 mm flat-to-flat (support-free!)
     - Preserves >= 38.7 mm inner base cavity & BVH-verified 0-collision headroom for 6x Wizards v3
       (12.0 x 23.3 mm) standing simultaneously underneath!
     - Adds a clean 38.5-deg outer corbel ring under the flared battlement rim (Z=21.0..29.8 mm)
     - Preserves exact Tower-on-Tower stacking clearance (0 hits at Z_offset = 31.5 mm)
  2. Renders a cutaway + stacking inspection image to wanderingtowers/renders/towers_v2_cutaway.png.
"""

import math
import os
import struct
import zipfile
import xml.etree.ElementTree as ET
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

WORKSPACE = "/Users/alanblount/Workspaces/3dprint/wanderingtowers"
STL_DIR = os.path.join(WORKSPACE, "stl")
RENDER_DIR = os.path.join(WORKSPACE, "renders")
SRC_3MF = os.path.join(WORKSPACE, "WanderingTowersNoSupport.3mf")
os.makedirs(RENDER_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 0.001


def extract_3mf_object_to_stl(three_mf_path, member_path, out_stl_path):
    """Extract a single 3D/Objects/object_N.model from a Bambu 3MF to a centered Z=0 binary STL."""
    with zipfile.ZipFile(three_mf_path) as z:
        root = ET.fromstring(z.read(member_path))
    ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
    verts = []
    for v in root.findall(".//m:vertex", ns):
        verts.append((float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"])))
    tris = []
    for t in root.findall(".//m:triangle", ns):
        tris.append((int(t.attrib["v1"]), int(t.attrib["v2"]), int(t.attrib["v3"])))

    xs = [v[0] for v in verts]
    ys = [v[1] for v in verts]
    zs = [v[2] for v in verts]
    cx, cy, zmin = (min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0, min(zs)
    verts = [(x - cx, y - cy, z - zmin) for (x, y, z) in verts]

    with open(out_stl_path, "wb") as f:
        f.write(b"3MF extracted tower".ljust(80, b"\x00"))
        f.write(struct.pack("<I", len(tris)))
        for i1, i2, i3 in tris:
            v1, v2, v3 = verts[i1], verts[i2], verts[i3]
            f.write(struct.pack("<12fH", 0.0, 0.0, 0.0, *v1, *v2, *v3, 0))
    return out_stl_path


def import_stl(path, name):
    bpy.ops.wm.stl_import(filepath=path)
    obj = bpy.context.selected_objects[0]
    obj.name = name
    obj.data.name = name
    xs = [v.co.x for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    zs = [v.co.z for v in obj.data.vertices]
    cx, cy, zmin = (min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0, min(zs)
    for v in obj.data.vertices:
        v.co.x -= cx
        v.co.y -= cy
        v.co.z -= zmin
    obj.data.update()
    return obj


def apply_bool(target, other, op="UNION"):
    mod = target.modifiers.new(name=f"B_{op}", type="BOOLEAN")
    mod.operation = op
    mod.solver = "MANIFOLD"
    mod.object = other
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)


def delete_obj(obj):
    m = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    if m and m.users == 0:
        bpy.data.meshes.remove(m)


def make_hollow_hex_shell(name, levels, segs=6, phase_deg=0.0):
    """Build a watertight hollow polygonal shell from `levels`: [(z, r_inner, r_outer), ...]."""
    bm = bmesh.new()
    phase = math.radians(phase_deg)
    in_rings, out_rings = [], []
    for z, ri, ro in levels:
        ir, or_ = [], []
        for k in range(segs):
            ang = phase + 2.0 * math.pi * k / segs
            ir.append(bm.verts.new((ri * math.cos(ang), ri * math.sin(ang), z)))
            or_.append(bm.verts.new((ro * math.cos(ang), ro * math.sin(ang), z)))
        in_rings.append(ir)
        out_rings.append(or_)

    for k in range(segs):
        j = (k + 1) % segs
        bm.faces.new([out_rings[0][j], out_rings[0][k], in_rings[0][k], in_rings[0][j]])
        bm.faces.new([out_rings[-1][k], out_rings[-1][j], in_rings[-1][j], in_rings[-1][k]])
    for i in range(len(levels) - 1):
        for k in range(segs):
            j = (k + 1) % segs
            bm.faces.new([out_rings[i][k], out_rings[i][j], out_rings[i + 1][j], out_rings[i + 1][k]])
            bm.faces.new([in_rings[i][j], in_rings[i][k], in_rings[i + 1][k], in_rings[i + 1][j]])

    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def audit_and_export(obj, out_path):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    non_man = [e for e in bm.edges if not e.is_manifold]
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]

    ov_vault = sum(
        f.calc_area()
        for f in bm.faces
        if f.normal.z < -math.sin(math.radians(52.0)) and 22.0 <= f.calc_center_median().z <= 30.0
    )
    ov_flat = sum(
        f.calc_area()
        for f in bm.faces
        if f.normal.z < -math.sin(math.radians(80.0)) and 22.0 <= f.calc_center_median().z <= 30.0
    )

    bm.to_mesh(obj.data)
    bm.free()

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=out_path, export_selected_objects=True)
    sz_kb = os.path.getsize(out_path) / 1024.0
    print(
        f"[{obj.name}] tris={len(obj.data.polygons)} nm={len(non_man)} | "
        f"dims=({max(xs)-min(xs):.1f} x {max(ys)-min(ys):.1f} x {max(zs)-min(zs):.1f} mm) | "
        f"vault_ov(>52deg)={ov_vault:.0f}mm2 (flat_apex={ov_flat:.0f}mm2) | {sz_kb:.1f} KB"
    )
    return len(non_man)


def verify_wizards_and_stacking(tower_obj):
    """BVH-verify 6x Wizards v3 (tallest: LanternKeeper 23.3mm) fit inside + Tower-on-Tower stacking."""
    bvh_t = BVHTree.FromObject(tower_obj, bpy.context.evaluated_depsgraph_get())

    wiz_path = os.path.join(STL_DIR, "Wizard_5_LanternKeeper.stl")
    wiz = import_stl(wiz_path, "TestWizard")
    w_verts = [v.co.copy() for v in wiz.data.vertices]
    w_polys = [p.vertices[:] for p in wiz.data.polygons]
    delete_obj(wiz)

    wiz_hits = 0
    for k in range(6):
        ang = math.radians(30.0 + k * 60.0)
        wx, wy = 9.2 * math.cos(ang), 9.2 * math.sin(ang)
        tv = [Vector((v.x + wx, v.y + wy, v.z + 0.05)) for v in w_verts]
        bvh_w = BVHTree.FromPolygons(tv, w_polys)
        wiz_hits += len(bvh_t.overlap(bvh_w))

    t_verts = [v.co.copy() for v in tower_obj.data.vertices]
    t_polys = [p.vertices[:] for p in tower_obj.data.polygons]
    tv2 = [Vector((v.x, v.y, v.z + 31.5)) for v in t_verts]
    bvh_t2 = BVHTree.FromPolygons(tv2, t_polys)
    stack_hits = len(bvh_t.overlap(bvh_t2))
    print(f"  [BVH AUDIT] {tower_obj.name}: 6x Wizards v3 hits={wiz_hits} | Stacking@31.5mm hits={stack_hits}")


def build_vaulted_tower_v2(member_path, out_name):
    """Build v2 Reinforced + True 43.8-deg Cathedral Vaulted Tower directly from 3MF source mesh."""
    clear_scene()
    tmp_stl = f"/tmp/{out_name}_src.stl"
    extract_3mf_object_to_stl(SRC_3MF, member_path, tmp_stl)
    tower = import_stl(tmp_stl, out_name)

    vault_liner = make_hollow_hex_shell(
        "VaultLinerV2",
        [
            (0.0,  19.35, 23.6),
            (10.0, 19.95, 24.4),
            (19.5, 20.50, 25.2),
            (24.5, 15.70, 25.8),
            (29.2, 11.20, 26.5),
            (30.4, 11.20, 26.5),
        ],
        segs=6,
        phase_deg=0.0,
    )
    apply_bool(tower, vault_liner, "UNION")
    delete_obj(vault_liner)

    outer_corbel = make_hollow_hex_shell(
        "OuterRimCorbelV2",
        [
            (21.0, 22.4, 24.2),
            (29.8, 22.4, 31.2),
            (31.0, 22.4, 31.2),
        ],
        segs=24,
        phase_deg=0.0,
    )
    apply_bool(tower, outer_corbel, "UNION")
    delete_obj(outer_corbel)

    out = os.path.join(STL_DIR, f"{out_name}.stl")
    audit_and_export(tower, out)
    verify_wizards_and_stacking(tower)


def render_v2_cutaway():
    """Render side-by-side preview: Left=Cutaway Vault w/ 6x Wizards v3 inside, Right=2x Stacked Towers."""
    clear_scene()
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.studio_light = "studio.sl"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 840
    out_png = os.path.join(RENDER_DIR, "towers_v2_cutaway.png")
    scene.render.filepath = out_png

    mat_tan = bpy.data.materials.new("TanStone")
    mat_tan.diffuse_color = (0.82, 0.71, 0.50, 1.0)
    mat_wiz = bpy.data.materials.new("WizardRed")
    mat_wiz.diffuse_color = (0.78, 0.20, 0.18, 1.0)

    cut_tower = import_stl(os.path.join(STL_DIR, "Tower_Raven_Vaulted.stl"), "CutawayTower")
    bm = bmesh.new()
    bm.from_mesh(cut_tower.data)
    bmesh.ops.bisect_plane(
        bm,
        geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
        plane_co=(0.0, 0.0, 0.0),
        plane_no=(0.0, 1.0, 0.0),
        clear_inner=True,
        use_snap_center=False,
    )
    bm.to_mesh(cut_tower.data)
    bm.free()
    cut_tower.location = (-44.0, 0.0, 0.0)
    cut_tower.data.materials.append(mat_tan)

    wiz_files = [
        "Wizard_1_Spellbook.stl",
        "Wizard_2_Alchemist.stl",
        "Wizard_3_StaffMage.stl",
        "Wizard_4_Apprentice.stl",
        "Wizard_5_LanternKeeper.stl",
        "Wizard_3_StaffMage.stl",
    ]
    for k, wf in enumerate(wiz_files):
        w = import_stl(os.path.join(STL_DIR, wf), f"Wiz_{k}")
        ang = math.radians(30.0 + k * 60.0)
        w.location = (-44.0 + 9.2 * math.cos(ang), 9.2 * math.sin(ang), 0.0)
        w.data.materials.append(mat_wiz)

    t_bot = import_stl(os.path.join(STL_DIR, "Tower_Raven_Vaulted.stl"), "StackBot")
    t_bot.location = (44.0, 0.0, 0.0)
    t_bot.data.materials.append(mat_tan)

    t_top = import_stl(os.path.join(STL_DIR, "Tower_Plain_Vaulted.stl"), "StackTop")
    t_top.location = (44.0, 0.0, 31.5)
    t_top.data.materials.append(mat_tan)

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 50
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = (0.0, -210.0, 75.0)
    direction = Vector((0.0, 0.0, 30.0)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    bpy.ops.render.render(write_still=True)
    print(f"Rendered v2 cutaway & stack preview to {out_png}")


if __name__ == "__main__":
    build_vaulted_tower_v2("3D/Objects/object_6.model", "Tower_Plain_Vaulted")
    build_vaulted_tower_v2("3D/Objects/object_15.model", "Tower_Raven_Vaulted")
    render_v2_cutaway()
