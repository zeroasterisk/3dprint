# Catan: Cities & Knights — 3D Printable Master Design Specification (v3.0 + v4.0 Draft)

> [!IMPORTANT]
> **v4.0 Playtest-Feedback Draft (Branch `feat/catan-v4-playtest-feedback`, Refs #1 — NOT YET MERGED):**
> This branch updates four subsystems based on playtest feedback; verify physically with `Test_V4_FitFirst_Plate.stl` and measure **5 tight-packed printed hexes** before committing to the full 6-segment wavy Sea Border print.
> - **Sea Border (all new matched system):** Tightened dovetails (`DOVETAIL_CLEAR_FEM = 0.06`, `DOVETAIL_CLEAR_MALE = -0.06`, `0.12 mm` CAD/side), tightened inner coastline (`SEA_BORDER_PITCH = 79.62`, `SEA_COAST_OFFSET = 0.12`, pocket `398.34 mm`), smooth boolean-`INTERSECT` clipped wavy ocean top, support-free whale & dolphin reliefs.
> - **City-Sized Spear-Knights & Half-Size Spears:** Scaled plinth to `Ø14.2 mm` (`BASE_R = 7.1`, `KNIGHT_X = -1.15`), distinct full helmets (`Lv1` 1-point conical, `Lv2` 2 big curved horns, `Lv3` 3 crown points), unified `14.5°` diagonal through-body bore, `21.8 mm` flat spear (`SEAT_DEPTH = 8.4`, `TAPER_CLEAR = 0.10`), and compact `79.6 × 31.6 × 11.2 mm` 2×6 armory stand.
> - **Merchant (`CK_Merchant.stl`):** Watertight redesign (`13.0 × 13.0 × 20.1 mm`, `non_manifold=0`, `0.00 mm²` overhangs) with wide-brim hat + tilted beret, belted robe, bulging coin pouch, and travel pack.
> - **Lettered Number Discs (`Token_Num_A_5.stl` .. `Token_Num_R_11.stl`):** Expanded from 10 unlettered discs to 18 unique `Ø26.0 × 4.0 mm` discs (`3.40 mm` base + `0.60 mm` raised top relief, `M600` at `Z = 3.40 mm` / Layer 21) matching the official `A`–`R` spiral with bold `4.1 mm` orientation letters.

## 1. Design Goals & Hardware Constraints
- **Target Game:** Settlers of Catan + **Cities & Knights** expansion (**4-player P0**), with modular future expansion support for **Seafarers**. Retail Catan/C&K **cards** (Resources, Commodities, Progress Cards) and **dice** (2 numbered + 1 Event Die) are reused.
- **Design North Star:** *Fun, interesting, functional, and easy* — high tabletop presence, intuitive gameplay ergonomics, zero glue, zero supports, zero fragile pins.
- **Target Printer:** **Artillery Sidewinder X2**
  - Build Volume: `300 × 300 × 400 mm` (all single parts strictly `<= 270 mm` for comfortable margin)
  - Extruder: Single-extruder direct drive, `0.4 mm` brass nozzle
  - Color Strategy: One filament color per print batch (with optional single-pause `M600` filament swap at top layers for Number Tokens, Harbor Tokens, Defender VP Tokens, and City Improvement Boards)
  - Recommended Materials: PLA (or PETG for Sea Border dovetails if desired; joints engineered for high durability in standard PLA with 4 walls)
- **FDM Tolerance & Printability Standards:**
  - Interlocking board dovetails: `0.28 mm` per-side XY clearance, `0.6 mm` bottom chamfer (prevents elephant's foot binding)
  - Drop-in gameplay sockets (Harbors, Number Tokens, City-in-Wall, Metropolis-on-City, Knight-in-Active-Ring, Tracker Pegs): `0.30 mm` radial / per-side clearance
  - Minimum structural wall thickness: `>= 1.6 mm` (4 perimeters at 0.4 mm nozzle) everywhere structural (except `1.2 mm` = 3 perimeters on the optional rolling-magnet outer face to maximize magnetic pull)
  - Maximum overhang angle: `<= 45°` everywhere (**100% support-free**)

---

## 2. Master Coordinate System & Board Geometry

### 2.1 Hex Grid Standard (Pointy-Top Axial Coordinates)
- **Grid Pitch (Flat-to-Flat):** `W = 80.0 mm`
- **Circumradius (Center-to-Vertex):** `R = W / sqrt(3) = 46.188 mm`
- **Edge Length:** `S = R = 46.188 mm`
- **4-Player Island Layout:** 19 Land Hexes in the classic `3–4–5–4–3` hexagonal cluster (axial radius 2: `max(|q|, |r|, |q+r|) <= 2`).
- **Outer 4-Player Board Footprint (including Sea Border):** `~530 × 470 mm` (fits any standard dining table).

### 2.2 Board Connection System: Serrated Interlocking Sea-Border Frame (Zero Magnets Required)
1. **30-Edge Serrated Zig-Zag Coastline (Exact Mathematical Fit):**
   - A 19-hex `3–4–5–4–3` Catan island has a **30-edge serrated zig-zag coastline** (5 coastal hex edges per 60° side: 3 coastal edges on each corner hex, 2 coastal edges on each middle-side hex).
   - The 6 locked Sea Border segments trace this **exact 30-edge serrated inner contour** offset outward by `+0.30 mm` clearance (`+0.60 mm` diametral containment gap across opposite edges), locking all 19 terrain hexes tightly in place with zero rotation and zero drift.
2. **Coplanar Coastal Road Channels & Vertex Pads (Built Into the Sea Border):**
   - Along every coastal edge of the Sea Border inner lip:
     - **Coastal Half-Road Channel:** `3.0 mm` wide × `1.2 mm` deep (`Z = 5.8 mm`), stopping cleanly at `R = 10.2 mm` from every coastal vertex (combining with the land hex's `3.0 mm` half-channel to form a full `6.0 mm` coastal road trough).
     - **Coastal Vertex Pad:** Coplanar flat pad at `Z = 7.0 mm` extending to `R = 10.2 mm` around every coastal vertex so coastal Settlements, Cities, City Walls (`R = 9.85 mm`), and Active Knights (`R = 8.2 mm`) sit 100% flat with zero ledge tilt.
     - Outside the `R = 10.2 mm` pads and `3.0 mm` channels, the ocean surface steps smoothly up (`45°` coastal shore bevel) to the wave-textured ocean crest at `Z = 8.5 mm`, extending outward to a **`38.0 mm` ocean rim width** measured from the outer coastal peak line.
3. **6 Interlocking Ocean Border Segments (`Sea_Border_A.stl` ×3, `Sea_Border_B.stl` ×3) — Convex-Peak Cuts & Seafarers-Compatible Geometry:**
   - **Convex-Peak Perpendicular Joint Placement:** Each segment spans **5 consecutive coastal hex edges (`e0..e4`)** including one 60° island corner turn, and terminates at the **convex coastal peaks** of the middle coastal hexes (where the sea angle is `240°` wide, giving `~30 mm` clearance from every harbor bay!).
   - At each joint vertex, the `Z = 7.0 mm` sea-side wedge of the `R = 10.2 mm` vertex pad meets cleanly along a **coplanar flush butt seam**, while the **full-height `8.5 mm` chunky chamfered dovetail joint** (`14.0 mm` tail width, `8.4 mm` neck width, `0.28 mm` per-side clearance, `0.6 mm` bottom chamfer) sits strictly outside **`R >= 12.5 mm`** inside the `38.0 mm` ocean rim, aligned **strictly perpendicular** to the straight island side.
   - Because every joint is perpendicular to the straight hex-row axis at a convex peak, **`Sea_Border_Straight_1x.stl`** (`80.0 mm` pitch, 2 coastal zig-zag edges, identical perpendicular dovetail keys) inserts cleanly on any two opposite sides to expand into **Seafarers** or rectangular layouts without reprinting a single land hex or corner border!
   - Segment bounding box: `~236 × 82 × 8.5 mm` (fits flat on Sidewinder X2 `300 × 300 mm` bed).
4. **Official 9 Swappable Harbor Docks (`3–3–4` Coastal Edge Pitch):**
   - Numbering the 10 coastal edges across an adjacent `A(e0..e4) – B(e5..e9)` segment pair starting from a convex peak:
     - **Type A Segment (×3):** Recessed trapezoidal Harbor Bays at **`e1` and `e4`** (2 harbors).
     - **Type B Segment (×3):** Recessed trapezoidal Harbor Bay at **`e7`** (1 harbor).
   - Alternating `A–B–A–B–A–B` around the 30 coastal edges places all **9 harbors** at exact official `3–3–4` spacing (zero shared vertices, every harbor facing one single coastal hex edge with twin pier pointers indicating its two legal coastal vertices).
   - **Harbor Bay Pocket Dimensions:** Trapezoidal recess `22.0 mm` inner coastal width × `26.0 mm` outer ocean width × `18.0 mm` radial depth × `3.0 mm` deep (floor at `Z = 5.5 mm`), starting `4.0 mm` outward from the coastal road channel so coastal roads and vertex pads remain 100% unobstructed.
5. **Clip-On Barbarian Track Dock (Explicit Non-Harbor Edge):**
   - Every **Type B** segment includes an exterior female dovetail dock centered on its **non-harbor straight outer ocean edge** (`e5–e6` side, strictly clear of the `e7` harbor bay!) so the **Cities & Knights Barbarian Track** clips rigidly onto any of 3 convenient table sides with zero harbor interference.
6. **Seafarers Starter Kit (Included in STL Suite):**
   - `Sea_Border_Straight_1x.stl` (1-hex straight sea extension, `80.0 mm` pitch, 2 coastal edges)
   - `Hex_Ocean.stl` (wave-sculpted open-sea hex matching the `79.5 mm` hex standard)
   - `Hex_Gold_River.stl` (gold-vein river canyon hex for Seafarers scenarios)

### 2.3 Bonus Optional Experiment: Self-Aligning Rolling-Magnet Base (`Test_RollingMagnet_12x5x3.stl`)
- Standalone 2-tile optional proof-of-concept reusing the user's existing `12 × 5 × 3 mm` rectangular bar magnets.
- 6 enclosed **`7.0 mm` teardrop-profile horizontal rolling tunnels** (`12.8 mm` axial length; since $\sqrt{5^2 + 3^2} = 5.83\text{ mm}$, gives `1.17 mm` diametral clearance for effortless 180° roll) with a **`1.2 mm` outer wall** (3 perimeters → `<= 2.6 mm` magnet-to-magnet separation across mating tiles) and a snap-on bottom retention ring.
- Completely optional and decoupled from the primary zero-magnet Sea-Border board.

---

## 3. Terrain Hexes (19 One-Piece Tiles — Zero Glue, Zero Supports)

### 3.1 Shared Functional Base Anatomy
- **Outer Hex Size:** `79.5 mm` flat-to-flat (`0.50 mm` inter-hex clearance for effortless drop-in inside the Sea Border).
- **Base Deck Height:** `Z = 7.0 mm` (coplanar with Sea Border coastal vertex pads).
- **Flat Vertex Pads (`R = 10.2 mm`, `Ø20.4 mm`):** Coplanar at `Z = 7.0 mm` at all 6 corners. Accommodates City Walls (`18.2 mm` flat-to-flat octagon → `R = 9.85 mm`), Active Knights (`R = 8.2 mm`), Cities, and Settlements with comfortable margin.
- **Terminated Recessed Road Channels:** Along all 6 outer edges, `3.0 mm` wide × `1.2 mm` deep (`Z = 5.8 mm`), **strictly terminating at `R = 10.2 mm` from each vertex** (leaving a `25.8 mm` long road trough for `22.0 mm` roads — never cutting into the vertex pads).
- **Recessed Center Number-Token Dish:** Centered on all 5 resource biomes (`Ø26.6 mm`, `1.5 mm` deep, floor at `Z = 5.5 mm`, plus a `5.5 mm` finger-lift notch on one edge). When a `2.8 mm` tall Number Token drops in, it sits **`+1.3 mm` proud** of the `Z = 7.0 mm` deck for effortless finger pickup while locked laterally against sliding.

### 3.2 Six Distinct, Strictly Support-Free (`<= 45°`) 3D Biomes (Single Color Per Biome)
All scenery stays strictly outside the center `R = 15.0 mm` dish zone and outside the `R = 10.8 mm` vertex pad zones:
1. **Forest (`Hex_Forest.stl` ×4 — Dark Green):** 10–12 tiered faceted conifer pine trees (`12–19 mm` total Z, conical tiers `<= 40°` overhang), mossy boulders, and a carved woodcutter stump.
2. **Pasture (`Hex_Pasture.stl` ×4 — Light/Lime Green):** Soft terraced rolling hills, chunky low **dry-stone pasture walls** (zero horizontal floating rails), and 4 stylized **resting/grazing solid-base wool sheep mounds** (chunky wool body fused directly to the hillside, raised head `<= 35°` — zero thin overhanging legs).
3. **Fields (`Hex_Fields.stl` ×4 — Golden Yellow):** Sculpted wind-swept terraced wheat furrow ridges + a charming miniature gabled stone barn/granary silhouette.
4. **Hills (`Hex_Hills.stl` ×3 — Terracotta / Brick Red):** Stepped clay quarry ledges, stacked brick pallets, and a domed terracotta brick kiln.
5. **Mountains (`Hex_Mountains.stl` ×3 — Slate Gray):** Dramatic multi-faceted jagged alpine peaks (`15–22 mm` total Z) + a **corbeled `45°` peaked mine portal** (strictly `<= 45°` triangular/peaked lintel, zero rounded overhangs).
6. **Desert (`Hex_Desert.stl` ×1 — Sand / Tan):** Sweeping wind-rippled sand dunes, a sunken oasis basin with stepped sandstone retaining ring, and a **weathered stepped sandstone obelisk + twin broken ruin pillars** (zero arches/overhangs). Flat central arena (`Ø22 mm` at `Z = 7.0 mm`) stages the Robber (no number dish).

---

## 4. Board Tokens & Barbarian Track

### 4.1 Number Tokens (`Token_Num_2.stl` .. `Token_Num_12.stl` — 18 Total)
- `Ø26.0 mm × 2.8 mm` chamfered discs (`2.2 mm` base + `0.6 mm` raised top relief).
- **Coplanar Raised Outer Rim Ring (`+0.6 mm`, `1.8 mm` wide):** Matches the exact height of the bold numerals and probability pips (`1–5` dots) so the **Robber (`Ø14 mm`)** and **Merchant (`Ø13 mm`)** stand 100% flat on 3-point rim+numeral support with zero wobble.
- Designed for an optional **single-pause `M600` filament swap at `Z = 2.2 mm`** (Cream base → Black text; Red text for `6` & `8`).
- Official 4-player counts: `2(×1), 3(×2), 4(×2), 5(×2), 6(×2), 8(×2), 9(×2), 10(×2), 11(×2), 12(×1)`.

### 4.2 Swappable Harbor Tokens (9 Total)
- Trapezoidal ocean-dock wedges (`21.4 × 25.4 × 17.4 mm`, `0.30 mm` per-side clearance in Sea Border harbor bays; `4.0 mm` tall so top sits `+1.0 mm` proud of the `Z = 8.5 mm` sea crest for easy swapping) with twin pointing pier posts directed at the two legal coastal vertices.
- Raised `3:1` (×4) or `2:1` + bold resource emblem (Wood, Brick, Wool, Wheat, Ore — ×1 each) at `+0.6 mm` relief for single-swap 2-color clarity.

### 4.3 Official 8-Space Clip-On Barbarian Track (`CK_Barbarian_Track.stl` ×1 — Ocean Blue)
- Clips onto the exterior dovetail of any Type B Sea Border segment (`186 × 44 × 8.5 mm`).
- **8 recessed circular sea-wave spaces (`Ø16.0 mm`, `1.2 mm` deep) = Official 7 Moves to Raid:**
  - **Space 0:** Pirate Cove starting bay (embossed anchor/cove ring)
  - **Spaces 1–6:** Six choppy open-sea wave medallions
  - **Space 7:** **RAID!** landing bay with raised crenellated breach ring & crossed-axes emblem so everyone sees immediately when Catan is 1 ship roll away from attack.

### 4.4 Defender of Catan Victory Point Tokens (`CK_Defender_VP.stl` ×6 — Gold or Bronze)
- Chunky `Ø24.0 × 3.5 mm` embossed heater-shield victory medallions (`2.9 mm` base + `0.6 mm` raised shield + `"1 VP"` emblem, optional single-pause `M600` contrast swap).

---

## 5. Cities & Knights + Base Game Pieces (4 Player Colors)

### 5.1 Base Player Pieces (Per Player: Red, Blue, Orange, White)
- **Roads (`Piece_Road.stl` ×15/player):** `22.0 × 5.2 × 4.2 mm` chamfered cobblestone bars — drop cleanly into the `25.8 × 6.0 mm` hex road troughs.
- **Settlements (`Piece_Settlement.stl` ×5/player):** `11.5 × 9.5 × 12.0 mm` stylized cottage with pitched roof & chimney.

### 5.2 Stabilized Interlocking City + City Wall + Metropolis Stack (Zero Overhangs, Zero Toppling!)
- **City Wall (`CK_City_Wall.stl` ×3/player):** Crenelated **octagonal** stone bastion (`18.2 mm` outer flat-to-flat → `R = 9.85 mm`, comfortably inside the `R = 10.2 mm` vertex pad; `5.5 mm` tall) with a **concentric octagonal socket (`14.2 mm` flat-to-flat**, `2.2 mm` deep) — guaranteeing a rock-solid **uniform `2.0 mm` wall thickness** (5 perimeters!) all the way around with zero corner punch-through.
- **City (`Piece_City.stl` ×4/player):** Compact medieval keep on a matching **`13.6 mm` flat-to-flat octagonal plinth base** (`0.30 mm` clearance on every flat inside the City Wall socket; `15.0 mm` main keep height) crowned by a centered **male chamfered turret post (`Ø6.0 mm × 2.8 mm` tall, prints upward with zero overhang!)**.
- **3 Metropolises (Shared — 1 Yellow/Gold Trade, 1 Blue Politics, 1 Green Science):**
  - **Inverted Support-Free Joint:** Each Metropolis has a wide, **flat `Ø13.0 mm` circular base** (massive bed adhesion, stands upright stably on the table before being claimed!) with a recessed **`Ø6.6 mm × 3.0 mm` female bottom socket** topped by a **`45°` conical ceiling** (zero supports!). Drops cleanly over any City's turret post (`0.30 mm` radial clearance), adding `17–20 mm` height (total City+Metropolis height `32–35 mm`, stable `~2.4:1` aspect ratio).
  - **Trade Metropolis (`CK_Metropolis_Trade.stl`, `15.4 × 15.4 × 20.8 mm`):** Byzantine fluted-dome cathedral with 8 swept meridian ribs, 4 deeply engaged corner pavilions, and stout `Ø6.5 mm` royal cupola lantern (`min core Ø6.5 mm`, `0.0 mm²` overhangs).
  - **Politics Metropolis (`CK_Metropolis_Politics.stl`, `15.8 × 15.5 × 22.0 mm`):** 3-tier imperial crenellated citadel with 8 buttress piers, 8 mid-tier battlements, 8 face pilasters, 4 gabled senate pediments, and faceted imperial crown roof (`min core Ø6.5 mm`, `0.0 mm²` overhangs).
  - **Science Metropolis (`CK_Metropolis_Science.stl`, `15.1 × 14.9 × 20.4 mm`):** Celestial planetarium dome with 12 drum pilasters, `40°` beveled equatorial astrolabe ring, `3.8 mm` raised meridian telescope arch, zenith oculus medallion, and stout `Ø5.5 mm` engaged scholar turret (`min core Ø7.1 mm`, `0.0 mm²` overhangs).

### 5.3 Knights & Active Spear System (6/player: 2 Lv1, 2 Lv2, 2 Lv3)
- Replaces the legacy collar-ring concept with a one-handed drop-in war-spear system (`build_spear_knights.py`):
  - **Counterbalanced `Ø18.0 mm` Beveled Plinth (`18.0 × 18.0 mm` max envelope):** Fits cleanly inside `Ø20.4 mm` interior and coastal vertex pads (`+1.2 mm` margin all around) and prints brimless (`--brim 0`).
  - **Offset Knight Body (`-1.75 mm` left) + Blind `14.5°` Diagonal Through-Body Socket:** `12.8 mm` deep `2.8°` self-centering tapered bore (`TAPER_CLEAR = 0.06 mm`) enters an integrated right-shoulder cuff and passes diagonally straight through the armored torso into the plinth center (`>= 2.04 mm` walls everywhere, `0.0 mm²` steep overhangs `> 48.6°`). Achieves **`30.6°–32.2°` real-mass armed tipping stability** (`40.2°–49.1°` inactive), `+8.1 mm` adjacent-vertex duel gap, and zero wobble across Lv1 (`21.9 mm`), Lv2 (`25.8 mm`), and Lv3 (`29.4 mm`).
  - **Universal Silk Gold Active Spear (`CK_Knight_Active_Spear.stl` ×24, `14.1 × 41.5 × 4.0 mm`):** Prints flat on `Z = 0` for longitudinal shaft strength. Collarless continuous `2.8°` taper auto-seats cleanly; `10 mm` swallowtail pennant serves as a 2-finger pinch handle and clears all helmets even if inserted 180° backwards.
  - **12-Slot Spear Armory Stand (`CK_Spear_Armory_Stand.stl` ×2, Charcoal, `109.6 × 41.6 × 15.5 mm`):** Holds unused spears upright in matching tapered sockets (`16 mm` pitch) to prevent lost pieces.

### 5.4 Shared Special Figures (All Strictly `<= 45°` Support-Free)
- **Barbarian Longship (`CK_Barbarian_Ship.stl` ×1 — Black/Charcoal):** Flared Viking dragon-prow hull with fused stepped-ridge billowing sail & side shields (`Ø15.0 mm` base fits `Ø16.0 mm` Barbarian Track sockets; `24 mm` tall).
- **Merchant (`CK_Merchant.stl` ×1 — Purple):** Hooded merchant chess-pawn with flared cloak & coin-pouch collar (`Ø13.0 × 22.0 mm`, flat base).
- **Robber (`Piece_Robber.stl` ×1 — Dark Charcoal):** Cloaked bandit chess-pawn with tilted hood (`Ø14.0 × 25.0 mm`, flat base).

### 5.5 Personal City Improvement Tracker Boards (`CK_Improvement_Board.stl` ×4)
- Rigid **`184 × 94 × 8.0 mm`** tabletop player dashboard (fits 2 per plate on the Sidewinder X2 `300 × 300 mm` bed) replacing the worn cardboard flip-charts:
  - **3 Horizontal Upgrade Tracks (`18 mm` generous center-to-center peg pitch):**
    - **Trade (Yellow):** Levels `0–5` — Lv3 icon: **`2:1` (Trading House — 2:1 Commodities)**; Lv4 = Metropolis Claim; Lv5 = Metropolis Steal.
    - **Politics (Blue):** Levels `0–5` — Lv3 icon: **`LV3` (Fortress — Mighty Knights)**; Lv4 = Metropolis Claim; Lv5 = Metropolis Steal.
    - **Science (Green):** Levels `0–5` — Lv3 icon: **`AQU` (Aqueduct — Free Resource on Non-7)**; Lv4 = Metropolis Claim; Lv5 = Metropolis Steal.
  - **Red-Die Progress Card Triggers:** Raised **`≤2`, `≤3`, `≤4`, `≤5`, `≤6`** die-trigger thresholds beside Levels `1–5` so players never need the cardboard flip-chart!
  - Each track has **6 recessed octagonal peg wells (`Ø8.6 mm × 3.8 mm` deep)** with raised level numbers (`0–5`), die-trigger thresholds, and crown emblems on `4 & 5` at `+0.8 mm` top relief — designed for an optional **single-pause `M600` top-layer contrast swap** (e.g., Charcoal board → White/Cream lettering).
  - **3 Color-Coded Upgrade Pegs per Player (`CK_Tracker_Peg.stl` ×12 total — 4 Yellow, 4 Blue, 4 Green):** `Ø8.0 mm` chamfered stem (`0.30 mm` radial clearance) with easy-grip faceted knob (`12 mm` tall).
  - **Ergonomic Right-Side Reserve Silos:** 3 recessed **Active Collar Silos (`Ø17.2 mm`, `6.0 mm` deep** in the `8.0 mm` board so two stacked `5.0 mm` Gold Collars are captured by `1.0 mm` while remaining easy to grab = 6 collars total) beside **3 City Wall bays (`19.0 mm` octagonal pockets, `4.0 mm` deep)**.

---

## 6. Complete Print BOM & Verification Plan

| Component | Qty (4p) | Suggested Color | Layer Height | Est. Print Time |
| :--- | :---: | :--- | :---: | :---: |
| Sea Border A (2-Harbor) | 3 | Ocean Blue | 0.20 mm | ~4.5 hrs |
| Sea Border B (1-Harbor) | 3 | Ocean Blue | 0.20 mm | ~4.5 hrs |
| Barbarian Track (8-Space) | 1 | Ocean Blue | 0.20 mm | ~1.5 hrs |
| Terrain Hexes (19 total) | 19 | 6 Biome Colors | 0.16 mm | ~35–42 hrs |
| Number Tokens (18) + Harbors (9) | 27 | Cream + Black/Red | 0.16 mm | ~3.0 hrs |
| Defender of Catan VP Tokens | 6 | Gold / Bronze | 0.16 mm | ~0.7 hrs |
| Player Sets (15 Roads, 5 Settl., 4 Cities, 3 Walls, 6 Knights × 4p) | 132 | Red, Blue, Orange, White | 0.16 mm | ~16 hrs |
| Active Knight Spears (24) + Armory Stands (2) | 26 | Silk Gold & Charcoal | 0.16 / 0.20 mm | ~3.5 hrs |
| Metropolises (3) + Ship + Merchant + Robber | 6 | Yellow, Blue, Green, Black, Purple | 0.16 mm | ~2.5 hrs |
| City Improvement Boards (4) + Pegs (12) | 16 | Charcoal (+White swap) & Y/B/G | 0.20 mm | ~7.5 hrs |
| *Optional Seafarers Starter:* Straight Border (2), Ocean Hex (6), Gold River (2) | *10* | *Ocean Blue / Gold* | *0.20 / 0.16* | *~12 hrs* |
| *Optional Experiment:* Rolling-Magnet Test Base (`12×5×3 mm`) | *2* | *Any PLA* | *0.20 mm* | *~2.0 hrs* |
| **Total Core 4p C&K Set** | **237 pcs** | **Single-Extruder** | — | **~78–85 hrs (~2.2 kg PLA)** |

### Automated Quality & Review Gates
1. Every generated STL is verified in Blender/Python for: **0 non-manifold edges**, **0 inverted normals**, **exact bounding boxes**, **pairwise clearance checks**, and **Sidewinder X2 bed fit (`<= 270 mm`)**.
2. High-resolution Cycles studio renders (full board, close-up joints, biome showcase, stacking cutaways) are inspected by fresh raw-context **`catan-reviewer` subagents** at each phase until graded **>= 9.5/10**.
