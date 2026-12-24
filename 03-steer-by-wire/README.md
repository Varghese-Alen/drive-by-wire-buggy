# 3. Steer-by-wire

The steering wheel, column and rack stay mechanically connected. A servo turns the same column through a belt and an electric clutch. With no power the clutch opens and the driver has normal steering. The car is never steered by wire alone. "By wire" means signals travel through cables. Nothing here uses radio.

[![The steering unit in MATLAB. The model opens the CAD parts and moves them with the simulated steering.](steer_unit_matlab.png)](steer_unit_matlab.mp4)

![Steering parts](../media/steering.webp)

## Inside the steering unit

![Steering unit cut open](../media/sbw_cutaway.webp)

| Stage | What is inside | What it does |
|---|---|---|
| Servo motor | wound stator, magnet rotor, encoder, drive board | turns at up to 3000 rpm |
| 10:1 planetary gearbox | 12-tooth sun, three 48-tooth planets, 108-tooth ring | ten motor turns make one output turn |
| Belt | 20 to 60 teeth, 5 mm pitch, 15 mm wide | another 3:1, and it moves the motor out of the driver's way |
| Clutch | coil, rotor, spring-held steel plate | power on: joined to the column. Power off: a gap opens and the column is free |
| Angle sensor | magnet on the column, two separate sensor chips | tells the controller where the column really is |
| Rack and pinion | 20 teeth, module 2 | 20 mm of rack for each radian of column |

| Motor and planetary gears | Clutch and belt |
|---|---|
| ![Motor and planetary gears](../media/sbw_gears.webp) | ![Clutch and belt](../media/sbw_clutch.webp) |

![Rack and pinion teeth](../media/sbw_rack.webp)

The belt, pulleys, rack and pinion are designed here. The inside of the motor, gearbox, clutch and sensor is a typical layout, not a copy of one product.

### What happens in one steering move

1. The main computer sends a column angle over CAN, 50 times a second.
2. The controller checks the message, the limits and both angle sensors.
3. It sends pulses to the servo. The motor turns the planetary gears, then the belt.
4. The closed clutch passes the turn to the column. The steering wheel turns too, so the driver feels it.
5. If anything is wrong, the clutch coil loses power and the driver has the steering back in 14 ms, plus the time needed to notice the fault.

## How the force gets to the wheels

Servo → 10:1 planetary → 3:1 belt → clutch → column → 20-tooth module 2 pinion → rack → tie rods → knuckles

| Design value | Result | Where it comes from |
|---|---|---|
| Column torque, parked, 113 kg driver | 22.7 Nm | tyre scrub model, grip 0.8 |
| Column torque the servo can hold | 33.3 Nm | 1.27 Nm rated x 30 x 0.87 |
| Margin at rated torque | 1.47 | |
| Rack travel | 54 mm each way | |
| Inner / outer wheel angle at full lock | 41.0 / 35.2 deg | kinematics |
| Turning radius, outer front wheel | 2.57 m | kinematics |
| Column turn, centre to lock | 155 deg | |
| Effort by hand, parked | 168 N at the rim | heavy, and it gets lighter as soon as the car rolls |

**Known compromise:** the inner wheel turns only 5.8 degrees more than the outer. Perfect low-speed geometry would need 13.9, so this is 42% Ackermann. The tyres will scrub in tight turns. Moving the tie-rod end on the knuckle would improve it.

## Response (MATLAB model)

| Move | Time to 90% | Overshoot |
|---|---|---|
| Centre to full lock, parked | 249 ms | 0.4% |
| Lock to lock, parked | 469 ms | 0.2% |
| 20 deg at the column, 30 km/h | 131 ms | 1.2% |
| 5 deg at the column, 30 km/h | 75 ms | 4.8% |

![Steering response](steer_response.png)
<!-- chart:sbw -->

## The fault that shaped the design

What happens if the servo runs away at 30 km/h? The controller sees the column move without a command and opens the clutch, but that takes time.

| Protection | Front wheels turn by |
|---|---|
| None, trip at 10 deg | 10.1 deg |
| Torque limited to 0.8 Nm, trip at 5 deg | 5.8 deg |
| Torque and speed limited, trip at 3 deg, fast clutch | **1.7 deg** |

<!-- chart:runaway -->

So two limits must be set **inside the servo drive**, not only in the controller code: 0.8 Nm and 900 rpm whenever the car is moving. Full torque is only for parking. Buy a clutch that releases within 15 ms, and measure it.

## Build steps

1. Make the rack housing with shim faces under both feet. **Rack height is the most sensitive dimension on the car:** 3 mm of error adds about 0.6 degrees of bump steer.
2. Fit the rack and set both inner joints to y = ±208.1 mm, z = 391.8 mm. Shim until bump steer is lowest over full travel.
3. Fit the column with two joints, phased so their speed errors cancel.
4. Key the clutch hub to the column. The belt pulley runs free on bearings and is driven only through the clutch.
5. Mount the servo and gearbox forward, under the dash. Tension the belt.
6. Fit the angle sensor straight on the column, on the driver side of the clutch, so it stays true when the clutch is open.
7. Fit hard stops at the rack, 2 mm before any joint binds.

## Before it moves

Plan your own checks around three questions. Can the driver always steer? How fast does the clutch let go? What does the car do when a sensor is wrong? [Planning your own checks](../BUILD.md) gives you a direction.

CAD parts to turn and look at: `cad/bywire_cutaway/`. Data: `sbw_response.csv`, `sbw_runaway.csv`, `steer_results.json`. Models: `steer_sim.m` for the motion, `bywire_view.m` for the film.
