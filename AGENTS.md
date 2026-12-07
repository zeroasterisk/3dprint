# Agent Operations & Knowledge Base (`zeroasterisk/3dprint`)

This file is the single source of truth for **any agent on any host** (macOS workstation, Linux NAS, or fresh session) picking up 3D-printing or CAD work in this repository.

## 1. Session Start Protocol (Mac or NAS)

1. Run `git pull --rebase` to sync the latest queue, STLs, and scripts.
2. Read **`PRINT_QUEUE.md`** for the currently loaded spool, active print job, and next batch.
3. Read **`plugins/3dprinter/skills/3dprinter/SKILL.md`** for mandatory pre-slice gates, CLI flags, and failure triage.
4. Check live printer state before proposing or starting a job:
   ```bash
   plugins/3dprinter/skills/3dprinter/scripts/octopi.py status
   plugins/3dprinter/skills/3dprinter/scripts/octopi.py snapshot /tmp/bed.jpg
   ```
5. **State-Update Rule:** After completing a print, tuning a tolerance, or changing any CAD/STL, update `PRINT_QUEUE.md` (and `models.json` / renders if STLs changed) and `git push` so the next agent sees ground truth.

---

## 2. Host & NAS Setup (Zero-Dependency Python CLIs)

All three operational tools live in `plugins/3dprinter/skills/3dprinter/scripts/` and use **Python 3 stdlib only** (no `pip install` needed):

| Script | Purpose | Host Requirements |
| :--- | :--- | :--- |
| `octopi.py` | Status, webcam snapshot, upload/start, job control, gyroid-safe ETA, bed present, purge. | Python 3 + `~/.config/octopi/config.json` (`chmod 600`, **never commit**). |
| `plate_tools.py` | STL inspect (`--watertight`, bbox, `Z = 0` check), multi-STL plate packing (`pack`), 2-min Z-offset test (`ztest`). | Python 3 only. |
| `slice_x2.py` | Safe Sidewinder X2 CuraEngine wrapper (locks `cool_min_temperature`, audits `M104`, patches header, enforces ABL + Layer 0 armor). | Python 3 + UltiMaker Cura / `CuraEngine`. Auto-detects macOS Cura or `CuraEngine` in `PATH`; on a Linux NAS set `CURA_ENGINE=/path/to/CuraEngine` and `CURA_RES=/path/to/cura/resources` if non-standard. |

**OctoPi config file (`~/.config/octopi/config.json`, local-only, `chmod 600`):**
```json
{
  "url": "http://octopi.local",
  "api_key": "<OCTOPRINT_API_KEY>"
}
```
- **Tailscale fallback URL:** `http://100.117.250.121` (switch anytime with `octopi.py set-url http://100.117.250.121`).
- **Blender CAD generation:** Requires Blender 5.3 (`--background --python <script.py>`). All exported STLs live in `<project>/stl/` so a NAS without Blender can still inspect, pack, slice, and print any existing STL directly.
- **Never commit:** `*.gcode` (already `.gitignore`d) or `~/.config/octopi/config.json`.

---

## 3. Calibrated Hardware & Filament Profile (Artillery Sidewinder X2)

Validated on physical prints — do not drift from these defaults without re-running a Fit-First test:

- **Machine:** Artillery Sidewinder X2 *(never X1)* · `300 × 300 × 400 mm` · `0.4 mm` Volcano direct-drive (`0.8 mm` retraction at `25 mm/s`, `0` Z-hop).
- **Bed:** Tempered glass with slight center crown. Every `slice_x2.py` G-code runs `G28` → `G29` → `M420 S1` ABL + front-left prime line. Wipe with IPA every 5–6 prints. Let glass cool to `<= 30 °C` before removing parts.
- **Layer 0 Armor:** `0.24 mm` height, `100%` flow, `15 mm/s`, `65 °C` bed (`60 °C` body).
- **Matte PLA Calibration (e.g. Matte Blue PLA `190–230 °C`, printed at `210 °C`):**
  - `material_flow = 100%`, `xy_offset = -0.10 mm` (`-0.05 mm` for snug non-interlock parts like the Pasta Box).
  - `xy_offset_layer_0 = 0.0` whenever `--brim > 0` or printing curved/narrow pedestals brimless (`--preset tall --brim 0`).
  - `cool_min_temperature = <print_temp>` and `cool_fan_speed_min = cool_fan_speed_max = <fan%>` (critical: raw CuraEngine CLI otherwise drops nozzle temp mid-print AND defaults fan to `100%` `M106 S255` even when `cool_fan_speed` is set — `slice_x2.py` locks both and fails non-zero on any mid-print `M104` drop or `M106` fan exceedance).
