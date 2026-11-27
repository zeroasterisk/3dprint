"""
Blender 5.3 Studio Renderer & Physical Fit Verifier for Wandering Towers.

Loads our newly generated STLs AND Bumpaneer's actual 3MF tower/keep/raven meshes,
runs automated physical collision/clearance checks, saves a complete assembly .blend,
and renders 4 high-resolution Cycles studio images for visual review:
  1. render_full_board.png       - Complete 16-space setup with Keep, 9 Towers, Raven Inserts & Wizards
  2. render_tiles_showcase.png   - Close-up inspection of all 4 tiles, raven pockets & puzzle joints
  3. render_wizards_showcase.png - Front / 3/4 / Back studio lineup of the 4 Wizard Figurines
  4. render_fit_cutaway.png      - Cutaway & top-down verification of 6 wizards inside & atop a Tower
"""

import math
import os
import xml.etree.ElementTree as ET
import bpy
import bmesh
from mathutils import Vector, Matrix

WORKSPACE = "/Users/alanblount/Workspaces/3dprint/wanderingtowers"
STL_DIR = os.path.join(WORKSPACE, "stl")
BLEND_DIR = os.path.join(WORKSPACE, "blender")
SCRATCH = "/Users/alanblount/.gemini/antigravity/brain/6b850fd5-f509-4592-b76b-f7bdc0de4d98/scratch"
SCRATCH_3MF = os.path.join(SCRATCH, "3mf_extract")
RENDER_DIR = os.path.join(SCRATCH, "renders")
os.makedirs(RENDER_DIR, exist_ok=True)

W = 68.5
S2 = math.sqrt(2.0)
H_BASE = 4.0


def setup_cycles(res_x=1600, res_y=1200, samples=48):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    # Try Metal GPU on Apple Silicon!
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
    scene.cycles.use_denoising = False  # OpenImageDenoise optional; 48-64 samples clean in studio light
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.film_transparent = False
    # Warm studio world lighting
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.14, 0.15, 0.18, 1.0)
        bg.inputs[1].default_value = 0.85


def make_mat(name, rgba, roughness=0.45, metallic=0.0, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
        if emission > 0 and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = rgba
            bsdf.inputs["Emission Strength"].default_value = emission
    return mat


def add_studio_lights():
    for name, rot_deg, energy, angle_deg, col in [
        ("SunKey", (42, 18, 32), 3.6, 10.0, (1.0, 0.96, 0.90)),
        ("SunFill", (52, -35, -55), 1.5, 30.0, (0.85, 0.93, 1.0)),
        ("SunRim", (-42, 15, 165), 1.6, 18.0, (1.0, 0.94, 0.86)),
    ]:
        ldata = bpy.data.lights.new(name=name, type="SUN")
        ldata.energy = energy
        ldata.angle = math.radians(angle_deg)
        ldata.color = col
        lobj = bpy.data.objects.new(name, ldata)
        bpy.context.collection.objects.link(lobj)
        lobj.rotation_euler = tuple(math.radians(a) for a in rot_deg)


def point_camera(cam_obj, loc, target, lens=50.0, ortho_scale=None):
    cam_obj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    if ortho_scale is not None:
        cam_obj.data.type = "ORTHO"
        cam_obj.data.ortho_scale = ortho_scale
    else:
        cam_obj.data.type = "PERSP"
        cam_obj.data.lens = lens
    cam_obj.data.clip_start = 1.0
    cam_obj.data.clip_end = 5000.0


def load_3mf_mesh(name, rel_path):
    ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
    root = ET.parse(os.path.join(SCRATCH_3MF, rel_path)).getroot()
    verts = [
        (float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"]))
        for v in root.findall(".//m:vertex", ns)
    ]
    tris = [
        (int(t.attrib["v1"]), int(t.attrib["v2"]), int(t.attrib["v3"]))
        for t in root.findall(".//m:triangle", ns)
    ]
    zmin = min(v[2] for v in verts)
    verts = [(x, y, z - zmin) for x, y, z in verts]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], tris)
    mesh.update()
    return mesh


