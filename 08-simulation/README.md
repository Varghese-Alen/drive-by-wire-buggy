# 8. Simulation and IPG CarMaker

Everything here ran on a normal laptop, and every script is included. **None of it has been compared with a real car.** The numbers that were assumed are listed in [assumed measurements](../ASSUMPTIONS.md).

| Question | Tool | State |
|---|---|---|
| How fast can it change lanes, turn and stop? | MATLAB, own four-wheel model | done |
| Is that model right? | MathWorks Vehicle Dynamics Blockset | done, agrees within 0.65% |
| Does a full 3D model of the car agree? | Adams, every arm and joint | done, same lane change speed |
| Does it brake for a car or a person? | MATLAB Automated Driving Toolbox | done, 5 scenes |
| Can the camera software see? | public driving recordings | done, with clear limits |
| Does the controller react to faults? | C++ tests on a PC | done, 661 checks |
| Can it drive itself on dirt? | own off-road simulator with the real safety core | done, with clear limits |
| How does it drive in IPG CarMaker? | IPG CarMaker | **not run: needs a licence** |

[![Double lane change with the CAD model. The motion comes from the simulation.](lane_change.png)](lane_change.mp4)

## Driving limits

Grip 0.7, one 75 kg driver. The steering goes through the speed limit of the steer-by-wire unit.

| Test | Result |
|---|---|
| Double lane change, cleared up to | 26 km/h |
| Slalom, cones 9 m apart, cleared up to | 21 km/h |
| Most sideways force before it slides | 0.66 g |
| Body roll at that limit | 3.3 deg |
| Inner wheels lift | no |
| Steering balance | nearly neutral, 0.06 deg per g |
| Top speed | 57.6 km/h |
| Range at a steady 30 km/h | 1.35 h |
| Steepest slope | 45% |

![Lane change, slalom, step steer and ramp steer](maneuvers.png)

The lane change follows the usual test layout, made smaller for this car.

**Cross-check:** the MathWorks 3-DOF vehicle block got the same inputs in nine cases, at 10 to 30 km/h and 1 to 3 degrees of steering. The largest difference in turn rate was 0.65%.

### The same car in Adams

The full car was also built in Adams: every arm, joint, spring and wheel, from the same points and weights. Then it drove the same tests.

| Test | Adams | MATLAB |
|---|---|---|
| Camber over the full wheel travel | within 0.004 deg | |
| Toe over the full wheel travel | within 0.008 deg | |
| Turn rate at 10 km/h, 3 deg steering | 5.75 deg/s | 5.75 deg/s |
| at 20 km/h | 11.4 deg/s | 11.5 deg/s |
| at 30 km/h | 16.4 deg/s | 17.3 deg/s |
| Double lane change, cleared up to | 26 km/h | 26 km/h |
| Body roll in that lane change | 4.1 deg | 3.0 deg |
| 100 mm bump at 30 km/h, front travel | 93 mm | 98 mm |
| Same bump, peak at the body | 6.0 g | 7.2 g |

Adams rolls more because every arm and link really moves. Both use the same assumed tyre, damper and bump stop, so agreement does not prove those numbers. See [assumed measurements](../ASSUMPTIONS.md). The first bump runs did not match until both had the same damper and bump stop values.

This used Adams Student Edition, which is for learning only.

## Emergency braking

Five scenes in Automated Driving Toolbox, 12 runs each, from 30 km/h. The simulated camera has the distance errors measured on real recordings below. Grip changes from run to run.

| Scene | Good result | Runs |
|---|---|---|
| Parked car ahead | stopped 5.8 to 6.4 m away | 12 of 12 |
| Person walking across | stopped 5.8 to 6.3 m away | 12 of 12 |
| Person standing beside the lane | did not brake | 12 of 12 |
| Slower car ahead | slowed to its speed | 12 of 12 |
| Person steps out late | **hit in every run**, at 19 km/h or less instead of 30 | 0 of 12 |

<!-- chart:aeb -->

The last scene leaves too little room to stop. Braking makes the hit slower, not impossible.

![Speed and distance in each scene](scene_aeb.png)

