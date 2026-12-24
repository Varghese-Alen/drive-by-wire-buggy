# aBAJA, the autonomous (driverless) buggy

A single-seat electric off-road buggy you can study, change and build. A person can always drive it by hand. It can also steer, brake and accelerate by computer. Auto mode still needs a driver on board, ready to take over.

![The buggy](media/hero.webp)

**Status:** digital prototype. The CAD, simulations and software are done. Nobody has built it yet, and no number here comes from a real car.

**Start here:** open the [workshop manual](https://varghese-alen.github.io/drive-by-wire-buggy/). It also works offline: download the project and open `index.html`. It is a manual with a 360 degree view, films, charts and searchable parts lists.

## Inside the by-wire units

| Steering | Brake |
|---|---|
| ![Steering unit cut open](media/sbw_cutaway.webp) | ![Brake unit cut open](media/bbw_cutaway.webp) |

MATLAB opens these CAD parts and moves them with the simulated motion: [steering film](03-steer-by-wire/steer_unit_matlab.mp4), [brake film](04-brakes/brake_unit_matlab.mp4). "By wire" means cables, not radio.

## At a glance

| | |
|---|---|
| Size | 2052 x 1479 x 1598 mm |
| Wheelbase / track, front and rear | 1448 / 1270 and 1219 mm |
| Mass without driver | 214.1 kg |
| Battery | 51.2 V, 60 Ah |
| Top speed | 57.6 km/h, 30 km/h in auto mode |
| Suspension travel | 100 mm up, 75 mm down |
| Double lane change, simulated | cleared up to 26 km/h |

## The manual

| Chapter | What is inside |
|---|---|
| [Build order](BUILD.md) | tools, 17 steps, smaller ways to start, safety |
| [1 Frame](01-frame/README.md) | tube cut list, stress results, welding steps |
| [2 Suspension](02-suspension/README.md) | points, A-arm and H-arm design, compliance, sensitivity |
| [3 Steer-by-wire](03-steer-by-wire/README.md) | the unit cut open, response, runaway protection |
| [4 Brakes](04-brakes/README.md) | hydraulics, valve, the brake-by-wire unit cut open |
| [5 Electric drive](05-electric-drive/README.md) | motor, battery, throttle-by-wire |
| [6 Self-driving](06-self-driving/README.md) | sensors, modes, software |
| [7 Wiring](07-wiring/README.md) | schematic, messages, fault table |
| [8 Simulation and IPG CarMaker](08-simulation/README.md) | driving limits, braking scenes, camera tests, CarMaker status |
| [9 First drives](09-first-drives/README.md) | how a real car could be brought to life in stages |
| [Parts to make, parts to buy](parts/PARTS.md) | two separate lists |
| [Assumed measurements](ASSUMPTIONS.md) | every value nobody has measured yet, and how to measure it |
| [Software](software/README.md) | camera software and controller |

## CAD files

| Folder | Holds |
|---|---|
| `cad/step/` | the full car and each system, STEP |
| `cad/parts/` | every part to make, sorted by workshop: STEP, STL, and DXF for flat parts |
| `cad/bywire_cutaway/` | the cut-open by-wire units, STL |

`checklists/` holds a short starter to help you write your own checklist.

## Made with

PTC Creo 13.4, FreeCAD 1.1, ANSYS 2026 R1 Student, MATLAB R2026a, Adams Student Edition 2026.2, KiCad 10 and Blender 5.3, driven by scripts. The pictures of the car are renders of the CAD, not photographs. No picture was made with an AI image generator. Claude, an AI assistant, wrote the scripts and text with the project owner.

## Known limits

- Welds, bolts, bearing seats and fatigue are not checked.
- Side impact (1.18), rollover (1.21) and the H-arm in a 5 g landing (1.27) have thin safety margins.
- **Some numbers are assumed, not measured**, such as tyre grip, shock damping and brake torque. [Assumed measurements](ASSUMPTIONS.md) lists each one and how to measure it.
- Motor, battery, shocks and electronics are space blocks. The inside of the servos, clutch and master cylinder is typical, not a real product. Fit the real parts in CAD first.
- The controller program has never run on a board. The camera software was tested on road recordings, not on dirt.
- CarMaker has not been run. The input tables are ready.

## Licence

See [LICENSE.txt](LICENSE.txt) and [NOTICE.md](NOTICE.md). To help, read [CONTRIBUTING.md](CONTRIBUTING.md).