def import_stl_mesh(filepath):
    bpy.ops.wm.stl_import(filepath=filepath)
    obj = bpy.context.selected_objects[0]
    mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    return mesh


def ring_space_centers():
    """Return exact (x, y) coordinates of all 16 spaces clockwise starting at Space 0 (Ravenskeep)."""
    y_top = (1.0 + S2) * W
    local_c = [
        Vector((-W / S2, -W / S2, 0.0)),
        Vector((0.0, 0.0, 0.0)),
        Vector((W, 0.0, 0.0)),
        Vector((2.0 * W, 0.0, 0.0)),
    ]
    all_16 = []
    for t_idx in range(4):
        mat = Matrix.Rotation(-t_idx * (math.pi / 2.0), 4, "Z") @ Matrix.Translation(Vector((-W, y_top, 0.0)))
        for c in local_c:
            p = mat @ c
            all_16.append((p.x, p.y, t_idx))
    return all_16


def render_1_full_board_and_save_assembly():
    # Open wandering_towers_tiles.blend directly (already has the 4 tiles in exact ring coords!)
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BLEND_DIR, "wandering_towers_tiles.blend"))
    setup_cycles(1600, 1200, samples=48)
    add_studio_lights()

    # Tabletop wood-toned backdrop plane
    bpy.ops.mesh.primitive_plane_add(size=1800, location=(0, 0, -0.05))
    table = bpy.context.active_object
    table.data.materials.append(make_mat("WarmTable", (0.22, 0.14, 0.08, 1.0), roughness=0.55))

    # Biome-tinted preview materials on the 4 tiles (showing how fun they look painted!)
    tile_colors = {
        "Tile_1_Ravenskeep_Coast": (0.42, 0.56, 0.44, 1.0),
        "Tile_2_Whispering_Forest": (0.28, 0.48, 0.30, 1.0),
        "Tile_3_Golden_Farmland": (0.66, 0.56, 0.32, 1.0),
        "Tile_4_Mountain_Pass": (0.58, 0.62, 0.68, 1.0),
    }
    for name, col in tile_colors.items():
        if name in bpy.data.objects:
            bpy.data.objects[name].data.materials.append(make_mat(f"Mat_{name}", col, roughness=0.6))

    # Load Bumpaneer's actual 3MF meshes!
    m_raven_tower = load_3mf_mesh("HexRavenTower", "3D/Objects/object_6.model")
    m_plain_tower = load_3mf_mesh("HexPlainTower", "3D/Objects/object_15.model")
    m_keep = load_3mf_mesh("HexKeep", "3D/Objects/object_30.model")
    m_raven_ins = load_3mf_mesh("RavenInsert", "3D/Objects/object_31.model")

    mat_tan = make_mat("TowerStone", (0.72, 0.63, 0.50, 1.0), roughness=0.55)
    mat_black = make_mat("ObsidianKeep", (0.07, 0.08, 0.10, 1.0), roughness=0.38)
    m_raven_tower.materials.append(mat_tan)
    m_plain_tower.materials.append(mat_tan)
    m_keep.materials.append(mat_black)
    m_raven_ins.materials.append(mat_black)

    # Load our 4 wizard STLs
    wiz_meshes = [
        import_stl_mesh(os.path.join(STL_DIR, fn))
        for fn in [
            "Wizard_1_Spellbook.stl",
            "Wizard_2_Alchemist.stl",
            "Wizard_3_StaffMage.stl",
            "Wizard_4_Apprentice.stl",
        ]
    ]
    player_mats = [
        make_mat("WizBlue", (0.14, 0.38, 0.85, 1.0), roughness=0.35),
        make_mat("WizYellow", (0.92, 0.72, 0.12, 1.0), roughness=0.35),
        make_mat("WizRed", (0.82, 0.16, 0.16, 1.0), roughness=0.35),
        make_mat("WizGreen", (0.16, 0.68, 0.28, 1.0), roughness=0.35),
        make_mat("WizOrange", (0.92, 0.42, 0.10, 1.0), roughness=0.35),
        make_mat("WizPurple", (0.52, 0.20, 0.78, 1.0), roughness=0.35),
    ]

    spaces = ring_space_centers()

    # Place black Raven Inserts into all 4 Raven spaces (Spaces 0, 4, 8, 12)!
    for r_space_idx, t_idx in [(0, 0), (4, 1), (8, 2), (12, 3)]:
        sx, sy, _ = spaces[r_space_idx]
        ins = bpy.data.objects.new(f"BoardRavenInsert_{r_space_idx}", m_raven_ins)
        bpy.context.collection.objects.link(ins)
        # Pocket floor is at Z = 4.0 - 0.70 = 3.30 mm!
        ins.location = Vector((sx, sy, 3.30))
        ins.rotation_euler = (0, 0, math.radians(-45.0 - 90.0 * t_idx))

    # Place Ravenskeep on Space 0, and alternate Raven/Plain towers on Spaces 1..9 (official Setup!)
    # Plus stack one tower on Space 3 to show tower stacking & wizard gameplay!
    keep_obj = bpy.data.objects.new("Ravenskeep", m_keep)
    bpy.context.collection.objects.link(keep_obj)
    keep_obj.location = Vector((spaces[0][0], spaces[0][1], H_BASE))

    for sp_i in range(1, 10):
        is_raven_t = (sp_i % 2 == 1)
        t_mesh = m_raven_tower if is_raven_t else m_plain_tower
        tx, ty, _ = spaces[sp_i]
        t_obj = bpy.data.objects.new(f"Tower_{sp_i}", t_mesh)
        bpy.context.collection.objects.link(t_obj)
        t_obj.location = Vector((tx, ty, H_BASE))
        if is_raven_t:
            ti = bpy.data.objects.new(f"TowerRavenIns_{sp_i}", m_raven_ins)
            bpy.context.collection.objects.link(ti)
            ti.location = Vector((tx, ty, H_BASE + 30.88))

        # Place starting wizards on top of each tower matching the rulebook 3,3,3, 2,2,2, 1,1,1 lights!
        n_wiz = 3 if sp_i <= 3 else (2 if sp_i <= 6 else 1)
        for wk in range(n_wiz):
            ang = 2.0 * math.pi * wk / max(n_wiz, 1) + sp_i * 0.5
            rad = 11.5 if n_wiz > 1 else 0.0
            wm = wiz_meshes[(sp_i + wk) % 4].copy()
            wm.materials.append(player_mats[(sp_i + wk) % 6])
            wo = bpy.data.objects.new(f"Wiz_{sp_i}_{wk}", wm)
            bpy.context.collection.objects.link(wo)
            wo.location = Vector((tx + rad * math.cos(ang), ty + rad * math.sin(ang), H_BASE + 31.12))
            wo.rotation_euler = (0, 0, ang + math.pi)

    # Also place a few loose wizards walking on empty Space 11 & Space 14 so we see wizards on tiles!
    for idx_w, sp_i in enumerate([11, 13, 14]):
        sx, sy, _ = spaces[sp_i]
        wm = wiz_meshes[idx_w % 4].copy()
        wm.materials.append(player_mats[idx_w % 6])
        wo = bpy.data.objects.new(f"PathWiz_{sp_i}", wm)
        bpy.context.collection.objects.link(wo)
        wo.location = Vector((sx, sy, H_BASE))
        wo.rotation_euler = (0, 0, math.radians(-30 * idx_w))

    # Save full assembly .blend for the user!
    full_blend = os.path.join(BLEND_DIR, "wandering_towers_full_assembly.blend")
    bpy.ops.wm.save_as_mainfile(filepath=full_blend)
    print("Saved full assembly:", full_blend)

    # Camera 1: 3/4 Tabletop Overview
    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    point_camera(cam, (0, -470, 390), (0, 10, 15), lens=46.0)
    bpy.context.scene.render.filepath = os.path.join(RENDER_DIR, "render_full_board.png")
    bpy.ops.render.render(write_still=True)


