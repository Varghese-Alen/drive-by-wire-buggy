# Parts

Two lists, kept apart. There are no prices, because they depend on the seller and the workshop.

# A. Parts to make

Files are in `cad/parts/<process>/`. STEP for machining, STL for viewing, DXF for flat cutting, all 1:1 in millimetres.

## CNC milling

| Part | Qty | Material | Stock | What matters | Finish |
|---|---|---|---|---|---|
| Front knuckle | 2 | 7075-T6 | block 150 x 90 x 155 mm | Bearing pockets and stub axle bore H7. Ball joint seats 22 mm H7, distance between them ±0.05. Steering arm hole ±0.1 | Deburr, anodise |
| Rear upright | 2 | 7075-T6 | block 95 x 50 x 200 mm | Bearing bore H7. Lower pivot bore square to the bearing bore within 0.05 | Deburr, anodise |
| Gearbox housing | 1 | 6061-T6 | block 310 x 100 x 350 mm | Shaft centres ±0.02, bearing bores H7, motor face flat within 0.05 | Drill, tap M6, seal face |
| Gearbox cover | 1 | 6061-T6 | block 310 x 85 x 310 mm | Dowel to the housing, then bore both together | Seal face |
| Rack housing | 1 | 6061-T6 | block 75 x 370 x 85 mm | Rack bore 26 H8. Pinion axis to rack axis 26.0 ±0.05: this sets the gear play | Shim faces under both feet |
| Ball screw housing | 1 | 6061-T6 | bar 45 x 45 x 165 mm | Bearing bore 28 H7 and rod bore in one setting | Deburr |
| Belt cover | 1 | 6061-T6 | plate 120 x 70 x 25 mm | Clearance to the belt 2 mm all round | Deburr |
| Brake pedal | 1 | 6061-T6 | plate 255 x 70 x 22 mm | Pivot to push rod 45 mm, pivot to pad 217 mm, ±0.1 | No sharp edge near the foot |
| Accelerator pedal | 1 | 6061-T6 | plate 255 x 70 x 22 mm | As the brake pedal, with two sensors | Return spring, two of them |

## Lathe

| Part | Qty | Material | Stock | What matters | Finish |
|---|---|---|---|---|---|
| Front stub axle | 2 | EN24 or 4340, quenched and tempered | 35 mm bar, 140 mm | Bearing seats 20 k6, runout 0.02, radius at the shoulder at least 1 mm | Check for cracks after heat treatment |
| Front hub | 2 | 7075-T6 | 140 mm bar, 55 mm | Two bearing bores 42 N7, bored in one setting. 4 studs on 110 mm | Then drill on the mill |
| Rear hub | 2 | EN24 or 4340 | 140 mm bar, 75 mm | Bearing seat k6, spline to suit the half shaft bought | Spline broached or shaped |
| Lower steering shaft | 1 | EN8, 19 mm bar | 19 mm bar, 480 mm | Pinion seat 16 h6 with key | Deburr |
| Upper steering tube | 1 | Steel tube 22 x 3 mm | 290 mm | Clutch seat 22 h6 with 4 mm keyway | Deburr |
| Tie rod | 2 | AISI 4130 tube 16 x 2.5 mm | 330 mm | Left thread one end, right thread the other | Zinc plate |
| Push tube | 1 | Steel tube 24 x 3 mm | 105 mm | Outside h8 and smooth where the seal runs | Hard chrome or polish |
| Push link | 1 | EN8, 12 mm bar | 110 mm | Ball end 18 mm | Deburr |
| Pulley bearing sleeve | 1 | EN8 | 28 mm bar, 25 mm | Outside 25 k6, bore 22 H7 | Deburr |

## Gear cutting

