"""
Blender 5.3 Procedural Generator for the Floating Astronaut Lamp Knob.

Designed for standard 6.0 mm (1/4" nominal) T18 knurled split-shaft rotary lamp
switches, engineered for single-extruder FDM (Artillery Sidewinder X2, 0.4 mm
nozzle, 100% support-free, zero glue).

Exports:
  - astronaut_knob_standard.stl  (6.05 mm nominal T18 splined bore - recommended)
  - astronaut_knob_snug.stl      (5.90 mm nominal T18 splined bore)
  - astronaut_knob_loose.stl     (6.20 mm nominal T18 splined bore)
  - shaft_fit_test_gauge.stl     (5-min 3-hole test bar labeled S / M / L)
  - blender/astronaut_knob.blend (editable Blender 5.3 master scene)
"""

import json
import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix

WORKSPACE = "/Users/alanblount/Workspaces/3dprint/astronaut_lamp_knob"
STL_DIR = os.path.join(WORKSPACE, "stl")
BLEND_DIR = os.path.join(WORKSPACE, "blender")
RENDER_DIR = os.path.join(WORKSPACE, "renders")
for _d in (STL_DIR, BLEND_DIR, RENDER_DIR):
    os.makedirs(_d, exist_ok=True)

_BOLD_FONT_PATH = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

# ---------------------------------------------------------------------------
# Socket & Clearance Constants (mm)
# ---------------------------------------------------------------------------
ASTRO_SCALE_XY = 0.72        # Scales astronaut height to ~49.0 mm (1.93", <= 2")
ASTRO_SCALE_Z = 0.85         # Preserves plump 3D relief & >= 4 mm bore roof
SOCKET_DEPTH = 9.5           # Straight splined engagement depth
SOCKET_CONE_H = 2.4          # 45-deg self-supporting conical roof above bore
SOCKET_CHAMFER_H = 0.65      # Elephant-foot / lead-in chamfer height at Z=0
SOCKET_CHAMFER_R = 0.55      # Radial flare at Z=0
NUM_SPLINES = 9              # 9 crisp ribs (every 2nd T18 groove — prints sharp on 0.4 mm nozzle)

BORE_VARIANTS = {
    "snug":     {"valley_d": 5.95, "tip_d": 5.30, "label": "S"},
    "standard": {"valley_d": 6.02, "tip_d": 5.40, "label": "M"},
    "loose":    {"valley_d": 6.10, "tip_d": 5.48, "label": "L"},
}


# ---------------------------------------------------------------------------
# Blender 5.3 Scene & Boolean Helpers
# ---------------------------------------------------------------------------
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def link_obj(name, mesh, collection=None):
    obj = bpy.data.objects.new(name, mesh)
    if collection is None:
        bpy.context.scene.collection.objects.link(obj)
    else:
        collection.objects.link(obj)
    return obj


def delete_obj(obj):
    if obj is None:
        return
    mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    if mesh and mesh.users == 0:
        bpy.data.meshes.remove(mesh)


def apply_bool(target_obj, cutter_obj, operation="UNION", solver="MANIFOLD"):
    mod = target_obj.modifiers.new(name=f"B_{operation}", type="BOOLEAN")
    mod.operation = operation
    mod.solver = solver
    mod.object = cutter_obj
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


def apply_bool_collection(target_obj, col, operation="UNION", solver="MANIFOLD"):
    if len(col.objects) == 0:
        return
    mod = target_obj.modifiers.new(name=f"BC_{operation}", type="BOOLEAN")
    mod.operand_type = "COLLECTION"
    mod.operation = operation
    mod.solver = solver
    mod.collection = col
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


def delete_collection_and_objects(col):
    for obj in list(col.objects):
        mesh = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if mesh and mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    bpy.data.collections.remove(col)


