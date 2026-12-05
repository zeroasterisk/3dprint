# Master Print Queue — Sidewinder X2

**Printer:** Artillery Sidewinder X2 (`300 × 300 × 400 mm`, `0.4 mm` nozzle, tempered glass bed, OctoPi at `http://octopi.local` / Tailscale `100.117.250.121`).  
**Spool Rule:** Batch parts that share the loaded spool across projects to cut filament swaps.  
**Agent Handoff:** Read [AGENTS.md](AGENTS.md) and [plugins/3dprinter/skills/3dprinter/SKILL.md](plugins/3dprinter/skills/3dprinter/SKILL.md) before slicing or starting jobs. Update checkboxes and `git push` whenever a batch completes.

---

## Live Print & Loaded Spool

- **Loaded Spool:** **Matte Blue PLA** (`190–230 °C`, running at `210 °C`, bed `65 °C → 60 °C`, `flow = 100%`).
- **Active Job (Started Dec 5, 2026 ~04:20 EST):**
  - [/] **Pasta Playset Box + Bottom** (`alan/ASX2_Pasta_Box_And_Bottom.gcode`, `18h 46m` sliced, `~189 g`, `0.20 mm` layers, `2` walls, `15%` gyroid, `xy_offset = -0.05`, `4 mm` brim, exterior `82°` buildplate tree supports — verified `0` internal chute supports).
  - **Last Checked (Dec 5, 16:51 EST):** `53.9%` complete (`210.0 °C` / `60.0 °C`), webcam confirmed clean walls, flat bottom lid, and intact exterior tree trunks.
  - **When Complete:** Verify heaters `0 °C`, let glass cool `<= 30 °C`, remove exterior tree supports cleanly from front (`Z=80.2 mm`) & back (`Z=89.4 mm`) windows, mark `[x]` below, then decide whether to run an optional `~1.5 h` **Matte Blue v3 Knight reprint** (`2× Lv1`, `2× Lv2`, `2× Lv3` `14.5°` diagonal through-body — optional since v2 Blue knights already fit the locked `41.5 mm` spears!) or swap directly to **Silver / Grey PLA**.

---

## Completed

- [x] **Astronaut Lamp Knob** — `6.02 mm` 9-rib bore for T18 shaft (`~1 h`).
- [x] **Wandering Towers — 9 Core Towers** — Reinforced `>= 2.3 mm` walls (`53.8 h`).
- [x] **Wandering Towers — Reinforced Ravenskeep + 10× Raven Inserts** (`4.9 h`, Black PLA).
- [x] **Catan — Barbarian Ship + Robber** (`35 min`, Black PLA).
- [x] **Wandering Towers — Board Tiles 1 & 2** (`12.4 h`, Grey PLA).
- [x] **Catan — Tolerance Gate & Dovetail Calibration** — Locked `flow = 100%`, `xy_offset = -0.10 mm`, 2-curve male dovetail (`-0.68 mm`).
- [x] **Catan — Complete 6-Piece Sea Frame + Barbarian Track + 2× Dock Plugs** (`~23.8 h` across 2 batches, Matte Blue PLA).
- [x] **Catan — Blue Partial Set** — `15/15` Roads, `1/1` Politics Metropolis, `4/5` Settlements, `1/4` Cities, `1/3` City Walls (Matte Blue PLA).
- [x] **Catan — Spear-Knight Mechanical Calibration** — Locked `41.5 mm` flat spear + `2.8°` taper (`TAPER_CLEAR = 0.06 mm`) + `Ø18.0 mm` plinth (`--brim 0`). Upgraded CAD to Council-approved **v3 `14.5°` diagonal through-body** across Lv1/Lv2/Lv3 (`0.0 mm²` overhangs, `>= 2.04 mm` walls, `30.6°–32.2°` real-mass tip stability, `+8.1 mm` duel gap).
- [x] **Catan — Blue Finish-All Plate** (`3h 26m`, `23.6 g`, `--brim 0`, Matte Blue PLA) — `6×` v2 Spear-Knights (`2× Lv1/2/3`) + `3×` City + `2×` City Wall + `1×` Settlement + `4×` Blue Tracker Peg → **100% of Matte Blue Catan complete!**

---

## Active Spool Queue: Matte Blue PLA (`210 °C`, bed `65 °C → 60 °C`)

- [/] **Printing (`18h 46m`, `~189 g`):** Pasta Playset Box + Bottom (`food/Pasta+Playset_Pasta+Box,+Noodles,+Bowl+&+Funny+Fork.3mf`).
- [ ] **Optional (`~1.5 h`, `--preset tall --brim 0`):** Upgrade Blue Knights to Council-approved v3 `14.5°` through-body (`2× CK_Knight_Lv1_Spear.stl`, `2× Lv2`, `2× Lv3`). *Skip if keeping v2 Blue knights.*

