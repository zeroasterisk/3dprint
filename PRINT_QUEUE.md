# Master 3D Print Runbook — WFH Spool-Optimized & Tolerance-First

**Printer:** Artillery Sidewinder X2 (`300 × 300 × 400 mm`, single extruder, `0.4 mm` nozzle)
**WFH Rhythm:**
- **Morning start (`~8:30 AM`):** Kick off a **2–4 hr daytime plate** (or an `M600` swap plate timed for your **coffee/lunch break**).
- **Afternoon start (`~1:00 PM`):** Kick off a **3–4 hr afternoon plate** (finishes around `~5:00 PM`).
- **Overnight start (`~9:30 PM`):** Kick off a **6–9 hr single-color batch plate** (no swaps needed, ready in the morning!).

> **Spool Strategy:** Whenever a filament spool is already loaded on your Sidewinder X2, we piggyback quick prints from your other projects (Lamp Knob, Astronaut, Food Fidgets, Raven Inserts) onto that **same spool** to cut total filament swaps in half!

---

## Spool Shopping / Staging List (11 Colors — Substitute Freely!)
1. **Gray / Slate** (Wandering Towers, Catan Mountains)
2. **Black / Charcoal** (Lamp Knob, Raven Inserts, Catan Dashboards/VPs/Ship/Robber, Coffee Lid)
3. **White / Ivory** (Astronaut, Catan White Player + Token/Harbor bases + `M600` Dashboard text, Egg White)
4. **Ocean / Royal Blue** (Catan Sea Borders, Barbarian Track, Blue Player, Politics Metropolis, Harbor `M600` text)
5. **Dark Green** (Catan Forest, Science Metropolis, Green Pegs, Olive Oil accents)
6. **Lime / Light Green** (Catan Pasture, Wandering Towers tiles)
7. **Golden Yellow** (Catan Fields, Egg Yolk)
8. **Silk / Metallic Gold** (Catan 24× Active Knight Collars, Trade Metropolis, Yellow Pegs, Defender VP `M600` top)
9. **Terracotta / Red-Brown** (Catan Hills, Coffee Mug)
10. **Bright Red** (Catan Red Player, `6 & 8` Number Token `M600` top, Ketchup Bottle)
11. **Orange** & **Purple** (Catan Orange Player, Catan Merchant — or reuse any accent color for Merchant!)

---

## Stage 1 — Finish Wandering Towers + Quick Tolerance Wins *(Days 1–3)*

### Spool Run 1: **Gray / Stone** *(currently loaded for Towers)*
- [ ] **In Progress:** Wandering Towers + Hex Keep
- [ ] **Overnight 1 (`9:30 PM`, ~8 hrs):** `Tile_1_Ravenskeep_Coast.stl` + `Tile_2_Whispering_Forest.stl` *(2 tiles/plate)*
- [ ] **Overnight 2 (`9:30 PM`, ~8 hrs):** `Tile_3_Golden_Farmland.stl` + `Tile_4_Mountain_Pass.stl` *(2 tiles/plate)*

### Spool Run 2: **Black / Charcoal** *(Day 2 Daytime — 2 Quick Wins!)*
- [ ] **Break 1 (`8:30 AM`, ~25 min):** **TOLERANCE GATE — Lamp Sizer / Knob**
  Print `Ergonomic Lamp Knob - 5629730/files/lamp_knob_midterm.STL` (and/or `Knob for Desk Lamp - 947/files/knob.stl`). Test shaft fit immediately; tweak XY scale ±1–2% if needed and reprint (~25 min).
- [ ] **Break 2 (`10:00 AM`, ~25 min):** Wandering Towers `Raven_Inserts_4x_Set.stl`
- [ ] **Break 3 (`11:00 AM`, ~1.5 hrs):** *Piggyback Catan!* `1× CK_Barbarian_Ship.stl` + `1× Piece_Robber.stl` (`0.16 mm`)

### Spool Run 3: **White** *(Day 3 Daytime — Astronaut + Wizards!)*
- [ ] **Morning (`8:30 AM`, ~3–4 hrs):** **Astronaut** *(drop STL in workspace when ready)*
- [ ] **Afternoon (`1:00 PM`, ~3.5 hrs):** Wandering Towers `Wizards_Full_Set_24x.stl` *(or split into 4 quick 50-min color batches if you want colored wizards!)*

---

## Stage 2 — Catan Tolerance Gate *(Day 4 — DO NOT SKIP!)*

> **Goal:** Verify **every single mechanical joint** (Sea Border dovetail, 3-tier Wall+City+Metropolis stack, Knight+Gold Collar, and optional Rolling-Magnet test) in **one ~3.5-hour daytime print** before investing 75+ hours in full batches.