An older test with a simple noisy sensor gave 60 good stops out of 60, 5.8 to 5.9 m from the target. In lane keeping at 15 to 30 km/h the wheels stay 0.87 m inside the line, on an assumed 25 m curve.

## Camera software on real recordings

The software finds the lane, finds objects, measures their distance with two cameras, then decides whether to brake. It was tested on public road recordings from the [KITTI](https://www.cvlibs.net/datasets/kitti/) set and four pictures from [RELLIS-3D](https://github.com/unmannedlab/RELLIS-3D), an off-road set.

![Cars and trucks found with their distance, and the brake decision](../software/perception/examples/objects_kitti.webp)

<!-- chart:found -->

| Distance | Found | Typical distance error |
|---|---|---|
| 0 to 10 m | 123 of 149 | 0.27 m |
| 10 to 20 m | 213 of 233 | 0.32 m |
| 20 to 30 m | 162 of 228 | 0.72 m |
| 30 to 45 m | 130 of 176 | 1.27 m |

These come from four drives that were not used to set the distance measuring. Most near misses are parked cars at the edge of the picture: of the 72 objects straight ahead within 20 m, it found all 72. Past 20 m it misses about three in ten, so auto mode stays at 30 km/h or less.

**The brake decision** was compared with the true positions, picture by picture.

| Drive | Pictures | Should brake, did | Should brake, did not | Braked for nothing |
|---|---|---|---|---|
| City street, used for tuning | 77 | 0 | 2 | 2 |
| Slow queue, used for fixing | 20 | 7 | 0 | 2 |
| Three new drives | 133 | 0 | 2 | 0 |

- The new drives had no false braking, but only two moments that called for braking, and it missed both. They were cars closing at about 11 m/s.
- The correct stops all come from one slow queue. This is far too little to call it safe.

**Lane:** on 63 unseen pictures it found the lane in 39, with a typical error of 4 cm. Five of those were wrong by more than half a metre. It found no lane in the four off-road pictures, which is right: there is none.

| Good | Wrong |
|---|---|
| ![Lane found correctly](../software/perception/examples/lane_kitti.webp) | ![Lane found in the wrong place, across a kerb](../software/perception/examples/lane_wrong_kitti.webp) |

**What this means for the buggy**

- These are city roads in good light, filmed from a car. It is not a test on dirt, dust or rain.
- It handles about 2 pictures a second on this laptop's processor. The car needs about 10, so it needs a computer with a graphics chip. That has not been tested.
- A wrong lane now and then is not safe enough to steer from without a driver ready.

## Driving itself on dirt

[![The buggy drives itself on four tracks it had never seen. Simulation, picked from 98 test runs.](self-driving-poster.webp)](self-driving.mp4)

The simulator builds a new dirt track for every run: hills, bumps, puddles, bushes, trees, light and weather. The driving software gets only two camera pictures, wheel speed, turn rate and steering angle. Its commands go through the same `safety_core.h` that is meant for the car, then into the four-wheel model.

After practice on other tracks, the software was frozen. Then it drove 98 new runs, 7.8 km in all. It aimed for 20 km/h and touched 23.7 km/h at most. **It hit nothing.**

| Scene | Runs | What happened |
|---|---|---|
| Clear track | 20 | 11 drove it all, 8 stopped for no reason, 1 left the track |
| Log across the track | 12 | 11 stopped 2.2 to 7.7 m before it, 1 stopped far too early |
| Rock at the edge | 12 | 9 drove past and finished, 3 stopped too early |
| Person walks onto the track | 16 | 11 stopped 1.0 to 5.2 m before them, 3 drove past, 1 stopped too early, 1 left the track |
| Camera goes black or freezes | 8 | 8 stopped |
| Main computer goes silent | 6 | 6 stopped by the safety core |

Light and ground it had never learned from:

| Scene | Runs | Drove it all | Stopped for no reason | Left the track |
|---|---|---|---|---|
| Low sun | 6 | 5 | 1 | 0 |
| Dust | 6 | 4 | 2 | 0 |
| Dusk | 6 | 2 | 3 | 1 |
| Track almost as green as the grass | 6 | 1 | 3 | 2 |

**What is still wrong**

- It is too nervous. On clear tracks all 8 needless stops came from the edge of a bush or a tree trunk that looked like a person. A run ended after 2.5 seconds of standing still, so some of these might have driven on.
- One pass left only 0.45 m to a person. That is too close.
- It learned only from simulated pictures. On four real off-road photos it finds the sky and parts of the track, but calls bare trees people and guesses at a track in open grass.

![Four real off-road photos from RELLIS-3D, CC BY-NC-SA 3.0, with the network's guess below. Blue is track, orange is solid, red is person.](../software/perception/examples/offroad_network_rellis.webp)

**What it taught me**

| Problem found | Change made |
|---|---|
| Slow oil pressure looked like a driver braking, so the safety core let go of the steering | it now allows for 40 ms of oil lag, with new tests. Lost brake pressure is noticed in 132 ms, before it was 108 ms |
| Full power on dirt spun the rear wheels and turned the car round | speed is asked for in small steps, less in bends |
| The planner turned in too late | paths now include the speed limit of the steering unit |
| Too little braking downhill | brake grows when the car slows less than planned |

Grip, oil lag, camera base and computer delay are assumed. See [assumed measurements](../ASSUMPTIONS.md). Every run is in `software/offroad/results.csv`.

## Controller fault tests

The safety core runs in a loop with a simple model of the car, and faults are switched in while it drives itself.

<!-- chart:faults -->

| After a fault | Result |
|---|---|
| Steering servo runs away | noticed in 20 ms, column moved 6.3 deg, clutch open after 34 ms |
| Computer silent or sending damaged messages | safe stop after 41 ms, car stopped in 2.2 s |
| Driver presses the brake | driver in control after 20 ms |
| Brake servo fails or a kill switch is pressed | **the car only coasts, about 6 s. The driver must brake** |

These tests ran on a PC, not on the Teensy board.

## IPG CarMaker

**CarMaker has not been run on this car.** It has no free public download, and a licence must be requested by a person with their own details.

| Way in | For whom |
|---|---|
| [Test licence](https://www.ipg-automotive.com/support/licenses), 6 weeks | companies, universities and thesis work, by request |
| Formula CarMaker | registered student teams |

What is ready in `carmaker/`:

- `CarMaker_parameters.csv`: masses, inertia, points, springs, steering, brakes and motor, each with its source. Type them into the vehicle editor.
- `kin_front.csv`, `kin_rear.csv`, `kin_steer.csv`: wheel movement tables.
- `aBAJA_2027_body.obj`: the body shape, in metres.

These are plain tables, not CarMaker files, and nobody has loaded them yet. Tyre data is still missing: start with the CarMaker tyre generator for 23 x 7-10.

### What to run first, and what to expect

| Order | Test in CarMaker | Expect about |
|---|---|---|
| 1 | Stand still on flat ground | 112 kg front, 177 kg rear, with a 75 kg driver |
| 2 | Steady turn, 3 deg at the wheels, 20 km/h | 11.5 deg/s turn rate |
| 3 | Double lane change, grip 0.7 | cleared up to 26 km/h |
| 4 | Slalom, 9 m cones, grip 0.7 | cleared up to 21 km/h |
| 5 | 100 mm bump at 30 km/h | 98 mm front travel |
| 6 | Emergency stop from 30 km/h, parked car | stops about 6 m away |

If the first two differ by more than 5%, look for a wrong mass or sign before going on.

## Run it yourself

| File | Does | Needs |
|---|---|---|
| `abaja_sim.m` | masses, limits, stops, lane keeping | MATLAB |
| `maneuvers.m`, `drive_film.m` | driving limits and the film | MATLAB |
| `vdb_check.m` | cross-check | Vehicle Dynamics Blockset |
| `scene_aeb.m` | braking scenes | Automated Driving Toolbox |
| `../software/perception/evaluate.py` | camera tests | Python, OpenCV, the KITTI files |
| `../software/controller/test_core.cpp` | fault tests | any C++ compiler |
| `adams/make_model.py`, `adams/compare.py` | Adams models and comparison | Adams, Python |
