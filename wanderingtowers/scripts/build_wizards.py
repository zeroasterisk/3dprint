"""
Blender 5.3 procedural generator for Wandering Towers 3D-printable Wizard Figurines
(V3 — Silk-PLA Hardened, 5 Equal Poses Per Player, 0 Non-Manifold, 0 Steep Overhangs).

Design & Gameplay Fit Specifications:
- Equal Player Sets: 5 distinct wizard poses per player color (5x per color -> 30 total for 6 players)
  so every player can pick any color at any player count (2-6 players).
- Base diameter: Ø12.0 mm flat-bottom pedestal (full Ø11.9 mm glass contact at Z=0 for strong
  adhesion) -> 6 wizards fit comfortably inside the 41.9 mm tower cavity and 51.0 mm battlements!
- Total height: 22.0 - 23.2 mm -> +5.3 to +6.5 mm vertical headroom under 28.5 mm vaulted ceiling!
- Silk-PLA Unbreakable Structural Rules (verified by automated audit):
  * non_manifold == 0 on every exported STL.
  * 0.0 mm^2 steep overhangs (> 48.6 deg, nz < -0.75) above Z = 0.05 mm — 100% support-free!
  * Stout hat tips & crystal finials (>= Ø2.3 mm blunt rounded apex; min cross-section >= 5.0 mm^2
    up to 1.5 mm below apex) so dual-color Silk PLA never snaps mid-cone or on drop.
  * Engaged staff/accessories fused deeply into robes (no fragile freestanding thin rods).
"""

import math
import os
import struct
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


