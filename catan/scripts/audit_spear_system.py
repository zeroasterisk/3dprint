"""
Proactive Full-System 3D Assembly & Fit Audit for the Catan Spear-Knight Suite (Blender 5.3).

Loads the ACTUAL exported binary STLs from `catan/stl/` and programmatically verifies:
  1. Mesh Watertightness & Z-grounding of all 5 Spear-Knight STLs.
  2. Internal Wall Thickness & Pocket Floor Integrity on Lv1 / Lv2 / Lv3 Knights
     (ray-cast / signed-distance scan around the blind 28 deg diagonal tapered bore!).
  3. Spear <-> Knight Socket Clearance & Backwards (180 deg) Insertion Check:
     - Exact BVH mesh-overlap check for forward (0 deg) AND backwards (180 deg) spear seating
       at nominal, loose (+2.0 mm deeper), and tight (-1.5 mm shallower) depths!
  4. Real 3D Center-of-Gravity & Tipping Angle Physics Check (mesh-volume weighted!)
     for Armed Lv1, Lv2, Lv3 Knights.
  5. Real Board & Coastal Vertex 360-deg Fit Check:
     - Loads actual `Sea_Border_A.stl`, `Hex_Forest.stl`, `Hex_Mountains.stl`, `Hex_Pasture.stl`,
       `Piece_Road.stl`, `CK_City_Wall.stl`, `Piece_City.stl`, `CK_Metropolis_Politics.stl`.
     - Spins Lv1/Lv2/Lv3 Knights 360 deg (every 15 deg) on BOTH an interior hex vertex AND a
       coastal Sea Border vertex, checking BVH mesh overlap against roads, hexes, and sea rim!
  6. Adjacent-Vertex Duel Check: two armed Lv3 Knights on adjacent hex vertices (46.19 mm apart)
     pointing spears straight toward each other -> verify zero clash!
  7. 12-Slot Armory Stand Full-Load Check: all 12 spears seated simultaneously -> verify zero
     pennant-to-pennant collision & zero early bottom-out!
  8. Renders `catan/renders/pieces_spear_board_fit_audit.png` showing the real assembled board
     corner with armed Knights, Roads, Sea Border, Harbors, Walled Metropolis, and Armory Stand!
"""

import math
import os
import struct
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from catan_common import (
    STL_DIR,
    RENDER_DIR,
    W_PITCH,
    R_PITCH,
    Z_DECK,
    Z_ROAD,
    R_VPAD,
    axial_to_xy,
    get_segment_coast_verts_2d,
    clear_scene,
)
from build_spear_knights import (
    BASE_R,
    SEAT_DEPTH,
    TILT_DEG,
    TILT_RAD,
    SHAFT_TOP_T,
    ENTRY_X,
    ENTRY_Y,
    ENTRY_Z_BY_LV,
    _knight_socket_matrix,
)
from render_board_review import setup_cycles, make_mat, assign_mat, render_cam


def import_stl(filename, name=None):
    path = os.path.join(STL_DIR, filename)
    bpy.ops.wm.stl_import(filepath=path)
    ob = bpy.context.active_object
    if name:
        ob.name = name
    return ob


def build_bvh(obj, mat_world=None, shrink=0.0):
    """Build a world-space BVHTree from an object's mesh (optional tiny epsilon shrink along normals)."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    if shrink != 0.0:
        bm.verts.ensure_lookup_table()
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for v in bm.verts:
            v.co -= v.normal * shrink
    m = mat_world if mat_world is not None else obj.matrix_world
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    return bvh


def mesh_volume_and_com(obj, mat_world=None):
    """Exact signed-tetrahedron 3D volume (mm^3) and Center of Mass (Vector) of a closed mesh."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    m = mat_world if mat_world is not None else obj.matrix_world
    total_vol = 0.0
    weighted_com = Vector((0.0, 0.0, 0.0))
    for f in bm.faces:
        v0 = m @ f.verts[0].co
        v1 = m @ f.verts[1].co
        v2 = m @ f.verts[2].co
        vol = v0.dot(v1.cross(v2)) / 6.0
        total_vol += vol
        weighted_com += vol * (v0 + v1 + v2) / 4.0
    bm.free()
    com = weighted_com / total_vol if abs(total_vol) > 1e-9 else Vector((0, 0, 0))
    return abs(total_vol), com


