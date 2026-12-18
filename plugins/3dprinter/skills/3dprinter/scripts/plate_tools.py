#!/usr/bin/env python3
"""Zero-dependency binary STL inspection and safe Sidewinder X2 bed packing tools."""

import argparse
import math
import struct
import sys
from collections import deque
from pathlib import Path


def read_stl(path: Path):
    with path.open("rb") as f:
        f.read(80)
        n = struct.unpack("<I", f.read(4))[0]
        return [struct.unpack("<12fH", f.read(50)) for _ in range(n)]


def write_stl(path: Path, tris, header_text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as f:
        f.write(header_text.encode("ascii", errors="ignore")[:80].ljust(80, b"\x00"))
        f.write(struct.pack("<I", len(tris)))
        for t in tris:
            f.write(struct.pack("<12fH", *t))


def bbox(tris):
    xs = [t[i] for t in tris for i in (3, 6, 9)]
    ys = [t[i + 1] for t in tris for i in (3, 6, 9)]
    zs = [t[i + 2] for t in tris for i in (3, 6, 9)]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


def shift_tris(tris, dx: float, dy: float, dz: float = 0.0):
    return [
        (
            t[0], t[1], t[2],
            t[3] + dx, t[4] + dy, t[5] + dz,
            t[6] + dx, t[7] + dy, t[8] + dz,
            t[9] + dx, t[10] + dy, t[11] + dz,
            t[12],
        )
        for t in tris
    ]


def count_non_manifold(tris) -> int:
    edges = {}
    for t in tris:
        v1 = (round(t[3], 4), round(t[4], 4), round(t[5], 4))
        v2 = (round(t[6], 4), round(t[7], 4), round(t[8], 4))
        v3 = (round(t[9], 4), round(t[10], 4), round(t[11], 4))
        for a, b in ((v1, v2), (v2, v3), (v3, v1)):
            edges[(a, b)] = edges.get((a, b), 0) + 1
    return sum(1 for (a, b), cnt in edges.items() if cnt != 1 or edges.get((b, a), 0) != 1)


def find_floating_islands(tris, z_thresh: float = 0.5, quant: float = 0.01):
    """Quantize vertices to `quant` mm and BFS connected components over triangle edges.

    Returns (total_islands, floating_zmins) where floating_zmins lists the min-Z
    of every disconnected island whose lowest vertex is > z_thresh mm above Z=0.
    """
    inv_q = 1.0 / quant
    adj = {}
    vert_z = {}
    for t in tris:
        v1 = (round(t[3] * inv_q), round(t[4] * inv_q), round(t[5] * inv_q))
        v2 = (round(t[6] * inv_q), round(t[7] * inv_q), round(t[8] * inv_q))
        v3 = (round(t[9] * inv_q), round(t[10] * inv_q), round(t[11] * inv_q))
        for v, z in ((v1, t[5]), (v2, t[8]), (v3, t[11])):
            if v not in adj:
                adj[v] = set()
                vert_z[v] = z
            elif z < vert_z[v]:
                vert_z[v] = z
        adj[v1].add(v2); adj[v1].add(v3)
        adj[v2].add(v1); adj[v2].add(v3)
        adj[v3].add(v1); adj[v3].add(v2)

    visited = set()
    island_zmins = []
    for start in adj:
        if start in visited:
            continue
        q = deque([start])
        visited.add(start)
        min_z = vert_z[start]
        while q:
            cur = q.popleft()
            cz = vert_z[cur]
            if cz < min_z:
                min_z = cz
            for nb in adj[cur]:
                if nb not in visited:
                    visited.add(nb)
                    q.append(nb)
        island_zmins.append(min_z)

    floating = sorted(z for z in island_zmins if z > z_thresh)
    return len(island_zmins), floating


def cmd_inspect(args):
    exit_code = 0
    for item in args.files:
        p = Path(item)
        if not p.is_file():
            print(f"MISSING: {p}", file=sys.stderr)
            exit_code = 1
            continue
        tris = read_stl(p)
        x0, x1, y0, y1, z0, z1 = bbox(tris)
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        flags = []
        if abs(z0) > 0.02:
            flags.append(f"Z0_NOT_FLUSH({z0:.2f})")
            exit_code = 1
        if min(dx, dy) < 16.0 and dz > 15.0:
            flags.append("TALL_NARROW->USE_BRIM(--preset tall)")
        if max(dx, dy) > 270.0:
            flags.append("NEAR_BED_LIMIT(>270mm)")
        total_isl, floating = find_floating_islands(tris)
        float_str = f" | float={len(floating)}"
        if floating and not args.allow_floating:
            flags.append(f"FLOATING_ISLANDS({len(floating)},minZ={floating[0]:.1f}mm)")
            exit_code = 1
        nm_str = ""
        if args.watertight:
            nm = count_non_manifold(tris)
            nm_str = f" | non_manifold={nm}"
            if nm > 0:
                flags.append("NON_MANIFOLD")
                exit_code = 1
        flag_str = " | " + ", ".join(flags) if flags else " | OK"
        print(f"{p.name:36s} | tris={len(tris):6d} | {dx:5.1f}x{dy:5.1f}x{dz:5.1f}mm | Z0={z0:.2f}{float_str}{nm_str}{flag_str}")
    return exit_code


def cmd_pack(args):
    """Simple shelf-packer that centers parts on the 300x300 bed and enforces >= gap clearance."""
    items = []
    for spec in args.parts:
        if "*" in spec and not Path(spec).exists():
            qty_s, path_s = spec.split("*", 1)
            qty = int(qty_s)
        else:
            qty, path_s = 1, spec
        p = Path(path_s)
        tris = read_stl(p)
        x0, x1, y0, y1, z0, z1 = bbox(tris)
        # Normalize each mesh so minX=0, minY=0, minZ=0
        norm = shift_tris(tris, -x0, -y0, -z0)
        for k in range(qty):
            items.append((f"{p.stem}_{k}", norm, x1 - x0, y1 - y0))

    # Sort tallest Y first for clean row packing
    items.sort(key=lambda it: it[3], reverse=True)
    max_w = args.bed_limit
    gap = args.gap
    cur_x, cur_y, row_h = 0.0, 0.0, 0.0
    placed = []
    boxes = []
    for name, tris, w, h in items:
        if cur_x > 0 and cur_x + w > max_w:
            cur_x = 0.0
            cur_y += row_h + gap
            row_h = 0.0
        placed.extend(shift_tris(tris, cur_x, cur_y))
        boxes.append((name, cur_x, cur_x + w, cur_y, cur_y + h))
        cur_x += w + gap
        row_h = max(row_h, h)

    x0, x1, y0, y1, z0, z1 = bbox(placed)
    span_x, span_y = x1 - x0, y1 - y0
    if span_x > max_w or span_y > max_w:
        print(f"ERROR: Packed span {span_x:.1f}x{span_y:.1f}mm exceeds --bed-limit {max_w}mm!", file=sys.stderr)
        return 1

    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    centered = shift_tris(placed, -cx, -cy)
    out = Path(args.output)
    write_stl(out, centered, f"Packed plate ({len(items)} parts, gap={gap}mm)")
    print(f"OK: {out} | parts={len(items)} | tris={len(centered)} | span={span_x:.1f}x{span_y:.1f}x{z1-z0:.1f}mm | gap>={gap}mm")
    return 0


def cmd_ztest(args):
    """Generate a 40x40x0.24mm single-layer first-layer squish verification square."""
    half = args.size / 2.0
    x0, x1, y0, y1, z0, z1 = -half, half, -half, half, 0.0, args.height
    v = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]
    faces = [
        ((0, 0, -1), 0, 2, 1), ((0, 0, -1), 0, 3, 2),
        ((0, 0,  1), 4, 5, 6), ((0, 0,  1), 4, 6, 7),
        ((0, -1, 0), 0, 1, 5), ((0, -1, 0), 0, 5, 4),
        ((0,  1, 0), 2, 3, 7), ((0,  1, 0), 2, 7, 6),
        ((-1, 0, 0), 3, 0, 4), ((-1, 0, 0), 3, 4, 7),
        (( 1, 0, 0), 1, 2, 6), (( 1, 0, 0), 1, 6, 5),
    ]
    tris = [(*nrm, *v[a], *v[b], *v[c], 0) for nrm, a, b, c in faces]
    out = Path(args.output)
    write_stl(out, tris, f"{args.size:.0f}x{args.size:.0f}x{args.height:.2f}mm First-Layer Z-Test")
    print(f"OK: {out} | {args.size:.0f}x{args.size:.0f}x{args.height:.2f}mm (12 tris, watertight)")
    return 0


