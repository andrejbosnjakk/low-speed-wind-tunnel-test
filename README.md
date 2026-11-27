# AE2130-II Low-Speed Wind Tunnel Test: 3D wing

Our group covers the **3D wing**: experiment (§3.3), numerics (§4.2) and the 3D parts of methodology (§2).
Report due **3 weeks after the test date**, one report per group, max 40 pages body.

## Model data (manual Fig. 3.2)
| | Value |
|---|---|
| Airfoil | **SD6060** (the quick-start PDFs say NACA 64₂A015; that is outdated) |
| Chord c | 0.16 m |
| 3D half-span (reflection plate) | 0.4169 m, S = 0.066146 m² |
| Mirrored full wing | b = 0.834 m, S = 0.1323 m², AR ≈ 5.26 |
| Re | ≈ 2–3 × 10⁵ (compute from the measured ambient conditions + speed) |

## Who does what
| | Task | Output in repo |
|---|---|---|
| P1 | Get `sd6060.dat` (UIUC database), run XFLR5 foil batch: Re 1e5–5e5 step 0.5e5, α −6…20° step 0.5°, Ncrit 9 | `airfoil/`, `xflr5/polars/` |
| P2 | XFLR5 **LLT** (viscous, nonlinear): rectangular wing c = 0.16, b = 0.834, Type 1 polar at tunnel speed, α −4…18° | `xflr5/` CSV exports + span loading |
| P3 | XFLR5 **VLM2 + 3D panel** (inviscid), same wing: CL_α, CDi, efficiency factor | `xflr5/` CSV exports |
| P4 | **AVL** cross-check with `avl/sd6060_wing.avl`, α −4…14° (`ft`, `fs` outputs) | `avl/output/` |
| P5 | Processing: `scripts/run.py analyze` (balance coefficients, comparisons, τ and induced drag) | `scripts/`, `data/processed/analysis/` |
| P6 | Writes §2.6 + 3D parts of §2.2/2.3; **logs** p_atm, T, ΔP_b, stethoscope transition, tuft photos during the run | `data/raw/3d/ambient_log.csv`, `report/` |

Fill in names in `CONTRIBUTIONS.md` (it has to go in the report appendix).

## Conventions (everyone)
- Same Re, ρ, ν everywhere, taken from the measured ambient conditions. Placeholder until known: Re = 2.5e5; rerun once the real one is known.
- Reference values: full-wing S = 0.1323 m², b = 0.834 m, c = 0.16 m.
- Export as CSV with header `alpha,CL,CD,CDi,CM`. File names: `<method>_<what>.csv`, e.g. `xflr5/llt_polar.csv`, `avl/output/avl_polar.csv`.
- Raw tunnel files go **unmodified** into `data/raw/3d/`.
- Plots follow Appendix C of the manual (axis labels with units, same symbols as nomenclature).

## Ask the supervisor
- Tunnel speed / ΔP_b setting
- Balance moment reference point (update `Xref` in the AVL file)
- Whether balance data is already corrected for the turntable

## Key formulas (see `scripts/aero_utils.py`)
- ρ = M p / (R T), μ from Sutherland, q∞ = 0.211804 + 1.928442 ΔP_b + 1.879374e-4 ΔP_b²
- p∞ = p_t,∞ − q∞, U∞ = √(2 q∞ / ρ)
- Lift slope: a = a₀ / (1 + a₀(1+τ)/(πA)) → τ = (a₀/a − 1) πA/a₀ − 1 (fit −2…6°)
- Induced drag (δ = τ): C_Di = C_L²(1+δ)/(πA)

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
