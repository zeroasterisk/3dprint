"""
Blender 5.3 procedural generator for the Universal Artillery Sidewinder X2 Webcam Gantry Arm
+ 1:1 Scale Sidewinder X2 Printer Reference Mockup + Logitech C500 Mockup.

Outputs:
  Printable STLs (`stl/`):
    - `X2_2040_Z_Bracket.stl`      (mounts to front of right 2040 Z-upright; clears Z-rollers)
    - `Webcam_Swept_Arm.stl`       (175 mm stiff cantilevered truss arm + USB cable clips)
    - `Universal_Webcam_Perch.stl` (62x18x10 mm ribbed monitor-edge clip lip + 1/4"-20 tripod slot)
  Reference STLs for 3D Web Viewer context (`stl/`, NOT for printing):
    - `Ref_Sidewinder_X2_Printer.stl` (1:1 scale 300x300x400 mm Sidewinder X2 frame + bed + gantry)
    - `Ref_Logitech_C500.stl`         (ball-shaped Logitech C500 + folding monitor clip mockup)
  Blender Scene & Cycles Renders:
    - `blender/x2_universal_webcam_arm.blend`
    - `renders/render_x2_printer_with_arm.png`
    - `renders/render_x2_webcam_arm.png`
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
from mathutils.bvhtree import BVHTree

WORKSPACE = "/Users/alanblount/Workspaces/3dprint/tools/webcam_mount"
STL_DIR = os.path.join(WORKSPACE, "stl")
BLEND_DIR = os.path.join(WORKSPACE, "blender")
RENDER_DIR = os.path.join(WORKSPACE, "renders")
os.makedirs(STL_DIR, exist_ok=True)
os.makedirs(BLEND_DIR, exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# Parametric Hardware Dimensions (mm)
# ---------------------------------------------------------------------------
EXTR_FRONT_W = 20.0      # Sidewinder X2 2040 Z-upright front-facing width (20 mm x 40 mm deep)
VSLOT_KEY_W = 5.6        # 20-series V-slot alignment key
VSLOT_KEY_D = 1.8        # Shallow key (clears V-wheels completely)
ARM_LENGTH = 175.0       # Forward reach toward front-right bed corner
ARM_SWEEP_DEG = 26.0     # Inward sweep angle toward bed center
PERCH_YAW_DEG = 38.0     # Camera aim angle toward center of 300x300 bed
ARM_HEIGHT = 18.0        # Vertical beam height (prints flat on Z=0)
PERCH_W = 62.0           # Universal monitor-edge bar width (C500, C270, C920, Brio...)
DT_CLEAR = 0.25          # +0.25 mm sliding dovetail clearance per side
DT_IN = 7.0              # Female dovetail narrow throat half-width
DT_OUT = 9.8             # Female dovetail wide back half-width
DT_DEPTH = 8.0           # Dovetail engagement depth

# Mounting point on 1:1 Sidewinder X2 reference frame:
# Bed center at (0, 0, 75), bed spans [-150..+150, -150..+150], right 2040 Z-upright at X = +195, Y = -20..+20
MOUNT_X = 195.0          # center of right 2040 Z-upright
MOUNT_Y = -20.0          # front face of right 2040 Z-upright (pointing toward -Y = front of printer!)
MOUNT_Z = 225.0          # ~150 mm above glass bed surface (Z=75) -> ~32-deg isometric view!


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def link_obj(name, mesh):
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def delete_obj(obj):
    mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    if mesh and mesh.users == 0:
        bpy.data.meshes.remove(mesh)


def _nm(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    c = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    return c


def apply_bool(target, tool, op="UNION"):
    snap = target.data.copy()
    mod = target.modifiers.new(f"B_{op}", type="BOOLEAN")
    mod.operation = op
    mod.solver = "MANIFOLD"
    mod.object = tool
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if _nm(target) > 0:
        old = target.data
        target.data = snap
        bpy.data.meshes.remove(old)
        mod = target.modifiers.new(f"B_{op}_EX", type="BOOLEAN")
        mod.operation = op
        mod.solver = "EXACT"
        mod.object = tool
        bpy.context.view_layer.objects.active = target
        bpy.ops.object.modifier_apply(modifier=mod.name)
    else:
        bpy.data.meshes.remove(snap)
    delete_obj(tool)


def extrude_poly(name, pts_2d, z0, z1):
    bm = bmesh.new()
    n = len(pts_2d)
    bot = [bm.verts.new((x, y, z0)) for x, y in pts_2d]
    top = [bm.verts.new((x, y, z1)) for x, y in pts_2d]
    for ring, flip in ((bot, True), (top, False)):
        poly = [Vector((v.co.x, v.co.y, 0.0)) for v in ring]
        for i0, i1, i2 in tessellate_polygon([poly]):
            a, b, c = ring[i0], ring[i1], ring[i2]
            cz = (b.co.x - a.co.x) * (c.co.y - a.co.y) - (b.co.y - a.co.y) * (c.co.x - a.co.x)
            if (cz < 0 and not flip) or (cz > 0 and flip):
                b, c = c, b
            try:
                bm.faces.new([a, b, c])
            except ValueError:
                pass
    for k in range(n):
        j = (k + 1) % n
        bm.faces.new([bot[k], bot[j], top[j]])
        bm.faces.new([bot[k], top[j], top[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(name)
    bm.to_mesh(m)
    bm.free()
    return link_obj(name, m)


def make_box(name, x0, x1, y0, y1, z0, z1):
    return extrude_poly(name, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)


def make_cyl(name, cx, cy, z0, z1, r, segs=28):
    pts = [(cx + r * math.cos(2 * math.pi * k / segs), cy + r * math.sin(2 * math.pi * k / segs)) for k in range(segs)]
    return extrude_poly(name, pts, z0, z1)


def bvh_overlap(obj_a, mat_a, obj_b, mat_b):
    bm_a = bmesh.new()
    bm_a.from_mesh(obj_a.data)
    bmesh.ops.transform(bm_a, matrix=mat_a, verts=bm_a.verts)
    bvh_a = BVHTree.FromBMesh(bm_a)
    bm_a.free()
    bm_b = bmesh.new()
    bm_b.from_mesh(obj_b.data)
    bmesh.ops.transform(bm_b, matrix=mat_b, verts=bm_b.verts)
    bvh_b = BVHTree.FromBMesh(bm_b)
    bm_b.free()
    return len(bvh_a.overlap(bvh_b))


# ---------------------------------------------------------------------------
# PART 1: X2_2040_Z_Bracket (Back face at Y=0, socket opens toward +Y)
# ---------------------------------------------------------------------------
def build_z_bracket():
    bw = EXTR_FRONT_W + 12.0   # 32 mm wide saddle plate
    bh = 52.0                  # 52 mm tall along Z-upright
    dt_y0 = 6.0
    dt_y1 = dt_y0 + DT_DEPTH   # 14.0 mm
    pts = [
        (-bw / 2, 0.0),
        (-VSLOT_KEY_W / 2, 0.0),
        (-VSLOT_KEY_W / 2 + 0.4, -VSLOT_KEY_D),
        (VSLOT_KEY_W / 2 - 0.4, -VSLOT_KEY_D),
        (VSLOT_KEY_W / 2, 0.0),
        (bw / 2, 0.0),
        (bw / 2, 5.5),
        (DT_OUT + 4.5, 7.5),
        (DT_OUT + 4.5, dt_y1),
        (DT_IN, dt_y1),
        (DT_OUT, dt_y0),
        (-DT_OUT, dt_y0),
        (-DT_IN, dt_y1),
        (-DT_OUT - 4.5, dt_y1),
        (-DT_OUT - 4.5, 7.5),
        (-bw / 2, 5.5),
    ]
    obj = extrude_poly("X2_2040_Z_Bracket", pts, 0.0, bh)

    # Bottom stop floor inside dovetail socket (Z = 0..4.5 mm)
    stop = make_box("DT_Floor", -DT_OUT - 0.5, DT_OUT + 0.5, dt_y0 - 0.5, dt_y1, 0.0, 4.5)
    apply_bool(obj, stop, "UNION")

    # 2x M5 T-nut screw holes (Z = 13 and Z = 39)
    for hz in (13.0, 39.0):
        cyl = make_cyl(f"BoltHole_{hz}", 0.0, 0.0, -4.0, 8.0, 2.7, segs=24)
        bm = bmesh.new()
        bm.from_mesh(cyl.data)
        bmesh.ops.transform(bm, matrix=Matrix.Translation((0.0, 1.5, hz)) @ Matrix.Rotation(math.radians(90.0), 4, "X"), verts=bm.verts)
        bm.to_mesh(cyl.data)
        bm.free()
        apply_bool(obj, cyl, "DIFFERENCE")
    return obj


# ---------------------------------------------------------------------------
# PART 2: Webcam_Swept_Arm (Rear tenon at Y=0..7.7, sweeps +Y & -X to front tenon)
# ---------------------------------------------------------------------------
def build_swept_arm():
    t_in = DT_IN - DT_CLEAR    # 6.75
    t_out = DT_OUT - DT_CLEAR  # 9.55
    t_len = DT_DEPTH - 0.30    # 7.70 mm (0.30 mm back-wall clearance inside bracket!)

    ang = math.radians(ARM_SWEEP_DEG)
    p0 = Vector((0.0, t_len + 0.6))
    p1 = Vector((-ARM_LENGTH * math.sin(ang), t_len + 0.6 + ARM_LENGTH * math.cos(ang)))
    dvec = (p1 - p0).normalized()
    nvec = Vector((-dvec.y, dvec.x))

    # Rear male dovetail tenon (wide end at Y=0, narrow throat at Y=t_len) + neck bridge to beam
    tenon_rear = [(-t_out, 0.0), (t_out, 0.0), (t_in, t_len), (-t_in, t_len)]
    arm = extrude_poly("Webcam_Swept_Arm", tenon_rear, 0.0, ARM_HEIGHT)
    apply_bool(arm, make_box("RearNeck", -6.0, 6.0, t_len - 1.0, t_len + 3.0, 0.0, ARM_HEIGHT), "UNION")

    # Swept structural beam
    hw0, hw1 = 6.0, 5.0
    beam_pts = [
        (p0.x - nvec.x * hw0, p0.y - nvec.y * hw0),
        (p0.x + nvec.x * hw0, p0.y + nvec.y * hw0),
        (p1.x + nvec.x * hw1, p1.y + nvec.y * hw1),
        (p1.x - nvec.x * hw1, p1.y - nvec.y * hw1),
    ]
    apply_bool(arm, extrude_poly("ArmBeam", beam_pts, 0.0, ARM_HEIGHT), "UNION")

    # Weight-saving truss holes
    for t in (0.24, 0.48, 0.72):
        pc = p0.lerp(p1, t)
        apply_bool(arm, make_cyl(f"TrussHole_{t}", pc.x, pc.y, -1.0, ARM_HEIGHT + 1.0, 3.0, segs=18), "DIFFERENCE")

    # Front male dovetail tenon (narrow throat at local y=0, wide tip at local y=+t_len)
    # Matches Perch's female dovetail pocket identically!
    yaw = math.radians(PERCH_YAW_DEG)
    ca, sa = math.cos(yaw), math.sin(yaw)
    def rot_pt(lx, ly):
        return (p1.x + lx * ca - ly * sa, p1.y + lx * sa + ly * ca)

    front_tenon = [
        rot_pt(-t_in, 0.25),
        rot_pt(t_in, 0.25),
        rot_pt(t_out, t_len),
        rot_pt(-t_out, t_len),
    ]
    apply_bool(arm, extrude_poly("FrontTenon", front_tenon, 0.0, ARM_HEIGHT), "UNION")
    # Narrow neck connecting beam tip p1 to front tenon throat (clears DT_IN=7.0!)
    neck_pts = [rot_pt(-5.0, -3.0), rot_pt(5.0, -3.0), rot_pt(5.0, 1.5), rot_pt(-5.0, 1.5)]
    apply_bool(arm, extrude_poly("FrontNeck", neck_pts, 0.0, ARM_HEIGHT), "UNION")

    # 2x Integrated C-shaped USB cable routing clips along outer flank
    for t in (0.35, 0.68):
        pc = p0.lerp(p1, t) + nvec * (hw0 * (1 - t) + hw1 * t + 3.2)
        apply_bool(arm, make_cyl(f"ClipOut_{t}", pc.x, pc.y, 0.0, 9.0, 4.6, segs=24), "UNION")
        apply_bool(arm, make_cyl(f"ClipIn_{t}", pc.x, pc.y, -1.0, 10.0, 2.5, segs=20), "DIFFERENCE")
        slot_c = pc + nvec * 3.5
        apply_bool(arm, make_cyl(f"ClipSlot_{t}", slot_c.x, slot_c.y, -1.0, 10.0, 1.9, segs=12), "DIFFERENCE")

    return arm, p1


# ---------------------------------------------------------------------------
# PART 3: Universal_Webcam_Perch (Female dovetail at Y=0..8.0 -> drops straight onto FrontTenon!)
# ---------------------------------------------------------------------------
def build_universal_perch():
    # Local coords: female dovetail opens at Y = 0 (narrow throat DT_IN) -> widens to DT_OUT at Y = DT_DEPTH (8.0)!
    # So when placed directly at `p1` with rotation `PERCH_YAW_DEG`, `FrontTenon` slides straight down into it!
    deck_pts = [
        (-13.8, 0.0),
        (-DT_IN, 0.0),
        (-DT_OUT, DT_DEPTH),
        (DT_OUT, DT_DEPTH),
        (DT_IN, 0.0),
        (13.8, 0.0),
        (13.8, 10.5),
        (PERCH_W / 2, 10.5),
        (PERCH_W / 2, 36.0),
        (-PERCH_W / 2, 36.0),
        (-PERCH_W / 2, 10.5),
        (-13.8, 10.5),
    ]
    perch = extrude_poly("Universal_Webcam_Perch", deck_pts, 0.0, 18.25)

    # Bottom stop cap under dovetail collar? No, let arm pass flush or stop on top lip:
    # Add a 2.55 mm top ceiling cap at Z = 18.20..20.8 fused into the 18.25 mm collar (+0.20 mm Z clearance!)
    cap = make_box("DT_TopCap", -13.8, 13.8, 0.0, 11.5, 18.20, 20.8)
    apply_bool(perch, cap, "UNION")

    # Trim horizontal tripod shelf down to Z = 6.0 mm (Y = 11.5 .. 26.0)
    shelf_cut = make_box("ShelfCut", -PERCH_W / 2 - 1.0, PERCH_W / 2 + 1.0, 11.5, 26.0, 6.0, 22.0)
    apply_bool(perch, shelf_cut, "DIFFERENCE")

    # Front vertical ribbed monitor-edge clip lip (Y = 26.0..36.0, 10 mm thick, Z = 0..24.0 mm)
    lip = make_box("MonitorLip", -PERCH_W / 2, PERCH_W / 2, 26.0, 36.0, 5.5, 24.0)
    apply_bool(perch, lip, "UNION")

    for rz in (10.0, 14.0, 18.0, 21.5):
        apply_bool(perch, make_box(f"RibF_{rz}", -26.0, 26.0, 35.6, 36.7, rz, rz + 1.1), "UNION")
        apply_bool(perch, make_box(f"RibB_{rz}", -26.0, 26.0, 25.3, 26.4, rz, rz + 1.1), "UNION")

    # Integrated 1/4"-20 tripod screw slot on the horizontal shelf (Y = 18.8, X = -5..+5, Ø6.8 mm)
    apply_bool(perch, make_box("TripodSlot", -5.0, 5.0, 15.4, 22.2, -1.0, 8.0), "DIFFERENCE")
    for sx in (-5.0, 5.0):
        apply_bool(perch, make_cyl(f"TripodEnd_{sx}", sx, 18.8, -1.0, 8.0, 3.4, segs=24), "DIFFERENCE")

    return perch


# ---------------------------------------------------------------------------
# REFERENCE 1:1 SIDEWINDER X2 PRINTER + LOGITECH C500 MOCKUPS (Context Only!)
# ---------------------------------------------------------------------------
def build_sidewinder_x2_reference():
    """Clean 1:1 scale Artillery Sidewinder X2 silhouette (300x300x400 mm build volume)."""
    parts = []
    # Main base chassis (405 x 430 x 65 mm)
    parts.append(make_box("X2_Base", -205.0, 205.0, -215.0, 215.0, 0.0, 62.0))
    # Tempered glass build plate (300 x 300 x 5 mm sitting at Z = 72..77)
    parts.append(make_box("X2_GlassBed", -150.0, 150.0, -150.0, 150.0, 72.0, 77.0))
    # Left & Right 2040 Z-upright extrusions (20 mm wide along X, 40 mm deep along Y, Z = 62..510)
    parts.append(make_box("X2_ZLeft", -205.0, -185.0, -20.0, 20.0, 62.0, 510.0))
    parts.append(make_box("X2_ZRight", 185.0, 205.0, -20.0, 20.0, 62.0, 510.0))
    # Top gantry bridge beam (410 x 40 x 24 mm)
    parts.append(make_box("X2_TopBridge", -205.0, 205.0, -20.0, 20.0, 510.0, 534.0))
    # Moving X-gantry 20x50 bar parked at Z = 135 mm
    parts.append(make_box("X2_XGantry", -195.0, 195.0, -10.0, 10.0, 130.0, 180.0))
    # Titan direct-drive extruder carriage parked slightly left of center
    parts.append(make_box("X2_Extruder", -85.0, -25.0, -48.0, 18.0, 102.0, 178.0))
    parts.append(make_cyl("X2_Nozzle", -55.0, -18.0, 82.0, 102.0, 5.0, segs=12))

    # Join into one clean lightweight reference mesh (no booleans needed — pure visual context!)
    bm = bmesh.new()
    for p in parts:
        bm.from_mesh(p.data)
        delete_obj(p)
    mesh = bpy.data.meshes.new("Ref_Sidewinder_X2_Printer")
    bm.to_mesh(mesh)
    bm.free()
    return link_obj("Ref_Sidewinder_X2_Printer", mesh)


def build_logitech_c500_reference():
    """Stylized 1:1 Logitech C500 ball webcam + folding monitor clip sitting on the Perch lip!"""
    bm = bmesh.new()
    # Monitor clip jaw wrapping over the 10 mm lip (Y = 26..36, Z = 24)
    for x0, x1, y0, y1, z0, z1 in (
        (-16.0, 16.0, 22.0, 40.0, 24.0, 28.0),  # top clip bridge
        (-16.0, 16.0, 36.0, 40.0, 14.0, 24.0),  # front lip hook
        (-16.0, 16.0, 21.0, 25.0, 10.0, 24.0),  # rear folding foot
    ):
        b = make_box("TmpC", x0, x1, y0, y1, z0, z1)
        bm.from_mesh(b.data)
        delete_obj(b)
    # Ball-shaped camera head (Ø36 mm sphere) sitting cleanly atop clip at (0, 31, 44)!
    bm_s = bmesh.new()
    bmesh.ops.create_uvsphere(bm_s, u_segments=24, v_segments=16, radius=18.0)
    bmesh.ops.transform(bm_s, matrix=Matrix.Translation((0.0, 31.0, 44.0)), verts=bm_s.verts)
    m_tmp = bpy.data.meshes.new("TmpS")
    bm_s.to_mesh(m_tmp)
    bm_s.free()
    bm.from_mesh(m_tmp)
    bpy.data.meshes.remove(m_tmp)
    # Lens bezel pointing toward -Y (aimed directly back toward the 300x300 glass bed!)
    lens = make_cyl("TmpL", 0.0, 0.0, -4.0, 12.0, 9.5, segs=24)
    bm_l = bmesh.new()
    bm_l.from_mesh(lens.data)
    bmesh.ops.transform(bm_l, matrix=Matrix.Translation((0.0, 17.0, 44.0)) @ Matrix.Rotation(math.radians(-90.0), 4, "X"), verts=bm_l.verts)
    bm_l.to_mesh(lens.data)
    bm_l.free()
    bm.from_mesh(lens.data)
    delete_obj(lens)

    mesh = bpy.data.meshes.new("Ref_Logitech_C500")
    bm.to_mesh(mesh)
    bm.free()
    return link_obj("Ref_Logitech_C500", mesh)


def clean_and_audit(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    zmin = min(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.z -= zmin
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    bm.to_mesh(obj.data)
    bm.free()
    for p in obj.data.polygons:
        p.use_smooth = False
    return {"faces": len(obj.data.polygons), "nm": nm, "dx": max(xs) - min(xs), "dy": max(ys) - min(ys), "dz": max(zs)}


def export_stl(obj, path):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True)


def setup_cycles_and_render(bracket, arm, perch, printer, cam_mock, arm_tip_p1):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 40
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 960
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.08, 0.10, 0.14, 1.0)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.78

    def mat(name, rgba, met=0.15, rough=0.38, alpha=1.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = rgba
        b.inputs["Metallic"].default_value = met
        b.inputs["Roughness"].default_value = rough
        b.inputs["Alpha"].default_value = alpha
        return m

    m_dark = mat("X2_Frame", (0.14, 0.16, 0.20, 1.0), 0.55, 0.36)
    m_arm = mat("Arm_DarkGrey", (0.28, 0.32, 0.38, 1.0), 0.12, 0.40)
    m_blue = mat("Accent_Blue", (0.18, 0.52, 0.92, 1.0), 0.12, 0.34)
    m_cam = mat("Logitech_Black", (0.07, 0.08, 0.10, 1.0), 0.25, 0.25)

    printer.data.materials.append(m_dark)
    bracket.data.materials.append(m_blue)
    arm.data.materials.append(m_arm)
    perch.data.materials.append(m_blue)
    cam_mock.data.materials.append(m_cam)

    # Mount the 3-piece assembly onto the FRONT (-Y) of the right 2040 Z-upright (X=+195, Y=-20, Z=215)!
    # Our bracket's local +Y projects forward, so rotate 180 deg around Z to project toward printer front (-Y)!
    # Wait: if we rotate 180 deg around Z, arm sweeps toward -Y (front!) and +X (outward) -> instead mirror or mount on LEFT Z-upright
    # OR rotate so arm sweeps inward toward bed center (X=0, Y=0)!
    # On LEFT Z-upright (X = -195, Y = -20): rotating 180 deg around Z maps local +Y -> -Y (front) AND local -X -> +X (INWARD toward bed center!!)!
    mount_mat = Matrix.Translation((-195.0, -20.0, 210.0)) @ Matrix.Rotation(math.radians(180.0), 4, "Z")

    mat_arm_local = Matrix.Translation((0.0, 6.25, 5.0))
    mat_perch_local = Matrix.Translation((arm_tip_p1.x, 6.25 + arm_tip_p1.y, 5.0)) @ Matrix.Rotation(math.radians(PERCH_YAW_DEG), 4, "Z")

    bracket.matrix_world = mount_mat
    arm.matrix_world = mount_mat @ mat_arm_local
    perch.matrix_world = mount_mat @ mat_perch_local
    cam_mock.matrix_world = mount_mat @ mat_perch_local

    for name, loc, rot, e, sz in (
        ("Key", (320, -450, 480), (45, 0, 32), 1800000, 220),
        ("Fill", (-420, -280, 320), (55, 0, -48), 950000, 240),
        ("Rim", (0, 420, 420), (-45, 0, 0), 950000, 220),
    ):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = e
        ld.size = sz
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot)

    cd = bpy.data.cameras.new("Cam")
    cd.lens = 42.0
    cam = bpy.data.objects.new("Cam", cd)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    # Save FULL composed Blender file!
    blend_path = os.path.join(BLEND_DIR, "x2_universal_webcam_arm.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Saved Blender scene: {blend_path}")

    # Render 1: Full Sidewinder X2 Printer + Mounted Webcam Arm!
    cam.location = Vector((-440.0, -560.0, 390.0))
    cam.rotation_euler = (Vector((-15.0, -10.0, 175.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    out1 = os.path.join(RENDER_DIR, "render_x2_printer_with_arm.png")
    scene.render.filepath = out1
    bpy.ops.render.render(write_still=True)
    print(f"Rendered: {out1}")

    # Render 2: Close-up of the 3-Piece Composed Webcam Arm + C500!
    cam.location = Vector((-390.0, -340.0, 335.0))
    cam.rotation_euler = (Vector((-155.0, -115.0, 235.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    out2 = os.path.join(RENDER_DIR, "render_x2_webcam_arm.png")
    scene.render.filepath = out2
    bpy.ops.render.render(write_still=True)
    print(f"Rendered: {out2}")


def main():
    clear_scene()
    bracket = build_z_bracket()
    arm, p1 = build_swept_arm()
    perch = build_universal_perch()

    print("\n" + "=" * 76)
    print("SIDEWINDER X2 UNIVERSAL WEBCAM ARM — MANIFOLD + BVH DOVETAIL AUDIT")
    print("=" * 76)
    failures = []
    for obj in (bracket, arm, perch):
        info = clean_and_audit(obj)
        export_stl(obj, os.path.join(STL_DIR, f"{obj.name}.stl"))
        print(f"[{obj.name:26s}] tris={info['faces']:4d} nm={info['nm']} | {info['dx']:.1f}x{info['dy']:.1f}x{info['dz']:.1f} mm")
        if info["nm"] > 0:
            failures.append(f"{obj.name}: nm={info['nm']}")

    # BVH fit check on BOTH dovetail joints!
    m_arm = Matrix.Translation((0.0, 6.25, 5.0))
    m_perch = Matrix.Translation((p1.x, 6.25 + p1.y, 5.0)) @ Matrix.Rotation(math.radians(PERCH_YAW_DEG), 4, "Z")
    hits_ba = bvh_overlap(bracket, Matrix.Identity(4), arm, m_arm)
    hits_ap = bvh_overlap(arm, m_arm, perch, m_perch)
    print(f"[BVH Dovetail Fit] Bracket<->Arm hits={hits_ba} | Arm<->Perch hits={hits_ap}")
    if hits_ba > 0 or hits_ap > 0:
        failures.append(f"BVH overlap: ba={hits_ba}, ap={hits_ap}")
    if failures:
        raise SystemExit(1)

    printer = build_sidewinder_x2_reference()
    cam_mock = build_logitech_c500_reference()
    export_stl(printer, os.path.join(STL_DIR, "Ref_Sidewinder_X2_Printer.stl"))
    export_stl(cam_mock, os.path.join(STL_DIR, "Ref_Logitech_C500.stl"))

    setup_cycles_and_render(bracket, arm, perch, printer, cam_mock, p1)
    print("ALL AUDITS & RENDERS PASSED!")


if __name__ == "__main__":
    main()
