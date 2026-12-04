# Master 3D Print Runbook — WFH Spool-Optimized & Tolerance-First

**Printer:** Artillery Sidewinder X2 (`300 × 300 × 400 mm`, single extruder, `0.4 mm` nozzle)
**Priority Order:** Finish **Wandering Towers** → **Food: Pasta Playset** (piggybacked on shared spools) → **Catan: Cities & Knights**
**WFH Rhythm:**
- **Morning start (`~8:30 AM`):** Kick off a **2–4 hr daytime plate** (or an `M600` swap plate timed for a coffee/lunch break).
- **Afternoon start (`~1:00 PM`):** Kick off a **3–4 hr afternoon plate** (finishes around `~5:00 PM`).
- **Overnight start (`~9:30 PM`):** Kick off a **6–9 hr single-color batch plate** (zero swaps, ready in the morning).

> **Spool Strategy:** Whenever a filament spool is already loaded on your Sidewinder X2, piggyback quick prints from Wandering Towers, Pasta Playset, and Catan onto that **same spool** to cut total filament swaps in half.

---

## Completed
- [x] **Astronaut Lamp Knob** (`astronaut_lamp_knob/`) — Fit gauges dialed in + `ASX2_astronaut_knob_602_brim.gcode` printed (Nov 29, `~1h`).
- [x] **Wandering Towers — 9 Core Towers** (`ASX1_WanderingTowersNoSupport.gcode`, Nov 29, `53.8h`).
- [x] **Wandering Towers — Reinforced Ravenskeep + 10× Raven Inserts** (`ASX2_Ravenskeep_And_10x_Ravens.gcode`, Nov 30, `4.9h`, Black PLA).
- [x] **Catan — Barbarian Ship + Robber** (`ASX2_Catan_Black_Ship_And_Robber.gcode`, Nov 30, `35 min`, Black PLA).
- [x] **Wandering Towers — Board Tiles 1 & 2** (`ASX2_Tiles_1_And_2.gcode`, Dec 1, `12h 24m`, Grey PLA).

---

## Spool Staging List (11 Colors — Substitute Freely!)
1. **Black / Charcoal** *(currently loaded)* — Ravenskeep/Ravens (done), Catan Barbarian Ship & Robber, Catan Dashboards & Defender VPs (`M600` base)
2. **Green (Dark / Lime)** — Wandering Towers Board Tiles, Pasta Playset Box & Bottom, Catan Forest & Pasture, Science Metropolis & Green Pegs
3. **White / Ivory** — Wandering Towers Wizards (if single-color), Pasta Playset Bowl, Catan White Player Set + Token/Harbor `M600` bases
4. **Golden Yellow / Cream** — Pasta Playset 12× Spiral Noodles, Catan Fields (`4× Hex_Fields`)
5. **Gray / Silver** — Pasta Playset Funny Fork, Catan Mountains (`3× Hex_Mountains`)
6. **Ocean / Royal Blue** — Catan Tolerance Gate, Sea Frame, Barbarian Track, Blue Player Set, Politics Metropolis, Harbor `M600` top
7. **Terracotta / Red-Brown** — Catan Hills (`3× Hex_Hills`)
8. **Sand / Tan** — Catan Desert (`1× Hex_Desert`)
9. **Silk / Metallic Gold** — Catan `24×` Active Knight Spears (universal), Trade Metropolis, Yellow Pegs, Defender VP `M600` top
10. **Bright Red** — Catan Red Player Set, `6 & 8` Number Token `M600` top
11. **Orange** & **Purple** — Catan Orange Player Set, Catan Merchant (or reuse any accent color for Merchant)

---

## Phase 1 — Finish Wandering Towers + Piggyback Pasta Playset *(Days 1–3)*

### Spool Run 1: **Black / Charcoal** *(Done — Nov 30)*
- [x] **Done:** Catan `1× CK_Barbarian_Ship.stl` + `1× Piece_Robber.stl` (`catan/gcode/ASX2_Catan_Black_Ship_And_Robber.gcode`, `0.16 mm`, 4 walls, 0 supports).