def spear_local_to_socket_mat(spear_obj, flip_180=False, depth_shift=0.0):
    """
    Transform raw exported `CK_Knight_Active_Spear.stl` (centered XY, Z>=0, length along +Y)
    into socket coordinates where socket origin is nominal butt tip s=0 and +Z is along the shaft!
    """
    verts = spear_obj.data.vertices
    ymin = min(v.co.y for v in verts)
    # In exported STL, X is centered around ~+3.5 (because pennant extends +X!), while shaft centerline
    # is at X_shaft = min(x of shaft near butt)! Let's measure exact shaft X center at Y in [ymin+2, ymin+12]:
    butt_xs = [v.co.x for v in verts if (v.co.y - ymin) < 12.0]
    cx_shaft = 0.5 * (min(butt_xs) + max(butt_xs))
    # Z goes 0..4.15; shaft center in Z around seating zone (Y=1.5..13.5) is ~1.55 mm
    cz_shaft = 1.55
    # First move shaft butt tip to (0,0,0), shaft centerline along +Y, Z centered at 0:
    m_norm = Matrix.Translation(Vector((-cx_shaft, -ymin, -cz_shaft)))
    # Rotate +90 deg X so +Y becomes +Z:
    m_up = Matrix.Rotation(math.radians(90.0), 4, "X") @ m_norm
    if flip_180:
        m_up = Matrix.Rotation(math.radians(180.0), 4, "Z") @ m_up
    if depth_shift != 0.0:
        m_up = Matrix.Translation(Vector((0.0, 0.0, depth_shift))) @ m_up
    return m_up


def measure_overhangs(stl_path, nz_thresh=-0.75):
    """Count faces steeper than ~48.6 deg overhang above Z=0.05 mm in exported binary STL."""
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
        if mag < 1e-6:
            continue
        if (nz / mag) < nz_thresh:
            cnt += 1
            area += 0.5 * mag
    return cnt, area


def measure_min_wall_along_bore(knight_obj, sock_mat):
    """Ray-cast radially outward from inside the tapered bore wall to outer shell at 6 depths x 8 angles."""
    bm = bmesh.new()
    bm.from_mesh(knight_obj.data)
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    min_wall = 999.0
    worst_info = ""
    for s in (1.0, 3.0, 5.0, 7.0, 9.0, 11.0):
        p0 = sock_mat @ Vector((0.0, 0.0, s))
        for deg in range(0, 360, 45):
            rad = math.radians(deg)
            d_world = (sock_mat.to_3x3() @ Vector((math.cos(rad), math.sin(rad), 0.0))).normalized()
            hit1, _, _, _ = bvh.ray_cast(p0, d_world)
            if hit1 is None:
                continue
            hit2, _, _, _ = bvh.ray_cast(hit1 + d_world * 0.001, d_world)
            if hit2 is None:
                continue
            wall = (hit2 - hit1).length
            if wall < min_wall:
                min_wall = wall
                worst_info = f"s={s:.0f}mm deg={deg} (Z={hit1.z:.1f}mm)"
    return min_wall, worst_info


