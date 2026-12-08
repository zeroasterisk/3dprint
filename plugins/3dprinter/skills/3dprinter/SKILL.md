---
name: 3dprinter
description: >-
  Design, inspect, slice, remotely print, and monitor FDM 3D prints on Alan's
  Artillery Sidewinder X2 (300x300x400 mm, 0.4 mm direct-drive Titan, tempered
  glass bed, OctoPi). Use when preparing STL/3MF/G-code files, checking print
  fits/tolerances, slicing with CuraEngine, operating OctoPi (status, webcam,
  upload, purge, ETA), diagnosing failures, or publishing to zeroasterisk/3dprint.
  Don't use for resin/SLA printing or non-3D-printing CAD tasks.
license: Apache-2.0
compatibility: Requires python3; slicing requires UltiMaker Cura (CuraEngine); CAD requires Blender 5.3.
metadata:
  author: zeroasterisk
  version: "2.3.0"
---

# 3D Printer Workflow — Artillery Sidewinder X2 + OctoPi

Run the bundled zero-dependency CLIs in `scripts/` instead of ad-hoc commands. They enforce printer settings, temperature locks, and adhesion guardrails.

## Hardware Profile

- **Printer:** Artillery Sidewinder X2 *(never X1)* · `300 × 300 × 400 mm` · `0.4 mm` Volcano direct-drive (`0.8 mm` retraction at `25 mm/s`, `0` Z-hop).
- **Bed:** Tempered glass with slight center crown. Always run `G28` + `G29` + `M420 S1` ABL. Wipe with IPA every 5–6 prints.
- **Layer 0:** `0.24 mm`, `100%` flow, `15 mm/s`, `65 °C` (`60 °C` body).
- **OctoPi:** `http://octopi.local` (Tailscale `100.117.250.121`). Keep credentials local-only in `~/.config/octopi/config.json` (`chmod 600`).

## CLI Utilities

Paths are relative to `plugins/3dprinter/skills/3dprinter/`:

```bash
# 1. Inspect STLs (bbox, Z=0 flush, watertight, tall/narrow brim check) & pack plates
scripts/plate_tools.py inspect <a.stl> [b.stl ...] --watertight
scripts/plate_tools.py pack <a.stl> <b.stl> -o plate.stl --gap 8
scripts/plate_tools.py ztest -o /tmp/ztest.stl   # 2-min 40x40x0.24mm squish check

# 2. Slice safely for Sidewinder X2 (locks cool_min_temperature + fan min/max, audits M104/M106, patches header)
#    On Linux/NAS, set CURA_ENGINE and CURA_RES if CuraEngine is not in PATH / /usr/share/cura/resources
#    Add --silk (fan=35%, flow=103%, 0.20mm, 6 walls, 60% gyroid, 20/25mm/s) for Silk/Dual-Color PLA Z-bonding!
scripts/slice_x2.py <in.stl> -o <out.gcode> --temp <C> --preset <flat|interlock|tall> [--silk] [--brim 0] [--supports --support-type buildplate --support-structure tree --support-angle 82]

# 3. Control OctoPi, compute real gyroid-safe ETA, inspect webcam, purge nozzle
scripts/octopi.py status
scripts/octopi.py snapshot /tmp/bed.jpg
scripts/octopi.py present                    # Lift Z+15 & slide bed forward
scripts/octopi.py eta <local.gcode>          # Real layer & ETA (gyroid-immune)
scripts/octopi.py history
scripts/octopi.py upload <file.gcode> --folder alan [--print]
scripts/octopi.py job <start|pause|resume|cancel>
scripts/octopi.py purge --temp 220 --amount 50
```

## Mandatory Gates (Before Slicing or Printing)

