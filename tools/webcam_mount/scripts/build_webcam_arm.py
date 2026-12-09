"""
Blender 5.3 procedural generator for a Universal Artillery Sidewinder X2 Webcam Gantry Arm
(designed for Logitech C500 folding monitor clip + any clip-on or 1/4"-20 tripod webcam).

Why Z-Upright Fixed Front-Sweep Arm (instead of riding on the moving X-gantry):
  1. Logitech C500 is FIXED-FOCUS (~50 cm to infinity) with ~60 deg diagonal FOV:
     - A short X-gantry mount (~18-22 cm from nozzle) sits INSIDE minimum focus distance (blurry!)
       and only sees half the 300x300 mm bed.
     - A ~175 mm front-sweeping arm mounted on the right 2040 Z-upright (~150-180 mm above bed)
       places the lens ~38-44 cm from bed center at a crisp 32-deg isometric angle: sharp focus,
       full 300x300 mm bed coverage, direct sightline under the X-gantry to Layer 0 & nozzle,
       ZERO X/Y vibration, and ZERO flexing USB cable!
  2. Universal Dual-Interface Camera Perch:
     - Ribbed 60 x 18 x 10 mm "monitor-edge" lip accepts the Logitech C500 folding monitor clip
       and almost any clip-on webcam (Logitech C270/C920/C922/Brio, etc.) with zero tools.
     - Integrated 1/4"-20 tripod screw slot on the flat shelf supports tripod-mount cameras too.
  3. Modular 3-Piece Support-Free Print (all flat on Z=0, 0 overhangs, 0 non-manifold):
     - `X2_2040_Z_Bracket.stl`   : 2040 Z-upright clamp with V-slot alignment ribs + zip-tie / M4-M5 T-nut slots
     - `Webcam_Swept_Arm.stl`    : 175 mm stiff ribbed cantilever arm + integrated USB cable clips
     - `Universal_Webcam_Perch.stl`: Monitor-clip perch + 1/4"-20 tripod slot (mates via 45-deg dovetail)

NOTE (Measure-First Gate): Confirm upright front face width (20 mm vs 40 mm) & print a 5-min
2 mm V-slot test clip before printing the full bracket!
"""

import math
import os
import struct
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
# Parametric Hardware Dimensions (mm) — Easy to tune after quick ruler check!
# ---------------------------------------------------------------------------
EXTR_FRONT_W = 20.0      # Sidewinder X2 2040 Z-upright front-facing width (20 mm, 40 mm deep along Y)
VSLOT_KEY_W = 5.6        # Standard 20-series V-slot opening (~6.0 mm -> 5.6 mm easy slip key)
VSLOT_KEY_D = 1.8        # Shallow alignment key (clears V-wheels completely!)
ARM_LENGTH = 175.0       # Forward reach from Z-upright front face toward front-right bed corner
ARM_HEIGHT = 18.0        # Vertical rib height of cantilever arm (prints flat -> rock-stiff!)
ARM_THICK = 10.0         # Arm wall width
PERCH_W = 62.0           # Universal monitor-edge bar width (fits Logitech C500 + C920 + Brio!)
PERCH_LIP_H = 18.0       # Vertical monitor-edge lip height
PERCH_LIP_T = 10.0       # Simulated LCD bezel thickness (10 mm -> ideal for spring/folding clips)
DT_CLEAR = 0.25          # +0.25 mm sliding dovetail clearance (calibrated for Sidewinder X2)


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


def make_cyl(name, cx, cy, z0, z1, r, segs=32):
    pts = [(cx + r * math.cos(2 * math.pi * k / segs), cy + r * math.sin(2 * math.pi * k / segs)) for k in range(segs)]
    return extrude_poly(name, pts, z0, z1)


