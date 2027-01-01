# SR-72-inspired lifting-body FPV UAV: printable airframe

Length 589 mm from the flat nose face to the sharklet tips · wing span 450 mm (517 mm over the sharklets) · body height 70 mm (90 mm to the sharklet tips) · wing area 14.8 dm² · twin 5" pushers · Walksnail Ascent Lite video.

**17 printed parts for a Bambu Lab X1 / X1C / P1S in ABS/ASA hybrid, on 2 plates, no supports.** Every joint has a glue flange on both faces. A 4S pack of 500–600 g balances it with **no nose weight**.

![iso](docs/render_iso.png)

**Start here:** [`BUILD_GUIDE.md`](BUILD_GUIDE.md) covers printing and assembly in order, servos, camera, battery, elevons, FC and firmware. [`PARTS_LIST.md`](PARTS_LIST.md) lists everything to buy; [`PARTS_LIST_AUD.md`](PARTS_LIST_AUD.md) has AUD prices and Australian stores.

## Files for the printer

| Path | What |
|---|---|
| [`abs_asa_bambu/stl/`](abs_asa_bambu/stl/) | **The 17 print-ready STLs**, one per part, each standing on its glue face (z = 0). Two motor-plate versions are included: use 2 of the M3 one for 2207 motors |
| [`print_jobs/abs_asa_bambu/`](print_jobs/abs_asa_bambu/) | The same parts placed on **2 Bambu plates** (`job_01.3mf`, `job_02.3mf`), with layout sheets (`job_NN.png`, `bed_layouts.pdf`) and `jobs.txt` |
| `abs_asa_bambu/*_report.txt`, `parts_info.json`, `tubes.json` | Support check, mass/CG budget, build report, carbon tube positions |
| `abs_asa_bambu/assembly/` | The same parts in aircraft coordinates (x aft from the design nose tip, y right, z up), for checking fits |
| [`one_third/`](one_third/) | **Display model at one third size** (196 mm long, 2 parts on one P1S plate, no supports). It doesn't fly: the motors, camera and battery don't fit. Start with [`PRINT_NOTES.txt`](one_third/PRINT_NOTES.txt) |

## Design source

| Path | What |
|---|---|
| `geom.py` | All dimensions: planform, airfoils, thickness, washout, blended pods |
| `tools/bambu_support_check.py` | Checks STLs with Bambu Studio's own support rules (tree auto, 30°). `python3 tools/bambu_support_check.py abs_asa_bambu/stl/*.stl` |
| `build.py` | Generates every part. `python3 build.py` writes to `build_out/` (not committed). The committed `abs_asa_bambu/` parts also carry hand edits that `build.py` doesn't make (hooked front hatch, C2/C3 joint doublers, an L2/R2 tip brace, scraps removed at the hatch edges), so **don't overwrite `abs_asa_bambu/` with a fresh build**; copy across only the parts you changed |
| `aero_check.py` | Vortex-lattice neutral point / trim study |
| `mass_cg.py` | Slicer-style mass estimate and CG budget |
| `printcheck.py` | Slicer-style support check of every STL |
| `layout.py` | Packs the parts onto Bambu plates and draws the layout sheets (`python3 layout.py`) |
| `viewer/` | Interactive 3-D viewer (`pack_viewer.py` and `jobs_to_page.py` refresh it) |

Requirements to regenerate: `pip install numpy scipy shapely trimesh manifold3d aerosandbox neuralfoil networkx matplotlib`.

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
* **Camera.** The nose is truncated at the lens. The Walksnail Ascent Lite camera sits inside the nose with its lens flush in the nose face, so there is no pod or blister. Its VTX is right behind it, inside the nose.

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
| Sharklets | 2 × 3 mm solid rod × 80 mm | Along each blade at 22 % chord, 14 mm into the root. Locates and reinforces the root/blade glue joint |

**Geodesic skin lattice** (bird-bone trabeculae / geodetic airframe):
* Diagonal ribs run inside every skin: 0.6 mm thick, 2.5 mm deep, 36 mm pitch.
* The ribs sit at ±35° to the chord, which is the print axis of every airframe module, so no rib overhangs more than 35°.
* Skins are ABS/ASA 0.45 mm.
* Compared with a plain skin, estimated per panel:
  * Bending stiffness: 1.8–5.7× higher.
  * Local buckling load: about 5.5× higher.
  * In-plane shear (torsion) stiffness: about 17 % lower. The carbon spars carry the main loads.

**Other structure:**
* **Truss spar webs** with diamond lightening holes (roofs at or below 45°).
* **Sharklet root** printed chordwise (hollow): the layer lines run round the bend, the strongest direction for winglet bending loads. The **blade** prints along its span, solid with infill.
* **Hatch** lined with the same lattice.

## Weight and balance

* Printed airframe about **339 g**; all-up about **1.08 kg** with a 520 g 4S 5000.
* **Target CG: 261 mm from the design nose tip, which is 243 mm behind the flat nose face.** 255–272 mm (237–254 mm behind the face) is flyable.
* The pack sits fully forward (centre at x = 146 mm) and the ESCs sit beside its front end. With that layout:

| Pack weight | CG behind nose face | Static margin | Nose weight |
|---|---|---|---|
| 600 g | 238 mm | 10.6 % | none |
| 520 g (typical 4S 5000) | 246 mm | 8.4 % | none |
| 500 g | 248 mm | 7.8 % | none |
| 470 g | 252 mm | 6.9 % | none, but near the tail-heavy limit |
| 430 g (typical 4S 4000) | 257 mm | 5.5 % | would need it: don't use packs this light |

* The pack can't go further forward: the nose narrows at its lower corners, and a 150 × 48 mm pack already sits against that point.
* **Speeds.** At 1.08 kg (73 g/dm²) expect a stall around 13 m/s and a trimmed cruise around 25 m/s.
* **Elevon trim.** Start at 1–2 mm reflex (trailing edge up). **Launch:** firm hand launch at 60–70 % throttle. **Props and landing:** the 5" props sweep below the belly, so enable motor-stop on landing or use folding props.

## Things to verify against your actual parts

* Camera pocket (14 mm), VTX post pattern (25 × 25 mm) and antenna hole are in the `LITE` settings in `build.py`. I couldn't check them against a real Ascent Lite: print plate 2 first and test-fit.
* Carbon tube ODs vary by supplier. `SPAR_D`, `TUBE_D` and the clearances are at the top of `build.py`.
* The stiffness ratios and speed figures are engineering estimates, not a test or FEA. The masses use typical component weights. Re-check the CG on the finished aircraft before flying.