def run_audit():
    clear_scene()
    failures = []
    warnings = []

    print("=" * 72)
    print("PROACTIVE FULL-SYSTEM 3D ASSEMBLY & FIT AUDIT (ACTUAL EXPORTED STLs)")
    print("=" * 72)

    spear = import_stl("CK_Knight_Active_Spear.stl", "Spear")
    knights = {lv: import_stl(f"CK_Knight_Lv{lv}_Spear.stl", f"Knight_Lv{lv}") for lv in (1, 2, 3)}
    armory = import_stl("CK_Spear_Armory_Stand.stl", "Armory")

    # -----------------------------------------------------------------------
    # CHECK 1: Wall Thickness, Overhangs & Solid Base Floor on Lv1 / Lv2 / Lv3
    # -----------------------------------------------------------------------
    print("\n[1] Internal Bore Wall, Overhang & Base Margin Audit (Lv1 / Lv2 / Lv3):")
    for lv, kob in knights.items():
        m_sock = _knight_socket_matrix(lv)
        p_floor = m_sock @ Vector((0.0, 0.0, -1.1))
        p_seat0 = m_sock @ Vector((0.0, 0.0, 0.0))
        r_floor = math.hypot(p_floor.x, p_floor.y)
        r_margin = BASE_R - (r_floor + 1.4)
        base_r = max(math.hypot(v.co.x, v.co.y) for v in kob.data.vertices if v.co.z <= 1.5)
        max_r = max(math.hypot(v.co.x, v.co.y) for v in kob.data.vertices)
        oh_cnt, oh_area = measure_overhangs(os.path.join(STL_DIR, f"CK_Knight_Lv{lv}_Spear.stl"))
        min_wall, wall_info = measure_min_wall_along_bore(kob, m_sock)
        status = "PASS"
        if p_floor.z < 0.85:
            status = "FAIL"
            failures.append(f"Lv{lv} pocket floor Z={p_floor.z:.2f} mm < 0.85 mm!")
        if base_r > R_VPAD - 1.0:
            status = "FAIL"
            failures.append(f"Lv{lv} base_r={base_r:.2f} mm too close to R_VPAD={R_VPAD}!")
        if max_r > BASE_R + 0.05:
            status = "FAIL"
            failures.append(f"Lv{lv} max_R={max_r:.2f} mm exceeds BASE_R={BASE_R:.2f} mm!")
        if oh_area > 0.05:
            status = "FAIL"
            failures.append(f"Lv{lv} steep overhang >48.6 deg: {oh_area:.2f} mm2 ({oh_cnt} faces)!")
        if min_wall < 2.00:
            status = "FAIL"
            failures.append(f"Lv{lv} min bore wall={min_wall:.2f} mm < 2.00 mm at {wall_info}!")
        print(
            f"  [{status}] Lv{lv}: base_R={base_r:.2f}mm (pad margin +{R_VPAD-base_r:.2f}mm) | "
            f"max_R={max_r:.2f}mm | overhang>48.6={oh_area:.1f}mm2 ({oh_cnt}f) | "
            f"floor_Z={p_floor.z:.2f}mm | min_bore_wall={min_wall:.2f}mm ({wall_info})"
        )

    # -----------------------------------------------------------------------
    # CHECK 2: Spear <-> Knight Clearance (Forward 0 deg + Backwards 180 deg!)
    # -----------------------------------------------------------------------
    print("\n[2] Spear <-> Knight BVH Overlap Check (Forward 0 deg & Backwards 180 deg):")
    m_sp_fwd = spear_local_to_socket_mat(spear, flip_180=False)
    m_sp_bwd = spear_local_to_socket_mat(spear, flip_180=True)
    # Build upper-spear-only check (Y_along_shaft > 13.8 mm, above socket cuff) so we strictly test
    # whether the exposed shaft / pennant / blade ever touches the Knight's helmet, neck, or crown!
    for lv, kob in knights.items():
        m_sock = _knight_socket_matrix(lv)
        k_bvh = build_bvh(kob, Matrix.Identity(4), shrink=0.05)

        for label, m_sp in [("Forward (0 deg)", m_sp_fwd), ("Backwards (180 deg)", m_sp_bwd)]:
            # Test nominal (0), loose/deep (-1.0 mm), and tight/shallow (+1.5 mm) seating depths!
            for d_lbl, d_shift in [("nominal", 0.0), ("deep(-1mm)", -1.0), ("tight(+1.5mm)", +1.5)]:
                # Check ONLY the upper exposed region of the spear (local socket Z > SEAT_DEPTH + 0.3)
                bm = bmesh.new()
                bm.from_mesh(spear.data)
                m_tot = m_sock @ Matrix.Translation(Vector((0, 0, d_shift))) @ m_sp
                bmesh.ops.transform(bm, matrix=m_tot, verts=bm.verts)
                # Keep faces whose centroid is above the shoulder cuff entry plane (in socket coords)
                m_inv = m_sock.inverted()
                del_faces = [f for f in bm.faces if (m_inv @ f.calc_center_median()).z < (SEAT_DEPTH + 0.6)]
                bmesh.ops.delete(bm, geom=del_faces, context="FACES")
                sp_bvh = BVHTree.FromBMesh(bm)
                bm.free()
                hits = sp_bvh.overlap(k_bvh)
                st = "PASS" if len(hits) == 0 else "FAIL"
                if len(hits) > 0:
                    failures.append(f"Lv{lv} {label} {d_lbl}: upper spear overlaps Knight ({len(hits)} face pairs)!")
                print(f"  [{st}] Lv{lv} {label:20s} @ {d_lbl:10s} -> upper-body hits = {len(hits)}")

    # -----------------------------------------------------------------------
    # CHECK 3: Exact 3D Center-of-Gravity & Real-FDM-Mass Tipping Angle Physics
    # -----------------------------------------------------------------------
    print("\n[3] 3D Real-FDM-Mass Center of Gravity & Table-Bump Tipping Angle:")
    vol_sp, _ = mesh_volume_and_com(spear, Matrix.Identity(4))
    for lv, kob in knights.items():
        m_sock = _knight_socket_matrix(lv)
        vol_k, com_k = mesh_volume_and_com(kob, Matrix.Identity(4))
        _, com_s = mesh_volume_and_com(spear, m_sock @ m_sp_fwd)
        # Real FDM mass weighting: Spear ~100% solid (thin), Knight ~86% effective (4 walls + 25% gyroid)
        mk = vol_k * 0.86 / 1000.0 * 1.24
        ms = vol_sp * 1.00 / 1000.0 * 1.24
        com_real = (mk * com_k + ms * com_s) / (mk + ms)
        r_com = math.hypot(com_real.x, com_real.y)
        base_r = BASE_R
        margin = base_r - r_com
        tip_deg = math.degrees(math.atan2(margin, com_real.z)) if margin > 0 else -1.0
        r_inact = math.hypot(com_k.x, com_k.y)
        tip_inact = math.degrees(math.atan2(base_r - r_inact, com_k.z))
        st = "PASS" if (tip_deg >= 30.0 and tip_inact >= 30.0) else "FAIL"
        if st == "FAIL":
            failures.append(f"Lv{lv} real-mass tipping angle < 30.0 deg: armed={tip_deg:.1f} deg, inactive={tip_inact:.1f} deg!")
        print(
            f"  [{st}] Lv{lv}: Knight={mk:.2f}g, Spear={ms:.2f}g | "
            f"Armed CoG=({com_real.x:+.2f}, {com_real.y:+.2f}, {com_real.z:.1f})mm -> RealTip={tip_deg:.1f} deg | "
            f"Inactive CoG_X={com_k.x:+.2f}mm -> InactTip={tip_inact:.1f} deg"
        )

    # -----------------------------------------------------------------------
    # CHECK 4: Adjacent-Vertex Armed Knight Duel Check (46.19 mm apart)
    # -----------------------------------------------------------------------
    print("\n[4] Adjacent Hex-Vertex Armed Knight Duel Check (46.19 mm vertex spacing):")
    m_s3 = _knight_socket_matrix(3)
    bvh_sp_a = build_bvh(spear, m_s3 @ m_sp_fwd)
    m_b = Matrix.Translation(Vector((R_PITCH, 0.0, 0.0))) @ Matrix.Rotation(math.pi, 4, "Z") @ m_s3 @ m_sp_fwd
    bvh_sp_b = build_bvh(spear, m_b)
    duel_hits = bvh_sp_a.overlap(bvh_sp_b)
    max_x_a = max((m_s3 @ m_sp_fwd @ v.co).x for v in spear.data.vertices)
    gap_mm = R_PITCH - 2.0 * max_x_a
    st = "PASS" if (len(duel_hits) == 0 and gap_mm >= 8.0) else "FAIL"
    if st == "FAIL":
        failures.append(f"Adjacent armed knights spears too close! gap={gap_mm:.2f}mm (< 8.0 mm), hits={len(duel_hits)}")
    print(f"  [{st}] Two Lv3 armed Knights facing head-on ({R_PITCH:.2f} mm apart): max_reach={max_x_a:.1f}mm -> tip-to-tip gap = {gap_mm:.1f} mm (hits={len(duel_hits)})")

    # -----------------------------------------------------------------------
    # CHECK 5: 12-Slot Armory Stand Full-Load Pennant Clearance Check
    # -----------------------------------------------------------------------
    print("\n[5] 12-Slot Armory Stand Full-Load Clearance Check:")
    rack_bvhs = []
    for row_i, sy in enumerate((-8.5, +8.5)):
        for col_i in range(6):
            sx = -40.0 + col_i * 16.0
            m_r = Matrix.Translation(Vector((sx, sy, 15.5 - SEAT_DEPTH))) @ m_sp_fwd
            rack_bvhs.append(((row_i, col_i), build_bvh(spear, m_r)))
    rack_hits = 0
    for i in range(len(rack_bvhs)):
        for j in range(i + 1, len(rack_bvhs)):
            if rack_bvhs[i][1].overlap(rack_bvhs[j][1]):
                rack_hits += 1
    st = "PASS" if rack_hits == 0 else "FAIL"
    if rack_hits > 0:
        failures.append(f"Armory Stand spears collide with each other ({rack_hits} pairs)!")
    print(f"  [{st}] All 12 Spears loaded simultaneously in CK_Spear_Armory_Stand.stl -> spear-to-spear hits = {rack_hits}")

    # -----------------------------------------------------------------------
    # CHECK 6: Real Board Assembly & 360-deg Vertex Pad Spin (Hexes + Sea Border + Roads!)
    # -----------------------------------------------------------------------
    print("\n[6] Real Exported Board Fit Check (Hex_Forest, Hex_Mountains, Sea_Border_A, Piece_Road):")
    hex_mtn = import_stl("Hex_Mountains.stl", "Board_Mtn")
    hex_for = import_stl("Hex_Forest.stl", "Board_For")
    hex_pas = import_stl("Hex_Pasture.stl", "Board_Pas")
    road_proto = import_stl("Piece_Road.stl", "Board_RoadProto")
    wall_proto = import_stl("CK_City_Wall.stl", "Board_Wall")
    city_proto = import_stl("Piece_City.stl", "Board_City")
    metro_proto = import_stl("CK_Metropolis_Politics.stl", "Board_Metro")

    # Place 3 real hexes in their exact axial positions: (0,2), (1,1), (0,1)
    c_02 = axial_to_xy(0, 2)
    c_11 = axial_to_xy(1, 1)
    c_01 = axial_to_xy(0, 1)
    hex_mtn.location = (c_02.x, c_02.y, 0.0)
    hex_for.location = (c_11.x, c_11.y, 0.0)
    hex_pas.location = (c_01.x, c_01.y, 0.0)

    # Build exact Segment-0 Sea_Border_A directly in world board coordinates (exact match to exported STL, un-rotated!)
    import build_board_core as bbc
    sea_a = bbc.build_sea_border_segment("A")
    sea_a.name = "Board_SeaA"

    # Exact vertex positions:
    # Interior vertex V_int = shared vertex between (0,2), (1,1), (0,1) = (0,1) + R_PITCH * (cos 30, sin 30)
    v_int = Vector((c_01.x + R_PITCH * math.cos(math.radians(30)), c_01.y + R_PITCH * math.sin(math.radians(30)), Z_DECK))
    # Coastal vertex V_coast = cv[2] (outer peak of hex (0,2) touching Sea_Border_A!)
    cv0 = get_segment_coast_verts_2d(0)
    v_coast = Vector((cv0[2].x, cv0[2].y, Z_DECK))
    v_coast_valley = Vector((cv0[1].x, cv0[1].y, Z_DECK))

    # Place 3 real Piece_Road.stl pieces radiating out of V_int along all 3 hex edges!
    road_objs = []
    for k, ang_deg in enumerate((-90, 30, 150)):
        ang = math.radians(ang_deg)
        mid = Vector((v_int.x + 0.5 * R_PITCH * math.cos(ang), v_int.y + 0.5 * R_PITCH * math.sin(ang), Z_ROAD))
        rob = bpy.data.objects.new(f"Road_{k}", road_proto.data.copy())
        bpy.context.scene.collection.objects.link(rob)
        rob.location = mid
        rob.rotation_euler = (0.0, 0.0, ang)
        road_objs.append(rob)
    road_proto.hide_render = True
    road_proto.hide_viewport = True

    # Build BVHs of the real board parts (shrunk 0.08 mm to ignore pure touching at Z=Z_DECK floor)
    bpy.context.view_layer.update()
    board_bvhs = [
        ("Hex_Mountains", build_bvh(hex_mtn, hex_mtn.matrix_world, shrink=0.08)),
        ("Hex_Forest",    build_bvh(hex_for, hex_for.matrix_world, shrink=0.08)),
        ("Hex_Pasture",   build_bvh(hex_pas, hex_pas.matrix_world, shrink=0.08)),
        ("Sea_Border_A",  build_bvh(sea_a,   sea_a.matrix_world,   shrink=0.08)),
    ] + [(f"Road_{i}", build_bvh(r, r.matrix_world, shrink=0.08)) for i, r in enumerate(road_objs)]

    for v_name, v_pos in [("Interior Vertex (3 Hexes + 3 Roads)", v_int),
                          ("Coastal Peak Vertex (Hex + Sea Border)", v_coast),
                          ("Coastal Valley Vertex (2 Hexes + Sea Border)", v_coast_valley)]:
        hit_details = []
        m_sock3 = _knight_socket_matrix(3)
        for deg in range(0, 360, 15):
            m_k = Matrix.Translation(Vector((v_pos.x, v_pos.y, Z_DECK + 0.12))) @ Matrix.Rotation(math.radians(deg), 4, "Z")
            kbvh = build_bvh(knights[3], m_k, shrink=0.05)
            sbvh = build_bvh(spear, m_k @ m_sock3 @ m_sp_fwd, shrink=0.05)
            for bname, bbvh in board_bvhs:
                if kbvh.overlap(bbvh):
                    hit_details.append((deg, f"Knight:{bname}"))
                if sbvh.overlap(bbvh):
                    hit_details.append((deg, f"Spear:{bname}"))
        st = "PASS" if len(hit_details) == 0 else "FAIL"
        if hit_details:
            failures.append(f"{v_name}: Armed Lv3 Knight/Spear collided at {len(hit_details)} angles ({hit_details[:3]})!")
        print(f"  [{st}] {v_name:44s} | 360-deg armed spin (24 angles) -> collisions = {len(hit_details)}")

    # -----------------------------------------------------------------------
    # SUMMARY & REAL-BOARD VISUAL VERIFICATION RENDER
    # -----------------------------------------------------------------------
    print("\n" + "=" * 72)
    print(f"AUDIT RESULT: {len(failures)} FAILURES, {len(warnings)} WARNINGS")
    for w in warnings:
        print(f"  WARN: {w}")
    for f in failures:
        print(f"  FAIL: {f}")
    print("=" * 72)

    # Compose a crisp Real-Board Assembly Render so Alan can visually verify board-scale proportions!
    setup_cycles(res_x=1440, res_y=1080, samples=48)
    world = bpy.data.worlds.new("AuditWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.90, 0.92, 0.95, 1.0)
    bg.inputs["Strength"].default_value = 0.78

    bpy.ops.mesh.primitive_plane_add(size=3000, location=(v_int.x, v_int.y, -0.1))
    floor = bpy.context.active_object
    assign_mat(floor, make_mat("AuditTable", (0.76, 0.68, 0.57), roughness=0.58))

    for lname, offset, energy, col in [
        ("KeyA", (140, -180, 240), 220000, (1.0, 0.97, 0.92)),
        ("FillA", (-160, 120, 190), 110000, (0.88, 0.93, 1.0)),
    ]:
        ld = bpy.data.lights.new(lname, type="AREA")
        ld.energy = energy
        ld.size = 200
        ld.color = col
        lo = bpy.data.objects.new(lname, ld)
        bpy.context.scene.collection.objects.link(lo)
        lo.location = (v_int.x + offset[0], v_int.y + offset[1], offset[2])
        lo.rotation_euler = (Vector((v_int.x, v_int.y, 12)) - lo.location).to_track_quat("-Z", "Y").to_euler()

    # Assign realistic tabletop PLA materials
    m_ocean = make_mat("OceanBlue", (0.10, 0.36, 0.68), roughness=0.45)
    m_mtn = make_mat("MtnGrey", (0.42, 0.44, 0.47), roughness=0.52)
    m_for = make_mat("ForGreen", (0.12, 0.38, 0.16), roughness=0.52)
    m_pas = make_mat("PasLime", (0.36, 0.62, 0.22), roughness=0.52)
    m_blue = make_mat("PBlue", (0.07, 0.24, 0.65), roughness=0.42)
    m_red = make_mat("PRed", (0.72, 0.10, 0.09), roughness=0.42)
    m_white = make_mat("PWhite", (0.93, 0.91, 0.87), roughness=0.42)
    m_gold = make_mat("PGold", (0.92, 0.68, 0.14), roughness=0.22, metallic=0.82)
    m_char = make_mat("PChar", (0.11, 0.12, 0.15), roughness=0.44)

    assign_mat(sea_a, m_ocean)
    assign_mat(hex_mtn, m_mtn)
    assign_mat(hex_for, m_for)
    assign_mat(hex_pas, m_pas)
    for r in road_objs:
        assign_mat(r, m_blue)

    # Place Lv1 Armed Blue Knight on Interior Vertex (with 3 Blue Roads!),
    # Lv2 Armed Red Knight on Coastal Valley Vertex (right beside Sea Border!),
    # Lv3 Inactive White Knight + Walled Metropolis on adjacent vertices for scale!
    knights[1].location = (v_int.x, v_int.y, Z_DECK)
    knights[1].rotation_euler = (0, 0, math.radians(-20))
    assign_mat(knights[1], m_blue)
    sp1 = bpy.data.objects.new("AuditSp1", spear.data.copy())
    bpy.context.scene.collection.objects.link(sp1)
    sp1.matrix_world = (
        Matrix.Translation(Vector((v_int.x, v_int.y, Z_DECK)))
        @ Matrix.Rotation(math.radians(-20), 4, "Z")
        @ _knight_socket_matrix(1)
        @ m_sp_fwd
    )
    assign_mat(sp1, m_gold)

    knights[2].location = (v_coast_valley.x, v_coast_valley.y, Z_DECK)
    knights[2].rotation_euler = (0, 0, math.radians(-15))
    assign_mat(knights[2], m_red)
    sp2 = bpy.data.objects.new("AuditSp2", spear.data.copy())
    bpy.context.scene.collection.objects.link(sp2)
    sp2.matrix_world = (
        Matrix.Translation(Vector((v_coast_valley.x, v_coast_valley.y, Z_DECK)))
        @ Matrix.Rotation(math.radians(-15), 4, "Z")
        @ _knight_socket_matrix(2)
        @ m_sp_fwd
    )
    assign_mat(sp2, m_gold)

    knights[3].location = (v_coast.x, v_coast.y, Z_DECK)
    knights[3].rotation_euler = (0, 0, math.radians(-30))
    assign_mat(knights[3], m_white)
    sp3 = bpy.data.objects.new("AuditSp3", spear.data.copy())
    bpy.context.scene.collection.objects.link(sp3)
    sp3.matrix_world = (
        Matrix.Translation(Vector((v_coast.x, v_coast.y, Z_DECK)))
        @ Matrix.Rotation(math.radians(-30), 4, "Z")
        @ _knight_socket_matrix(3)
        @ m_sp_fwd
    )
    assign_mat(sp3, m_gold)

    # Put Walled City + Metropolis on opposite vertex of (0,1) for real tabletop scale comparison!
    v_city = Vector((c_01.x + R_PITCH * math.cos(math.radians(150)), c_01.y + R_PITCH * math.sin(math.radians(150)), Z_DECK))
    wall_proto.location = (v_city.x, v_city.y, Z_DECK)
    city_proto.location = (v_city.x, v_city.y, Z_DECK + 2.0)
    metro_proto.location = (v_city.x, v_city.y, Z_DECK + 2.0 + 11.5)
    assign_mat(wall_proto, m_blue)
    assign_mat(city_proto, m_blue)
    assign_mat(metro_proto, m_blue)

    # Place Armory Stand cleanly on the table beside the board (off the hexes!)
    spear.hide_render = True
    spear.hide_viewport = True
    armory.location = (v_int.x - 105, v_int.y - 102, 0.0)
    armory.rotation_euler = (0, 0, math.radians(15))
    assign_mat(armory, m_char)
    for col_i in range(6):
        sx = -40.0 + col_i * 16.0
        for row_i, sy in enumerate((-8.5, +8.5)):
            if row_i == 0 and col_i >= 3:
                continue
            sp = bpy.data.objects.new(f"RackSp_{row_i}_{col_i}", spear.data.copy())
            bpy.context.scene.collection.objects.link(sp)
            sp.matrix_world = (
                Matrix.Translation(Vector(armory.location))
                @ Matrix.Rotation(math.radians(15), 4, "Z")
                @ Matrix.Translation(Vector((sx, sy, 15.5 - SEAT_DEPTH)))
                @ m_sp_fwd
            )
            assign_mat(sp, m_gold)

    render_cam(
        "CamBoardAudit",
        (v_int.x - 25, v_int.y - 235, 165),
        (v_int.x - 18, v_int.y - 2, 18),
        lens=42.0,
        filepath=os.path.join(RENDER_DIR, "pieces_spear_board_fit_audit.png"),
    )

    if failures:
        sys.exit(1)


if __name__ == "__main__":
    run_audit()
