#!/usr/bin/env python3
"""Safe Artillery Sidewinder X2 CuraEngine CLI wrapper.

Enforces:
- Mandatory --temp (prevents slicing without confirming spool temp range)
- Sidewinder X2 300x300x400 bed, 0.8mm direct-drive retraction, 0 Z-hop
- G28 + G29 + M420 S1 ABL + prime line
- Crowned-glass Layer 0 armor (0.24mm, 105% flow, 15mm/s, 65C -> 60C bed)
- Locked cool_min_temperature (prevents CuraEngine CLI mid-print nozzle cooldown!)
- Automatic M104 audit (exits non-zero if any mid-print temp drop exists)
- Automatic CuraEngine header patching (;TIME, ;Filament used, bounds)
- Tall-part 4mm brim guardrail (--preset tall locks xy_offset_layer_0 = 0.0)
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)
from plate_tools import find_floating_islands, read_stl

CURA_APP = Path("/Applications/UltiMaker Cura.app")
_ENV_ENGINE = os.environ.get("CURA_ENGINE")
_ENV_RES = os.environ.get("CURA_RES")
CURA_ENGINE = (
    Path(_ENV_ENGINE)
    if _ENV_ENGINE
    else (
        CURA_APP / "Contents/Frameworks/CuraEngine"
        if (CURA_APP / "Contents/Frameworks/CuraEngine").is_file()
        else Path(shutil.which("CuraEngine") or "/usr/bin/CuraEngine")
    )
)
CURA_RES = (
    Path(_ENV_RES)
    if _ENV_RES
    else (
        CURA_APP / "Contents/Resources/share/cura/resources"
        if (CURA_APP / "Contents/Resources/share/cura/resources").is_dir()
        else Path("/usr/share/cura/resources")
    )
)

PRESETS = {
    "flat": {
        "layer_height": 0.20,
        "wall_line_count": 3,
        "top_layers": 4,
        "bottom_layers": 4,
        "infill_sparse_density": 15,
        "material_flow": 100,
        "xy_offset": 0.0,
        "xy_offset_layer_0": 0.0,
        "adhesion_type": "skirt",
        "brim_width": 0.0,
        "speed_print": 40,
    },
    "interlock": {
        "layer_height": 0.20,
        "wall_line_count": 4,
        "top_layers": 4,
        "bottom_layers": 4,
        "infill_sparse_density": 15,
        "material_flow": 100,
        "xy_offset": -0.10,
        "xy_offset_layer_0": -0.05,
        "adhesion_type": "skirt",
        "brim_width": 0.0,
        "speed_print": 40,
    },
    "tall": {
        "layer_height": 0.16,
        "wall_line_count": 4,
        "top_layers": 5,
        "bottom_layers": 5,
        "infill_sparse_density": 25,
        "material_flow": 100,
        "xy_offset": -0.10,
        "xy_offset_layer_0": 0.0,
        "adhesion_type": "brim",
        "brim_width": 4.0,
        "speed_print": 35,
    },
}


def build_start_gcode(temp: int, bed_l0: int) -> str:
    return (
        f"M140 S{bed_l0}\n"
        "M105\n"
        f"M190 S{bed_l0}\n"
        f"M104 S{temp}\n"
        "M105\n"
        f"M109 S{temp}\n"
        "G28 ; home all axes\n"
        "G29 ; Sidewinder X2 autolevel\n"
        "M420 S1 ; ensure ABL mesh active\n"
        "M117 Purge extruder\n"
        "G92 E0\n"
        "G1 Z1.0 F3000\n"
        "G1 X2 Y20 Z0.3 F5000.0\n"
        "G1 X2 Y200.0 Z0.3 F1500.0 E15\n"
        "G1 X2 Y200.0 Z0.4 F5000.0\n"
        "G1 X2 Y20 Z0.4 F1500.0 E30\n"
        "G92 E0\n"
        "G1 Z1.0 F3000\n"
        "M82 ;absolute extrusion mode"
    )


END_GCODE = (
    "M140 S0\n"
    "M107\n"
    "G91 ; relative positioning\n"
    "G1 Z5.0 F3000 ; lift nozzle safely\n"
    "G90 ; absolute positioning\n"
    "G1 X0 Y280 F1500 ; present finished print\n"
    "M104 S0 ; turn off hotend\n"
    "M140 S0 ; turn off bed\n"
    "M106 S0 ; turn off fan\n"
    "M84 ; disable motors\n"
    "M82 ;absolute extrusion mode"
)


def audit_gcode(gcode_path: Path, expected_temp: int, expected_fan: int) -> None:
    text = gcode_path.read_text(errors="replace")
    lines = text.splitlines()
    # Check for ANY mid-print M104 below expected_temp or M106 above expected_fan (before end gcode)
    end_idx = max(0, len(lines) - 25)
    bad_temp = []
    bad_fan = []
    max_s = expected_fan * 2.55 + 2.0
    for idx, line in enumerate(lines[:end_idx], start=1):
        s = line.strip()
        m = re.match(r"^M104\s+S([0-9.]+)", s)
        if m:
            t = float(m.group(1))
            if t < expected_temp - 0.5:
                bad_temp.append((idx, s))
        mf = re.match(r"^M106\s+S([0-9.]+)", s)
        if mf:
            fv = float(mf.group(1))
            if fv > max_s:
                bad_fan.append((idx, s))
    if bad_temp:
        print(f"ERROR: Found mid-print M104 temp drop(s) in {gcode_path}: {bad_temp[:5]}", file=sys.stderr)
        sys.exit(2)
    if bad_fan:
        print(f"ERROR: Found M106 fan > {expected_fan}% (S>{max_s:.1f}) in {gcode_path}: {bad_fan[:5]}", file=sys.stderr)
        sys.exit(2)


def patch_header(gcode_path: Path, stdout_text: str) -> dict:
    info = {}
    for key in ("TIME", "Filament used", "MINX", "MINY", "MINZ", "MAXX", "MAXY", "MAXZ"):
        m = re.search(rf";{re.escape(key)}:([^\r\n]+)", stdout_text)
        if m:
            info[key] = m.group(1).strip()

    s = gcode_path.read_text(errors="replace")
    replacements = {
        ";TIME:6666": f";TIME:{info.get('TIME', '6666')}",
        ";Filament used: 0m": f";Filament used: {info.get('Filament used', '0m')}",
        ";MINX:2.14748e+06": f";MINX:{info.get('MINX', '0')}",
        ";MINY:2.14748e+06": f";MINY:{info.get('MINY', '0')}",
        ";MINZ:2.14748e+06": f";MINZ:{info.get('MINZ', '0')}",
        ";MAXX:-2.14748e+06": f";MAXX:{info.get('MAXX', '0')}",
        ";MAXY:-2.14748e+06": f";MAXY:{info.get('MAXY', '0')}",
        ";MAXZ:-2.14748e+06": f";MAXZ:{info.get('MAXZ', '0')}",
    }
    for k, v in replacements.items():
        s = s.replace(k, v, 1)
    gcode_path.write_text(s)
    return info


def main():
    p = argparse.ArgumentParser(description="Safe Artillery Sidewinder X2 CuraEngine Slicer")
    p.add_argument("stl", help="Input binary STL path")
    p.add_argument("-o", "--output", required=True, help="Output .gcode path")
    p.add_argument("--temp", type=int, required=True, help="Nozzle print temperature in C (confirm spool range!)")
    p.add_argument("--preset", choices=sorted(PRESETS.keys()), default="interlock", help="Slicer preset")
    p.add_argument("--bed", type=int, default=60, help="Body bed temp in C (default: 60)")
    p.add_argument("--bed-l0", type=int, default=65, help="Layer 0 bed temp in C (default: 65)")
    p.add_argument("--layer-height", type=float, help="Override layer height (mm)")
    p.add_argument("--walls", type=int, help="Override wall_line_count")
    p.add_argument("--infill", type=int, help="Override infill_sparse_density (%%)")
    p.add_argument("--infill-pattern", choices=["gyroid", "cubic", "lightning"], default="gyroid", help="Infill pattern (default: gyroid; lightning saves ~55%% time & filament on large hollow sculptures)")
    p.add_argument("--outer-wall-speed", type=int, help="Override outer wall speed_wall_0 in mm/s (keep 25 for crisp fuzzy skin)")
    p.add_argument("--xy-offset", type=float, help="Override body xy_offset (mm)")
    p.add_argument("--brim", type=float, help="Enable brim with width in mm (forces xy_offset_layer_0=0)")
    p.add_argument("--fan", type=int, help="Override part-cooling fan speed %% (default: 90; use 35 for Silk PLA)")
    p.add_argument("--flow", type=int, help="Override body material_flow %% (default: 100; use 103 for Silk PLA)")
    p.add_argument("--speed", type=int, help="Override print/wall/infill speed in mm/s (use 25 for Silk PLA)")
    p.add_argument("--silk", action="store_true", help="Silk/Dual-Color PLA Z-bond armor (fan=35%%, flow=103%%, speed=25mm/s, 0.20mm, 6 walls, 60%% gyroid)")
    p.add_argument("--bottom-layers", type=int, help="Override bottom_layers (e.g., 12 for solid weighted bases)")
    p.add_argument("--supports", action="store_true", help="Enable supports (off by default)")
    p.add_argument("--support-type", choices=["buildplate", "everywhere"], default="buildplate", help="Support placement when --supports is set (default: buildplate)")
    p.add_argument("--support-structure", choices=["tree", "normal"], default="tree", help="Support structure when --supports is set (default: tree)")
    p.add_argument("--support-angle", type=int, default=55, help="Support overhang angle in degrees (default: 55)")
    p.add_argument("--fuzzy-skin", action="store_true", help="Enable ceramic stoneware exterior fuzzy skin (outside only; keeps inner sockets smooth)")
    p.add_argument("--fuzzy-thickness", type=float, default=0.12, help="Fuzzy skin thickness in mm (default: 0.12 for minimal unglazed stoneware)")
    p.add_argument("--fuzzy-point-dist", type=float, default=0.45, help="Fuzzy skin point distance in mm (default: 0.45 for OctoPi-safe fine micro-grain)")
    p.add_argument("--allow-floating", action="store_true", help="Override pre-slice floating-island gate (zmin > 0.5mm)")
    args = p.parse_args()

    if not CURA_ENGINE.is_file():
        print(f"CuraEngine not found at {CURA_ENGINE}", file=sys.stderr)
        sys.exit(1)

    stl_path = Path(args.stl)
    if not stl_path.is_file():
        print(f"STL not found: {stl_path}", file=sys.stderr)
        sys.exit(1)

    if not args.allow_floating:
        tris = read_stl(stl_path)
        _total_isl, floating = find_floating_islands(tris)
        if floating:
            z_preview = ", ".join(f"{z:.2f}mm" for z in floating[:5])
            print(
                f"ERROR: Floating disconnected island(s) in {stl_path}: "
                f"count={len(floating)} (minZ=[{z_preview}]). "
                f"Fix the CAD/STL or pass --allow-floating to override.",
                file=sys.stderr,
            )
            sys.exit(2)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    cfg = dict(PRESETS[args.preset])
    cfg["cool_fan_speed"] = 90
    cfg["speed_wall_0"] = 25
    cfg["speed_wall_x"] = 35
    cfg["speed_infill"] = 45
    if args.silk:
        cfg["layer_height"] = 0.20
        cfg["wall_line_count"] = max(cfg["wall_line_count"], 6)
        cfg["infill_sparse_density"] = max(cfg["infill_sparse_density"], 60)
        cfg["material_flow"] = 103
        cfg["cool_fan_speed"] = 35
        cfg["speed_print"] = 25
        cfg["speed_wall_0"] = 20
        cfg["speed_wall_x"] = 25
        cfg["speed_infill"] = 25
    if args.layer_height is not None:
        cfg["layer_height"] = args.layer_height
    if args.walls is not None:
        cfg["wall_line_count"] = args.walls
    if args.bottom_layers is not None:
        cfg["bottom_layers"] = args.bottom_layers
    if args.infill is not None:
        cfg["infill_sparse_density"] = args.infill
    if args.xy_offset is not None:
        cfg["xy_offset"] = args.xy_offset
    if args.fan is not None:
        cfg["cool_fan_speed"] = args.fan
    if args.flow is not None:
        cfg["material_flow"] = args.flow
    if args.speed is not None:
        cfg["speed_print"] = args.speed
        cfg["speed_wall_0"] = min(25, args.speed)
        cfg["speed_wall_x"] = args.speed
        cfg["speed_infill"] = max(args.speed, 60)
    if args.outer_wall_speed is not None:
        cfg["speed_wall_0"] = args.outer_wall_speed
    if args.brim is not None:
        if args.brim > 0:
            cfg["adhesion_type"] = "brim"
            cfg["brim_width"] = args.brim
            cfg["xy_offset_layer_0"] = 0.0
        else:
            cfg["adhesion_type"] = "skirt"
            cfg["brim_width"] = 0.0

    env = os.environ.copy()
    env["CURA_ENGINE_SEARCH_PATH"] = f"{CURA_RES / 'definitions'}:{CURA_RES / 'extruders'}"

    cmd = [
        str(CURA_ENGINE),
        "slice",
        "-j",
        str(CURA_RES / "definitions/artillery_sidewinder_x1.def.json"),
        "-s", "machine_name=Artillery Sidewinder X2",
        "-s", "machine_width=300",
        "-s", "machine_depth=300",
        "-s", "machine_height=400",
        "-s", f"machine_start_gcode={build_start_gcode(args.temp, args.bed_l0)}",
        "-s", f"machine_end_gcode={END_GCODE}",
        "-s", "roofing_layer_count=0",
        "-s", "flooring_layer_count=0",
        "-s", f"layer_height={cfg['layer_height']}",
        "-s", "layer_height_0=0.24",
        "-s", f"wall_line_count={cfg['wall_line_count']}",
        "-s", f"top_layers={cfg['top_layers']}",
        "-s", f"bottom_layers={cfg['bottom_layers']}",
        "-s", f"infill_sparse_density={cfg['infill_sparse_density']}",
        "-s", f"infill_pattern={args.infill_pattern}",
        "-s", f"infill_sparse_thickness={cfg['layer_height']}",
        "-s", "material_diameter=1.75",
        "-s", f"default_material_print_temperature={args.temp}",
        "-s", f"material_print_temperature={args.temp}",
        "-s", f"material_print_temperature_layer_0={args.temp}",
        "-s", f"material_initial_print_temperature={args.temp}",
        "-s", f"material_final_print_temperature={args.temp}",
        "-s", f"cool_min_temperature={args.temp}",
        "-s", f"material_bed_temperature={args.bed}",
        "-s", f"material_bed_temperature_layer_0={args.bed_l0}",
        "-s", f"material_flow={cfg['material_flow']}",
        "-s", "material_flow_layer_0=100",
        "-s", f"xy_offset={cfg['xy_offset']}",
        "-s", f"xy_offset_layer_0={cfg['xy_offset_layer_0']}",
        "-s", "retraction_enable=true",
        "-s", "retraction_amount=0.8",
        "-s", "retraction_speed=25",
        "-s", "retraction_hop_enabled=false",
        "-s", f"speed_print={cfg['speed_print']}",
        "-s", f"speed_wall_0={cfg['speed_wall_0']}",
        "-s", f"speed_wall_x={cfg['speed_wall_x']}",
        "-s", f"speed_infill={cfg['speed_infill']}",
        "-s", "speed_layer_0=15",
        "-s", "speed_travel=150",
        "-s", "cool_fan_enabled=true",
        "-s", f"cool_fan_speed={cfg['cool_fan_speed']}",
        "-s", f"cool_fan_speed_min={cfg['cool_fan_speed']}",
        "-s", f"cool_fan_speed_max={cfg['cool_fan_speed']}",
        "-s", f"bridge_fan_speed={cfg['cool_fan_speed']}",
        "-s", f"bridge_fan_speed_2={cfg['cool_fan_speed']}",
        "-s", f"bridge_fan_speed_3={cfg['cool_fan_speed']}",
        "-s", f"skin_support_fan_speed={cfg['cool_fan_speed']}",
        "-s", f"support_supported_skin_fan_speed={cfg['cool_fan_speed']}",
        "-s", "cool_fan_full_layer=5",
        "-s", "cool_min_layer_time=8",
        "-s", "min_wall_line_width=0.34",
        "-s", f"support_enable={'true' if args.supports else 'false'}",
        "-s", f"support_type={args.support_type}",
        "-s", f"support_structure={args.support_structure}",
        "-s", f"support_angle={args.support_angle}",
        "-s", "support_z_distance=0.25",
        "-s", "support_line_width=0.4",
        "-s", "support_interface_enable=true",
        "-s", "support_interface_density=50",
        "-s", "support_interface_height=0.6",
        "-s", "support_tree_angle=45",
        "-s", "support_tree_branch_diameter=2.0",
        "-s", "support_tree_branch_diameter_angle=5",
        "-s", "support_tree_branch_distance=1.0",
        "-s", "support_tree_collision_resolution=0.2",
        "-s", "support_z_seam_away_from_model=true",
        "-s", f"adhesion_type={cfg['adhesion_type']}",
        "-s", "skirt_line_count=2",
        "-s", "skirt_gap=4",
        "-s", f"brim_width={cfg['brim_width']}",
        "-s", "center_object=true",
        "-s", "line_width=0.4",
        "-s", f"magic_fuzzy_skin_enabled={'true' if args.fuzzy_skin else 'false'}",
        "-s", "magic_fuzzy_skin_outside_only=true",
        "-s", f"magic_fuzzy_skin_thickness={args.fuzzy_thickness}",
        "-s", f"magic_fuzzy_skin_point_dist={args.fuzzy_point_dist}",
        "-e0",
        "-s", "material_diameter=1.75",
        "-s", "machine_nozzle_size=0.4",
        "-l", str(stl_path),
        "-o", str(out_path),
    ]

    res = subprocess.run(cmd, env=env, capture_output=True, text=True)
    combined = res.stdout + "\n" + res.stderr
    if res.returncode != 0:
        print(combined[-2000:], file=sys.stderr)
        sys.exit(res.returncode)

    info = patch_header(out_path, combined)
    audit_gcode(out_path, args.temp, cfg["cool_fan_speed"])

    sec = int(info.get("TIME", "0"))
    fil = info.get("Filament used", "?")
    grams = "?"
    if fil.endswith("m"):
        try:
            grams = f"{float(fil[:-1]) * 2.98:.1f}g"
        except ValueError:
            pass

    print(
        f"OK: {out_path} | preset={args.preset} temp={args.temp}C bed={args.bed_l0}->{args.bed}C fan={cfg['cool_fan_speed']}% flow={cfg['material_flow']}% "
        f"| time={sec // 3600}h {(sec % 3600) // 60}m | filament={fil} (~{grams}) "
        f"| X=[{info.get('MINX')},{info.get('MAXX')}] Y=[{info.get('MINY')},{info.get('MAXY')}] Z=[{info.get('MINZ')},{info.get('MAXZ')}] "
        f"| M104/M106 audit: PASS"
    )


if __name__ == "__main__":
    main()