---

## Upcoming Spool Runs (Batch by Color)

*(Always confirm the loaded spool's printed temp range before slicing with `slice_x2.py --temp <C>`.)*

### 1. Silver / Grey PLA
- [ ] **Daytime (`~1 h`, `--preset flat --layer-height 0.16`):** Pasta Playset **Funny Fork** (extract from `food/Pasta+Playset_*.3mf`).
- [ ] **Overnight (`~12 h`, `--preset interlock --layer-height 0.20`):** Wandering Towers `Tile_3_Golden_Farmland.stl` + `Tile_4_Mountain_Pass.stl` *(finishes Wandering Towers board!)*.
- [ ] **Overnight (`~6.5 h`, `--preset interlock --layer-height 0.16`):** Catan `3× Hex_Mountains.stl`.

### 2. Silk Gold PLA
- [ ] **Daytime (`~3 h`, `--preset tall --brim 0`):** Catan `24× CK_Knight_Active_Spear.stl` (prints flat on `Z = 0`, zero brim!) + `1× CK_Metropolis_Trade.stl` + `4× CK_Tracker_Peg.stl`. *(Check Silk Gold spool temp — typically `205–215 °C`, slower outer walls `25 mm/s` for gloss.)*

### 3. Black / Charcoal PLA
- [ ] **Daytime (`~2 h`, `--preset interlock --layer-height 0.20`):** Catan `1–2× CK_Spear_Armory_Stand.stl` (12-slot upright spear rack).
- [ ] **M600 Swap (`~45 min`, `0.16 mm`):** `6× CK_Defender_VP.stl` (Black → Silk Gold at `Z = 2.90 mm` / Layer 20).
- [ ] **M600 Swap (`2× 3.5 h`, `0.20 mm`):** `4× CK_Improvement_Board.stl` (2 per plate; Black → White at `Z = 8.00 mm` / Layer 41).

### 4. Greens, Yellow, Terracotta, Sand & Remaining Player Colors
- [ ] **Dark Green:** `1× CK_Metropolis_Science.stl` + `4× CK_Tracker_Peg.stl` (`~1 h`, `0.16 mm`) · Overnight: `4× Hex_Forest.stl` (`~8 h`, `0.16 mm`).
- [ ] **Lime Green:** Overnight: `4× Hex_Pasture.stl` (`~7.5 h`, `0.16 mm`).
- [ ] **Golden Yellow:**
  - Pasta Playset `12×` Spiral Noodles (`~2 h`, `0.20 mm`, **strip any baked-in `M400` pause!**).
  - Overnight: `4× Hex_Fields.stl` (`~7.5 h`, `0.16 mm`).
- [ ] **Terracotta:** Overnight: `3× Hex_Hills.stl` (`~6 h`, `0.16 mm`).
- [ ] **Sand / Tan:** `1× Hex_Desert.stl` (`~2.2 h`, `0.16 mm`).
- [ ] **White / Ivory:**
  - Pasta Playset Bowl (`~2.5 h`, `0.20 mm`).
  - Wandering Towers `24×` Wizards (`~3.5 h`, `0.16 mm`).
  - Catan **White Player Set** (`~4 h`, 33 pcs: `15×` Road, `5×` Settlement, `4×` City, `3×` City Wall, `6×` v3 Spear-Knights — `--preset tall --brim 0`!).
  - `M600` Tokens & Harbors (`0.16 mm`):
    - `14×` Black Number Tokens (Cream → Black, `Z = 2.20 mm` / L15).
    - `4×` Red Number Tokens `6 & 8` (Cream → Red, `Z = 2.20 mm` / L15).
    - `9×` Harbor Tokens (Cream → Ocean Blue, `Z = 3.40 mm` / L23).
- [ ] **Bright Red:** Catan **Red Player Set** (`~4 h`, 33 pcs, v3 Spear-Knights, `--preset tall --brim 0`).
- [ ] **Orange & Purple:**
  - Catan **Orange Player Set** (`~4 h`, 33 pcs, v3 Spear-Knights, `--preset tall --brim 0`).
  - `1× CK_Merchant.stl` (`~45 min`, Purple).

---

## Backlog
- [ ] **Catan Seafarers:** `2× Sea_Border_Straight_1x.stl`, `6–10× Hex_Ocean.stl`, `2× Hex_Gold_River.stl`.
- [ ] **Other Food Prints (`food/`):** Coffee Mug Fidget, Corn Cob, Olive Oil, Ketchup, Pumpkin Pie, Turkey Leg, Birthday Cake, Fried Egg.