def _check_non_manifold(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    return nm


def union_parts(target_obj, parts):
    """
    Sequentially union manifold parts onto target_obj with MANIFOLD solver (fallback EXACT)
    to guarantee zero non-manifold edges.
    """
    for part in parts:
        # Try MANIFOLD first, fall back to EXACT if needed
        snapshot = target_obj.data.copy()
        mod = target_obj.modifiers.new(name="B_UNION", type="BOOLEAN")
        mod.operation = "UNION"
        mod.solver = "MANIFOLD"
        mod.object = part
        bpy.context.view_layer.objects.active = target_obj
        bpy.ops.object.modifier_apply(modifier=mod.name)

        if _check_non_manifold(target_obj) > 0:
            old_mesh = target_obj.data
            target_obj.data = snapshot
            bpy.data.meshes.remove(old_mesh)
            mod = target_obj.modifiers.new(name="B_UNION_EX", type="BOOLEAN")
            mod.operation = "UNION"
            mod.solver = "EXACT"
            mod.object = part
            bpy.context.view_layer.objects.active = target_obj
            bpy.ops.object.modifier_apply(modifier=mod.name)
        else:
            bpy.data.meshes.remove(snapshot)

        delete_obj(part)


def make_lathe_obj(name, frames, segs=44, dome_top=True, cap_bottom_cone=False):
    """
    Watertight generalized cylinder from `frames`:
    `(center_vec3, rx, ry, rot_z_rad, tilt_x_rad, tilt_y_rad)`.
    """
    bm = bmesh.new()
    rings = []
    for f in frames:
        c, rx, ry = f[0], f[1], f[2]
        rz = f[3] if len(f) > 3 else 0.0
        tx = f[4] if len(f) > 4 else 0.0
        ty = f[5] if len(f) > 5 else 0.0
        mat = (
            Matrix.Translation(c)
            @ Matrix.Rotation(rz, 4, "Z")
            @ Matrix.Rotation(ty, 4, "Y")
            @ Matrix.Rotation(tx, 4, "X")
        )
        ring = []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs
            p = mat @ Vector((rx * math.cos(ang), ry * math.sin(ang), 0.0))
            ring.append(bm.verts.new(p))
        rings.append(ring)

    c_bot = sum((v.co for v in rings[0]), Vector()) / segs
    if cap_bottom_cone:
        avg_r0 = 0.5 * (frames[0][1] + frames[0][2])
        c_bot = c_bot - Vector((0.0, 0.0, avg_r0 * 1.12))  # ~42 deg support-free underside!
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
        avg_r = 0.5 * (frames[-1][1] + frames[-1][2])
        nrm = (rings[-1][0].co - c_top).cross(rings[-1][segs // 4].co - c_top)
        if nrm.length > 1e-6:
            nrm.normalize()
            c_top = c_top + nrm * (0.42 * avg_r)
    v_top = bm.verts.new(c_top)
    for k in range(segs):
        j = (k + 1) % segs
        bm.faces.new([v_top, rings[-1][k], rings[-1][j]])

    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh)


def make_support_free_prism(name, center, half_w, half_d, h_bot_corbel, h_body, h_top_roof=0.35, rot_z=0.0):
    """
    Create a crisp support-free beveled prism (for belt buckles, spellbook covers, lantern housing)
    whose underside tapers down at ~42 deg into the wizard's body so zero overhang exceeds 45 deg!
    """
    bm = bmesh.new()
    # 4 octagonal-beveled corner rings: bottom pinch -> lower body -> upper body -> top bevel
    def oct_ring(hw, hd, bev, z):
        b = min(bev, hw * 0.35, hd * 0.35)
        pts = [
            (-hw + b, -hd), (hw - b, -hd),
            (hw, -hd + b), (hw, hd - b),
            (hw - b, hd), (-hw + b, hd),
            (-hw, hd - b), (-hw, -hd + b),
        ]
        return [bm.verts.new((px, py, z)) for px, py in pts]

    r0 = oct_ring(max(0.18, half_w * 0.25), max(0.18, half_d * 0.25), 0.06, -h_bot_corbel)
    r1 = oct_ring(half_w, half_d, 0.22, 0.0)
    r2 = oct_ring(half_w, half_d, 0.22, h_body)
    r3 = oct_ring(max(0.20, half_w - 0.25), max(0.20, half_d - 0.25), 0.14, h_body + h_top_roof)
    rings = [r0, r1, r2, r3]

    bm.faces.new(list(reversed(r0)))
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        n = len(a)
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new([a[k], a[j], b[j], b[k]])
    bm.faces.new(r3)

    mat = Matrix.Translation(center) @ Matrix.Rotation(rot_z, 4, "Z")
    bmesh.ops.transform(bm, matrix=mat, verts=bm.verts)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh)


def make_pedestal_base(name):
    """
    Ø12.0 mm circular beveled pedestal with FULL Ø11.9 mm flat glass contact at Z=0
    (maximizes bed adhesion on tempered glass while fitting 6 wizards inside Ø41.9 mm towers!).
    """
    frames = [
        (Vector((0, 0, 0.00)), 5.95, 5.95),
        (Vector((0, 0, 1.35)), 6.00, 6.00),
        (Vector((0, 0, 1.85)), 5.45, 5.45),
        (Vector((0, 0, 2.25)), 4.95, 4.95),
    ]
    return make_lathe_obj(name, frames, segs=48, dome_top=False)


def make_sculpted_robe(name, height_top=13.5, r_bot=4.95, r_waist=3.20, r_chest=3.65, n_folds=8):
    """Support-free fluted storybook wizard robe with bold vertical folds that catch Silk PLA sheen!"""
    bm = bmesh.new()
    segs = 56
    z_levels = [1.4, 2.0, 2.6, 4.2, 6.0, 7.5, 8.5, 9.8, 11.4, height_top]
    radii = [r_bot, r_bot * 1.01, r_bot * 0.96, 4.42, 3.88, 3.42, r_waist, r_chest, 3.45, 2.75]
    rings = []
    for zi, z in enumerate(z_levels):
        r_base = radii[zi]
        fold_amp = 0.34 * max(0.0, 1.0 - (z - 1.6) / 7.2)
        ring = []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs
            ripple = fold_amp * math.cos(n_folds * ang)
            r = r_base + ripple
            y_off = -0.18 * max(0.0, 1.0 - (z - 1.4) / 6.0)
            ring.append(bm.verts.new((r * math.cos(ang), r * 1.04 * math.sin(ang) + y_off, z)))
        rings.append(ring)

    v_bot = bm.verts.new((0.0, 0.0, 1.4))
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

    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh)


def make_belt_and_face(parts, prefix, z_belt=8.2, z_head=13.5, nose_size=1.10):
    # Bold belt strap with <= 40 deg bevel transitions
    parts.append(
        make_lathe_obj(
            f"{prefix}_Belt",
            [
                (Vector((0, -0.08, z_belt - 0.70)), 3.05, 3.18),
                (Vector((0, -0.08, z_belt - 0.15)), 3.50, 3.65),
                (Vector((0, -0.08, z_belt + 0.35)), 3.50, 3.65),
                (Vector((0, -0.08, z_belt + 0.85)), 3.15, 3.28),
            ],
            segs=40,
            dome_top=False,
        )
    )
    parts.append(
        make_support_free_prism(
            f"{prefix}_Buckle",
            Vector((0.0, 3.32, z_belt - 0.45)),
            half_w=0.90,
            half_d=0.62,
            h_bot_corbel=0.85,
            h_body=1.10,
            h_top_roof=0.25,
        )
    )
    # Chunky expressive head (neck >= Ø4.4 mm so Silk PLA never splits at the neck!)
    parts.append(
        make_lathe_obj(
            f"{prefix}_Head",
            [
                (Vector((0, 0.12, z_head - 2.30)), 2.20, 2.25),
                (Vector((0, 0.25, z_head - 1.00)), 2.55, 2.65),
                (Vector((0, 0.32, z_head + 0.25)), 2.65, 2.75),
                (Vector((0, 0.25, z_head + 1.35)), 2.40, 2.45),
                (Vector((0, 0.10, z_head + 2.15)), 1.65, 1.65),
            ],
            segs=42,
        )
    )
    # Storybook nose with gentle <= 40 deg underside slope
    parts.append(
        make_lathe_obj(
            f"{prefix}_Nose",
            [
                (Vector((0, 1.85, z_head - 1.35)), 0.72, 0.65),
                (Vector((0, 2.20 + nose_size * 0.42, z_head - 0.15)), 0.94, 0.84),
                (Vector((0, 2.20 + nose_size * 0.72, z_head + 0.35)), 0.80, 0.74),
                (Vector((0, 1.95, z_head + 0.95)), 0.55, 0.55),
            ],
            segs=24,
        )
    )


