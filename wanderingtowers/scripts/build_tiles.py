"""
Blender 5.3 procedural generator for Wandering Towers 3D-printable landscape tiles
and board Raven insert tokens (V2 — Organic Voronoi Cobblestones & Rich Low-Profile Biomes).

Scale & Fit Specifications (verified against WanderingTowersNoSupport.3mf & official rules):
- 4 congruent-footprint interlocking octagonal 4-space tiles -> 16-space closed track.
- Space flat-to-flat pitch W = 68.5 mm:
  * Adjacent 65.03 mm tower top rims have +3.47 mm clearance.
  * Adjacent HexKeep (67.87 mm corner-to-corner) + Tower have +2.05 mm min clearance.
  * Tower hex base (49.58 mm corner-to-corner) sits inside flat R <= 26.2 mm Voronoi cobblestone plaza
    whose flat stone tops are strictly coplanar at Z = 4.000 mm.
  * Single tile (rotated -47 deg) is 243.9 x 171.9 mm -> fits Bambu 256x256, Prusa 250x210, etc.
- Space #0 of every tile (Spaces 0, 4, 8, 12) has an exact Minkowski-dilated (+0.23 mm XY,
  0.70 mm deep, floor Z = 3.30 mm) Raven pocket matching Bumpaneer's RavenInsert (object_31.model).
- Blue fairy-light crystal runes (3,3,3 on Tile 1; 2,2,2,1 on Tile 2; 1,1,0,0 on Tile 3; 0 on Tile 4)
  nestled in recessed stone dishes at R = 28.4 mm (outside tower base so visible during Setup Step 9).
- Rich low-profile biome edge scenery (+0.8 to +2.9 mm max, strictly outside R = 26.8 mm).
"""

import math
import os
import random
import xml.etree.ElementTree as ET
import bpy
import bmesh
from mathutils import Vector, Matrix

WORKSPACE = "/Users/alanblount/Workspaces/3dprint/wanderingtowers"
SCRATCH_3MF = "/Users/alanblount/.gemini/antigravity/brain/6b850fd5-f509-4592-b76b-f7bdc0de4d98/scratch/3mf_extract"
RAVEN_MODEL_PATH = os.path.join(SCRATCH_3MF, "3D/Objects/object_31.model")

STL_DIR = os.path.join(WORKSPACE, "stl")
BLEND_DIR = os.path.join(WORKSPACE, "blender")
os.makedirs(STL_DIR, exist_ok=True)
os.makedirs(BLEND_DIR, exist_ok=True)

W = 68.5
R_OCT = W / (2.0 * math.cos(math.pi / 8.0))  # 37.072 mm
EDGE_LEN = W * (math.sqrt(2.0) - 1.0)        # 28.374 mm
H_BASE = 4.0
S2 = math.sqrt(2.0)

CENTERS_LOCAL = [
    Vector((-W / S2, -W / S2, 0.0)),  # Space 0 (Raven space)
    Vector((0.0, 0.0, 0.0)),          # Space 1
    Vector((W, 0.0, 0.0)),            # Space 2
    Vector((2.0 * W, 0.0, 0.0)),      # Space 3
]

N_START = Vector((-1.0 / S2, -1.0 / S2, 0.0))
MID_START = CENTERS_LOCAL[0] + N_START * (W / 2.0)

N_END = Vector((+1.0 / S2, -1.0 / S2, 0.0))
MID_END = CENTERS_LOCAL[3] + N_END * (W / 2.0)


# ---------------------------------------------------------------------------
# Blender & BMesh Helpers
# ---------------------------------------------------------------------------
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


def apply_bool(target_obj, cutter_obj, operation="DIFFERENCE", solver="MANIFOLD"):
    mod = target_obj.modifiers.new(name=f"Bool_{operation}", type="BOOLEAN")
    mod.operation = operation
    mod.solver = solver
    mod.object = cutter_obj
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


def apply_bool_collection(target_obj, col, operation="DIFFERENCE", solver="MANIFOLD"):
    if len(col.objects) == 0:
        return
    mod = target_obj.modifiers.new(name=f"BoolCol_{operation}", type="BOOLEAN")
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


def poly_area_2d(pts):
    n = len(pts)
    if n < 3:
        return 0.0
    return 0.5 * sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))


def clip_poly_halfplane(poly, px, py, nx, ny):
    """Clip 2D polygon to half-plane `(q - p) . n <= 0` (Sutherland-Hodgman)."""
    if not poly:
        return []
    out = []
    n = len(poly)
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % n]
        da = (ax - px) * nx + (ay - py) * ny
        db = (bx - px) * nx + (by - py) * ny
        if da <= 0.0:
            out.append((ax, ay))
            if db > 0.0:
                t = da / (da - db)
                out.append((ax + t * (bx - ax), ay + t * (by - ay)))
        elif db <= 0.0:
            t = da / (da - db)
            out.append((ax + t * (bx - ax), ay + t * (by - ay)))
    return out


