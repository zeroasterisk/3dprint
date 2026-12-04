# CAD Design & Publishing Reference (Sidewinder X2 + Blender 5.3)

Use this reference when authoring or auditing meshes in Blender 5.3 and publishing to `zeroasterisk/3dprint`.

## Support-Free CAD Rules (`support_enable = false`)

1. **Overhangs:** Keep all slopes `<= 45°` from vertical (`>= 45°` above horizontal).
2. **Hollow Ceilings:** For spans `> 20 mm` over a cavity, model a `45°` vaulted dome or stepped corbel to cut the center bridge to `<= 18 mm`.
3. **Flared Rims:** Put a `45°` corbel under overhanging rims.
4. **Wall Thickness:** Keep structural walls `>= 2.0–2.4 mm` (`3–4` perimeters at `0.4 mm` nozzle). Audit third-party `.3mf`/`.stl` meshes by Z-slice and thicken walls `< 1.4 mm`.
5. **Elephant-Foot Chamfer:** Add a `0.40–0.50 mm` `45°` bottom chamfer on base perimeters and mating sockets.

## Proven Calibrated Joints (Direct-Drive Matte PLA, `flow = 100%`, `xy_offset = -0.10 mm`)

| Joint Type | Calibrated Spec | Notes |
| :--- | :--- | :--- |
| **Chunky Dovetails** | Female `+0.14 mm`, Male `-0.68 mm` | Validate with a 3 mm curved/notched ladder before full plates. |
| **Zero-Wobble Drop-In Taper** | `~2.8°` continuous collarless taper, `12–13 mm` depth, `TAPER_CLEAR = 0.06 mm` | Auto-seats to zero slop across FDM variance. **Never add a hard rim collar before the taper engages.** Leave `>= 1.1 mm` blind pocket depth below nominal tip. |
| **Drop-In Emblem Pockets** | `+0.22–0.24 mm` Minkowski XY dilation | Recess `0.15 mm` sub-flush if parts slide over them. |
| **T18 Knurled Shafts (`6.0 mm`)** | `9` ribs (every 2nd groove), `6.02 mm` valley / `5.40 mm` tip | Pair with a 3-min S/M/L (`5.95 / 6.02 / 6.10 mm`) fit gauge. |

## Balance & Human Mechanics (Tabletop Pieces)

- **Counterbalanced Pedestals:** When a tall figure holds a cantilevered accessory (e.g., Spear-Knight), widen the base to a `Ø18 mm` beveled circular plinth (`<=` board vertex pad) and offset the figure body `-2 mm` opposite the accessory. This keeps combined CoG centered (`>= 30°` tip stability) and allows brimless printing (`--brim 0`).
- **Real-Mass Verification:** Check actual extruded PLA mass from sliced G-code (`2.982 mg/mm` of `1.75 mm` filament), not uniform CAD volume alone. Thin parts print ~100% solid walls while wide bases use 25% infill.

## Blender 5.3 Verification Checklist

- Confirm `non_manifold == 0` edges (use `MANIFOLD` boolean solver; avoid coplanar faces on boolean unions to prevent degenerate knife edges).
- Confirm bottom flush at `Z = 0.000 mm`.
- Run an automated BVH audit on exported STLs (`360°` board spin, backwards-insertion check, adjacent-piece spacing) and visually inspect Cycles renders before publishing.

## CuraEngine CLI Guardrails (Handled by `scripts/slice_x2.py`)

- Raw `CuraEngine` CLI does not evaluate Cura UI Python expressions:
  - Always set `-s cool_min_temperature=<T>` along with all 5 print temperature parameters, or Cura cools the nozzle to `0 °C` on small upper layers.
  - `slice_x2.py` patches placeholder `;TIME:6666` / `;Filament used: 0m` headers with real stdout values and runs an automatic `M104` safety audit.

## Publishing & Cleanup Convention (`zeroasterisk/3dprint`)

- Each project folder contains `stl/`, `scripts/`, `renders/`, `models.json`, and a Three.js `index.html` linked from root `index.html` and `README.md`.
- Remove superseded STLs, ephemeral test plates, and raw third-party originals once replaced.
- Document attribution and modification rationale for any modified third-party models in `README.md` and the project's guide/viewer.
