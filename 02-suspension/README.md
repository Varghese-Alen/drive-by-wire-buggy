# 2. Suspension

Front: double A-arm. Rear: H-arm with a single upper link. All four corners use the same air shock.

| Front | Rear |
|---|---|
| ![Front A-arms](../media/front_suspension.webp) | ![Rear H-arm](../media/rear_suspension.webp) |

## What was analysed

This study stands in for Lotus Shark, using ANSYS and MATLAB.

| Lotus function | Done here with | File |
|---|---|---|
| Hardpoints and kinematic curves | MATLAB linkage solver | `analysis/kinematics.m` |
| Steering geometry | MATLAB | `data/curves_steer.csv` |
| Compliance with bushes (K&C) | ANSYS corner model: flexible arms, bushes and joints | `analysis/corner_apdl.py` |
| Bush choice study | ANSYS, three bush types | `data/compliance.csv` |
| Build error sensitivity | MATLAB, every point moved 3 mm | `data/hardpoint_sensitivity.csv` |
| Ride and roll | MATLAB half-car model | `analysis/ride_roll.m` |
| Arm strength | ANSYS beams, five load cases per axle | `data/arm_stress.csv` |
| Knuckle and upright strength | ANSYS solid model | `data/knuckle_upright_stress.csv` |

**Checked two ways.** A separate ANSYS large-motion model matches the MATLAB camber and toe curves within 0.003 degrees. A separate MATLAB stiffness solver matches ANSYS compliance steer within 5% in seven of eight cases. The eighth, front braking, differs by 18%.

## Suspension points

Millimetres, left side. x forward from the rear axle, y left from centre, z up from the ground. Mirror y for the right.

| Front point | x | y | z | | Rear point | x | y | z |
|---|---|---|---|---|---|---|---|---|
| Lower arm, front pivot | 1580 | 195 | 305 | | H-arm, front pivot | 170 | 262 | 290 |
| Lower arm, rear pivot | 1330 | 195 | 305 | | H-arm, rear pivot | -170 | 262 | 290 |
| Lower ball joint | 1461.6 | 541.9 | 205 | | H-arm, outer front | 65 | 535 | 205 |
| Upper arm, front pivot | 1545 | 215 | 470.7 | | H-arm, outer rear | -65 | 535 | 205 |
| Upper arm, rear pivot | 1330 | 215 | 470.7 | | Upper link, inner | -20 | 255 | 446.5 |
| Upper ball joint | 1429.8 | 507.6 | 385 | | Upper link, outer | -20 | 535 | 370 |
| Tie rod, inner | 1539.8 | 208.1 | 391.8 | | Shock, lower | 95 | 473.9 | 255.4 |
| Tie rod, outer | 1539.8 | 523.8 | 300 | | Shock, upper | 95 | 311 | 588 |
| Shock, lower | 1440 | 457.5 | 430.9 | | Wheel centre | 0 | 609.6 | 285 |
| Shock, upper | 1440 | 264 | 744 | | | | | |
| Wheel centre | 1447.8 | 635 | 285 | | | | | |

## Results

| At ride height | Front | Rear |
|---|---|---|
| Camber | -2.0 deg | -1.5 deg |
| Camber over -75 to +100 mm travel | -2.90 to -2.00 | -0.28 to -2.61 |
| Largest bump steer | 0.004 deg | 0, by layout |
| Caster / kingpin angle / scrub / trail | 10 deg / 10.8 deg / 54 mm / 49.9 mm | |
| Roll centre height | 180 mm | 215 mm |
| Roll centre, full droop to full bump | 297 to 34 mm | 413 to -8 mm |
| Motion ratio, shock to wheel | 0.636 | 0.631 |
| Shock length, bump to droop | 303 to 416 mm | 305 to 417 mm |
| Spring rate at the shock | 10.2 N/mm | 22.3 N/mm |

<!-- chart:camber -->
<!-- chart:rollcentre -->