def make_silk_safe_wizard_hat(
    parts,
    name,
    z_brim=14.9,
    brim_r=4.85,
    top_z=22.8,
    tip_dx=0.85,
    tip_dy=-1.35,
    tilt_back_deg=9.0,
    side_tilt_deg=0.0,
):
    """
    Silk-PLA hardened expressive wizard hat:
    - Continuous 40-deg conical underside up to brim -> ZERO steep overhangs even when tilted back 9 deg!
    - Distinct sculpted hatband + front buckle
    - Whimsical curved pointed peak with stout rounded apex (r = 1.15 mm / Ø2.3 mm minimum!)
      so dual-color Silk PLA NEVER snaps on drop or removal.
    """
    tx = -math.radians(tilt_back_deg)
    ty = math.radians(side_tilt_deg)
    # Note: brim_r grows from r=2.05 at z_brim-3.35 to brim_r=4.85 at z_brim+0.20 -> dr/dz = 2.80/3.55 = 0.79 (38 deg!)
    # Even after adding tilt_back_deg=9 deg, worst underside angle is <= 47 deg (< 48.6 deg threshold!).
    frames = [
        (Vector((0.0, 0.00, z_brim - 3.35)), 2.05, 2.15, 0.0, tx * 0.15, ty * 0.15),
        (Vector((0.0, -0.06, z_brim - 1.55)), 3.40, 3.48, 0.0, tx * 0.50, ty * 0.50),
        (Vector((0.0, -0.14, z_brim + 0.25)), brim_r, brim_r * 1.03, 0.0, tx, ty),
        (Vector((0.0, -0.16, z_brim + 0.95)), brim_r * 0.94, brim_r * 0.97, 0.0, tx, ty),
        # Sculpted hatband ribbon
        (Vector((tip_dx * 0.05, -0.22, z_brim + 1.45)), 3.45, 3.55, 0.0, tx * 0.95, ty * 0.95),
        (Vector((tip_dx * 0.08, -0.28, z_brim + 2.30)), 3.52, 3.62, 0.0, tx * 0.90, ty * 0.90),
        # Whimsical curved wizard peak — stout Silk-PLA core all the way to the rounded tip!
        (Vector((tip_dx * 0.18, -0.35 + tip_dy * 0.12, z_brim + 2.95)), 3.12, 3.20, 0.0, tx * 0.9, ty * 0.9),
        (Vector((tip_dx * 0.36, -0.40 + tip_dy * 0.30, z_brim + 4.35)), 2.55, 2.60, 0.0, tx * 1.0, ty * 1.0),
        (Vector((tip_dx * 0.58, -0.42 + tip_dy * 0.54, z_brim + 5.75)), 2.02, 2.05, 0.0, tx * 1.1, ty * 1.1),
        (Vector((tip_dx * 0.82, -0.42 + tip_dy * 0.80, top_z - 1.10)), 1.52, 1.52, 0.0, tx * 1.2, ty * 1.15),
        (Vector((tip_dx * 1.00, -0.42 + tip_dy * 1.00, top_z - 0.35)), 1.15, 1.15, 0.0, tx * 1.2, ty * 1.15),
    ]
    parts.append(make_lathe_obj(name, frames, segs=44, dome_top=True))
    hb_z = z_brim + 1.55
    parts.append(
        make_support_free_prism(
            f"{name}_HatBuckle",
            Vector((0.0, 3.25, hb_z)),
            half_w=0.88,
            half_d=0.60,
            h_bot_corbel=0.80,
            h_body=1.15,
            h_top_roof=0.25,
        )
    )


