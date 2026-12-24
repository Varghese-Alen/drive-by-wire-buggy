# 7. Wiring

![Wiring schematic](kicad/buggy_wiring.svg)

- `wiring_diagram.pdf`: the full schematic, drawn in KiCad. The rule check reports 0 errors.
- `wire_list.csv`: every net and pin, for building the loom.
- `kicad/`: editable KiCad 10 project and the script that writes it.

## Three supplies, kept apart

| Supply | Feeds | Comes from |
|---|---|---|
| 51.2 V traction | motor controller | battery, through fuse and contactor |
| 48 V regulated | both servos | isolated converter, after the contactor |
| 24 V and 5 V | computers, sensors, lamps, clutch, contactor coil | isolated converter, **before** the contactor |

The 24 V converter must sit before the contactor, because it powers the coil that closes the contactor.

## Shutdown chain

24 V → cockpit kill switch → external kill switch → watchdog relay → battery interlock → contactor coil

Any open link drops the contactor. That removes drive torque and servo power. The clutch is fed from the point after the kill switches, so a kill switch also frees the steering at once.

## Carrier board for the controller

The Teensy 4.1 pins accept 3.3 V only. The carrier board needs:

| Block | Why |
|---|---|
| Divider and filter on each analogue input | sensors give up to 4.5 V |
| 0-5 V DAC with buffer | throttle signal to the motor controller |
| 5 V differential line drivers | servo pulse and direction |
| CAN transceiver | vehicle bus, 500 kbit/s |
| Hardware watchdog | must see a pulse every 20 ms or it opens the relay |
| Clutch switch with flyback clamp | use a zener clamp: a plain diode slows the release |

This board is specified but not laid out. The controller program is in `software/controller/`.

## CAN messages

| ID | Name | From | Rate | Content |
|---|---|---|---|---|
| 0x100 | Command | main computer | 50 Hz | column angle, speed, brake %, mode request, counter, checksum |
| 0x110 | State | controller | 100 Hz | mode, speed, fault summary, counter |
| 0x120 | Steering | controller | 100 Hz | angle A, angle B, servo current, clutch |
| 0x130 | Brake | controller | 100 Hz | front bar, rear bar, rod position |
| 0x140 | Faults | controller | on change | fault bits |
| 0x200 | Battery | battery | 10 Hz | voltage, current, charge, temperature |

Commands expire. The controller starts a safe stop when no valid 0x100 has arrived for 60 ms.

## Fault table

| Fault | Found by | Response |
|---|---|---|
| Angle sensors differ by more than 2 deg | compare A and B | clutch opens, safe stop |
| Steering moves without a command, 3 deg | command against sensor | clutch opens, safe stop |
| Steering servo alarm | alarm line | clutch opens, safe stop |
| Brake pressure wrong for the rod position | sensors against table | warn driver, torque off |
| Brake servo alarm | alarm line | loud warning, driver brakes |
| Computer silent for 60 ms | counter | safe stop |
| Controller silent for 20 ms | hardware watchdog | contactor and clutch open |
| Pedal sensors disagree | compare A and B | torque off |
| Kill switch | hardware chain | everything off, hand steering, foot brake |

## Loom rules

- Traction cable in orange sleeve, on the opposite side of the car from signals.
- Twisted pair for CAN, with 120 ohm at each end only.
- Fuse every branch at its source.
- One ground star point. The traction negative never touches the frame.
