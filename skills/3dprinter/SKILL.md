---
name: 3dprinter
description: Design, inspect, slice, and troubleshoot FDM 3D prints specifically for Alan's Artillery Sidewinder X2 (300x300x400 mm, 0.4 mm direct-drive Titan extruder, tempered glass bed) using Blender 5.3, Cura / PrusaSlicer, and watertight support-free CAD practices. Use whenever designing 3D-printable models, reviewing STL/3MF/G-code files, tuning slicer settings, diagnosing print failures (supports, delamination, bed adhesion), or publishing projects to zeroasterisk/3dprint.
---

# 3D Printer Skill — Artillery Sidewinder X2 Workflow

## Hardware Profile (Source of Truth)

* **Printer:** **Artillery Sidewinder X2** *(NOT Sidewinder X1 — always verify slicer machine profile is SW-X2!)*
* **Build Volume:** `300 × 300 × 400 mm`
* **Extruder / Nozzle:** Direct-drive Titan extruder, `0.4 mm` Volcano nozzle (`1.75 mm` PLA)
* **Bed:** Tempered glass ultrabase with ABL (`G29` in start G-code)
* **Canonical Slicer Profile:** `profiles/sidewinder_x2_pla.ini` in `zeroasterisk/3dprint`
  * Nozzle: `210 °C` · Bed: `60 °C`
  * Retraction: `0.8 mm` @ `25 mm/s` · Z-hop (`retract_lift`): `0`
  * Extrusion multiplier: `1.03`
  * Layer height: `0.20 mm` standard (`0.12–0.16 mm` for miniatures/figurines)
  * Cooling: fan OFF for layers 1–3, ramp to `80–100%` by layer 6
  * Speeds: `25 mm/s` outer wall, `35 mm/s` inner wall, `45 mm/s` infill, `20 mm/s` first layer, `150 mm/s` travel

---

## Core Design Rules (Zero Supports, Thick Walls, Easy Bed Release)

These rules exist to prevent the three most common Sidewinder X2 print failures (over-supporting hollow parts, thin-wall delamination during support removal, and stubborn glass-bed adhesion):

1. **Design Support-Free by Default (`support_material = 0` / `Generate Support = OFF`)**
   * Never rely on slicer supports inside hollow cavities (like board-game towers) — dense interior supports waste huge amounts of filament/time and crack thin walls when pried out.
   * Keep all overhangs `<= 45°` from vertical (`>= 45°` upward slope from horizontal).
   * **Hollow ceilings / internal roofs:** If a model has a wide flat ceiling (`> 20 mm` span) over a hollow cavity, **build an internal vaulted dome or stepped `45°` corbel ceiling directly into the mesh** to shrink the center bridge span to `<= 15–18 mm`. The Sidewinder X2 bridges `<= 18 mm` cleanly without supports.
   * **Flared outer rims / battlements:** Add a `45°` chamfered corbel underneath the overhang instead of leaving a steep `60–90°` ledge.

2. **Wall Thickness & Strength**
   * Minimum structural wall thickness: **`>= 2.0–2.4 mm`** (`3` to `4` perimeters at `0.4 mm` nozzle / `0.42–0.45 mm` line width).
   * **Red flag audit:** Before slicing third-party MakerWorld / Printables `.3mf` or `.stl` models, inspect wall thickness by Z-slice. Walls under `1.4 mm` (only 2–3 lines) delaminate easily under torque or support removal — thicken inner walls in Blender before printing.
   * Default infill: `15–20% gyroid`, `4` top / `4` bottom solid layers.

3. **Tolerances & Fit (Sidewinder X2 Direct-Drive PLA)**
   * Sliding / interlocking puzzle joints: `0.20–0.22 mm` XY clearance.
   * Drop-in emblem / insert pockets (e.g. Raven inserts): `+0.22–0.24 mm` Minkowski XY dilation, recessed `0.15 mm` sub-flush if parts slide over them.
   * Press-fit shaft / knob splines: generate S / M / L tolerance variants (`+0.10`, `+0.20`, `+0.30 mm`) + a quick 3-minute fit test gauge.
   * Bottom elephant-foot chamfer: `0.40–0.50 mm` at `45°` on all base perimeters so first-layer squish never binds joints.

4. **Bed Adhesion & Safe Removal on the Glass Bed**
   * **Wide flat parts** (tiles, sea borders, terrain hexes, towers): **Use `Skirt` (`2` loops, `4 mm` distance) — NOT `Brim`** (`brim_width = 0`).
   * **Tall / narrow-footprint figures** (base `< 20 mm`, height `> 15 mm` — e.g. Catan Knights, Cities, Metropolis, Wizards): **ALWAYS enable a `4 mm` brim** (`adhesion_type = brim`, `brim_width = 4.0`) and keep **`xy_offset_layer_0 = 0.0`**. Never shrink Layer 0 (`xy_offset_layer_0 < 0`) without a brim on small chamfered bases, or nozzle drag will pop them loose and cause spaghetti.
   * **Interlocking Precision Parts (Catan / Matte PLA):** Use **`material_flow = 100%`** + **`xy_offset = -0.10 mm`** (`4` walls, `25%` gyroid, `5` top/bottom layers) for durable, smooth-fitting joints instead of `103%` flow (which swells Matte PLA walls by `~0.10–0.15 mm` per side).
   * **Release technique:** Always let the tempered glass bed cool completely (`<= 28–30 °C`) before prying — PLA self-releases cleanly once cool. Painter's tape / blue tape or thin glue stick can also be used as a release interface.

