# Data plan: 3D wing (what we collect, what we compute, what goes in the report)

All processing runs in `scripts/` (see `scripts/README.md`). Input CSVs go to `data/raw/3d/`, results to `data/processed/analysis/`.

Every output below maps to a report item (marks in brackets).

## 1. Inputs we must collect

| Input | Source | Who | Needed for |
|---|---|---|---|
| Balance file(s) from `w3d`: α, forces, moment per point → `balance.csv` | tunnel PC | P5 | everything in §3.3 |
| **Balance axes (wind or body) and moment reference point** (LE → turntable centre distance) | supervisor / measure | P6 | `balance` block in `scripts/config/project.json` |
| Zero-run (wind-off) file | tunnel PC | P5 | tare subtraction (if `w3d` doesn't already do it) |
| p_atm, T, ΔP_b, p_t,∞ per run/point → `runs.csv` | tunnel PC / log | P6 | §3.1 ρ, μ, q∞, U∞, Re (7) |
| Did we sweep α **up and down**? (hysteresis) | ask supervisor/operate | P6 | §5.1 flow regimes |
| Stethoscope transition x/c vs α (root, mid, near tip) → `observations.csv` | by ear | P6 | §3.3 discussion (5), §5.1 (6) |
| Tuft photos/video at ≥ 5 α (low, CLα range, near stall, stall, post-stall) | phone | P6 | §3.3, §5.1 schematics |
| 2D group's Cl(α), Cd(α) (corrected) | other subgroup | P5 | a₀ for τ, 2D vs 3D comparison |
| XFLR5 LLT / VLM / panel polars + span loading | sim | P2, P3 | §4.2 (7) |
| AVL polar + strip forces | sim | P4 | §4.2 cross-check |
| Supervisor info: speed, moment reference point, turntable correction | ask | P6 | reduction + AVL Xref |

## 2. Per-α quantities (`tables/aerodynamic_coefficients.csv`, `tables/induced_drag.csv`)
- CL, CD, CM (about c/4) per run, from the balance with tare subtracted, converted to wind axes, moment transferred to c/4.
- Half-wing loads are doubled (`geometry.balance_load_basis = half_wing`) and normalised with the full mirrored wing (`geometry.span_m` = 0.8338 m, `geometry.area_m2` = 0.132292 m²), which also gives AR.
- `cdi_estimate` = CL²(1+δ)/(πA) with δ = τ, `cd_profile_estimate` = CD − CDi.

## 3. Scalar results (`tables/lift_slopes`, `wing_efficiency`, `drag_polar_fit`)
| Quantity | How | Report use |
|---|---|---|
| CL_α (3D), α_L0 | linear fit, −2…6° | τ, comparison with numerics |
| a₀ (2D), α_L0,2D | same fit on 2D data | τ |
| **τ** | a = a₀ / (1 + a₀(1+τ)/(πA)) | §3.3 (5 marks) |
| e_polar, CD0_polar | fit CD = CD0 + CL²/(π A e) in linear range | cross-check: e ≈ 1/(1+δ)? |
| CL_max, α_stall | max of CL | 2D vs 3D (stall delay/softening) |
| CD_min, (CL/CD)_max | | discussion |
| Mean/std of U, Re over the run | | §3.1, test-condition quality |

## 4. Figures (`data/processed/analysis/figures/`)
1. `overlay_3d_cl_alpha`: 3D exp, 2D exp, all 3D solvers, lifting-line + Helmbold → §3.3, §4.2
2. `overlay_3d_drag_polar`: CL vs CD, exp 3D/2D + solvers
3. `drag_polar_fit_3d`: CD vs CL² fit → e_polar (cross-check of e = 1/(1+τ))
4. `overlay_3d_cdi_cl`: exp-derived CDi (δ = τ) vs XFLR5/AVL CDi → §4.2 (2 marks)
5. `overlay_3d_cm_alpha`
6. `lift_fit_*`: chosen linear range per dataset
7. Spanwise Cl distribution at 2–3 α (export from XFLR5 directly; not in the pipeline)
8. `reference_speed`, `reynolds_number`: test-condition stability (appendix)

## 5. Decisions
- **Raw vs corrected**: the report template only asks for corrections on the 2D airfoil. For 3D we present balance data as delivered (state whether turntable/tare correction was applied by `w3d`). Optional: 3D blockage/lift-interference corrections if time permits.
- **Linear range** for all slope fits: start with −2° ≤ α ≤ 6° (`linear_fit_alpha_deg`); check the `lift_fit_*` plots and use the **same** range for every dataset.
- **One Re** for all numerics = mean measured Re, and run solvers at **exactly the experimental α values** (the pipeline only compares exact-α matches within 5 % Re).
- **Units**: α in degrees in files/plots, slopes reported per rad (and per deg in brackets).
- If α was swept up and down, keep both branches (`branch` column) and plot hysteresis.