| Part | Qty | Material | Stock | What matters | Finish |
|---|---|---|---|---|---|
| Input gear, 20 teeth | 1 | 20MnCr5 | 60 mm bar, 30 mm | Module 2.5, 20 deg, 24 wide. DIN 7 or better | Case harden 58-62 HRC, grind the bore |
| Middle gear, 64 teeth | 1 | 20MnCr5 | 170 mm disc, 25 mm | Module 2.5, 22 wide, keyed to the middle shaft | Case harden |
| Middle shaft with 20 teeth | 1 | 20MnCr5 | 60 mm bar, 95 mm | Teeth cut in one piece with the shaft. Bearing seats k6 | Case harden, grind seats |
| Output gear, 64 teeth | 1 | 20MnCr5 | 170 mm disc, 35 mm | Module 2.5, 30 wide, carries 460 Nm | Case harden |
| Output shaft | 1 | EN24 | 45 mm bar, 205 mm | Hollow, splined ends for the half shafts, 40 mm seat for the brake disc hub | Temper |
| Input shaft | 1 | EN24 | 25 mm bar, 70 mm | Spline or key to suit the motor bought | Temper |
| Steering pinion | 1 | EN24 | 50 mm bar, 30 mm | Module 2, 20 teeth, 20 deg | Nitride |
| Steering rack | 1 | EN24, 25 mm bar | 420 mm | Module 2, 128 mm of teeth, straight within 0.1 | Nitride, polish, thread both ends |
| Steering pulley, 60 teeth | 1 | 6061-T6 | 105 mm bar, 25 mm | HTD 5M, for 15 mm belt. Two 37 mm bearing seats | Can be bought blank and bored |
| Steering pulley, 20 teeth | 1 | Steel | pilot-bored pulley | HTD 5M, bore 14 H7 with key | Can be bought |
| Brake pulley, screw side, 24 teeth | 1 | 6061-T6 | pilot-bored pulley | HTD 5M, bore to suit the screw end | Can be bought |
| Brake pulley, servo side, 24 teeth | 1 | 6061-T6 | pilot-bored pulley | HTD 5M, bore 14 H7 with key | Can be bought |

## Laser or waterjet

| Part | Qty | Material | Stock | What matters | Finish |
|---|---|---|---|---|---|
| Pivot and shock brackets | 36 | AISI 4130 or S355 sheet, 4 mm | 0.4 m2 | Bolt holes 10 mm: the file has 9.8, so ream after welding. Grind the tube notch to fit | Deburr before welding |
| Front brake disc | 2 | 1.4021 stainless or cast iron, 4 mm | sheet | Runout 0.1, faces parallel 0.02 | Surface grind both faces |
| Rear brake disc | 1 | 1.4021 stainless or cast iron, 4 mm | sheet | Runout 0.1, faces parallel 0.02 | Surface grind both faces |
| Slotted brake link | 1 | S355, 5.5 mm | sheet | Slot lets the foot move ahead of the servo | Smooth the slot |
| Rear tow tab | 1 | S355, 8 mm | plate | 25.6 mm hole, weld all round | Weld to the frame |

## Sheet work

| Part | Qty | Material | Stock | What matters | Finish |
|---|---|---|---|---|---|
| Firewall | 1 | Aluminium 5052, 2 mm | 1200 x 860 mm | Seal every edge and cable hole | Rivet to tabs |
| Skid plate | 1 | Aluminium 5052, 3 mm | 750 x 530 mm | Countersunk bolts, heads flush | Bolt on |
| Battery tray | 1 | Aluminium 5052, 4 mm | 430 x 245 mm | Four M8 fixings to the frame, not to the panel | Fold up a 20 mm lip |
| Dashboard | 1 | Aluminium 5052, 2 mm | 380 x 120 mm | Cut-out clears the steering clutch | Bend the lower edge |
| Side panels | 2 | Polypropylene, 2 mm | 810 x 450 mm | Cut by hand from the DXF | P-clips to the tubes |
| Roof panel | 1 | Polypropylene, 5 mm | 640 x 500 mm |  | P-clips to the tubes |

## Tube cutting and coping

| Part | Qty | Material | Stock | What matters | Finish |
|---|---|---|---|---|---|
| Frame tubes 25.4 x 1.25 mm | 24 | AISI 4130 | 14.3 m net | Length ±1 mm, notch fits with under 1 mm gap. 0 of these are bent | Clean 30 mm back before welding |
| Frame tubes 31.75 x 1.65 mm | 17 | AISI 4130 | 12.7 m net | Length ±1 mm, notch fits with under 1 mm gap. 4 of these are bent | Clean 30 mm back before welding |
| Frame tubes 25.4 x 2.11 mm | 14 | AISI 4130 | 6.1 m net | Length ±1 mm, notch fits with under 1 mm gap. 0 of these are bent | Clean 30 mm back before welding |
| Frame tubes 25.4 x 3.05 mm | 6 | AISI 4130 | 2.4 m net | Length ±1 mm, notch fits with under 1 mm gap. 0 of these are bent | Clean 30 mm back before welding |
| Frame tubes 31.75 x 2.41 mm | 2 | AISI 4130 | 2.6 m net | Length ±1 mm, notch fits with under 1 mm gap. 2 of these are bent | Clean 30 mm back before welding |

## Welding