def make_prism_from_2d_poly(name, pts_2d, z0, z1, bevel_bottom=0.0, top_inset=0.0):
    bm = bmesh.new()
    if poly_area_2d(pts_2d) < 0:
        pts_2d = list(reversed(pts_2d))
    n = len(pts_2d)
    cx = sum(p[0] for p in pts_2d) / n
    cy = sum(p[1] for p in pts_2d) / n

    bot_verts = [bm.verts.new((x, y, z0)) for x, y in pts_2d]
    if top_inset > 0.0:
        top_verts = []
        for x, y in pts_2d:
            dx, dy = x - cx, y - cy
            ln = math.hypot(dx, dy)
            scale = max(0.25, (ln - top_inset) / max(ln, 1e-4))
            top_verts.append(bm.verts.new((cx + dx * scale, cy + dy * scale, z1)))
    else:
        top_verts = [bm.verts.new((x, y, z1)) for x, y in pts_2d]

    bm.faces.new(list(reversed(bot_verts)))
    bm.faces.new(top_verts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([bot_verts[i], bot_verts[j], top_verts[j], top_verts[i]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel_bottom > 0:
        bot_edges = [
            e for e in bm.edges
            if abs(e.verts[0].co.z - z0) < 1e-4 and abs(e.verts[1].co.z - z0) < 1e-4
        ]
        bmesh.ops.bevel(bm, geom=bot_edges, offset=bevel_bottom, segments=1, profile=0.5, affect="EDGES")
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh)


def add_prism_obj_to_col(col, name, pts_2d, z0, z1, top_inset=0.0):
    if len(pts_2d) < 3 or abs(poly_area_2d(pts_2d)) < 0.35:
        return None
    if poly_area_2d(pts_2d) < 0:
        pts_2d = list(reversed(pts_2d))
    # Filter nearly coincident consecutive vertices
    clean_pts = []
    for p in pts_2d:
        if not clean_pts or math.hypot(p[0] - clean_pts[-1][0], p[1] - clean_pts[-1][1]) > 0.08:
            clean_pts.append(p)
    if len(clean_pts) > 2 and math.hypot(clean_pts[0][0] - clean_pts[-1][0], clean_pts[0][1] - clean_pts[-1][1]) <= 0.08:
        clean_pts.pop()
    if len(clean_pts) < 3 or abs(poly_area_2d(clean_pts)) < 0.35:
        return None

    n = len(clean_pts)
    cx = sum(p[0] for p in clean_pts) / n
    cy = sum(p[1] for p in clean_pts) / n
    bm = bmesh.new()
    bv = [bm.verts.new((x, y, z0)) for x, y in clean_pts]
    if top_inset > 0.0:
        tv = []
        for x, y in clean_pts:
            dx, dy = x - cx, y - cy
            ln = math.hypot(dx, dy)
            sc = max(0.25, (ln - top_inset) / max(ln, 1e-4))
            tv.append(bm.verts.new((cx + dx * sc, cy + dy * sc, z1)))
    else:
        tv = [bm.verts.new((x, y, z1)) for x, y in clean_pts]
    bm.faces.new(list(reversed(bv)))
    bm.faces.new(tv)
    for k in range(n):
        j = (k + 1) % n
        bm.faces.new([bv[k], bv[j], tv[j], tv[k]])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def add_bm_obj_to_col(col, name, bm):
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def regular_octagon_2d(cx, cy, radius_shrink=0.0):
    r = (W - 2.0 * radius_shrink) / (2.0 * math.cos(math.pi / 8.0))
    return [
        (cx + r * math.cos(math.pi / 8.0 + k * math.pi / 4.0),
         cy + r * math.sin(math.pi / 8.0 + k * math.pi / 4.0))
        for k in range(8)
    ]


def circle_poly_2d(cx, cy, rad, segs=36):
    return [(cx + rad * math.cos(2.0 * math.pi * k / segs), cy + rad * math.sin(2.0 * math.pi * k / segs)) for k in range(segs)]


def make_puzzle_key_2d(mid: Vector, outward: Vector, clearance: float = 0.0):
    tangent = Vector((-outward.y, outward.x, 0.0))
    neck_half = 4.3 + clearance
    head_rad = 6.9 + clearance
    head_dist = 6.2
    overlap_in = 2.5

    pts_local = [
        (-overlap_in, -neck_half - 1.4),
        (0.0, -neck_half - 0.8),
        (1.6 - clearance * 0.3, -neck_half),
    ]
    steps = 28
    for i in range(steps + 1):
        ang = math.radians(-128.0 + (256.0 * i / steps))
        pts_local.append((head_dist + head_rad * math.cos(ang), head_rad * math.sin(ang)))
    pts_local.extend([
        (1.6 - clearance * 0.3, +neck_half),
        (0.0, +neck_half + 0.8),
        (-overlap_in, +neck_half + 1.4),
    ])
    return [((mid + outward * u + tangent * v).x, (mid + outward * u + tangent * v).y) for u, v in pts_local]


# ---------------------------------------------------------------------------
# Raven Insert & Minkowski-Dilated Raven Pocket Cutter
# ---------------------------------------------------------------------------
def load_raven_insert_mesh():
    ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
    root = ET.parse(RAVEN_MODEL_PATH).getroot()
    verts = [(float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"])) for v in root.findall(".//m:vertex", ns)]
    tris = [(int(t.attrib["v1"]), int(t.attrib["v2"]), int(t.attrib["v3"])) for t in root.findall(".//m:triangle", ns)]
    mesh = bpy.data.meshes.new("RavenInsertRaw")
    mesh.from_pydata(verts, [], tris)
    mesh.update()
    return mesh


def build_raven_pocket_cutter(clearance_xy=0.23, pocket_depth=0.70):
    raw_mesh = load_raven_insert_mesh()
    base_obj = link_obj("RavenCutterAccum", raw_mesh.copy())
    z_bot = H_BASE - pocket_depth
    z_top = H_BASE + 1.5
    for v in base_obj.data.vertices:
        v.co.z = z_bot if v.co.z < 0 else z_top
    base_obj.data.update()

    col = bpy.data.collections.new("RavenShifts")
    bpy.context.scene.collection.children.link(col)
    n_dirs = 12
    for i in range(n_dirs):
        ang = 2.0 * math.pi * i / n_dirs
        dx, dy = clearance_xy * math.cos(ang), clearance_xy * math.sin(ang)
        sm = raw_mesh.copy()
        for v in sm.vertices:
            v.co.x += dx
            v.co.y += dy
            v.co.z = z_bot if v.co.z < 0 else z_top
        sm.update()
        so = bpy.data.objects.new(f"RS_{i}", sm)
        col.objects.link(so)
    apply_bool_collection(base_obj, col, operation="UNION", solver="MANIFOLD")
    delete_collection_and_objects(col)
    bpy.data.meshes.remove(raw_mesh)
    return base_obj


# ---------------------------------------------------------------------------
# Voronoi Cobblestone Plazas & Winding Flagstone Road (Matching Tower Decks!)
# ---------------------------------------------------------------------------
def sample_tile_road_spine(num_pts=56):
    p0 = MID_START.copy()
    p1 = CENTERS_LOCAL[0].copy()
    p2 = CENTERS_LOCAL[1] + Vector((0.0, 2.2, 0.0))
    p3 = CENTERS_LOCAL[2] + Vector((0.0, -2.6, 0.0))
    p4 = CENTERS_LOCAL[3] + Vector((0.0, 1.8, 0.0))
    p5 = MID_END.copy()
    waypoints = [p0, p1, p2, p3, p4, p5]

    def catmull(pa, pb, pc, pd, t):
        t2, t3 = t * t, t * t * t
        return 0.5 * ((2.0 * pb) + (-pa + pc) * t + (2.0 * pa - 5.0 * pb + 4.0 * pc - pd) * t2 + (-pa + 3.0 * pb - 3.0 * pc + pd) * t3)

    ext = [waypoints[0] * 2 - waypoints[1]] + waypoints + [waypoints[-1] * 2 - waypoints[-2]]
    out = []
    segs = len(waypoints) - 1
    for s in range(segs):
        sub = num_pts // segs
        for j in range(sub + (1 if s == segs - 1 else 0)):
            t = j / sub
            pt = catmull(ext[s], ext[s + 1], ext[s + 2], ext[s + 3], t)
            out.append((pt.x, pt.y))
    return out


def generate_voronoi_stones_in_circle(cx, cy, radius, rng, min_dist=5.4, mortar_half=0.42):
    """Generate organic irregular Voronoi cobblestone polygons inside a circle of `radius`."""
    seeds = []
    # Jittered sunflower + rejection sampling for natural medieval stone sizing (~5.5-7.5 mm stones)
    attempts = 0
    while len(seeds) < 52 and attempts < 900:
        attempts += 1
        r = radius * math.sqrt(rng.uniform(0.02, 0.98))
        ang = rng.uniform(0.0, 2.0 * math.pi)
        sx, sy = cx + r * math.cos(ang), cy + r * math.sin(ang)
        if all(math.hypot(sx - ox, sy - oy) >= min_dist for ox, oy in seeds):
            seeds.append((sx, sy))

    boundary = circle_poly_2d(cx, cy, radius - mortar_half, segs=36)
    cells = []
    for i, (px, py) in enumerate(seeds):
        poly = list(boundary)
        for j, (qx, qy) in enumerate(seeds):
            if i == j:
                continue
            dx, dy = qx - px, qy - py
            dist = math.hypot(dx, dy)
            if dist > 2.2 * min_dist and dist > 16.0:
                continue
            nx, ny = dx / dist, dy / dist
            # Midpoint shifted inward by mortar_half so adjacent stones have a crisp 2*mortar_half groove!
            mx = 0.5 * (px + qx) - mortar_half * nx
            my = 0.5 * (py + qy) - mortar_half * ny
            poly = clip_poly_halfplane(poly, mx, my, nx, ny)
            if not poly:
                break
        if len(poly) >= 3 and poly_area_2d(poly) >= 2.2:
            cells.append(poly)
    return cells


def build_recesses_and_voronoi_stones(base_obj, tile_idx: int):
    """
    1. Subtract recessed mortar basin (Z = 3.50 mm) for:
       - All 4 circular tower plazas (R = 25.4 mm)
       - The winding road ribbon connecting joints & plazas (half-width 8.8 mm)
       - Internal octagon space-divider grooves & outer border frame groove
       - Fairy-light recessed circular dishes (at R = 28.4 mm)
       - Underside Roman tally bars (1..4)
    2. Union beveled organic Voronoi cobblestones inside the plazas & road whose top faces
       are strictly coplanar at Z = 4.000 mm (matching Bumpaneer's cobblestone tower decks!).
    """
    rng = random.Random(200 + tile_idx * 53)
    spine = sample_tile_road_spine(56)
    light_table = {1: [0, 3, 3, 3], 2: [2, 2, 2, 1], 3: [1, 1, 0, 0], 4: [0, 0, 0, 0]}
    lights = light_table[tile_idx]

    # --- STEP A: Subtract Mortar Basins & Grooves ---
    cut_col = bpy.data.collections.new(f"BasinCut_{tile_idx}")
    bpy.context.scene.collection.children.link(cut_col)
    cid = 0

    # 4 circular plaza basins (R = 25.5 mm, floor Z = 3.50 mm) + outer plaza ring groove at R = 26.2 mm
    for s_idx, c in enumerate(CENTERS_LOCAL):
        cid += 1
        add_prism_obj_to_col(cut_col, f"BC_{cid}", circle_poly_2d(c.x, c.y, 25.45, segs=44), H_BASE - 0.50, H_BASE + 0.8)

    # Winding road basin segments (half-width 8.6 mm, floor Z = 3.50 mm)
    road_hw = 8.6
    for i in range(len(spine) - 1):
        x0, y0 = spine[i]
        x1, y1 = spine[i + 1]
        # Stay clear of start male tab collar and end female socket collar so joints stay solid 4.0 mm!
        if math.hypot(0.5 * (x0 + x1) - MID_START.x, 0.5 * (y0 + y1) - MID_START.y) < 4.5:
            continue
        if math.hypot(0.5 * (x0 + x1) - MID_END.x, 0.5 * (y0 + y1) - MID_END.y) < 16.0:
            continue
        dx, dy = x1 - x0, y1 - y0
        ln = math.hypot(dx, dy)
        if ln < 1e-4:
            continue
        tx, ty = dx / ln, dy / ln
        nx, ny = -ty, tx
        quad = [
            (x0 - 0.4 * tx - road_hw * nx, y0 - 0.4 * ty - road_hw * ny),
            (x1 + 0.4 * tx - road_hw * nx, y1 + 0.4 * ty - road_hw * ny),
            (x1 + 0.4 * tx + road_hw * nx, y1 + 0.4 * ty + road_hw * ny),
            (x0 - 0.4 * tx + road_hw * nx, y0 - 0.4 * ty + road_hw * ny),
        ]
        cid += 1
        add_prism_obj_to_col(cut_col, f"BC_{cid}", quad, H_BASE - 0.50, H_BASE + 0.8)

    # Internal space-divider grooves on the 3 shared octagon edges
    for i in range(3):
        ca, cb = CENTERS_LOCAL[i], CENTERS_LOCAL[i + 1]
        mid = 0.5 * (ca + cb)
        u = (cb - ca).normalized()
        v = Vector((-u.y, u.x, 0.0))
        for sgn in (-1.0, +1.0):
            pa = mid + v * (sgn * 9.0)
            pb = mid + v * (sgn * (EDGE_LEN * 0.5 - 0.4))
            hw = 0.65
            quad = [
                (pa.x - hw * u.x, pa.y - hw * u.y),
                (pb.x - hw * u.x, pb.y - hw * u.y),
                (pb.x + hw * u.x, pb.y + hw * u.y),
                (pa.x + hw * u.x, pa.y + hw * u.y),
            ]
            cid += 1
            add_prism_obj_to_col(cut_col, f"BC_{cid}", quad, H_BASE - 0.60, H_BASE + 0.8)

    # Fairy-light recessed halo dishes (R = 2.75 mm, floor Z = 3.45 mm) so blue gems pop!
    for s_idx, count in enumerate(lights):
        if count == 0:
            continue
        c = CENTERS_LOCAL[s_idx]
        base_ang = math.radians(-35.0) if s_idx == 0 else math.radians(-90.0)
        spread = math.radians(12.5)
        for k in range(count):
            ang = base_ang + (k - 0.5 * (count - 1)) * spread
            gx = c.x + 28.5 * math.cos(ang)
            gy = c.y + 28.5 * math.sin(ang)
            cid += 1
            add_prism_obj_to_col(cut_col, f"BC_{cid}", circle_poly_2d(gx, gy, 2.75, segs=18), H_BASE - 0.55, H_BASE + 0.8)

    # Underside tally bars (1..4) recessed 0.65 mm on bottom of C2
    c2 = CENTERS_LOCAL[2]
    bar_spacing = 4.4
    start_x = c2.x - 0.5 * (tile_idx - 1) * bar_spacing
    for b in range(tile_idx):
        bx = start_x + b * bar_spacing
        quad = [(bx - 1.15, c2.y - 6.5), (bx + 1.15, c2.y - 6.5), (bx + 1.15, c2.y + 6.5), (bx - 1.15, c2.y + 6.5)]
        cid += 1
        add_prism_obj_to_col(cut_col, f"BC_{cid}", quad, -0.5, 0.65)

    apply_bool_collection(base_obj, cut_col, operation="DIFFERENCE", solver="MANIFOLD")
    delete_collection_and_objects(cut_col)

    # --- STEP B: Union Beveled Voronoi Cobblestones (Top Z = 4.000 mm strictly!) ---
    stone_col = bpy.data.collections.new(f"VoronoiStones_{tile_idx}")
    bpy.context.scene.collection.children.link(stone_col)
    sid = 0

    for s_idx, c in enumerate(CENTERS_LOCAL):
        cells = generate_voronoi_stones_in_circle(c.x, c.y, radius=24.85, rng=rng, min_dist=5.5, mortar_half=0.44)
        for poly in cells:
            sid += 1
            add_prism_obj_to_col(stone_col, f"VS_{sid}", poly, H_BASE - 0.65, H_BASE, top_inset=0.22)

    # Add flagstone stepping-stones along the road segments between plazas!
    for i in range(0, len(spine) - 1, 2):
        x0, y0 = spine[i]
        x1, y1 = spine[min(i + 2, len(spine) - 1)]
        mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        if min(math.hypot(mx - c.x, my - c.y) for c in CENTERS_LOCAL) < 25.9:
            continue
        if math.hypot(mx - MID_START.x, my - MID_START.y) < 6.0 or math.hypot(mx - MID_END.x, my - MID_END.y) < 17.5:
            continue
        dx, dy = x1 - x0, y1 - y0
        ln = math.hypot(dx, dy)
        if ln < 1e-4:
            continue
        tx, ty = dx / ln, dy / ln
        nx, ny = -ty, tx
        # Two staggered flagstones across the road width
        for side, w_in, w_out in [(-1, 0.4, 7.6), (+1, 0.4, 7.6)]:
            slen = rng.uniform(2.1, 2.7)
            quad = [
                (mx - slen * tx + side * w_in * nx, my - slen * ty + side * w_in * ny),
                (mx + slen * tx + side * w_in * nx, my + slen * ty + side * w_in * ny),
                (mx + slen * tx + side * w_out * nx, my + slen * ty + side * w_out * ny),
                (mx - slen * tx + side * w_out * nx, my - slen * ty + side * w_out * ny),
            ]
            sid += 1
            add_prism_obj_to_col(stone_col, f"RS_{sid}", quad, H_BASE - 0.65, H_BASE, top_inset=0.20)

    apply_bool_collection(base_obj, stone_col, operation="UNION", solver="MANIFOLD")
    delete_collection_and_objects(stone_col)


# ---------------------------------------------------------------------------
# Rich Low-Profile Biome Edge Scenery & Fairy-Light Crystals (R >= 26.8 mm!)
# ---------------------------------------------------------------------------
def add_cone_frustum(bm, cx, cy, z0, z1, r0, r1, segs=8, phase=0.0):
    bv = [bm.verts.new((cx + r0 * math.cos(phase + 2 * math.pi * k / segs), cy + r0 * math.sin(phase + 2 * math.pi * k / segs), z0)) for k in range(segs)]
    tv = [bm.verts.new((cx + r1 * math.cos(phase + 2 * math.pi * k / segs), cy + r1 * math.sin(phase + 2 * math.pi * k / segs), z1)) for k in range(segs)]
    bm.faces.new(list(reversed(bv)))
    bm.faces.new(tv)
    for k in range(segs):
        j = (k + 1) % segs
        bm.faces.new([bv[k], bv[j], tv[j], tv[k]])


def add_rock_mound(bm, cx, cy, z0, height, rad, rng, segs=6):
    pts_b, pts_t = [], []
    phase = rng.uniform(0, math.pi)
    px_off, py_off = rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4)
    for k in range(segs):
        ang = phase + 2.0 * math.pi * k / segs
        jit = rng.uniform(0.80, 1.18)
        rb = rad * jit
        rt = rad * 0.32 * jit
        pts_b.append(bm.verts.new((cx + rb * math.cos(ang), cy + rb * math.sin(ang), z0)))
        pts_t.append(bm.verts.new((cx + px_off + rt * math.cos(ang), cy + py_off + rt * math.sin(ang), z0 + height)))
    bm.faces.new(list(reversed(pts_b)))
    bm.faces.new(pts_t)
    for k in range(segs):
        j = (k + 1) % segs
        bm.faces.new([pts_b[k], pts_b[j], pts_t[j], pts_t[k]])


def add_ruin_block(bm, cx, cy, ang, length, width, height):
    ca, sa = math.cos(ang), math.sin(ang)
    hl, hw = length * 0.5, width * 0.5
    corners = [(-hl, -hw), (+hl, -hw), (+hl, +hw), (-hl, +hw)]
    bv, tv = [], []
    for lx, ly in corners:
        bv.append(bm.verts.new((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, H_BASE - 0.35)))
        tv.append(bm.verts.new((cx + (lx * 0.84) * ca - (ly * 0.84) * sa, cy + (lx * 0.84) * sa + (ly * 0.84) * ca, H_BASE + height)))
    bm.faces.new(list(reversed(bv)))
    bm.faces.new(tv)
    for k in range(4):
        j = (k + 1) % 4
        bm.faces.new([bv[k], bv[j], tv[j], tv[k]])


def point_inside_scenery_zone(x, y, min_tower_r=27.2, oct_margin=2.2, avoid_lights=None):
    for c in CENTERS_LOCAL:
        if math.hypot(x - c.x, y - c.y) < min_tower_r:
            return False
    if math.hypot(x - MID_START.x, y - MID_START.y) < 12.0:
        return False
    if math.hypot(x - MID_END.x, y - MID_END.y) < 15.0:
        return False
    # Stay off the road near internal shared edges
    for i in range(3):
        mid = 0.5 * (CENTERS_LOCAL[i] + CENTERS_LOCAL[i + 1])
        if math.hypot(x - mid.x, y - mid.y) < 11.5:
            return False
    if avoid_lights:
        for lx, ly in avoid_lights:
            if math.hypot(x - lx, y - ly) < 5.2:
                return False
    half_flat = W * 0.5 - oct_margin
    for c in CENTERS_LOCAL:
        dx, dy = abs(x - c.x), abs(y - c.y)
        if dx <= half_flat and dy <= half_flat and (dx + dy) / S2 <= half_flat:
            return True
    return False


def build_tile_relief_collection(tile_idx: int):
    col = bpy.data.collections.new(f"ReliefCol_{tile_idx}")
    bpy.context.scene.collection.children.link(col)
    light_table = {1: [0, 3, 3, 3], 2: [2, 2, 2, 1], 3: [1, 1, 0, 0], 4: [0, 0, 0, 0]}
    lights = light_table[tile_idx]
    rng = random.Random(500 + tile_idx * 91)
    rc = 0
    light_coords = []

    def emit_cone(cx, cy, z0, z1, r0, r1, segs=8, phase=0.0):
        nonlocal rc
        rc += 1
        bm = bmesh.new()
        add_cone_frustum(bm, cx, cy, z0, z1, r0, r1, segs=segs, phase=phase)
        add_bm_obj_to_col(col, f"RL_{tile_idx}_{rc}", bm)

    def emit_rock(cx, cy, z0, height, rad, segs=6):
        nonlocal rc
        rc += 1
        bm = bmesh.new()
        add_rock_mound(bm, cx, cy, z0, height, rad, rng, segs=segs)
        add_bm_obj_to_col(col, f"RL_{tile_idx}_{rc}", bm)

    def emit_block(cx, cy, ang, length, width, height):
        nonlocal rc
        rc += 1
        bm = bmesh.new()
        add_ruin_block(bm, cx, cy, ang, length, width, height)
        add_bm_obj_to_col(col, f"RL_{tile_idx}_{rc}", bm)

    # 1. Sculpt fairy-light arcane crystals rising from the Z=3.45 recessed halo dishes!
    for s_idx, count in enumerate(lights):
        if count == 0:
            continue
        c = CENTERS_LOCAL[s_idx]
        base_ang = math.radians(-35.0) if s_idx == 0 else math.radians(-90.0)
        spread = math.radians(12.5)
        for k in range(count):
            ang = base_ang + (k - 0.5 * (count - 1)) * spread
            gx = c.x + 28.5 * math.cos(ang)
            gy = c.y + 28.5 * math.sin(ang)
            light_coords.append((gx, gy))
            emit_cone(gx, gy, H_BASE - 0.7, H_BASE + 1.25, 1.95, 0.35, segs=6, phase=ang)

    # 2. Rich Biome Border Scenery (in the 27.2..35.0 mm outer & corner wedges!)
    if tile_idx == 1:
        # Space 0 = Ravenskeep's starting space: unmistakable ring of crenellated ruined castle walls!
        c0 = CENTERS_LOCAL[0]
        for deg in [-102, -78, -54, -28, -4, 18, 74, 98, 122, 146, 170, -165]:
            rad = math.radians(deg)
            rx = c0.x + 28.8 * math.cos(rad)
            ry = c0.y + 28.8 * math.sin(rad)
            if point_inside_scenery_zone(rx, ry, min_tower_r=27.2, oct_margin=1.8, avoid_lights=light_coords):
                emit_block(rx, ry, rad + math.pi / 2.0, rng.uniform(5.0, 6.6), 3.3, rng.uniform(1.6, 2.8))

        # Spaces 1..3 = Coastal shore: scalloped wave crests inside water terrace + coastal cliff rocks!
        for s_idx in [1, 2, 3]:
            c = CENTERS_LOCAL[s_idx]
            # Wave crests inside the northern water basin (y ~ 30.8 and 32.8)
            for wx_off in [-9.0, -3.0, +3.0, +9.0]:
                emit_block(c.x + wx_off, c.y + 31.4, math.radians(8), 4.8, 1.3, 0.25)
            # Shore cliff boulders in the corners
            for deg in [48, 62, 118, 132, -55, -125]:
                rad = math.radians(deg)
                for dist in [28.8, 31.8]:
                    rx = c.x + dist * math.cos(rad)
                    ry = c.y + dist * math.sin(rad)
                    if point_inside_scenery_zone(rx, ry, min_tower_r=27.4, oct_margin=2.4, avoid_lights=light_coords):
                        emit_rock(rx, ry, H_BASE - 0.35, rng.uniform(1.3, 2.3), rng.uniform(2.5, 3.6))

    elif tile_idx == 2:
        # Whispering Pine Forest: lush clusters of 3-tier evergreens & mossy forest boulders!
        for s_idx, c in enumerate(CENTERS_LOCAL):
            for deg in range(15, 360, 22):
                rad = math.radians(deg + rng.uniform(-5, 5))
                for dist in [29.8, 32.5]:
                    px = c.x + dist * math.cos(rad)
                    py = c.y + dist * math.sin(rad)
                    if point_inside_scenery_zone(px, py, min_tower_r=29.5, oct_margin=2.6, avoid_lights=light_coords):
                        sc = rng.uniform(0.82, 1.02)
                        emit_cone(px, py, H_BASE - 0.35, H_BASE + 1.25 * sc, 2.95 * sc, 1.35 * sc, segs=7)
                        emit_cone(px, py, H_BASE + 0.85 * sc, H_BASE + 2.15 * sc, 2.35 * sc, 0.80 * sc, segs=7, phase=0.35)
                        emit_cone(px, py, H_BASE + 1.75 * sc, H_BASE + 2.85 * sc, 1.65 * sc, 0.28 * sc, segs=7, phase=0.7)

    elif tile_idx == 3:
        # Golden Farmland: crisp diagonal plowed wheat furrows, dry-stone field walls & domed haystacks!
        for s_idx in [1, 2, 3]:
            c = CENTERS_LOCAL[s_idx]
            # Bold diagonal plowed furrows across outer (+Y) fields
            for row in range(-6, 7):
                fx = c.x + row * 3.4
                for fy_off in [28.6, 31.2]:
                    fy = c.y + fy_off
                    if point_inside_scenery_zone(fx, fy, min_tower_r=27.2, oct_margin=2.2, avoid_lights=light_coords):
                        emit_block(fx, fy, math.radians(62), 4.6, 1.55, 0.95)
            # Domed haystacks & stone farm walls on inner/corner wedges
            for deg, is_hay in [(48, True), (132, True), (-52, False), (-128, True), (-72, False), (-108, False)]:
                rad = math.radians(deg)
                hx = c.x + 30.2 * math.cos(rad)
                hy = c.y + 30.2 * math.sin(rad)
                if point_inside_scenery_zone(hx, hy, min_tower_r=27.5, oct_margin=2.8, avoid_lights=light_coords):
                    if is_hay:
                        emit_cone(hx, hy, H_BASE - 0.35, H_BASE + 1.4, 3.3, 2.4, segs=10)
                        emit_cone(hx, hy, H_BASE + 1.1, H_BASE + 2.35, 2.5, 0.6, segs=10)
                    else:
                        emit_block(hx, hy, rad + math.pi / 2.0, 5.2, 2.2, 1.35)
        c0 = CENTERS_LOCAL[0]
        for deg in [85, 115, 145, 172, -75, -102]:
            rad = math.radians(deg)
            hx = c0.x + 29.8 * math.cos(rad)
            hy = c0.y + 29.8 * math.sin(rad)
            if point_inside_scenery_zone(hx, hy, min_tower_r=27.4, oct_margin=2.6, avoid_lights=light_coords):
                emit_cone(hx, hy, H_BASE - 0.35, H_BASE + 2.1, 3.1, 0.7, segs=10)

    elif tile_idx == 4:
        # Snowy Mountain Pass: dramatic clustered faceted alpine crags & snow ridges!
        for s_idx, c in enumerate(CENTERS_LOCAL):
            for deg in range(10, 360, 20):
                rad = math.radians(deg + rng.uniform(-5, 5))
                for dist in [28.6, 31.8]:
                    mx = c.x + dist * math.cos(rad)
                    my = c.y + dist * math.sin(rad)
                    if point_inside_scenery_zone(mx, my, min_tower_r=27.4, oct_margin=2.6, avoid_lights=light_coords):
                        emit_rock(mx, my, H_BASE - 0.35, rng.uniform(1.6, 2.95), rng.uniform(3.0, 4.3), segs=5)

    return col


# ---------------------------------------------------------------------------
# Full Single-Tile Builder
# ---------------------------------------------------------------------------
def build_single_tile(tile_idx: int, raven_cutter_template):
    tile_names = {
        1: "Tile_1_Ravenskeep_Coast",
        2: "Tile_2_Whispering_Forest",
        3: "Tile_3_Golden_Farmland",
        4: "Tile_4_Mountain_Pass",
    }
    name = tile_names[tile_idx]

    # 1. Union the 4 regular octagons
    base_obj = make_prism_from_2d_poly(
        f"{name}_Oct0", regular_octagon_2d(CENTERS_LOCAL[0].x, CENTERS_LOCAL[0].y), 0.0, H_BASE, bevel_bottom=0.45
    )
    for i in range(1, 4):
        oct_i = make_prism_from_2d_poly(
            f"{name}_Oct{i}", regular_octagon_2d(CENTERS_LOCAL[i].x, CENTERS_LOCAL[i].y), 0.0, H_BASE, bevel_bottom=0.45
        )
        apply_bool(base_obj, oct_i, operation="UNION", solver="MANIFOLD")
        delete_obj(oct_i)

    # 2. Male puzzle tab on C0's start joint edge
    male_tab = make_prism_from_2d_poly(
        f"{name}_MaleTab", make_puzzle_key_2d(MID_START, N_START, clearance=0.0), 0.0, H_BASE, bevel_bottom=0.45
    )
    apply_bool(base_obj, male_tab, operation="UNION", solver="MANIFOLD")
    delete_obj(male_tab)

    # 3. Recessed mortar basins + flat-topped Voronoi cobblestones (matching Bumpaneer's towers!)
    build_recesses_and_voronoi_stones(base_obj, tile_idx)

    # 4. Cut exact Raven figurine pocket at C0 (overrides Voronoi stones inside the raven silhouette!)
    raven_cut = link_obj(f"{name}_RavenCut", raven_cutter_template.data.copy())
    rot_mat = Matrix.Rotation(math.radians(-45.0), 4, "Z")
    for v in raven_cut.data.vertices:
        co = rot_mat @ Vector((v.co.x, v.co.y, 0.0))
        v.co.x = co.x + CENTERS_LOCAL[0].x
        v.co.y = co.y + CENTERS_LOCAL[0].y
    raven_cut.data.update()
    apply_bool(base_obj, raven_cut, operation="DIFFERENCE", solver="MANIFOLD")
    delete_obj(raven_cut)

    # 5. Coastal recessed water terrace on Tile 1 outer (+Y) shore (strictly outside R = 28.5 mm)
    if tile_idx == 1:
        water_pts = [(-16.0, 29.2), (2.0 * W + 16.0, 29.2), (2.0 * W + 16.0, 35.2), (-16.0, 35.2)]
        water_cut = make_prism_from_2d_poly("WaterCut", water_pts, H_BASE - 0.70, H_BASE + 1.0)
        mask_obj = make_prism_from_2d_poly(
            "WaterMask1", regular_octagon_2d(CENTERS_LOCAL[1].x, CENTERS_LOCAL[1].y, radius_shrink=2.4), H_BASE - 1.0, H_BASE + 2.0
        )
        for si in (2, 3):
            m_i = make_prism_from_2d_poly(
                f"WaterMask{si}", regular_octagon_2d(CENTERS_LOCAL[si].x, CENTERS_LOCAL[si].y, radius_shrink=2.4), H_BASE - 1.0, H_BASE + 2.0
            )
            apply_bool(mask_obj, m_i, operation="UNION", solver="MANIFOLD")
            delete_obj(m_i)
        apply_bool(water_cut, mask_obj, operation="INTERSECT", solver="MANIFOLD")
        delete_obj(mask_obj)
        apply_bool(base_obj, water_cut, operation="DIFFERENCE", solver="MANIFOLD")
        delete_obj(water_cut)

    # 6. Union rich low-profile biome edge scenery & fairy-light crystals
    relief_col = build_tile_relief_collection(tile_idx)
    apply_bool_collection(base_obj, relief_col, operation="UNION", solver="MANIFOLD")
    delete_collection_and_objects(relief_col)

    # 7. Cut female puzzle socket + 0.12 mm seam trim LAST so nothing ever intrudes into the socket!
    female_cut = make_prism_from_2d_poly(
        f"{name}_FemaleCut", make_puzzle_key_2d(MID_END, -N_END, clearance=0.22), -1.0, H_BASE + 3.0
    )
    apply_bool(base_obj, female_cut, operation="DIFFERENCE", solver="MANIFOLD")
    delete_obj(female_cut)

    t_end = Vector((-N_END.y, N_END.x, 0.0))
    seam_pts = [
        ((MID_END - N_END * 0.12 - t_end * 16.0).x, (MID_END - N_END * 0.12 - t_end * 16.0).y),
        ((MID_END + N_END * 2.0 - t_end * 16.0).x, (MID_END + N_END * 2.0 - t_end * 16.0).y),
        ((MID_END + N_END * 2.0 + t_end * 16.0).x, (MID_END + N_END * 2.0 + t_end * 16.0).y),
        ((MID_END - N_END * 0.12 + t_end * 16.0).x, (MID_END - N_END * 0.12 + t_end * 16.0).y),
    ]
    seam_cut = make_prism_from_2d_poly(f"{name}_SeamCut", seam_pts, -1.0, H_BASE + 3.0)
    apply_bool(base_obj, seam_cut, operation="DIFFERENCE", solver="MANIFOLD")
    delete_obj(seam_cut)

    base_obj.name = name
    base_obj.data.name = name

    # Verify watertight manifold & flat tower pad!
    bm = bmesh.new()
    bm.from_mesh(base_obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    non_man = [e for e in bm.edges if not e.is_manifold]
    bm.to_mesh(base_obj.data)
    bm.free()

    max_pad_z = 0.0
    for v in base_obj.data.vertices:
        for c in CENTERS_LOCAL:
            if math.hypot(v.co.x - c.x, v.co.y - c.y) <= 26.2:
                if v.co.z > max_pad_z:
                    max_pad_z = v.co.z

    xs = [v.co.x for v in base_obj.data.vertices]
    ys = [v.co.y for v in base_obj.data.vertices]
    zs = [v.co.z for v in base_obj.data.vertices]
    print(
        f"[{name}] verts={len(base_obj.data.vertices)} faces={len(base_obj.data.polygons)} "
        f"non_manifold={len(non_man)} | bbox=({max(xs)-min(xs):.2f} x {max(ys)-min(ys):.2f} x {max(zs)-min(zs):.2f} mm) "
        f"| max_tower_pad_Z={max_pad_z:.3f} mm"
    )
    return base_obj


def export_single_obj_stl(obj, filepath, center_xy=True, rotate_z_deg=0.0):
    copy_mesh = obj.data.copy()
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

    tmp_obj = link_obj("ExportTmp", copy_mesh)
    bpy.ops.object.select_all(action="DESELECT")
    tmp_obj.select_set(True)
    bpy.context.view_layer.objects.active = tmp_obj
    bpy.ops.wm.stl_export(filepath=filepath, export_selected_objects=True)
    ex_x = max(v.co.x for v in copy_mesh.vertices) - min(v.co.x for v in copy_mesh.vertices)
    ex_y = max(v.co.y for v in copy_mesh.vertices) - min(v.co.y for v in copy_mesh.vertices)
    print(f"  -> Exported {os.path.basename(filepath)} (print footprint: {ex_x:.1f} x {ex_y:.1f} mm)")
    delete_obj(tmp_obj)


def export_raven_inserts():
    raw_mesh = load_raven_insert_mesh()
    zmin = min(v.co.z for v in raw_mesh.vertices)
    for v in raw_mesh.vertices:
        v.co.z -= zmin
    raw_mesh.update()
    single = link_obj("Raven_Insert_Token", raw_mesh)
    export_single_obj_stl(single, os.path.join(STL_DIR, "Raven_Insert_Token.stl"))

    bm = bmesh.new()
    for ox, oy in [(-17.0, -15.0), (+17.0, -15.0), (-17.0, +15.0), (+17.0, +15.0)]:
        b2 = bmesh.new()
        b2.from_mesh(raw_mesh)
        for v in b2.verts:
            v.co.x += ox
            v.co.y += oy
        m_tmp = bpy.data.meshes.new("TmpR")
        b2.to_mesh(m_tmp)
        b2.free()
        bm.from_mesh(m_tmp)
        bpy.data.meshes.remove(m_tmp)
    set_mesh = bpy.data.meshes.new("Raven_Inserts_4x_Set")
    bm.to_mesh(set_mesh)
    bm.free()
    set_obj = link_obj("Raven_Inserts_4x_Set", set_mesh)
    export_single_obj_stl(set_obj, os.path.join(STL_DIR, "Raven_Inserts_4x_Set.stl"))
    delete_obj(set_obj)
    delete_obj(single)


def main():
    clear_scene()
    print("=== Building Raven Pocket Cutter (Minkowski +0.23mm) ===")
    raven_cutter = build_raven_pocket_cutter(clearance_xy=0.23, pocket_depth=0.70)

    tiles = []
    for idx in (1, 2, 3, 4):
        t_obj = build_single_tile(idx, raven_cutter)
        export_single_obj_stl(t_obj, os.path.join(STL_DIR, f"{t_obj.name}.stl"), center_xy=True, rotate_z_deg=-47.0)
        tiles.append(t_obj)

    delete_obj(raven_cutter)
    export_raven_inserts()

    y_top = (1.0 + S2) * W
    for idx, t_obj in enumerate(tiles):
        mat_t1 = Matrix.Translation(Vector((-W, y_top, 0.0)))
        mat_rot = Matrix.Rotation(-idx * (math.pi / 2.0), 4, "Z")
        t_obj.matrix_world = mat_rot @ mat_t1

    blend_path = os.path.join(BLEND_DIR, "wandering_towers_tiles.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Saved Blender scene: {blend_path}")


if __name__ == "__main__":
    main()