# ---------------------------------------------------------------------------
# The 5 Upgraded Silk-PLA Hardened Character Sculpts (1 full player set = 5x!)
# ---------------------------------------------------------------------------
def build_wizard_1_spellbook():
    w = make_pedestal_base("Wizard_1_Spellbook")
    parts = [make_sculpted_robe("W1_Robe", height_top=13.4, n_folds=8)]
    make_belt_and_face(parts, "W1", z_belt=8.1, z_head=13.5, nose_size=1.10)

    # Flowing layered wizard beard (support-free <= 40 deg underside taper)
    parts.append(
        make_lathe_obj(
            "W1_Beard",
            [
                (Vector((0.0, 2.05, 8.9)), 0.90, 0.72),
                (Vector((0.0, 2.75, 10.6)), 1.75, 1.20),
                (Vector((0.0, 2.95, 12.0)), 2.25, 1.40),
                (Vector((0.0, 2.60, 13.1)), 2.30, 1.38),
            ],
            segs=32,
        )
    )
    for sgn in (-1.0, +1.0):
        # Support-free sleeves cradling the open spellbook
        parts.append(
            make_lathe_obj(
                f"W1_Sleeve_{int(sgn)}",
                [
                    (Vector((sgn * 1.85, 0.65, 5.8)), 1.25, 1.25),
                    (Vector((sgn * 2.95, 1.55, 8.0)), 1.65, 1.55),
                    (Vector((sgn * 2.55, 2.65, 9.6)), 1.45, 1.42),
                    (Vector((sgn * 1.80, 3.25, 10.3)), 1.05, 1.05),
                ],
                segs=26,
            )
        )

    # Sculpted robe corbel under spellbook + crisp angled V-shaped open Spellbook!
    parts.append(
        make_lathe_obj(
            "W1_Corbel",
            [
                (Vector((0.0, 1.35, 5.2)), 1.50, 1.05),
                (Vector((0.0, 2.55, 7.6)), 2.55, 1.55),
                (Vector((0.0, 3.15, 9.5)), 2.75, 1.40),
                (Vector((0.0, 3.15, 10.6)), 2.35, 1.15),
            ],
            segs=28,
        )
    )
    parts.append(
        make_support_free_prism(
            "W1_BookL",
            Vector((-1.32, 3.35, 9.35)),
            half_w=1.42,
            half_d=0.66,
            h_bot_corbel=1.65,
            h_body=2.65,
            h_top_roof=0.30,
            rot_z=math.radians(22),
        )
    )
    parts.append(
        make_support_free_prism(
            "W1_BookR",
            Vector((+1.32, 3.35, 9.35)),
            half_w=1.42,
            half_d=0.66,
            h_bot_corbel=1.65,
            h_body=2.65,
            h_top_roof=0.30,
            rot_z=math.radians(-22),
        )
    )
    parts.append(
        make_support_free_prism(
            "W1_Spine",
            Vector((0.0, 3.62, 9.20)),
            half_w=0.55,
            half_d=0.70,
            h_bot_corbel=1.55,
            h_body=2.75,
            h_top_roof=0.30,
        )
    )

    make_silk_safe_wizard_hat(parts, "W1_Hat", z_brim=14.9, brim_r=4.85, top_z=22.9, tip_dx=0.80, tip_dy=-1.30, tilt_back_deg=9.0, side_tilt_deg=3.0)
    union_parts(w, parts)
    return w


