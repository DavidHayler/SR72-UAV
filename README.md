# SR-72-inspired lifting-body FPV UAV: printable airframe

Length 589–595 mm from the flat nose face to the sharklet tips (607 mm from the design nose point) · wing span 450 mm (517 mm over the sharklets) · body height 70 mm (90 mm to the sharklet tips) · wing area 14.8 dm² · twin 5" pushers.

> **Printing on a Bambu Lab X1 / X1C / P1S? Use [`abs_asa_bambu/stl/`](abs_asa_bambu/stl/)** (17 STLs, one per part, ABS/ASA hybrid, no supports) or the two ready plates in [`print_jobs/abs_asa_bambu/`](print_jobs/abs_asa_bambu/), and follow [BUILD_GUIDE section 7](BUILD_GUIDE.md). This set's nose takes the **Walksnail Ascent Lite** camera and VTX (for Walksnail Ascent goggles). Ignore the other folders: they are older sets for a Prusa MK3.

Older Prusa MK3 sets (250 × 210 × 210 mm bed), built around the Walksnail Avatar HD Pro kit: 21 parts in LW-PLA or ABS/ASA hybrid, none longer than 7.4 h to print (`stl/`, `abs_asa/`), and a 2-hour-per-job ABS/ASA set (`abs_asa_2h/`). No part in any set needs support material.

![iso](docs/render_iso.png)

**Start here:** [`BUILD_GUIDE.md`](BUILD_GUIDE.md) covers print and assembly order, servos, camera, battery bay, elevons, FC and firmware. [`PARTS_LIST.md`](PARTS_LIST.md) lists everything to buy and where.

## Files

| Path | What |
|---|---|
| `stl/` | **Print-ready STLs for LW-PLA**, already oriented: bed face at z = 0, footprint rotated to fit the MK3 bed |
| `abs_asa/stl/` | **Print-ready STLs for ABS/ASA hybrid** (see the ABS/ASA section), with their own reports |
| `PARTS_LIST.md`, `PARTS_LIST_AUD.md` | Parts list with suppliers; AUD prices and Australian stores in the second |
| `abs_asa_bambu/stl/` | **ABS/ASA Bambu Lab set** (nose built for the Walksnail Ascent Lite camera + VTX, BUILD_GUIDE section 1) (X1/P1S, 256 mm plate, 250 mm print height): 17 parts, the biggest pieces that fit, no supports, glue flanges on both faces of every joint, 2 plates in `print_jobs/abs_asa_bambu/` (BUILD_GUIDE section 7). Build: `SR72_MATERIAL=abs SR72_SPLIT=bambu SR72_OUT=abs_asa_bambu python3 build.py`, then `python3 layout.py bambu` |
| `abs_asa_2h/stl/` | **ABS/ASA 2-hour set**: 60 pieces, every print job ≤ 2 h on the MK3, a glue flange on both faces of every joint (BUILD_GUIDE section 6; jobs in `print_jobs/abs_asa_2h/`). Build: `SR72_MATERIAL=abs SR72_SPLIT=2h SR72_OUT=abs_asa_2h python3 build.py`, then `python3 layout.py abs2h` and `python3 slice_jobs.py abs_asa_2h` |
| `print_jobs/` | **Bed layouts per print job**: placed 3MF/STL per plate + printable A4 layout sheets |
| `assembly/`, `abs_asa/assembly/` | Same parts in aircraft coordinates (x aft from the nose tip, y right, z up) |
| `geom.py` | All dimensions: planform, airfoils, thickness, washout, blended pods, module cuts |
| `build.py` | Generates every part (`python3 build.py`; ABS/ASA: `SR72_MATERIAL=abs SR72_OUT=abs_asa python3 build.py`) |
| `aero_check.py` | Vortex-lattice neutral point / trim study |
| `mass_cg.py` | Slicer-style mass estimate, CG budget, battery position |
| `printcheck.py` | Slicer-style support check of every STL |
| `layout.py` | Print-job packing and layout sheets |
| `*_report.txt`, `tubes.json` | Outputs of the scripts above |
| `viewer/` | Interactive 3-D viewer of the ABS/ASA layout (open `viewer/local.html`) |

Requirements to regenerate: `pip install numpy scipy shapely trimesh manifold3d aerosandbox neuralfoil networkx matplotlib`.
Change a number in `geom.py` or at the top of `build.py`, then rerun `build.py`, `mass_cg.py`, `printcheck.py` and `layout.py`.

## Aerodynamic design

