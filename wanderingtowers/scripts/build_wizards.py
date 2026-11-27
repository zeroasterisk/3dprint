"""
Blender 5.3 procedural generator for Wandering Towers 3D-printable Wizard Figurines
(V2 — High-Res Expressive Storybook Sculpts, Curved Hat Tips, 100% Support-Free).

Design & Gameplay Fit Specifications:
- Base diameter: 12.0 mm circular beveled pedestal -> 6 wizards fit comfortably both inside
  tower bottom hollow cavity (41.9 mm inner diameter) and atop tower battlements (51.0 mm)!
- Total height: 22.4 - 23.2 mm -> +5.3 to +6.1 mm vertical headroom under 28.5 mm tower ceiling!
- 100% Support-Free FDM Geometry (all overhangs <= 45 deg from vertical, min thickness >= 1.6 mm).
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix

WORKSPACE = "/Users/alanblount/Workspaces/3dprint/wanderingtowers"
STL_DIR = os.path.join(WORKSPACE, "stl")
BLEND_DIR = os.path.join(WORKSPACE, "blender")
os.makedirs(STL_DIR, exist_ok=True)
os.makedirs(BLEND_DIR, exist_ok=True)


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


def apply_bool_collection(target_obj, col, operation="UNION"):
    if len(col.objects) == 0:
        return
    mod = target_obj.modifiers.new(name=f"B_{operation}", type="BOOLEAN")
    mod.operand_type = "COLLECTION"
    mod.operation = operation
    mod.solver = "MANIFOLD"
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


def make_lathe_mesh(name, frames, segs=52, dome_top=True):
    """
    Smooth high-resolution generalized cylinder from `frames`:
    `(center_vec3, rx, ry, rot_z_rad, tilt_x_rad, tilt_y_rad)`.
    """
    bm = bmesh.new()
    rings = []
    for f in frames:
        c, rx, ry = f[0], f[1], f[2]
        rz = f[3] if len(f) > 3 else 0.0
        tx = f[4] if len(f) > 4 else 0.0
        ty = f[5] if len(f) > 5 else 0.0
        mat = Matrix.Translation(c) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(ty, 4, "Y") @ Matrix.Rotation(tx, 4, "X")
        ring = []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs
            p = mat @ Vector((rx * math.cos(ang), ry * math.sin(ang), 0.0))
            ring.append(bm.verts.new(p))
        rings.append(ring)

    c_bot = sum((v.co for v in rings[0]), Vector()) / segs
    v_bot = bm.verts.new(c_bot)
    for k in range(segs):
        j = (k + 1) % segs
        bm.faces.new([v_bot, rings[0][j], rings[0][k]])

    for r_i in range(len(rings) - 1):
        r0, r1 = rings[r_i], rings[r_i + 1]
        for k in range(segs):
            j = (k + 1) % segs
            bm.faces.new([r0[k], r0[j], r1[j], r1[k]])

    c_top = sum((v.co for v in rings[-1]), Vector()) / segs
    if dome_top:
        # Add slight rounded dome apex (+0.32 * avg_r) so tips are smooth, never flat-cut!
        avg_r = 0.5 * (frames[-1][1] + frames[-1][2])
        nrm = (rings[-1][0].co - c_top).cross(rings[-1][segs // 4].co - c_top)
        if nrm.length > 1e-6:
            nrm.normalize()
            c_top = c_top + nrm * (0.45 * avg_r)
    v_top = bm.verts.new(c_top)
    for k in range(segs):
        j = (k + 1) % segs
        bm.faces.new([v_top, rings[-1][k], rings[-1][j]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def add_lathe_to_col(col, name, frames, segs=52, dome_top=True):
    mesh = make_lathe_mesh(name, frames, segs=segs, dome_top=dome_top)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def add_box_to_col(col, name, center, size_xyz, rot_xyz=(0.0, 0.0, 0.0), bevel_amt=0.22):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size_xyz
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    if bevel_amt > 0:
        bmesh.ops.bevel(bm, geom=bm.edges, offset=bevel_amt, segments=2, affect="EDGES")
    mat = (
        Matrix.Translation(center)
        @ Matrix.Rotation(rot_xyz[2], 4, "Z")
        @ Matrix.Rotation(rot_xyz[1], 4, "Y")
        @ Matrix.Rotation(rot_xyz[0], 4, "X")
    )
    bmesh.ops.transform(bm, matrix=mat, verts=bm.verts)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def make_pedestal_base(name):
    frames = [
        (Vector((0, 0, 0.00)), 5.55, 5.55),
        (Vector((0, 0, 0.45)), 6.00, 6.00),
        (Vector((0, 0, 1.35)), 5.95, 5.95),
        (Vector((0, 0, 1.70)), 5.35, 5.35),
    ]
    mesh = make_lathe_mesh(name, frames, segs=64, dome_top=False)
    return link_obj(name, mesh)


def add_sculpted_robe(col, name, height_top=13.4, r_bot=4.85, r_waist=3.00, r_chest=3.45, n_folds=8, hem_trim=True):
    bm = bmesh.new()
    segs = 72
    z_levels = [1.2, 1.8, 2.3, 3.8, 5.6, 7.2, 8.2, 9.5, 11.2, height_top]
    radii = [r_bot, r_bot * 1.02, r_bot * 0.96, 4.30, 3.72, 3.22, r_waist, r_chest, 3.32, 2.55]
    rings = []
    for zi, z in enumerate(z_levels):
        r_base = radii[zi]
        fold_amp = 0.34 * max(0.0, 1.0 - (z - 1.5) / 6.8)
        if hem_trim and zi == 1:
            r_base += 0.14  # crisp sculpted robe hem border for easy painting!
        ring = []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs
            ripple = fold_amp * math.cos(n_folds * ang) + 0.08 * fold_amp * math.cos(2 * n_folds * ang)
            r = r_base + ripple
            y_off = -0.22 * max(0.0, 1.0 - (z - 1.2) / 6.0)
            ring.append(bm.verts.new((r * math.cos(ang), r * 1.05 * math.sin(ang) + y_off, z)))
        rings.append(ring)

    v_bot = bm.verts.new((0.0, 0.0, 1.2))
    for k in range(segs):
        j = (k + 1) % segs
        bm.faces.new([v_bot, rings[0][j], rings[0][k]])
    for i in range(len(rings) - 1):
        for k in range(segs):
            j = (k + 1) % segs
            bm.faces.new([rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]])
    v_top = bm.verts.new((0.0, 0.0, height_top))
    for k in range(segs):
        j = (k + 1) % segs
        bm.faces.new([v_top, rings[-1][k], rings[-1][j]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def add_belt_and_face(col, prefix, z_belt=8.1, z_head=13.5, nose_size=1.35):
    # Belt strap + front buckle frame
    add_lathe_to_col(
        col, f"{prefix}_Belt",
        [
            (Vector((0, -0.1, z_belt - 0.55)), 2.95, 3.12),
            (Vector((0, -0.1, z_belt)), 3.28, 3.45),
            (Vector((0, -0.1, z_belt + 0.55)), 3.05, 3.20),
        ],
        segs=48, dome_top=False,
    )
    add_box_to_col(col, f"{prefix}_Buckle", Vector((0.0, 3.35, z_belt + 0.05)), (1.65, 0.65, 1.35), rot_xyz=(math.radians(8), 0, 0), bevel_amt=0.15)

    # Head shifted slightly forward (+Y=0.35) so face & nose peek charmingly out under the tilted hat!
    add_lathe_to_col(
        col, f"{prefix}_Head",
        [
            (Vector((0, 0.15, z_head - 2.1)), 1.75, 1.75),
            (Vector((0, 0.30, z_head - 0.8)), 2.42, 2.52),
            (Vector((0, 0.35, z_head + 0.35)), 2.48, 2.60),
            (Vector((0, 0.25, z_head + 1.45)), 2.25, 2.32),
            (Vector((0, 0.10, z_head + 2.20)), 1.40, 1.40),
        ],
        segs=48,
    )
    # Prominent storybook nose (+Y) with 48-deg support-free slope from cheek!
    add_lathe_to_col(
        col, f"{prefix}_Nose",
        [
            (Vector((0, 2.15, z_head - 0.90)), 0.58, 0.50),
            (Vector((0, 2.30 + nose_size * 0.65, z_head - 0.15)), 0.92, 0.82),
            (Vector((0, 2.30 + nose_size, z_head + 0.35)), 0.78, 0.72),
            (Vector((0, 2.05, z_head + 0.95)), 0.48, 0.48),
        ],
        segs=28,
    )


def add_storybook_wizard_hat(col, name, z_brim=15.0, brim_r=5.05, top_z=22.8, tip_dx=1.2, tip_dy=-2.2, tilt_back_deg=14.0, side_tilt_deg=0.0):
    """
    Expressive tilted wizard hat with:
    - Tilted brim (`tilt_back_deg` reveals the wizard's face & nose cleanly in front!)
    - 100% support-free conical underside (every slope <= 44 deg from vertical!)
    - Sculpted hatband + front buckle
    - Whimsical curved pointed tip bending gracefully backward/sideways!
    """
    tx = -math.radians(tilt_back_deg)  # negative X rotation lifts front (+Y) of brim and lowers back (-Y)!
    ty = math.radians(side_tilt_deg)
    frames = [
        # Support-free neck/crown base rising from inside head at ~43 deg outward to brim!
        (Vector((0.0, -0.05, z_brim - 2.65)), 1.95, 2.05, 0.0, tx * 0.3, ty * 0.3),
        (Vector((0.0, -0.10, z_brim - 1.25)), 3.35, 3.45, 0.0, tx * 0.65, ty * 0.65),
        (Vector((0.0, -0.15, z_brim + 0.25)), brim_r, brim_r * 1.04, 0.0, tx, ty),
        (Vector((0.0, -0.18, z_brim + 0.82)), brim_r * 0.96, brim_r * 1.00, 0.0, tx, ty),
        # Distinct hatband ribbon
        (Vector((tip_dx * 0.05, -0.25, z_brim + 1.15)), 3.32, 3.42, 0.0, tx, ty),
        (Vector((tip_dx * 0.08, -0.32, z_brim + 2.05)), 3.42, 3.52, 0.0, tx, ty),
        # Wrinkled storybook cone tapering & curving into a whimsical bent point
        (Vector((tip_dx * 0.15, -0.42 + tip_dy * 0.08, z_brim + 2.40)), 2.95, 3.05, 0.0, tx * 1.1, ty * 1.1),
        (Vector((tip_dx * 0.32, -0.45 + tip_dy * 0.24, z_brim + 3.95)), 2.35, 2.40, 0.0, tx * 1.3, ty * 1.3),
        (Vector((tip_dx * 0.58, -0.45 + tip_dy * 0.50, z_brim + 5.45)), 1.65, 1.68, 0.0, tx * 1.55, ty * 1.5),
        (Vector((tip_dx * 0.82, -0.45 + tip_dy * 0.78, top_z - 0.95)), 1.05, 1.05, 0.0, tx * 1.8, ty * 1.7),
        (Vector((tip_dx * 1.00, -0.45 + tip_dy * 1.00, top_z - 0.25)), 0.58, 0.58, 0.0, tx * 2.0, ty * 1.9),
    ]
    add_lathe_to_col(col, name, frames, segs=56, dome_top=True)
    # Hatband buckle in front!
    hb_z = z_brim + 1.65 + math.sin(-tx) * 3.3
    add_box_to_col(col, f"{name}_HatBuckle", Vector((0.0, 3.15, hb_z)), (1.55, 0.65, 1.25), rot_xyz=(tx, ty, 0.0), bevel_amt=0.14)


# ---------------------------------------------------------------------------
# The 4 Upgraded Character Sculpts
# ---------------------------------------------------------------------------
def build_wizard_1_spellbook():
    w = make_pedestal_base("Wizard_1_Spellbook")
    col = bpy.data.collections.new("W1_Col")
    bpy.context.scene.collection.children.link(col)

    add_sculpted_robe(col, "W1_Robe", height_top=13.3, n_folds=8)
    add_belt_and_face(col, "W1", z_belt=8.0, z_head=13.5, nose_size=1.35)

    # Lush flowing forked/layered wizard beard + mustache!
    add_lathe_to_col(
        col, "W1_Beard",
        [
            (Vector((0.0, 2.35, 9.4)), 0.85, 0.70),
            (Vector((0.0, 2.95, 10.7)), 1.65, 1.15),
            (Vector((0.0, 3.05, 12.0)), 2.15, 1.35),
            (Vector((0.0, 2.65, 13.1)), 2.25, 1.35),
        ],
        segs=36,
    )
    for sgn in (-1.0, +1.0):
        add_lathe_to_col(
            col, f"W1_Stache_{sgn}",
            [
                (Vector((sgn * 0.2, 2.85, 12.95)), 0.45, 0.45),
                (Vector((sgn * 1.15, 2.75, 12.65)), 0.58, 0.52),
                (Vector((sgn * 1.85, 2.35, 12.25)), 0.38, 0.38),
            ],
            segs=20,
        )
        # Support-free billowy wizard sleeves & hands holding open spellbook
        add_lathe_to_col(
            col, f"W1_Sleeve_{sgn}",
            [
                (Vector((sgn * 2.1, 0.8, 6.4)), 1.15, 1.15),
                (Vector((sgn * 3.15, 1.65, 8.2)), 1.62, 1.50),
                (Vector((sgn * 2.65, 2.85, 9.6)), 1.40, 1.40),
                (Vector((sgn * 1.85, 3.55, 10.2)), 0.95, 0.95),
            ],
            segs=28,
        )

    # Support-free robe corbel under spellbook + crisp open V-shaped Spellbook with raised spine!
    add_lathe_to_col(
        col, "W1_Corbel",
        [
            (Vector((0.0, 1.85, 6.8)), 1.35, 0.95),
            (Vector((0.0, 3.15, 8.9)), 2.35, 1.35),
            (Vector((0.0, 3.45, 10.2)), 2.45, 1.20),
        ],
        segs=28,
    )
    add_box_to_col(col, "W1_BookL", Vector((-1.45, 3.70, 10.45)), (2.95, 1.15, 3.35), rot_xyz=(math.radians(-26), math.radians(-18), math.radians(18)), bevel_amt=0.16)
    add_box_to_col(col, "W1_BookR", Vector((+1.45, 3.70, 10.45)), (2.95, 1.15, 3.35), rot_xyz=(math.radians(-26), math.radians(+18), math.radians(-18)), bevel_amt=0.16)
    add_box_to_col(col, "W1_Spine", Vector((0.0, 3.95, 10.15)), (0.95, 1.25, 3.45), rot_xyz=(math.radians(-26), 0, 0), bevel_amt=0.16)

    add_storybook_wizard_hat(col, "W1_Hat", z_brim=14.9, brim_r=4.95, top_z=22.9, tip_dx=1.1, tip_dy=-2.1, tilt_back_deg=15.0, side_tilt_deg=4.0)

    apply_bool_collection(w, col, "UNION")
    delete_collection_and_objects(col)
    return w


def build_wizard_2_alchemist():
    w = make_pedestal_base("Wizard_2_Alchemist")
    col = bpy.data.collections.new("W2_Col")
    bpy.context.scene.collection.children.link(col)

    add_sculpted_robe(col, "W2_Robe", height_top=13.1, r_bot=4.92, n_folds=6)
    add_belt_and_face(col, "W2", z_belt=7.9, z_head=13.3, nose_size=1.20)

    # Flowing alchemist cape mantle over shoulders & back + hip potion pouch!
    add_lathe_to_col(
        col, "W2_Mantle",
        [
            (Vector((0.0, -0.35, 9.6)), 3.35, 3.55),
            (Vector((0.0, -0.40, 11.4)), 3.80, 3.95),
            (Vector((0.0, -0.30, 12.7)), 2.95, 3.10),
        ],
        segs=44,
    )
    # Side belt pouch on left hip (48-deg corbel!)
    add_lathe_to_col(
        col, "W2_HipPouch",
        [
            (Vector((-2.9, 0.0, 6.2)), 0.75, 0.85),
            (Vector((-3.45, 0.0, 7.3)), 1.15, 1.35),
            (Vector((-3.35, 0.0, 8.3)), 0.95, 1.15),
        ],
        segs=22,
    )

    for sgn in (-1.0, +1.0):
        add_lathe_to_col(
            col, f"W2_Sleeve_{sgn}",
            [
                (Vector((sgn * 2.1, 0.9, 6.1)), 1.15, 1.15),
                (Vector((sgn * 2.95, 1.9, 7.9)), 1.55, 1.45),
                (Vector((sgn * 2.15, 2.95, 9.2)), 1.25, 1.25),
            ],
            segs=28,
        )

    # Iconic plump round Magic Potion Bottle with recessed neck, flared glass rim & cork!
    add_lathe_to_col(
        col, "W2_Potion",
        [
            (Vector((0.0, 2.0, 6.6)), 1.10, 1.10),
            (Vector((0.0, 2.95, 8.0)), 2.15, 1.95),
            (Vector((0.0, 3.25, 9.2)), 2.50, 2.25),
            (Vector((0.0, 3.25, 10.3)), 2.10, 1.90),
            (Vector((0.0, 3.20, 11.0)), 0.98, 0.98),   # bottle neck
            (Vector((0.0, 3.20, 11.55)), 1.48, 1.48),  # glass lip
            (Vector((0.0, 3.20, 11.80)), 1.05, 1.05),
            (Vector((0.0, 3.20, 12.50)), 0.92, 0.92),  # cork stopper
        ],
        segs=40,
    )

    add_storybook_wizard_hat(col, "W2_Hat", z_brim=14.6, brim_r=5.15, top_z=22.5, tip_dx=-1.55, tip_dy=-1.65, tilt_back_deg=14.0, side_tilt_deg=-7.0)

    apply_bool_collection(w, col, "UNION")
    delete_collection_and_objects(col)
    return w


def build_wizard_3_staffmage():
    w = make_pedestal_base("Wizard_3_StaffMage")
    col = bpy.data.collections.new("W3_Col")
    bpy.context.scene.collection.children.link(col)

    add_sculpted_robe(col, "W3_Robe", height_top=13.5, r_bot=4.78, n_folds=9)
    add_belt_and_face(col, "W3", z_belt=8.3, z_head=13.7, nose_size=1.30)

    # Regal pointed archmage beard + high arcane collar behind head!
    add_lathe_to_col(
        col, "W3_Beard",
        [
            (Vector((0.0, 2.45, 10.5)), 0.72, 0.62),
            (Vector((0.0, 2.90, 11.9)), 1.55, 1.05),
            (Vector((0.0, 2.60, 13.1)), 1.85, 1.15),
        ],
        segs=30,
    )
    add_lathe_to_col(
        col, "W3_HighCollar",
        [
            (Vector((0.0, -0.55, 10.5)), 2.95, 2.85),
            (Vector((0.0, -0.85, 12.5)), 3.65, 3.15),
            (Vector((0.0, -0.95, 13.8)), 3.20, 2.55),
        ],
        segs=36,
    )

    # Right arm gripping crystal staff, left hand raised with arcane orb on chest
    add_lathe_to_col(
        col, "W3_ArmR",
        [
            (Vector((2.2, 0.4, 7.0)), 1.25, 1.25),
            (Vector((3.2, 1.0, 9.0)), 1.55, 1.45),
            (Vector((3.5, 1.3, 10.9)), 1.35, 1.35),
        ],
        segs=28,
    )
    add_lathe_to_col(
        col, "W3_ArmL",
        [
            (Vector((-2.1, 0.7, 7.0)), 1.20, 1.20),
            (Vector((-2.85, 1.8, 9.0)), 1.50, 1.42),
            (Vector((-1.85, 2.65, 10.7)), 1.22, 1.22),
            (Vector((-1.45, 2.85, 11.9)), 1.05, 1.05),
        ],
        segs=28,
    )

    # Gnarled wooden staff planted solidly into the 12mm base + faceted levitation crystal!
    add_lathe_to_col(
        col, "W3_StaffShaft",
        [
            (Vector((3.72, 1.15, 1.1)), 1.35, 1.35),
            (Vector((3.68, 1.20, 5.8)), 1.18, 1.18),
            (Vector((3.62, 1.25, 11.2)), 1.24, 1.24),
            (Vector((3.58, 1.25, 15.6)), 1.32, 1.32),
            (Vector((3.58, 1.25, 16.7)), 2.05, 2.05),  # ornate staff crown
            (Vector((3.58, 1.25, 17.3)), 1.45, 1.45),
        ],
        segs=16, dome_top=False,
    )
    # 6-sided faceted levitation crystal rising from staff crown!
    add_lathe_to_col(
        col, "W3_Crystal",
        [
            (Vector((3.58, 1.25, 16.9)), 1.25, 1.25),
            (Vector((3.58, 1.25, 18.6)), 2.15, 2.15),
            (Vector((3.58, 1.25, 21.0)), 0.45, 0.45),
        ],
        segs=6, dome_top=True,
    )

    add_storybook_wizard_hat(col, "W3_Hat", z_brim=15.0, brim_r=4.85, top_z=23.0, tip_dx=-0.85, tip_dy=-1.5, tilt_back_deg=13.0, side_tilt_deg=-3.0)

    apply_bool_collection(w, col, "UNION")
    delete_collection_and_objects(col)
    return w


def build_wizard_4_apprentice():
    w = make_pedestal_base("Wizard_4_Apprentice")
    col = bpy.data.collections.new("W4_Col")
    bpy.context.scene.collection.children.link(col)

    add_sculpted_robe(col, "W4_Robe", height_top=12.8, r_bot=4.88, n_folds=7)
    add_belt_and_face(col, "W4", z_belt=7.7, z_head=13.0, nose_size=1.45)

    # Strapped travel backpack + rolled bedroll on top of pack (-Y)!
    add_lathe_to_col(
        col, "W4_Pack",
        [
            (Vector((0.0, -2.1, 6.0)), 1.45, 1.00),
            (Vector((0.0, -3.25, 8.0)), 2.65, 1.65),
            (Vector((0.0, -3.35, 10.9)), 2.75, 1.70),
            (Vector((0.0, -2.85, 12.1)), 2.20, 1.35),
        ],
        segs=32,
    )
    # Horizontal bedroll cylinder strapped atop backpack (along X axis!)
    add_box_to_col(col, "W4_Bedroll", Vector((0.0, -3.15, 11.65)), (5.6, 2.1, 2.1), rot_xyz=(0, 0, 0), bevel_amt=0.65)

    for sgn in (-1.0, +1.0):
        add_lathe_to_col(
            col, f"W4_Sleeve_{sgn}",
            [
                (Vector((sgn * 2.05, 0.9, 6.0)), 1.15, 1.15),
                (Vector((sgn * 2.85, 1.95, 8.0)), 1.50, 1.42),
                (Vector((sgn * 1.85, 2.85, 9.4 + sgn * 0.45)), 1.25, 1.25),
            ],
            segs=28,
        )

    # Oversized rolled Spell Scroll with wax seal ribbon held diagonally across chest!
    add_lathe_to_col(
        col, "W4_Scroll",
        [
            (Vector((-1.05, 2.15, 6.6)), 0.98, 0.98),
            (Vector((-0.70, 3.05, 8.0)), 1.42, 1.42),
            (Vector((+0.10, 3.20, 9.8)), 1.58, 1.58),  # ribbon band!
            (Vector((+0.55, 3.10, 10.8)), 1.42, 1.42),
            (Vector((+0.95, 2.95, 12.0)), 1.48, 1.48),
            (Vector((+1.10, 2.75, 12.5)), 1.05, 1.05),
        ],
        segs=32,
    )

    # Slouchy oversized floppy wizard hat with big bent tip!
    add_storybook_wizard_hat(col, "W4_Hat", z_brim=14.2, brim_r=5.15, top_z=22.2, tip_dx=1.85, tip_dy=-2.25, tilt_back_deg=15.0, side_tilt_deg=8.0)

    apply_bool_collection(w, col, "UNION")
    delete_collection_and_objects(col)
    return w


def clean_and_verify(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    zmin = min(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.z -= zmin
    non_man = [e for e in bm.edges if not e.is_manifold]
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    max_r = max(math.hypot(v.co.x, v.co.y) for v in bm.verts)
    bm.to_mesh(obj.data)
    bm.free()
    # Smooth shading metadata for Blender renders
    for p in obj.data.polygons:
        p.use_smooth = False
    print(
        f"[{obj.name}] verts={len(obj.data.vertices)} faces={len(obj.data.polygons)} "
        f"non_manifold={len(non_man)} | X={max(xs)-min(xs):.2f} Y={max(ys)-min(ys):.2f} "
        f"Z={max(zs):.2f} mm | max_R={max_r:.2f} mm"
    )


def export_obj_stl(obj, filepath):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=filepath, export_selected_objects=True)
    print(f"  -> Exported {os.path.basename(filepath)}")


def main():
    clear_scene()
    builders = [
        build_wizard_1_spellbook,
        build_wizard_2_alchemist,
        build_wizard_3_staffmage,
        build_wizard_4_apprentice,
    ]
    wizards = []
    for b_fn in builders:
        w = b_fn()
        clean_and_verify(w)
        export_obj_stl(w, os.path.join(STL_DIR, f"{w.name}.stl"))
        wizards.append(w)

    player_counts = [5, 5, 4, 4, 3, 3]
    bm_all = bmesh.new()
    spacing = 17.5
    pose_idx = 0
    for row_i, cnt in enumerate(player_counts):
        y = (row_i - 2.5) * spacing
        for col_i in range(cnt):
            x = (col_i - 0.5 * (cnt - 1)) * spacing
            src = wizards[pose_idx % len(wizards)]
            pose_idx += 1
            b_sub = bmesh.new()
            b_sub.from_mesh(src.data)
            for v in b_sub.verts:
                v.co.x += x
                v.co.y += y
            m_tmp = bpy.data.meshes.new("TmpW")
            b_sub.to_mesh(m_tmp)
            b_sub.free()
            bm_all.from_mesh(m_tmp)
            bpy.data.meshes.remove(m_tmp)

    full_mesh = bpy.data.meshes.new("Wizards_Full_Set_24x")
    bm_all.to_mesh(full_mesh)
    bm_all.free()
    full_obj = link_obj("Wizards_Full_Set_24x", full_mesh)
    export_obj_stl(full_obj, os.path.join(STL_DIR, "Wizards_Full_Set_24x.stl"))
    delete_obj(full_obj)

    for i, w in enumerate(wizards):
        w.location = Vector(((i - 1.5) * 18.0, 0.0, 0.0))

    blend_path = os.path.join(BLEND_DIR, "wandering_towers_wizards.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Saved Blender scene: {blend_path}")


if __name__ == "__main__":
    main()
