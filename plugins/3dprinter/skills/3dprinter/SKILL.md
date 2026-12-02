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
  version: "2.0.0"
---

# 3D Printer Workflow — Artillery Sidewinder X2 + OctoPi

Use the bundled zero-dependency CLIs in `scripts/` instead of writing ad-hoc shell/Python — they enforce our printer profile, temperature locks, and adhesion guardrails automatically.

## Hardware Profile (Source of Truth)

* **Printer:** Artillery Sidewinder X2 *(never X1)* · `300 × 300 × 400 mm` · `0.4 mm` Volcano direct-drive (`0.8 mm` retraction @ `25 mm/s`, `0` Z-hop)
* **Bed:** Tempered glass ultrabase with slight center crown → always run `G28` + `G29` + `M420 S1` ABL, wipe with IPA after ~5–6 prints, and print **Layer 0** at `0.24 mm`, `105%` flow, `15 mm/s`, `65 °C` (`60 °C` body) so outer edges stick cleanly.
* **OctoPi:** `http://octopi.local` (Tailscale `100.117.250.121`), creds local-only in `~/.config/octopi/config.json` (`chmod 600`).

## Bundled CLI Utilities

All paths are relative to this skill directory (`plugins/3dprinter/skills/3dprinter/`):

```bash
# 1. Inspect STLs (bbox, Z=0 flush, watertight, flags tall/narrow bases needing brim)
scripts/plate_tools.py inspect <file1.stl> [file2.stl ...]
scripts/plate_tools.py pack <a.stl> <b.stl> -o plate.stl [--gap 10]
scripts/plate_tools.py ztest -o /tmp/ztest.stl   # 2-min 40x40x0.24mm Layer-0 squish check

# 2. Safe Sidewinder X2 slicer (enforces cool_min_temperature, M104 audit, header patch)
scripts/slice_x2.py <input.stl> -o <out.gcode> --temp <C> --preset <flat|interlock|tall>

# 3. OctoPi control, real gyroid-aware ETA, history, webcam, bed present, and nozzle purge
scripts/octopi.py status
scripts/octopi.py snapshot /tmp/bed.jpg
scripts/octopi.py present                    # Lift Z+15 & slide bed forward for clear view
scripts/octopi.py eta <local.gcode>          # True layer + real ETA (immune to gyroid byte-bias)
scripts/octopi.py history                    # Recent OctoPi prints & durations
scripts/octopi.py upload <file.gcode> --folder alan --select --print
scripts/octopi.py job <start|pause|resume|cancel>
scripts/octopi.py purge --temp 220 --amount 50
```

## Decision & Pushback Gates (Before Slicing / Starting)

1. **Spool & Temp Gate (Always Confirm):** Whenever filament changes or is unconfirmed, ask Alan for the **spool's printed temperature range** before slicing (`slice_x2.py` requires `--temp`). Matte PLA swells more than glossy PLA — keep body `flow = 100%` (not `103%`).
2. **Fit-First Gate (Push Back Before Long Batches):** Before any multi-hour interlocking print (`> 2 hrs`), push back and run a **3 mm tall, 10–15 min multi-step fit ladder** (distinguish steps visually with notches or back-edge curves). Bake winning clearances into CAD when preserving compatibility with already-printed parts.
3. **Adhesion Preset Gate (`plate_tools.py inspect` flags this):**
   * `--preset flat`: wide flat bases (`>= 20 mm`) → 2-loop skirt, `0.20 mm` layers, `0.24 mm / 105% / 65 °C` Layer 0.
   * `--preset interlock`: mating Catan/playset parts → `flow = 100%`, `xy_offset = -0.10 mm`, `4` walls, `25%` gyroid, `5` top/bottom.
   * `--preset tall`: narrow figures (base `< 20 mm`, height `> 15 mm`) → **forces `4 mm` brim + `xy_offset_layer_0 = 0.0`** so nozzle drag never knocks them loose.
4. **Support-Free Gate:** Default `support_enable = false`. If a model needs interior supports or has walls `< 1.4 mm`, fix the mesh in Blender first — see [references/cad-and-publishing.md](references/cad-and-publishing.md).

## Print Lifecycle & Monitoring Protocol

1. **Pre-Start:** Inspect `octopi.py snapshot` to confirm a clear bed. Once Alan approves prepping + starting, chain straight into upload & start without stalling.
2. **Early-Layer Watchdog (Critical First 30 Min):** Use `schedule` (`*/5 * * * *`, `MaxIterations: 6`) to inspect webcam snapshots every 5 minutes through Layer 0–1. Verify solid fill (not wispy outlines) and zero lifting — cancel immediately if peeling or spaghetti appears.
3. **Mid-Print & Completion:** Once Layers 0–1 are solid, switch to hourly checks and use `octopi.py eta <local.gcode>` for real time remaining (OctoPrint's built-in ETA lies wildly on gyroid infill). At completion, confirm heaters `0 °C`, inspect final snapshot, and remind Alan to let the glass bed cool to `<= 30 °C`.
4. **Failure Triage & Z-Offset Walkthrough (Walk Alan Through Basics Clearly):**
   * **Webcam humility:** The single top-down camera cannot see directly beneath the extruder head at front-left — never diagnose a clog from a blocked purge view; run `octopi.py present` + `snapshot` to inspect the open bed.
   * **Mid-air extrude OK + translucent/ghostly Layer 0 tracks = `Z-offset` too low** (nozzle sealed against glass), NOT a clog. Guide Alan step-by-step on the touchscreen (**`ReadyPrint > Tool > More`** — note `Z+0.025` gives no number/beep!): paper on center → tap **`Z=0`** → tap **`Z+0.025`** (UP) or **`Z-0.025`** (DOWN) until light scratchy drag → tap **`EEPROM SAVE` (`M500`)**.
   * **Verify before long runs:** After any Z-offset or bed adjustment, run a 2-minute `plate_tools.py ztest` square and confirm solid opaque Layer 0 on webcam before starting multi-hour prints.
5. **Repo Discipline:** Commit and push skill, script, profile, and STL updates to `zeroasterisk/3dprint`. Only `~/.config/octopi/config.json` stays local.