* **Airfoils.** I compared twelve flying-wing sections with NeuralFoil at Re 150k–300k.
  * **S5010** gave the best L/D (72 at Re 300k), Cm ≈ −0.01 and a gentle stall. It is used at 9.8 % on the outer wing.
  * The large centre body needs a positive pitching moment to trim. It uses the reflexed **MH78** at 11.5 % (which also gives the 70 mm height and battery room).
  * The two sections blend from y = 60 to 120 mm.
* **Washout.** 3° linear twist from the panel joint to the tip, against tip stall. It carries on into the sharklets as ~3° toe-out.
* **Stability (VLM).** Neutral point at **295 mm** from the nose tip, MAC 369 mm. Design CG at **261 mm** (9 % static margin); 255–272 mm is flyable. Trimmed CL is 0.19 with the elevons neutral.
* **No tail spike.** The trailing edge runs straight across the centre at x = 548 mm, flush with the motor firewalls, then sweeps back to the tips.
* **Blended motor pods.**
  * The pods are part of the skin surface (a smooth-max blend in `geom.py`), not separate bodies, so there are no creases.
  * The pods are compact, 35 mm across at the firewall, just over a 2207 bell and its plate screws.
  * Each pod rises out of the wing from x = 400 mm. A 38 mm fillet ramp on its inboard side runs into the centre body.
  * The ramp narrows toward the trailing edge, so only the motor-sized end of each pod is blunt. The motor and prop sit behind it, which keeps base drag low.
* **Sharklets (A350-style).**
  * The wing-tip airfoil continues through a 24 mm-radius bend to an 80° cant, then a 52 mm blade.
  * On the blade the leading-edge sweep grows from 55° to 75° and the trailing edge sweeps back to 42°. The chord rounds off elliptically into a point at the rear top, 607 mm from the nose and 68 mm above the tip chord.
  * Printing: the curved-back tip can't print chordwise without support, so each sharklet is two parts.
    * The **root + bend** prints chordwise (hollow). Its trailing edge stays straight and the bend lies in every layer.
    * The **blade** prints standing on its root cut (solid, thin). Its curved-back trailing edge is a supportable overhang of 42° or less.
    * An 80 mm × 3 mm solid carbon rod crosses the joint.
* **Trailing edge.** Thickened to 0.8 mm so it prints. Elevons cover 24 % of chord from y 118 to 214 mm, with 2.5 mm end gaps so the swept hinge can deflect ±25° freely (checked against the wing and the sharklet wrap).
* **Camera.** The nose is truncated at the lens. The Avatar camera sits inside the nose with its lens flush in the nose face, so there is no pod or blister.

## Speed

Drag build-up from the real meshes: wetted area 2.47 × wing area, NeuralFoil profile drag at high-speed CL, sharklets, pods, gaps.

* CD₀ is about 0.011 for a sanded finish and about 0.017 as printed (layer lines trip the boundary layer).
* At top speed the sharklets cost only about 3 km/h.

| Power setup | Prop pitch speed | Estimated top speed |
|---|---|---|
| 2207 2450KV · 4S · 5.1×4.6 tri-blade (baseline) | 62 m/s | **186–197 km/h** |
| 2207 2450KV · 4S · 5×5.5 two-blade | 74 m/s | 204–220 km/h |
| 2207 1950KV · 6S · 5.1×4.6 tri-blade | 74 m/s | 217–231 km/h |
| 2207 1950KV · 6S · 5×5.5 two-blade | 89 m/s | 237–257 km/h |

* **The props set the top speed, not the airframe.** Thrust fades out as airspeed approaches the props' pitch speed, so a cleaner airframe only adds a few km/h.
* **Cheapest gain:** two-blade, higher-pitch props (about +20 km/h).
* **Above ~220 km/h:** dynamic pressure exceeds 2 kPa. Fit metal-gear servos, stiffen the elevons (carbon strip along the hinge line) and use a full-length hinge instead of tape.
* **Trim:** the reflexed sections need a little down-elevon at high speed. Let the FC's angle mode or auto-trim handle it.

The airframe is designed for efficient cruise (~25 m/s) and stable handling: thick lifting body, reflex, 9 % static margin, sharklets. A pure speed design would use thinner sections, less area and no winglets.

## Structure: reinforcement and biomimetic design

**Carbon tubes:**