def audit_mesh(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    non_manifold = sum(1 for e in bm.edges if not e.is_manifold)
    loose_verts = sum(1 for v in bm.verts if len(v.link_edges) == 0)
    n_faces = len(bm.faces)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    dims = (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
    bm.free()
    return {
        "name": obj.name,
        "faces": n_faces,
        "non_manifold": non_manifold,
        "loose_verts": loose_verts,
        "dims": dims,
        "z_range": (min(zs), max(zs)),
    }


def export_stl(obj, filename):
    """Export STL preserving exact (0, 0) shaft alignment and Z=0 grounding."""
    stats = audit_mesh(obj)
    copy_mesh = obj.data.copy()
    zmin = min(v.co.z for v in copy_mesh.vertices)
    if abs(zmin) > 1e-4:
        for v in copy_mesh.vertices:
            v.co.z -= zmin
        copy_mesh.update()

    tmp_obj = link_obj("ExportTmp", copy_mesh)
    bpy.ops.object.select_all(action="DESELECT")
    tmp_obj.select_set(True)
    bpy.context.view_layer.objects.active = tmp_obj
    filepath = os.path.join(STL_DIR, filename)
    bpy.ops.wm.stl_export(filepath=filepath, export_selected_objects=True)

    dx, dy, dz = stats["dims"]
    delete_obj(tmp_obj)
    status = "OK" if stats["non_manifold"] == 0 else f"WARN({stats['non_manifold']} nm)"
    print(f"  [{status}] {filename:32s} | {dx:5.1f} x {dy:5.1f} x {dz:4.1f} mm | {stats['faces']:6d} faces | z=[{stats['z_range'][0]:.2f}, {stats['z_range'][1]:.2f}]")
    return stats


# ---------------------------------------------------------------------------
# Support-Free 3D Sculpting Primitives (Flat-Backed at Z=0, <=45 deg Underside)
# ---------------------------------------------------------------------------
def _flat_backed_section(r_side, r_up, z_center, segs=32, overhang_slope=0.82):
    """
    Generate a 2D cross-section (u, z) for a support-free limb/body element:
    - Upper half (z >= z_center): smooth ellipse with radii (r_side, r_up).
    - Lower half (z < z_center): tapers inward at <= ~40 deg from vertical
      down to Z = 0, guaranteeing zero supports and strong bed adhesion.
    """
    pts = []
    # Top half: angle from 0 (+u) to pi (-u)
    n_top = segs // 2
    for i in range(n_top + 1):
        ang = math.pi * i / n_top
        u = r_side * math.cos(ang)
        z = z_center + r_up * math.sin(ang)
        pts.append((u, z))

    # Left lower taper from (-r_side, z_center) down to (-u_bot, 0.0)
    u_bot = max(min(r_side * 0.45, r_side), r_side - z_center * overhang_slope)
    u_bot = max(u_bot, min(1.4, r_side * 0.85))
    n_side = 4
    for i in range(1, n_side + 1):
        t = i / n_side
        u = -r_side + (r_side - u_bot) * (t ** 1.15)
        z = z_center * (1.0 - t)
        pts.append((u, max(0.0, z)))

    # Bottom flat on Z=0 from (-u_bot, 0) to (+u_bot, 0)
    pts.append((0.0, 0.0))

    # Right lower taper from (+u_bot, 0.0) up to (+r_side, z_center)
    for i in range(n_side, 0, -1):
        t = i / n_side
        u = r_side - (r_side - u_bot) * (t ** 1.15)
        z = z_center * (1.0 - t)
        pts.append((u, max(0.0, z)))

    return pts


def make_support_free_tube(name, samples, segs=32, cap_end0=True, cap_end1=True):
    """
    Sweep a support-free flat-backed 3D rounded cross-section along a 2D/3D spine.
    `samples`: list of dicts:
      {'x': float, 'y': float, 'z_c': float, 'r_side': float, 'r_up': float}
    Every cross-section touches Z=0 flatly with <=42 deg underside slope.
    """
    bm = bmesh.new()
    rings = []
    n = len(samples)

    for idx, s in enumerate(samples):
        p = Vector((s["x"], s["y"], 0.0))
        if idx == 0:
            t_vec = Vector((samples[1]["x"] - s["x"], samples[1]["y"] - s["y"], 0.0))
        elif idx == n - 1:
            t_vec = Vector((s["x"] - samples[idx - 1]["x"], s["y"] - samples[idx - 1]["y"], 0.0))
        else:
            t_vec = Vector((samples[idx + 1]["x"] - samples[idx - 1]["x"],
                            samples[idx + 1]["y"] - samples[idx - 1]["y"], 0.0))
        if t_vec.length < 1e-6:
            t_vec = Vector((0.0, 1.0, 0.0))
        else:
            t_vec.normalize()
        n_vec = Vector((-t_vec.y, t_vec.x, 0.0))

        sec = _flat_backed_section(s["r_side"], s["r_up"], s["z_c"], segs=segs)
        ring = []
        for u, z in sec:
            co = Vector((p.x + n_vec.x * u, p.y + n_vec.y * u, z))
            ring.append(bm.verts.new(co))
        rings.append((ring, p, t_vec, n_vec, s))

    m = len(rings[0][0])
    for i in range(n - 1):
        r0 = rings[i][0]
        r1 = rings[i + 1][0]
        for k in range(m):
            j = (k + 1) % m
            bm.faces.new([r0[k], r0[j], r1[j], r1[k]])

    def add_cap(ring_tuple, direction_sign):
        ring, p, t_vec, n_vec, s = ring_tuple
        ext = s["r_side"] * 0.55 * direction_sign
        r_mid = []
        for v in ring:
            apex_z = s["z_c"] * 0.55
            mid_xy = Vector((p.x + t_vec.x * ext * 0.55, p.y + t_vec.y * ext * 0.55))
            vx = v.co.x * 0.55 + mid_xy.x * 0.45
            vy = v.co.y * 0.55 + mid_xy.y * 0.45
            vz = max(0.0, v.co.z * 0.72 + apex_z * 0.28) if v.co.z > 0.05 else 0.0
            r_mid.append(bm.verts.new(Vector((vx, vy, vz))))
        apex = bm.verts.new(Vector((p.x + t_vec.x * ext, p.y + t_vec.y * ext, max(0.0, s["z_c"] * 0.45))))

        for k in range(m):
            j = (k + 1) % m
            if direction_sign > 0:
                bm.faces.new([ring[k], ring[j], r_mid[j], r_mid[k]])
                bm.faces.new([r_mid[k], r_mid[j], apex])
            else:
                bm.faces.new([ring[j], ring[k], r_mid[k], r_mid[j]])
                bm.faces.new([r_mid[j], r_mid[k], apex])

    if cap_end0:
        add_cap(rings[0], -1.0)
    else:
        c0 = sum((v.co for v in rings[0][0]), Vector()) / m
        v0 = bm.verts.new(c0)
        for k in range(m):
            j = (k + 1) % m
            bm.faces.new([v0, rings[0][0][j], rings[0][0][k]])

    if cap_end1:
        add_cap(rings[-1], +1.0)
    else:
        c1 = sum((v.co for v in rings[-1][0]), Vector()) / m
        v1 = bm.verts.new(c1)
        for k in range(m):
            j = (k + 1) % m
            bm.faces.new([v1, rings[-1][0][k], rings[-1][0][j]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def make_support_free_dome(name, cx, cy, rx, ry, z_center, r_up, rot_z=0.0, segs=48, rings_top=14, slope=0.80):
    """
    Create a plump, support-free 3D ellipsoid/dome resting flat at Z=0:
    - Above z_center: smooth half-ellipsoid (rx, ry, r_up).
    - Below z_center: tapers inward at <= 40 deg to a flat base at Z=0.
    """
    bm = bmesh.new()
    ca, sa = math.cos(rot_z), math.sin(rot_z)

    def to_world(lx, ly, lz):
        wx = cx + lx * ca - ly * sa
        wy = cy + lx * sa + ly * ca
        return Vector((wx, wy, lz))

    vert_rings = []
    scale_bot_x = max(0.45, (rx - z_center * slope) / max(rx, 1e-4))
    scale_bot_y = max(0.45, (ry - z_center * slope) / max(ry, 1e-4))
    lower_steps = 5
    for i in range(lower_steps):
        t = i / lower_steps
        z = z_center * t
        sx = scale_bot_x + (1.0 - scale_bot_x) * (t ** 0.85)
        sy = scale_bot_y + (1.0 - scale_bot_y) * (t ** 0.85)
        ring = []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs
            ring.append(bm.verts.new(to_world(rx * sx * math.cos(ang), ry * sy * math.sin(ang), z)))
        vert_rings.append(ring)

    for i in range(rings_top):
        phi = (0.5 * math.pi) * (i / rings_top)
        cphi = math.cos(phi)
        sphi = math.sin(phi)
        z = z_center + r_up * sphi
        ring = []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs
            ring.append(bm.verts.new(to_world(rx * cphi * math.cos(ang), ry * cphi * math.sin(ang), z)))
        vert_rings.append(ring)

    for r_i in range(len(vert_rings) - 1):
        r0, r1 = vert_rings[r_i], vert_rings[r_i + 1]
        for k in range(segs):
            j = (k + 1) % segs
            bm.faces.new([r0[k], r0[j], r1[j], r1[k]])

    v_bot = bm.verts.new(to_world(0.0, 0.0, 0.0))
    for k in range(segs):
        j = (k + 1) % segs
        bm.faces.new([v_bot, vert_rings[0][j], vert_rings[0][k]])

    v_top = bm.verts.new(to_world(0.0, 0.0, z_center + r_up))
    for k in range(segs):
        j = (k + 1) % segs
        bm.faces.new([v_top, vert_rings[-1][k], vert_rings[-1][j]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def make_rounded_box(name, cx, cy, sx, sy, z0, z1, bevel=1.4, rot_z=0.0, taper_top=0.0):
    """Create a chamfered/rounded rectangular solid (great for PLSS backpack & chest DCM)."""
    bm = bmesh.new()
    hx, hy = 0.5 * sx, 0.5 * sy
    b = min(bevel, hx * 0.45, hy * 0.45)

    arc_steps = 5
    pts_2d = []
    corners = [
        (hx - b, hy - b, 0.0, 0.5 * math.pi),
        (-hx + b, hy - b, 0.5 * math.pi, math.pi),
        (-hx + b, -hy + b, math.pi, 1.5 * math.pi),
        (hx - b, -hy + b, 1.5 * math.pi, 2.0 * math.pi),
    ]
    for ox, oy, a0, a1 in corners:
        for i in range(arc_steps + 1):
            a = a0 + (a1 - a0) * (i / arc_steps)
            pts_2d.append((ox + b * math.cos(a), oy + b * math.sin(a)))

    ca, sa = math.cos(rot_z), math.sin(rot_z)

    def to_w(lx, ly, lz):
        return Vector((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, lz))

    top_bev = min(1.0, (z1 - z0) * 0.25)
    z_levels = [
        (z0, 1.0),
        (z1 - top_bev, 1.0 - taper_top * 0.5),
        (z1, 1.0 - taper_top - top_bev / max(hx, hy) * 0.65),
    ]
    rings = []
    for zl, sc in z_levels:
        ring = [bm.verts.new(to_w(px * sc, py * sc, zl)) for (px, py) in pts_2d]
        rings.append(ring)

    m = len(pts_2d)
    for r_i in range(len(rings) - 1):
        r0, r1 = rings[r_i], rings[r_i + 1]
        for k in range(m):
            j = (k + 1) % m
            bm.faces.new([r0[k], r0[j], r1[j], r1[k]])

    c_bot = bm.verts.new(to_w(0.0, 0.0, z0))
    for k in range(m):
        j = (k + 1) % m
        bm.faces.new([c_bot, rings[0][j], rings[0][k]])

    c_top = bm.verts.new(to_w(0.0, 0.0, z1))
    for k in range(m):
        j = (k + 1) % m
        bm.faces.new([c_top, rings[-1][k], rings[-1][j]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def make_visor_bezel_and_glass(col, hx, hy, hz_c, tilt_rad):
    """
    Build the iconic NASA bubble-helmet visor bezel + smooth convex visor lens
    on the front of the helmet, angled slightly forward/downward for character!
    """
    bm = bmesh.new()
    segs = 48
    tube_segs = 14
    rx_b, ry_b = 7.4, 5.8
    tube_r = 1.15
    ca, sa = math.cos(tilt_rad), math.sin(tilt_rad)

    def helmet_surface_z(lx, ly):
        u = (lx / 11.0) ** 2 + (ly / 11.3) ** 2
        return hz_c + 11.5 * math.sqrt(max(0.05, 1.0 - min(0.95, u)))

    rings = []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        chin_taper = 1.0 + 0.09 * math.sin(ang)
        lx = rx_b * chin_taper * math.cos(ang)
        ly = -0.8 + ry_b * math.sin(ang)
        lz = helmet_surface_z(lx, ly) + 0.15

        nx = math.cos(ang)
        ny = math.sin(ang)
        ring = []
        for j in range(tube_segs):
            phi = 2.0 * math.pi * j / tube_segs
            ox = lx + nx * (tube_r * math.cos(phi))
            oy = ly + ny * (tube_r * math.cos(phi))
            oz = lz + tube_r * math.sin(phi)
            wx = hx + ox * ca - oy * sa
            wy = hy + ox * sa + oy * ca
            ring.append(bm.verts.new(Vector((wx, wy, oz))))
        rings.append(ring)

    for i in range(segs):
        r0 = rings[i]
        r1 = rings[(i + 1) % segs]
        for j in range(tube_segs):
            jn = (j + 1) % tube_segs
            bm.faces.new([r0[j], r1[j], r1[jn], r0[jn]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_bezel = bpy.data.meshes.new("VisorBezel")
    bm.to_mesh(m_bezel)
    bm.free()
    obj_bezel = bpy.data.objects.new("VisorBezel", m_bezel)
    col.objects.link(obj_bezel)

    # Recessed visor cutter (creates a crisp ~0.9 mm step inside the bezel)
    bm_cut = bmesh.new()
    v_rings = []
    for zl_off, sc in [(-3.0, 0.96), (4.5, 0.96)]:
        ring = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            chin_taper = 1.0 + 0.09 * math.sin(ang)
            lx = (rx_b - 0.55) * sc * chin_taper * math.cos(ang)
            ly = -0.8 + (ry_b - 0.55) * sc * math.sin(ang)
            lz = helmet_surface_z(lx, ly) + zl_off
            wx = hx + lx * ca - ly * sa
            wy = hy + lx * sa + ly * ca
            ring.append(bm_cut.verts.new(Vector((wx, wy, lz))))
        v_rings.append(ring)
    for i in range(segs):
        j = (i + 1) % segs
        bm_cut.faces.new([v_rings[0][i], v_rings[0][j], v_rings[1][j], v_rings[1][i]])
    c0 = sum((v.co for v in v_rings[0]), Vector()) / segs
    c1 = sum((v.co for v in v_rings[1]), Vector()) / segs
    vb = bm_cut.verts.new(c0)
    vt = bm_cut.verts.new(c1)
    for i in range(segs):
        j = (i + 1) % segs
        bm_cut.faces.new([vb, v_rings[0][j], v_rings[0][i]])
        bm_cut.faces.new([vt, v_rings[1][i], v_rings[1][j]])
    bmesh.ops.recalc_face_normals(bm_cut, faces=bm_cut.faces)
    m_cut = bpy.data.meshes.new("VisorRecessCutter")
    bm_cut.to_mesh(m_cut)
    bm_cut.free()
    obj_cut = bpy.data.objects.new("VisorRecessCutter", m_cut)

    # Smooth visor lens filling the visor opening cleanly (~0.5 mm recessed below bezel crest)
    m_lens = make_support_free_dome(
        "VisorLens", hx + (0.8 * sa), hy - (0.8 * ca),
        rx=rx_b - 0.10, ry=ry_b - 0.10, z_center=hz_c + 1.0, r_up=10.65,
        rot_z=tilt_rad, segs=48, rings_top=14, slope=0.55,
    )
    obj_lens = bpy.data.objects.new("VisorLens", m_lens)
    col.objects.link(obj_lens)
    return obj_cut


# ---------------------------------------------------------------------------
# T18 Knurled Split-Shaft Socket Cutter
# ---------------------------------------------------------------------------
def make_knurled_socket_cutter(name, valley_d, tip_d, cx=0.0, cy=0.0,
                               depth=SOCKET_DEPTH, cone_h=SOCKET_CONE_H,
                               chamfer_h=SOCKET_CHAMFER_H, chamfer_r=SOCKET_CHAMFER_R,
                               num_splines=NUM_SPLINES):
    """
    Create a watertight T18 knurled star-spline boolean cutter opening at Z=0:
    - Starts at Z = -0.6 mm (clean boolean penetration through Z=0 face).
    - Lead-in 45-deg chamfer from Z = 0 to chamfer_h (beats elephant's foot).
    - Straight 18-spline bore from chamfer_h to depth.
    - Self-supporting 45-deg conical ceiling from depth to depth + cone_h.
    """
    bm = bmesh.new()
    r_val = 0.5 * valley_d
    r_tip = 0.5 * tip_d
    n_pts = num_splines * 2

    def spline_ring(z_val, radial_offset=0.0, scale=1.0):
        ring = []
        for k in range(n_pts):
            ang = 2.0 * math.pi * k / n_pts
            r_base = r_val if (k % 2 == 0) else r_tip
            r = max(0.25, (r_base + radial_offset) * scale)
            ring.append(bm.verts.new(Vector((cx + r * math.cos(ang), cy + r * math.sin(ang), z_val))))
        return ring

    rings = [
        spline_ring(-0.6, radial_offset=chamfer_r),
        spline_ring(0.0, radial_offset=chamfer_r),
        spline_ring(chamfer_h, radial_offset=0.0),
        spline_ring(depth, radial_offset=0.0),
        spline_ring(depth + cone_h * 0.55, radial_offset=0.0, scale=0.52),
    ]

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(n_pts):
            j = (k + 1) % n_pts
            bm.faces.new([r0[k], r0[j], r1[j], r1[k]])

    v_bot = bm.verts.new(Vector((cx, cy, -0.6)))
    for k in range(n_pts):
        j = (k + 1) % n_pts
        bm.faces.new([v_bot, rings[0][j], rings[0][k]])

    v_top = bm.verts.new(Vector((cx, cy, depth + cone_h)))
    for k in range(n_pts):
        j = (k + 1) % n_pts
        bm.faces.new([v_top, rings[-1][k], rings[-1][j]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh)


# ---------------------------------------------------------------------------
# Build the Floating Astronaut Sculpt (100% Support-Free, Centered at (0,0))
# ---------------------------------------------------------------------------
def build_astronaut_base():
    """
    Build the complete floating zero-G astronaut solid (before cutting the shaft bore).
    - Shaft center of rotation = (0, 0) in the torso/PLSS backpack.
    - Back face rests flat on Z = 0.
    - Approximate envelope: ~52 mm wide x ~67 mm tall x ~22 mm deep.
    """
    plss_mesh = make_rounded_box("AstronautBody", 0.0, 1.0, sx=23.5, sy=23.0, z0=0.0, z1=11.0, bevel=3.2, taper_top=0.04)
    body = link_obj("AstronautBody", plss_mesh)

    parts_col = bpy.data.collections.new("AstroParts")
    bpy.context.scene.collection.children.link(parts_col)

    def add_part(mesh, name):
        obj = bpy.data.objects.new(name, mesh)
        parts_col.objects.link(obj)
        return obj

    # 1. PLSS Backpack Top Antenna / Valve Pods
    add_part(make_rounded_box("PLSS_ValveL", 7.8, 12.6, sx=4.2, sy=4.4, z0=0.0, z1=9.2, bevel=1.3), "PLSS_ValveL")
    add_part(make_rounded_box("PLSS_ValveR", -7.8, 12.6, sx=4.2, sy=4.4, z0=0.0, z1=9.2, bevel=1.3), "PLSS_ValveR")
    add_part(make_support_free_tube("PLSS_Ant", [
        {"x": 8.6, "y": 13.0, "z_c": 4.2, "r_side": 1.8, "r_up": 1.8},
        {"x": 10.6, "y": 18.2, "z_c": 3.8, "r_side": 1.45, "r_up": 1.45},
    ], segs=20), "PLSS_Ant")

    # 2. Puffy EVA Torso & Pelvis
    add_part(make_support_free_dome("TorsoMain", 0.0, 0.5, rx=10.8, ry=11.8, z_center=9.5, r_up=9.2, segs=48), "TorsoMain")
    add_part(make_support_free_dome("Pelvis", 0.0, -9.8, rx=9.4, ry=6.0, z_center=7.5, r_up=7.2, segs=40), "Pelvis")

    # 3. Waist Belt Ring & Center Buckle
    add_part(make_rounded_box("WaistBelt", 0.0, -7.8, sx=20.2, sy=3.4, z0=0.0, z1=16.0, bevel=1.2, taper_top=0.06), "WaistBelt")
    add_part(make_rounded_box("BeltBuckle", 0.0, -7.8, sx=5.2, sy=4.2, z0=10.0, z1=17.4, bevel=0.9), "BeltBuckle")

    # 4. Chest Control Module (DCM) with 3 tactile buttons & gauge
    add_part(make_rounded_box("ChestDCM", 0.0, 2.2, sx=9.8, sy=7.8, z0=12.0, z1=20.2, bevel=1.4, taper_top=0.05), "ChestDCM")
    for bx in (-2.5, 0.0, 2.5):
        add_part(make_rounded_box(f"DCM_Btn_{bx}", bx, 4.0, sx=1.7, sy=1.7, z0=19.2, z1=21.2, bevel=0.45), f"DCM_Btn_{bx}")
    add_part(make_rounded_box("DCM_Screen", -1.4, 0.6, sx=4.2, sy=2.0, z0=19.2, z1=21.0, bevel=0.45), "DCM_Screen")
    add_part(make_support_free_dome("DCM_Knob", 2.6, 0.6, rx=1.25, ry=1.25, z_center=19.5, r_up=1.6, segs=20), "DCM_Knob")

    # Shoulder harness straps
    for sx in (-6.6, 6.6):
        add_part(make_support_free_tube(f"Strap_{sx}", [
            {"x": sx, "y": -6.8, "z_c": 14.5, "r_side": 1.35, "r_up": 1.3},
            {"x": sx * 1.05, "y": 1.5, "z_c": 16.8, "r_side": 1.35, "r_up": 1.3},
            {"x": sx * 0.92, "y": 9.8, "z_c": 13.5, "r_side": 1.35, "r_up": 1.3},
        ], segs=18), f"Strap_{sx}")

    # 5. Neck Ring Collar
    tilt_rad = math.radians(-8.0)
    hx, hy, hz_c = 1.2, 20.2, 10.5
    add_part(make_support_free_dome("NeckRing", 0.6, 11.4, rx=8.2, ry=3.8, z_center=9.2, r_up=7.2, rot_z=tilt_rad, segs=40), "NeckRing")

    # 6. Bubble Helmet + Ear Pods + Forehead Headlamp
    add_part(make_support_free_dome("HelmetDome", hx, hy, rx=11.0, ry=11.3, z_center=hz_c, r_up=11.5, rot_z=tilt_rad, segs=56, rings_top=16), "HelmetDome")
    ca, sa = math.cos(tilt_rad), math.sin(tilt_rad)
    for side in (-1.0, 1.0):
        ex = hx + (side * 10.8) * ca
        ey = hy + (side * 10.8) * sa
        add_part(make_support_free_dome(f"EarPod_{side}", ex, ey, rx=2.6, ry=3.4, z_center=9.5, r_up=4.5, rot_z=tilt_rad, segs=24), f"EarPod_{side}")
    flx = hx - (9.2 * sa)
    fly = hy + (9.2 * ca)
    add_part(make_rounded_box("Headlamp", flx, fly, sx=6.2, sy=3.2, z0=10.0, z1=18.2, bevel=0.9, rot_z=tilt_rad), "Headlamp")

    # 7. Floating Left Arm (+X, reaching UP & OUT)
    left_arm_pts = [
        {"x": 9.8,  "y": 7.8,  "z_c": 8.0, "r_side": 4.4, "r_up": 4.5},
        {"x": 14.5, "y": 10.2, "z_c": 7.4, "r_side": 3.8, "r_up": 4.0},
        {"x": 18.2, "y": 14.2, "z_c": 7.0, "r_side": 3.7, "r_up": 3.8},
        {"x": 20.6, "y": 19.2, "z_c": 6.8, "r_side": 3.4, "r_up": 3.5},
        {"x": 21.8, "y": 23.0, "z_c": 6.6, "r_side": 3.2, "r_up": 3.3},
    ]
    add_part(make_support_free_tube("ArmLeft", left_arm_pts, segs=28), "ArmLeft")
    for rx, ry, rz_c, rr in [(13.5, 9.6, 7.6, 4.35), (17.2, 13.0, 7.2, 4.2), (19.6, 17.2, 6.9, 3.85)]:
        add_part(make_support_free_dome(f"LArmRib_{rx}", rx, ry, rx=rr, ry=rr, z_center=rz_c, r_up=rr * 1.02, segs=24), f"LArmRib_{rx}")
    add_part(make_support_free_dome("GloveLeft", 22.4, 25.0, rx=3.5, ry=4.0, z_center=6.6, r_up=3.6, rot_z=math.radians(-18), segs=28), "GloveLeft")
    add_part(make_support_free_tube("ThumbLeft", [
        {"x": 20.2, "y": 23.8, "z_c": 6.5, "r_side": 1.65, "r_up": 1.7},
        {"x": 18.2, "y": 25.4, "z_c": 6.4, "r_side": 1.45, "r_up": 1.5},
    ], segs=18), "ThumbLeft")

    # 8. Floating Right Arm (-X, reaching OUT & slightly DOWN)
    right_arm_pts = [
        {"x": -9.8,  "y": 7.2,  "z_c": 8.0, "r_side": 4.4, "r_up": 4.5},
        {"x": -14.8, "y": 5.2,  "z_c": 7.4, "r_side": 3.8, "r_up": 4.0},
        {"x": -18.6, "y": 1.8,  "z_c": 7.0, "r_side": 3.7, "r_up": 3.8},
        {"x": -21.2, "y": -2.5, "z_c": 6.8, "r_side": 3.4, "r_up": 3.5},
        {"x": -22.4, "y": -5.8, "z_c": 6.6, "r_side": 3.2, "r_up": 3.3},
    ]
    add_part(make_support_free_tube("ArmRight", right_arm_pts, segs=28), "ArmRight")
    for rx, ry, rz_c, rr in [(-13.8, 5.6, 7.6, 4.35), (-17.6, 2.8, 7.2, 4.2), (-20.2, -0.8, 6.9, 3.85)]:
        add_part(make_support_free_dome(f"RArmRib_{rx}", rx, ry, rx=rr, ry=rr, z_center=rz_c, r_up=rr * 1.02, segs=24), f"RArmRib_{rx}")
    add_part(make_support_free_dome("GloveRight", -23.0, -7.8, rx=3.5, ry=4.0, z_center=6.6, r_up=3.6, rot_z=math.radians(-18), segs=28), "GloveRight")
    add_part(make_support_free_tube("ThumbRight", [
        {"x": -20.6, "y": -6.8, "z_c": 6.5, "r_side": 1.65, "r_up": 1.7},
        {"x": -18.8, "y": -8.2, "z_c": 6.4, "r_side": 1.45, "r_up": 1.5},
    ], segs=18), "ThumbRight")

    # 9. Floating Left Leg (+X, knee bent playfully)
    left_leg_pts = [
        {"x": 4.8,  "y": -10.0, "z_c": 7.5, "r_side": 4.5, "r_up": 4.8},
        {"x": 8.4,  "y": -14.8, "z_c": 7.8, "r_side": 4.3, "r_up": 4.6},
        {"x": 10.6, "y": -19.2, "z_c": 8.2, "r_side": 4.2, "r_up": 4.6},
        {"x": 8.2,  "y": -24.2, "z_c": 7.2, "r_side": 3.8, "r_up": 4.0},
        {"x": 6.2,  "y": -28.0, "z_c": 6.6, "r_side": 3.6, "r_up": 3.7},
    ]
    add_part(make_support_free_tube("LegLeft", left_leg_pts, segs=28), "LegLeft")
    add_part(make_support_free_dome("KneePadL", 10.6, -19.2, rx=4.6, ry=4.2, z_center=8.4, r_up=4.9, rot_z=math.radians(20), segs=24), "KneePadL")
    add_part(make_support_free_tube("BootLeft", [
        {"x": 6.0,  "y": -28.2, "z_c": 6.6, "r_side": 4.1, "r_up": 4.2},
        {"x": 9.2,  "y": -30.5, "z_c": 6.6, "r_side": 4.2, "r_up": 4.4},
        {"x": 12.2, "y": -32.2, "z_c": 6.2, "r_side": 3.9, "r_up": 3.8},
    ], segs=26), "BootLeft")

    # 10. Floating Right Leg (-X, more extended)
    right_leg_pts = [
        {"x": -4.8,  "y": -10.0, "z_c": 7.5, "r_side": 4.5, "r_up": 4.8},
        {"x": -6.8,  "y": -15.5, "z_c": 7.5, "r_side": 4.3, "r_up": 4.5},
        {"x": -8.6,  "y": -20.8, "z_c": 7.6, "r_side": 4.1, "r_up": 4.4},
        {"x": -11.0, "y": -26.2, "z_c": 7.0, "r_side": 3.8, "r_up": 3.9},
        {"x": -12.6, "y": -29.8, "z_c": 6.6, "r_side": 3.6, "r_up": 3.7},
    ]
    add_part(make_support_free_tube("LegRight", right_leg_pts, segs=28), "LegRight")
    add_part(make_support_free_dome("KneePadR", -8.6, -20.8, rx=4.5, ry=4.2, z_center=7.8, r_up=4.7, rot_z=math.radians(-15), segs=24), "KneePadR")
    add_part(make_support_free_tube("BootRight", [
        {"x": -12.6, "y": -30.0, "z_c": 6.6, "r_side": 4.1, "r_up": 4.2},
        {"x": -15.8, "y": -31.8, "z_c": 6.6, "r_side": 4.2, "r_up": 4.4},
        {"x": -18.4, "y": -33.0, "z_c": 6.2, "r_side": 3.9, "r_up": 3.8},
    ], segs=26), "BootRight")

    # Union all main body parts cleanly with MANIFOLD solver
    apply_bool_collection(body, parts_col, operation="UNION", solver="MANIFOLD")
    delete_collection_and_objects(parts_col)

    # 11. Visor Recess + Bezel + Domed Visor Lens
    visor_col = bpy.data.collections.new("VisorParts")
    bpy.context.scene.collection.children.link(visor_col)
    visor_cutter = make_visor_bezel_and_glass(visor_col, hx, hy, hz_c, tilt_rad)
    bpy.context.scene.collection.objects.link(visor_cutter)

    apply_bool(body, visor_cutter, operation="DIFFERENCE", solver="MANIFOLD")
    delete_obj(visor_cutter)

    apply_bool_collection(body, visor_col, operation="UNION", solver="MANIFOLD")
    delete_collection_and_objects(visor_col)

    bm = bmesh.new()
    bm.from_mesh(body.data)
    for v in bm.verts:
        v.co.x *= ASTRO_SCALE_XY
        v.co.y *= ASTRO_SCALE_XY
        v.co.z = max(0.0, v.co.z * ASTRO_SCALE_Z)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(body.data)
    bm.free()
    body.data.update()
    return body


# ---------------------------------------------------------------------------
# Ultra-Compact 3-Minute 3-Hole Shaft Fit Test Gauge (S / M / L)
# ---------------------------------------------------------------------------
def make_text_obj(name, text_str, size, z0, z1, cx, cy):
    font_curve = bpy.data.curves.new(type="FONT", name=f"{name}_c")
    if os.path.exists(_BOLD_FONT_PATH):
        font_curve.font = bpy.data.fonts.load(_BOLD_FONT_PATH, check_existing=True)
    font_curve.body = text_str
    font_curve.size = size
    font_curve.align_x = "CENTER"
    font_curve.align_y = "CENTER"
    font_curve.extrude = 0.5 * (z1 - z0)
    font_curve.resolution_u = 4

    obj = bpy.data.objects.new(name, font_curve)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = (cx, cy, 0.5 * (z0 + z1))
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj


def make_through_spline_cutter(name, valley_d, tip_d, cx, cy, z_top=6.5,
                               chamfer_h=0.55, chamfer_r=0.45, num_splines=NUM_SPLINES):
    """Through-hole T18 splined cutter for ultra-minimal fit test gauge."""
    bm = bmesh.new()
    r_val = 0.5 * valley_d
    r_tip = 0.5 * tip_d
    n_pts = num_splines * 2

    def ring_at(z_val, rad_off=0.0):
        ring = []
        for k in range(n_pts):
            ang = 2.0 * math.pi * k / n_pts
            r = (r_val if (k % 2 == 0) else r_tip) + rad_off
            ring.append(bm.verts.new(Vector((cx + r * math.cos(ang), cy + r * math.sin(ang), z_val))))
        return ring

    rings = [
        ring_at(-0.6, chamfer_r),
        ring_at(0.0, chamfer_r),
        ring_at(chamfer_h, 0.0),
        ring_at(z_top, 0.0),
    ]
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(n_pts):
            j = (k + 1) % n_pts
            bm.faces.new([r0[k], r0[j], r1[j], r1[k]])

    v_bot = bm.verts.new(Vector((cx, cy, -0.6)))
    v_top = bm.verts.new(Vector((cx, cy, z_top)))
    for k in range(n_pts):
        j = (k + 1) % n_pts
        bm.faces.new([v_bot, rings[0][j], rings[0][k]])
        bm.faces.new([v_top, rings[-1][k], rings[-1][j]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh)


def build_fit_test_gauge():
    """
    Ultra-compact ~27 x 11 x 5.2 mm (~1.1 g PLA, ~3-min print) 3-hole through-bore
    sizing strip labeled S / M / L for zero-waste shaft fit verification.
    """
    bar_h = 5.0
    bar_mesh = make_rounded_box("FitGauge", 0.0, 0.0, sx=27.0, sy=11.4, z0=0.0, z1=bar_h, bevel=2.2, taper_top=0.02)
    bar = link_obj("FitGauge", bar_mesh)

    xs = {"snug": -8.6, "standard": 0.0, "loose": 8.6}
    for key in ("snug", "standard", "loose"):
        cfg = BORE_VARIANTS[key]
        cx = xs[key]
        cutter = make_through_spline_cutter(
            f"GaugeCut_{key}",
            valley_d=cfg["valley_d"],
            tip_d=cfg["tip_d"],
            cx=cx, cy=-1.1,
            z_top=bar_h + 1.0,
        )
        apply_bool(bar, cutter, operation="DIFFERENCE", solver="MANIFOLD")
        delete_obj(cutter)

        lbl = make_text_obj(f"Lbl_{key}", cfg["label"], size=3.3, z0=bar_h - 0.3, z1=bar_h + 0.65, cx=cx, cy=3.7)
        apply_bool(bar, lbl, operation="UNION", solver="EXACT")
        delete_obj(lbl)

    return bar


# ---------------------------------------------------------------------------
# Main Build Entrypoint
# ---------------------------------------------------------------------------
def main():
    clear_scene()
    print("\n=== Building Floating Astronaut Lamp Knob Suite ===")

    base_astro = build_astronaut_base()
    base_stats = audit_mesh(base_astro)
    print(f"  Base Astronaut Sculpt: {base_stats['dims'][0]:.1f} x {base_stats['dims'][1]:.1f} x {base_stats['dims'][2]:.1f} mm | {base_stats['faces']} faces | non-manifold={base_stats['non_manifold']}")

    model_meta = []
    meta_specs = {
        "standard": ("Astronaut Lamp Knob (Standard / M)", "Knobs", "#e8edf5"),
        "snug":     ("Astronaut Lamp Knob (Snug / S)",     "Knobs", "#cfd8e6"),
        "loose":    ("Astronaut Lamp Knob (Loose / L)",    "Knobs", "#dce4f0"),
    }

    for key in ("standard", "snug", "loose"):
        cfg = BORE_VARIANTS[key]
        mesh_copy = base_astro.data.copy()
        mesh_copy.name = f"AstronautKnob_{key}"
        knob = link_obj(f"AstronautKnob_{key}", mesh_copy)

        cutter = make_knurled_socket_cutter(
            f"SocketCutter_{key}",
            valley_d=cfg["valley_d"],
            tip_d=cfg["tip_d"],
            cx=0.0, cy=0.0,
        )
        apply_bool(knob, cutter, operation="DIFFERENCE", solver="MANIFOLD")
        delete_obj(cutter)

        fname = f"astronaut_knob_{key}.stl"
        st = export_stl(knob, fname)
        fpath = os.path.join(STL_DIR, fname)
        title, cat, col = meta_specs[key]
        model_meta.append({
            "file": fname,
            "tris": st["faces"],
            "size_kb": round(os.path.getsize(fpath) / 1024.0, 1),
            "dims": [round(d, 1) for d in st["dims"]],
            "title": title,
            "category": cat,
            "color": col,
        })
        if key != "standard":
            delete_obj(knob)

    delete_obj(base_astro)

    gauge = build_fit_test_gauge()
    g_fname = "shaft_fit_test_gauge.stl"
    g_st = export_stl(gauge, g_fname)
    g_path = os.path.join(STL_DIR, g_fname)
    model_meta.append({
        "file": g_fname,
        "tris": g_st["faces"],
        "size_kb": round(os.path.getsize(g_path) / 1024.0, 1),
        "dims": [round(d, 1) for d in g_st["dims"]],
        "title": "Mini Shaft Fit Test Gauge (S / M / L)",
        "category": "Fit Gauge",
        "color": "#4ea1f3",
    })
    gauge.location = (0.0, -38.0, 0.0)

    models_json_path = os.path.join(WORKSPACE, "models.json")
    with open(models_json_path, "w") as f:
        json.dump(model_meta, f, indent=2)
    print(f"  Wrote GitHub Pages manifest: {models_json_path}")

    blend_path = os.path.join(BLEND_DIR, "astronaut_knob.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"  Saved master Blender file: {blend_path}")
    print("=== Build Complete ===\n")


if __name__ == "__main__":
    main()