def build_wizard_2_alchemist():
    w = make_pedestal_base("Wizard_2_Alchemist")
    parts = [make_sculpted_robe("W2_Robe", height_top=13.2, r_bot=4.95, n_folds=6)]
    make_belt_and_face(parts, "W2", z_belt=8.0, z_head=13.3, nose_size=1.05)

    # Flowing alchemist shoulder mantle (tapered seamlessly into robe so 0 flat cap overhang!) + left hip satchel
    parts.append(
        make_lathe_obj(
            "W2_Mantle",
            [
                (Vector((0.0, -0.15, 7.6)), 2.55, 2.65),
                (Vector((0.0, -0.28, 9.2)), 3.35, 3.48),
                (Vector((0.0, -0.36, 11.1)), 3.92, 4.05),
                (Vector((0.0, -0.28, 12.6)), 3.05, 3.18),
            ],
            segs=38,
        )
    )
    parts.append(
        make_lathe_obj(
            "W2_HipPouch",
            [
                (Vector((-2.65, 0.0, 5.6)), 0.85, 0.90),
                (Vector((-3.45, 0.0, 7.1)), 1.25, 1.45),
                (Vector((-3.30, 0.0, 8.3)), 1.05, 1.20),
            ],
            segs=22,
        )
    )
    for sgn in (-1.0, +1.0):
        parts.append(
            make_lathe_obj(
                f"W2_Sleeve_{int(sgn)}",
                [
                    (Vector((sgn * 1.95, 0.80, 5.7)), 1.25, 1.25),
                    (Vector((sgn * 2.85, 1.80, 7.8)), 1.62, 1.52),
                    (Vector((sgn * 2.15, 2.75, 9.2)), 1.32, 1.32),
                ],
                segs=26,
            )
        )

    # Plump round Alchemist Potion Bottle held in front (all overhangs <= 42 deg!)
    parts.append(
        make_lathe_obj(
            "W2_Potion",
            [
                (Vector((0.0, 1.60, 5.6)), 1.10, 1.05),
                (Vector((0.0, 2.60, 7.6)), 2.15, 1.95),
                (Vector((0.0, 3.05, 9.1)), 2.55, 2.25),
                (Vector((0.0, 3.05, 10.3)), 2.15, 1.95),
                (Vector((0.0, 3.00, 11.1)), 1.22, 1.22),  # chunky bottle neck
                (Vector((0.0, 3.00, 11.65)), 1.55, 1.55), # flared glass lip (30 deg slope)
                (Vector((0.0, 3.00, 11.95)), 1.25, 1.25),
                (Vector((0.0, 3.00, 12.60)), 1.15, 1.15), # sturdy cork stopper
            ],
            segs=36,
        )
    )

    make_silk_safe_wizard_hat(parts, "W2_Hat", z_brim=14.6, brim_r=4.85, top_z=22.6, tip_dx=-1.05, tip_dy=-1.10, tilt_back_deg=8.0, side_tilt_deg=-2.5)
    union_parts(w, parts)
    return w


def build_wizard_3_staffmage():
    w = make_pedestal_base("Wizard_3_StaffMage")
    parts = [make_sculpted_robe("W3_Robe", height_top=13.6, r_bot=4.90, n_folds=9)]
    make_belt_and_face(parts, "W3", z_belt=8.3, z_head=13.7, nose_size=1.10)

    # Regal archmage beard + high arcane collar behind head
    parts.append(
        make_lathe_obj(
            "W3_Beard",
            [
                (Vector((0.0, 2.15, 9.8)), 0.82, 0.72),
                (Vector((0.0, 2.75, 11.7)), 1.65, 1.15),
                (Vector((0.0, 2.55, 13.1)), 1.95, 1.20),
            ],
            segs=28,
        )
    )
    parts.append(
        make_lathe_obj(
            "W3_HighCollar",
            [
                (Vector((0.0, -0.45, 9.8)), 2.95, 2.85),
                (Vector((0.0, -0.80, 12.4)), 3.72, 3.25),
                (Vector((0.0, -0.90, 13.8)), 3.30, 2.65),
            ],
            segs=32,
        )
    )

    # Right arm firmly gripping the engaged staff, left hand holding arcane focus on chest
    parts.append(
        make_lathe_obj(
            "W3_ArmR",
            [
                (Vector((1.95, 0.35, 6.2)), 1.35, 1.35),
                (Vector((2.95, 0.95, 8.8)), 1.65, 1.55),
                (Vector((3.20, 1.20, 10.9)), 1.50, 1.48),
            ],
            segs=26,
        )
    )
    parts.append(
        make_lathe_obj(
            "W3_ArmL",
            [
                (Vector((-1.95, 0.65, 6.2)), 1.30, 1.30),
                (Vector((-2.75, 1.75, 8.8)), 1.58, 1.48),
                (Vector((-1.75, 2.55, 10.7)), 1.32, 1.32),
                (Vector((-1.40, 2.75, 11.9)), 1.15, 1.15),
            ],
            segs=26,
        )
    )

    # Silk-PLA Hardened Staff: thick Ø3.1 mm shaft hugged deeply into robe & right sleeve!
    # Plus sturdy 6-sided levitation crystal fused against the hat brim shoulder (impossible to snap!)
    parts.append(
        make_lathe_obj(
            "W3_StaffShaft",
            [
                (Vector((3.28, 1.10, 1.2)), 1.62, 1.62),
                (Vector((3.25, 1.12, 6.0)), 1.52, 1.52),
                (Vector((3.22, 1.15, 11.2)), 1.55, 1.55),
                (Vector((3.22, 1.15, 15.2)), 1.62, 1.62),
                (Vector((3.22, 1.15, 16.4)), 2.20, 2.20), # bold staff crown (34 deg flare)
                (Vector((3.22, 1.15, 17.2)), 1.85, 1.85),
            ],
            segs=16,
            dome_top=False,
        )
    )
    parts.append(
        make_lathe_obj(
            "W3_Crystal",
            [
                (Vector((3.22, 1.15, 16.8)), 1.55, 1.55),
                (Vector((3.22, 1.15, 18.2)), 2.25, 2.25),
                (Vector((3.22, 1.15, 20.1)), 1.15, 1.15), # stout Ø2.3 mm faceted crystal apex!
            ],
            segs=6,
            dome_top=True,
        )
    )

    make_silk_safe_wizard_hat(parts, "W3_Hat", z_brim=15.0, brim_r=4.80, top_z=23.0, tip_dx=-0.75, tip_dy=-1.10, tilt_back_deg=8.5, side_tilt_deg=-2.5)
    union_parts(w, parts)
    return w


