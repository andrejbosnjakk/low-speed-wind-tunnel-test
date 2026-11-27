# Calculation contract

The supplied course files are the governing sources. This project does not invent experimental geometry, measurements, numerical solver results or observations.

| Requirement | Implementation | Output |
| --- | --- | --- |
| Report §3.1, equations 1–4 | Ideal gas density, Sutherland viscosity, supplied quadratic calibration, reference static pressure, Bernoulli velocity and Re | reference_conditions, reference plots |
| Report §3.2.1 | Cp = (p − p∞)/q; separate upper/lower surfaces, inverted Cp axis | pressure_coefficients, cp plots |
| Manual §2.2 / report §3.2.3 | Closed surface pressure integration with actual tap x/c and z/c | aerodynamic_coefficients, lift/drag/moment, centre of pressure |
| Report §3.2.2–3, equation 5 / manual equation 2.4 | U = sqrt(2(pt − ps)/rho); integrate rho U(U∞ − U) plus p∞ − ps | wake profiles, wake_drag, drag contribution plots |
| Manual equation 2.5 | Cl = Cn/cos(alpha) − Cd,wake tan(alpha) | method=surface_wake |
| Report §3.2.4 / lecture slides 12–16 | Explicitly gated first-order correction model | tunnel_corrections, raw/corrected plots |
| Report §3.3 | Tare-subtracted wind-axis loads / qS and qSc | balance method and 2D/3D plots |
| Report §3.3 | Fit a0 and a in radians; tau = pi AR (1/a − 1/a0) − 1; delta=tau; e=1/(1+tau) | lift_slopes, wing_efficiency |
| Report §3.3 / §4.2 | CDi = (1+delta) CL²/(pi AR); CDp = CD − CDi | induced_drag and comparison plots |
| Report §4 | Imported solver CSV, matched model / angle / Re | numerical comparisons and differences |
| Report §3.2.1 / §5 | Imported transition and separation observations | flow-location plots and table |

## Coordinates and units

All pressures must be absolute Pa with the **same reference**. Convert gauge channels by adding their actual reference pressure before import. Delta Pb is a pressure difference in Pa (not mm H2O or instrument counts). Atmospheric pressure is Pa, temperature is Celsius, angles are degrees, dimensions and rake positions are metres. No unit inference occurs.

Surface geometry uses x/c increasing aft, z/c upward; z/c is actual surface height, not thickness. Upper taps are ordered TE → LE and lower LE → TE internally. Both surfaces must include measured or explicitly justified endpoint values at x/c=0 and 1 and meet at LE and TE. The tool refuses to extrapolate missing pressure endpoints. Add justified endpoint estimates to the input yourself and document their uncertainty. Each side requires >=3 distinct chord positions. Do not silently substitute a generic SD6060 contour for measured tap geometry.

For the counterclockwise closed contour: Ca = −∮Cp dz/c, Cn = ∮Cp dx/c; Cl = Cn cos(alpha) − Ca sin(alpha), Cd = Ca cos(alpha) + Cn sin(alpha). Nose-up Cm,c/4 = −∮Cp[(x/c−0.25)d(x/c) + (z/c)d(z/c)]. Position and Cp are linear between taps; Gaussian integration evaluates moment consistently. xcp/c = 0.25 − Cm,c/4 / Cn is the intersection of the resultant with the chord line; it is undefined near zero Cn. Surface Cd excludes skin friction. The combined Cn/wake estimate keeps pressure moment and uses wake total drag to infer lift. 2D forces are per unit span, never total wing loads.

Balance inputs must already be wind-axis lift/drag with nose-up moment **about c/4**. Subtract actual measured wind-off tare (all tare columns mandatory, including explicit zeros when justified). Turntable/support aerodynamic corrections must be included in those supplied corrections or performed before import; this project does not guess them. Positive drag is downstream. For 3D, use the mirrored full-wing area and span. The pipeline subtracts the half-wing tare and doubles the corrected lift, drag and pitching moment. Exported dimensional loads and coefficients use the full-wing basis. If both input loads and tare already represent the full wing, set geometry.balance_load_basis to full_wing. Use AR=b²/S with the full span and full area. Geometry and moment reference are checked; c/4 is currently required.

Wake integration sorts y, rejects duplicate positions and negative pt−ps, and includes the pressure-recovery term required by the updated report instructions. Turbulent normal-stress correction is omitted because it is not measured, as instructed in report equation 5. Check that both rake edges reach the free stream: a warning triggers for >2% velocity mismatch. Integration over the finite sampled interval is still exported for review. No correction for an unmeasured wake tail is invented.

## Tunnel correction verification

Lecture slide 16 displays sigma = pi² c²/(48 H); H appears to be height elsewhere, so that expression is not dimensionless. Its extracted grouping of the relative coefficient changes is also ambiguous. The real project therefore starts with corrections.verified=false and sigma=null. Confirm the exact equation, units and scope with the supervisor before entering a dimensionless sigma and enabling it.

The implemented configurable **candidate first-order model**, not yet approved for experimental use, is:

- esb = lambda sigma, lambda=0.264 from the lecture.
- ewk = wake_factor c Cd/H, wake_factor=0.5 from the lecture.
- eps = esb+ewk.
- Cl_corrected = Cl [1−2 eps + lift_sigma_factor sigma], candidate lift_sigma_factor=−1.
- Cd_corrected = Cd [1−2 eps + drag_solid_factor esb], candidate drag_solid_factor=−1.

This exports separate solid, wake and lift-interference contributions. Each drag method uses its own Cd; choose the physically justified wake-drag result for the report. No automatic alpha or moment correction is implemented because the supplied material does not specify those equations. No 3D correction is assumed. Slopes and efficiency estimates currently use raw data and are labeled accordingly; review the basis when the supervisor clarifies corrections.

## Fit selection, comparison and uncertainty

Choose the linear pre-stall alpha interval after plotting; there is no guessed default. Fits are separate by model, method and sweep direction, require >=3 distinct angles, and report slope standard error and zero-lift angle. 2D combined surface/wake lift is preferred for tau; pressure-only is explicitly labeled when used as a fallback. Tau is computed only for matching sweep directions. Negative tau is flagged. No arbitrary averaging between up/down sweeps hides hysteresis.

Numerical predictions must be computed externally with XFOIL/XFLR5/AVL; importing them does not run those programs. Use regime labels such as viscous/inviscid, the actual Reynolds number, and consistent moment and force conventions. Only experiments within 5% of the solver Reynolds number are overlaid. Difference tables use exact angle matches; no numerical interpolation or extrapolation is hidden. Cp overlays use exact angle matches and the same 5% Re tolerance.

Repeat statistics report mean, sample standard deviation and count separately for model/method/sweep/angle. Single observations have undefined sample standard deviation. Optional independent standard uncertainties in ambient temperature, atmospheric pressure and Delta Pb propagate analytically to rho, q and U. Calibration-coefficient uncertainty, geometry errors, correlated scanner errors, tare errors and pressure-integration uncertainty are **not** covered by these limited estimates. Supply an instrument uncertainty budget before claiming final coefficient accuracy. Fit errors alone are not an uncertainty budget for tau.

## Manual work still required

The program cannot infer methodology, measurement calibration validity, flow regimes, transition/separation observations, numerical settings, viscosity explanations, flow schematics or conclusions from missing data. Those are tracked in the dashboard and intentionally absent from the report. Check the report's 40-page body limit before submission. Due date and supervisor name are not supplied.
