# AE2130-II Low-Speed Wind Tunnel Test, group 6

Code and data accompanying the group 6 report for the TU Delft course AE2130-II. The measurements were taken on 27 November 2026 in the TU Delft low-speed tunnel (SLT) on an SD6060 model: a 2D airfoil test and a 3D reflection-plate half-wing test. The numerical comparison uses XFOIL and XFLR5 v6.62.

This repository contains everything needed to reproduce the processed results and figures from the raw tunnel exports and solver output.

## Repository layout

| Folder | Contents |
|---|---|
| `airfoil/` | `sd6060.dat` coordinates, used by XFOIL, XFLR5 and AVL |
| `data/raw/acquisition/2d/`, `3d/` | Original tunnel exports (`raw_2D_data.txt`, `raw_3D_data.txt`), unedited |
| `data/raw/3d/` | Analysis input CSVs for both tests: `runs.csv`, `surface.csv`, `wake.csv`, `balance.csv`, `numerical_polar.csv`, `numerical_cp.csv` |
| `data/templates/` | Empty CSV templates with the required headers |
| `data/processed/` | Derived ambient and reference conditions. The pipeline writes its output to `data/processed/analysis/` (not committed). |
| `scripts/` | Python analysis package (`windtunnel/`), configuration, tests, documentation and Windows helper scripts |
| `plots/` | Scripts that produce the result figures, plus the run-level CSVs they read (`supporting-data/`). `spanwise_cl/` holds the spanwise lift distribution plots. |
| `xflr5/polars/` | XFLR5 project (`windtunnel.xfl`), XFOIL foil polars at Re = 1.0 to 5.0 × 10⁵, Cp distributions, and the 16 m/s LLT and VLM2 (viscous and inviscid) wing polars |
| `avl/` | AVL wing model `sd6060_wing.avl` (optional cross-check) |

## Quick start (Windows)

1. Install Python 3.11+ and Git.
2. Clone the repository, then double-click `scripts\setup.cmd`. It creates `.venv`, installs numpy, pandas and matplotlib, and copies the config to `scripts\config\project.json`.
3. Double-click `scripts\analyze.cmd` to process all runs. Output goes to `data\processed\analysis\` (`figures\` as PDF/PNG/SVG, `tables\` as CSV/LaTeX).

On macOS or Linux, see [`scripts/README.md`](scripts/README.md). Run the tests with `python -m unittest discover -s scripts/tests -v`.

## Reproducing the figures

Run these from the repository root after step 3. They write PDFs to `plots/figures/`.

| Script | Produces |
|---|---|
| `python plots/build_llt_figures.py` | 3D wing: lift, drag and induced drag, experiment vs XFLR5 LLT |
| `python plots/build_viscosity.py` | Viscous vs inviscid comparison (XFOIL Cp, VLM2 lift and drag, drag components) |
| `python plots/build_pressure_comparison.py` | Measured vs XFOIL pressure distributions at further angles of attack |
| `python plots/build_diagnostics.py` | Diagnostic plots (wake coverage, fit windows, wall-correction scenarios, residuals) |
| `python plots/build_figures.py` | Remaining result figures. Also needs the tuft photos in a `Measurment images/3D` folder next to the repository, which are not included. |
| `python plots/spanwise_cl/sect5.py` | Spanwise lift distribution from XFLR5 (`sd6060_spanwise_comparison.png`) |
| `python scripts/centre_of_pressure.py` | Centre-of-pressure plot (`centre-of-pressure.pdf`) |

## Model and test conditions

From the *AE2130-II manual* v1.6, Figure 3.2, and the 27 November measurements:

| Quantity | Value | Note |
|---|---:|---|
| Airfoil | SD6060 | 49 surface pressure taps on the 2D model |
| Chord, c | 0.160 m | |
| 2D model span / area | 0.400 m / 0.064 m² | Spans the test section between end plates |
| 3D half-span / area | 0.4169 m / 0.066146 m² | Reflection-plate half model including the tip |
| Mirrored full wing, b / S | 0.8338 m / 0.132292 m² | Used for coefficients and AR |
| Aspect ratio | 5.26 | b²/S |
| Tunnel height | 0.6 m | For the 2D wall corrections |
| Test speed / Reynolds number | ≈ 16 m/s / ≈ 1.7 × 10⁵ | ΔP_b ≈ 75–85 Pa |

`P_bar` in the raw exports is in **hPa**, although the header says Pa.

## What is in the data

**2D test** (`raw_2D_data.txt`, 39 runs: increasing sweep from −4° to 15.5°, then decreasing sweep back to 5°):
- P001–P049: surface taps. Tap coordinates come from the course workbook *SLT practical coordinates.xlsx*.
- P050–P097: wake rake total pressures.
- P098–P109: wake rake static pressures.
- P110–P113: unused.
- Lift and moment come from surface pressure integration. Drag comes from wake integration over the shared 43.5–175.5 mm probe coverage. Wall corrections follow Allen and Vincenti (NACA Report 782) and are applied to 2D only.

**3D test** (`raw_3D_data.txt`, 31 runs: increasing sweep from −4° to 17°, then decreasing sweep to 12°):
- Fy = lift, Fx = drag (wind axes, half-wing loads). Fz is unidentified, so no 3D pitching moment is reported.
- The fan speed went from 585 to 610 rpm at α ≈ 16°, so the decreasing sweep has about 4 % higher Re.
- Outputs: CL, CD, lift slope, τ, induced drag, and e from the drag polar.

`scripts/prepare_experimental_runs.py` regenerates the analysis CSVs from the raw exports plus the coordinate workbook. The CSVs in `data/raw/3d/` can be used directly.

## Numerical simulations

- **2D:** XFOIL (in XFLR5 v6.62) viscous polars, N_crit = 9, at Re = 1.7 × 10⁵, plus viscous and inviscid Cp distributions at α = 0°, 4° and 10°.
- **3D:** XFLR5 non-linear LLT at 16 m/s for the comparison with the experiment, and VLM2 at 16 m/s, both inviscid and with viscous drag, for the viscosity comparison.
- Solver output is converted into `data/raw/3d/numerical_polar.csv` with:
  ```
  python scripts/run.py import-polar --file xflr5/polars/<file>.txt --solver XFLR5-LLT --model 3d --regime viscous --reynolds 1.7e5
  ```
  Each call appends rows, so never import the same file twice.

## Key formulas

Details, units and sign conventions are in [`scripts/docs/calculations.md`](scripts/docs/calculations.md).

- ρ = p_atm/(R T), μ from Sutherland's law, q∞ = 0.211804 + 1.928442 ΔP_b + 1.879374 × 10⁻⁴ ΔP_b², U∞ = √(2q∞/ρ), Re = ρU∞c/μ
- 2D: Cn = ∮Cp dx, Ca = −∮Cp dz, Cl = Cn cos α − Ca sin α. Wake drag comes from the momentum deficit plus the static-pressure term.
- 3D: C_L = L/(q∞S), C_D = D/(q∞S), with half-wing loads doubled and the full-wing S.
- Efficiency: a = a₀ / (1 + a₀(1+τ)/(πA)), so τ = πA(1/a − 1/a₀) − 1. With δ = τ, C_Di = C_L²(1+δ)/(πA). The common linear fit range is −2° to 6° on the increasing sweeps.