| Tube | Size | Where |
|---|---|---|
| Main spars | 2 × 6 mm OD × 250 mm | Inside C3 (y = ±45) out through the outer panels |
| Rear spars | 2 × 3 mm OD × 261 mm | Inside C3 (y = ±50) out through the wing-tip face and 8 mm into a socket in the sharklet root. Teardrop sleeve and truss web |
| Sharklets | 2 × 3 mm OD × 80 mm | Along each blade at 22 % chord, 14 mm into the root. Locates and reinforces the root/blade glue joint |

**Geodesic skin lattice** (bird-bone trabeculae / geodetic airframe):
* Diagonal ribs run inside every skin: 0.6 mm thick, 2.5 mm deep, 36 mm pitch.
* The ribs sit at ±35° to the chord, which is the print axis of every airframe module, so no rib overhangs more than 35°.
* Skins are ABS/ASA 0.45 mm or LW-PLA 0.6 mm.
* Compared with a plain skin, estimated per panel:
  * Bending stiffness: 1.8–5.7× higher.
  * Local buckling load: about 5.5× higher.
  * In-plane shear (torsion) stiffness: about 17 % lower. The carbon spars carry the main loads.

**Other structure:**
* **Truss spar webs** with diamond lightening holes (roofs at or below 45°).
* **Sharklet root** printed chordwise (hollow): the layer lines run round the bend, the strongest direction for winglet bending loads. The **blade** prints along its span, solid with infill.
* **Hatch** lined with the same lattice.

## Weight

| | Airframe | All-up with 4S 5000 |
|---|---|---|
| ABS/ASA set | ≈ 347 g | ≈ 1.12 kg |
| LW-PLA set | ≈ 241 g | ≈ 1.01 kg |

The A350-style sharklets weigh about 20 g a side in ABS/ASA (root + blade). The compact pods saved about 3 g in C4.

How to make it lighter, from largest effect down:
1. **Material.** Foamed LW-ASA (or LW-PLA) instead of solid ABS/ASA saves about 85–95 g, using the LW-PLA set geometry. ABS/ASA has no foaming grade in the hybrid you chose. Because the saving is mostly aft of the CG, it also lets a lighter pack balance: 4S 4000 without ballast.
2. **Skin finish.** Don't fill or paint the whole airframe. Primer and paint can add 30–60 g.
3. **Smaller gains (about 5–15 g each, at some cost in strength or ease of gluing):**
   * narrower glue flanges (4 → 3 mm),
   * 0 % infill on the nose block,
   * hatch ribs 4.5 → 3 mm deep,
   * a coarser skin lattice (36 → 45 mm pitch).
4. **Battery.** The heavy forward pack is part of the balance. A lighter pack needs nose ballast unless the airframe gets lighter too (see 1).

## Printing (LW-PLA set, `stl/`)

* LW-PLA (foamed) for everything except the motor plates (PLA or PETG). The printed airframe is about 227 g.
* Suggested PrusaSlicer settings (0.4 nozzle, 0.2 mm layers):
  * 1 perimeter at 0.6 mm width. Use the Arachne perimeter generator so the 0.6 mm ribs print as single lines.
  * 10 % gyroid infill. 3 top and 3 bottom layers.
  * **Supports off.** Brim 6 mm on the tall parts. It is essential on C1 (stands on its lens face) and on the sharklets.
  * LW-PLA at its foaming temperature with reduced flow.

| STL | Stands on | Height (mm) | Notes |
|---|---|---|---|
| C1_nose_camera | flat nose/lens face | 80 | brim; lens bore vertical |
| C2a_battery_bay_front | rear glue face x = 182 | 90 | |
| C2b_battery_bay_rear | rear glue face x = 272 | 90 | |
| C3a_avionics_bay_front | front glue face x = 272 | 60 | |
| C3b_avionics_bay_mid | front glue face x = 332 | 60 | |
| C3c_avionics_bay_rear | front glue face x = 392 | 60 | |
| C4_tail_nacelles | front glue face x = 452 | 96 | pods close with 45° solid firewall blocks |
| R1/L1_outer_front | rear glue face x = 425 | 180 | carries the sharklet's root leading-edge nub |
| R2/L2_outer_rear | front glue face x = 425 | 165 | servo pocket walls run parallel to the spars (no bridge) |
| E_elevon_R/L | inboard end | 96 | |
| H1/H2_hatch | split face x = 272 | 202 / 88 | brim |
| S_sharklet_root_R/L | flat front face x = 425 | 166 | leans out 30° as it grows: brim, slow outer walls |
| T_sharklet_blade_R/L | split face, span up | 50 | curved-back tip ≤ 42° overhang |
| M_motor_plate_* | motor face | 4 | print 2 of the pattern you need |

