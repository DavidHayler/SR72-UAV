Prusa MK3 · ABS/ASA hybrid · glued modules · no supports
SR-72 Lifting-Body FPV UAV
Twin-pusher blended-wing FPV aircraft in 18 printed parts, shown in its ABS/ASA hybrid layout. The motor pods are part of the skin and flow into the centre body, A350-style sharklets curve up and back to a rounded point, and there is no tail spike. Thin skins carry a geodesic rib lattice, and 3 mm carbon tubes stiffen the wing and sharklets. A 4S 5000 mAh pack balances with no ballast.

607 mm
Length
450 / 517 mm
Span · wing / over sharklets
70 / 90 mm
Height · body / to sharklet tips
14.9 dm²
Wing area
MH78 → S5010
Airfoils
261 mm
CG from nose
1.11 kg
AUW · ABS/ASA · 4S 5000
≈ 190 km/h
Top speed · 4S · 5.1×4.6
drag to orbit · shift-drag or two fingers to pan · scroll or pinch to zoom
View
3/4
Top
Side
Front
Explode modules

Show
Airframe modules
Hatch
X-ray skin
Electronics
CG / NP markers
Key
Centre body C1–C4
Outer wing panels
Elevons
Hatch (magnetic)
Motor plates
Sharklets
Carbon tubes 6 mm · 3 mm
Battery · VTX
FC · ESCs
● CG target 261 mm
○ Neutral point 295 mm
Printed parts
Part	Bed face	Size on bed (mm)	Support
C1 nose / camera	Flat lens face, nose down	84 × 71 × 80	none
C2 battery bay	Rear glue face (x 272)	185 × 156 × 180	none
C3 avionics bay	Front glue face (x 272)	192 × 159 × 180	none
C4 tail + motor pods	Front glue face (x 452)	180 × 151 × 96	none
R1 / L1 outer front	Rear glue face (x 425)	104 × 87 × 180	none
R2 / L2 outer rear	Front glue face (x 425)	103 × 86 × 165	none
Elevons ×2	Inboard end	81 × 68 × 96	none
Hatch front / rear	Split face (x 272)	55 × 45 × 202 · 52 × 44 × 88	none
Sharklet roots ×2	Front face (x 425)	42 × 35 × 166	none
Sharklet blades ×2	Split face, span up	113 × 94 × 50	none
Motor plates ×2	Motor face	Ø39 × 4	none
Checked by slicing every part at 0.2 mm and flagging any layer area not held by the layer below within 45°. Nothing anywhere spans more than 2 mm. The servo pockets are parallelograms whose end walls run parallel to the swept spars, so they need no bridge.

ABS/ASA set: 0.45 mm skins (1 perimeter), 0.6 mm lattice ribs, 4 mm glue flanges, +0.1 mm hole clearance for shrink. Print in an enclosure (35–45 °C) with 0.5–0.7 % shrinkage compensation and an 8–10 mm brim. Glue with acetone or CA, and use epoxy at the spars.

Balance
Pusher motors sit 300 mm behind the CG, and solid ABS/ASA is heavier than foamed LW-PLA. So the battery slides 26 mm further forward, under the nose skin. The VTX sits on a deck behind it and the ESCs either side of it.

Airframe	Battery	Pack centre	CG · static margin	AUW
ABS/ASA	4S 5000 · 520 g	146 mm	266 mm · 7.9 %	1108 g
ABS/ASA	4S 4500 · 470 g	146 mm	272 mm · 6.3 %	1058 g
ABS/ASA	4S 4000 · 430 g	146 mm	277 mm · 5.0 % (add ~50 g ballast)	1018 g
Pack centre is measured from the nose tip; 146 mm is the pack pushed fully forward on the tray. Target CG is 261 mm (9 % static margin). Anything from 255 to 272 mm is flyable. Check by balancing on fingertips under the wing at y = ±60 mm. A 4S 4000 pack needs about 40 g of lead shot in epoxy in the nose ballast compartment (capacity about 60 g).

With the VTX behind the battery, the camera-to-VTX cable must be about 230 mm long. The stock short Walksnail cable will not reach.