### Spool Run 4: **Ocean Blue** *(Tolerance Gate + Sea Frame)*
- [ ] **Morning (`8:30 AM`, ~3.5 hrs):** **TOLERANCE GATE — Catan Plate 0** (`0.20 mm`, 4 walls, 0 supports):
  `1× Sea_Border_A`, `1× Sea_Border_B`, `1× CK_City_Wall`, `1× Piece_City`, `1× CK_Metropolis_Politics`, `1× CK_Knight_Lv3`, `1× CK_Knight_Active_Ring`
- [ ] **Lunch Check (`12:00 PM`):** Test-fit all 3 mechanisms:
  1. `Sea_Border_A` ↔ `Sea_Border_B` dovetail slides smoothly with light thumb pressure.
  2. `CK_City_Wall` ← `Piece_City` ← `CK_Metropolis_Politics` nests flat with zero wobble.
  3. `CK_Knight_Lv3` drops cleanly into `CK_Knight_Active_Ring`.
  *(If tight on your X2, set Cura `Horizontal Expansion = -0.05 mm` and re-test 1 joint before proceeding!)*
- [ ] *(Optional Afternoon, ~2 hrs)* `2× Test_RollingMagnet_12x5x3_Base` + `2× Cap` to test your `12×5×3 mm` magnets.
- [ ] **Afternoon (`1:00 PM`, ~4 hrs):** **Blue Player Set** (`0.16 mm` — all 33 Blue pieces + `4× Blue CK_Tracker_Peg`; you already have `CK_Metropolis_Politics` from Plate 0!)
- [ ] **Overnight (`9:30 PM`, ~9 hrs):** **Remaining Sea Frame** (`0.20 mm` — `2× Sea_Border_A`, `2× Sea_Border_B`, `1× CK_Barbarian_Track`, `2× Sea_Border_Dock_Plug`)

---

## Stage 3 — Catan Overnight Biomes + Daytime Spool-Batched Pieces *(Days 5–13)*

*(Every overnight biome plate runs unattended with **zero** filament swaps. Daytime slots handle all `M600` swaps and piggybacked Food Fidgets!)*

### Day 5 — Spool: **Dark Green**
- [ ] **Afternoon (`1:00 PM`, ~1 hr):** `1× CK_Metropolis_Science` + `4× Green CK_Tracker_Peg` (`0.16 mm`)
- [ ] **Overnight (`9:30 PM`, ~8 hrs):** `4× Hex_Forest` (`0.16 mm`)

### Day 6 — Spool: **Lime / Light Green**
- [ ] **Overnight (`9:30 PM`, ~7.5 hrs):** `4× Hex_Pasture` (`0.16 mm`)

### Day 7 — Spool: **Golden Yellow**
- [ ] **Afternoon (`1:00 PM`, ~1.5 hrs):** *Piggyback Food!* Egg Yolk part from `food/Fried+Egg,+Egg+Shell,+Tray+&+Carton.3mf` (if printing multi-color)
- [ ] **Overnight (`9:30 PM`, ~7.5 hrs):** `4× Hex_Fields` (`0.16 mm`)

### Day 8 — Spool: **Terracotta / Red-Brown**
- [ ] **Afternoon (`1:00 PM`, ~2.5 hrs):** *Piggyback Food!* `food/Spill+&+Refill+Coffee+Mug+Fidget.3mf` (mug body)
- [ ] **Overnight (`9:30 PM`, ~6 hrs):** `3× Hex_Hills` (`0.16 mm`)

### Day 9 — Spool: **Slate Gray**
- [ ] **Overnight (`9:30 PM`, ~6.5 hrs):** `3× Hex_Mountains` (`0.16 mm`)

### Day 10 — Spool: **Sand / Tan** + **Orange** + **Purple** *(Quick Daytime Swaps!)*
- [ ] **Morning (`8:30 AM`, ~2.2 hrs, Sand/Tan):** `1× Hex_Desert` (`0.16 mm`)
- [ ] **Late Morning (`11:00 AM`, ~45 min, Purple):** `1× CK_Merchant` (`0.16 mm`)
- [ ] **Afternoon (`1:00 PM`, ~4 hrs, Orange):** **Orange Player Set** (all 33 Orange pieces, `0.16 mm`)

### Day 11 — Spool: **Silk / Metallic Gold** *(High-Impact Visual Day!)*
- [ ] **Morning (`8:30 AM`, ~2.5 hrs):** `24× CK_Knight_Active_Ring` + `1× CK_Metropolis_Trade` + `4× Yellow CK_Tracker_Peg` (`0.16 mm`)

