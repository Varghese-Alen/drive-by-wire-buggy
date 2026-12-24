# CarMaker inputs

CarMaker needs a licence and has not been run, so nobody has loaded these files yet. What to run first is in the [simulation chapter](../README.md). Assumed values, and how to measure them, are in [ASSUMPTIONS.md](../../ASSUMPTIONS.md).

- `CarMaker_parameters.csv`: enter through the Vehicle Data Set Editor. The last column gives the source and marks ASSUMED, TARGET and MISSING values.
- `kin_front.csv`, `kin_rear.csv`: wheel travel tables (mm and degrees) from -75 to +100 mm. `kin_steer.csv`: rack travel against wheel angles. Reformat them for your CarMaker version.
- `aBAJA_2027_body.obj` and `.mtl`: body shape in metres, x forward, z up, no wheels or hubs.
- `wheel_front_left.stl`: the front left wheel.
- Origin (Fr1): on the ground, 0.312 m behind the rear axle.

Missing: tyre data. Use the CarMaker tyre generator for 23 x 7-10 until you have test data. The lane test curve radius is an assumed 25 m.
