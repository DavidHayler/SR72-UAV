# SR-72 Lifting-Body UAV: build guide

**Printer:** Bambu Lab X1 / X1C / P1S (256 × 256 mm plate, 250 mm print height). **Material:** ABS/ASA hybrid. **Parts:** 17 STLs in `abs_asa_bambu/stl/`, or two ready plates in `print_jobs/abs_asa_bambu/`. No part needs support (supports off). This is checked with a copy of Bambu Studio's own support-detection rules.

Positions in this guide are measured from the design nose tip (x, aft) and the centreline (y, outboard). The printed nose is cut off flat for the camera, so **the flat nose face is at x = 18 mm**. On the real aircraft, measure from the nose face and subtract 18: the target CG at x = 261 mm is **243 mm behind the nose face**.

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

### Camera and VTX: Walksnail Ascent Lite kit
The nose is built for the **Walksnail Ascent Lite kit** (WN13-4S09B, for Walksnail Ascent goggles).

| Item | Value | How the nose takes it |
|---|---|---|
| Camera | 12 × 14 × 15 mm | Square pocket 14.7 × 14.7 mm from the nose face back to x = 40.5 mm. It fits the camera either way up. Slide the camera in from behind until the lens is flush with the nose face (x = 18 mm). Lens axis 6 mm above the wing-tip chord line. |
| Camera fixing | – | One M2 × 8 self-tapping screw up through the hole in the belly at x = 28 mm, clamping the camera against the top of the pocket. A dab of hot glue or foam tape on the 12 mm sides stops it rattling. |
| VTX | 30.5 × 30.5 × 3.5 mm, ~6 g | Four 5 mm posts, 8 mm long, on the back face of the solid nose block (x 40.5–48.5 mm). The VTX board sits at x 48.5–52 mm, standing upright, centred on the lens axis. |
| VTX mounting | 25 × 25 mm, M2 | 1.6 mm pilot holes in the posts: use 4 × M2 × 6 self-tappers (or the kit's M2 screws, which cut their own thread in ABS/ASA). |
| Camera cable | 90 mm | The cable leaves the back of the pocket and loops into the VTX through the 8 mm gap between the block and the board. The path is about 30 mm, so there is plenty of slack. |
| Antenna | – | 6 mm hole on the top centreline at x = 58 mm, just ahead of the hatch. Run the antenna up through it, or tape it flat inside the nose if it is very short. |

I couldn't check these against a physical Ascent Lite. Print plate 2 first: it has C1, so you can test-fit the camera and VTX before the big plate. The deck in C2 at x ≈ 247 mm and the small trough behind the VTX are left over from earlier layouts. Leave both empty.

### Battery: no nose weight needed
The bay takes one pack up to **150 × 48 × 36 mm** (length × width × height). It sits on three rails, pushed fully forward against the front stop at x = 71 mm (the front of the pack slides under the nose skin), so the pack centre is at x = 146 mm. The strap runs through two tunnels under the battery floor at x = 112 and 205 mm.

The pack is the weight that balances the aircraft. Choose it by **weight**, not only by capacity:

| Pack weight | Result |
|---|---|
| **500–600 g** (typical soft-case 4S 5000, or a 4S 6000 that fits) | **Balances with no nose weight.** CG 256–266 mm. |
| 450–500 g | Flies without nose weight, but the CG is 266–272 mm, at the tail-heavy end of the safe range. |
| under 450 g (most 4S 4000 and smaller) | Too light: it would need nose weight. **Don't use one.** |

- This assumes the two **ESCs sit beside the front of the battery** (section 3, step 12), not further back.
- Check the pack's length **including** the wire exit and its height **including** the balance lead. Many hard-case 4S 5000 car packs are 48–50 mm tall and won't fit. Choose a soft-case drone or plane pack.
- The hatch opening is 60 mm wide from x = 100 to 330 mm, with pointed ends. Lower the pack in through the opening, slide it forward until it stops, then settle the rear onto the rails.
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

---

## 2. Printing

### The parts (17, on 2 plates)

| Part | x range (mm) | Stands on | Height |
|---|---|---|---|
| C1 nose / camera + VTX mount | 18–92 | lens face (nose down) | 74 mm |
| C2 battery bay | 92–300 | rear face x = 300 (nose up) | 208 mm |
| C3 avionics + tail + motor pods | 300–548 | front face x = 300 | 248 mm |
| R1 / L1 outer front | 245–425 | rear face x = 425 | 180 mm |
| R2 / L2 outer rear | 425–590 | front face x = 425 | 165 mm |
| Sharklet root R / L | 425–591 | front face | 166 mm |
| Sharklet blade R / L | – | split face, spine up | 50 mm |
| Elevon R / L | – | inboard end | 96 mm |
| Hatch front (with nose hook) / rear | 70–272 / 272–360 | split face x = 272 | 202 / 88 mm |
| Motor plate × 2 (M3 16×16/16×19; an M2 12×12/16×16 version is also in the folder for small motors) | – | motor face | 4 mm |

- **Plate 1** (`job_01.3mf`, about 245 g): C2, C3, L1, R1, L2, hatch front, hatch rear.
- **Plate 2** (`job_02.3mf`, about 99 g): R2, C1, both sharklet blades, both elevons, both sharklet roots, 2 motor plates.
- About **344 g** of filament in parts; allow 5–10 % more for brims and purge, so one 1 kg spool is plenty.
- **Glue flanges on both faces of every joint:** x = 92 mm (879 / 882 mm²), x = 300 mm (1,760 / 1,765 mm²) and x = 425 mm on each panel (1,107 / 988 mm²). The face a piece stands on gets a flat flange. The top face gets a flange that is its own gusset: it is built up layer by layer, each layer reaching at most 0.08 mm per 0.1 mm past the one below (about 39° from vertical), so nothing under it hangs. Where the skin already leans inwards (the front of C2, which prints nose up) the flange simply comes out thinner rather than overhanging, and under the hatch, where the skin is cut away, there is no flange.
- **Bambu support check** (`abs_asa_bambu/bambu_support_report.txt`, script `tools/bambu_support_check.py`): every part is sliced into 0.2 mm layers and run through the same overhang rules Bambu Studio uses for tree (auto) supports, copied from its source code, at your 30° threshold. Those rules:
    - Bambu adds 1° to the threshold, so any surface flatter than 31° counts.
    - It skips anything thinner than one 0.42 mm line, then drops small overhangs.
    - It always supports "sharp tails" (islands that start in mid-air).
    - It prints bridges up to 10 mm without support.
  Result: **no part needs support.** The only area flagged is a 4.2 mm bridge across the top of each elevon, under the 10 mm limit. (`printcheck_report.txt` is the older, stricter check and shows the same few 1–2 mm bridges.)
- **Support-free details (31 Dec 2026):** every feature that used to need support in a slicer at a 30° threshold now has a 45° (or steeper) underside:
    - lattice ribs stop short of the rounded leading edge, and every rib end (at the leading edge, the hatch opening, the hatch magnets and joint gaps) tapers out at 45° instead of ending square;
    - round holes and bosses that lie across the print direction are teardrops pointing up: hatch magnets, motor-wire exits, the VTX antenna hole and the FC/VTX deck mounting holes;
    - the battery-strap tunnels have pointed ends and the FC/VTX deck plates have 45° chamfered ends;
    - the 3 mm rear carbon-tube sleeves used to start in mid-air in C3 (52 mm above the bed). A tapered foot now carries each sleeve down to the x = 300 mm bed face. The 6 mm main spar sleeve already runs to the bed face or ends at the top in every part.
  If you downloaded the STLs before then, download them all again. Supports seen on the old files (under the top flange of C2, along the leading edge and lip of L1/R1, inside C3) are fixed in these.
- **Bambu-rule fixes (1 Jan 2027):** these spots passed a generic 45° check but would still have got supports from Bambu's sharp-tail rule:
    - **Motor firewall (C3, both pods):** the block's pyramid points forward into the pod, which is downward as C3 prints. The 10 mm shaft hole used to run 20 mm deep and cut the point into four loose tips inside the closed pod. The hole is now 13 mm deep, which still clears the motor shaft and circlip, and a 45° strut carries the pyramid's point down to the pod's lower wall. The screw holes are unchanged.
    - **VTX deck (C2):** its rear end prints lowest and was a knife edge 5 mm above the webs. The chamfer is flipped, and seven 45° fins carry the edge, leaving 5 mm bridges between them.
    - **FC deck wiring hole:** now a diamond, pointed both ways, because it straddles the C2/C3 joint.
    - **Sharklet roots:** the carbon-tube sleeve's inner end hung 5 mm off the wall. A tapered strut now carries on down the tube line into the skin.
    - **L2 / R2:** the hinge wall now runs 1 mm past each end of the elevon cut-out, and a small 45° brace near the tip carries a wall that started in mid-air.
    - **Hatch edges (C2, C3):** a few scraps thinner than one printed line (about 1 mm³ each), which the printer couldn't lay down anyway, are removed.
  **Download C2, C3, L2, R2, both sharklet roots and both plate files again.** This adds 2 g in all, and the balance point moves 1 mm aft.
- **One piece each:** every STL is a single connected solid with nothing loose. The only spots that start in mid-air are the points of a few 45° cones (each under 0.25 mm²), which print as a dot that the 45° walls grow from.
- **Smooth motor pods:** the pods fair into the body with no steps or facets. Up to 31 Dec 2026 the inboard side of each pod had a sawtooth up to 6.6 mm deep; C3 now has a wider blend and a finer surface mesh there, so what's left is under 0.2 mm (less than one layer). If you downloaded C3 before then, download it again.
- **Built-in strength fixes:** C2 and C3 have a double-thickness skin (0.9 mm) for the 20 mm next to the x = 300 mm joint, and the front hatch has a hook under its nose that holds its front edge down at speed.

### Bambu Studio settings
- **Plates:** open `print_jobs/abs_asa_bambu/job_01.3mf` and `job_02.3mf`. Each plate has a layout sheet (`job_NN.png`, `bed_layouts.pdf`). The plates keep clear of Bambu's 18 × 28 mm no-print corner at the front left and 2 mm from every plate edge, brims included. **Don't press Arrange or Auto-orient** after loading them.
- **Use only the files in this repo's `abs_asa_bambu/` folder.** Any file called `C4_tail_nacelles.stl` (or anything from an old `stl/` folder) is from a deleted older set: it has the old sawtooth pods and doesn't fit these parts. Its replacement is `C3_avionics_tail.stl`.
- **Supports off. Check this every time** (Process → Support → Enable support unticked). Bambu Studio's tree supports would fill the hollow wing and body, where you can't get them out, and add about 35 minutes and 10 g on an elevon alone.
- **Or single STLs:** load them from `abs_asa_bambu/stl/` and plate them yourself. **Keep each part standing as exported (z = 0 is the glue face)**, don't auto-orient, and turn supports **off**.
- **If Bambu Studio offers to repair a model** ("non-manifold edges"), accept it. Some parts have places where two faces touch along a line, at the sharklets' thin trailing edges for example. The repair doesn't change the shape.
- **Bambu A1 / A1 mini (open frame):** ABS/ASA warps and splits on the tall parts without an enclosure. Use an enclosure (or a draught-free warm room), or ask before switching material. A 0.2 mm nozzle works but is far slower; the set is designed for a 0.4 mm nozzle with 0.2 mm layers.
- **Material:** ABS/ASA hybrid in an enclosed printer (X1C or P1S, door and lid closed). 0.2 mm layers, **1 wall** (Arachne), 10 % gyroid, 3 top and 3 bottom layers, supports **off**, 100 °C textured PEI plate with glue stick, aux fan off.
- **Tall thin parts** (C2 208 mm, C3 248 mm): 10 mm brim, outer wall ≤ 60 mm/s, reduced acceleration on the outer wall. At full Bambu speed a 0.45 mm wall that tall can wobble.
- **Print plate 2 first.** It is the shorter plate and has C1, the motor plates and the sharklets, so you can test-fit the camera, VTX and the 3 mm tubes and check the shrinkage before the big plate.
- If one plate failing would hurt, print C2 and C3 on their own plates. The single STLs make that easy.
- G-code isn't included: slice for your exact printer, nozzle and filament. Ventilate the room (ABS/ASA gives off styrene).

### After printing
- Remove brims carefully, especially on the trailing edges.
- Sand every glue face flat on 240-grit paper taped to glass.
- Don't fill or paint the whole airframe: that adds 30–60 g, behind the CG.

---

## 3. Assembly (in order)

Glue: acetone solvent welding (or medium CA + activator) for printed-to-printed joints. **5-minute epoxy** for every carbon tube, the sharklet joints and the motor plates. Dry-fit every step before gluing. Let solvent welds cure 24 h before flying.

1. **Prepare the electronics bench-top first.**
   - Flash and set up the FC.
   - Bind the receiver and set up the Walksnail link.
   - Solder the ESCs, XT60 and power leads.
   - Spin up the motors and check their direction (the props must counter-rotate, top blades moving inboard).
2. **Nose (C1): camera and VTX, before gluing C1 to C2.**
   - Slide the camera into its pocket from behind, lens flush with the nose face. Clamp it with an M2 × 8 self-tapper up through the belly hole at x = 28 mm.
   - Plug in the 90 mm camera cable, then screw the VTX to the four posts behind the camera block (4 × M2 × 6).
   - Run the antenna up through the 6 mm hole at x = 58 mm, and the VTX power lead aft along the bay floor.
3. **Centre body.** On a flat surface, glue C1 + C2 at x = 92 mm, then C2 + C3 at x = 300 mm. Check alignment from above and from the side.
4. **Battery strap.** Thread the 20 mm Velcro strap through the tunnels under the battery floor at x = 112 and 205 mm.
5. **Main spars.** Epoxy a 6 mm × 250 mm tube into each side of the centre body through the y = ±110 mm faces, pushed fully home (about 95 mm sits inside). The bore runs from C2 into C3 across the x = 300 joint, so glue C2 + C3 first.
6. **Servo extensions.** Pull a 300 mm servo extension through each outer panel before gluing: from the servo pocket's diamond hole, through the joint rings, to the y = 110 face. A drinking straw or a piece of stiff wire helps.
7. **Outer panels.**
   - Glue R1 + R2 and L1 + L2 at x = 425 mm.
   - Slide each panel over its main spar, with epoxy on the spar, and glue it to the centre body at y = ±110 mm. Carry the extension into the bay.
8. **Rear spars.** Slide a 3 mm × 261 mm tube in from each wing tip until it bottoms out in C3, with epoxy on the tube. About 8 mm stays proud of the tip face for the sharklet.
9. **Sharklets.**
   - Epoxy an 80 mm × 3 mm **solid carbon rod** into each blade, leaving 14 mm proud of the split face. Then epoxy the blade onto its root.
   - Epoxy each sharklet to the wing tip: rear spar into the root socket, root face to the tip face, the small leading-edge nub on R1/L1 completing the nose, and the 12 mm wrap overlapping the skin.
10. **Elevons.**
    - Lay each elevon in place with the 2.5 mm end gaps. Run hinge tape along the top surface (3M Blenderm or 25 mm clear packing tape), with the elevon held fully down so the tape isn't stretched.
    - Fit a control horn under the elevon on the hardpoint rib at y = 152 mm (pilot holes 1.5 mm for M2 horn screws, or glue a twin horn).
11. **Servos.**
    - Centre each servo electrically, fit the arm pointing straight down, plug in the extension, and tape or hot-glue the servo into its pocket.
    - Connect a 1.2 mm pushrod (about 60 mm, Z-bend at the servo, clevis or EZ-connector at the horn).
    - Tape over the pocket.
12. **Motors and ESCs.**
    - Screw each motor to its motor plate with the motor's own M3 screws from the counterbored side, then screw the plate to the pod's firewall with 4 × M2 × 8 self-tappers.
    - **Put the ESCs beside the front of the battery**, one each side: x 100–130 mm, just outside the pack (y ±25–37 mm), at mid-height, stuck to the inside of the side skin with foam tape. This is part of the balance: it moves the CG about 2 mm forward compared with mounting them further back, so no nose weight is needed.
    - Run the motor wires through the hole under each pod into the wing and forward to the ESCs, with 18 AWG extensions (about 500 mm) twisted together.
13. **Bay.**
    - Mount the FC on the deck under the rear hatch (x ≈ 305 mm, centred on the centreline). It has 30.5 × 30.5 M3 and 25.5 × 25.5 / 20 × 20 M2 holes; boards with other patterns go on foam tape. The deck sits high: its top face is 23 mm under the hatch skin (it used to be 34 mm, down at the floor), so the board itself ends up about 13 mm under the skin (about 24 mm before). With the rear hatch lifted off the board, its plugs and its USB port are right in the 51 mm-wide opening. Turn the board so the USB port faces sideways and plug a cable in without taking anything apart. Keep the stack (soft mounts + board + plugs) under 12 mm tall so it clears the hatch ribs. Cutaway: `docs/fc_access.png`.
    - Fit the receiver and the GPS (on the top skin under the hatch, or on top of C3 behind the hatch).
14. **Hatch.**
    - Press the 8 magnets (5 × 2 mm) into the hull bosses (just outside the battery width, at y = ±26.5 mm) and the hatch bosses with a drop of CA. **Check the polarity:** each hatch magnet must attract its hull magnet.
    - Glue H1 + H2 at x = 272 mm into one piece.
    - The front hatch has a small hook under its nose that slides 2 mm under the hull's hatch ledge. To fit it, hold the rear about 20 mm up, set the hatch about 2.5 mm back from the front of the opening, slide it forward until it stops, then press the rear down onto the magnets. To remove it, lift the rear first and slide it back.
15. **Balance.**
    - Mark the CG on the underside, ±60 mm either side of the centreline, **243 mm behind the flat nose face** (x = 261 mm).
    - With the pack fully forward, the aircraft should balance level on your fingertips between **237 and 254 mm behind the nose face** (x = 255–272 mm).
    - Expected (camera ≈ 5 g with cable and VTX + antenna ≈ 10 g are my estimates):

| Pack | CG behind nose face (x) | Static margin | All-up weight |
|---|---|---|---|
| 600 g (4S 6000) | 238 mm (256) | 10.6 % | 1.16 kg |
| 520 g (4S 5000) | 246 mm (264) | 8.4 % | 1.08 kg |
| 500 g | 248 mm (266) | 7.8 % | 1.06 kg |
| 470 g | 252 mm (270) | 6.9 % | 1.03 kg |
| 430 g (4S 4000) | 257 mm (275), too far back | 5.5 % | 0.99 kg |

If it balances further back than 254 mm behind the nose face, it is tail-heavy: use a heavier pack rather than adding weight.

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

Wing FCs vary in size and mounting holes. If yours doesn't match the deck in C3, tell me the model and I'll add its exact pattern.

---

## 5. First flight
- **Check the CG twice.** A tail-heavy flying wing is unflyable.
- **Launch:** use ANGLE mode with auto launch (or a firm overhand throw at 60–70 % throttle, nose 10° up). Expect a stall around 13 m/s at 1.08 kg.
- **Autotune:** run it in the first calm flight.
- **Landing:** belly-land with the motors stopped (enable motor stop), on grass where you can. The props sweep below the belly, so the 4 mm motor plates are the cheap part that breaks first: print spares. A strip of clear tape on the belly protects the thin skin when it slides.
- **Fast passes:** at 200 km/h every 72° a second of pitch rate is 8 g, the design limit, and the wing could pull far more. Keep the INAV pitch rate around 70–80° a second for fast flying, or fly fast passes in a stabilised mode.
- **Flutter check:** with the servos powered and centred, each elevon trailing edge should move less than 0.5 mm by hand. Build up speed in steps (about 150, 170, 190 km/h) and listen for a buzz; at the first buzz, throttle back and land, then stiffen the linkage.

---