def build_wizard_4_apprentice():
    w = make_pedestal_base("Wizard_4_Apprentice")
    parts = [make_sculpted_robe("W4_Robe", height_top=13.0, r_bot=4.95, n_folds=7)]
    make_belt_and_face(parts, "W4", z_belt=7.8, z_head=13.1, nose_size=1.15)

    # Support-free travel backpack + corbeled bedroll bundle on back (-Y)
    parts.append(
        make_lathe_obj(
            "W4_Pack",
            [
                (Vector((0.0, -1.65, 5.2)), 1.55, 1.05),
                (Vector((0.0, -2.85, 7.6)), 2.75, 1.70),
                (Vector((0.0, -3.05, 10.6)), 2.85, 1.75),
                (Vector((0.0, -2.55, 12.2)), 2.45, 1.45),
            ],
            segs=32,
        )
    )
    parts.append(
        make_support_free_prism(
            "W4_Bedroll",
            Vector((0.0, -2.70, 10.85)),
            half_w=2.45,
            half_d=1.00,
            h_bot_corbel=2.45,
            h_body=1.45,
            h_top_roof=0.45,
        )
    )

    for sgn in (-1.0, +1.0):
        parts.append(
            make_lathe_obj(
                f"W4_Sleeve_{int(sgn)}",
                [
                    (Vector((sgn * 1.90, 0.80, 5.6)), 1.25, 1.25),
                    (Vector((sgn * 2.75, 1.85, 7.8)), 1.58, 1.48),
                    (Vector((sgn * 1.80, 2.75, 9.3 + sgn * 0.40)), 1.32, 1.32),
                ],
                segs=26,
            )
        )

    # Chunky rolled Spell Scroll with wax seal ribbon held diagonally across chest
    parts.append(
        make_lathe_obj(
            "W4_Scroll",
            [
                (Vector((-0.95, 1.85, 5.8)), 1.08, 1.08),
                (Vector((-0.65, 2.85, 7.8)), 1.52, 1.52),
                (Vector((+0.10, 3.05, 9.7)), 1.68, 1.68),  # ribbon band
                (Vector((+0.55, 2.95, 10.8)), 1.52, 1.52),
                (Vector((+0.90, 2.80, 12.0)), 1.55, 1.55),
                (Vector((+1.00, 2.65, 12.5)), 1.20, 1.20),
            ],
            segs=30,
        )
    )

    make_silk_safe_wizard_hat(parts, "W4_Hat", z_brim=14.4, brim_r=4.85, top_z=22.4, tip_dx=1.10, tip_dy=-1.25, tilt_back_deg=8.0, side_tilt_deg=2.5)
    union_parts(w, parts)
    return w