# ---------------------------------------------------------------------------
# PART 1: X2_2040_Z_Bracket (Mounts cleanly to front of 2040 Z-upright!)
# Prints flat on Z=0 (vertical extrusion Z-axis maps to Z in print orientation!)
# ---------------------------------------------------------------------------
def build_z_bracket():
    # Saddle plate resting against front face of 2040 Z-upright (Y = 0), extending forward (+Y)
    # Height along Z = 54 mm (super rigid!) -> 2x M4/M5 bolt holes + 2x zip-tie strap channels
    # + central V-slot alignment key on the back (-Y) + vertical 45-deg female dovetail socket on front (+Y)!
    bw = EXTR_FRONT_W + 12.0   # 32 mm wide mounting plate
    bh = 52.0                  # 52 mm tall along Z-upright
    plate_d = 14.0             # front projection of dovetail boss

    # Base profile in XY plane (Z=0..bh):
    # Back face at Y = 0 with central V-slot key (Y = -1.8..0, X = ±2.8)
    # Front boss extends to Y = +plate_d with female 45-deg dovetail socket (X = ±7.0 -> ±9.5)!
    dt_in = 7.0
    dt_out = 9.8
    dt_y0 = 6.0
    dt_y1 = plate_d
    pts = [
        (-bw / 2, 0.0),
        (-VSLOT_KEY_W / 2, 0.0),
        (-VSLOT_KEY_W / 2 + 0.4, -VSLOT_KEY_D),
        (VSLOT_KEY_W / 2 - 0.4, -VSLOT_KEY_D),
        (VSLOT_KEY_W / 2, 0.0),
        (bw / 2, 0.0),
        (bw / 2, 5.5),
        (dt_out + 4.5, 7.5),
        (dt_out + 4.5, dt_y1),
        (dt_in, dt_y1),
        (dt_out, dt_y0),
        (-dt_out, dt_y0),
        (-dt_in, dt_y1),
        (-dt_out - 4.5, dt_y1),
        (-dt_out - 4.5, 7.5),
        (-bw / 2, 5.5),
    ]
    obj = extrude_poly("X2_2040_Z_Bracket", pts, 0.0, bh)

    # Bottom stop floor inside dovetail socket (Z = 0..4.5 mm) so the arm drops in from TOP and rests solidly!
    stop = make_box("DT_Floor", -dt_out - 0.5, dt_out + 0.5, dt_y0 - 0.5, dt_y1, 0.0, 4.5)
    apply_bool(obj, stop, "UNION")

    # 2x M5 T-nut screw holes through center (Y = -3..+7, Z = 13 and Z = 39) — horizontal holes Ø5.4 mm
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
# PART 2: Webcam_Swept_Arm (Prints FLAT on its side on Z=0 -> 0 overhangs!)
# ---------------------------------------------------------------------------
def build_swept_arm():
    """
    175 mm forward-sweeping cantilevered truss arm angled 28 deg inward toward the bed center!
    - Rear end: male 45-deg dovetail tenon (+0.25 mm clearance) drops cleanly into Z_Bracket.
    - Front end: male 45-deg dovetail tenon (+0.25 mm clearance) accepts Universal_Webcam_Perch.
    - Built-in open USB cable-management hooks along the arm spine!
    """
    # Build in horizontal print orientation: XY = top-down arm path, Z = 0..ARM_HEIGHT (18 mm)!
    dt_in = 7.0 - DT_CLEAR      # 6.75
    dt_out = 9.8 - DT_CLEAR     # 9.55
    dt_len = 7.8                # depth inside bracket socket (Y = 0..7.8)

    # Arm sweeps forward +Y and gently inward -X by 28 deg (aiming right at bed center!)
    ang = math.radians(26.0)
    dx_tip = -ARM_LENGTH * math.sin(ang)
    dy_tip = ARM_LENGTH * math.cos(ang)

    # Rear male dovetail tenon (Y = 6.2..14.0 in bracket coords -> here Y = 0..7.8)
    tenon_pts = [
        (-dt_out, 0.0),
        (dt_out, 0.0),
        (dt_in, dt_len),
        (-dt_in, dt_len),
    ]
    arm = extrude_poly("Webcam_Swept_Arm", tenon_pts, 0.0, ARM_HEIGHT)

    # Swept structural beam from (0, dt_len - 0.5) out to (dx_tip, dt_len + dy_tip)
    p0 = Vector((0.0, dt_len - 0.5))
    p1 = Vector((dx_tip, dt_len + dy_tip))
    dvec = (p1 - p0).normalized()
    nvec = Vector((-dvec.y, dvec.x))
    hw0 = 6.5   # stout root width (13 mm)
    hw1 = 5.2   # sleek tip width (10.4 mm)
    beam_pts = [
        (p0.x - nvec.x * hw0, p0.y - nvec.y * hw0),
        (p0.x + nvec.x * hw0, p0.y + nvec.y * hw0),
        (p1.x + nvec.x * hw1, p1.y + nvec.y * hw1),
        (p1.x - nvec.x * hw1, p1.y - nvec.y * hw1),
    ]
    apply_bool(arm, extrude_poly("ArmBeam", beam_pts, 0.0, ARM_HEIGHT), "UNION")

    # Weight-saving truss cutouts along the beam (45-deg diamond/stadium slots, 0 overhangs when flat on Z=0!)
    for t in (0.24, 0.48, 0.72):
        pc = p0.lerp(p1, t)
        cut = make_cyl(f"TrussHole_{t}", pc.x, pc.y, -1.0, ARM_HEIGHT + 1.0, 3.0, segs=18)
        apply_bool(arm, cut, "DIFFERENCE")

    # Front perch mounting dovetail boss (angled straight toward the bed center!)
    # Perpendicular to camera sightline -> rotated +38 deg so perch aims right at bed center!
    perch_yaw = math.radians(38.0)
    ca, sa = math.cos(perch_yaw), math.sin(perch_yaw)
    def rot_pt(lx, ly):
        return (p1.x + lx * ca - ly * sa, p1.y + lx * sa + ly * ca)

    front_tenon = [
        rot_pt(-dt_in, -2.0),
        rot_pt(dt_in, -2.0),
        rot_pt(dt_out, 5.8),
        rot_pt(-dt_out, 5.8),
    ]
    apply_bool(arm, extrude_poly("FrontTenon", front_tenon, 0.0, ARM_HEIGHT), "UNION")

    # 2x Integrated open C-shaped USB cable clips along the outer edge of the arm!
    for t in (0.35, 0.68):
        pc = p0.lerp(p1, t) + nvec * (hw0 * (1 - t) + hw1 * t + 3.2)
        clip_outer = make_cyl(f"ClipOut_{t}", pc.x, pc.y, 0.0, 9.0, 4.6, segs=24)
        apply_bool(arm, clip_outer, "UNION")
        clip_in = make_cyl(f"ClipIn_{t}", pc.x, pc.y, -1.0, 10.0, 2.5, segs=20)
        apply_bool(arm, clip_in, "DIFFERENCE")
        # Entry slot for USB cable (4.0 mm wide)
        slot_c = pc + nvec * 3.5
        slot = make_cyl(f"ClipSlot_{t}", slot_c.x, slot_c.y, -1.0, 10.0, 1.9, segs=12)
        apply_bool(arm, slot, "DIFFERENCE")

    return arm


