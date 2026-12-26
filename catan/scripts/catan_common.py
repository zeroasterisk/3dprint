"""
Shared geometric constants, exact pointy-top hex math, Blender 5.3 manifold
boolean helpers, relief typography builder, and STL export/audit utilities
for the Catan: Cities & Knights 3D-printable board & piece suite.
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix

WORKSPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STL_DIR = os.path.join(WORKSPACE, "stl")
BLEND_DIR = os.path.join(WORKSPACE, "blender")
RENDER_DIR = os.path.join(WORKSPACE, "renders")
for _d in (STL_DIR, BLEND_DIR, RENDER_DIR):
    os.makedirs(_d, exist_ok=True)

# ---------------------------------------------------------------------------
# Master Dimensional Standards (DESIGN_SPEC.md v3.0)
# ---------------------------------------------------------------------------
W_PITCH = 80.0                          # Hex flat-to-flat grid pitch (mm)
R_PITCH = W_PITCH / math.sqrt(3.0)      # Hex circumradius / edge length = 46.1880215 mm
W_HEX = 79.5                            # Individual terrain hex flat-to-flat (0.50 mm clearance)
R_HEX = W_HEX / math.sqrt(3.0)          # Individual hex circumradius = 45.8993464 mm

Z_DECK = 7.0                            # Coplanar hex deck & coastal vertex pad height
Z_ROAD = 5.8                            # Road trough floor (1.2 mm deep)
Z_DISH = 5.5                            # Number-token dish floor (1.5 mm deep)
Z_SEA = 8.5                             # Ocean border crest height

R_VPAD = 10.2                           # Flat vertex pad radius (accommodates 18.2mm octagonal Wall)
ROAD_HALF_W = 3.0                       # Half-width of road channel per hex edge (6.0 mm combined)
DISH_R = 13.3                           # Recessed center number dish radius (Ø26.6 mm)

SEA_RIM_OUT = 38.0                      # Ocean rim width outward from straight outer peak line
DOVETAIL_CLEAR = 0.28                   # Per-side XY clearance for dovetail joints
SOCKET_CLEAR = 0.30                     # Radial / per-side clearance for drop-in gameplay sockets

# Axial basis vectors (pointy-top hex grid)
E_Q = Vector((W_PITCH, 0.0, 0.0))
E_R = Vector((0.5 * W_PITCH, 0.5 * math.sqrt(3.0) * W_PITCH, 0.0))


def axial_to_xy(q, r):
    return q * E_Q + r * E_R


def hex_vertices_2d(cx, cy, radius):
    """6 vertices of a pointy-top hex CCW starting at 30 deg."""
    return [
        (
            cx + radius * math.cos(math.radians(30 + 60 * k)),
            cy + radius * math.sin(math.radians(30 + 60 * k)),
        )
        for k in range(6)
    ]


def get_19_hex_coords():
    """All 19 axial (q, r) coordinates for standard 4-player Catan."""
    coords = []
    for q in range(-2, 3):
        for r in range(-2, 3):
            if abs(q + r) <= 2:
                coords.append((q, r))
    return coords


def get_segment_coast_verts_2d(seg_index=0):
    """
    Exact 6 vertices (forming 5 coastal edges e0..e4) for Sea Border segment `seg_index` (0..5),
    going CCW around the 19-hex island.
    Segment 0 starts at middle-side hex (1,1)'s 30-deg convex peak and ends at
    middle-side hex (-1,2)'s 90-deg convex peak.
    All 6 segments are exact 60-deg rotations of Segment 0!
    """
    c_11 = axial_to_xy(1, 1)
    c_02 = axial_to_xy(0, 2)
    c_m12 = axial_to_xy(-1, 2)

    def v_at(center, deg):
        rad = math.radians(deg)
        return Vector((center.x + R_PITCH * math.cos(rad), center.y + R_PITCH * math.sin(rad)))

    base_pts = [
        v_at(c_11, 30),   # v0: convex peak on side 0 (normal = 30 deg)
        v_at(c_11, 90),   # v1: concave valley
        v_at(c_02, 30),   # v2: corner hex peak
        v_at(c_02, 90),   # v3: corner hex peak
        v_at(c_02, 150),  # v4: concave valley
        v_at(c_m12, 90),  # v5: convex peak on side 1 (normal = 90 deg)
    ]
    ang = math.radians(60.0 * seg_index)
    ca, sa = math.cos(ang), math.sin(ang)
    return [Vector((p.x * ca - p.y * sa, p.x * sa + p.y * ca)) for p in base_pts]


# ---------------------------------------------------------------------------
# Blender Scene & Mesh Helpers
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


def make_prism_mesh(name, pts_2d, z0, z1, bevel_bottom=0.0, bevel_top=0.0):
    """
    Create a clean, manifold extruded prism from a CCW 2D polygon [(x, y), ...].
    Optional 45-deg bottom/top chamfer via inset ring (zero overhangs, anti-elephant-foot).
    """
    bm = bmesh.new()
    # Ensure CCW winding
    area = 0.5 * sum(
        pts_2d[i][0] * pts_2d[(i + 1) % len(pts_2d)][1]
        - pts_2d[(i + 1) % len(pts_2d)][0] * pts_2d[i][1]
        for i in range(len(pts_2d))
    )
    if area < 0:
        pts_2d = list(reversed(pts_2d))

    def offset_poly(pts, inset):
        if abs(inset) < 1e-6:
            return pts
        n = len(pts)
        out = []
        for i in range(n):
            p_prev = Vector(pts[(i - 1) % n])
            p_curr = Vector(pts[i])
            p_next = Vector(pts[(i + 1) % n])
            e1 = (p_curr - p_prev).normalized()
            e2 = (p_next - p_curr).normalized()
            n1 = Vector((-e1.y, e1.x))  # inward normal for CCW
            n2 = Vector((-e2.y, e2.x))
            bis = n1 + n2
            if bis.length < 1e-6:
                out.append((p_curr.x + n1.x * inset, p_curr.y + n1.y * inset))
            else:
                bis.normalize()
                denom = max(0.35, bis.dot(n1))
                d = inset / denom
                out.append((p_curr.x + bis.x * d, p_curr.y + bis.y * d))
        return out

    rings = []
    if bevel_bottom > 1e-4:
        rings.append((offset_poly(pts_2d, bevel_bottom), z0))
        rings.append((pts_2d, z0 + bevel_bottom))
    else:
        rings.append((pts_2d, z0))

    if bevel_top > 1e-4:
        rings.append((pts_2d, z1 - bevel_top))
        rings.append((offset_poly(pts_2d, bevel_top), z1))
    else:
        rings.append((pts_2d, z1))

    v_rings = []
    for rpts, rz in rings:
        v_rings.append([bm.verts.new((p[0], p[1], rz)) for p in rpts])

    n = len(pts_2d)
    for r_idx in range(len(v_rings) - 1):
        r0 = v_rings[r_idx]
        r1 = v_rings[r_idx + 1]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))

    # Cap bottom & top (triangulate n-gon safely via contextual_create/earclip)
    bm.faces.new(list(reversed(v_rings[0])))
    bm.faces.new(v_rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def make_cylinder_obj(name, cx, cy, z0, z1, r_bot, r_top=None, segs=32, rot_z=0.0):
    if r_top is None:
        r_top = r_bot
    bm = bmesh.new()
    h = z1 - z0
    mat = Matrix.Translation(Vector((cx, cy, z0 + 0.5 * h))) @ Matrix.Rotation(rot_z, 4, "Z")
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=r_bot,
        radius2=r_top,
        depth=h,
        matrix=mat,
    )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh)


def make_box_obj(name, cx, cy, z0, z1, sx, sy, rot_z=0.0):
    bm = bmesh.new()
    mat = (
        Matrix.Translation(Vector((cx, cy, 0.5 * (z0 + z1))))
        @ Matrix.Rotation(rot_z, 4, "Z")
        @ Matrix.Diagonal((sx, sy, z1 - z0, 1.0))
    )
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh)


def apply_bool(target_obj, cutter_obj, operation="DIFFERENCE", solver="MANIFOLD"):
    mod = target_obj.modifiers.new(name=f"Bool_{operation}", type="BOOLEAN")
    mod.operation = operation
    mod.solver = solver
    mod.object = cutter_obj
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


def join_objects(target_obj, other_objs, solver="MANIFOLD"):
    """Boolean-union a list of meshes cleanly into target_obj (guarantees manifoldness)."""
    for ob in other_objs:
        if ob is None:
            continue
        # Check if ob is manifold; if not, fall back to EXACT solver so it never silently skips!
        bm_chk = bmesh.new()
        bm_chk.from_mesh(ob.data)
        nm = sum(1 for e in bm_chk.edges if not e.is_manifold)
        bm_chk.free()
        use_solver = solver if nm == 0 else "EXACT"
        apply_bool(target_obj, ob, operation="UNION", solver=use_solver)
        delete_obj(ob)


_FONT_CANDIDATES = (
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
)
_BOLD_FONT_PATH = next((p for p in _FONT_CANDIDATES if os.path.exists(p)), "")


def make_text_extrusion_obj(name, text_str, size, z0, z1, cx=0.0, cy=0.0, rot_z=0.0, extrude_bold=0.0):
    """
    Create a clean, manifold extruded 3D text mesh centered at (cx, cy), Z in [z0, z1].
    Uses native Arial Bold (zero offset self-intersections!) for crisp >= 1.0 mm FDM strokes.
    """
    font_curve = bpy.data.curves.new(type="FONT", name=f"{name}_curve")
    if os.path.exists(_BOLD_FONT_PATH):
        font_curve.font = bpy.data.fonts.load(_BOLD_FONT_PATH, check_existing=True)
    font_curve.body = text_str
    font_curve.size = size
    font_curve.align_x = "CENTER"
    font_curve.align_y = "CENTER"
    font_curve.extrude = 0.5 * (z1 - z0)
    font_curve.offset = 0.0
    font_curve.resolution_u = 6

    txt_obj = bpy.data.objects.new(name, font_curve)
    bpy.context.scene.collection.objects.link(txt_obj)
    txt_obj.location = (cx, cy, 0.5 * (z0 + z1))
    txt_obj.rotation_euler = (0.0, 0.0, rot_z)

    bpy.ops.object.select_all(action="DESELECT")
    txt_obj.select_set(True)
    bpy.context.view_layer.objects.active = txt_obj
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Clean up duplicate verts and ensure manifold normals
    bm = bmesh.new()
    bm.from_mesh(txt_obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(txt_obj.data)
    bm.free()
    txt_obj.data.update()
    return txt_obj


def audit_mesh(obj):
    """Verify manifoldness, bounding box, and printability stats."""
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


def export_stl(obj, filename, center_xy=True, rotate_z_deg=0.0):
    """Audit and export an object to STL grounded at Z=0."""
    stats = audit_mesh(obj)
    copy_mesh = obj.data.copy()
    if abs(rotate_z_deg) > 1e-4:
        rot = Matrix.Rotation(math.radians(rotate_z_deg), 4, "Z")
        for v in copy_mesh.vertices:
            co = rot @ v.co
            v.co.x, v.co.y, v.co.z = co.x, co.y, co.z

    xs = [v.co.x for v in copy_mesh.vertices]
    ys = [v.co.y for v in copy_mesh.vertices]
    zs = [v.co.z for v in copy_mesh.vertices]
    cx = 0.5 * (min(xs) + max(xs)) if center_xy else 0.0
    cy = 0.5 * (min(ys) + max(ys)) if center_xy else 0.0
    zmin = min(zs)
    for v in copy_mesh.vertices:
        v.co.x -= cx
        v.co.y -= cy
        v.co.z -= zmin
    copy_mesh.update()

    # Weld float-precision near-duplicates & dissolve degenerate slivers before STL export
    bm_exp = bmesh.new()
    bm_exp.from_mesh(copy_mesh)
    bmesh.ops.remove_doubles(bm_exp, verts=bm_exp.verts, dist=0.001)
    bmesh.ops.dissolve_degenerate(bm_exp, dist=0.001, edges=bm_exp.edges)
    bmesh.ops.triangulate(bm_exp, faces=bm_exp.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    bmesh.ops.recalc_face_normals(bm_exp, faces=bm_exp.faces)
    bm_exp.to_mesh(copy_mesh)
    bm_exp.free()
    copy_mesh.update()

    tmp_obj = link_obj("ExportTmp", copy_mesh)
    bpy.ops.object.select_all(action="DESELECT")
    tmp_obj.select_set(True)
    bpy.context.view_layer.objects.active = tmp_obj
    filepath = os.path.join(STL_DIR, filename)
    bpy.ops.wm.stl_export(filepath=filepath, export_selected_objects=True)

    dx = max(v.co.x for v in copy_mesh.vertices) - min(v.co.x for v in copy_mesh.vertices)
    dy = max(v.co.y for v in copy_mesh.vertices) - min(v.co.y for v in copy_mesh.vertices)
    dz = max(v.co.z for v in copy_mesh.vertices) - min(v.co.z for v in copy_mesh.vertices)
    delete_obj(tmp_obj)

    status = "OK" if stats["non_manifold"] == 0 else f"WARN({stats['non_manifold']} nm)"
    print(f"  [{status}] {filename:34s} | {dx:5.1f} x {dy:5.1f} x {dz:4.1f} mm | {stats['faces']:5d} tris")
    return stats
