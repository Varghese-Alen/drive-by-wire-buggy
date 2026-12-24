# Contributing

The most useful help, in order:

1. **Real measurements:** tyre stiffness, bush stiffness, clutch release time, servo response.
2. **Real parts:** a motor, battery or clutch that fits, with its drawing.
3. **Missing work:** carrier board layout, a bench test of the controller, camera tests on dirt tracks, weld strength.
4. **Corrections** to numbers, drawings or build steps.

## Rules

- Say where every number comes from: measured, calculated, from a datasheet or assumed.
- Change the source script, not only its output. Then rebuild `index.html` with `python tools/build_page.py`.
- If you move a suspension point, rerun kinematics, compliance, arm stress and the clearance check.
- Never call something tested unless it was tested on real hardware.
- Do not add files you have no right to share.
- Share CAD as STEP, STL or DXF only.

## Order to rerun

1. `02-suspension/analysis/kinematics.m`
2. `cad/source/build_cad.py`, with `ABAJA_ROOT` set to this folder, then `check_travel.py`
3. `02-suspension/analysis/corner_apdl.py` and `01-frame/analysis/make_apdl.py`, solved in ANSYS
4. `08-simulation/abaja_sim.m`, then `ride_roll.m`, `brake_sim.m`, `steer_sim.m`, `maneuvers.m` and `scene_aeb.m`
5. `cad/source/export_parts.py` and `export_cutaway.py`, then `03-steer-by-wire/bywire_view.m`
6. `parts/make_parts.py`, `parts/make_components.py`, `tools/build_page.py`
