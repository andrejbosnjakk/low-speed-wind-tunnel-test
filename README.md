# AE2130-II Low-Speed Wind Tunnel Test: 3D wing

Our group covers the **3D wing**: experiment (§3.3), numerics (§4.2) and the 3D parts of methodology (§2).
Report due **3 weeks after the test date**, one report per group, max 40 pages body.

## Model geometry

The dimensions and reference areas come from the *AE2130-II Low-Speed Wind Tunnel Test manual*, v1.6, Figure 3.2, page 23.

| Quantity | Value | Source or calculation |
|---|---:|---|
| Airfoil | SD6060 | Identified in Figure 3.2(a–c). The coordinate file describes the normalized section shape. |
| Chord, c | 0.160 m | Leading edge to trailing edge, labelled 160 mm in Figure 3.2(b–c). |
| 2D model area | 0.064 m² | Figure 3.2(b) shows a 400 mm span. The rectangular area is 0.160 × 0.400. |
| 3D half-span | 0.4169 m | Figure 3.2(c) labels 416.9 mm including the removable tip, with 400 mm up to the tip joint. |
| 3D half-wing reference area | 0.066146 m² | Area specified directly in Figure 3.2(c). Extending the full chord across the entire half-span would give a rectangular approximation of 0.066704 m². |
| Mirrored full span, b | 0.8338 m | 2 × 0.4169 m across the reflection plane. |
| Mirrored reference area, S | 0.132292 m² | 2 × 0.066146 m² across the reflection plane. |
| Full-wing aspect ratio, AR | 5.2552 ≈ 5.26 | b²/S = 0.8338² / 0.132292. |
| Quarter-chord reference | 0.040 m | c/4 aft of the leading edge. The AVL model uses this reference. Confirm the balance moment reference before comparing moments. |

Use the mirrored full-wing geometry for the solver model and aspect ratio. Import the calibrated half-wing balance loads and their half-wing tare values directly. Python subtracts the tare, doubles the corrected 3D lift, drag and pitching moment, and normalizes them using the full-wing reference area. For an export already converted to full-wing loads, set `geometry.balance_load_basis` to `full_wing` in `scripts/config/project.json`.

## Data conventions

- Use air properties and Reynolds numbers calculated from each run's measurements for the numerical comparisons.
- Export as CSV with header `alpha,CL,CD,CDi,CM`. File names: `<method>_<what>.csv`, e.g. `xflr5/llt_polar.csv`, `avl/output/avl_polar.csv`.
- Raw tunnel files go **unmodified** into `data/raw/3d/`.
- Plots follow Appendix C of the manual (axis labels with units, same symbols as nomenclature).

## Ask the supervisor
- Tunnel speed / ΔP_b setting
- Balance moment reference point (update `Xref` in the AVL file)
- Whether balance data is already corrected for the turntable

## Values calculated from the experiment

- **Air properties and tunnel speed.** Convert temperature to kelvin with T = T°C + 273.15. Calculate density from ρ = p_atm/(R_air T) and dynamic viscosity μ from Sutherland's law. The course calibration gives q∞ = 0.211804 + 1.928442 ΔP_b + 1.879374 × 10⁻⁴ ΔP_b² with pressures in Pa. Then p∞ = p_t,∞ − q∞ and U∞ = √(2q∞/ρ).
- **Reynolds number.** Re = ρ U∞ c/μ using the measured conditions and 0.160 m chord. The earlier 2.5 × 10⁵ value was a planning estimate.
- **3D load coefficients.** Apply the documented tare and support corrections to calibrated wind-axis lift L, drag D, and pitching moment M about quarter-chord. Then C_L = L/(q∞S), C_D = D/(q∞S), and C_m = M/(q∞Sc), with consistent load and area conventions.
- **Wing efficiency and induced drag.** Fit the linear pre-stall portions of the 2D and 3D lift curves to obtain slopes a₀ and a in rad⁻¹. Then τ = π AR (1/a − 1/a₀) − 1. With the course assumption δ = τ, estimate C_Di = C_L²(1+δ)/(π AR). The 2D wake rake supplies drag. The lift slope also needs the 2D lift data.

See the [calculation notes](scripts/docs/calculations.md) for units, pressure conventions and data checks.

## Running AVL
```
cd avl
avl sd6060_wing
oper
a a 4      (set alpha = 4 deg)
x          (execute)
ft         (total forces -> copy into output/)
```

## Processing the experiment

The [Python analysis workspace](scripts/README.md) includes setup instructions and a dashboard for the balance data and solver comparisons. Input templates are in [`data/templates/`](data/templates/). Use the same [`SD6060 coordinates`](airfoil/sd6060.dat) for XFLR5 and the existing [AVL model](avl/sd6060_wing.avl).