| Part | Qty | Material | Stock | What matters | Finish |
|---|---|---|---|---|---|
| Front lower arm | 2 | AISI 4130 tube 22 x 1.65 mm |  | Weld in a jig. Pivot bores in line within 0.2. Ream after welding | Stress relieve, paint |
| Front upper arm | 2 | AISI 4130 tube 22 x 1.65 mm |  | As the lower arm, with the shock clevis square to the pivots | Stress relieve, paint |
| Rear H-arm | 2 | AISI 4130 tube 25.4 x 3.05 and 22 x 1.65 mm |  | Brace both bays: leave none out | Stress relieve, paint |
| Rear upper link | 2 | AISI 4130 tube 22 x 1.65 mm |  | Left and right threaded ends for camber | Paint |
| Front tow bar | 1 | AISI 4130 tube 25.4 mm |  | Full weld to the frame | Paint |
| Lamp guard | 1 | Steel rod 10 mm |  |  | Paint |
| Frame | 1 | AISI 4130 | 63 tubes | TIG with ER80S-D2. Tack everything on the jig, then weld from the middle outwards | Check 37 rule dimensions again after welding |

## Other

| Part | Qty | Material | Stock | What matters | Finish |
|---|---|---|---|---|---|
| Carrier board for the controller | 1 | Two-layer circuit board |  | Circuit blocks in chapter 7. Layout is not done yet | Coat against damp |
| Sealed computer box | 1 | Cast aluminium box |  | Glands for each cable, heat sink on one wall | Water test before fitting |

# B. Standard parts to buy

## Bearings and joints

| Part | Specification | Qty | Check before buying |
|---|---|---|---|
| Deep groove bearing 6004-2RS | 20 x 42 x 12 mm | 4 | Front hubs, two per wheel |
| Sealed ball bearing, 6006 class | 30 x 55 x 13 mm | 4 | Rear uprights. Confirm against the hub you turn |
| Deep groove bearing 6805-2RS | 25 x 37 x 7 mm | 2 | Steering belt pulley |
| Angular contact bearing 7001 | 12 x 28 x 8 mm | 2 | Ball screw, fitted back to back |
| Gearbox bearings | 25 x 47 mm (2 off) and 35 x 62 mm (2 off) | 4 | Two shafts. Pick the exact series with the shaft drawing |
| Spherical plain bearing GE12 | 12 mm bore, 22 mm outside | 4 | Front ball joints. Highest load 4.3 kN |
| Flanged plain bush, 10 x 12 mm | Nylon-based or bronze, two per pivot | 32 | Arm pivots. Not polyurethane: it doubles compliance steer |
| Rod end, M12 male, high strength | 4 left thread, 4 right thread | 8 | Rear links and tie rods. Ask for the static load rating in writing |

## Suspension and wheels

| Part | Specification | Qty | Check before buying |
|---|---|---|---|
| Air shock, 420 mm eye to eye, 119 mm travel | Adjustable air pressure and damping | 4 | Same on all corners. A used pair must be rebuilt |
| ATV tyre | 23 x 7-10 | 4 | Check the load index: at least 200 kg |
| ATV rim, 10 inch aluminium | 4 studs, 110 mm circle | 4 | Measure the offset before machining the hubs |
| Half shaft with constant velocity joints | From an ATV or a small car, 440 mm between joints | 2 | Must allow 175 mm of wheel travel |

## By-wire actuators

| Part | Specification | Qty | Check before buying |
|---|---|---|---|
| Integrated servo motor, 60 mm frame | 400 W, 48 V, 1.27 Nm rated, 3.8 Nm peak, step and direction input, alarm output | 2 | One for steering, one for the brake. The drive must allow a torque and speed limit |
| Planetary gearbox, 60 mm frame | 10:1, 14 mm shaft, play under 15 arcmin | 1 | Steering |
| Electromagnetic clutch | 24 V, 45 Nm, 22 mm bore, open with no power | 1 | Must release within 15 ms. Measure it |
| Timing belt HTD 375-5M-15 | 75 teeth, 15 mm wide | 1 | Steering, 3:1 |
| Timing belt HTD 240-5M-15 | 48 teeth, 15 mm wide | 1 | Brake, 1:1 |
| Ball screw and nut SFU1610 | 16 mm, 10 mm lead, 175 mm long | 1 | The 10 mm lead is needed for speed |
| Universal joint, 19 mm bore |  | 2 | Steering column. Set them in phase |

## Brakes

