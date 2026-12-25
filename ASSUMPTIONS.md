# Assumed measurements

**Nothing in this project was measured on a real car.** No real buggy exists yet. This page lists the numbers that were assumed, the value used, and how to measure the real one.

How to read a number anywhere in this project:

| Kind | Meaning | Trust it? |
|---|---|---|
| Drawn | set in the CAD model, such as wheelbase or tube size | yes, if you build it to the drawing |
| Calculated | worked out from the CAD or a simulation | only as good as the assumed numbers behind it |
| Assumed | a sensible starting value with no test behind it | no. Measure it |

## Measure these first

These change the results most.

| Assumed | Value used | How to measure it | What it changes |
|---|---|---|---|
| Tyre grip | 0.7 driving, 0.8 parked | pull the car sideways with locked wheels, on your ground, with a luggage scale. Grip = pull / weight | lane change speed, stopping distance, steering effort |
| Tyre sideways stiffness | 9 x wheel load, per radian | drive a steady circle and compare steering angle with turn rate | steering feel, slides |
| Tyre springiness | 60 N/mm | load the wheel in steps on a scale and measure how far the hub drops | bump forces |
| Shock damping | front 753, rear 1485 N s/m | ask for a dyno sheet, or have the shock tested | bump travel, body roll speed |
| Shock damping split | 30% softer when squeezed, 30% firmer going back | same dyno test | bump travel |
| Bump stop | starts at 80 mm of wheel travel, 400 N/mm or more | press the stop in a vice with a scale and a ruler | the hardest hits |
| Brake torque | front 4.0, rear 2.3 Nm per bar, each wheel | pressurise the line, then turn the wheel with a torque wrench | which axle locks first |

**Why the shock numbers matter:** in Adams, a much softer bump stop gave 1.6 g at the body over the 100 mm bump, but the wheel went past the shock's travel. The values above give 6.0 g. Nothing else changed.

## Weights

| Assumed | Value used | How to measure it |
|---|---|---|
| Battery | 30 kg | weigh it |
| Motor | 13.5 kg | weigh it |
| Motor controller | 4 kg | weigh it |
| Tyre, each | 5.2 kg | weigh one without the rim |
| Seat | 5.5 kg | weigh it |
| All wiring | 6 kg | weigh the finished loom |
| Driver | 75 kg, and 113 kg with kit for the heavy case | weigh the driver in full kit |
| Driver's balance point | 660 mm ahead of the rear axle, 640 mm above ground | weigh each wheel with and without the driver seated |

Every other weight comes from the drawn shape and the material's density. Welds and paint are not included.

**Whole car:** put a scale under each wheel on flat ground. The model says 112 kg on the front pair and 177 kg on the rear pair, with a 75 kg driver. To find the height of the balance point, raise the rear axle by a known height and weigh the front again. The model says 533 mm.

## Size and position

| Assumed | Value used | How to measure it |
|---|---|---|
| Tyre radius, loaded | 285 mm | ground to hub centre, driver seated, at your tyre pressure |
| Tyre radius, free | 292 mm | half the height of the unloaded tyre |
| Insides of bought motors, gearbox and clutch | typical layout | use the supplier's drawing. Check the shaft, bolt circle and length |
| Seat, battery and motor outline | simple blocks or shapes | measure the real part before welding its mounts |

**Suspension points:** after welding, measure each pivot from the rear axle line, the car's centre line and a flat floor. Compare with the points in [hardpoints.json](02-suspension/data/hardpoints.json). Being 3 mm out in height can change the bump steer.

## Steering, brakes and motor

| Assumed | Value used | How to measure it |
|---|---|---|
| Steering effort, parked | 22.7 Nm at the column, calculated from assumed grip | torque wrench on the column, driver seated |
| Steering losses | 15% in the rack, 13% in gearbox and belt | compare torque in with force out at the rack |
| Steering servo delay | 77 ms | step the command and record the angle sensor |
| Steering servo inertia and torque | 0.00007 kg m2, 3.81 Nm peak | supplier's data sheet |
| Brake delay | 60 ms | step the command and record the pressure sensor |
| Rolling resistance | 5% of weight | pull the car slowly on level ground with a luggage scale |
| Air drag area | 1.1 m2 | time a coast-down from 30 km/h in both directions |
| Driveline and motor losses | 8% and 12% | compare battery power with speed on a steady climb |
| Usable battery | 85% of 3.07 kWh | log one full discharge |

## Material and joints

| Assumed | Value used | How to measure it |
|---|---|---|
| 4130 tube yield strength | 435 MPa | ask for the mill certificate |
| Weld strength | **not included** | weld test pieces from the same tube, then bend or pull them to failure |
| Bush stiffness | typical for nylon | load one bush in a press and measure how far it moves |

## Camera and test scenes

| Assumed | Value used | How to measure it |
|---|---|---|
| Camera distance error | measured on public city recordings, not on this car | put a target at known distances up to 40 m, on your ground |
| Missed objects | 4.2% | same test, over many pictures |
| Lane width and curve | 3.5 m, 25 m radius | measure your own test area |
| Grip on the dirt tracks | 0.5 to 0.7, a new value for each run | same pull test, on dirt |
| Distance between the two lenses | 120 mm | measure your stereo camera, lens centre to lens centre |
| Delay from picture to command | 100 ms | film a light and the actuator together, count the frames |
| Oil pressure lag behind the brake rod | 30 ms | log rod position and pressure during a fast press |
| Grip in the braking scenes | 0.5 to 0.9 | same pull test as above |

## After you measure

Replace the number, then run the scripts again.

| Measured | Change it in |
|---|---|
| Weights | `parts/mass_table.csv` |
| Driver, drag, brakes, motor | `08-simulation/abaja_sim.m` |
| Grip | `08-simulation/maneuvers.m` |
| Tyre springiness, bump stop, damping split | `02-suspension/analysis/ride_roll.m`, `08-simulation/adams/make_model.py` |
| Steering servo | `03-steer-by-wire/steer_sim.m` |
| Brake servo | `04-brakes/brake_sim.m` |

Run `abaja_sim.m` first, because the others read its results. There is a [spreadsheet version](assumptions.csv) with an empty column for your own values.
