# Sculptural Ikebana Vessels (*Kaki*) — Print & Finishing Guide

All three vessels are engineered as **100% support-free, brimless** prints for the **Artillery Sidewinder X2** (`300 × 300 × 400 mm`, `0.4 mm` or `0.6 mm` nozzle) in **Matte Black PLA** (followed optionally by Matte Stone/Marble PLA).

---

## 1. Verified Geometry & Stability Summary

| Vessel | Dimensions (mm) | Overhangs `> 46°` | Water Strategy | Ballast Cavity | Ballasted Mass & Tip Stability |
| :--- | :--- | :---: | :--- | :---: | :--- |
| **A — Void Monolith** | `122.4 × 98.3 × 237.2` | `0.0 mm²` | `Ø52.0 × 114.8 mm` glass tube liner | `95.2 cm³` | `2.15–2.61 lbs` · `36.4°` tip angle |
| **B — Twisted Basalt Spire** | `119.1 × 113.2 × 253.8` | `0.0 mm²` | `Ø52.0 × 120.2 mm` glass tube liner | `113.6 cm³` | `2.49–3.04 lbs` · `37.7°` tip angle |
| **C — Topographic Canyon Basin** | `209.4 × 148.3 × 76.0` | `0.0 mm²` | Direct-hold `Ø94 mm` flat *kenzan* well (`45 mm` deep, `8 mm` floor) | `96.5 cm³` | `1.78–2.25 lbs` · `71.8°` tip angle |

---

## 2. Recommended Sidewinder X2 Slicer Settings (Matte Black PLA)

- **Nozzle / Layer Height:**
  - `0.4 mm` nozzle: **`0.20 mm`** layers (Concept A & C) or **`0.24–0.28 mm`** bold sculptural layers on Concept B to highlight the helical flute interference pattern.
  - `0.6 mm` nozzle (optional): **`0.28–0.32 mm`** layers — cuts print time nearly in half and makes the stepped strata & helical flutes read like carved basalt.
- **Walls & Infill:** **`4–5` walls** (`≥ 1.6–2.4 mm` shell), **`5` top / `5` bottom layers**, **`15–20%` gyroid infill** (ballast carries the weight, so heavy infill is unnecessary).
- **Supports & Brim:** **`support_enable = false`**, **`--brim 0`** (all three footprints are `Ø92–209 mm` with a `0.5 mm` 45° elephant-foot chamfer).
- **Z-Seam Placement:**
  - **Concept B (Twisted Basalt Spire):** Set Z-seam to **`Sharpest Corner`** (`Inner`) so the seam disappears completely inside a helical flute valley.
  - **Concept A & C:** Align Z-seam along the **back (`+Y`)** curve.
- **Optional Fuzzy Skin (Concept A only):** For the "90% Natural Stone / 10% Digital Craft" finish, apply subtle exterior Fuzzy Skin (`0.15 mm` thickness, `0.4 mm` point distance) on the outer shell while leaving the pass-through stone-arch void smooth with a modifier block. Leave Concept B & C raw (no fuzzy skin) so the helical flutes and 3.8 mm geological strata stay razor-sharp.

---

## 3. Ballast & Waterproofing Finishing

1. **Ballast Filling (All 3 Vessels):**
   - Flip the finished print upside down to expose the vaulted underside ballast pocket.
   - Pack with **steel BBs / steel shot** (`~5.0 g/cm³` with binder → `1.8–3.1 lbs` total) or **lead shot** (`~7.2 g/cm³` → `2.2–4.0 lbs` total).
   - Pour thin **2-part epoxy resin** (or slow-cure PVA glue) over the shot until flush with the bottom rim, and let cure flat so the base feels like cast iron (*tetsubin*).
2. **Concept A & B Waterproofing (Hidden Glass Liner):**
   - Drop a standard **`Ø50 mm` (`~2"`) × `110–120 mm`** borosilicate glass cylinder or test tube straight into the `Ø52.0 mm` vertical socket. Removable for effortless water changes!
3. **Concept C Waterproofing (Direct-Hold *Moribana* Basin):**
   - Brush or swirl a thin coat of **2-part clear or matte-black/espresso tinted epoxy resin** across the `Ø94 mm` flat floor and smooth `4 mm` internal fillet so the basin is 100% watertight and visually recedes into shadow behind the brass *kenzan*.
