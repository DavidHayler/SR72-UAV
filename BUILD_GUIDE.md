# SR-72 Lifting-Body UAV: build guide

Printer: Original Prusa i3 MK3/MK3S/MK3S+ (250 × 210 × 210 mm). Two part sets:
**ABS/ASA hybrid** (`abs_asa/stl/`, `print_jobs/abs_asa/`) or **LW-PLA** (`stl/`, `print_jobs/lwpla/`).
Positions in this guide are measured from the nose tip (x, aft) and the centreline (y, outboard). The nose tip is the point of the original (un-cut) nose shape. The printed nose is cut off flat to take the camera, so **the flat nose face is at x = 12 mm** (Prusa sets) or **x = 18 mm** (Bambu set). When you measure on the real aircraft, measure from the flat nose face and subtract that amount: for example, the 261 mm CG is **249 mm** behind the nose face on the Prusa sets and **243 mm** on the Bambu set.

---

## 1. Design facts you'll need

### Servos
The pocket in each outer wing takes a "9 g class" servo **lying flat**: output shaft pointing sideways (spanwise), arm swinging fore-aft below the wing.

| Limit | Value |
|---|---|
| Body length (chordwise) | ≤ 24 mm (pocket gives 24.3 mm at its tightest) |
| Body thickness (vertical) | ≤ 12.5 mm (pocket depth 13 mm) |
| Body height (spanwise, incl. shaft boss) | ≤ 24.5 mm (pocket 25 mm) |
| Mounting tabs (overall length) | ≤ 33 mm |
| Torque | ≥ 2.5 kg·cm at the voltage you run them |

The elevon hinge moment is about 0.25 kg·cm in an 8 g pull at 200 km/h, but a full ±20° throw in a 235 km/h dive needs about 1.4 kg·cm. A servo rated 2.5 kg·cm or more keeps a safe margin, so check the datasheet before buying.

Suggested servos (check the datasheet dimensions against the limits above before buying):
- **KST X08 (V5/Plus)**: slim 8 mm wing servo, metal gears, very precise. Best choice.
- **EMAX ES08MA II**: budget metal-gear 9 g servo, about 23 × 11.5 × 24 mm (a tight fit). Its rated torque is below 2.5 kg·cm, so it falls short for fast flying.
- **Corona DS-843MG**, or any digital metal-gear 9 g servo within the limits, if its datasheet shows 2.5 kg·cm or more.

Avoid nylon-gear SG90-type servos: they strip on a hard landing.

### Camera
The nose is built around a **19 × 19 mm micro FPV camera**, the Walksnail Avatar HD (Pro) camera form factor. These are the parameters in `build.py`:

| Parameter | Value |
|---|---|
| Body cross-section | 19 × 19 mm (pocket 19.5 × 19.5) |
| Body depth behind the lens mount | up to 22 mm |
| Lens barrel | ≤ 14.5 mm diameter (bore); front of lens flush with the flat nose face at x = 12 mm |
| Camera face (lens-mount face) | x = 21 mm, so 9 mm of lens barrel sits in the bore |
| Fixing | 2 × M2 side screws, 7 mm behind the camera face, through holes in the nose sides |
| Lens axis | 6 mm above the wing-tip chord line, 0° tilt; set uptilt by rotating before tightening |

I couldn't check these against a physical Avatar Pro camera. **Measure yours** and change `CAM_W`, `CAM_DEPTH`, `LENS_D`, `CAM_SCREW_DX` in `build.py` if they differ, then rerun `build.py`.

#### Bambu set: Walksnail Ascent Lite kit
The Bambu set (section 7) is built for the **Walksnail Ascent Lite kit** (WN13-4S09B, for Walksnail Ascent goggles):

