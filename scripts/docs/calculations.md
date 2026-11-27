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
| Report §3.3 / §4.2 | Estimated CDi = (1+delta) CL²/(pi AR), plus the remainder after subtraction | induced_drag and comparison plots |
| Report §4 | Imported solver CSV, matched model / angle / Re | numerical comparisons and differences |
| Report §3.2.1 / §5 | Imported transition and separation observations | flow-location plots and table |

## Coordinates and units

Atmospheric pressure must be absolute Pa. The 2D pressure differences can use a common scanner datum in Pa with `pressure_datum=scanner`. The wall total and static channels and all tap and rake pressures must share that datum. Reference static pressure on that scale is `pt − q`. The 3D balance can be reduced without a wall total or static pressure, because it uses calibrated dynamic pressure. Delta Pb is a pressure difference in Pa. Temperature is Celsius, angles are degrees, dimensions and rake positions are metres. The lab-export importer multiplies the `P_bar` values by 100, based on agreement with the logged density.

Surface geometry uses x/c increasing aft, z/c upward; z/c is actual surface height, not thickness. Upper taps are ordered TE → LE and lower LE → TE internally. Both surfaces must include measured or explicitly justified endpoint values at x/c=0 and 1 and meet at LE and TE. The tool refuses to extrapolate missing pressure endpoints. Add justified endpoint estimates to the input yourself and document their uncertainty. Each side requires >=3 distinct chord positions. Do not silently substitute a generic SD6060 contour for measured tap geometry.

For the counterclockwise closed contour: Ca = −∮Cp dz/c, Cn = ∮Cp dx/c; Cl = Cn cos(alpha) − Ca sin(alpha), Cd = Ca cos(alpha) + Cn sin(alpha). Nose-up Cm,c/4 = −∮Cp[(x/c−0.25)d(x/c) + (z/c)d(z/c)]. Position and Cp are linear between taps; Gaussian integration evaluates moment consistently. xcp/c = 0.25 − Cm,c/4 / Cn is the intersection of the resultant with the chord line; it is undefined near zero Cn. Surface Cd excludes skin friction. The combined Cn/wake estimate keeps pressure moment and uses wake total drag to infer lift. 2D forces are per unit span, never total wing loads.

Balance loads are tare-subtracted in the balance's own axes (all tare columns mandatory, including explicit zeros when justified). With `balance.axes = wind` the force columns are lift and drag; with `body` they are normal (up, normal to chord) and axial (aft, along chord) force, converted with L = N cos α − A sin α, D = N sin α + A cos α. The moment (nose-up) is about `balance.moment_reference_x_c` on the chord line and is transferred to c/4 with M_c/4 = M_ref + (0.25 − x_ref/c) c N; the axial force adds no moment. For 3D runs with `geometry.balance_load_basis = half_wing` the tare-subtracted loads are doubled and normalised with the full mirrored-wing area `geometry.area_m2`; AR = b²/S uses `geometry.span_m` and `geometry.area_m2` (a warning is raised for AR < 3.5). Turntable/support aerodynamic corrections must be included in the supplied loads or applied before import. Positive drag is downstream.

The 3D total drag polar is also fitted as C_D = C_D0 + C_L²/(π A e) over the linear-fit interval (`drag_polar_fit`). This is an effective Oswald factor from total drag and can include lift-dependent profile drag. The slope-derived factor uses the course assumption δ = τ and is a different estimate. A negative τ is retained as a diagnostic and marks the induced-drag breakdown provisional. The table also records the elliptical slope and the propagated regression-only standard error of τ. Combined figures overlay experimental and imported solver points. The elliptical and Helmbold reference lines use a 2D fit from the same sweep as the 3D fit.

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

Numerical predictions must be computed externally with XFOIL/XFLR5/AVL. Use regime labels such as viscous/inviscid, the actual Reynolds number, and consistent moment and force conventions. The per-solver comparisons and difference tables filter experiments to within 5% of the solver Reynolds number. Difference tables use exact angle matches. Combined overview plots show the full series for context. Cp overlays also use exact angle matches and a 5% Re tolerance. The 4° Cp graph is identified by its header (Re 170,000 for both curves).

Repeat statistics report mean, sample standard deviation and count separately for model/method/sweep/angle. Single observations have undefined sample standard deviation. Optional independent standard uncertainties in ambient temperature, atmospheric pressure and Delta Pb propagate analytically to rho, q and U. Calibration-coefficient uncertainty, geometry errors, correlated scanner errors, tare errors and pressure-integration uncertainty are **not** covered by these limited estimates. Supply an instrument uncertainty budget before claiming final coefficient accuracy. Fit errors alone are not an uncertainty budget for tau.

## Manual work still required

Write the methodology, interpret the experimental results, and check the 40-page body limit before submission. Add the supervisor's name and submission date when available.
