# 3D Print Projects (`zeroasterisk/3dprint`)

Parametric Blender 5.3 models for single-extruder FDM printing on the **Artillery Sidewinder X2** (`300 × 300 × 400 mm`, `0.4 mm` nozzle, zero supports, zero glue).

- **Live 3D Viewer:** https://zeroasterisk.github.io/3dprint/
- **Agent Handoff & Knowledge Base:** [AGENTS.md](AGENTS.md) *(start here on Mac, NAS, or any new agent session)*
- **Active Print Queue:** [PRINT_QUEUE.md](PRINT_QUEUE.md)
- **Agent Plugin:** [plugins/3dprinter/](plugins/3dprinter/) (CuraEngine slicer wrapper, OctoPi CLI, STL plate tools, and hardware guardrails)

## Projects

| Project | Parts | Notes | Links |
| :--- | :---: | :--- | :--- |
| **Sculptural Ikebana Vessels (*Kaki*)** | 3 STLs + 4 `.blend` | Support-free Matte Black PLA *Nageire* & *Moribana* collection: Sculptural Void Arch (`66 × 82 mm` negative-space void + partial ribbing), Origami Pleated Trumpet (40 chevron accordion pleats), and Undulating Zen *Suiban* Bowl (sweeping curved rim + `Ø100 mm` flat *kenzan* well), with vaulted underside ballast chambers. | [3D Viewer](https://zeroasterisk.github.io/3dprint/ikebana/) · [Print Guide](ikebana/PRINT_GUIDE.md) |
| **Catan: Cities & Knights** | 49 STLs | Interlocking Sea Border (zero magnets), 6 biomes, 3-tier City/Wall/Metropolis stack, counterbalanced `Ø18 mm` Spear-Knights + Silk Gold Spears + Armory Stand, `M600` 2-color tokens and dashboards. | [3D Viewer](https://zeroasterisk.github.io/3dprint/catan/) · [Print Guide](catan/PRINT_GUIDE.md) · [Design Spec](catan/DESIGN_SPEC.md) |
| **Wandering Towers** | 15 STLs | Reinforced zero-support Towers & Ravenskeep, 4 interlocking Voronoi board tiles with Raven pockets, and 4 Wizard figurines. | [3D Viewer](https://zeroasterisk.github.io/3dprint/wanderingtowers/) |
| **Astronaut Lamp Knob** | 4 STLs | Support-free rotary knob for `6.0 mm` T18 split shafts (`9` ribs, `6.02 mm` calibrated bore) plus a 3-min S/M/L fit gauge. | [3D Viewer](https://zeroasterisk.github.io/3dprint/astronaut_lamp_knob/) · [Print Guide](astronaut_lamp_knob/PRINT_GUIDE.md) |
| **Food Fidgets & Playsets** | 10 Sets | Analyzed MakerWorld food prints with plate previews, tier rankings, and hardware BOM. | [Catalog](https://zeroasterisk.github.io/3dprint/food/) |

## Attribution & Modifications

We removed raw third-party originals and superseded internal versions from the repo to prevent printing outdated files.

| Original Work | Source | Why We Modified or Replaced It |
| :--- | :--- | :--- |
| **Wandering Towers Upgrade** (Towers & Ravenskeep) | [MakerWorld #1079687](https://makerworld.com/en/models/1079687-wandering-towers-upgrade#profileId-1071238) | Original walls measured `1.09–1.14 mm` and flat interior ceilings spanned `~44 mm`. `wanderingtowers/scripts/reinforce_towers.py` thickened walls to `>= 2.3 mm`, added `45°` vaulted ceilings (`~18 mm` bridge), and added `45°` corbels for support-free strength. |
| **Knob for Desk Lamp** (*NickAmes*) & **Ergonomic Lamp Knob** (*ryandoonan33*) | [Thingiverse #947](https://www.thingiverse.com/thing:947) · [Thingiverse #5629730](https://www.thingiverse.com/thing:5629730) | Replaced by `astronaut_lamp_knob/` for higher grip torque, playful form, and calibrated `6.02 mm` 9-rib engagement on a T18 knurled shaft. |
| **Catan Collar-Ring Knights** (internal v1/v2) | Internal | Replaced by counterbalanced `Ø18 mm` plinth Spear-Knights (`14.5°` diagonal through-body `2.8°` tapered socket across Lv1/2/3, `41.5 mm` universal Silk Gold spear, 12-slot Armory Stand) for one-handed status changes, `0.0 mm²` steep overhangs, brimless printing, and `30.6°–32.2°` real-mass tipping stability. |

## Project Layout

Each project folder contains:
- `stl/` — Watertight binary STLs grounded at `Z = 0`.
- `scripts/` — Reproducible Blender 5.3 Python generators.
- `renders/` — Cycles review images.
- `models.json` & `index.html` — Three.js browser viewer published on GitHub Pages.
