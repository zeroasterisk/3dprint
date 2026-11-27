# Catan: Cities & Knights — Artillery Sidewinder X2 Print & Play Guide

Welcome to your custom, **zero-support, zero-glue, single-extruder** 3D-printable **Settlers of Catan + Cities & Knights** (4-player, Seafarers-ready) suite! Every single one of the **48 STLs** in `stl/` is procedurally generated in Blender 5.3, verified **100% manifold (0 non-manifold edges)**, strictly **`<= 45°` support-free**, and pre-oriented flat on `Z = 0` for your **Artillery Sidewinder X2** (`300 × 300 × 400 mm` bed).

---

## 1. Recommended Slicer Profile (Cura / PrusaSlicer / OrcaSlicer)
- **Printer:** Artillery Sidewinder X2 (`0.4 mm` nozzle, direct drive)
- **Material:** Standard PLA (or PETG for the 6 Sea Border segments if you want extra-springy dovetails; PLA with 4 walls works great too!)
- **Supports:** **OFF (0% supports required across all 48 STLs)**
- **Brim / Raft:** **None** (all parts have wide flat bases with anti-elephant's-foot bottom chamfers)
- **Walls / Perimeters:** **4 walls** (`1.6 mm`) for structural strength on dovetails & walls
- **Infill:** **15% Gyroid** (fast, strong, quiet)
- **Layer Heights:**
  - `0.20 mm` for Sea Border segments, Barbarian Track, Improvement Boards, and Rolling-Magnet test base
  - `0.16 mm` for Terrain Hexes, Tokens, and all Player / C&K Figures

---

## 2. Single-Pause `M600` 2-Color Filament Swap Heights (Single Extruder!)
These 4 part families have **coplanar top relief graphics** designed for an effortless 30-second color swap (`Extensions → Post Processing → Pause at Height` in Cura, or `Add Color Change` in PrusaSlicer/OrcaSlicer):

| Part | Base Filament | Top Relief Filament | Relief Starts (`Z`) | First Relief-Only Layer |
| :--- | :--- | :--- | :---: | :---: |
| `Token_Num_2..12.stl` | Cream / Ivory | Black *(Red for `6` & `8`!)* | `2.20 mm` | **Layer 15** `@ 0.16 mm` *(or **Layer 12** `@ 0.20 mm`, exact!)* |
| `Harbor_*.stl` | Cream / Ivory | Ocean / Navy Blue | `3.40 mm` | **Layer 23** `@ 0.16 mm` *(or **Layer 18** `@ 0.20 mm`, exact!)* |
| `CK_Defender_VP.stl` | Charcoal / Black | Metallic / Silk Gold | `2.90 mm` | **Layer 20** `@ 0.16 mm` |
| `CK_Improvement_Board.stl` | Dark Charcoal | White / Cream | `8.00 mm` | **Layer 41** `@ 0.20 mm` *(exact!)* |

> **Slicer Check Rule:** Always scrub your slicer's layer preview and place the `M600` pause on the **first layer where ONLY the raised text/rim/symbols appear** (accounts for any custom first-layer height such as `0.20 mm` under `0.16 mm` layers). Batch all black Number Tokens on one plate, and `6` & `8` together on a second quick plate so you only do 2 pauses total!

---

## 3. Recommended Print Order (Avoid Burnout — Play Fast!)

### Step 0 — ~3.5-Hour Fit & Tolerance Check (Print First!)
Before printing full batches, print one quick test plate to confirm your Sidewinder X2's horizontal expansion / flow:
- `1× Sea_Border_A.stl` + `1× Sea_Border_B.stl` (test convex-peak dovetail fit — should slide smoothly with light thumb pressure)
- `1× CK_City_Wall.stl` + `1× Piece_City.stl` + `1× CK_Metropolis_Trade.stl` (test 3-tier interlocking stack)
- `1× CK_Knight_Lv3.stl` + `1× CK_Knight_Active_Ring.stl` (test Gold Active Collar fit)
- *(Optional)* `2× Test_RollingMagnet_12x5x3_Base.stl` + `2× Cap.stl` if you want to test reusing your existing `12×5×3 mm` bar magnets in the `Ø7.0 mm` self-aligning rolling tunnels!

### Step 1 — Board Core (Sea Frame, 19 Biomes, Barbarian Track & Tokens)
Print in color batches (your `300 × 300 mm` bed easily holds **6 Terrain Hexes per plate** or **3 Sea Borders per plate**!):
1. **Ocean Blue (`0.20 mm`):** `3× Sea_Border_A`, `3× Sea_Border_B`, `1× CK_Barbarian_Track`, `2× Sea_Border_Dock_Plug`
2. **Dark Green (`0.16 mm`):** `4× Hex_Forest`
3. **Lime / Light Green (`0.16 mm`):** `4× Hex_Pasture`
4. **Golden Yellow (`0.16 mm`):** `4× Hex_Fields`
5. **Terracotta / Brick Red (`0.16 mm`):** `3× Hex_Hills`
6. **Slate Gray (`0.16 mm`):** `3× Hex_Mountains`
7. **Sand / Tan (`0.16 mm`):** `1× Hex_Desert`
8. **Tokens (`0.16 mm`, 1-pause `M600`):**
   - Number Tokens (18 total): `2(×1), 3(×2), 4(×2), 5(×2), 6(×2), 8(×2), 9(×2), 10(×2), 11(×2), 12(×1)`
   - Harbor Tokens (9 total): `Harbor_3to1(×4)` + `Wood, Brick, Wool, Wheat, Ore (×1 each)`
   - Defender of Catan VPs: `6× CK_Defender_VP`

### Step 2 — Cities & Knights Pieces & Player Dashboards
1. **Per Player Color (`0.16 mm` — repeat 1 plate each in Red, Blue, Orange, White):**
   - `15× Piece_Road`, `5× Piece_Settlement`, `4× Piece_City`, `3× CK_City_Wall`, `2× CK_Knight_Lv1`, `2× CK_Knight_Lv2`, `2× CK_Knight_Lv3`
2. **Silk / Metallic Gold (`0.16 mm` — 1 quick plate):**
   - `24× CK_Knight_Active_Ring` *(exclusively Gold for instant contrast against all 4 player colors including White!)*
3. **Shared Special Figures (`0.16 mm`):**
   - `1× CK_Metropolis_Trade` (Yellow/Gold), `1× CK_Metropolis_Politics` (Blue), `1× CK_Metropolis_Science` (Green)
   - `1× CK_Barbarian_Ship` (Black), `1× Piece_Robber` (Charcoal), `1× CK_Merchant` (Purple)
4. **Personal City Improvement Dashboards (`0.20 mm` — 2 boards fit per plate!):**
   - `4× CK_Improvement_Board` (Charcoal + White `M600` swap at `Z = 8.00 mm`)
   - `12× CK_Tracker_Peg` (`4×` Yellow, `4×` Blue, `4×` Green)

### Step 3 — Optional Seafarers Expansion (Whenever You're Ready!)
Because every Sea Border joint is perpendicular at convex coastal peaks, simply print:
- `2× Sea_Border_Straight_1x.stl` (Ocean Blue — plugs into opposite sides of the 6-piece Sea Border!)
- `6–10× Hex_Ocean.stl` (Ocean Blue) + `2× Hex_Gold_River.stl` (Gold/Tan)
*(Reuses your retail Seafarers player ships & pirate, or print additional ships later.)*

---

## 4. Complete 48-STL Inventory & Master BOM (239 Core Pieces)

| Category | STL Files | Core Qty | Max Footprint |
| :--- | :--- | :---: | :---: |
| **Sea Frame & Track** | `Sea_Border_A` (3), `Sea_Border_B` (3), `CK_Barbarian_Track` (1), `Sea_Border_Dock_Plug` (2) | 9 | `228.5 × 89.9 mm` |
| **Terrain Biomes** | `Hex_Forest` (4), `Hex_Pasture` (4), `Hex_Fields` (4), `Hex_Hills` (3), `Hex_Mountains` (3), `Hex_Desert` (1) | 19 | `79.5 × 91.8 mm` |
| **Board Tokens** | `Token_Num_2..12` (18), `Harbor_*` (9), `CK_Defender_VP` (6) | 33 | `26.0 × 26.0 mm` |
| **4 Player Sets** | `Piece_Road` (60), `Piece_Settlement` (20), `Piece_City` (16), `CK_City_Wall` (12), `CK_Knight_Lv1..3` (24) | 132 | `22.0 × 5.2 mm` (Road) / `18.2 × 18.2 mm` (Wall) |
| **Active Collars** | `CK_Knight_Active_Ring` (24 in Silk Gold) | 24 | `16.3 × 16.3 mm` |
| **Shared Figures** | `CK_Metropolis_Trade/Politics/Science` (3), `CK_Barbarian_Ship` (1), `CK_Merchant` (1), `Piece_Robber` (1) | 6 | `19.2 × 15.0 mm` |
| **Dashboards** | `CK_Improvement_Board` (4), `CK_Tracker_Peg` (12) | 16 | `184.0 × 94.0 mm` |
| **Seafarers + Bonus** | `Sea_Border_Straight_1x`, `Hex_Ocean`, `Hex_Gold_River`, `Test_RollingMagnet_12x5x3_Base/Cap` | *Optional* | `89.9 × 60.7 mm` |

*(Reuses your existing retail Catan / Cities & Knights Resource, Commodity, Progress cards, and numbered + Event dice.)*