### Spool Run 2: **Grey (`200–210 °C` PLA — Done / Low Spool Saved for Small Parts)**
- [x] **Done (Dec 1, `12h 24m`, `~107 g`):** Wandering Towers `Tile_1_Ravenskeep_Coast.stl` + `Tile_2_Whispering_Forest.stl` (`wanderingtowers/ASX2_Tiles_1_And_2.gcode`, `205 °C / 60 °C`, nested `247.9 × 247.9 mm`).

### Spool Run 3: **Matte Blue (`190–230 °C` PLA — Currently Loaded)** *(Catan Tolerance Gate + Blue Player + Barilla-Blue Pasta Box + Sea Frame)*
- [x] **Done (Dec 1, `10h 31m`, `~110 g`):** **TOLERANCE GATE — Catan Plate 0** (`flow=103%`, `xy_offset=0`). **Finding:** Knight+Collar fit; Dovetail & Metropolis too tight, City Wall slightly tight → switched Catan profile to **`flow=100%`, `xy_offset=-0.10 mm`, `xy_offset_layer_0=-0.15 mm`, `4 walls`, `25% gyroid`, `5 top/bottom`**.
- [x] **Done w/ Partial Detachment (Dec 2, `3h 06m`, `~21 g`):** **Catan Blue Player + Calibrated Fit Test** (`catan/gcode/ASX2_Catan_Blue_Player_And_FitTest.gcode`) — **15× Roads**, Settlements, and **all 3 Fit-Test pieces (`CK_City_Wall`, `Piece_City`, `CK_Metropolis_Politics`)** finished cleanly; 2–3 tall narrow Knights popped loose on the glass bed *(lesson: enable a `4 mm` brim for tall narrow-base pieces when `xy_offset_layer_0 = -0.15 mm`)*.
- [x] **Done (Dec 2):** **Dovetail Calibration Tests** (`3 mm` ladder + curved tabs) — locked **2-curve male dovetail (`-0.68 mm` male, `+0.14 mm` female)** into `build_board_core.py` & regenerated all 5 Sea Frame STLs.
- [x] **Done (Dec 3, `~10 hrs`, `~104 g`):** **Sea Frame Batch 1 (`1× Sea_Border_A` + `1× Sea_Border_B`)** (`catan/gcode/ASX2_Catan_Sea_Frame_Pair_v2.gcode`, 2-curve dovetail) — **printed great & fits both new and Plate 0 borders!**
- [x] **Done (Dec 4, `13h 45m`, `~147 g`):** **Sea Frame Batch 2** (`catan/gcode/ASX2_Catan_Sea_Frame_Batch2.gcode` — `1× Sea_Border_A`, `1× Sea_Border_B`, `1× CK_Barbarian_Track`, `2× Sea_Border_Dock_Plug`) → **entire 6-piece Catan Sea Frame + Barbarian Track 100% DONE!**
- [ ] **Next (Fit-First Gate, `~35 min`, `--preset tall`):** **Spear-Knight Ergonomics Fit Test** (`1× CK_Knight_Lv1_Spear` + `1× CK_Knight_Active_Spear` flat) once Alan reviews the new Spear-Knight Blender models on GitHub Pages!
- [ ] **Follow-up Matte Blue Batch (`~2.5 hrs`, `--preset tall` / `4 mm` brim):** Remaining Blue Player pieces (`1× Piece_Settlement`, `3× Piece_City`, `2× CK_City_Wall`, `2× CK_Knight_Lv1_Spear`, `2× CK_Knight_Lv2_Spear`, `2× CK_Knight_Lv3_Spear`, `4× Blue CK_Tracker_Peg`; all 15 Roads & Metropolis already done!) → **Matte Blue Catan 100% DONE!**
- [ ] **Optional on Matte Blue (`~3–4 hrs`):** **Pasta Playset Plates 1 & 2** — Barilla-Blue Pasta Box + Bottom.

### Spool Run 4: **Silver** *(Finish Wandering Towers Board + Pasta Funny Fork + Catan Mountains)*
- [ ] **Daytime (~1 hr):** **Pasta Playset Plate 5** — Funny Fork (`111 mm`, stainless-steel Silver).
- [ ] **Overnight (`~12 hrs`, `~107 g`):** Wandering Towers `Tile_3_Golden_Farmland.stl` + `Tile_4_Mountain_Pass.stl` *(alternating Grey/Silver stone quadrants — finishes the entire Wandering Towers board!)*.
- [ ] **Overnight (`~6.5 hrs`):** Catan `3× Hex_Mountains` (`0.16 mm`).

