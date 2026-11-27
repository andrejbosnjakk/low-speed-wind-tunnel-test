# CSV input guide

Copy the headers from `data/templates/`, fill them, and save under `data/raw/3d/` with the same filename, or use the dashboard import. UTF-8 comma-separated CSV with decimal points. Each filename is one table, and multiple runs share each table via `run_id`. The experiment's eventual export may need a small column-mapping conversion to this documented format.

| Filename | One row represents | Required fields |
| --- | --- | --- |
| runs.csv | One measurement condition | run_id (unique string), model (2d/3d), alpha_deg, temperature_c, p_atm_pa, delta_pb_pa, pt_inf_pa, ps_measured_pa, sweep (up/down or a consistent label) |
| surface.csv | One surface tap | run_id, surface (upper/lower), x_c, z_c, p_pa |
| wake.csv | One rake position | run_id, y_m, pt_pa, ps_pa |
| balance.csv | One run's balance | run_id, lift_n, drag_n, moment_nm, tare_lift_n, tare_drag_n, tare_moment_nm (lift/drag columns hold normal/axial force if `balance.axes` is `body`; moment about `balance.moment_reference_x_c`) |
| observations.csv | One observed surface | run_id, surface, transition_x_c, separation_x_c, method (stethoscope/tufts/etc.), notes |
| numerical_polar.csv | One computed operating point | solver, model, regime, reynolds, alpha_deg, cl, cd, cm_c4, cdi |
| numerical_cp.csv | One computed surface point | solver, regime, reynolds, alpha_deg, surface, x_c, cp |

All listed headers are required. `ps_measured_pa` may be blank if unavailable. Observation locations may be blank if unobserved; do not use zero for missing observations. `cdi` may be blank for a 2D solver; numerical Cp and polar Reynolds numbers are mandatory positive values. All other numerical measurements must be finite. A missing optional file leaves that stage pending. Header-only templates contain no measurements.

For each raw pressure channel establish its original units, gauge reference and calibration before mapping it to Pa. Store the original acquisition CSV under `data/raw/acquisition/` if you transform it, and keep the transformation documented. Never overwrite original course documents or acquisition data with processed values.

Read `calculations.md` before filling surface geometry, tare, reference area or numerical moments. The geometry is entered in `scripts/config/project.json` or the dashboard. The example config uses the manual's chord and mirrored full-wing span and area. Enter 3D balance readings and tare on the measured half-wing basis. The pipeline converts them to full-wing values after tare subtraction.

`numerical_polar.csv` can be filled with `python scripts/run.py import-polar` from XFOIL `pacc` files, XFLR5 polar exports or concatenated AVL `FT` dumps.
