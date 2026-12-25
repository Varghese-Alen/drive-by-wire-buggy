# 6. Self-driving layer

![Sensors and controllers](../media/autonomy.webp)

Two computers with separate jobs. The **main computer** sees and plans. The **low-level controller** drives the actuators, checks every limit and can always say no.

| Part | Job | Place in the car (x, y, z from rear axle and ground, mm) |
|---|---|---|
| Stereo camera | lane, objects, distance | 852, 0, 1422 |
| Radar, optional | distance and closing speed | 1666, 0, 607 |
| GNSS antenna | position | 500, 0, 1510 |
| GNSS and inertial unit | speed, heading, yaw rate | 240, -20, 670 |
| Main computer | perception and planning | behind the firewall |
| Low-level controller | actuators and safety | behind the firewall |

## Modes

| Mode | Steering | Brake | Throttle | How to leave it |
|---|---|---|---|---|
| Off | hand | foot | none | key on |
| Self test | hand | foot | none | all checks pass |
| Manual | hand, clutch open | foot, servo parked | pedal | key to auto, car stopped, foot on brake |
| Ready | servo holds, clutch closed | servo holds 20 bar | none | driver presses start |
| Auto | servo | servo, foot can add | computer, max 30 km/h | driver input, key, fault, kill switch |
| Safe stop | servo holds the last path for up to 1 s, then hand | servo ramps to 40% | none | key to manual |

**The driver always wins.** Brake pedal, more than 3 degrees of steering disagreement, or the key all end auto mode.

## Driving itself on dirt, in simulation

[![The buggy drives itself on four tracks it had never seen. Simulation, picked from 98 test runs.](../08-simulation/self-driving-poster.webp)](../08-simulation/self-driving.mp4)

One picture pair in, one decision out, ten times a second:

1. A small network marks the track, solid things and people in the left picture.
2. The two pictures together give distance, so everything goes on a flat map of the next 18 m.
3. The planner tries 651 paths. Each starts from the present steering angle and turns no faster than the steering unit can.
4. Speed follows from how far the path is clear, how tight it bends, and whether a person is near.
5. The safety core checks the command and moves the actuators.

It hit nothing in 98 test runs, but it often stops for no reason. The full score is in the [simulation chapter](../08-simulation/README.md).

## Software in this project

| Part | File | State |
|---|---|---|
| Lane finder, object finder, distance, tracker, brake rule | `software/perception/buggy_vision.py` | tested on public road recordings |
| Safety core: modes, limits, fault checks | `software/controller/safety_core.h` | 661 checks pass on a PC |
| Off-road driving: track finder, map, planner, speed | `software/offroad/drive.py` | drives in simulation, **not ready for real pictures** |
| Teensy program around the safety core | `software/controller/controller.ino` | written, **never compiled for or run on a board** |

The results are in the [simulation chapter](../08-simulation/README.md).

**What is not done:** no run on the car's own computer, no radar code, no steering from a real camera, and no training on real off-road pictures.