### Spool Run 4: **Silk Blue+White / White** *(Finish Wandering Towers Wizards + Pasta Bowl)*
- [ ] **Daytime (~3.5 hrs):** Wandering Towers `Wizards_Full_Set_24x.stl` *(shimmering Silk Blue+White robes, or split into 4 color squads)*.
- [ ] **Daytime (~2.5 hrs, White):** **Pasta Playset Plate 4** — Pasta Bowl (`Ø117.5 mm`) + optional Catan **White Player Set** (~4 hrs).
- [ ] *(Quick check)* Confirm whether `Tower_Hex_Cap.stl` (~45 min) is still needed for Wandering Towers.

### Remaining Pasta Playset Plate *(Paired with Catan Fields)*
- [ ] **Yellow / Cream (Daytime ~2 hrs):** **Pasta Playset Plate 3** — 12× Spiral Noodles *(remove baked-in `M400 U1` pause at `z=4.8 mm` when slicing for Sidewinder X2)* → follow overnight with Catan `4× Hex_Fields`.

---

## Phase 2 — Catan Tolerance Gate *(Day 4 — DO NOT SKIP!)*

> **Goal:** Verify **every mechanical joint** (Sea Border dovetail, 3-tier Wall+City+Metropolis stack, Knight+Gold Collar) in **one ~3.5-hour daytime print** before running long overnight batches.

### Spool Run 4: **Ocean Blue** *(Tolerance Gate + Blue Player + Sea Frame)*
- [ ] **Morning (`8:30 AM`, ~3.5 hrs):** **TOLERANCE GATE — Catan Plate 0** (`0.20 mm`, 4 walls, 0 supports):
  `1× Sea_Border_A`, `1× Sea_Border_B`, `1× CK_City_Wall`, `1× Piece_City`, `1× CK_Metropolis_Politics`, `1× CK_Knight_Lv3`, `1× CK_Knight_Active_Ring`
- [ ] **Lunch Check (`12:00 PM`):** Test-fit all 3 mechanisms:
  1. `Sea_Border_A` ↔ `Sea_Border_B` dovetail slides smoothly with light thumb pressure.
  2. `CK_City_Wall` ← `Piece_City` ← `CK_Metropolis_Politics` nests flat with zero wobble.
  3. `CK_Knight_Lv3` drops cleanly into `CK_Knight_Active_Ring`.
  *(If tight on your X2, set `Horizontal Expansion = -0.05 mm` and re-test 1 joint before proceeding.)*
- [ ] *(Optional, ~2 hrs)* `2× Test_RollingMagnet_12x5x3_Base` + `2× Cap` to test `12×5×3 mm` magnets.
- [ ] **Afternoon (`1:00 PM`, ~4 hrs):** **Blue Player Set** (`0.16 mm` — all 33 Blue pieces + `4× Blue CK_Tracker_Peg`; you already have `CK_Metropolis_Politics` from Plate 0).
- [ ] **Overnight (`9:30 PM`, ~9 hrs):** **Remaining Sea Frame** (`0.20 mm` — `2× Sea_Border_A`, `2× Sea_Border_B`, `1× CK_Barbarian_Track`, `2× Sea_Border_Dock_Plug`).

---

## Phase 3 — Catan Overnight Biomes + Daytime Player Sets *(Days 5–11)*

*(Every overnight biome plate runs unattended with **zero** filament swaps.)*

