# Build order

## Before you start

This is a digital design. **No car has been built from it.** Treat the first build as a prototype.

| You need | Why |
|---|---|
| A skilled TIG welder | the cage and arms keep people alive |
| Someone who has worked on 48 V, 175 A systems | a short circuit can weld a spanner to the frame |
| A closed place to test | it is not road legal |
| An engineer to review the cage, brakes and steering | the margins are not proven on real parts |

## Tools

**Frame:** tube bender with 31.75 and 25.4 mm dies, notcher, TIG welder, flat jig table, angle grinder, digital protractor.
**Mechanical:** torque wrenches 5-200 Nm, reamers 10 and 12 mm, small lathe, press, brake flaring tool, bleeder.
**Electrical:** crimpers for signal and 35 mm2 lugs, insulated tools, multimeter, insulation tester, bench supply, CAN adapter.
**Sent out:** CNC for knuckles and uprights, gear cutting, laser cutting. The list is in [parts/PARTS.md](parts/PARTS.md).

## Order of work

| Step | Do | Finished when |
|---|---|---|
| 1 | Pick the real motor, controller, battery and shocks. Update the CAD blocks | everything fits in CAD |
| 2 | Order long-lead parts: shocks, servos, clutch, gears | orders placed |
| 3 | Weld test joints and pull them | breaks outside the weld |
| 4 | Build the frame on the jig | diagonals within 2 mm |
| 5 | Make the arms, knuckles and uprights | all pivots within 1 mm |
| 6 | Hang the suspension without shocks | full travel, no contact |
| 7 | Fit the rack and column, shim for bump steer | below 0.1 degree over travel |
| 8 | Fit pedals, hydraulics and discs | holds 90 bar |
| 9 | Fit the gearbox, motor and half shafts | turns freely by hand |
| 10 | Fit wheels and shocks, set ride height | hubs at 285 mm with driver |
| 11 | Build the loom on a board, then test every wire | matches `wire_list.csv` |
| 12 | Power up 5 V, then 24 V, then 48 V, then traction | each stage draws the expected current |
| 13 | **Drive it as a normal car** | test levels 1 to 3 pass |
| 14 | Add the steering servo and clutch | bench tests pass |
| 15 | Add the brake servo | bench tests pass |
| 16 | Add the camera and computer | logs data while a person drives |
| 17 | Let it steer, then brake, by itself | test levels 4 and 5 pass |

Step 13 is the big one. A good manual car is useful by itself, and steps 14 to 17 can wait.

## Planning your own checks

Every build is different, so there is no list to tick here. This is what I would think about. Use it to decide what your own checks should cover.

| Area | Why it matters | Think about |
|---|---|---|
| Structure | It protects the driver | Which joints would hurt someone if they failed? How will you know a weld is good? |
| Suspension and wheels | Parts move, rub and work loose | What touches at full travel? What needs a second look after the first drive? |
| Steering | The driver must always be able to steer | What happens when the power goes? How fast can a person take over? |
| Brakes | They must work without any electronics | Which wheels lock first? Who brakes if the servo fails? |
| Battery and wiring | High current starts fires | How do you make it safe to touch? What cuts the power, and who can reach it? |
| Software and sensors | They fail quietly | What does the buggy do when a sensor lies or the computer stops? |
| Place and people | Most of the risk is here | Who is watching, who can stop it, and what is your reason to call it off? |

### How to go on from here

1. Start with the areas that could hurt someone. Leave the rest for later.
2. For each one, decide what "good" looks like as something you can see or measure.
3. Decide when to look: once during the build, before every drive, or after a hard knock.
4. Ask someone who did not build it to go through your list with you.
5. Add to it every time something surprises you.

## Smaller ways to start

- **Suspension only:** build one rear corner on a stand and compare its travel with the curves.
- **Steer-by-wire bench:** servo, belt, clutch, rack and a spring load on a table. No frame needed.
- **Brake-by-wire bench:** servo, screw, master cylinder and one caliper on a plate.
- **Coil shocks** can replace the air shocks. They must match 416.7 mm open, 302.9 mm closed, about 10 N/mm front and 22 N/mm rear.

## Safety rules

- Two people, always. One stands at the kill switch.
- Battery out, or its service plug removed, before any work near orange cable.
- Harness, helmet, gloves and closed shoes for every run.
- Dry powder extinguisher within 10 m. A battery fire also needs a lot of water and distance.
- Never put a hand near the steering linkage while the clutch is powered.