def main():
    p = argparse.ArgumentParser(description="STL inspect & safe Sidewinder X2 plate packer")
    sub = p.add_subparsers(dest="cmd", required=True)

    pi = sub.add_parser("inspect", help="Inspect STL dimensions, Z=0 flush, floating islands, and brim warnings")
    pi.add_argument("files", nargs="+", help="Binary STL file(s)")
    pi.add_argument("--watertight", action="store_true", help="Also verify non_manifold == 0 edges")
    pi.add_argument("--allow-floating", action="store_true", help="Do not fail on floating islands (zmin > 0.5mm)")

    pp = sub.add_parser("pack", help="Pack STLs onto a centered 300x300 plate (supports N*file.stl syntax)")
    pp.add_argument("parts", nargs="+", help="STL paths, optionally prefixed with N* (e.g. 5*Piece_Settlement.stl)")
    pp.add_argument("-o", "--output", required=True, help="Output combined plate STL")
    pp.add_argument("--gap", type=float, default=8.0, help="Minimum XY clearance between parts in mm (default: 8)")
    pp.add_argument("--bed-limit", type=float, default=260.0, help="Max XY footprint in mm (default: 260)")

    pz = sub.add_parser("ztest", help="Generate a fast single-layer Z-offset squish test square")
    pz.add_argument("-o", "--output", default="/tmp/Test_FirstLayer_Square_40mm.stl", help="Output STL path")
    pz.add_argument("--size", type=float, default=40.0, help="Square width/depth in mm (default: 40)")
    pz.add_argument("--height", type=float, default=0.24, help="Layer height in mm (default: 0.24)")

    args = p.parse_args()
    if args.cmd == "inspect":
        sys.exit(cmd_inspect(args))
    elif args.cmd == "pack":
        sys.exit(cmd_pack(args))
    else:
        sys.exit(cmd_ztest(args))


if __name__ == "__main__":
    main()