| Item | Value | How the nose takes it |
|---|---|---|
| Camera | 12 × 14 × 15 mm | Square pocket 14.7 × 14.7 mm from the nose face back to x = 40.5 mm. It fits the camera either way up. Slide the camera in from behind until the lens is flush with the nose face (x = 18 mm). Lens axis 6 mm above the wing-tip chord line. |
| Camera fixing | – | One M2 × 8 self-tapping screw up through the hole in the belly at x = 28 mm, clamping the camera against the top of the pocket. A dab of hot glue or foam tape on the 12 mm sides stops it rattling. |
| VTX | 30.5 × 30.5 × 3.5 mm, ~6 g | Four 5 mm posts, 8 mm long, on the back face of the solid nose block (x 40.5–48.5 mm). The VTX board sits at x 48.5–52 mm, standing upright, centred on the lens axis. |
| VTX mounting | 25 × 25 mm, M2 | 1.6 mm pilot holes in the posts: use 4 × M2 × 6 self-tappers (or the kit's M2 screws, which cut their own thread in ABS/ASA). |
| Camera cable | 90 mm | The cable leaves the back of the pocket and loops into the VTX through the 8 mm gap between the block and the board. The path is about 30 mm, so there is plenty of slack. |
| Antenna | – | 6 mm hole on the top centreline at x = 58 mm, just ahead of the hatch. Run the antenna up through it, or tape it flat inside the nose if it is very short. |

The older VTX deck at x ≈ 247 mm (C2) stays in the part but isn't used with this kit. I couldn't check these numbers against a physical Ascent Lite. Print plate 2 first: it has C1, so you can test-fit the camera and VTX before the big plate.

### Battery compartment
The bay is built around one maximum pack size: **150 × 48 × 36 mm** (length × width × height). It sits on three rails, with two 20 mm strap slots.

| | ABS/ASA set | LW-PLA set |
|---|---|---|
| Pack front stop | x = 71 mm (front of pack slides under the nose skin) | x = 97 mm |
| Pack centre with a 150 mm pack | x = 146 mm | x = 171 mm |
| Strap slots | x = 105 and 205 mm | x = 135 and 230 mm |

- Typical 4S 4000–5000 mAh LiPos (430–520 g) fit. Check your pack's length **including** the wire exit and its height **including** the balance lead.
- Shorter packs are fine; slide them fully forward.
- The hatch opening is 60 mm wide from x = 100 to 330 mm, with pointed ends. Insert the pack **nose-first at a slight angle**, slide it forward until it stops, then lower the rear end onto the rails.
- The ledge's magnet bosses sit outside the pack's 48 mm width, so the pack can't catch on them.

### Elevons
- The elevons are separate printed parts hinged with **tape along the top surface** (top-hinge). There are no pins.
- The underside of each elevon's leading edge is bevelled at 28°, so it deflects up to 25° up and 25° down without binding. A 2.5 mm gap at each end lets the swept hinge rotate (checked through ±25°).
- A **solid hardpoint rib** inside each elevon, at the servo station (y = 152 mm), takes the control horn's screws or glue.

### Servo access
**No separate hatch is needed.** The servo pocket is open on the underside of the wing, so the servo goes in and comes out from below. To keep it replaceable:
1. Plug each servo into a **300 mm servo extension inside the pocket**. The extension runs through the diamond-shaped hole in the pocket's inboard wall to the centre bay, and is fitted before the outer wing is glued on.
2. Hold the servo with a strip of double-sided foam tape or a few dabs of hot glue, not CA.
3. Cover the pocket with clear tape for a smooth underside.

---

## 2. Printing (in order)

### Before you start
- **Slicer files:** load `print_jobs/<set>/prusaslicer_<set>.ini` in PrusaSlicer for the exact settings I estimated with. It is built from Prusa's own Original Prusa i3 MK3S & MK3S+ / 0.20mm QUALITY profile with these changes:
  - 1 perimeter (0.45 mm for ABS/ASA, 0.6 mm for LW-PLA), Arachne perimeter generator.
  - 10 % gyroid infill, 3 top and 3 bottom layers.
  - **Supports off.**
  - Outer-only brim: 8 mm for ABS/ASA, 6 mm for LW-PLA.
- **ABS/ASA:**
  - Use an enclosure at 35–45 °C, away from drafts. Preheat it 10 min.
  - Nozzle 255 °C, bed 105 °C. Textured PEI, or smooth PEI with glue stick.
  - Fan 10–15 %, 35 % on bridges.
  - Shrinkage compensation 0.6 % (Filament → Advanced).
  - Ventilate the room (styrene).
- **LW-PLA:** print at the filament's foaming temperature (~240 °C) with flow reduced to ~50 %. Tune both on a test cube first.

### Print order

**No print job takes longer than 7.5 hours.**
- C2 and C3 are split into smaller pieces: C2a/C2b and C3a/C3b/C3c.
- The plates are packed with a 7.5 h cap, so most jobs fit an overnight or working-day run.
- Every piece on its own prints in 7.4 h or less. The longest single piece, C4, takes 6.7 h in ABS/ASA and 7.4 h in LW-PLA, against 14.9 h for the old C3.

Order: print the shortest job first as a calibration run (motor-plate holes vs your motor screws, tube holes vs your 3 mm tube, shrinkage). Then print in any order.

**ABS/ASA set** (`print_jobs/abs_asa/job_NN.3mf`):

| Job | Parts | Time | Filament |
|---|---|---|---|
| 1 | C4 tail + nacelles, Motor plate (M3), Motor plate (M3) | 7.3 h | 15.6 m / 40 g |
| 2 | R1 outer front R, Hatch front | 7.3 h | 12.1 m / 31 g |
| 3 | C2a battery bay front, Sharklet root R | 7.0 h | 12.1 m / 31 g |
| 4 | C3a avionics bay front, Hatch rear | 7.1 h | 13.9 m / 36 g |
| 5 | C3c avionics bay rear, C1 nose / camera | 7.0 h | 15.7 m / 40 g |
| 6 | C3b avionics bay mid, Elevon R | 6.7 h | 13.3 m / 34 g |
| 7 | R2 outer rear R, Elevon L | 6.3 h | 11.9 m / 31 g |
| 8 | C2b battery bay rear | 6.6 h | 12.1 m / 31 g |
| 9 | L2 outer rear L, Sharklet blade R | 6.4 h | 12.6 m / 32 g |
| 10 | L1 outer front L, Sharklet blade L | 6.4 h | 12.2 m / 32 g |
| 11 | Sharklet root L | 2.9 h | 4.0 m / 10 g |

**Total: 71.0 h, 135.5 m (349 g) of 1.75 mm filament**, brims included.

**LW-PLA set** (`print_jobs/lwpla/job_NN.3mf`; job 11 is the motor plates in PLA/PETG):

| Job | Parts | Time | Filament |
|---|---|---|---|
| 1 | R1 outer front R, Sharklet root R | 6.8 h | 8.5 m / 25 g |
| 2 | C2a battery bay front, C1 nose / camera | 7.5 h | 9.7 m / 29 g |
| 3 | C4 tail + nacelles | 7.4 h | 10.0 m / 30 g |
| 4 | L1 outer front L, Sharklet root L | 6.7 h | 8.5 m / 25 g |
| 5 | C2b battery bay rear, Hatch rear | 7.2 h | 8.7 m / 26 g |
| 6 | C3a avionics bay front, Sharklet blade L | 7.2 h | 10.2 m / 30 g |
| 7 | C3b avionics bay mid, Elevon R | 6.9 h | 9.3 m / 28 g |
| 8 | C3c avionics bay rear, Hatch front | 7.3 h | 8.8 m / 26 g |
| 9 | R2 outer rear R, Elevon L | 6.1 h | 7.4 m / 22 g |
| 10 | L2 outer rear L, Sharklet blade R | 6.2 h | 7.6 m / 23 g |
| 11 | Motor plate (M3), Motor plate (M3) | 0.6 h | 0.9 m / 3 g |

**Total: 69.9 h, 89.6 m (267 g)** of filament weight (LW-PLA foams as it prints).

Times come from PrusaSlicer 2.7 using the shipped `prusaslicer_<set>.ini`, brims included.
- **Single parts:** every part is also an individual STL in `abs_asa/stl/` or `stl/`, already oriented with its bed face down. Load any one into PrusaSlicer to print it alone.
- **Other combinations:** to combine parts differently, use PrusaSlicer's Arrange and keep an eye on the time estimate.

### After printing
- Remove brims carefully, especially on the trailing edges.
- Sand every glue face flat on 240-grit paper taped to glass.
- Don't fill or paint the whole airframe: that adds 30–60 g, behind the CG.

---

## 3. Assembly (in order)

Glue: medium CA + activator, or (ABS/ASA) acetone solvent welding, for printed-to-printed joints. **5-minute epoxy** for every carbon tube, the sharklet joints and the motor plates. Dry-fit every step before gluing.

1. **Prepare the electronics bench-top first.**
   - Flash and set up the FC.
   - Bind the receiver and set up the Walksnail link.
   - Solder the ESCs, XT60 and power leads.
   - Spin up the motors and check their direction (the props must counter-rotate, top blades moving inboard).
2. **Nose (C1).**
   - Feed the camera in from the rear: lens into the bore, flush with the nose face. Fix it with 2 × M2 screws through the side holes.
   - LW-PLA: screw the VTX to the nose deck.
   - ABS/ASA: if you fly a 4S 4000 pack, pour ~50 g of lead shot mixed with epoxy into the ballast compartment behind the camera now.
   - Route the camera cable aft.
3. **Centre body, nose to tail.** Glue on a flat surface, checking alignment from above and the side at each joint. Seven pieces in a row will bow if one joint is glued twisted.
   - C1 + C2a at x = 92 mm.
   - C2a + C2b at x = 182 mm.
   - C2b + C3a at x = 272 mm. ABS/ASA: first mount the VTX on its deck in C2b (x ≈ 247 mm) and connect the long camera cable.
   - C3a + C3b at x = 332 mm.
   - C3b + C3c at x = 392 mm.
   - C3c + C4 at x = 452 mm.
4. **Battery strap.** Thread the 20 mm Velcro strap through the rail slots now, while the bay is easy to reach.
5. **Main spars.** Epoxy a 6 mm × 250 mm tube into each side of the centre body through the y = ±110 mm faces of C3a/C3b, pushed fully home (about 95 mm sits inside).
6. **Servo extensions.** Pull a 300 mm servo extension through each outer panel before gluing: from the servo pocket's diamond hole, through the joint rings, to the y = 110 face. A drinking straw or a piece of stiff wire helps.
7. **Outer panels.**
   - Glue R1 + R2 and L1 + L2 at x = 425 mm.
   - Slide each panel over its main spar, with epoxy on the spar, and glue it to the centre body at y = ±110 mm. Carry the extension into the bay.
8. **Rear spars.** Slide a 3 mm × 261 mm tube in from each wing tip until it bottoms out in C3, with epoxy on the tube. About 8 mm stays proud of the tip face for the sharklet.
9. **Sharklets.**
   - Epoxy an 80 mm × 3 mm **solid carbon rod** into each blade, leaving 14 mm proud of the split face (solid rod is about 25 % stronger than tube against knocks at the tip). Then epoxy the blade onto its root.
   - Epoxy each sharklet to the wing tip: rear spar into the root socket, root face to the tip face, the small leading-edge nub on R1/L1 completing the nose, and the 12 mm wrap overlapping the skin.
10. **Elevons.**
    - Lay each elevon in place with the 2.5 mm end gaps. Run hinge tape along the top surface (3M Blenderm or 25 mm clear packing tape), with the elevon held fully down so the tape isn't stretched.
    - Fit a control horn under the elevon on the hardpoint rib at y = 152 mm (pilot holes 1.5 mm for M2 horn screws, or glue a twin horn).
11. **Servos.**
    - Centre each servo electrically, fit the arm pointing straight down, plug in the extension, and tape or hot-glue the servo into its pocket.
    - Connect a 1.2 mm pushrod (about 60 mm, Z-bend at the servo, clevis or EZ-connector at the horn).
    - Tape over the pocket.
12. **Motors.**
    - Screw each motor to its motor plate with the motor's own M3 screws from the counterbored side.
    - Screw the plate to the pod's firewall with 4 × M2 × 8 self-tappers.
    - Run the motor wires through the hole under the pod into the wing, and forward to the ESCs: beside the battery (ABS/ASA set) or beside the FC (LW-PLA set). Use 18 AWG extensions twisted together.
13. **Bay.**
    - Mount the FC on the C3 deck. It has 30.5 × 30.5 M3 and 25.5 × 25.5 / 20 × 20 M2 holes; boards with other patterns go on foam tape.
    - Fit the receiver, the GPS (on the top skin under the hatch, or on top of C4 behind the hatch), and the ESCs.
    - The VTX antenna exits through the hole at x = 466 mm on the top centreline.
14. **Hatch.** Press the 8 magnets (5 × 2 mm) into the hull bosses (just outside the battery width, at y = ±26.5 mm) and the hatch bosses with a drop of CA. **Check the polarity:** each hatch magnet must attract its hull magnet. If you want a one-piece hatch, glue H1 and H2 together at x = 272 mm.
15. **Balance.**
    - Mark the CG on the underside, ±60 mm either side of the centreline, at **249 mm behind the flat nose face** (x = 261 mm; the face is at x = 12 mm). On the Bambu set the face is at x = 18 mm, so mark **243 mm** behind it.
    - With the pack fully forward, the aircraft should balance level on your fingertips between **255 and 272 mm**.
    - Expected with a 4S 5000: 265 mm (LW-PLA) or 266 mm (ABS/ASA).
16. **Control checks.**
    - Elevons ±20° with ~30 % expo, 1–2 mm reflex (trailing edges up) at neutral.
    - Stick back → both up. Roll right → right elevon up.
    - In stabilised mode, tilt the nose down → both elevons go up.

---

## 4. Flight controller and firmware

**Recommended: INAV** (current stable release) on a wing FC. It is purpose-built for fixed-wing FPV and gives the most stability help for the least setup:
- **Platform "Flying Wing"** preset: elevon mixing, plus 2-motor differential thrust for yaw (INAV mixer).
- **ANGLE / HORIZON** self-levelling for launch and recovery; **AUTO LAUNCH** for hand launching.
- **AUTOTUNE** for the stabilisation gains, and turn coordination.
- With a GPS: **failsafe Return-to-Home**, position hold / loiter, cruise mode. Use a GPS like a Matek M10Q-5883 (GPS + compass).
- Walksnail supports INAV's OSD over MSP DisplayPort, so you get the full OSD in the goggles.

Suggested boards:
- **Matek F405-WTE**: popular INAV wing FC, built-in high-current power board and current sensor, servo BEC, plenty of PWM outputs.
- **Matek H743-WING V3**: more processing and outputs; the best choice if you might move to ArduPilot.
- **SpeedyBee F405 WING**: good value, Bluetooth configuration from a phone.

**Alternative: ArduPilot (ArduPlane)** on the H743-WING V3. It is more capable (QuickTune, flight logging, sophisticated autonomous modes) but takes more setup. Choose it if you want waypoint missions or detailed log analysis.

Wing FCs vary in size and mounting holes. If yours doesn't match the deck, tell me the model and I'll add its exact pattern.

---

## 5. First flight
- **Check the CG twice.** A tail-heavy flying wing is unflyable.
- **Launch:** use ANGLE mode with auto launch (or a firm overhand throw at 60–70 % throttle, nose 10° up). Expect a stall around 13 m/s at 1.1 kg.
- **Autotune:** run it in the first calm flight.
- **Landing:** belly-land with the motors stopped (enable motor stop), on grass where you can. The props sweep below the belly, so the 4 mm motor plates are the cheap part that breaks first: print spares. A strip of clear tape on the belly protects the thin skin when it slides.
- **Fast passes:** at 200 km/h every 72° a second of pitch rate is 8 g, the design limit, and the wing could pull far more. Keep the INAV pitch rate around 70–80° a second for fast flying, or fly fast passes in a stabilised mode.
- **Flutter check:** with the servos powered and centred, each elevon trailing edge should move less than 0.5 mm by hand. Build up speed in steps (about 150, 170, 190 km/h) and listen for a buzz; at the first buzz, throttle back and land, then stiffen the linkage.

---

## 6. 2-hour ABS/ASA print set (`abs_asa_2h/`)

This is the same aircraft cut into short pieces, so **every print job takes 2 hours or less** on a Prusa MK3/MK3S (ASA profile, 0.2 mm layers). **Every joint has a glue flange on both faces**, so each piece glues to the pieces on both sides of it.

### What's different from the 7.5 h set

| | 7.5 h ABS/ASA set | 2 h ABS/ASA set |
|---|---|---|
| Centre body | 7 pieces | 32 pieces, `C01`–`C32` (cut at x = 63, 92, 117 … 530 mm) |
| Each outer panel | 2 pieces | 8 pieces, `R01`–`R08` / `L01`–`L08` (cut at x = 338, 374, 401, 425, 445, 467, 493 mm) |
| Sharklet root | 1 piece per side | 2 per side: `S1` lower and `S2` upper (cut at x = 500 mm) |
| Longest single print | 6.7 h | **1 h 58 min** (job 01) |
| Print jobs | 11 | 58 (`print_jobs/abs_asa_2h/`) |
| Total print time | 71 h | 92 h |
| Filament (incl. brims) | 135 m / 349 g | 206 m / 530 g |
| Printed airframe | 347 g | 430 g (+83 g: the second flange on 46 joints) |

### The joint flanges
- Each cut has two flanges, one on each face, of matching size: 520–1,940 mm² of glue area per face, against 60–240 mm² for the bare skin edge.
- **The face a piece stands on** has a flat 2 mm × 4 mm flange that prints directly on the bed.
- **The top face** has a 45° stepped flange (0.4 mm steps). It grows out of the skin at 45°, so it needs **no support**.
- Under the hatch opening (x 92–360 mm) the flanges stop at the hatch ledge, so the battery window stays open.
- The y = ±110 mm wing-root joint already has rings on both faces, as before. The sharklet blade glues with its solid root face (≈ 910 mm²) to the root's end ring (≈ 625 mm²), plus the 3 mm tube.
- Support check (`abs_asa_2h/printcheck_report.txt`): no piece needs support. The worst overhangs are a few 1–2 mm bridges inside C12/C13, which print cleanly.

### Printing
- Each piece stands on one cut face: C01–C12 on their rear face, C13–C32 on their front face, R/L01–04 on their rear face, R/L05–08 on their front face. The pieces are mostly short rings (11–29 mm tall); the plate sheets show each one.
- Jobs are sorted longest first. Open `print_jobs/abs_asa_2h/job_NN.3mf` in PrusaSlicer with `prusaslicer_abs_asa_2h.ini`, or use the ready-sliced `job_NN.gcode` files in `sr72_abs_asa_2h_print_order.zip` (G-code is not stored on GitHub).
- Use the brim as given (3 mm on short rings, 8 mm on tall parts). Short rings in ASA warp at the corners without it.
- Sand each flange flat on 240-grit paper taped to glass before gluing.

### Assembly changes (follow section 3, with these differences)
1. **Centre body: glue in strict order, C01 → C32.** Glue on a flat surface against a straight edge, and check the joint every 3–4 pieces from above and from the side: 31 joints can add up to a visible bow. Glue sub-assemblies of 4–5 pieces, then join those.
   - ABS/ASA solvent welding (acetone) works well on these flanges. Clamp each joint lightly for 2 minutes.
2. **Nose ballast.** The ballast compartment (x 43–97 mm, open on top) now spans C01–C03. Pour lead shot + epoxy into it through the hatch opening once C01–C04 are glued.
3. **Battery strap.** The strap runs through **tunnels at x = 110 mm (C03) and x = 190 mm (C07)**, cut through the rails and flanges under the battery floor. Thread it before gluing on C08.
4. **VTX.** Mount it on its deck (x ≈ 247 mm, C10/C11) before you glue C12 on. It's also reachable through the hatch afterwards.
5. **Magnets.** The hull bosses are at **x = 104.5, 265, 278 and 320.5 mm** (y = ±26.5 mm), so none lies on a joint.
6. **VTX antenna** exits at x = 474 mm (C28) on the top centreline.
7. **Main spars.** As in section 3: epoxy each 6 mm tube into the centre body through its y = ±110 mm face. Inside, the bore runs through C13–C19 (x 280–351 mm). Glue each outer panel (R01 → R08) into one piece first, then slide it over the spar.
8. **Outer panels.** Glue R01 → R08 and L01 → L08 in order on a flat surface, threading the servo extension through each piece as you go. **Sharklets:** glue S1 + S2 at x = 500 mm, then the blade, as in section 3.

### Balance with the 2 h set
The 83 g of extra flanges sit at x ≈ 369 mm, behind the CG, so the 2 h aircraft is more tail-heavy:

| Pack (centre at x = 146 mm) | CG | Static margin | AUW | Nose ballast for 8 % margin |
|---|---|---|---|---|
| 4S 6000 (600 g) | 264.6 mm | 8.3 % | 1.28 kg | none |
| 4S 5000 (520 g) | 272.5 mm | 6.1 % | 1.20 kg | **≈ 45 g** |
| 4S 4500 (470 g) | 278.0 mm | 4.6 % | 1.15 kg | ≈ 75 g |
| 4S 4000 (430 g) | 282.7 mm | 3.3 % | 1.11 kg | ≈ 100 g, not recommended |

- With a 4S 5000, put about **45 g of lead shot + epoxy** in the nose compartment. That brings the CG to 261–264 mm.
- Or fly a heavier pack, up to 150 × 48 × 36 mm.
- Always check the balance on your fingertips (section 3, step 15).

---

## 7. Bambu Lab set: biggest pieces (`abs_asa_bambu/`)

This set is for a **Bambu Lab X1 / X1C / P1S** (256 × 256 mm plate; Bambu Studio allows 250 mm of print height, so C3 at 248 mm fits with 2 mm to spare). The pieces are as big as that bed allows, there is no print-time limit, **no piece needs support**, and every joint has a glue flange on both faces. The airframe and all its features are the same as the 7.5 h ABS/ASA set (section 1). Only the cuts are different.

### Pieces (17 printed parts, 2 plates)

| Part | x range (mm) | Stands on | Height |
|---|---|---|---|
| C1 nose / camera + VTX mount (Ascent Lite) | 18–92 | lens face (nose down) | 74 mm |
| C2 battery bay | 92–300 | rear face x = 300 (nose up) | 208 mm |
| C3 avionics + tail + nacelles | 300–548 | front face x = 300 | 248 mm |
| R1 / L1 outer front | 245–425 | rear face x = 425 | 180 mm |
| R2 / L2 outer rear | 425–590 | front face x = 425 | 165 mm |
| Sharklet root R / L | 425–591 | front face | 166 mm |
| Sharklet blade R / L | – | split face, spine up | 50 mm |
| Elevon R / L | – | inboard end | 96 mm |
| Hatch front (with nose hook) / rear | 70–272 / 272–360 | split face x = 272 | 202 / 88 mm |
| Motor plate (M3) × 2 | – | motor face | 4 mm |

- The centre body (x 18–548 mm, 530 mm long; the nose face is at x = 18 mm on this set so the 14 mm Ascent Lite camera fits, which makes the aircraft 6 mm shorter than the Prusa sets) needs at least three pieces on a 256 mm bed. The outer panels (x 245–590 mm) need two each.
- Joints and their glue flanges: x = 92 mm (879 / 882 mm² on the two faces), x = 300 mm (1,760 / 1,765 mm²), x = 425 mm on each panel (1,107 / 988 mm²). The y = ±110 mm wing-root rings and the sharklet joints are unchanged.
- **Support check** (`abs_asa_bambu/printcheck_report.txt`): no supports needed. The worst spots are a few 1–2 mm bridges, the same as in the other sets.
- **One piece each:** every one of the 17 STLs is a single connected solid with nothing loose. The only spots that start in mid-air are the points of a few 45° cones (each under 0.25 mm², which the slicer prints as a dot that the 45° walls grow from).
- **If Bambu Studio offers to repair a model** ("non-manifold edges"), accept it. Some parts have places where two faces touch along a line, at the sharklets' thin trailing edges for example. The repair doesn't change the shape.
- Weight: about 339 g printed, the lightest set, because it has the fewest joints.
- **Built-in strength fixes** (from the flight loads check): C2 and C3 have a double-thickness skin (0.9 mm) for the 20 mm next to their x = 300 mm glue joint, so the joint takes a hard landing about 1.5 times better; it adds about 6 g near the balance point and prints with the normal 1-wall settings, no modifier needed. The front hatch has a hook under its nose that holds its front edge down at speed.

### Printing on the Bambu
- `print_jobs/abs_asa_bambu/job_01.3mf` and `job_02.3mf` hold everything on two plates. Each plate has a layout sheet (`job_NN.png`, `bed_layouts.pdf`). The plates keep clear of Bambu's 18 × 28 mm no-print corner at the front left and 2 mm from every plate edge, brims included. Don't press Arrange or Auto-orient after loading them.
- Alternatively, load the single STLs from `abs_asa_bambu/stl/` and plate them yourself. **Keep each part standing as exported (z = 0 is the glue face)**. Don't let the slicer auto-orient them, and turn supports **off**.
- **Material:** ABS/ASA hybrid in an enclosed printer (X1C or P1S, door and lid closed). Use 0.2 mm layers, **1 wall** (Arachne), 10 % gyroid, 3 top and 3 bottom layers, and a 100 °C textured PEI plate with glue stick.
- **Tall thin parts** (C2 is 208 mm, C3 248 mm): use a 10 mm brim, outer wall ≤ 60 mm/s, and reduced acceleration on the outer wall. Keep the aux fan off. At full Bambu speed a 0.45 mm wall that tall can wobble.
- Print plate 2 first: it is the shorter plate and has C1, the motor plates and the sharklets, so you can test-fit the camera, VTX and the 3 mm tubes and check the shrinkage before the big plate.
- If one plate failing would hurt, print C2 and C3 on their own plates. The single STLs make that easy.
- G-code isn't included: slice the 3MF or STLs in Bambu Studio for your exact printer, nozzle and filament.

### Assembly changes (follow section 3, with these differences)
1. Glue C1 + C2 at x = 92 mm, then C2 + C3 at x = 300 mm, on a flat surface.
2. **Camera and VTX (Ascent Lite) go in C1, before gluing C1 + C2.** Slide the camera into its pocket from behind, lens flush with the nose face, and clamp it with an M2 × 8 self-tapper up through the belly hole at x = 28 mm. Plug in the 90 mm cable, then screw the VTX to the four posts behind the camera block (4 × M2 × 6). Run the antenna up through the 6 mm hole at x = 58 mm. Run the VTX power lead aft along the bay floor to the FC.
3. The battery strap runs under the battery floor at x = 105 and 205 mm (C2).
4. **Main spars:** the bore runs from C2 into C3 (x 280–351 mm) across the x = 300 joint. Glue C2 + C3 first, then epoxy in the spars.
5. Outer panels: glue R1 + R2 and L1 + L2 at x = 425 mm, then fit them as in section 3. Sharklets, elevons and motors are as in section 3.
6. **Hatch:** glue H1 + H2 at x = 272 mm into one piece. The front hatch has a small hook under its nose that slides 2 mm under the hull's hatch ledge, so the front edge can't lift into the airflow at speed. To fit it, hold the rear about 20 mm up, set the hatch about 2.5 mm back from the front of the opening, slide it forward until it stops, then press the rear down onto the magnets. To remove it, lift the rear first and slide it back.

### Balance with the Bambu set
| Pack (centre at x = 146 mm) | CG | Static margin | AUW | Nose ballast for 8 % margin |
|---|---|---|---|---|
| 4S 6000 (600 g) | 257.2 mm | 10.3 % | 1.16 kg | none |
| 4S 5000 (520 g) | 265.4 mm | 8.0 % | 1.08 kg | none |
| 4S 4500 (470 g) | 271.2 mm | 6.4 % | 1.03 kg | ≈ 30 g |
| 4S 4000 (430 g) | 276.3 mm | 5.1 % | 0.99 kg | ≈ 55 g |

With the Ascent Lite kit (camera ≈ 5 g with cable, VTX + antenna ≈ 10 g, my estimates) and the strength fixes. On the aircraft, the target CG (x = 261 mm) is **243 mm behind the flat nose face**.
