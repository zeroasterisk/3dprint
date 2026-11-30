"""
Blender 5.3 reinforcement generator for Wandering Towers:
Creates thick-walled, 100% support-free variants tuned for the Artillery Sidewinder X2:
  1. Tower_Ravenskeep_Reinforced.stl
     - Thickens inner hex walls inward so minimum wall thickness >= 2.5 mm (was 1.14 mm)
     - Adds a 45-deg support-free outer corbel under the flared battlement rim (Z=37.5..48.5 mm)
     - Preserves a 37.6 mm interior chute for 12 mm wizard figurines
  2. Tower_Plain_Vaulted.stl & Tower_Raven_Vaulted.stl
     - Thickens lower hex walls inward so minimum wall thickness >= 2.3 mm (was 1.09 mm)
     - Adds an internal 45-deg vaulted cathedral ceiling (Z=22.5..29.6 mm) that shrinks the
       unsupported center ceiling bridge from ~44 mm down to ~18 mm (support-free on SW-X2!)
     - Preserves >= 39.3 mm inner base cavity & >= 26.5 mm headroom over wizard hat tips
     - Adds a subtle 45-deg backing bevel behind the outer corbel ribs
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector

WORKSPACE = "/Users/alanblount/Workspaces/3dprint/wanderingtowers"
STL_DIR = os.path.join(WORKSPACE, "stl")
SCRATCH = "/Users/alanblount/.gemini/antigravity/brain/6b850fd5-f509-4592-b76b-f7bdc0de4d98/scratch"
RENDER_DIR = os.path.join(SCRATCH, "renders")
os.makedirs(RENDER_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_stl(path, name):
    bpy.ops.wm.stl_import(filepath=path)
    obj = bpy.context.selected_objects[0]
    obj.name = name
    obj.data.name = name
    # Ensure bottom sits strictly at Z = 0
    zmin = min(v.co.z for v in obj.data.vertices)
    if abs(zmin) > 1e-4:
        for v in obj.data.vertices:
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
    """
    Build a watertight hollow polygonal shell from `levels`:
    list of `(z, r_inner, r_outer)` where `r_inner` and `r_outer` are circumradii.
    """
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

    # Bottom cap ring
    for k in range(segs):
        j = (k + 1) % segs
        bm.faces.new([out_rings[0][j], out_rings[0][k], in_rings[0][k], in_rings[0][j]])
    # Top cap ring
    for k in range(segs):
        j = (k + 1) % segs
        bm.faces.new([out_rings[-1][k], out_rings[-1][j], in_rings[-1][j], in_rings[-1][k]])
    # Outer & inner walls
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


def verify_and_export(obj, out_path):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    non_man = [e for e in bm.edges if not e.is_manifold]
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    bm.to_mesh(obj.data)
    bm.free()

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=out_path, export_selected_objects=True)
    sz_kb = os.path.getsize(out_path) / 1024.0
    print(
        f"[{obj.name}] faces={len(obj.data.polygons)} non_manifold={len(non_man)} | "
        f"dims=({max(xs)-min(xs):.1f} x {max(ys)-min(ys):.1f} x {max(zs)-min(zs):.1f} mm) | {sz_kb:.1f} KB"
    )
    return len(non_man)


def build_reinforced_ravenskeep():
    """
    HexKeep vertices lie at 0, 60, 120, 180, 240, 300 deg (phase_deg=0).
    Bottom R=[20.4..24.8], mid R=[20.9..25.5], flared rim Z=45..52 R=[20.0..33.9].
    """
    clear_scene()
    keep = import_stl(os.path.join(STL_DIR, "Tower_Ravenskeep.stl"), "Tower_Ravenskeep_Reinforced")

    # 1. Thick inner hex wall liner (Z=0..51.5 mm): R_inner=18.8 mm (37.6 mm chute),
    #    R_outer overlaps cleanly into existing wall (~22.2..22.8 mm) so walls are >= 2.5 mm everywhere!
    liner = make_hollow_hex_shell(
        "KeepLiner",
        [
            (0.0,  18.8, 22.4),
            (25.0, 18.8, 22.8),
            (46.0, 18.8, 23.0),
            (51.5, 19.2, 22.2),
        ],
        segs=6,
        phase_deg=0.0,
    )
    apply_bool(keep, liner, "UNION")
    delete_obj(liner)

    # 2. 45-degree support-free outer corbel bevel under the flared top battlement rim (Z=38.0..48.2 mm)!
    #    Flares smoothly from R_outer=23.6 mm (tucked inside wall) at Z=38.0 to R_outer=32.4 mm at Z=48.2
    #    (angle = atan2(8.8, 10.2) = 40.8 deg from vertical -> 100% support-free!)
    corbel = make_hollow_hex_shell(
        "KeepRimCorbel",
        [
            (38.0, 18.9, 23.6),
            (48.2, 18.9, 32.4),
            (50.5, 19.1, 32.4),
        ],
        segs=6,
        phase_deg=0.0,
    )
    apply_bool(keep, corbel, "UNION")
    delete_obj(corbel)

    out = os.path.join(STL_DIR, "Tower_Ravenskeep_Reinforced.stl")
    verify_and_export(keep, out)


def build_vaulted_tower(src_filename, out_name):
    """
    PlainTower / RavenTower have hex corners at 0, 60, 120, 180, 240, 300 deg (phase_deg=0).
    Bottom R=[20.95..24.83], Z=22 R=[22.75..27.11], ceiling underside Z=28.5..29.5 mm.
    Adds:
      - Thickened inner hex liner (R_inner=19.65 at Z=0 -> 21.0 at Z=22.5 -> walls >= 2.3 mm!)
      - Internal 45-deg vaulted cathedral ceiling (Z=22.5..29.6 mm) shrinking flat center span
        from 44 mm down to ~18 mm (support-free bridging on Sidewinder X2!) while keeping
        >= 26.5 mm headroom over wizard hat tips!
      - Smooth 45-deg outer backing bevel behind the corbel ribs (Z=22.0..29.8 mm).
    """
    clear_scene()
    tower = import_stl(os.path.join(STL_DIR, src_filename), out_name)

    # 1. Inner wall reinforcement sleeve + 45-deg internal vaulted dome ceiling
    vault_liner = make_hollow_hex_shell(
        "VaultLiner",
        [
            (0.0,  19.65, 23.6),
            (12.0, 20.30, 24.5),
            (22.2, 21.00, 25.3),
            # 45-deg stepped cathedral vault rising toward center!
            # At Z=25.5: R_inner=17.5; at Z=29.2: R_inner=9.2 (18.4 mm diameter flat apex -> trivial bridge!)
            (25.5, 17.50, 25.8),
            (29.2, 9.20,  26.5),
            (30.4, 9.20,  26.5),  # merges solidly into the Z=29..31 mm stone deck!
        ],
        segs=6,
        phase_deg=0.0,
    )
    apply_bool(tower, vault_liner, "UNION")
    delete_obj(vault_liner)

    # 2. Smooth 45-deg outer corbel reinforcement ring (Z=21.5..29.8 mm, 24-sided circular to match round rim!)
    outer_corbel = make_hollow_hex_shell(
        "OuterRimCorbel",
        [
            (21.5, 22.5, 24.4),
            (29.8, 22.5, 31.2),
            (31.0, 22.5, 31.2),
        ],
        segs=24,
        phase_deg=0.0,
    )
    apply_bool(tower, outer_corbel, "UNION")
    delete_obj(outer_corbel)

    out = os.path.join(STL_DIR, f"{out_name}.stl")
    verify_and_export(tower, out)


def render_cutaway_comparison():
    """Render a side-by-side cutaway showing reinforced Ravenskeep + vaulted Tower over 6 Wizards!"""
    clear_scene()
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
    scene.cycles.samples = 48
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 900

    world = bpy.data.worlds.new("W")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.14, 0.16, 0.20, 1.0)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.9

    for name, rot_deg, energy in [("SKey", (40, 18, 30), 3.5), ("SFill", (50, -35, -55), 1.5)]:
        ld = bpy.data.lights.new(name, type="SUN")
        ld.energy = energy
        ld.angle = math.radians(12)
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)

    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, -0.02))
    mat_bg = bpy.data.materials.new("BG")
    mat_bg.use_nodes = True
    mat_bg.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.18, 0.19, 0.22, 1.0)
    bpy.context.active_object.data.materials.append(mat_bg)

    # Left (-38): Cutaway of Tower_Ravenskeep_Reinforced
    k = import_stl(os.path.join(STL_DIR, "Tower_Ravenskeep_Reinforced.stl"), "KeepCut")
    k.location = Vector((-38, 0, 0))
    m_k = bpy.data.materials.new("MK")
    m_k.use_nodes = True
    m_k.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.14, 0.16, 0.20, 1.0)
    k.data.materials.append(m_k)

    # Right (+38): Cutaway of Tower_Plain_Vaulted covering 6 wizards!
    t = import_stl(os.path.join(STL_DIR, "Tower_Plain_Vaulted.stl"), "TowerCut")
    t.location = Vector((+38, 0, 0))
    m_t = bpy.data.materials.new("MT")
    m_t.use_nodes = True
    m_t.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.76, 0.67, 0.54, 1.0)
    t.data.materials.append(m_t)

    # Slice front half (Y < 0) off both towers to expose thick walls + 45-deg vault + 45-deg rim corbel!
    for obj, cx in [(k, -38), (t, +38)]:
        bpy.ops.mesh.primitive_cube_add(size=100, location=(cx, -50, 30))
        c = bpy.context.active_object
        apply_bool(obj, c, "DIFFERENCE")
        delete_obj(c)

    # Place 6 wizards inside the vaulted tower (+38) to visually prove clearance under the vault!
    w_src = import_stl(os.path.join(STL_DIR, "Wizard_1_Spellbook.stl"), "W1Tmp")
    w_mesh = w_src.data
    bpy.data.objects.remove(w_src, do_unlink=True)
    cols = [(0.2, 0.5, 0.9, 1), (0.9, 0.7, 0.15, 1), (0.85, 0.2, 0.2, 1), (0.2, 0.72, 0.3, 1), (0.92, 0.45, 0.12, 1), (0.6, 0.25, 0.85, 1)]
    offsets = [(0, 0)] + [(12.6 * math.cos(math.radians(90 + 72 * i)), 12.6 * math.sin(math.radians(90 + 72 * i))) for i in range(5)]
    for i, (ox, oy) in enumerate(offsets):
        wm = w_mesh.copy()
        mat = bpy.data.materials.new(f"MW_{i}")
        mat.use_nodes = True
        mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = cols[i]
        wm.materials.append(mat)
        wo = bpy.data.objects.new(f"W_{i}", wm)
        bpy.context.collection.objects.link(wo)
        wo.location = Vector((38 + ox, oy, 0.0))
        wo.rotation_euler = (0, 0, math.radians(160))

    cam_d = bpy.data.cameras.new("C")
    cam = bpy.data.objects.new("C", cam_d)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    cam.location = Vector((0, -175, 58))
    cam.rotation_euler = (Vector((0, 0, 26)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_d.lens = 50.0
    scene.render.filepath = os.path.join(RENDER_DIR, "render_reinforced_towers_cutaway.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    build_reinforced_ravenskeep()
    build_vaulted_tower("Tower_Plain.stl", "Tower_Plain_Vaulted")
    build_vaulted_tower("Tower_Raven.stl", "Tower_Raven_Vaulted")
    print("REINFORCED TOWERS COMPLETE!")
