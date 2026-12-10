---
type: Operator Guide
title: Handling Difficult & Tricky Prints
description: Policy for warning human operators before starting hard prints (fabric/mesh beds, exterior tree supports, tall thin parts) and offering easier alternatives.
tags: [guide, difficulty, mesh, fried-egg, safety]
status: stable
generated: { by: antigravity/gemini, at: 2026-12-10T16:36:00Z }
verified:
  - { by: human:zeroasterisk, at: 2026-12-10T16:34:00Z }
---

# Difficult Print Policy (`difficulty: hard`)

Some staged prints — especially **multi-part food toys** like [Fidget Fabric Fried Egg](/prints/fried-egg-fabric-mesh.md) (which prints directly onto a fabric/mesh pause layer) or **tall hollow prints with exterior tree supports** — are much more failure-prone than standard flat Catan/Wandering Towers plates.

## Mandatory Pre-Start Check for `OctoGuard`
Whenever a staged print's OKF card has `difficulty: hard` (or `ask_before_hard_print: true`):
1. **Warn BEFORE staging the Start button:** Clearly explain *why* it is tricky (e.g., *"Requires pausing to lay mesh/tulle flat on the bed with magnets/clips — easy to shift or knock!"* or *"Tall narrow print needing a freshly IPA-wiped bed and careful exterior support removal"*).
2. **Link the preview & instructions:** Share the card's `viewer_url` and summarize the special steps so the operator knows what they're signing up for.
3. **Explicitly ask if they're ready — and offer easier alternatives:**
   - *"Are you up for this trickier print right now, or would you rather pick one of the easy one-click prints instead?"*
   - List 2–3 `difficulty: easy` staged prints that match the currently loaded spool.
4. Only proceed to `stage_print_confirmation` after the operator confirms they want to do the hard print and has any needed materials ready (like mesh/tulle or fresh IPA wipe).
