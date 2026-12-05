# Catan: Cities & Knights — Print Guide (Sidewinder X2)

49 watertight, support-free (`<= 45°`), glue-free STLs in `stl/`, grounded at `Z = 0` for the **Artillery Sidewinder X2** (`0.4 mm` nozzle, single extruder).

## 1. Calibrated Slicer Settings

Use `plugins/3dprinter/skills/3dprinter/scripts/slice_x2.py` to enforce temperatures, `cool_min_temperature`, ABL (`G28 + G29 + M420 S1`), and tolerances:

| Setting | Value | Notes |
| :--- | :--- | :--- |
| **Supports** | **OFF** | All 49 STLs print support-free. |
| **Brim** | **OFF (`--brim 0`)** | `Ø18 mm` Spear-Knights and wide bases stick brimless with `xy_offset_layer_0 = 0.0` and `65 °C` Layer 0. |
| **Walls / Infill** | `4` walls (`1.6 mm`), `25%` gyroid | Strong dovetails, walls, and knight sockets. |
| **Tolerance** | `flow = 100%`, `xy_offset = -0.10 mm` | Calibrated for Matte PLA on Sidewinder X2. |
| **Layer Height** | `0.20 mm` (frame, boards, armory) · `0.16 mm` (hexes, tokens, figures) | `0.24 mm` Layer 0 at `15 mm/s`. |

## 2. Single-Pause `M600` 2-Color Swaps

Scrub the slicer layer preview and place `M600` on the **first layer where only raised graphics appear**:

| Part | Base | Top Relief | Relief `Z` | First Relief Layer |
| :--- | :--- | :--- | :---: | :--- |
| `Token_Num_2..12.stl` | Cream | Black *(Red for `6 & 8`)* | `2.20 mm` | L15 `@ 0.16 mm` (or L12 `@ 0.20 mm`) |
| `Harbor_*.stl` | Cream | Ocean Blue | `3.40 mm` | L23 `@ 0.16 mm` (or L18 `@ 0.20 mm`) |
| `CK_Defender_VP.stl` | Charcoal | Silk Gold | `2.90 mm` | L20 `@ 0.16 mm` |
| `CK_Improvement_Board.stl` | Charcoal | White | `8.00 mm` | L41 `@ 0.20 mm` |

## 3. Core Bill of Materials (49 STLs · 241 Core Pieces)

| Category | STL Files & Core Quantities | Footprint |
| :--- | :--- | :--- |
| **Sea Frame & Track** | `Sea_Border_A` (×3), `Sea_Border_B` (×3), `CK_Barbarian_Track` (×1), `Sea_Border_Dock_Plug` (×2) | `228.5 × 89.9 mm` |
| **Terrain Biomes** | `Hex_Forest` (×4), `Hex_Pasture` (×4), `Hex_Fields` (×4), `Hex_Hills` (×3), `Hex_Mountains` (×3), `Hex_Desert` (×1) | `79.5 × 91.8 mm` |
| **Board Tokens** | `Token_Num_2..12` (×18), `Harbor_*` (×9), `CK_Defender_VP` (×6) | `26.0 × 26.0 mm` |
| **4 Player Sets** | Per color (Red, Blue, Orange, White): `Piece_Road` (×15), `Piece_Settlement` (×5), `Piece_City` (×4), `CK_City_Wall` (×3), `CK_Knight_Lv1_Spear` (×2), `CK_Knight_Lv2_Spear` (×2), `CK_Knight_Lv3_Spear` (×2) | `18.0 × 18.0 mm` (Knight) · `18.2 mm` (Wall) |
| **Active Spears & Rack** | `CK_Knight_Active_Spear` (×24, Silk Gold, prints flat) · `CK_Spear_Armory_Stand` (×2, Charcoal, 12 slots each) | `14.1 × 41.5 mm` · `109.6 × 41.6 mm` |
| **Shared Figures** | `CK_Metropolis_Trade/Politics/Science` (×3), `CK_Barbarian_Ship` (×1), `CK_Merchant` (×1), `Piece_Robber` (×1) | `19.2 × 15.0 mm` |
| **Dashboards** | `CK_Improvement_Board` (×4), `CK_Tracker_Peg` (×12: 4 Yellow, 4 Blue, 4 Green) | `184.0 × 94.0 mm` |
| **Optional / Seafarers** | `Sea_Border_Straight_1x`, `Hex_Ocean`, `Hex_Gold_River`, `Test_RollingMagnet_12x5x3_Base/Cap` | `89.9 × 60.7 mm` |

*(Reuses retail Catan / Cities & Knights cards and dice.)*

## 4. Key Engineering Notes

- **Sea Border Dovetails:** Calibrated 2-curve male (`-0.68 mm`) and female (`+0.14 mm`) clearances are baked into `build_board_core.py`.
- **Spear-Knight Active Mechanic:** Counterbalanced `Ø18.0 mm` plinth Knights (`30.6°–32.2°` real-mass armed tip stability) with a unified `14.5°` diagonal through-body `2.8°` collarless tapered socket across Lv1/Lv2/Lv3 (`12.8 mm` seat, `>= 2.04 mm` walls, `0.0 mm²` steep overhangs, `+8.1 mm` adjacent duel gap, zero wobble). Universal `41.5 mm` Silk Gold spears drop in with one hand and store upright in the 12-slot Armory Stand.
