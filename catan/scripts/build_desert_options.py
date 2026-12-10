#!/usr/bin/env python3
"""Build two remastered Catan Desert Tile options on the exact calibrated Hex blank:

  1. Hex_Desert_Opt_Sphinx.stl        — Alan's harvested 2024 Blender Sphinx head rising
                                        from swirling sand dunes + flat Ø20mm Robber courtyard.
  2. Hex_Desert_Opt_PyramidOasis.stl  — Stepped desert pyramid, terraced canyon mesas,
                                        desert agave/cacti & sunken Ø20mm Robber oasis pad.

Leaves original `Hex_Desert.stl` untouched for side-by-side comparison on the GitHub Pages viewer.

Run with:
  blender --background --python catan/scripts/build_desert_options.py
"""
import math
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

SCRIPT_DIR = Path(__file__).resolve().parent
CATAN_DIR = SCRIPT_DIR.parent
STL_DIR = CATAN_DIR / "stl"
HARVESTED_SPHINX = CATAN_DIR / "harvested" / "Legacy_Desert_Sphinx_From_Gcode.stl"
RENDER_OUT = CATAN_DIR / "renders" / "desert_options_comparison.png"

sys.path.insert(0, str(SCRIPT_DIR))
import build_board_core as core


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.001


def make_box_obj(name, cx, cy, z0, z1, sx, sy, rot_z_deg=0.0, taper_top=1.0):
    bm = bmesh.new()
    hx, hy = sx / 2.0, sy / 2.0
    tx, ty = hx * taper_top, hy * taper_top
    b0 = bm.verts.new((-hx, -hy, z0))
    b1 = bm.verts.new((hx, -hy, z0))
    b2 = bm.verts.new((hx, hy, z0))
    b3 = bm.verts.new((-hx, hy, z0))
    t0 = bm.verts.new((-tx, -ty, z1))
    t1 = bm.verts.new((tx, -ty, z1))
    t2 = bm.verts.new((tx, ty, z1))
    t3 = bm.verts.new((-tx, ty, z1))
    bm.faces.new((b3, b2, b1, b0))
    bm.faces.new((t0, t1, t2, t3))
    bm.faces.new((b0, b1, t1, t0))
    bm.faces.new((b1, b2, t2, t1))
    bm.faces.new((b2, b3, t3, t2))
    bm.faces.new((b3, b0, t0, t3))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if rot_z_deg != 0.0:
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(rot_z_deg), 3, "Z"))
    bmesh.ops.translate(bm, verts=bm.verts, vec=(cx, cy, 0.0))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def build_sphinx_option():
    """Option 2: Alan's harvested 2024 Sphinx head rising from dunes + flat Robber courtyard."""
    obj = core.build_hex_blank("Hex_Desert_Opt_Sphinx", has_dish=False)
    Z_DECK = core.Z_DECK

    # Import Alan's harvested 2024 Desert Sphinx mesh
    bpy.ops.wm.stl_import(filepath=str(HARVESTED_SPHINX))
    sphinx = bpy.context.active_object
    sphinx.name = "SphinxSculpt"

    # Isolate the sculpted Sphinx head cleanly above the legacy 2024 hex slab (Z > 4.2mm)
    # and keep only geometry inside the central head radius (r <= 21mm)
    bm = bmesh.new()
    bm.from_mesh(sphinx.data)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    cx, cy = (min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0
    for v in bm.verts:
        v.co.x -= cx
        v.co.y -= cy

    # Bisect off legacy hex slab + low dune tendrils cleanly below Z=5.8mm
    bmesh.ops.bisect_plane(
        bm,
        geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
        plane_co=(0, 0, 5.8),
        plane_no=(0, 0, 1),
        clear_inner=True,
    )
    # Drop any disconnected dune crumbs outside the Sphinx head body (keep largest island)
    visited = set()
    islands = []
    for v in bm.verts:
        if v in visited:
            continue
        stack = [v]
        comp = []
        visited.add(v)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.link_edges:
                nb = e.other_vert(cur)
                if nb not in visited:
                    visited.add(nb)
                    stack.append(nb)
        islands.append(comp)
    if len(islands) > 1:
        biggest = max(islands, key=len)
        keep_set = set(biggest)
        del_verts = [v for v in bm.verts if v not in keep_set]
        bmesh.ops.delete(bm, geom=del_verts, context="VERTS")

    # Fill the bottom cut cap so the Sphinx bust is 100% solid
    open_edges = [e for e in bm.edges if e.is_boundary]
    if open_edges:
        bmesh.ops.holes_fill(bm, edges=open_edges, sides=0)

    # Shift bottom to Z=0, scale to 0.85x so it fits heroically on the north half,
    # tilt 6 deg nose-up for crisp support-free chin/ear printability
    min_z = min(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.z -= min_z
    bmesh.ops.scale(bm, vec=(0.85, 0.85, 0.88), verts=bm.verts)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(-6.0), 3, "X"))

    # Shift to sit buried cleanly into the dune mound on the back-north half (Y = +13.0mm)
    min_z2 = min(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.y += 13.0
        v.co.z = v.co.z - min_z2 + Z_DECK - 1.4
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(sphinx.data)
    bm.free()

    # Build a tapered sand-dune collar embracing the Sphinx neck/chin cleanly (zero overhangs!)
    parts = []
    parts.append(core.make_cylinder_obj("SphinxDuneBase", 0.0, 13.0, Z_DECK - 0.5, Z_DECK + 4.0, 19.0, 14.2, segs=32))

    # Sweeping organic sand dunes wrapping around the Sphinx and framing the south Robber courtyard!
    dune_arcs = [
        (35, 25.5, 22.0, 4.2, 3.6),
        (145, 25.5, 22.0, 4.2, 3.6),
        (90, 27.5, 20.0, 4.0, 3.4),
        (215, 25.0, 18.0, 3.6, 2.8),
        (325, 25.0, 18.0, 3.6, 2.8),
    ]
    for di, (deg, rad, span, max_hw, max_h) in enumerate(dune_arcs):
        ang = math.radians(deg)
        n_dir = Vector((math.cos(ang), math.sin(ang)))
        t_dir = Vector((-math.sin(ang), math.cos(ang)))
        pts, hws, hs = [], [], []
        for s in range(11):
            u = (s / 10.0 - 0.5) * span
            v = -0.04 * (u * u) + 1.4 * math.sin(u * 0.25 + di)
            p = n_dir * (rad + v) + t_dir * u
            pts.append((p.x, p.y))
            env = math.sin(math.pi * s / 10.0)
            hws.append(0.8 + max_hw * env)
            hs.append(0.3 + max_h * (env ** 0.85))
        parts.append(core.make_curved_ridge_obj(f"SphinxDune_{di}", pts, hws, hs, Z_DECK - 0.3))

    # Twin tapered Egyptian stone pylons flanking the flat Ø20mm Robber courtyard at (0, -15.5)
    parts.append(make_box_obj("PylonL", -15.0, -11.5, Z_DECK - 0.4, Z_DECK + 6.2, 4.2, 3.0, rot_z_deg=18, taper_top=0.72))
    parts.append(make_box_obj("PylonR", 15.0, -11.5, Z_DECK - 0.4, Z_DECK + 6.2, 4.2, 3.0, rot_z_deg=-18, taper_top=0.72))

    # Union dunes + pylons + Sphinx cleanly onto calibrated hex blank
    core.join_objects(obj, parts)
    core.apply_bool(obj, sphinx, "UNION")
    core.delete_obj(sphinx)

    # Sunken stone ring framing the flat Ø20mm Robber courtyard at (0, -15.5)
    ry = -15.5
    ring_cut = core.make_cylinder_obj("CourtRing", 0.0, ry, Z_DECK - 0.8, Z_DECK + 1.2, 11.4, 11.8, segs=36)
    ring_in = core.make_cylinder_obj("CourtIn", 0.0, ry, Z_DECK - 1.0, Z_DECK + 1.5, 9.8, 9.8, segs=36)
    core.apply_bool(ring_cut, ring_in, "DIFFERENCE")
    core.delete_obj(ring_in)
    core.apply_bool(obj, ring_cut, "DIFFERENCE")
    core.delete_obj(ring_cut)

    # Light decimate on high-poly union to keep STL crisp yet fast in browser viewer
    dec = obj.modifiers.new("BrowserClean", "DECIMATE")
    dec.ratio = 0.45
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier="BrowserClean")

    # Ensure strictly Z=0 flush & clean normals
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    min_z = min(v.co.z for v in bm.verts)
    if abs(min_z) > 1e-4:
        for v in bm.verts:
            v.co.z -= min_z
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def build_pyramid_oasis_option():
    """Option 3 (Other): Stepped sandstone pyramid, layered mesas, desert agave & sunken Robber oasis."""
    obj = core.build_hex_blank("Hex_Desert_Opt_PyramidOasis", has_dish=False)
    Z_DECK = core.Z_DECK
    parts = []

    # 1. Weathered 5-tier stepped sandstone pyramid on northwest ridge (-11.5, +12.5)
    px, py = -11.5, 12.5
    tiers = [
        (23.5, 0.0, 3.0),
        (19.2, 2.7, 5.8),
        (14.8, 5.5, 8.6),
        (10.4, 8.3, 11.4),
        (6.0, 11.1, 13.8),
    ]
    for ti, (w, dz0, dz1) in enumerate(tiers):
        parts.append(make_box_obj(f"PyrTier_{ti}", px, py, Z_DECK + dz0 - 0.3, Z_DECK + dz1, w, w, rot_z_deg=24.0, taper_top=0.88))
    # Cap pyramidion
    parts.append(make_box_obj("PyrCap", px, py, Z_DECK + 13.5, Z_DECK + 15.8, 4.8, 4.8, rot_z_deg=24.0, taper_top=0.12))
    # Temple staircase ramp descending toward center
    ang = math.radians(24.0 - 90.0)
    for si in range(4):
        d = 9.0 + si * 2.2
        h = 5.4 - si * 1.1
        sx = px + math.cos(ang) * d
        sy = py + math.sin(ang) * d
        parts.append(make_box_obj(f"PyrStep_{si}", sx, sy, Z_DECK - 0.3, Z_DECK + h, 5.0, 2.8, rot_z_deg=24.0, taper_top=0.92))

    # 2. Layered sandstone mesa / canyon bluff on northeast ridge (+17.5, +13.0)
    parts.append(core.make_cylinder_obj("MesaBase", 17.5, 13.0, Z_DECK - 0.4, Z_DECK + 4.0, 11.5, 9.2, segs=7))
    parts.append(core.make_cylinder_obj("MesaMid", 18.2, 13.8, Z_DECK + 3.6, Z_DECK + 7.2, 8.0, 6.2, segs=7))
    parts.append(core.make_cylinder_obj("MesaTop", 18.8, 14.2, Z_DECK + 6.9, Z_DECK + 9.2, 5.0, 3.6, segs=6))

    # 3. Companion small satellite pyramid / ruined shrine on southwest (-19.5, -11.5)
    parts.append(make_box_obj("MiniPyr0", -19.5, -11.5, Z_DECK - 0.4, Z_DECK + 3.2, 10.0, 10.0, rot_z_deg=-15.0, taper_top=0.82))
    parts.append(make_box_obj("MiniPyr1", -19.5, -11.5, Z_DECK + 2.9, Z_DECK + 6.8, 7.2, 7.2, rot_z_deg=-15.0, taper_top=0.18))

    # 4. Sweeping wind-carved sand dunes along south & west margins
    dune_arcs = [
        (250, 26.5, 22.0, 4.0, 3.2),
        (335, 26.0, 20.0, 3.8, 3.0),
        (175, 25.5, 18.0, 3.6, 2.9),
    ]
    for di, (deg, rad, span, max_hw, max_h) in enumerate(dune_arcs):
        ang = math.radians(deg)
        n_dir = Vector((math.cos(ang), math.sin(ang)))
        t_dir = Vector((-math.sin(ang), math.cos(ang)))
        pts, hws, hs = [], [], []
        for s in range(11):
            u = (s / 10.0 - 0.5) * span
            v = -0.04 * (u * u) + 1.3 * math.sin(u * 0.25 + di)
            p = n_dir * (rad + v) + t_dir * u
            pts.append((p.x, p.y))
            env = math.sin(math.pi * s / 10.0)
            hws.append(0.8 + max_hw * env)
            hs.append(0.3 + max_h * (env ** 0.85))
        parts.append(core.make_curved_ridge_obj(f"PyrDune_{di}", pts, hws, hs, Z_DECK - 0.3))

    # 5. Raised stepped stone curb framing the flat Ø20mm Robber Oasis Arena at (+8.0, -9.5)
    ox, oy = 8.0, -9.5
    curb_out = core.make_cylinder_obj("OasisCurbOut", ox, oy, Z_DECK - 0.3, Z_DECK + 1.4, 12.2, 11.6, segs=32)
    curb_in = core.make_cylinder_obj("OasisCurbIn", ox, oy, Z_DECK - 0.6, Z_DECK + 2.0, 10.0, 10.4, segs=32)
    core.apply_bool(curb_out, curb_in, "DIFFERENCE")
    core.delete_obj(curb_in)
    parts.append(curb_out)

    # Union all features cleanly onto the calibrated hex blank
    core.join_objects(obj, parts)

    # Carve a subtle recessed oasis crescent channel right beside the Robber pad
    pool = core.make_cylinder_obj("OasisPool", ox + 4.5, oy - 3.0, Z_DECK - 0.9, Z_DECK + 0.5, 4.5, 5.2, segs=24)
    core.apply_bool(obj, pool, "DIFFERENCE")
    core.delete_obj(pool)

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    min_z = min(v.co.z for v in bm.verts)
    if abs(min_z) > 1e-4:
        for v in bm.verts:
            v.co.z -= min_z
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def audit_robber_fit(hex_stl_path, robber_xy):
    """Verify Piece_Robber.stl (Ø14x25mm) sits cleanly with zero collisions on the hex pad."""
    clear_scene()
    bpy.ops.wm.stl_import(filepath=str(hex_stl_path))
    hx = bpy.context.active_object
    bpy.ops.wm.stl_import(filepath=str(STL_DIR / "Piece_Robber.stl"))
    rob = bpy.context.active_object

    # Place robber standing right on the flat deck (center_xy=True shifts Z0=0, deck top = Z_DECK)
    # Check Robber's actual min Z (stl_import keeps Piece_Robber bottom at Z=0)
    rob_min_z = min(v.co.z for v in rob.data.vertices)
    # Find local deck Z right under robber_xy via raycast downward from Z=50
    from mathutils.bvhtree import BVHTree
    deps = bpy.context.evaluated_depsgraph_get()
    bvh_h = BVHTree.FromObject(hx, deps)
    hit_loc, _, _, _ = bvh_h.ray_cast(Vector((robber_xy[0], robber_xy[1], 50.0)), Vector((0.0, 0.0, -1.0)))
    pad_z = hit_loc.z if hit_loc else core.Z_DECK
    rob.location = (robber_xy[0], robber_xy[1], pad_z - rob_min_z + 0.15)
    bpy.context.view_layer.update()

    bvh_r = BVHTree.FromObject(rob, deps)
    overlaps = bvh_h.overlap(bvh_r)
    return len(overlaps), round(pad_z, 2)


