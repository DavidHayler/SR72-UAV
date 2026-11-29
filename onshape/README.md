# SR-72 UAV: Onshape FeatureScript

`SR72_airframe.fs` adds one custom feature, **SR-72 UAV airframe**. It builds the
airframe described in [`../SR72-UAV.md`](../SR72-UAV.md) as parametric Onshape
parts, split into the same print modules.

## Install

1. In an Onshape document, click **+ → Create Feature Studio**.
2. Replace its contents with `SR72_airframe.fs`.
   - If Onshape reports an error on the first two lines (the version header), keep
     the `FeatureScript …;` and `import(…)` lines Onshape generated for the new
     studio and paste the rest of the file below them.
3. Click **Commit**, open a Part Studio in the same document, and choose
   **SR-72 UAV airframe** from the custom-features menu on the toolbar.
   To use it in other documents, add the Feature Studio's document from the same menu.

## What it builds

Coordinates are in mm: x points aft from the lens face, y points to the right
wing and z points up.

| Part | How it is made |
|---|---|
| Centre body + outer wing | One loft across the full span. Root section (MH78-like, 11.5 %) blends to the outer section (S5010-like, 9.8 %) between y 60 and 120, with 3° linear washout outboard of the joint |
| Motor pods | Circular lofts (Ø35) that rise out of the wing from x 400 and are unioned into the skin; firewall at x 600 |
| Truncated nose | Flat lens face at x = 0 with an optional Ø14 lens bore |
| Sharklets | Root: the tip airfoil carried round a 24 mm bend to an 80° cant. Blade: LE sweep 55°→75°, TE sweep 42°, chord rounding off elliptically to the rear-top point |
| Hatch front / rear | Top skin above z 14 between x 72 and 360, split at x 272 |
| Elevons ×2 | Cut on a swept hinge line (x 525 → 552) with a 0.5 mm gap |
| Module splits | C1 \| C2 \| C3 \| C4 at x 70 / 272 / 452, outer panels at y ±120, outer front/rear at x 425 |
| Carbon tubes | 6 mm × 250 main spars, 3 mm × 261 rear spars ending in a socket in the sharklet root, 3 mm × 80 sharklet tubes across the root/blade joint. Channels are cut with +0.1 mm clearance |
| Motor plates ×2 | Ø39 × 4 discs on the firewalls |
| Optional | Reference motors, prop discs, battery (centred at x 146), VTX, ESCs and FC stack; CG (261) and NP (295) marker pins; explode distance |

Parts are named after the modules in the doc (`C2 battery bay`, `R1 outer front`,
`Sharklet blade L` and so on) and coloured by group. Reference bodies start with
`REF` and markers with `MARK`, so you can hide or exclude them from exports. The
feature dialog reports planform area, MAC and the span over the sharklets.

## Limits

- **The airfoils are approximations.** The sections use NACA-style thickness with a
  cubic reflexed camber line. Their thickness, camber and reflex are parameters,
  but they are not the published MH78 / S5010 coordinates. For exact sections,
  replace `sectionPoints()` with the real coordinate tables.
- **The planform is reconstructed.** The doc gives only overall sizes, part
  sizes and split stations. The leading-edge curve is fitted to those, so the
  computed planform area (about 17 dm², measured from the virtual nose apex) is
  higher than the 14.9 dm² quoted in the doc. To match it, adjust the
  forebody-shape exponent or the root trailing edge.
- **The parts are solid outer-mould-line bodies.** They do not include the
  0.45 mm skins, geodesic lattice ribs, glue flanges, servo pockets, decks,
  magnet pockets, the 45° pod firewall block or the 38 mm pod fillet. Use one
  perimeter with no infill in the slicer, or shell them in Onshape.
- **The script has not been run in Onshape.** It was written against the standard
  library and its geometry was checked numerically (spars stay inside the skins,
  the blade chords stay valid). If a step fails, the failing operation is shown in
  the feature dialog. The most likely cause is an out-of-range parameter.
