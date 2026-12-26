# Master Print Queue — Sidewinder X2

**Printer:** Artillery Sidewinder X2 (`300 × 300 × 400 mm`, `0.4 mm` nozzle, tempered glass bed, OctoPi at `http://octopi.local` / Tailscale `100.117.250.121`).  
**Spool Rule:** Batch parts that share the loaded spool across projects to cut filament swaps.  
**Agent Handoff:** Read [AGENTS.md](AGENTS.md) and [plugins/3dprinter/skills/3dprinter/SKILL.md](plugins/3dprinter/skills/3dprinter/SKILL.md) before slicing or starting jobs. Update checkboxes and `git push` whenever a batch completes.

---

## Live Print & Loaded Spool

- **Loaded Spool:** **Tan / Sand PLA** (`210 °C`, bed `65 °C → 60 °C`, `100%` flow, `90%` fan, `xy_offset = -0.10 mm`).
- **Active Print (Dec 11, 2026 ~18:55 EST):** `ASX2_Tan_2x_WT_Towers_v2_2wall.gcode` (`5h 03m`, `~47.1 g`, `0.20 mm` layers, `2` walls + `15%` gyroid infill core, `--brim 0`) — **`2×` Wandering Towers v2 Test Pair (`1×` Raven Tower v2 + `1×` Plain Tower v2)** to physically verify stacking & strength! ETA **~11:58 PM EST**.
- **Next Action:** After the `2×` test pair finishes & passes stacking test, print the remaining **`7×` Tan Towers v2** (`4×` Raven + `3×` Plain, `~17.5 h`, `~165 g`) in Tan PLA, then swap to **White / Ivory PLA** (Pasta Bowl + `2×` Ketchup Bottle Caps + Catan White Set).
- **Pending Catan v4 Fit-First Gate (branch `feat/catan-v4-playtest-feedback`, Refs #1):** Before committing to the full 6-segment wavy Sea Border reprint, **measure 5 tight-packed printed hexes** across flats with calipers (to confirm against the `398.34 mm` inner pocket) and print **`catan/stl/Test_V4_FitFirst_Plate.stl`** (`Test_Dovetail_Tight_Ladder.stl` + `CK_Knight_Lv2_Spear.stl` + `CK_Knight_Active_Spear.stl`).

---

## Completed

- [x] **Catan — 5-Hex Tan Variety Pack (`1×` `Hex_Desert_Opt_SphinxPyramid` + `1×` `Hex_Fields_Opt_Windmill` + `1×` `Hex_Fields_Opt_BarnFarmstead` + `2×` `Hex_Fields_Opt_Patchwork`)** (`~14h 21m`, `~119.5 g`, Tan PLA `210 °C`, `0.16 mm`, `--preset interlock --brim 0` → **100% of Desert & Wheat COMPLETE!**).

- [x] **Food — `10×` Red Ketchup Spirals (`Spirale_20mm_V2`, `100%` scale, 5 per bottle)** (`3h 41m`, `~30.2 g`, Bright Red PLA `210 °C`, `0.20 mm`, `3` walls, `25%` gyroid, `xy_offset = -0.10 mm`, `--brim 0` → **100% of Red COMPLETE!**).

- [x] **Food + Wandering Towers — `2×` Red Ketchup Bottles (`Flasche_V2`) + Full Wandering Towers Red Player Set (`5×` Wizards v3 + `6×` Clamshell Potions)** (`15h 42m`, `~151.0 g`, Bright Red PLA `210 °C`, `0.20 mm`, `--brim 4 --bottom-layers 10`, `68°` tree supports → **100% of Red COMPLETE!**).

- [x] **Catan — Full Red Player Set (`33` pcs)** (`4h 57m`, `~34.6 g`, Bright Red PLA `210 °C`, `0.16 mm`, `--preset tall --brim 0 --bottom-layers 12` — `15×` Roads, `5×` Settlements, `4×` Cities, `3×` City Walls, `6×` v3 Spear-Knights!).

- [x] **Pasta Playset — `3×` Silver Funny Forks (`92% XY, 100% Z`)** (`3h 32m`, `~24.2 g`, Silver PLA `210 °C` — power switch bumped at ~85–90%, helical fork heads + handles functional & usable!).

- [x] **Catan — `3× Hex_Mountains.stl`** (`~9h 50m`, `~78.4 g`, en-PLA Gray `210 °C`, `0.16 mm`, `--preset interlock --brim 0` → **100% of Light Gray queue COMPLETE!**).

- [x] **Wandering Towers — All `36×` Clamshell Potion Empty Backers (`Potion_Opt1_Empty_Half.stl`)** (`7h 20m`, `~66.5 g`, en-PLA Gray `210 °C`, `0.20 mm`, `--brim 0` → complete neutral empty-glass backers for all 6 players!).

- [x] **Wandering Towers — Board Tiles 3 & 4 (`Tile_3_Golden_Farmland` + `Tile_4_Mountain_Pass`) + Low-Angle `16°` Utility-Blade Bed Scraper** (`14h 58m`, `~134.3 g`, en-PLA Gray `210 °C`, `0.20 mm` → **100% of Wandering Towers board & towers COMPLETE!**).

- [x] **Wandering Towers — `5×` Silk-Safe Wizards v3 + `6×` Option 1 Clamshell Potion Full Halves** (`2h 37m`, `~20.3 g`, Silk Two-Tone Yellow/Green PLA, `--preset tall --silk --temp 225 --brim 4`, `35%` fan locked).

- [x] **Catan — All `3×` Robust Ornate Metropolises v2 (`Silk Armor`)** (`1h 03m`, `~7.1 g`, Silk Two-Tone Yellow/Pink PLA, `--silk --temp 225 --brim 0`, `35%` fan locked).

- [x] **Catan — All `3×` Metropolises (`Trade`, `Politics`, `Science`)** (`40 min`, `~4.1 g`, Silk Two-Tone Yellow/Pink PLA, `0.16 mm`, `3.5 mm` outer brim).

- [x] **Pasta Playset — `9×` Remaining Spiral Noodles (`92% XY`, `100% Z`) + Catan `4×` Gold Tracker Pegs** (`8h 16m`, `~45.5 g`, Shiny Yellow / Silk Gold PLA, `--brim 0` → all 12 Pasta Box noodles & all 4 Gold/Trade pegs DONE!).

- [x] **Pasta Playset — `3×` Spiral Noodle Fit-First Ladder (`96% / 94% / 92% XY`, `100% Z`)** (`2h 54m`, `~15.3 g`, Shiny Yellow / Silk Gold PLA, `0.16 mm`, `4` walls, `40%` gyroid, `--brim 0`).

- [x] **Catan — `24× CK_Knight_Active_Spear` (+ `1×` Spiral Noodle fit test)** (`~2.5 h`, `~23.8 g`, Shiny Yellow / Silk Gold PLA, `--brim 0` — power flicked off on very top layer of noodle; all 24 spears complete!).

- [x] **Catan — Blue Knights v3 Upgrade (`2× Lv2` + `2× Lv3`)** (`1h 35m`, `~10.3 g`, Matte Blue PLA, `--brim 0`, Council-approved `14.5°` diagonal through-body).
- [x] **Pasta Playset — Box + Bottom** (`21h 40m`, `~189 g`, Matte Blue PLA, exterior `82°` tree supports — zero internal chute supports).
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

## Active Spool Queue: Matte Blue PLA (`210 °C`, bed `65 °C → 60 °C`) — COMPLETE!

- [x] **Done (`21h 40m`, `~189 g`):** Pasta Playset Box + Bottom (`food/Pasta+Playset_Pasta+Box,+Noodles,+Bowl+&+Funny+Fork.3mf`).
- [x] **Done (`1h 35m`, `~10.3 g`, `--preset tall --brim 0`):** Upgrade Blue `2× Lv2` + `2× Lv3` Knights to Council-approved v3 `14.5°` diagonal through-body (`CK_Knight_Lv2_Spear.stl`, `CK_Knight_Lv3_Spear.stl`). *(Ready to swap to **Silver / Grey PLA**!)*

---

## Upcoming Spool Runs (Batch by Color)

*(Always confirm the loaded spool's printed temp range before slicing with `slice_x2.py --temp <C>`.)*

### 1. Silver / Grey PLA *(Silver PLA `200–220 °C` Currently Loaded!)*
- [x] **Done (`14h 58m`, `~134.3 g`, `210 °C`, `0.20 mm`, `3` walls, `15%` gyroid, `xy_offset = -0.10`):** Wandering Towers `Tile_3_Golden_Farmland.stl` + `Tile_4_Mountain_Pass.stl` *(finishes Wandering Towers board!)* + `tools/razor_scraper/` Low-Angle `16°` Utility-Blade Bed Scraper (`Scraper_Body` + `Scraper_Slide_Lock`).
- [x] **Done (`7h 20m`, `~66.5 g`, `210 °C`, `0.20 mm`, `--brim 0`):** Wandering Towers **all `36×` `Potion_Opt1_Empty_Half.stl`** (complete grey empty-glass backers for all 6 player colors!).
- [x] **Done (`~9h 50m`, `~78.4 g`, `210 °C`, `--preset interlock --layer-height 0.16 --brim 0`):** Catan `3× Hex_Mountains.stl` *(finishes 100% of Light Gray queue!)*.
- [x] **Done (`3h 32m`, `~24.2 g`, Silver PLA `210 °C`, `--preset tall --layer-height 0.16 --brim 5`):** `3×` Pasta Playset **Funny Forks** (`92% XY, 100% Z`, flipped `180°` tines-down per 3MF — power blip at ~85–90%, functional shorter handles!).

### 2. Silk Gold / Shiny Yellow PLA — COMPLETE!
- [x] **Done (`~2.5 h`, `~23.8 g`, `--preset tall --brim 0`):** Catan `24× CK_Knight_Active_Spear.stl` (full 4-player game!) + `1×` Pasta Playset **Spiral Noodle** fit test (`100% XY` had Matte-PLA chute friction).
- [x] **Done (`2h 54m`, `~15.3 g`, `0.16 mm`, `4` walls, `40%` gyroid):** `3×` Spiral Noodle Fit-First Ladder (`96% / 94% / 92% XY`, `100% Z`, 1/2/3 top dots).
- [x] **Done (`8h 16m`, `~45.5 g`, `--brim 0`):** `9×` Remaining Pasta Playset Spiral Noodles (`92% XY`, `100% Z`, clean top) + `4× CK_Tracker_Peg.stl` (Gold/Trade track) → finishes full 12-noodle set + all Gold pegs!

### 2b. Silk Two-Tone Yellow / Green PLA *(Currently Loaded!)*
- [x] **Done (`1h 03m`, `~7.1 g`, `--silk --temp 225 --brim 0`):** v2 Robust Ornate Metropolises (`CK_Metropolis_Trade.stl`, `CK_Metropolis_Politics.stl`, `CK_Metropolis_Science.stl` — `225 °C`, `35%` fan locked, `103%` flow, `6` walls, `60%` gyroid, `20/25 mm/s`).
- [x] **Done (`2h 37m`, `~20.3 g`, `--preset tall --silk --temp 225 --brim 4`):** Wandering Towers **1 Equal Player Set**: `5×` Silk-safe Wizards v3 (`Spellbook`, `Alchemist`, `StaffMage`, `Apprentice`, `LanternKeeper`) + `6×` Option 1 Clamshell Potion Full Halves (`Potion_Opt1_Full_Half.stl`).
- [ ] **Optional on Same Spool:** `1× CK_Merchant.stl` (after quick manifold fix) or `food/` Birthday Cake.

### 3. Black / Charcoal PLA *(Next Up After Noodles Finish!)*
- [ ] **NEXT UP — Ikebana `A5 — Wind-Slumped Tri-Root (All-Smooth)` (`28h 19m`, `~410 g`, Matte Black PLA, confirm spool temp first!):**
  - STL: `ikebana/stl/concept_a/Ikebana_A5_Rooted_Fork.stl` (`198.5 × 192.6 × 277.3 mm`, `150.0 cm³` deep `Ø33 × 42 mm` quarter-turn bayonet weight chambers, `Ø42.0 × 95.0 mm` glass liner socket, `0.0 mm²` overhangs `> 48°`).
  - Locked stoneware fuzzy-skin slice command:
    ```bash
    plugins/3dprinter/skills/3dprinter/scripts/slice_x2.py ikebana/stl/concept_a/Ikebana_A5_Rooted_Fork.stl -o /tmp/ASX2_MatteBlack_Ikebana_A5.gcode --temp <SPOOL_TEMP> --preset flat --layer-height 0.20 --walls 5 --infill 15 --infill-pattern lightning --speed 55 --outer-wall-speed 25 --brim 0 --fuzzy-skin
    ```
- [ ] **Ikebana `3×` Quarter-Turn Bayonet Twist-Lock Weight Plugs (`~1h 10m`, `~12.3 g`, Matte Black PLA):**
  - STL: `ikebana/stl/concept_a/Ikebana_A5_Ballast_Plug.stl` (pack `3×` with `plate_tools.py pack`, slice with `--preset interlock --brim 0`, NO fuzzy skin).
- [ ] **Daytime (`~2 h`, `--preset interlock --layer-height 0.20`):** Catan `1–2× CK_Spear_Armory_Stand.stl` (12-slot upright spear rack).
- [ ] **M600 Swap (`~45 min`, `0.16 mm`):** `6× CK_Defender_VP.stl` (Black → Silk Gold at `Z = 2.90 mm` / Layer 20).
- [ ] **M600 Swap (`2× 3.5 h`, `0.20 mm`):** `4× CK_Improvement_Board.stl` (2 per plate; Black → White at `Z = 8.00 mm` / Layer 41).

### 4. Greens, Yellow, Terracotta, Sand & Remaining Player Colors
- [ ] **Dark Green:** `4× CK_Tracker_Peg.stl` (`~20 min`, `0.16 mm`) · Overnight: `4× Hex_Forest.stl` (`~8 h`, `0.16 mm`). *(Science Metropolis already done in Silk Two-Tone!)*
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
  - `M600` Tokens & Harbors (`0.16 mm`, confirm first relief-only layer at `Z = 3.40 mm` / `L22` since `0.24 + 20×0.16 = 3.44 mm`):
    - `14×` Black Lettered Number Tokens `Token_Num_<L>_<N>.stl` (Cream → Black, `Z = 3.40 mm` / L22).
    - `4×` Red Lettered Number Tokens `C_6, E_8, K_8, P_6` (Cream → Red, `Z = 3.40 mm` / L22).
    - `9×` Harbor Tokens (Cream → Ocean Blue, `Z = 3.40 mm` / L22).
- [x] **Bright Red — COMPLETE!**
  - [x] **Done (`4h 57m`, `~34.6 g`, `--preset tall --brim 0 --bottom-layers 12`):** Catan **Red Player Set** (`33` pcs: `15×` Road, `5×` Settlement, `4×` City, `3×` City Wall, `6×` v3 Spear-Knights).
  - [x] **Done (`15h 42m`, `~151.0 g`, `0.20 mm`, `--brim 4 --bottom-layers 10`, `68°` buildplate tree supports):** `2×` Red **Ketchup Bottles** (`Flasche_V2`) + Wandering Towers **Red Player Set** (`5×` Wizards v3 + `6×` Option 1 Clamshell Potion Full Halves).
- [ ] **Orange & Purple:**
  - Catan **Orange Player Set** (`~4 h`, 33 pcs, v3 Spear-Knights, `--preset tall --brim 0`).
  - `1× CK_Merchant.stl` (`~45 min`, Purple).

---

## Backlog
- [ ] **Catan Seafarers:** `2× Sea_Border_Straight_1x.stl`, `6–10× Hex_Ocean.stl`, `2× Hex_Gold_River.stl`.
- [ ] **Other Food Prints (`food/`):** Coffee Mug Fidget, Corn Cob, Olive Oil, Ketchup, Pumpkin Pie, Turkey Leg, Birthday Cake, Fried Egg.