---

## Pre-Slice Audit Checklist (Run Before Every Print!)

When the user asks to prepare, review, or slice a model (especially downloaded `.3mf` / `.stl` files or `.gcode` outputs):

1. **Verify Printer Profile in G-code / Slicer:** Confirm `Artillery Sidewinder X2` (not X1), `300×300` bed, `0.8 mm` retraction.
   * **CuraEngine CLI gotcha:** When slicing directly with `CuraEngine`, ALWAYS pass `-s cool_min_temperature=<print_temp>` (and `default_material_print_temperature`, `material_initial_print_temperature`, `material_final_print_temperature`) and `grep M104` on the output G-code to verify ZERO mid-print temperature drops! Without `cool_min_temperature`, raw `CuraEngine` defaults it to `0 °C` and cools the nozzle down on small upper layers.
   * **CuraEngine CLI gotcha:** When slicing directly with `CuraEngine`, ALWAYS pass `-s cool_min_temperature=<print_temp>` (and `default_material_print_temperature`, `material_initial_print_temperature`, `material_final_print_temperature`) and `grep M104` on the output G-code to verify ZERO mid-print temperature drops! Without `cool_min_temperature`, raw `CuraEngine` defaults it to `0 °C` and cools the nozzle down on small upper layers.
2. **Verify `support_enable = False`:** If supports are ON, stop and check whether the model is already "NoSupport" or can be made support-free via a `45°` corbel / vaulted ceiling in Blender.
3. **Verify `adhesion_type = skirt`** (not `brim`) unless narrow footprint requires a brim.
4. **Verify Mesh Integrity in Blender 5.3:**
   * `non_manifold == 0` edges (use Blender `MANIFOLD` boolean solver + `COLLECTION` operand for multi-piece unions/cuts).
   * Bottom sits flush at `Z = 0.000 mm`.
   * Wall thickness `>= 2.0 mm` on load-bearing/hollow shells.
   * Physically test-fit mating parts (e.g., 6 wizards inside a tower cavity) and render a quick Cycles cutaway to visually inspect before exporting STLs.

---

## OctoPi Remote Printing & Proactive Monitoring Protocol

* **Host:** `http://octopi.local` (Tailscale IP `100.117.250.121`, OctoPrint 2.x)
* **Credentials (secret, local-only):** `~/.config/octopi/config.json` (`chmod 600`, never commit)
* **CLI Tool (committed in repo):** `wanderingtowers/scripts/octopi.py`
  * Check status: `python3 scripts/octopi.py status`
  * Check bed via webcam: `python3 scripts/octopi.py snapshot /tmp/bed.jpg`
  * Upload & select: `python3 scripts/octopi.py upload <file.gcode> --folder alan --select`
  * Start print: `python3 scripts/octopi.py job start`

### Proactive Print Lifecycle Checklist
1. **Before Starting Any Print:**
   * **Verify webcam snapshot:** Inspect the bed image to confirm it is clear of prior prints/debris.
   * **Verify filament & temperature:** Confirm which filament/spool is loaded and **ask Alan for the spool's printed temperature range** whenever filament changes or is unconfirmed before slicing/printing.
   * **Extruder purge (when uncertain or after spool change):** If the loaded filament color/state is unknown or freshly swapped, run a front-left corner purge (`X5 Y5 Z70`, `+5 °C` over print temp, `E50 F180`, `E-2 F1500`) to flush the nozzle.
   * **Auto-bed-leveling (`G29`):** Default to running `G28` + `G29` ABL (in start G-code or prior to print + `M500`) whenever in doubt—especially after bed clearing, tape changes, or long idle periods.
   * **No unnecessary stalling:** Once Alan approves prepping and printing, chain straight from purge/ABL into starting the print rather than waiting for a second confirmation.
2. **During the Print (Proactive Checkpoints):**
   * Inspect webcam snapshots at critical checkpoints:
     * **First layers (~5–15 min in):** Check bed adhesion, skirt/first-layer squish, and flat emblem/base quality.
     * **Mid-print (~25–50% or first major overhang/corbel/vault transition):** Check for stringing, layer shifts, or detachment; pause/cancel immediately if a failure is visible.
     * **Near completion (~85–95%):** Verify top battlements/features are clean.
   * Use `schedule` (one-shot timers) when monitoring an active print in a live session so check-ins happen automatically without polling.
3. **After the Print:**
   * Inspect a **final webcam snapshot** to verify clean completion, confirm heaters are off (`0 °C`), and remind Alan to let the glass bed cool (`<= 28–30 °C`) before removal.
4. **Repo Discipline (Nothing Local-Only Except Secrets):**
   * **Always commit and push** updates to `skills/3dprinter/SKILL.md`, CLI tools (`scripts/octopi.py`, generator scripts), slicer profiles (`profiles/`), and non-secret config changes to `zeroasterisk/3dprint` (and `registry.toml` in `zeroasterisk/skills` when adding skills). Only credentials/API keys stay local-only.

---

## Publishing Convention (`zeroasterisk/3dprint`)

Every project in `~/Workspaces/3dprint/<project>/` follows:
* `stl/` — Watertight binary STLs (bottom at `Z = 0`, pre-oriented for print bed).
* `scripts/` — Reproducible Blender 5.3 Python generators.
* `renders/` — Cycles review renders & hero thumbnail.
* `models.json` & `index.html` — Three.js interactive STL viewer linked from root `index.html` and `README.md` for GitHub Pages (`https://zeroasterisk.github.io/3dprint/`).