- **Silk / Dual-Color Co-Extruded PLA Calibration (`--silk` Armor Mode in `slice_x2.py`):**
  - Dual-color silk PLA contains elastomer sheen additives and delaminates mid-body if blasted with `90–100%` fan at mid-range temps.
  - Always slice Silk/Dual-Color structural figures with **`--silk --temp <upper_spec>`** (e.g. `225 °C` on a `200–230 °C` spool): locks **`cool_fan_speed_min/max = 35%`**, **`flow = 103%`**, **`0.20 mm` layers**, **`6` walls**, **`60%` gyroid**, **`20/25 mm/s`** slow walls/infill, and prefer `--brim 0` on `>= Ø15 mm` bases so glass self-release (`<= 30 °C`) avoids prying shear torque.
- **Brim Policy:**
  - `Ø18 mm+` circular beveled bases (Catan Spear-Knights, Cities, Settlements, City Walls) print **brimless (`--brim 0`)** on clean `65 °C` glass — zero X-Acto cleanup.
  - Tall rectangular boxes (`> 100 mm` tall, sharp 90° corners like the Pasta Box) use `--brim 4` to prevent corner warp.
  - Tall narrow footprints (`< 16 mm` base) use `--preset tall` (`4 mm` brim).
- **Z-Offset vs. Clog Rule:** Always run `octopi.py present` + `snapshot` before diagnosing. Mid-air extrude OK + ghostly/translucent Layer 0 = **`Z-offset` too low** (not a clog). Fix via **`ReadyPrint > Tool > More`** → `Z=0` → tap `Z+0.025` (silent, no readout) until light paper drag → **`EEPROM SAVE` (`M500`)** → verify with 2-min `plate_tools.py ztest`.

---

## 4. Locked Mechanical Contracts (Do Not Break)

Physical prints already exist for these interfaces. Any future CAD edit must preserve exact mating geometry:

1. **Catan Sea Border Dovetails (`catan/scripts/build_board_core.py`):**
   - Calibrated 2-curve male (`-0.68 mm`) and female (`+0.14 mm`) clearances; all 6 Sea Border pieces + Barbarian Track + 2 Dock Plugs are already printed in Matte Blue PLA.
2. **Catan Spear-Knight System (`catan/scripts/build_spear_knights.py` + `catan/scripts/audit_spear_system.py`):**
   - **Locked Universal Spear (`CK_Knight_Active_Spear.stl`):** `14.1 × 41.5 × 4.0 mm`, prints flat on `Z = 0` (`--brim 0`), collarless continuous `2.8°` taper (`SHAFT_BOT 2.60 × 2.40 mm` → `SHAFT_TOP 3.80 × 3.40 mm` over `SEAT_DEPTH = 12.8 mm`, `TAPER_CLEAR = 0.06 mm`). Physical fit confirmed by Alan ("socket felt fantastic").
   - **Council-Approved Knights v3 (`CK_Knight_Lv1/2/3_Spear.stl`, Design B):** Counterbalanced `Ø18.0 mm` beveled plinth (`KNIGHT_X = -1.75 mm`, `+1.20 mm` radial margin inside `Ø20.4 mm` vertex pads) with a unified **`14.5°` diagonal through-body bore** across all 3 tiers. Hardened audit (`audit_spear_system.py`) enforces: `0.0 mm²` steep overhangs (`> 48.6°`), `min_bore_wall >= 2.04 mm` (`0.001 mm` ray epsilon), real-FDM-mass armed tipping angle `30.6°–32.2°` (`>= 30.0°`), `+8.1 mm` adjacent duel gap (`>= 8.0 mm`), `0` hits at `nominal / deep(-1mm) / tight(+1.5mm)` forward & 180° backwards, and `0` collisions across 360° armed board spins.
   - **Note on Existing Blue Set:** Matte Blue knights printed on Dec 4 used v2 (`10°` side cuff); they share the exact same `2.8°` taper and `41.5 mm` spear. All upcoming player sets (Red, Orange, White — and optional Blue reprint) use v3 (`14.5°` through-body).
