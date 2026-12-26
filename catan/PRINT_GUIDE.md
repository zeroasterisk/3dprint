# Catan: Cities & Knights — Print Guide (Sidewinder X2)

49 watertight, support-free (`<= 45°`), glue-free STLs in `stl/`, grounded at `Z = 0` for the **Artillery Sidewinder X2** (`0.4 mm` nozzle, single extruder).

## 1. Calibrated Slicer Settings

Use `plugins/3dprinter/skills/3dprinter/scripts/slice_x2.py` to enforce temperatures, `cool_min_temperature`, ABL (`G28 + G29 + M420 S1`), and tolerances:

| Setting | Value | Notes |
| :--- | :--- | :--- |
| **Supports** | **OFF** | All 49 STLs print support-free. |
| **Brim** | **OFF (`--brim 0`) for flat/wide parts; `--preset tall` (`4 mm` brim) for `< 16 mm` figures** | v4 City-sized Knights (`Ø14.2 mm`) and Merchant (`Ø13.0 mm`) are `< 16 mm`, so use `--preset tall`. |
| **Walls / Infill** | `4` walls (`1.6 mm`), `25%` gyroid | Strong dovetails, walls, and knight sockets. |
| **Tolerance** | `flow = 100%`, `xy_offset = -0.10 mm` | Calibrated for Matte PLA on Sidewinder X2. |
| **Layer Height** | `0.20 mm` (frame, boards, armory) · `0.16 mm` (hexes, tokens, figures) | `0.24 mm` Layer 0 at `15 mm/s`. |

## 2. Single-Pause `M600` 2-Color Swaps

Scrub the slicer layer preview and place `M600` on the **first layer where only raised graphics appear**:

| Part | Base | Top Relief | Relief `Z` | First Relief Layer |
| :--- | :--- | :--- | :---: | :--- |
| `Token_Num_A_5..R_11.stl` | Cream | Black *(Red for `6 & 8`)* | `3.40 mm` | L22 `@ 0.16 mm` *(confirm first relief-only layer; `0.24+20×0.16=3.44 mm`)* |
| `Harbor_*.stl` | Cream | Ocean Blue | `3.40 mm` | L22 `@ 0.16 mm` *(or L18 `@ 0.20 mm`; matches Tokens)* |
| `CK_Defender_VP.stl` | Charcoal | Silk Gold | `2.90 mm` | L20 `@ 0.16 mm` |
| `CK_Improvement_Board.stl` | Charcoal | White | `8.00 mm` | L41 `@ 0.20 mm` |

## 3. Core Bill of Materials (49 STLs · 241 Core Pieces)

| Category | STL Files & Core Quantities | Footprint |
| :--- | :--- | :--- |
| **Sea Frame & Track** | `Sea_Border_A` (×3), `Sea_Border_B` (×3), `CK_Barbarian_Track` (×1), `Sea_Border_Dock_Plug` (×2) | `228.5 × 89.9 mm` |
| **Terrain Biomes** | `Hex_Forest` (×4), `Hex_Pasture` (×4), `Hex_Fields` (×4), `Hex_Hills` (×3), `Hex_Mountains` (×3), `Hex_Desert` (×1) | `79.5 × 91.8 mm` |
| **Board Tokens** | `Token_Num_A_5..R_11` (×18 unique lettered `A–R` discs), `Harbor_*` (×9), `CK_Defender_VP` (×6) | `26.0 × 26.0 × 4.0 mm` |
| **4 Player Sets** | Per color (Red, Blue, Orange, White): `Piece_Road` (×15), `Piece_Settlement` (×5), `Piece_City` (×4), `CK_City_Wall` (×3), `CK_Knight_Lv1_Spear` (×2, 1-point), `CK_Knight_Lv2_Spear` (×2, 2 big horns), `CK_Knight_Lv3_Spear` (×2, 3-point) | `14.2 × 14.2 mm` (Knight) · `18.2 mm` (Wall) |
| **Active Spears & Rack** | `CK_Knight_Active_Spear` (×24, Silk Gold, prints flat) · `CK_Spear_Armory_Stand` (×2, Charcoal, 12 slots each) | `9.5 × 21.8 mm` · `79.6 × 31.6 mm` |
| **Shared Figures** | `CK_Metropolis_Trade/Politics/Science` (×3), `CK_Barbarian_Ship` (×1), `CK_Merchant` (×1, watertight wide-brim/pack/pouch), `Piece_Robber` (×1) | `13.0 × 13.0 × 20.1 mm` (Merchant) |
| **Dashboards** | `CK_Improvement_Board` (×4), `CK_Tracker_Peg` (×12: 4 Yellow, 4 Blue, 4 Green) | `184.0 × 94.0 mm` |
| **Fit-First Tests (v4)** | `Test_Dovetail_Tight_Ladder.stl`, `Test_V4_FitFirst_Plate.stl` (dovetail ladder + Lv2 Knight + half-size Spear) | `115.7 × 46.5 mm` |
| **Optional / Seafarers** | `Sea_Border_Straight_1x`, `Hex_Ocean`, `Hex_Gold_River`, `Test_RollingMagnet_12x5x3_Base/Cap` | `89.9 × 60.7 mm` |

*(Reuses retail Catan / Cities & Knights cards and dice.)*

## 4. Key Engineering Notes

- **Sea Border Dovetails (v4 — All-New Matched System):** Tightened to `female = +0.06 mm` / `male = -0.06 mm` (`0.12 mm` CAD/side, `~0.32 mm` real plastic with `xy_offset = -0.10 mm`) with matched depth (`10.2 mm` fem / `10.0 mm` male) and tighter inner coast span (`SEA_BORDER_PITCH = 79.62 mm`, `SEA_COAST_OFFSET = 0.12 mm`). **Before printing the full 6-piece wavy border:** measure 5 tight-packed existing printed hexes and print `Test_V4_FitFirst_Plate.stl`.
- **Spear-Knight Active Mechanic (v4 — City-Sized + Half Spears):** `Ø14.2 mm` beveled plinth Knights matching City scale (`18.4 / 19.7 / 20.5 mm` tall) with distinct full helmets (Lv1 1-point, Lv2 2 big horns, Lv3 3-point great-helm) and a `14.5°` diagonal through-body `~3.0°` tapered socket (`8.4 mm` seat, `>= 40.1°` armed tipping angle, `22.2 mm` adjacent duel gap, `0` forward hits across Lv1–Lv3). Half-size `21.8 mm` Silk Gold spears print flat and store in the compact `79.6 × 31.6 mm` 12-slot Armory Stand.