1. **Spool & Temp Gate:** When filament changes or is unconfirmed, ask for the spool's printed temperature range before slicing (`slice_x2.py` requires `--temp`). Keep body `flow = 100%` for Matte PLA.
2. **Fit-First & Real-World Hardware Measure-First Gate:** Before any interlocking batch `> 2 h`, run a fast 15–30 min test print (3 mm multi-step ladder with visual notches/curves, or 1 mating pair) and bake winning tolerances into CAD. **For ANY part mating to real-world hardware (razor blades, shafts, magnets, screws):** NEVER guess specs from memory or assert fit from a webcam photo — require exact measured dimensions, render a dimensioned overlay in the web viewer for user review, and print a fast 5-minute flat `2 mm` silhouette fit check before printing the full part.
3. **Proactive 3D Assembly & Balance Gate:** Before printing new mating or tall/cantilevered parts, run a Blender BVH audit on the **actual exported STLs**:
   - Spin parts `360°` on mating board/frame STLs to verify zero collisions.
   - Check worst-case insertion (e.g., 180° backwards) and adjacent-piece spacing.
   - For cantilevered/tall pieces, compute tipping angle using **real sliced G-code mass** (thin accessories print ~100% solid walls while thick bases print 25% infill — uniform CAD density overestimates stability). Target `>= 25°` tipping stability.
4. **Adhesion & Brim Gate:**
   - `--preset flat`: flat bases (`>= 20 mm`), `0.20 mm` layers, skirt only.
   - `--preset interlock`: mating parts, `flow = 100%`, `xy_offset = -0.10 mm`, `4` walls, `25%` gyroid, `5` top/bottom.
   - `--preset tall`: narrow bases (`< 16 mm`, height `> 15 mm`) → `4 mm` brim + `xy_offset_layer_0 = 0.0`.
   - **Avoid brims on curved pedestals when possible:** A `Ø18 mm+` beveled base prints cleanly brimless (`--preset tall --brim 0`, keeping `xy_offset_layer_0 = 0.0`) with zero X-Acto cleanup.
5. **Support-Free Gate (and Open-Bottom Tree Support Audit):** Keep `support_enable = false` for all custom CAD; fix overhangs `> 45°` or walls `< 1.4 mm` in Blender before slicing — see [references/cad-and-publishing.md](references/cad-and-publishing.md). When a third-party model requires exterior supports (e.g., open-bottom window cutouts like the Pasta Box), slice with `--supports --support-type buildplate --support-structure tree --support-angle 82` and **audit `;TYPE:SUPPORT` XY coordinates in the G-code** before printing to confirm zero tree branches snake inside open-bottom internal chutes.

## Print Monitoring & Failure Triage

1. **Pre-Start:** Inspect `octopi.py snapshot` to confirm a clear glass bed. After Alan approves start, upload and start immediately.
2. **Watchdog:** Inspect webcam snapshots at Layer 0–2 (`~8–10 min` after start). Confirm solid opaque fill and zero corner lift. Cancel immediately on peeling or spaghetti.
3. **Completion:** Use `octopi.py eta <local.gcode>` for true finish time. At completion, confirm heaters are `0 °C`, inspect final snapshot, and remind Alan to let glass cool to `<= 30 °C`.
4. **Z-Offset vs. Clog Triage (Walk Through Basics Clearly):**
   - Never diagnose a clog from a blocked front-left camera angle. Run `octopi.py present` + `snapshot` to see the open bed.
   - **Mid-air extrude OK + translucent/ghostly Layer 0 = `Z-offset` too low**, not a clog.
   - Touchscreen fix (**`ReadyPrint > Tool > More`** — note `Z+0.025` gives no number or beep): place paper on center → tap **`Z=0`** → tap **`Z+0.025`** (UP) or **`Z-0.025`** (DOWN) until light scratchy drag → tap **`EEPROM SAVE` (`M500`)**.
   - Verify with a 2-minute `plate_tools.py ztest` square before multi-hour runs.
5. **Repo Discipline:** Commit and push skill, script, profile, STL, and doc updates to `zeroasterisk/3dprint`. Remove superseded STLs and leave attribution for modified originals. Keep `~/.config/octopi/config.json` local only.
