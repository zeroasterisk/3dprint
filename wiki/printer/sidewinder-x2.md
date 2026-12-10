---
type: Printer Profile
title: Artillery Sidewinder SW-X2
description: Calibrated hardware profile, glass cooling rule, and physical guardrails for Alan's Artillery Sidewinder SW-X2.
tags: [printer, sidewinder-x2, hardware]
status: stable
generated: { by: antigravity/gemini, at: 2026-12-10T16:36:00Z }
verified:
  - { by: human:zeroasterisk, at: 2026-12-09T22:00:00Z }
sources:
  - id: repo-agents
    resource: https://github.com/zeroasterisk/3dprint/blob/main/AGENTS.md
    title: zeroasterisk/3dprint AGENTS.md
---

# Hardware Profile

| Spec | Calibrated Value |
|---|---|
| Machine | Artillery Sidewinder SW-X2 *(never slice or print Sidewinder X1 `ASX1` files)* |
| Build Volume | `300 × 300 × 400 mm` |
| Extruder | `0.4 mm` Volcano direct-drive Titan (`0.8 mm` retract @ `25 mm/s`, `0` Z-hop) |
| Bed | Tempered glass with slight center crown; every safe G-code runs `G28` + `G29` + `M420 S1` ABL |
| Layer 0 Armor | `0.24 mm` height, `100%` flow, `15 mm/s`, `65 °C` bed (`60 °C` body) |
| OctoPi Host | Raspberry Pi 4 (`OctoPrint 2.0.3`) running `OctoGuard` (`mode=safe_staged`) |

## Non-Negotiable Safety Rules
1. **Tempered Glass Cooling (`≤ 30 °C`):** Never pry parts off warm glass. Wait for `OctoGuard`'s `≤ 30 °C` ping — cool PLA pops off cleanly and keeps the bed level.
2. **IPA Wipe:** Wipe the cool glass with isopropyl alcohol (IPA) every 5–6 prints or before any tricky/small-footprint plate.
3. **Clear-Bed Gate:** Always confirm an empty glass bed via `OctoGuard`'s live webcam check before tapping **Confirm & Start Print**.
4. **Spool Temp Check:** Whenever changing spools, follow [Changing Filament & Checking Spool Labels](/guides/filament-swap.md).
5. **When to Escalate to Alan:** Pause immediately and ping Alan if heaters misbehave, the extruder clicks/jams after a reload check, Layer 0 fails twice after wiping the bed, or anything sounds mechanical/unsafe. See [Z-Offset vs. Clog Troubleshooting](/guides/z-offset-vs-clog.md).