Aerodynamics
Centre body: MH78 reflexed root section at 11.5 % thickness (positive Cm0 holds trim on the large body).
Outer wing: S5010 at 9.8 %. It gave the best L/D of twelve flying-wing sections in a NeuralFoil comparison at Re 150k–300k.
Spanwise blend from y 60 to 120 mm, 3° linear washout outboard of the panel joint.
Vortex-lattice: neutral point 295 mm, MAC 374 mm, CLα 1.8 /rad. Trimmed CL 0.19 with elevons neutral at a 9 % static margin.
Cruise about 25 m/s and stall about 13 m/s at 1.09 kg (74 g/dm²). Printed trailing edge 0.8 mm.
Top speed is about 186–197 km/h with 2207 2450KV motors on 4S and 5.1×4.6 tri-blade props. The limit is prop pitch speed, not drag: thrust fades out near 62 m/s. Two-blade 5×5.5 props give about 205–220 km/h on the same motors. 6S at 1950KV with 5×5.5 props gives about 235–255 km/h, which needs stiffer elevons and metal-gear servos.
Lens sits flush in a truncated nose. There is no external camera pod.
Structure
Geodesic skin lattice: diagonal 0.6 mm ribs, 2.5 mm deep at a 36 mm pitch, line the inside of every skin, like the trabecular struts inside a bird's wing bone. Ribs run at ±35° to the chord, which is the print axis, so none overhangs more than 35°.
Compared with a plain 0.6 mm skin, the 0.45 mm ribbed skin is 25 g lighter overall. Panel bending stiffness is 1.8–5.7× higher and the local buckling load about 5.5× higher. Skin shear (torsion) stiffness is about 17 % lower, and the carbon spars carry the main loads.
Truss spar webs: diamond lightening holes elongated along the spar axis, so every roof stays at or below 45°.
3 mm carbon tubes: a rear spar each side, from the centre body out through the tip into a socket in the sharklet root, plus an 80 mm tube in each sharklet that crosses the root/blade joint.
Blended motor pods: compact 35 mm pods, just over a 2207 bell, are part of the skin surface. Each rises out of the wing from 400 mm aft of the nose, and a 38 mm inboard fillet runs into the centre body. The fillet narrows toward the trailing edge, so only the motor-sized pod end is blunt. A solid 45° block closes each pod and doubles as the firewall.
Sharklets: the wing-tip airfoil continues through a 24 mm-radius bend to an 80° cant. On the blade the leading-edge sweep grows from 55° to 75° while the trailing edge sweeps back to 42°, and the chord rounds off elliptically into a point at the rear top, like the A350. Two parts: the hollow root and bend prints chordwise, so the bend lies in every layer, and the solid blade prints standing on its root, so the curved-back tip is a supportable overhang of 42° or less.
Hardware
2 × carbon tube 6 mm OD × 250 mm (main spars, run C3 → outer panels)
2 × carbon tube 3 mm OD × 261 mm (rear spars) and 2 × 3 mm solid carbon rod × 80 mm (sharklets)
2 × 2207 / 2306 motors, 5.1″ props (counter-rotating), 2 × 30–35 A ESC
Motor plates: M3 16×16 + 16×19, or M2 12×12 + 16×16. Each fixes to the firewall with 4 × M2 × 8 self-tapping screws.
Decks take 30.5 × 30.5 (M3), 25.5 × 25.5 and 20 × 20 (M2) stacks
8 × 5 × 2 mm disc magnets (hatch), 2 × 9 g servos (12 mm thick)
2 × M2 screws for the camera, 20 mm Velcro strap for the battery
Long Walksnail camera cable (≈230 mm) to reach the VTX behind the battery
Acetone (solvent weld) or medium CA for the flanges, 5-minute epoxy for spars and motor plates
Print jobs
The ABS/ASA set fits on 3 plates of the 250 × 210 mm MK3 bed, about 339 g in parts. Dark areas are first-layer contact, light areas the outline seen from above, and the bed's front edge is at the bottom of each drawing. Each plate has a ready-placed job_NN.3mf and a printable A4 sheet in print_jobs/abs_asa/.

Job 1
ABS/ASA · tallest 202 mm · ≈ 182 g
1
2
3
4
5
6
7
8
1 C3 avionics bay 180 mm · brim 8
2 C4 tail + nacelles 96 mm · brim 8
3 R2 outer rear R 165 mm · brim 8
4 C1 nose / camera 80 mm · brim 8
5 Hatch front 202 mm · brim 8
6 Sharklet root L 166 mm · brim 8
7 Sharklet root R 166 mm · brim 8
8 Motor plate (M3) 4 mm · brim 3
Job 2
ABS/ASA · tallest 180 mm · ≈ 147 g
1
2
3
4
5
6
7
8
1 C2 battery bay 180 mm · brim 8
2 R1 outer front R 180 mm · brim 8
3 L1 outer front L 180 mm · brim 8
4 L2 outer rear L 165 mm · brim 8
5 Sharklet blade R 50 mm · brim 8
6 Elevon R 96 mm · brim 8
7 Elevon L 96 mm · brim 8
8 Hatch rear 88 mm · brim 8
Job 3
ABS/ASA · tallest 50 mm · ≈ 10 g
1
2
1 Sharklet blade L 50 mm · brim 8
2 Motor plate (M3) 4 mm · brim 3
