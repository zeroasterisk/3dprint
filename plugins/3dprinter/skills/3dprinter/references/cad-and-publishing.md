# CAD Design & Publishing Reference (Sidewinder X2 + Blender 5.3)

Load this reference when authoring or repairing meshes in Blender 5.3 or publishing projects to `zeroasterisk/3dprint`.

## Support-Free CAD Rules (`support_enable = false`)

1. **Overhangs:** Keep all overhangs `<= 45°` from vertical (`>= 45°` upward slope from horizontal).
2. **Hollow Ceilings / Internal Roofs:** For flat spans `> 20 mm` over a hollow cavity (e.g., board-game towers), model an internal vaulted dome or stepped `45°` corbel ceiling to shrink the center bridge span to `<= 15–18 mm`.
3. **Flared Rims / Battlements:** Add a `45°` chamfered corbel under overhangs instead of steep `60–90°` ledges.
4. **Wall Thickness:** Minimum structural wall `>= 2.0–2.4 mm` (`3–4` perimeters at `0.4 mm` nozzle). Audit third-party `.3mf`/`.stl` files by Z-slice; thicken walls `< 1.4 mm` before printing.
5. **Elephant-Foot Chamfer:** Add `0.40–0.50 mm` at `45°` on base perimeters (for both male AND female sockets when modeling interlocking joints).

## Calibrated Tolerances (Direct-Drive PLA)

* **Sliding / interlocking puzzle joints:** `0.20–0.22 mm` nominal XY clearance; for chunky dovetails in Matte PLA at `100%` flow / `-0.10 mm` XY offset, empirically validate with a 3 mm curved/notched ladder (e.g., Catan Sea Border dovetails settled at `+0.14 mm` female / `-0.68 mm` male).
* **Drop-in emblem / insert pockets:** `+0.22–0.24 mm` Minkowski XY dilation, recessed `0.15 mm` sub-flush if parts slide over them.
* **Press-fit shaft splines:** Generate S / M / L variants (`+0.10`, `+0.20`, `+0.30 mm`) + a 3-minute fit gauge.

## Blender 5.3 Verification Checklist

* `non_manifold == 0` edges (use `MANIFOLD` boolean solver + `COLLECTION` operand for multi-piece unions/cuts).
* Bottom flush at `Z = 0.000 mm`.
* Physically test-fit mating assemblies in Blender and render a Cycles cutaway before exporting binary STLs.

## CuraEngine CLI Gotchas (Enforced by `scripts/slice_x2.py`)

* Raw `CuraEngine` CLI does not evaluate Cura UI Python expressions:
  * Without `-s cool_min_temperature=<T>`, it defaults to `0 °C` and cools the nozzle down on small upper layers!
  * Always set `default_material_print_temperature`, `material_print_temperature`, `material_print_temperature_layer_0`, `material_initial_print_temperature`, `material_final_print_temperature`, and `cool_min_temperature` to the target print temp.
  * Raw `CuraEngine` writes placeholder `;TIME:6666` and `;Filament used: 0m` into the output file header while printing real stats to stdout — `slice_x2.py` patches the file header automatically.

## Publishing Convention (`zeroasterisk/3dprint`)

Every project under `<repo>/<project>/` follows:
* `stl/` — Watertight binary STLs (bottom at `Z = 0`, pre-oriented for print bed).
* `scripts/` — Reproducible Blender 5.3 Python generators.
* `renders/` — Cycles review renders & hero thumbnail.
* `models.json` & `index.html` — Three.js interactive STL viewer linked from root `index.html` and `README.md` for GitHub Pages (`https://zeroasterisk.github.io/3dprint/`).
