# Floating Astronaut Lamp Knob — Print & Fit Guide

Parametric Blender 5.3 rotary lamp switch knob engineered for **6.0 mm (1/4" nominal) T18 knurled split-shaft** rotary lamp switches and dimmers — designed for **single-extruder FDM** (Artillery Sidewinder X2, `0.4 mm` nozzle, **zero supports**, **zero glue**).

## Files

- `stl/shaft_fit_test_gauge.stl` — **Print this first (~3–4 min, ~1.1 g PLA)!** An ultra-compact `27.0 × 11.4 × 5.7 mm` 3-hole through-bore strip labeled `S` (snug), `M` (standard), and `L` (loose) so you can test the exact press-fit on your lamp shaft without wasting filament.
- `stl/astronaut_knob_standard.stl` — **Recommended (`M`)**: T18 splined bore (`6.20 mm` valley / `5.65 mm` tooth tip) with `0.55 mm × 45°` elephant's-foot lead-in chamfer and self-supporting conical bore ceiling.
- `stl/astronaut_knob_snug.stl` — **Snug (`S`)**: `6.05 mm` valley / `5.50 mm` tip (if your printer runs slightly loose or the shaft is worn).
- `stl/astronaut_knob_loose.stl` — **Loose (`L`)**: `6.35 mm` valley / `5.80 mm` tip (if your printer tends to shrink small holes).
- `blender/astronaut_knob.blend` — Master Blender 5.3 scene.
- `scripts/build_astronaut_knob.py` — Parametric generator (tweak `BORE_VARIANTS` or `SOCKET_DEPTH` and re-run).

## Dimensions & Ergonomics

- **Envelope:** `37.8 × 49.0 × 18.8 mm` (**1.93" tall** — under 2"!)
- **Torque leverage:** ~38–49 mm grip span (~7× easier to turn than the bare 6 mm shaft)
- **Center of rotation:** Centered in the PLSS backpack/torso `(0, 0)` so the astronaut tumbles smoothly in zero-G as you turn the lamp on/off.
- **Socket bore:** `9.5 mm` straight T18 splined engagement + `2.4 mm` 45° conical roof, with `≥ 5.2 mm` radial wall thickness and `4.0 mm` solid roof above the bore so it won't crack under click-switch torque.

## Recommended Slicer Settings (Sidewinder X2 / 0.4 mm Nozzle)

| Setting | Recommended Value | Why |
|---|---|---|
| **Orientation** | Flat on back (`Z = 0`, as exported) | Vertical bore gives cleanest spline accuracy; zero supports needed |
| **Supports** | **OFF (None)** | Every underside flank is ≤ 42° from vertical; bore roof is a 45° cone |
| **Layer Height** | `0.16 mm` (or `0.20 mm` for faster print) | `0.16 mm` makes the curved bubble helmet & visor super smooth |
| **Perimeters / Walls** | `4 walls` (`1.6 mm`) | Extra strength around the knurled shaft socket |
| **Infill** | `20%` Gyroid | Lightweight yet solid for twisting torque |
| **Brim / Skirt** | Skirt only (no brim needed) | Large flat PLSS + limb footprint gives strong bed adhesion |
| **Material** | PLA or PETG (White / Matte White / Silk Silver looks great!) | White pops sharply against a black lamp pole |

## Optional Finishing Touches

- **Gold or Black Visor Pop:** A quick dab of metallic gold Sharpie or black paint-pen inside the recessed visor dome (the raised visor bezel acts as a clean paint border!) makes the astronaut look like an Apollo/ISS spacewalker.
- **Glow-in-the-Dark PLA:** Prints awesome in glow-in-the-dark PLA so you can spot the lamp switch instantly in a dark room!