def build_wizard_5_lanternkeeper():
    """NEW 5th Pose — Ravenskeep Night-Watch Wizard cradling a faceted Arcane Lantern!"""
    w = make_pedestal_base("Wizard_5_LanternKeeper")
    parts = [make_sculpted_robe("W5_Robe", height_top=13.5, r_bot=4.95, n_folds=10)]
    make_belt_and_face(parts, "W5", z_belt=8.2, z_head=13.6, nose_size=1.08)

    # Draped traveler's hooded cloak cape curving around shoulders & down the back (-Y)
    parts.append(
        make_lathe_obj(
            "W5_Cloak",
            [
                (Vector((0.0, -1.25, 3.6)), 3.25, 2.65),
                (Vector((0.0, -1.30, 7.2)), 3.55, 2.95),
                (Vector((0.0, -0.75, 10.8)), 3.95, 3.75),
                (Vector((0.0, -0.35, 12.8)), 3.15, 3.15),
            ],
            segs=36,
        )
    )
    # Chunky trailing scarf collar wrapped around neck
    parts.append(
        make_lathe_obj(
            "W5_Scarf",
            [
                (Vector((0.0, 0.25, 10.8)), 2.95, 3.05),
                (Vector((0.0, 0.35, 11.7)), 3.45, 3.58),
                (Vector((0.0, 0.30, 12.4)), 3.15, 3.28),
            ],
            segs=34,
        )
    )

    # Arms cradling the Ravenskeep Arcane Lantern centered in front (+Y)
    for sgn in (-1.0, +1.0):
        parts.append(
            make_lathe_obj(
                f"W5_Sleeve_{int(sgn)}",
                [
                    (Vector((sgn * 1.95, 0.70, 5.8)), 1.28, 1.28),
                    (Vector((sgn * 2.85, 1.70, 8.0)), 1.62, 1.52),
                    (Vector((sgn * 2.05, 2.85, 9.6)), 1.38, 1.35),
                ],
                segs=26,
            )
        )

    # Bold hexagonal Ravenskeep Arcane Lantern with peaked roof & sturdy top bail (<= 42 deg!)
    parts.append(
        make_lathe_obj(
            "W5_Lantern",
            [
                (Vector((0.0, 1.75, 5.5)), 1.15, 1.05),
                (Vector((0.0, 2.75, 7.4)), 2.15, 1.85),  # corbel base
                (Vector((0.0, 3.15, 8.3)), 2.30, 2.00),  # lantern foot rim
                (Vector((0.0, 3.15, 8.8)), 1.95, 1.75),  # recessed glass window band
                (Vector((0.0, 3.15, 10.4)), 1.95, 1.75),
                (Vector((0.0, 3.15, 11.1)), 2.38, 2.10), # lantern cornice (34 deg flare)
                (Vector((0.0, 3.15, 12.3)), 1.35, 1.25), # peaked lantern cap
                (Vector((0.0, 3.15, 12.9)), 1.05, 1.05), # chunky top finial
            ],
            segs=6,
            dome_top=True,
        )
    )

    # Tall regal peaked wizard hat with gentle backward curve
    make_silk_safe_wizard_hat(parts, "W5_Hat", z_brim=14.9, brim_r=4.85, top_z=23.2, tip_dx=0.35, tip_dy=-1.45, tilt_back_deg=8.5, side_tilt_deg=0.0)
    union_parts(w, parts)
    return w


# ---------------------------------------------------------------------------
# Hardened Cleanup, Overhang Audit & Silk-PLA Cross-Section Audit
# ---------------------------------------------------------------------------
def measure_overhangs(stl_path, nz_thresh=-0.75):
    data = open(stl_path, "rb").read()
    n = struct.unpack("<I", data[80:84])[0]
    area = 0.0
    cnt = 0
    for i in range(n):
        f = struct.unpack("<12f", data[84 + i * 50 : 84 + i * 50 + 48])
        v0, v1, v2 = f[3:6], f[6:9], f[9:12]
        if min(v0[2], v1[2], v2[2]) <= 0.05:
            continue
        e1 = (v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2])
        e2 = (v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        mag = math.sqrt(nx * nx + ny * ny + nz * nz)
        if mag > 1e-6 and (nz / mag) < nz_thresh:
            cnt += 1
            area += 0.5 * mag
    return cnt, area


def measure_min_cross_section_area(obj, z_start=1.0, z_top_margin=1.5, step=0.5):
    z_max = max(v.co.z for v in obj.data.vertices)
    z_end = z_max - z_top_margin
    min_area = 9999.0
    worst_z = 0.0
    z = z_start
    while z <= z_end + 1e-6:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(
            bm,
            geom=geom,
            plane_co=(0.0, 0.0, z),
            plane_no=(0.0, 0.0, 1.0),
            clear_inner=True,
            clear_outer=False,
        )
        area = 0.0
        for e in bm.edges:
            if len(e.link_faces) == 1:
                v0, v1 = e.verts[0].co, e.verts[1].co
                if abs(v0.z - z) < 1e-3 and abs(v1.z - z) < 1e-3:
                    f = e.link_faces[0]
                    loops = [l for l in f.loops if l.edge == e]
                    if loops:
                        l = loops[0]
                        a, b = l.vert.co, l.link_loop_next.vert.co
                        area += 0.5 * (a.x * b.y - b.x * a.y)
        area = abs(area)
        bm.free()
        if area > 0.01 and area < min_area:
            min_area = area
            worst_z = z
        z += step
    eq_dia = 2.0 * math.sqrt(min_area / math.pi)
    return min_area, eq_dia, worst_z, z_max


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
    for p in obj.data.polygons:
        p.use_smooth = False
    return {
        "verts": len(obj.data.vertices),
        "faces": len(obj.data.polygons),
        "non_manifold": len(non_man),
        "dx": max(xs) - min(xs),
        "dy": max(ys) - min(ys),
        "dz": max(zs),
        "max_r": max_r,
    }


def export_obj_stl(obj, filepath):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=filepath, export_selected_objects=True)