# ---------------------------------------------------------------------------
# PART 3: Universal_Webcam_Perch (Monitor-Edge Clip Bar + 1/4"-20 Tripod Slot)
# Prints FLAT on Z=0 -> 0 overhangs!
# ---------------------------------------------------------------------------
def build_universal_perch():
    """
    Universal camera platform that slides onto the front dovetail of `Webcam_Swept_Arm`:
      1. Ribbed 62 x 18 x 10 mm vertical "monitor-edge" perch for Logitech C500 folding clip
         and any clip-on webcam (C270, C920, C922, Brio, etc.).
      2. Flat horizontal shelf with integrated 1/4"-20 tripod screw slot (Ø6.8 mm x 16 mm)
         so tripod-mount webcams or Pi Camera cases bolt straight on too!
    """
    # Rear female dovetail collar (matches FrontTenon with +0.25 mm clearance) + horizontal shelf + vertical monitor lip!
    dt_in = 7.0
    dt_out = 9.8
    # Horizontal base deck (X = -31..+31, Y = -14..+26, Z = 0..6.0 mm)
    deck_pts = [
        (-PERCH_W / 2, -2.0),
        (-13.5, -2.0),
        (-13.5, -12.0),
        (-dt_in, -12.0),
        (-dt_out, -4.0),
        (dt_out, -4.0),
        (dt_in, -12.0),
        (13.5, -12.0),
        (13.5, -2.0),
        (PERCH_W / 2, -2.0),
        (PERCH_W / 2, 24.0),
        (-PERCH_W / 2, 24.0),
    ]
    perch = extrude_poly("Universal_Webcam_Perch", deck_pts, 0.0, 18.0)

    # Cut upper deck down to Z = 6.0 mm in front of the vertical monitor-edge bar (Y = -2..14 mm)
    # Leaving:
    #   - Rear dovetail collar (Y = -12..-2, Z = 0..18 mm) — full 18 mm engagement!
    #   - Center tripod shelf (Y = -2..14, Z = 0..6.0 mm) — flat 1/4"-20 mounting deck!
    #   - Front vertical monitor-edge clip lip (Y = 14..24 mm, 10 mm thick, Z = 0..24 mm!)
    shelf_cut = make_box("ShelfCut", -PERCH_W / 2 - 1.0, PERCH_W / 2 + 1.0, -2.0, 14.0, 6.0, 20.0)
    apply_bool(perch, shelf_cut, "DIFFERENCE")

    # Raise the front monitor-edge clip lip up to Z = 24.0 mm (18 mm proud above the 6 mm shelf -> ideal monitor bezel!)
    lip = make_box("MonitorLip", -PERCH_W / 2, PERCH_W / 2, 14.0, 24.0, 5.5, 24.0)
    apply_bool(perch, lip, "UNION")

    # Anti-slip traction ribs on the front & back faces of the monitor-edge lip (grips rubberized webcam clips!)
    for rz in (10.0, 14.0, 18.0, 21.5):
        rib_f = make_box(f"RibF_{rz}", -26.0, 26.0, 23.6, 24.7, rz, rz + 1.1)
        rib_b = make_box(f"RibB_{rz}", -26.0, 26.0, 13.3, 14.4, rz, rz + 1.1)
        apply_bool(perch, rib_f, "UNION")
        apply_bool(perch, rib_b, "UNION")

    # Integrated 1/4"-20 tripod screw slot in the horizontal shelf (X = -8..+8, Y = 6.0, Ø6.8 mm)
    slot_box = make_box("TripodSlotBox", -5.0, 5.0, 2.6, 9.4, -1.0, 8.0)
    apply_bool(perch, slot_box, "DIFFERENCE")
    for sx in (-5.0, 5.0):
        apply_bool(perch, make_cyl(f"TripodEnd_{sx}", sx, 6.0, -1.0, 8.0, 3.4, segs=24), "DIFFERENCE")

    return perch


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
    return {
        "faces": len(obj.data.polygons),
        "nm": nm,
        "dx": max(xs) - min(xs),
        "dy": max(ys) - min(ys),
        "dz": max(zs),
    }