- [ ] **Dark Green** — Afternoon (`~1 hr`): `1× CK_Metropolis_Science` + `4× Green CK_Tracker_Peg` (`0.16 mm`, if not done in Phase 1) · Overnight (`~8 hrs`): `4× Hex_Forest` (`0.16 mm`).
- [ ] **Lime / Light Green** — Overnight (`~7.5 hrs`): `4× Hex_Pasture` (`0.16 mm`).
- [ ] **Golden Yellow** — Daytime (`~2 hrs`): **Pasta Playset Plate 3** (12× Noodles, pause removed) · Overnight (`~7.5 hrs`): `4× Hex_Fields` (`0.16 mm`).
- [ ] **Gray / Silver** — Daytime (`~1 hr`): **Pasta Playset Plate 5** (Funny Fork) · Overnight (`~6.5 hrs`): `3× Hex_Mountains` (`0.16 mm`).
- [ ] **Terracotta / Red-Brown** — Overnight (`~6 hrs`): `3× Hex_Hills` (`0.16 mm`).
- [ ] **Sand / Tan + Purple + Orange** — Morning (`~2.2 hrs`, Sand): `1× Hex_Desert` · Late Morning (`~45 min`, Purple): `1× CK_Merchant` · Afternoon (`~4 hrs`, Orange): **Orange Player Set** (33 pcs, `0.16 mm`).
- [ ] **Silk / Metallic Gold** — Morning (`~2.5 hrs`): `24× CK_Knight_Active_Spear` (flat) + `1× CK_Metropolis_Trade` + `4× Yellow CK_Tracker_Peg` (`0.16 mm`), plus `1–2× CK_Spear_Armory_Stand` in Black/Charcoal.
- [ ] **Bright Red** — Morning (`~4 hrs`): **Red Player Set** (33 pcs, `0.16 mm`).
- [ ] **White** *(if not done in Phase 1)* — Morning (`~4 hrs`): **White Player Set** (33 pcs, `0.16 mm`).

---

## Phase 4 — Daytime `M600` 2-Color Swap Day *(Days 12–13 — Timed for WFH Breaks)*

> **Tip:** All 6 plates have **one 30-second filament swap** near the end. Scrub slicer layer preview to confirm the swap sits on the **first relief-only layer**.

### Tokens & Harbors *(Cream/Ivory Base Spool)*
- [ ] **Plate A (`8:30 AM`, ~2 hrs — swap `~10:05 AM`):** **14× Black Number Tokens** (`2, 3×2, 4×2, 5×2, 9×2, 10×2, 11×2, 12`) — Cream → **Black** at Layer 15 (`@ 0.16 mm`) or Layer 12 (`@ 0.20 mm`).
- [ ] **Plate B (`10:30 AM`, ~40 min — swap `~11:00 AM`):** **4× Red Number Tokens** (`6×2, 8×2`) — Cream → **Red** at Layer 15 (`@ 0.16 mm`) or Layer 12 (`@ 0.20 mm`).
- [ ] **Plate C (`1:00 PM`, ~1.2 hrs — swap `~2:00 PM`):** **9× Harbor Tokens** (`4× 3:1` + `Wood, Brick, Wool, Wheat, Ore`) — Cream → **Ocean Blue** at Layer 23 (`@ 0.16 mm`) or Layer 18 (`@ 0.20 mm`).

### Dashboards & Defender VPs *(Charcoal / Black Base Spool)*
- [ ] **Plate D (`8:30 AM`, ~45 min — swap `~9:05 AM`):** **6× `CK_Defender_VP`** — Black → **Silk Gold** at Layer 20 (`@ 0.16 mm`).
- [ ] **Plate E (`9:30 AM`, ~3.5 hrs — swap `~12:40 PM`):** **2× `CK_Improvement_Board`** — Black → **White** at Layer 41 (`@ 0.20 mm`, exact).
- [ ] **Plate F (`1:15 PM`, ~3.5 hrs — swap `~4:25 PM`):** **2× `CK_Improvement_Board`** — Black → **White** at Layer 41 (`@ 0.20 mm`, exact).

---

## Optional Backlog (After Catan + Pasta Playset)
- [ ] **Other Food Fidgets (`food/`):** Coffee Mug Fidget, Flexi Corn Cob, Olive Oil Bottle, Ketchup Bottle, Pumpkin Pie, Turkey Leg, Birthday Cake (hardware), Fried Egg (hardware).
- [ ] **Catan Seafarers Expansion:** `2× Sea_Border_Straight_1x`, `6–10× Hex_Ocean`, `2× Hex_Gold_River` (~12 hrs).
