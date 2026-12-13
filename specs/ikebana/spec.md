# Spec: Sculptural 3D-Printed Ikebana Vessels (Matte Black PLA)

## Goal
Build all three sculptural Ikebana vessel (*kaki*) archetypes as reproducible Blender 5.3 procedural scripts, native `.blend` files, watertight binary `.stl` files, Cycles studio & cutaway renders, and an interactive Three.js webpage (`ikebana/index.html`) linked from the root `zeroasterisk/3dprint` site, refined via `/council` review to `>= 9/10` across all three delegates.

## Vessels
1. **Concept A — Void Monolith (`Ikebana_A_Void_Monolith.stl`)**: Tall *Nageire* (~230 mm × ~115–125 mm), asymmetric river-stone silhouette, gently angled top rim with rounded bevel, hidden `Ø52 mm × >= 110 mm` glass liner socket, support-free teardrop/pointed-stone-arch pass-through void in the lower-middle third, and integrated underside vaulted ballast chamber.
2. **Concept B — Twisted Basalt Spire (`Ikebana_B_Twisted_Basalt_Spire.stl`)**: Tall *Nageire* (~250 mm × ~115–120 mm), softly curved amphora/gourd silhouette, 72 crisp helical flutes (`1.2–2.0 mm` depth, smooth filleted valleys), gentle twist & living lean, smooth Layer-0 circle, hidden `Ø52 mm × >= 120 mm` glass liner socket, and integrated underside vaulted ballast chamber.
3. **Concept C — Topographic Canyon Basin (`Ikebana_C_Topographic_Canyon_Basin.stl`)**: Low asymmetric *Moribana* (~210 × 140 × 76 mm), stepped geological slate strata with zero exterior overhangs, offset direct-hold water basin with `>= Ø85–95 mm` dead-flat internal floor, `>= 35–45 mm` water depth, `>= 3 mm` internal floor-to-wall fillet for epoxy coating, `>= 4.0 mm` walls/floor, and counterbalance underside vaulted ballast pocket beneath the high cliff.

## Acceptance Criteria
- All 3 STLs are watertight manifold solids (`non_manifold == 0`), grounded flush at `Z = 0.000 mm`, and fit the Sidewinder X2 (`<= 300 × 300 × 400 mm`). Verify: `plugins/3dprinter/skills/3dprinter/scripts/plate_tools.py inspect ikebana/stl/*.stl --watertight`
- All 3 STLs pass the automated Blender engineering audit: zero steep overhangs (`> 45°` from vertical excluding `Z = 0` base and `<= 18 mm` crown/vault bridges), minimum wall thickness `>= 4.0 mm`, verified liner socket / *kenzan* flat-floor geometry, and ballasted tipping stability `>= 25°`. Verify: `blender --background --python ikebana/scripts/audit_ikebana.py`
- Native Blender 5.3 `.blend` files exist for all 3 vessels plus the combined studio scene (`ikebana/blender/*.blend`). Verify: `ls -la ikebana/blender/*.blend`
- Cycles studio hero and cutaway renders exist in `ikebana/renders/` and visually confirm Matte Black sculptural form, pass-through void, helical flutes, stepped strata, liner sockets, *kenzan* basin, and ballast chambers. Verify: `ls -la ikebana/renders/*.png`
- Interactive Three.js webpage (`ikebana/index.html` + `ikebana/models.json`) loads all 3 STLs with Matte Black / Matte Stone material toggle, interactive Z/Y cross-section clipping slider, audit badges, STL + `.blend` downloads, and is linked from root `index.html` and `README.md`. Verify: `python3 -m json.tool ikebana/models.json > /dev/null && grep -q "ikebana/index.html" index.html`
- `/council` review converges with all 3 independent cold-start delegates scoring `>= 9/10` (`satisfied: true`). Verify: Council scorecard in final response.