def render_three_up():
    """Render Orig vs Sphinx vs Pyramid-Oasis side-by-side with Piece_Robber standing on each!"""
    clear_scene()
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.studio_light = "studio.sl"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 680
    scene.render.filepath = str(RENDER_OUT)

    mat_sand = bpy.data.materials.new("Sand")
    mat_sand.diffuse_color = (0.82, 0.72, 0.50, 1.0)
    mat_rob = bpy.data.materials.new("RobberBlack")
    mat_rob.diffuse_color = (0.14, 0.16, 0.20, 1.0)

    specs = [
        ("Hex_Desert.stl", -98.0, (0.0, 0.0)),
        ("Hex_Desert_Opt_Sphinx.stl", 0.0, (0.0, -15.5)),
        ("Hex_Desert_Opt_PyramidOasis.stl", 98.0, (8.0, -9.5)),
    ]
    for fname, xoff, rxy in specs:
        bpy.ops.wm.stl_import(filepath=str(STL_DIR / fname))
        ob = bpy.context.active_object
        ob.location.x = xoff
        ob.data.materials.append(mat_sand)

        bpy.ops.wm.stl_import(filepath=str(STL_DIR / "Piece_Robber.stl"))
        rb = bpy.context.active_object
        rb.location = (xoff + rxy[0], rxy[1], core.Z_DECK)
        rb.data.materials.append(mat_rob)

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 42
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = (0.0, -255.0, 210.0)
    direction = Vector((0.0, 0.0, 6.0)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    RENDER_OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)
    print(f"Rendered comparison to {RENDER_OUT}")


