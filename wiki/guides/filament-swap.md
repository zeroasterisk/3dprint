---
type: Operator Guide
title: Changing Filament & Checking Spool Labels
description: Step-by-step Sidewinder X2 filament swap checklist, reading the printed temperature range, and safe nozzle purge.
tags: [guide, filament, spool, touchscreen]
status: stable
generated: { by: antigravity/gemini, at: 2026-12-10T16:36:00Z }
verified:
  - { by: human:zeroasterisk, at: 2026-12-09T22:00:00Z }
---

# How to Change Filament on the Sidewinder SW-X2

1. **Confirm the printer is idle** (no active print) and the bed is clear.
2. **Heat the nozzle:**
   - On the touchscreen: **`ReadyPrint > Tool > Change`** (or **`Tools > Heat`**).
   - Set **`210 °C`** for normal/matte PLA, or **`225 °C`** for Silk / Dual-Color PLA.
3. **Unload the old spool:**
   - Once hot, tap **`Unload`** — or gently press down the blue tension lever on top of the Titan direct-drive extruder and pull the old filament straight up.
   - Secure the loose end of the old spool through its side hole so it never tangles.
4. **Read the new spool's label BEFORE loading:**
   - Check the **printed nozzle temperature range** on the side of the new spool (e.g., `190–220 °C` or `200–230 °C`) and check whether it says **Silk / Dual-Color**.
   - Tell `OctoGuard` in `#3dprint` the color and temperature range so it confirms the staged G-code matches (see [Spool Inventory](/spools/index.md)).
5. **Load & purge clean:**
   - Clip the new filament tip at a clean `45°` angle.
   - Feed it straight into the top-left guide of the blue extruder carriage until the gear grips.
   - Purge `~50 mm` (via touchscreen **`Extrude`** or ask `OctoGuard` to run a safe purge) until the new color flows out cleanly with no old color streaks.
   - Wipe away the purged strand cleanly before starting a print.