### Day 12 — Spool: **Bright Red** *(Catan + Ketchup Piggyback!)*
- [ ] **Morning (`8:30 AM`, ~4 hrs):** **Red Player Set** (all 33 Red pieces, `0.16 mm`)
- [ ] **Afternoon (`1:00 PM`, ~2.5 hrs):** *Piggyback Food!* `food/Spielzeug-Ketchupflasche.3mf`

### Day 13 — Spool: **White** *(Catan White Player + Egg White Piggyback!)*
- [ ] **Morning (`8:30 AM`, ~4 hrs):** **White Player Set** (all 33 White pieces, `0.16 mm`)
- [ ] **Afternoon (`1:00 PM`, ~3 hrs):** *Piggyback Food!* `food/Fried+Egg,+Egg+Shell,+Tray+&+Carton.3mf` (egg white / shell / carton)

---

## Stage 4 — Daytime `M600` 2-Color Swap Day *(Days 14–15 — Timed for WFH Breaks!)*

> **Tip:** All 6 plates below have **one 30-second filament swap** near the very end of the print. Always scrub your slicer's layer preview to confirm the swap sits on the **first relief-only layer**!

### Day 14 — Tokens & Harbors *(Cream/Ivory Base Spool)*
- [ ] **Plate A (`8:30 AM`, ~2 hrs — `M600` swap ~`10:05 AM`):** **14× Black Number Tokens** (`2, 3×2, 4×2, 5×2, 9×2, 10×2, 11×2, 12`)
  - *Swap:* Cream → **Black** at **Layer 15** (`@ 0.16 mm`) or **Layer 12** (`@ 0.20 mm`, exact)
- [ ] **Plate B (`10:30 AM`, ~40 min — `M600` swap ~`11:00 AM`):** **4× Red Number Tokens** (`6×2, 8×2`)
  - *Swap:* Cream → **Red** at **Layer 15** (`@ 0.16 mm`) or **Layer 12** (`@ 0.20 mm`, exact)
- [ ] **Plate C (`1:00 PM`, ~1.2 hrs — `M600` swap ~`2:00 PM`):** **9× Harbor Tokens** (`4× 3:1` + `Wood, Brick, Wool, Wheat, Ore`)
  - *Swap:* Cream → **Ocean Blue** at **Layer 23** (`@ 0.16 mm`) or **Layer 18** (`@ 0.20 mm`, exact)

### Day 15 — Dashboards & Defender VPs *(Charcoal Base Spool)*
- [ ] **Plate D (`8:30 AM`, ~45 min — `M600` swap ~`9:05 AM`):** **6× `CK_Defender_VP`**
  - *Swap:* Charcoal → **Silk Gold** at **Layer 20** (`@ 0.16 mm`)
- [ ] **Plate E (`9:30 AM`, ~3.5 hrs — `M600` swap ~`12:40 PM` lunch break!):** **2× `CK_Improvement_Board`**
  - *Swap:* Charcoal → **White** at **Layer 41** (`@ 0.20 mm`, exact)
- [ ] **Plate F (`1:15 PM`, ~3.5 hrs — `M600` swap ~`4:25 PM` end-of-day break!):** **2× `CK_Improvement_Board`**
  - *Swap:* Charcoal → **White** at **Layer 41** (`@ 0.20 mm`, exact)

---

## Stage 5 — Remaining Food Fidgets *(Days 16–17)*
- [ ] **Olive Oil Bottle** (`food/RJ_Design_-_Olive_Oil_Bottle_passthrough_Sep_Plate_By_Layer.3mf`) — *multi-plate by color, ~4–6 hrs total*
- [ ] *(Optional bonus in `food/`)* Birthday Cake, Pasta Playset, Corn Cob, Pumpkin Pie, Turkey Leg, Blueberry.
- [ ] *(Optional future expansion)* **Catan Seafarers Starter:** `2× Sea_Border_Straight_1x`, `6–10× Hex_Ocean`, `2× Hex_Gold_River` (~12 hrs).

---

## Quick At-a-Glance Summary
- **Total Spool Mounts Saved:** Piggybacking Lamp Knob, Raven Inserts, Astronaut, and Food Fidgets onto active Catan spools saves **~8–10 full filament swaps**.
- **Tolerance Gates:** Lamp Sizer (Day 2, 25 min) + Catan Plate 0 (Day 4, 3.5 hrs) catch any fit tweaks before long overnight plates.
- **Total Calendar Time:** **~16–17 WFH days** (~2.5 weeks) at a relaxed, zero-stress pace.
