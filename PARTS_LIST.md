# SR-72 Lifting-Body UAV: parts list

Quantities are for one aircraft. "Where to buy" names typical retailers that stock the part; prices and stock change, so compare. Model names are suggestions; the **spec column is what matters**.

## Printed parts (21)

| Part | Qty | ABS/ASA set | LW-PLA set |
|---|---|---|---|
| C1 nose / camera; C2a + C2b battery bay; C3a + C3b + C3c avionics bay; C4 tail + motor pods | 1 each | `abs_asa/stl/` | `stl/` |
| R1, R2, L1, L2 outer wing panels | 1 each | 〃 | 〃 |
| E_elevon R / L | 1 each | 〃 | 〃 |
| H1 hatch front, H2 hatch rear | 1 each | 〃 | 〃 |
| S_sharklet_root R / L, T_sharklet_blade R / L | 1 each | 〃 | 〃 |
| M_motor_plate (M3 16×16/16×19, or the M2 12×12/16×16 variant for small motors) | 2 | 〃 (ABS/ASA) | PLA or PETG |

## Filament

| Item | Need | Spec | Where to buy |
|---|---|---|---|
| ABS/ASA hybrid (ABS/ASA set) | 331 g / 129 m incl. brims, so **1 × 1 kg spool** | 1.75 mm | Prusa Store (Prusament ASA is the closest Prusa profile), Polymaker, Fillamentum, local stockists |
| LW-PLA (LW-PLA set) | 252 g / 84 m incl. brims, so **1 × 0.75–1 kg spool** | 1.75 mm, active-foaming LW-PLA | colorFabb LW-PLA, Polymaker PolyLite LW-PLA; Amazon or 3D-printing stores |
| PLA or PETG (LW-PLA set motor plates) | ~5 g | 1.75 mm | any |

## Carbon and hardware

| Item | Qty | Spec | Where to buy |
|---|---|---|---|
| Carbon tube, main spars | 2 × 250 mm (one 500 mm length) | **6 mm OD** (e.g. 6 × 4 mm), pultruded or roll-wrapped | Easy Composites, Rock West Composites, HobbyKing, Amazon |
| Carbon tube, rear spars + sharklets | 2 × 261 mm + 2 × 80 mm (one 1 m length) | **3 mm OD** (e.g. 3 × 2 mm) | same |
| Neodymium disc magnets | 8 | 5 × 2 mm, N42–N52 | first4magnets, K&J Magnetics, Amazon |
| Self-tapping screws | 8 | M2 × 8 (motor plate to firewall) | Amazon or FPV shops (assorted M2 kit) |
| Camera screws | 2 | M2 × 5–6 (usually supplied with the camera) | with camera |
| FC standoffs / screws | 1 set | M3 nylon standoffs + screws (usually supplied with the FC) | with FC |
| Battery strap | 1 | 20 mm Velcro strap, 250 mm, plus adhesive Velcro patch | FPV shops |
| Hinge tape | 1 roll | 3M Blenderm 25 mm, or clear packing tape | pharmacies (Blenderm), stationers |
| Pushrods | 2 | 1.2 mm steel, ~100 mm (cut to ~60 mm), with Z-bend or EZ-connector + clevis | HobbyKing, RC model shops |
| Control horns | 2 | small 2-hole screw-on or twin glue-in horns, M2 | HobbyKing, RC model shops |
| Servo extensions | 2 | 300 mm, JR/Futaba | FPV and RC shops |
| Adhesives | 1 each | thin + medium CA and activator, 5-minute epoxy, acetone (ABS/ASA solvent welding) | hardware and hobby shops |

## Electronics

| Item | Qty | Spec | Example models | Where to buy |
|---|---|---|---|---|
| Motors | 2 | 2207 / 2306, **2400–2550 KV on 4S**, 16×16 M3 mount | iFlight XING2 2207 2450KV, EMAX ECO II 2207 2400KV, T-Motor Velox V2207 | GetFPV, RaceDayQuads, Pyrodrone (US); Unmanned Tech (UK); Banggood or AliExpress official stores |
| Propellers | 2 + spares (1 CW, 1 CCW) | 5.1 × 4.6 tri-blade (baseline) or 5 × 5.5 two-blade (faster) | HQProp, Gemfan, DAL | same |
| ESCs | 2 | 35 A single ESC, BLHeli_32 or AM32, 4S | any 35 A single | same |
| Flight controller | 1 | wing FC for INAV / ArduPilot | Matek F405-WTE, Matek H743-WING V3, SpeedyBee F405 WING | Matek official store, GetFPV, RaceDayQuads, Unmanned Tech |
| GPS + compass (recommended) | 1 | M10 GPS with QMC5883 compass | Matek M10Q-5883, BN-880 class | same |
| Receiver | 1 | ExpressLRS 2.4 GHz | RadioMaster RP1/RP3, BetaFPV ELRS Nano | same |
| Digital video, Bambu set | 1 | **Walksnail Ascent Lite kit** WN13-4S09B (camera + VTX + antenna), for Walksnail Ascent goggles. Make sure the listing includes the camera. | Walksnail Ascent Lite Kit | Caddx/Walksnail official store (incl. AliExpress), RaceDayQuads, Pyrodrone |
| Digital video, Prusa sets | 1 | Walksnail Avatar HD Pro Kit (camera + VTX + antenna) | Walksnail Avatar HD Pro Kit / V2 Kit | Caddx/Walksnail official store, GetFPV, RaceDayQuads |
| Long camera cable (Prusa ABS/ASA sets with the Pro kit only) | 1 | Walksnail camera coax cable **≥ 230 mm** | Walksnail spare cables | same |
| Servos | 2 | metal-gear 9 g, body ≤ 24 × 12.5 × 24.5 mm, ≥ 2.5 kg·cm | slim wing servos rated 2.5 kg·cm or more (check the datasheet) | HobbyKing, Banggood, RC model shops |
| Battery | 1 (+ spares) | **4S 4000–5000 mAh LiPo, ≤ 150 × 48 × 36 mm**, 430–520 g, ≥ 25C | Tattu, CNHL, GNB, Turnigy (check the dimensions) | FPV shops, HobbyKing |
| Battery connector | 1 | XT60 + 12–14 AWG silicone wire | | FPV shops |
| Motor wire extensions | 6 | 18 AWG silicone, ~350 mm (ABS/ASA set, ESCs forward) | | FPV shops |

## Tools
Soldering iron, hex drivers (1.5/2 mm), side cutters, 240-grit sandpaper and a glass plate, a small file, a fine-tooth saw or Dremel cut-off wheel for the carbon tubes (wear a mask), and Z-bend pliers (optional).