How "no supports" works:
* Every module prints standing on a chordwise cut face, so the 52° swept leading edge becomes a 38° overhang.
* The face each module stands on was chosen so its cross-section only shrinks going up.
* Top glue faces get a 45° stepped flange. Hatch ends are 45° points. Rails, decks and the ballast dam start at 45°.
* Lattice ribs are at 35°. Spar sleeves are teardrops. Truss holes are diamonds.
* The pods close with 45° solid blocks. Sharklet roots print chordwise (the bend lies in each layer). Blades print along their span (trailing edge ≤ 42°).
* The servo pocket is a parallelogram between the two swept spars. Its end walls run parallel to the spars (42–44° to the print axis), so there is no bridge, and the pocket can't cut into either spar.
* `printcheck.py` slices every part at 0.2 mm. The widest unsupported span anywhere is 2 mm, in both sets.

## Print jobs and bed layouts (`print_jobs/`)

`python3 layout.py` packs the parts onto MK3 plates, each capped at **7.5 h** of print time (per-part times from PrusaSlicer, in `print_jobs/<set>_part_times.json`).

How the packing works:
* It uses each part's real outline seen from above, and tries rotations in 15° steps.
* Every part keeps its own outer brim clear. Nothing is nested inside a hollow module.
* Materials are never mixed on one plate.
* Checked on the final files: every part is inside the build volume, no two parts collide in 3D, and every part appears exactly once (two motor plates).

| Set | Jobs | Parts per job | Filament (parts only) |
|---|---|---|---|
| ABS/ASA (`print_jobs/abs_asa/`) | 11, each ≤ 7.5 h | 1–3 | ≈ 349 g |
| LW-PLA (`print_jobs/lwpla/`) | 11, each ≤ 7.5 h (job 11 = motor plates in PLA/PETG) | 1–2 | ≈ 267 g |

Each job folder has:
* `job_NN.3mf`: all parts already placed in MK3 bed coordinates. Open it in PrusaSlicer, set outer-only brims of the listed width, and slice.
* `job_NN.stl`: the same plate as one file.
* `job_NN.png` and `bed_layouts.pdf`: printable A4 sheets with a numbered plate drawing, a table of each part's standing face, height, brim, mass and position, and notes for the plate.
* `jobs.txt`: the summary.