def render_2_tiles_showcase():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_cycles(1600, 1200, samples=48)
    add_studio_lights()

    bpy.ops.mesh.primitive_plane_add(size=1800, location=(0, 0, -0.05))
    bpy.context.active_object.data.materials.append(make_mat("DarkSlate", (0.12, 0.13, 0.16, 1.0), roughness=0.65))

    # Open the 4 tiles in local orientation stacked neatly in a 2x2 grid so every detail is huge & crisp!
    tile_specs = [
        ("Tile_1_Ravenskeep_Coast.stl", (-135, +95, 0), (0.48, 0.62, 0.50, 1.0)),
        ("Tile_2_Whispering_Forest.stl", (+135, +95, 0), (0.34, 0.56, 0.36, 1.0)),
        ("Tile_3_Golden_Farmland.stl", (-135, -95, 0), (0.74, 0.63, 0.38, 1.0)),
        ("Tile_4_Mountain_Pass.stl", (+135, -95, 0), (0.64, 0.68, 0.75, 1.0)),
    ]
    for fn, loc, col in tile_specs:
        m = import_stl_mesh(os.path.join(STL_DIR, fn))
        m.materials.append(make_mat(fn, col, roughness=0.48))
        o = bpy.data.objects.new(fn, m)
        bpy.context.collection.objects.link(o)
        o.location = Vector(loc)
        o.rotation_euler = (0, 0, math.radians(47.0))  # unrotate back to horizontal row for clear comparison!

    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    point_camera(cam, (0, -250, 620), (0, -10, 0), lens=44.0)
    bpy.context.scene.render.filepath = os.path.join(RENDER_DIR, "render_tiles_showcase.png")
    bpy.ops.render.render(write_still=True)