| Part | Specification | Qty | Check before buying |
|---|---|---|---|
| Two-piston motorcycle caliper | 4.0 Nm per bar per wheel at the front | 3 | Two front, one inboard rear. Check the piston area |
| Tandem master cylinder | 20.6 mm bore, two circuits, with reservoir | 1 |  |
| Adjustable rear pressure valve | Cuts pressure to 58% or lower | 1 | Do not leave it out: the rear wheels lock first without it |
| Pressure sensor | 0-100 bar, 0.5-4.5 V, M10 x 1 | 2 | One per circuit |
| Steel brake line, hoses, fittings, DOT 4 fluid | 4.75 mm line, 3 flexible hoses | 1 | Set |

## Electric drive

| Part | Specification | Qty | Check before buying |
|---|---|---|---|
| Traction motor | 48 V permanent magnet, 45 Nm peak, 7.5 kW peak | 1 | Must fit 164 mm diameter by 121 mm long |
| Motor controller | 48 V, 200 A, field oriented, 0-5 V throttle, CAN | 1 |  |
| Battery pack with management system | 16 cells LFP, 51.2 V, 60 Ah, 180 A continuous | 1 | Get the discharge rating in writing |
| Contactor, precharge resistor, main fuse | 200 A at 60 V DC, 175 A fuse | 1 | Set. Contactor needs a feedback contact |

## Computers and sensors

| Part | Specification | Qty | Check before buying |
|---|---|---|---|
| Main computer | Jetson class, 60 TOPS or more | 1 | Runs the camera software |
| Low-level controller | Teensy 4.1 | 1 | Runs the safety core |
| Stereo camera | Global shutter, 75 mm base or wider | 1 | A wider base reads distance better |
| Radar, 77 GHz, CAN | 50 m | 1 | Optional |
| GNSS receiver with RTK, and antenna | Centimetre class | 1 |  |
| Inertial sensor | 9 axis, 100 Hz | 1 |  |
| Column angle sensor | Two separate outputs, 0.5-4.5 V, 22 mm bore | 1 | Two outputs are essential |
| Rod position sensor | 50 mm, 0.5-4.5 V | 1 | Brake servo |
| Hall sensor for wheel speed | 5-24 V | 1 | With a 24-tooth ring |

## Wiring

| Part | Specification | Qty | Check before buying |
|---|---|---|---|
| DC converter, 48 V regulated | 600 W, isolated | 1 | Feeds both servos |
| DC converter, 24 V, and 24 to 5 V | 240 W isolated, 5 V 10 A | 1 | Set. Connect before the contactor |
| CAN transceiver, 3.3 V | SN65HVD230 type | 2 |  |
| Kill switch, latching |  | 2 | One in the cockpit, one outside on the right |
| Safety relay, key switch, mode switch | 24 V | 1 | Set |
| Lamps | Blue auto, red traction live, brake, reverse with buzzer | 1 | Set |
| Cable, sealed connectors, fuses, sleeve | 35 mm2 traction, 0.5-2.5 mm2 signal | 1 | Set. Lengths in chapter 7 |

## Cockpit and safety

| Part | Specification | Qty | Check before buying |
|---|---|---|---|
| Bucket seat | Fixed back | 1 |  |
| Harness, 5 point | 50 mm, in date | 1 |  |
| Fire extinguisher | 2 kg dry powder | 2 | One in the car, one with the crew |
| Steering wheel | 270 mm | 1 |  |
| Helmet, neck collar, gloves, boots | Rated gear | 1 | Set, in the size of the driver |

## Fasteners

| Part | Specification | Qty | Check before buying |
|---|---|---|---|
| Bolt M10, class 10.9, plain shank, with all-metal lock nut | About 75 mm. Measure the grip length in CAD | 26 | Arm pivots, links and shocks. No thread inside the bracket |
| Bolt M10, class 10.9, short |  | 20 | Calipers, gearbox and motor mounts |
| Bolts M5, M6 and M8, P-clips, rivets |  | 1 | Assortment |

## Raw material

| Part | Specification | Qty | Check before buying |
|---|---|---|---|
| Tube AISI 4130, 31.75 x 1.65 mm | 16 m | 1 | Ask for the mill certificate |
| Tube AISI 4130, 31.75 x 2.41 mm | 3.5 m | 1 | Rear hoop |
| Tube AISI 4130, 25.4 x 1.25 mm | 18 m | 1 |  |
| Tube AISI 4130, 25.4 x 2.11 mm | 7 m | 1 |  |
| Tube AISI 4130, 25.4 x 3.05 mm | 5 m | 1 | Shock towers and H-arm legs |
| Tube AISI 4130, 22 x 1.65 mm | 14 m | 1 | Arms and links |
