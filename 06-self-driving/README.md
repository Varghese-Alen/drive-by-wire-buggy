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

## Software in this project

| Part | File | State |
|---|---|---|
| Lane finder, object finder, distance, tracker, brake rule | `software/perception/buggy_vision.py` | tested on public road recordings |
| Safety core: modes, limits, fault checks | `software/controller/safety_core.h` | 637 checks pass on a PC |
| Teensy program around the safety core | `software/controller/controller.ino` | written, **never compiled for or run on a board** |

The results are in the [simulation chapter](../08-simulation/README.md).

**What is not done:** no run on the car's own computer, no radar code, no steering from live camera pictures, and no off-road training data.
