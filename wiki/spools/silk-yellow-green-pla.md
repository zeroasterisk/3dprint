---
type: Filament Spool
title: Silk Two-Tone Yellow/Green PLA
description: Dual-color Silk PLA (200-230C) requiring --silk Armor Mode (225C, 35% fan locked) to prevent Z-delamination.
tags: [spool, pla, silk, yellow-green]
status: stable
inventory_status: available
hsv_code: silk_yellow_green
temp_range_c: "200-230"
calibrated_temp_c: 225
bed_temp_c: "65->60"
is_silk: true
generated: { by: antigravity/gemini, at: 2026-12-10T16:37:00Z }
verified:
  - { by: human:zeroasterisk, at: 2026-12-07T20:00:00Z }
---

# Silk Two-Tone Yellow/Green PLA

* **CRITICAL SILK RULE:** Dual-color silk PLA delaminates if printed with standard `90–100%` PLA G-codes! Only print G-codes explicitly sliced with **`--silk --temp 225`** (`35%` fan locked, `103%` flow, `6` walls, `60%` gyroid, slow `20/25 mm/s`).
* **Glass Cooling:** Always wait until the bed is **`≤ 30 °C`** so silk parts release without prying shear torque.
