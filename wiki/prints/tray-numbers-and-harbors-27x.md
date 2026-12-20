---
type: Staged Print
title: Tray — All 27x Catan Numbers (18x) & Harbors (9x) [2-Color White → Black]
description: Combined single-tray print of all 18 Catan Number Tokens (with 1-5 probability pips) and all 9 Harbor Emblems, unified to 3.40mm base / 4.00mm total height with an automatic OctoPrint @pause swap at Layer 21 (Z=3.60mm) for White -> Black relief.
tags: [print, catan, tray, numbers, harbors, ports, white, black, m600, pause, medium]
status: stable
gcode_path: alan/ASX2_Tray_Numbers_And_Harbors_27x_WhiteToBlack.gcode
viewer_url: https://zeroasterisk.github.io/3dprint/catan/?model=Tray_Numbers_And_Harbors_27x.stl
difficulty: medium
ask_before_hard_print: false
est_hours: 5.0
est_grams: 40.5
nozzle_temp_c: 210
bed_temp_c: 65
recommended_spool: White / Cream PLA base -> swap to Black PLA at @pause (Layer 21 / Z=3.60mm, ~4h 41m in)
generated: { by: antigravity/gemini, at: 2026-12-20T02:06:00Z }
---

# Tray — All 27x Catan Numbers & Harbors (White → Black 2-Color Swap)

* **OctoPi G-code:** `alan/ASX2_Tray_Numbers_And_Harbors_27x_WhiteToBlack.gcode` (`4h 58m`, `~40.5 g`, `0.16 mm`, `--preset interlock --brim 0`, `210 °C` nozzle, `65 → 60 °C` bed)
* **Contents (27 pcs):**
  * `18×` Number Tokens (`2, 3×2, 4×2, 5×2, 6×2, 8×2, 9×2, 10×2, 11×2, 12`, with probability pips)
  * `9×` Port / Harbor Emblems (`4×` 3:1 + Brick, Ore, Wheat, Wood, Wool)
* **3D Viewer:** https://zeroasterisk.github.io/3dprint/catan/?model=Tray_Numbers_And_Harbors_27x.stl
* **Mid-Print Swap (`@pause` at Layer 21 / `Z = 3.60 mm`, ~`4h 41m` in):**
  1. Start with **White PLA** loaded.
  2. At Layer 21, the printer automatically lifts `+15 mm`, parks at front-left `(X10, Y10)`, and triggers OctoPrint `@pause` (keeping heaters warm).
  3. Unload White, load **Black PLA**, purge until solid black, snip ooze, and hit **Resume** for the final ~17 minutes of raised black numbers, pips, borders, and port icons!
  4. Wait for glass **`≤ 30 °C`** before lifting all 27 tokens off.
