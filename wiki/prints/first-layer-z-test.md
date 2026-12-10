---
type: Staged Print
title: 40mm First-Layer Z-Test Square
description: Fast 2-minute 40x40x0.24mm single-layer calibration square to verify Sidewinder X2 Z-offset squish after any adjustment.
tags: [print, calibration, z-offset, easy]
status: stable
gcode_path: alan/ASX2_Test_FirstLayer_Square_40mm.gcode
viewer_url: https://zeroasterisk.github.io/3dprint/
difficulty: easy
ask_before_hard_print: false
est_hours: 0.04
nozzle_temp_c: 210
bed_temp_c: 65
spool_ref: /spools/bright-red-pla.md
generated: { by: antigravity/gemini, at: 2026-12-10T16:38:00Z }
verified:
  - { by: human:zeroasterisk, at: 2026-12-02T18:30:00Z }
---

# 40mm First-Layer Z-Test Square

* **Use when:** You just adjusted `Z+0.025` / `Z-0.025` via [Z-Offset vs. Clog Troubleshooting](/guides/z-offset-vs-clog.md) and want a 2-minute check before a long print.
* **What good looks like:** Smooth, solid opaque plastic lines bonded together — not translucent/scraped thin (nozzle too low) and no gaps between lines (nozzle too high).
* **Spool:** Works with any standard `210 °C` PLA spool.