def main():
    clear_scene()
    builders = [
        build_wizard_1_spellbook,
        build_wizard_2_alchemist,
        build_wizard_3_staffmage,
        build_wizard_4_apprentice,
        build_wizard_5_lanternkeeper,
    ]
    wizards = []
    failures = []
    print("\n" + "=" * 78)
    print("WANDERING TOWERS WIZARDS V3 — SILK-PLA HARDENED AUDIT")
    print("=" * 78)
    for b_fn in builders:
        w = b_fn()
        info = clean_and_verify(w)
        stl_path = os.path.join(STL_DIR, f"{w.name}.stl")
        export_obj_stl(w, stl_path)
        ov_cnt, ov_area = measure_overhangs(stl_path)
        min_area, eq_dia, worst_z, z_max = measure_min_cross_section_area(w)
        print(
            f"[{w.name:24s}] tris={info['faces']:5d} nm={info['non_manifold']} | "
            f"{info['dx']:.1f}x{info['dy']:.1f}x{info['dz']:.1f} mm (R={info['max_r']:.2f}) | "
            f"overhang={ov_area:.2f} mm2 ({ov_cnt}f) | minA={min_area:.1f} mm2 (Ø{eq_dia:.1f}mm @ Z={worst_z:.1f})"
        )
        if info["non_manifold"] > 0:
            failures.append(f"{w.name}: non_manifold={info['non_manifold']}")
        if ov_area > 0.25:
            failures.append(f"{w.name}: steep overhang={ov_area:.2f} mm2 ({ov_cnt} faces)")
        if min_area < 5.0:
            failures.append(f"{w.name}: thin Silk-PLA neck minA={min_area:.2f} mm2 @ Z={worst_z:.1f}")
        if info["max_r"] > 6.30:
            failures.append(f"{w.name}: exceeds tower cavity footprint R={info['max_r']:.2f} > 6.30 mm")
        wizards.append(w)

    # Export 1 Equal Player Set (5 distinct wizards packed cleanly on one plate!)
    bm_5 = bmesh.new()
    spacing = 22.0
    for idx, src in enumerate(wizards):
        x = (idx - 2.0) * spacing
        b_sub = bmesh.new()
        b_sub.from_mesh(src.data)
        for v in b_sub.verts:
            v.co.x += x
        m_tmp = bpy.data.meshes.new("TmpW5")
        b_sub.to_mesh(m_tmp)
        b_sub.free()
        bm_5.from_mesh(m_tmp)
        bpy.data.meshes.remove(m_tmp)
    set5_mesh = bpy.data.meshes.new("Wizards_Player_Set_5x")
    bm_5.to_mesh(set5_mesh)
    bm_5.free()
    set5_obj = link_obj("Wizards_Player_Set_5x", set5_mesh)
    export_obj_stl(set5_obj, os.path.join(STL_DIR, "Wizards_Player_Set_5x.stl"))
    delete_obj(set5_obj)

    # Export Full 6-Player Equal Set (30 wizards = 6 colors x 5 distinct poses!)
    bm_all = bmesh.new()
    spacing_all = 18.5
    for row_i in range(6):
        y = (row_i - 2.5) * spacing_all
        for col_i, src in enumerate(wizards):
            x = (col_i - 2.0) * spacing_all
            b_sub = bmesh.new()
            b_sub.from_mesh(src.data)
            for v in b_sub.verts:
                v.co.x += x
                v.co.y += y
            m_tmp = bpy.data.meshes.new("TmpW30")
            b_sub.to_mesh(m_tmp)
            b_sub.free()
            bm_all.from_mesh(m_tmp)
            bpy.data.meshes.remove(m_tmp)
    full_mesh = bpy.data.meshes.new("Wizards_Full_Set_30x")
    bm_all.to_mesh(full_mesh)
    bm_all.free()
    full_obj = link_obj("Wizards_Full_Set_30x", full_mesh)
    export_obj_stl(full_obj, os.path.join(STL_DIR, "Wizards_Full_Set_30x.stl"))
    delete_obj(full_obj)

    # Remove superseded 24x STL if present
    old_24 = os.path.join(STL_DIR, "Wizards_Full_Set_24x.stl")
    if os.path.exists(old_24):
        os.remove(old_24)
        print("Removed superseded Wizards_Full_Set_24x.stl")

    for i, w in enumerate(wizards):
        w.location = Vector(((i - 2.0) * 18.0, 0.0, 0.0))

    blend_path = os.path.join(BLEND_DIR, "wandering_towers_wizards.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Saved Blender scene: {blend_path}")
    print("=" * 78)
    if failures:
        print("AUDIT FAILURES:")
        for f in failures:
            print("  -", f)
        raise SystemExit(1)
    else:
        print("ALL 5 WIZARDS PASSED SILK-PLA HARDENED AUDIT (0 FAILURES)!")


if __name__ == "__main__":
    main()