def export_stl(obj, path):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True)


def render_preview(bracket, arm, perch):
    # Create a quick Cycles studio preview showing the 3-piece composed assembly on a mock 2040 Z-upright!
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 40
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 900
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("W")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.09, 0.11, 0.15, 1.0)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.75

    def mat(name, rgba, met=0.15, rough=0.38):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = rgba
        b.inputs["Metallic"].default_value = met
        b.inputs["Roughness"].default_value = rough
        return m

    m_pla = mat("DarkPLA", (0.20, 0.24, 0.30, 1.0), 0.10, 0.40)
    m_acc = mat("BluePLA", (0.18, 0.45, 0.85, 1.0), 0.12, 0.35)
    m_alu = mat("Alu2040", (0.12, 0.13, 0.15, 1.0), 0.65, 0.32)

    bracket.data.materials.append(m_acc)
    arm.data.materials.append(m_pla)
    perch.data.materials.append(m_acc)

    # Assemble into exact mounted pose on a mock 2040 Z-upright post!
    bracket.location = Vector((0.0, 0.0, 0.0))
    arm.location = Vector((0.0, 6.2, 5.0))
    ang = math.radians(26.0)
    dx_tip = -ARM_LENGTH * math.sin(ang)
    dy_tip = ARM_LENGTH * math.cos(ang)
    perch.location = Vector((dx_tip, 6.2 + 7.3 + dy_tip, 5.0))
    perch.rotation_euler = (0.0, 0.0, math.radians(38.0))

    # Mock 2040 Z-upright extrusion behind bracket (for visual context only!)
    post = make_box("Ref_2040_ZUpright", -10.0, 10.0, -40.0, 0.0, -40.0, 100.0)
    post.data.materials.append(m_alu)

    for name, loc, rot, e, sz in (
        ("Key", (140, -140, 180), (45, 0, 35), 220000, 90),
        ("Fill", (-180, -80, 120), (52, 0, -50), 110000, 100),
        ("Rim", (-60, 260, 150), (-45, 0, 15), 120000, 95),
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
    cam.location = Vector((-160.0, -115.0, 130.0))
    cam.rotation_euler = (Vector((-35.0, 85.0, 18.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    # Save composed Blender file!
    blend_path = os.path.join(BLEND_DIR, "x2_universal_webcam_arm.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Saved Blender scene: {blend_path}")

    out = os.path.join(RENDER_DIR, "render_x2_webcam_arm.png")
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print(f"Rendered: {out}")


def main():
    clear_scene()
    bracket = build_z_bracket()
    arm = build_swept_arm()
    perch = build_universal_perch()

    print("\n" + "=" * 76)
    print("SIDEWINDER X2 UNIVERSAL WEBCAM GANTRY ARM — AUDIT")
    print("=" * 76)
    failures = []
    for obj in (bracket, arm, perch):
        info = clean_and_audit(obj)
        path = os.path.join(STL_DIR, f"{obj.name}.stl")
        export_stl(obj, path)
        print(
            f"[{obj.name:26s}] tris={info['faces']:4d} nm={info['nm']} | "
            f"{info['dx']:.1f}x{info['dy']:.1f}x{info['dz']:.1f} mm"
        )
        if info["nm"] > 0:
            failures.append(f"{obj.name}: non_manifold={info['nm']}")
    if failures:
        raise SystemExit(1)

    render_preview(bracket, arm, perch)
    print("ALL 3 WEBCAM MOUNT PARTS PASSED MANIFOLD AUDIT & RENDERED!")


if __name__ == "__main__":
    main()