def build_solid_smooth_sphinx(Z_DECK, sx, sy, scale_xy=0.72, scale_z=0.76, yaw_deg=26.0):
    """Preserve Alan's true 3D sculpted Sphinx face/chin/lips/ears while:
    1. Collapsing the hollow internal shell & deep hollow mouth/throat with a recessed solid core
       (leaves a clean ~1.5mm sculpted mouth shadow without deep support-needing overhangs).
    2. Applying fine Voxel Remesh (0.38mm) + 12 passes of Laplacian Smooth for silky-smooth polys
       (~11-13k tris, zero chunky facets).
    """
    bpy.ops.wm.stl_import(filepath=str(HARVESTED_SPHINX))
    sphinx = bpy.context.active_object
    sphinx.name = "SphinxSilky"

    bm = bmesh.new()
    bm.from_mesh(sphinx.data)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    cx, cy = (min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0
    for v in bm.verts:
        v.co.x -= cx
        v.co.y -= cy

    # Trim off legacy 2024 hex slab + dangling low tendrils cleanly
    bmesh.ops.bisect_plane(
        bm,
        geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
        plane_co=(0, 0, 5.8),
        plane_no=(0, 0, 1),
        clear_inner=True,
    )
    # Keep only the main Sphinx head island
    visited = set()
    islands = []
    for v in bm.verts:
        if v in visited:
            continue
        stack = [v]
        comp = []
        visited.add(v)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.link_edges:
                nb = e.other_vert(cur)
                if nb not in visited:
                    visited.add(nb)
                    stack.append(nb)
        islands.append(comp)
    if len(islands) > 1:
        keep_set = set(max(islands, key=len))
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in keep_set], context="VERTS")

    open_edges = [e for e in bm.edges if e.is_boundary]
    if open_edges:
        bmesh.ops.holes_fill(bm, edges=open_edges, sides=0)

    min_z = min(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.z -= min_z
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(sphinx.data)
    bm.free()

    # Remesh raw Sphinx cleanly first so it's 100% manifold for exact Boolean UNION
    bpy.context.view_layer.objects.active = sphinx
    sphinx.select_set(True)
    rem0 = sphinx.modifiers.new("PreRemesh", "REMESH")
    rem0.mode = "VOXEL"
    rem0.voxel_size = 0.40
    bpy.ops.object.modifier_apply(modifier="PreRemesh")

    # Fill the hollow internal skull & collapse the hollow mouth cavity via TRUE Boolean UNION!
    # Core 1: Solid cranium core filling the interior skull cavity cleanly up under the crown
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1.0, location=(0.0, -2.5, 9.2))
    core1 = bpy.context.active_object
    core1.scale = (12.0, 12.2, 8.6)
    bpy.ops.object.transform_apply(scale=True)

    # Core 2: Recessed inner-mouth / under-snout tapered cone (leaves ~1.5mm sculpted lip shadow,
    # collapses the deep hollow mouth cavity into a gentle printable slope!)
    bpy.ops.mesh.primitive_cone_add(
        vertices=32, radius1=11.5, radius2=7.8, depth=12.5, location=(0.0, -9.2, 4.5)
    )
    core2 = bpy.context.active_object

    # Core 3: Tall tapered sand-dune collar extending well below Z=0 so even after 8-deg nose-up tilt
    # the entire footprint embeds solidly into the Z=7.0mm hex deck (ZERO air gap under chin!)
    bpy.ops.mesh.primitive_cone_add(
        vertices=32, radius1=19.8, radius2=13.8, depth=9.5, location=(0.0, -1.8, 0.2)
    )
    core3 = bpy.context.active_object

    for plug in (core1, core2, core3):
        core.apply_bool(sphinx, plug, "UNION")
        core.delete_obj(plug)

    # Fine 0.38mm Voxel Remesh -> seamless fused silky topology
    bpy.context.view_layer.objects.active = sphinx
    sphinx.select_set(True)
    rem = sphinx.modifiers.new("SolidRemesh", "REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = 0.38
    bpy.ops.object.modifier_apply(modifier="SolidRemesh")

    # Strip any trapped internal hollow shell cavities (keep ONLY the single outer skin island!)
    bm_clean = bmesh.new()
    bm_clean.from_mesh(sphinx.data)
    visited = set()
    shells = []
    for v in bm_clean.verts:
        if v in visited:
            continue
        stack = [v]
        comp = []
        visited.add(v)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.link_edges:
                nb = e.other_vert(cur)
                if nb not in visited:
                    visited.add(nb)
                    stack.append(nb)
        shells.append(comp)
    if len(shells) > 1:
        outer_shell = set(max(shells, key=len))
        inner_verts = [v for v in bm_clean.verts if v not in outer_shell]
        bmesh.ops.delete(bm_clean, geom=inner_verts, context="VERTS")
        print(f"[SOLIDIFY] Removed {len(shells)-1} internal hollow cavity shell(s) ({len(inner_verts)} inner verts)")
    bmesh.ops.recalc_face_normals(bm_clean, faces=bm_clean.faces)
    bm_clean.to_mesh(sphinx.data)
    bm_clean.free()

    # Silky Laplacian Smooth (erases 0.12mm G-code stair-steps while keeping eyes/nose/ears/mouth!)
    sm = sphinx.modifiers.new("SilkySmooth", "SMOOTH")
    sm.factor = 0.55
    sm.iterations = 12
    bpy.ops.object.modifier_apply(modifier="SilkySmooth")

    # Gentle decimate to ~11-13k silky-smooth tris (3x smoother than before, still super fast in browser!)
    dec = sphinx.modifiers.new("SilkyDecimate", "DECIMATE")
    dec.ratio = 0.20
    bpy.ops.object.modifier_apply(modifier="SilkyDecimate")

    # Scale, gentle 8 deg nose-up tilt, yaw toward courtyard, and slice bottom flat at Z=Z_DECK-2.0
    # so 100% of the tilted base embeds deeply into the Z=7.0mm hex deck with ZERO air gap!
    bm = bmesh.new()
    bm.from_mesh(sphinx.data)
    bmesh.ops.scale(bm, vec=(scale_xy, scale_xy, scale_z), verts=bm.verts)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(-8.0), 3, "X"))
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(yaw_deg), 3, "Z"))
    # Position so top of Sphinx sits cleanly ~16mm above Z_DECK while base plunges below Z_DECK
    max_z2 = max(v.co.z for v in bm.verts)
    z_shift = (Z_DECK + 16.0) - max_z2
    for v in bm.verts:
        v.co.x += sx
        v.co.y += sy
        v.co.z += z_shift
    # Trim anything plunging below Z=2.0mm so it stays cleanly inside the 7.0mm hex slab
    bmesh.ops.bisect_plane(
        bm,
        geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
        plane_co=(0, 0, 2.0),
        plane_no=(0, 0, 1),
        clear_inner=True,
    )
    open_bot = [e for e in bm.edges if e.is_boundary]
    if open_bot:
        bmesh.ops.holes_fill(bm, edges=open_bot, sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(sphinx.data)
    bm.free()
    return sphinx


def build_sphinx_pyramid_option():
    """Option D (Alan's Winning Clean Combo): 1 stepped pyramid, 1 silky-smooth solid-mouth Sphinx,
    2 small flowing sand dunes, and the sunken Ø20mm Robber courtyard — nothing else."""
    obj = core.build_hex_blank("Hex_Desert_Opt_SphinxPyramid", has_dish=False)
    Z_DECK = core.Z_DECK

    # 1. Silky-smooth, 100% solid-mouth, support-free version of Alan's harvested Sphinx
    sx, sy = 15.0, 9.8
    sphinx = build_solid_smooth_sphinx(Z_DECK, sx, sy, scale_xy=0.72, scale_z=0.78, yaw_deg=26.0)

    parts = []
    # 2. ONE crisp 5-tier stepped sandstone pyramid on the northwest ridge (-14.0, +11.5)
    px, py = -14.0, 11.5
    tiers = [
        (21.0, 0.0, 2.7),
        (17.0, 2.4, 5.2),
        (13.0, 4.9, 7.7),
        (9.0, 7.4, 10.2),
        (5.2, 9.9, 12.4),
    ]
    for ti, (w, dz0, dz1) in enumerate(tiers):
        parts.append(make_box_obj(f"ComboPyr_{ti}", px, py, Z_DECK + dz0 - 0.3, Z_DECK + dz1, w, w, rot_z_deg=22.0, taper_top=0.88))
    parts.append(make_box_obj("ComboPyrCap", px, py, Z_DECK + 12.1, Z_DECK + 14.3, 4.2, 4.2, rot_z_deg=22.0, taper_top=0.12))

    # 3. TWO small, clean sand dunes framing the open desert without clutter
    dune_arcs = [
        (215, 25.5, 19.0, 3.6, 2.8),  # Southwest low crescent dune
        (332, 25.0, 18.0, 3.4, 2.6),  # Southeast low crescent dune
    ]
    for di, (deg, rad, span, max_hw, max_h) in enumerate(dune_arcs):
        ang = math.radians(deg)
        n_dir = Vector((math.cos(ang), math.sin(ang)))
        t_dir = Vector((-math.sin(ang), math.cos(ang)))
        pts, hws, hs = [], [], []
        for s in range(11):
            u = (s / 10.0 - 0.5) * span
            v = -0.04 * (u * u) + 1.1 * math.sin(u * 0.24 + di)
            p = n_dir * (rad + v) + t_dir * u
            pts.append((p.x, p.y))
            env = math.sin(math.pi * s / 10.0)
            hws.append(0.8 + max_hw * env)
            hs.append(0.3 + max_h * (env ** 0.85))
        parts.append(core.make_curved_ridge_obj(f"ComboDune_{di}", pts, hws, hs, Z_DECK - 0.3))

    # Union pyramid + 2 dunes + silky-smooth Sphinx onto calibrated hex blank
    core.join_objects(obj, parts)
    bm_s = bmesh.new()
    bm_s.from_mesh(sphinx.data)
    bmesh.ops.triangulate(bm_s, faces=bm_s.faces)
    bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
    bm_s.to_mesh(sphinx.data)
    bm_s.free()
    core.apply_bool(obj, sphinx, "UNION")
    core.delete_obj(sphinx)

    # 4. Sunken flat Ø20mm Robber courtyard in front at (0.0, -14.5) — clean, nothing else!
    ry = -14.5
    ring_cut = core.make_cylinder_obj("ComboCourtRing", 0.0, ry, Z_DECK - 0.8, Z_DECK + 1.2, 11.4, 11.8, segs=36)
    ring_in = core.make_cylinder_obj("ComboCourtIn", 0.0, ry, Z_DECK - 1.0, Z_DECK + 1.5, 9.8, 9.8, segs=36)
    core.apply_bool(ring_cut, ring_in, "DIFFERENCE")
    core.delete_obj(ring_in)
    core.apply_bool(obj, ring_cut, "DIFFERENCE")
    core.delete_obj(ring_cut)

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.005)
    bmesh.ops.dissolve_degenerate(bm, dist=0.005, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    min_z = min(v.co.z for v in bm.verts)
    if abs(min_z) > 1e-4:
        for v in bm.verts:
            v.co.z -= min_z
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Audit steep overhang area (>48 deg, above Z_DECK + 0.5mm) — should be ~0.0 mm^2!
    steep_area = sum(
        f.calc_area()
        for f in bm.faces
        if f.normal.z < -math.cos(math.radians(48.0)) and f.calc_center_median().z > Z_DECK + 0.5
    )
    print(f"[OVERHANG AUDIT] Hex_Desert_Opt_SphinxPyramid steep overhangs (>48 deg above deck): {steep_area:.2f} mm^2")

    bm.to_mesh(obj.data)
    bm.free()
    return obj


def render_combo_closeup():
    """Render clean 2-angle preview (3/4 hero + top-down) of Hex_Desert_Opt_SphinxPyramid.stl."""
    clear_scene()
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.studio_light = "studio.sl"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 680
    out_png = CATAN_DIR / "renders" / "desert_sphinx_pyramid_combo.png"
    scene.render.filepath = str(out_png)

    mat_sand = bpy.data.materials.new("Sand")
    mat_sand.diffuse_color = (0.82, 0.72, 0.50, 1.0)
    mat_rob = bpy.data.materials.new("RobberBlack")
    mat_rob.diffuse_color = (0.14, 0.16, 0.20, 1.0)

    # Place two copies side-by-side: left = bare tile, right = with Piece_Robber standing in courtyard
    for xoff, with_rob in [(-54.0, False), (54.0, True)]:
        bpy.ops.wm.stl_import(filepath=str(STL_DIR / "Hex_Desert_Opt_SphinxPyramid.stl"))
        ob = bpy.context.active_object
        ob.location.x = xoff
        ob.data.materials.append(mat_sand)
        if with_rob:
            bpy.ops.wm.stl_import(filepath=str(STL_DIR / "Piece_Robber.stl"))
            rb = bpy.context.active_object
            rb.location = (xoff, -14.5, core.Z_DECK)
            rb.data.materials.append(mat_rob)

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 48
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = (0.0, -165.0, 135.0)
    direction = Vector((0.0, 2.0, 6.0)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    out_png.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)
    print(f"Rendered combo preview to {out_png}")


if __name__ == "__main__":
    clear_scene()
    combo_obj = build_sphinx_pyramid_option()
    st_c = core.export_stl(combo_obj, "Hex_Desert_Opt_SphinxPyramid.stl", center_xy=True)
    print("Exported SphinxPyramid:", st_c)
    render_combo_closeup()