**Print time and filament (PrusaSlicer 2.7, MK3S profile + this design's settings, brims included):**

| Set | Jobs | Longest job | Longest single part | Total |
|---|---|---|---|---|
| ABS/ASA | 11 | 7.3 h | C4, 6.7 h | **71.0 h · 135.5 m · 349 g** |
| LW-PLA | 11 | 7.5 h | C4, 7.4 h | **69.9 h · 89.6 m · 267 g** |

`python3 slice_jobs.py` reproduces these: it writes `job_NN.gcode` and the exact `prusaslicer_<set>.ini` used.

The big ABS/ASA plates hold 7–9 tall parts. If you'd rather not risk a whole plate on one failure, delete parts from a job and use PrusaSlicer's "Arrange"; every part fits a plate on its own.

## ABS/ASA hybrid build (`abs_asa/stl/`)

| | LW-PLA set (`stl/`) | ABS/ASA set (`abs_asa/stl/`) |
|---|---|---|
| Skin + lattice | 0.6 mm + 0.6 mm ribs | 0.45 mm + 0.6 mm ribs |
| Glue flanges | 6 mm wide, 3 mm thick | 4 mm wide, 2 mm thick |
| Hatch ledge | 6 mm wide | 4.5 mm wide |
| Hole clearance | nominal | +0.1 mm on spar, tube, magnet, camera and motor holes (shrink) |
| Battery | pack front at x = 97 | pack front at x = 71, slid under the nose skin |
| VTX | nose deck, x ≈ 70 | deck behind the battery, x ≈ 247 |
| ESCs | beside the FC | either side of the battery, x ≈ 190 |
| Nose ballast compartment | none | 9 cm³ behind the camera (≈ 60 g of lead shot in epoxy) |
| Printed airframe | ≈ 241 g | ≈ 347 g |

**VTX cable.** With the VTX behind the battery, the camera-to-VTX cable must be about 230 mm long. Fit a long Walksnail camera cable. The stock short cable will not reach.

**Printing ABS/ASA on the MK3:**
* **Enclosure.** Use one, at 35–45 °C. The MK3 is open-frame and these are tall thin-walled parts.
* **Temperatures and cooling.** Nozzle 250–260 °C, bed 100–110 °C (textured PEI, or smooth PEI with glue stick). Part fan 0–15 %, and 30–40 % for bridges.
* **Shrinkage.** In PrusaSlicer set shrinkage compensation to 0.5–0.7 % in XY (and in Z if available). Print one small module first and check its fit against the next one.
* **Perimeters and infill.** 1 perimeter at 0.45 mm with Arachne. 10 % gyroid infill and 3 top / 3 bottom layers.
* **Brim and speed.** 8–10 mm brim on every module. Perimeters at 30–40 mm/s.
* **Ventilation.** ABS/ASA gives off styrene fumes, so ventilate the room.

**Gluing ABS/ASA.**
* Solvent-weld the flanges with acetone (or use ABS slurry or medium CA).
* Use 5-minute epoxy for all carbon tubes, the sharklet roots and the motor plates.
* Let solvent welds cure for 24 h before flying.

## Hardware

* Carbon tubes: 2 × 6 mm OD × 250 mm, 2 × 3 mm OD × 261 mm, 2 × 3 mm OD × 80 mm.
* 2 × 2207/2306 motors with 5–5.1" props, counter-rotating, plus 2 × 30–35 A ESCs (see Speed for prop choice).
  * `M_motor_plate_M3_16x16_16x19` suits 22xx/23xx motors.
  * `M_motor_plate_M2_12x12_16x16` suits 13xx–15xx motors.
  * Each plate fixes to the firewall with 4 × M2 × 8 self-tapping screws.
* Walksnail Avatar HD Pro kit.
  * Camera: 19 mm body, held by 2 × M2 screws through the nose sides.
  * VTX: nose deck (LW-PLA set) or behind the battery (ABS/ASA set; long camera cable needed).
  * Decks accept 30.5 × 30.5 (M3) and 25.5 × 25.5 / 20 × 20 (M2) patterns.
* Wing flight controller on the C3 deck, plus an ELRS receiver.
* 2 × metal-gear 9 g servos, body ≤ 24 × 12.5 × 24.5 mm rated 2.5 kg·cm or more, with control horns, 1.2 mm pushrods and 300 mm servo extensions. Each elevon has a solid horn hardpoint at the servo station.
* 8 × 5 × 2 mm neodymium disc magnets for the hatch.
* 4S 4000–5000 mAh LiPo (430–520 g), up to 150 × 48 × 36 mm, plus a 20 mm Velcro strap.
* Clear tape for the elevon hinges.

## Assembly order

See [`BUILD_GUIDE.md`](BUILD_GUIDE.md) section 3 for the full step-by-step order.

## Balance and set-up

**Target CG: 261 mm from the nose tip** (255–272 mm is flyable). Put the battery fully forward on its rails.

| Pack | LW-PLA (pack centre 171 mm) | ABS/ASA (pack centre 146 mm) |
|---|---|---|
| 4S 5000 (520 g) | CG 265 mm · 8.1 % · AUW 1.01 kg | CG 266 mm · 7.8 % · AUW 1.12 kg |
| 4S 4500 (470 g) | CG 270 mm · 6.8 % · AUW 0.96 kg | CG 272 mm · 6.3 % · AUW 1.07 kg |
| 4S 4000 (430 g) | CG 274 mm · 5.6 % · AUW 0.92 kg, ~36 g ballast for 8 % | CG 277 mm · 4.9 % · AUW 1.03 kg, add ~52 g ballast |

* **Speeds.** At 1.10 kg (74 g/dm²) expect a stall around 13 m/s and a trimmed cruise around 25 m/s.
* **Elevon trim.** Start at 1–2 mm reflex (trailing edge up).
* **Launch.** Firm hand launch at 60–70 % throttle.
* **Props and landing.** The 5" props sweep below the belly. Enable motor-stop on landing, or use folding props.
* **Yaw stability.** The sharklets give a little less side area than the old flat fins. If the aircraft wanders in yaw, mix in some differential thrust.

## Things to verify against your actual parts

* Camera body (19 mm), lens bore (14.5 mm) and side-screw position are the `CAM_*` / `LENS_D` values in `build.py`.
* Carbon tube ODs vary by supplier. `SPAR_D`, `TUBE_D` and the clearances are at the top of `build.py`.
* Battery size, servo size and deck height are parameters at the top of `build.py`.
* The stiffness ratios and speed figures are engineering estimates, not a test or FEA. The masses use typical component weights. Re-check the CG on the finished aircraft before flying.
