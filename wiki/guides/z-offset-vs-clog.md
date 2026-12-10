---
type: Troubleshooting Guide
title: Z-Offset vs. Clog Troubleshooting
description: How to tell a too-low Z-offset from a real nozzle clog on the Sidewinder X2, and when to escalate to Alan.
tags: [guide, troubleshooting, z-offset, clog, layer-0]
status: stable
generated: { by: antigravity/gemini, at: 2026-12-10T16:36:00Z }
verified:
  - { by: human:zeroasterisk, at: 2026-12-09T22:00:00Z }
---

# Z-Offset vs. Clog Decision Tree

1. **Never guess from a blocked camera angle:** Ask `OctoGuard` to present the bed forward when idle (`present_bed_for_inspection`) and inspect a live photo.
2. **Mid-air purge works fine + Layer 0 looks ghostly/translucent or scraped thin** ⇒ **Z-offset is too low (nozzle too close)**, NOT a clog!
3. **Sidewinder X2 Touchscreen Z-Offset Fix:**
   - Place a standard sheet of printer paper on the center of the bed.
   - Tap **`ReadyPrint > Tool > More`** → tap **`Z=0`**.
   - Tap **`Z+0.025`** (UP) or **`Z-0.025`** (DOWN) until you feel a light, scratchy drag on the paper. *(Note: the button is silent and shows no number change — count taps carefully!)*
   - Tap **`EEPROM SAVE`** (`M500`) so the setting sticks.
   - Run the 2-minute [40mm First-Layer Z-Test Square](/prints/first-layer-z-test.md) before starting a multi-hour print.

## When to Stop & Escalate to Alan
Call `escalate_to_alan` (with a live webcam photo) instead of guessing if:
- The extruder still clicks or won't push filament in mid-air at `215–220 °C`.
- Two prints in a row fail Layer 0 even after wiping the glass with IPA and checking Z-offset.
- Temperatures swing erratically, heaters refuse to turn off, or anything makes a grinding noise.
