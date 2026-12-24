# 1. Frame

![Frame](../media/frame.webp)

A welded cage of 63 tubes in 4130 steel. It carries the driver, the battery and every suspension point. The layout follows the published aBAJA roll cage rules, used here as a safety guide.

| Design value | Result |
|---|---|
| Frame mass | 40.3 kg with tow points |
| Tubes | 63, five sizes, 38 m in total |
| Twist stiffness, front to rear hubs | 3839 Nm per degree |
| Cage rule checks | 37 checks, 0 failures |

## Tube sizes

| Outside x wall, mm | Tubes | Net length | Used for |
|---|---|---|---|
| 31.75 x 2.41 | 2 | 2.6 m | rear hoop |
| 31.75 x 1.65 | 17 | 12.7 m | main cage |
| 25.4 x 3.05 | 6 | 2.4 m | shock towers and highly loaded members |
| 25.4 x 2.11 | 14 | 6.1 m | braces |
| 25.4 x 1.25 | 24 | 14.3 m | secondary members |

Buy about 20% more than the net length. Every tube is listed in `tube_cut_list.csv`. End shapes are in the CAD files.

## Strength

ANSYS beam model, 435 MPa yield, 326.9 kg with a 113 kg driver and kit.

![Cage stress](analysis/cage_stress.png)
<!-- chart:cage -->

| Load case | Load | Peak stress | Movement | Safety factor |
|---|---|---|---|---|
| Front impact | 21.8 kN | 141 MPa | 1.2 mm | 3.09 |
| Rear impact | 21.8 kN | 218 MPa | 3.8 mm | 2.00 |
| Side impact | 10.9 kN | 368 MPa | 15.0 mm | **1.18** |
| Rollover | 10.9 kN at 45 degrees on the roof edge | 359 MPa | 7.3 mm | **1.21** |
| 3 g front bump | shock loads | 128 MPa | 2.7 mm | 3.39 |
| 3 g rear bump | shock loads | 306 MPa | 2.1 mm | 1.42 |

**Read this before building.** Side and rollover pass, but with little in hand, and the model has perfect joints. Real welds soften the steel beside them. Before anyone sits in this car, pull-test sample welds and have a qualified engineer review the cage.

## Build steps

1. Order the tube with mill certificates. Measure the wall of every length before cutting.
2. Cut from the list, 3 mm long. Mark each tube with its name.
3. Bend the rear hoop first and check it against a full-size print.
4. Cope the ends, deburr, and clean 25 mm back to bright metal.
5. Build a flat steel jig table. Tack the floor, then the hoop, then the front, then the roof.
6. Measure both diagonals of every bay. Keep them within 2 mm before welding.
7. Weld with TIG and ER80S-D2 or ER70S-2 filler, short runs, moving around the frame.
8. Weld the suspension brackets last, all from one jig, to ±1 mm.
9. Check for cracks with dye, then prime and paint.

Never drill the cage tubes. Clamp or weld a tab instead.

## Files

`tube_list.csv`, `tube_cut_list.csv`, `rollcage_rule_check.csv`, `analysis/cage_all_cases.inp` (opens in ANSYS), `analysis/fea_summary.csv`