3. **Wandering Towers (`wanderingtowers/scripts/reinforce_towers.py`):**
   - Walls thickened to `>= 2.3 mm`, `45°` vaulted ceilings (`~18 mm` bridge), `45°` corbels. 9 Core Towers, Ravenskeep + 10 Ravens, and Board Tiles 1–2 are already printed; Tiles 3–4 remain.
4. **Astronaut Lamp Knob (`astronaut_lamp_knob/`):**
   - Calibrated `6.02 mm` 9-rib bore for `6.0 mm` T18 split knurled shafts (completed).

---

## 5. Third-Party Food Playset Learnings (`food/`)

- **Pasta Playset (`food/Pasta+Playset_Pasta+Box,+Noodles,+Bowl+&+Funny+Fork.3mf`, *3DPmom* MakerWorld `#1516685`):**
  - Verified exact `1.0×` scale in `3D/3dmodel.model`:
    - `Pasta Box`: `100.6 × 35.6 × 130.8 mm` (3 open-bottom helical chutes + front window ceiling at `Z = 80.2 mm` + back window ceiling at `Z = 89.4 mm`).
    - `Pasta Box Bottom`: `100.0 × 35.0 × 6.2 mm` (separate snap-on base).
    - `12× Spiral Noodles`: `Ø22.69 × 32.50 mm` (`4 × 32.5 = 130.0 mm` per chute).
  - **CRITICAL Support Rule for Pasta Box:** Because the box is open at the bottom, standard `support_angle = 55` with `buildplate` tree supports will grow **44 g of unremovable tree trunks straight up inside the 3 helical chutes!** Slicing with `--walls 2 --infill 15 --xy-offset -0.05 --brim 4 --supports --support-type buildplate --support-structure tree --support-angle 82` targets **only** the two horizontal window ceilings (`15.1 g` exterior tree branches, verified **`0`** support extrusions inside the 3 chutes!). Always run a `;TYPE:SUPPORT` XY audit before printing open-bottom hollow models.
  - **CRITICAL Pause & Scale Rule for Spiral Noodles:** Strip any baked-in Bambu `M400` / filament-change pause when slicing the `12×` Spiral Noodles from the `.3mf`. Scale **XY to `92%` while keeping `Z = 100%`** (preserves exact `+5.2°/mm` helical pitch while giving smooth clearance inside Matte PLA chutes), `0.16 mm` layers, `4` walls, `40%` gyroid, `xy_offset = -0.10`, `xy_offset_layer_0 = -0.05`, `--brim 0`.

---

## 6. Key Project Links

- **GitHub Pages 3D Viewer:** https://zeroasterisk.github.io/3dprint/
- **Master Print Queue & Spool Plan:** [PRINT_QUEUE.md](PRINT_QUEUE.md)
- **3D Printer Skill & Guardrails:** [plugins/3dprinter/skills/3dprinter/SKILL.md](plugins/3dprinter/skills/3dprinter/SKILL.md)
- **Catan Print Guide & Spec:** [catan/PRINT_GUIDE.md](catan/PRINT_GUIDE.md) · [catan/DESIGN_SPEC.md](catan/DESIGN_SPEC.md)