The chosen shock runs from 299.7 to 419.1 mm, so both ends keep about 3 mm in hand.

Body roll is about 5.1 degrees per g. The nose dips 4.4 degrees in a 0.6 g stop, since the arm pivots are level and give no anti-dive.

### Compliance: how much it flexes per 1 kN at the tyre

| With nylon bushes | Front | Rear |
|---|---|---|
| Toe change, cornering force | -0.080 deg (toe out) | -0.072 deg (toe out) |
| Camber change, cornering force | +0.126 deg | +0.130 deg |
| Wheel moves fore-aft, force at the hub | 0.46 mm | 1.42 mm |
| Toe change, force at the hub | 0.13 deg | 0.25 deg |

Front toe-out on the loaded wheel is the safe direction, because the car runs a little wide. The rear does the same, which works against it, and the two nearly cancel.

<!-- chart:bush -->

**Bush choice:** soft polyurethane doubles front compliance steer (-0.157 against -0.080 deg) and is more than twice as soft sideways. Use nylon or bronze.

### What the analysis changed

The first H-arm had an open bay beside the frame. In a wheel strike it would have yielded.

| Rear H-arm | First design | Final design |
|---|---|---|
| Lowest safety factor in a 3 g wheel strike | **0.30** | 1.55 |
| Fore-aft flex, 1 kN at the hub | 15.4 mm | 1.4 mm |
| Lower boss on the upright | 44 mm | 84 mm |

The fix is braces across both bays, thicker legs and a wider upright boss. The lower shock mounts were also missing, and the first shock positions did not fit any stock shock.

### Strength (lowest safety factor in each load case)

| Part | 3 g bump | 5 g landing | Cornering | 3 g wheel strike | Braking or drive |
|---|---|---|---|---|---|
| Upper A-arm | 3.43 | 2.06 | 8.91 | 4.09 | 6.67 |
| Lower A-arm | 27 | 16 | 39 | 41 | 15 |
| H-arm legs | 2.12 | 1.27 | 5.85 | 2.22 | 2.72 |
| H-arm braces | 2.44 | 1.46 | 6.42 | 1.55 | 2.18 |

Tube yield is taken as 435 MPa. **Welds are not included.** 4130 is weaker beside a weld, so treat 1.27 and 1.46 as thin. The knuckle's lowest value is 4.9, away from the bores. Bearing seats, bolts and fatigue are not checked.

### A hard bump

![Bump response](data/bump_ride.png)
<!-- chart:bump -->

A 100 mm high, 500 mm long bump at 30 km/h uses 98 mm of front travel and gives about 7 g at the body. That reaches the bump stops. A separate Adams model gives 93 mm and 6 g. The tyre, damper and bump stop values are [assumed](../ASSUMPTIONS.md).

## How accurate must the build be?

Moving one point by 3 mm does this:

| Point moved 3 mm in height | Bump steer | Roll centre |
|---|---|---|
| Tie rod, inner or outer | **0.57 to 0.59 deg** | none |
| Upper arm pivots or ball joint | 0.34 deg | 7 mm |
| Lower arm pivots or ball joint | 0.24 to 0.26 deg | 11 to 12 mm |
| Rear H-arm pivots | none | 13 to 14 mm |

Weld the arm pivots on a jig to ±1 mm, and put shims under the rack.

## Build steps

1. Make one jig plate each for the A-arms and the H-arm. Drill the pivot and ball joint holes in one setup.
2. Cope the tubes, deburr them, and clean 25 mm back from each joint.
3. Tack every joint, check on the jig, then weld in short runs on alternate sides.
4. Weld the shock clevis last, with a dummy shock bolt in place.
5. Ream the pivots after welding and press in the bushes.
6. Bolt up without shocks. Move each wheel through full travel by hand and check clearance. The closest gap in the model is 4.6 mm, between the front shock body and the side tube.
7. Set camber with the rear link, toe with the tie rods, then shim the rack.
8. Fit the shocks and set the air pressure so the car sits at 285 mm hub height with the driver in.