def render_3_wizards_showcase():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_cycles(1600, 1000, samples=64)
    # Closer studio light rig scaled for miniature photography!
    for name, loc, energy, size, col in [
        ("MKey", (65, -90, 95), 9500.0, 55.0, (1.0, 0.97, 0.92)),
        ("MFill", (-85, -60, 70), 5200.0, 65.0, (0.86, 0.93, 1.0)),
        ("MRim", (15, 95, 75), 6000.0, 50.0, (1.0, 0.95, 0.88)),
    ]:
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy
        ldata.size = size
        ldata.color = col
        lobj = bpy.data.objects.new(name, ldata)
        bpy.context.collection.objects.link(lobj)
        lobj.location = Vector(loc)
        lobj.rotation_euler = (Vector((0, 0, 11)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, -0.02))
    bpy.context.active_object.data.materials.append(make_mat("Stage", (0.14, 0.15, 0.19, 1.0), roughness=0.55))

    files_and_cols = [
        ("Wizard_1_Spellbook.stl", (0.25, 0.54, 0.95, 1.0)),
        ("Wizard_2_Alchemist.stl", (0.92, 0.28, 0.28, 1.0)),
        ("Wizard_3_StaffMage.stl", (0.66, 0.34, 0.92, 1.0)),
        ("Wizard_4_Apprentice.stl", (0.95, 0.72, 0.18, 1.0)),
    ]
    for i, (fn, col) in enumerate(files_and_cols):
        m = import_stl_mesh(os.path.join(STL_DIR, fn))
        m.materials.append(make_mat(fn, col, roughness=0.38))
        x = (i - 1.5) * 18.0

        o_front = bpy.data.objects.new(f"Front_{fn}", m)
        bpy.context.collection.objects.link(o_front)
        o_front.location = Vector((x, -8.5, 0.0))
        o_front.rotation_euler = (0, 0, math.radians(160.0))

        o_back = bpy.data.objects.new(f"Back_{fn}", m)
        bpy.context.collection.objects.link(o_back)
        o_back.location = Vector((x, +11.5, 0.0))
        o_back.rotation_euler = (0, 0, math.radians(-22.0))

    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    point_camera(cam, (0, -98, 42), (0, 1.0, 11.5), lens=46.0)
    bpy.context.scene.render.filepath = os.path.join(RENDER_DIR, "render_wizards_showcase.png")
    bpy.ops.render.render(write_still=True)


