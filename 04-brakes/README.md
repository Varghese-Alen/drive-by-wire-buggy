# 4. Brakes and brake-by-wire

A normal two-circuit hydraulic brake with a servo that can also push the pedal. The foot always works, with or without power, and can always push harder than the servo. The signals travel through cables, not radio.

[![The brake unit in MATLAB. The model opens the CAD parts and moves them with the simulated brake.](brake_unit_matlab.png)](brake_unit_matlab.mp4)

![Brake parts](../media/brakes.webp)

## Hydraulic layout

Pedal (4.82:1) → 20.6 mm tandem master cylinder → **front circuit:** two 160 mm discs at the wheels → **rear circuit:** adjustable pressure valve, then one 180 mm disc on the gearbox output

The rear wheels are locked together by the solid axle, so one inboard disc brakes both. It also keeps weight off the wheels.

| Design value | Result |
|---|---|
| Brake torque per wheel, front / rear | 4.0 / 2.3 Nm per bar |
| Pressure for four-wheel lock, grip 0.8 | 64 bar |
| Pedal force for that | 440 N |
| Disc temperature rise, one stop from 57.6 km/h, front / rear | 64 / 45 °C |
| Ten stops from 30 km/h with no cooling | 174 / 122 °C |

## The valve is not optional

The first calculation had no valve. Above a grip of about 0.65 the **rear** wheels lock first, and the car would spin.

| Tyre grip | Without valve | With rear pressure cut to 58% |
|---|---|---|
| 0.5 | front first, 0.44 g | front first, 0.36 g |
| 0.7 | **rear first**, 0.67 g | front first, 0.58 g |
| 0.9 | **rear first**, 0.77 g | front first, 0.88 g |

<!-- chart:lock -->

The valve costs some braking on loose ground: stops from 30 km/h at grip 0.5 grow from 8.0 to 10.0 m. Set it by test, starting low.

## Brake-by-wire

Servo → 1:1 belt → ball screw, 10 mm lead → link with a slot → pedal

![Brake unit cut open](../media/bbw_cutaway.webp)

| Stage | What is inside | What it does |
|---|---|---|
| Servo motor | wound stator, magnet rotor, encoder, drive board | turns when the controller asks for pressure |
| Belt | 24 to 24 teeth, 5 mm pitch | carries the turn to the screw, no change of speed |
| Ball screw | 16 mm screw, 10 mm lead, nut with recirculating balls, two angular bearings | one turn pushes 10 mm |
| Push tube and slotted link | hollow tube on the nut, link with a slot | pushes the pedal, but lets the foot go further |
| Tandem master cylinder | two pistons, springs and seals in one bore | makes pressure in two separate circuits |

| Ball screw | Master cylinder |
|---|---|
| ![Ball screw](../media/bbw_screw.webp) | ![Master cylinder](../media/bbw_master.webp) |

The screw housing, push tube, link and belt cover are designed here. The inside of the motor, ball nut and master cylinder is a typical layout, not a copy of one product.

### What happens in one brake

1. The camera software or the driver asks for braking.
2. The controller turns that into a pressure and sends pulses to the servo.
3. The belt turns the screw. The nut slides 40 mm and the push tube moves the pedal.
4. The two pistons build pressure in the front and rear circuits.
5. Two pressure sensors report back. If pressure is missing for the rod position, the controller stops drive and warns the driver.

**Why not a ready-made linear actuator?** The screw must move about 40 mm. Catalogue 24 V actuators run near 7 mm/s, which would take almost 6 seconds. The servo and ball screw peak at 618 mm/s.

| Case | Time to 90% force |
|---|---|
| Full brake, 48 V | **88 ms** |
| Half brake, 48 V | 74 ms |
| Full brake on a weak 24 V supply | 146 ms |
| 7 mm/s catalogue actuator | never in the 500 ms window |

![Brake response](brake_response.png)
<!-- chart:bbw -->

| Actuator value | Result |
|---|---|
| Rod force needed / design force with 20% margin | 637 / 764 N |
| Force at rated / peak motor torque | 718 / 2154 N |
| Peak mechanical power | 394 W |

Rated torque covers a full brake. The 20% margin relies on short-time peak torque.

**The slot matters.** It lets the pedal move ahead of the servo, so the foot is never blocked. A ball screw can also be pushed back, so the pedal releases when power goes.

## The limit to understand

If power fails, the servo lets go and **the car does not brake by itself**. The driver is the backup. Never run it with an empty seat. Driverless use would need a spring-applied brake that power holds off, which this design does not have.

## Build steps

1. Mount the pedal and master cylinder to the frame, never to sheet metal.
2. Run the front and rear lines separately. Clip them every 200 mm, away from the half shafts and tyres.
3. Fit a pressure sensor in each circuit, and the valve in the rear line.
4. Bleed: rear first, then front, then the master cylinder.
5. Fit the ball screw parallel to the push rod. Side load kills ball screws.
6. Fit the link last. With the servo at home, check 2 mm of free slot at the pedal.

## Before it moves

Plan your own checks around three questions. Does the foot brake work with no power? Do the front wheels lock first? What happens when the servo fails? [Planning your own checks](../BUILD.md) gives you a direction.

Data: `brake_balance.csv`, `brake_balance_with_valve.csv`, `bbw_response.csv`, `brake_results.json`. Models: `brake_sim.m` for the motion, `03-steer-by-wire/bywire_view.m` for the film. CAD parts: `cad/bywire_cutaway/`.