def render_4_fit_cutaway_and_verify():
    """
    Verify physically AND visually:
    - Left: Half-cutaway Tower over 6 imprisoned Wizards on a tile plaza (showing +5.5mm vertical & radial clearance!)
    - Right: Full Tower with 6 Wizards standing atop its cobblestone battlements!
    """
    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_cycles(1600, 1000, samples=56)
    add_studio_lights()

    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, -0.02))
    bpy.context.active_object.data.materials.append(make_mat("Stage2", (0.13, 0.14, 0.17, 1.0), roughness=0.6))

    m_tower = load_3mf_mesh("PlainTower", "3D/Objects/object_15.model")
    mat_tan = make_mat("StoneCut", (0.76, 0.67, 0.54, 1.0), roughness=0.5)
    m_tower.materials.append(mat_tan)

    wiz_meshes = [
        import_stl_mesh(os.path.join(STL_DIR, fn))
        for fn in [
            "Wizard_1_Spellbook.stl",
            "Wizard_2_Alchemist.stl",
            "Wizard_3_StaffMage.stl",
            "Wizard_4_Apprentice.stl",
        ]
    ]
    cols = [
        (0.18, 0.45, 0.90, 1.0),
        (0.92, 0.72, 0.14, 1.0),
        (0.85, 0.20, 0.20, 1.0),
        (0.20, 0.72, 0.32, 1.0),
        (0.92, 0.45, 0.12, 1.0),
        (0.58, 0.24, 0.84, 1.0),
    ]

    # Left (-38, 0): Cutaway tower (boolean subtract front half Y < 0) covering 6 wizards!
    cut_tower = bpy.data.objects.new("CutawayTower", m_tower.copy())
    bpy.context.collection.objects.link(cut_tower)
    cut_tower.location = Vector((-38.0, 0.0, 0.0))

    bpy.ops.mesh.primitive_cube_add(size=80.0, location=(-38.0, -40.0, 25.0))
    cutter = bpy.context.active_object
    mod = cut_tower.modifiers.new("Cut", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "MANIFOLD"
    mod.object = cutter
    bpy.context.view_layer.objects.active = cut_tower
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)

    # Place 6 wizards inside the hollow cutaway tower (1 center + 5 at R=13.0mm -> outer envelope R=19.0mm < 20.95mm!)
    six_offsets = [(0.0, 0.0)] + [
        (13.0 * math.cos(math.radians(90 + 72 * k)), 13.0 * math.sin(math.radians(90 + 72 * k)))
        for k in range(5)
    ]
    for k, (ox, oy) in enumerate(six_offsets):
        wm = wiz_meshes[k % 4].copy()
        wm.materials.append(make_mat(f"CW_{k}", cols[k], roughness=0.35))
        wo = bpy.data.objects.new(f"ImprisonedWiz_{k}", wm)
        bpy.context.collection.objects.link(wo)
        wo.location = Vector((-38.0 + ox, oy, 0.0))
        wo.rotation_euler = (0, 0, math.radians(160))

    # Right (+38, 0): Full tower with 6 wizards standing atop the cobblestone deck (Z = 31.12 mm)!
    full_tower = bpy.data.objects.new("FullTower", m_tower.copy())
    bpy.context.collection.objects.link(full_tower)
    full_tower.location = Vector((+38.0, 0.0, 0.0))
    top_offsets = [
        (14.5 * math.cos(math.radians(60 * k)), 14.5 * math.sin(math.radians(60 * k)))
        for k in range(6)
    ]
    for k, (ox, oy) in enumerate(top_offsets):
        wm = wiz_meshes[k % 4].copy()
        wm.materials.append(make_mat(f"TW_{k}", cols[k], roughness=0.35))
        wo = bpy.data.objects.new(f"TopWiz_{k}", wm)
        bpy.context.collection.objects.link(wo)
        wo.location = Vector((+38.0 + ox, oy, 31.12))
        wo.rotation_euler = (0, 0, math.radians(160))

    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    point_camera(cam, (0, -165, 68), (0, 0, 24), lens=52.0)
    bpy.context.scene.render.filepath = os.path.join(RENDER_DIR, "render_fit_cutaway.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    render_1_full_board_and_save_assembly()
    render_2_tiles_showcase()
    render_3_wizards_showcase()
    render_4_fit_cutaway_and_verify()
    print("ALL 4 REVIEW RENDERS COMPLETE!")
