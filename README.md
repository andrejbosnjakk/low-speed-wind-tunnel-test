# AE2130-II Low-Speed Wind Tunnel Test, group 6

Shared repository for the whole group: the 2D airfoil test, the 3D wing test, the numerical simulations and the report. The measurements were taken on 27 November 2026 in the TU Delft low-speed tunnel (SLT) on an SD6060 model. The report is due 3 weeks after the test date: one report per group, 40 pages maximum for the body.

The compiled report is in [`report/main.pdf`](report/main.pdf).

## Repository layout

| Folder | Contents |
|---|---|
| `airfoil/` | `sd6060.dat` coordinates, used by XFOIL, XFLR5 and AVL |
| `data/raw/acquisition/2d/`, `3d/` | Original tunnel exports (`raw_2D_data.txt`, `raw_3D_data.txt`). Never edit these. |
| `data/raw/3d/` | Analysis input CSVs for **both** 2D and 3D: `runs.csv`, `surface.csv`, `wake.csv`, `balance.csv`, `numerical_polar.csv`, `numerical_cp.csv` |
| `data/templates/` | Empty CSV templates with the required headers |
| `data/processed/` | Pipeline output (figures and tables). Generated locally and not committed. |
| `scripts/` | Python analysis package (`windtunnel/`), config, tests, docs and Windows helper scripts |
| `xflr5/polars/` | XFLR5 project (`windtunnel.xfl`), foil polars at Re = 1.0 to 5.0 × 10⁵, LLT wing polar at 16 m/s, XFLR5 Cp data |
| `avl/` | AVL wing model `sd6060_wing.avl`; FT output goes in `avl/output/` |
| `report/` | LaTeX report: `main.tex`, one file per chapter in `sections/`, `figures/`, and `supporting-data/` CSVs |
| `DATA_PLAN.md` | What was measured, what is computed and which figure answers which report item |
| `CONTRIBUTIONS.md` | Task allocation. Mirror it in `report/sections/contributions.tex`. |

## Quick start (Windows)

1. Install Python 3.11+ and Git.
2. Clone the repository, then double-click `scripts\setup.cmd`. It creates `.venv`, installs numpy, pandas and matplotlib, and copies the config to `scripts\config\project.json`.
3. Double-click `scripts\analyze.cmd` to process all runs. Output goes to `data\processed\analysis\` (`figures\` as PDF/PNG/SVG, `tables\` as CSV/LaTeX).

On macOS or Linux, see [`scripts/README.md`](scripts/README.md). Check the code with `python -m unittest discover -s scripts/tests -v`.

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
- Fy = lift, Fx = drag (wind axes, half-wing loads). Fz is unidentified, so **no 3D pitching moment** is reported.
- The fan speed went from 585 to 610 rpm at α ≈ 16°, so the decreasing sweep has about 4 % higher Re.
- Outputs: CL, CD, lift slope, τ, induced drag, and e from the drag polar.

`scripts/prepare_experimental_runs.py` regenerates the analysis CSVs from the raw exports plus the coordinate workbook. The published CSVs in `data/raw/3d/` can be used directly.

## Numerical simulations

- **2D:** XFLR5/XFOIL foil polars, Ncrit = 9, at Re = 1.7 × 10⁵, plus paired viscous and inviscid Cp distributions at α = 0°, 4°, and 10° for the surface-pressure comparison.
- **3D:** XFLR5 LLT at 16 m/s (in `numerical_polar.csv`). Optional cross-checks with VLM, a 3D panel method or AVL.
- Moments about c/4: XFLR5 reference x = 0.04 m. AVL `Xref` = 0.04 is already set.
- Run solvers at the measured α values. The pipeline only compares points with exactly the same α and Re within 5 %.
- Convert solver output into `numerical_polar.csv`. Each call appends rows, so never import the same file twice:
  ```
  python scripts/run.py import-polar --file xflr5/polars/<file>.txt --solver XFLR5-LLT --model 3d --regime viscous --reynolds 1.7e5
  python scripts/run.py import-polar --file avl/output/avl_ft.txt --format avl --solver AVL --model 3d --regime inviscid --reynolds 1.7e5
  ```
- AVL: `avl sd6060_wing` → `oper` → `a a 4` → `x` → `ft`. Save all FT dumps into one file in `avl/output/`.

## Key formulas

Details, units and sign conventions are in [`scripts/docs/calculations.md`](scripts/docs/calculations.md).

- ρ = p_atm/(R T), μ from Sutherland's law, q∞ = 0.211804 + 1.928442 ΔP_b + 1.879374 × 10⁻⁴ ΔP_b², U∞ = √(2q∞/ρ), Re = ρU∞c/μ
- 2D: Cn = ∮Cp dx, Ca = −∮Cp dz, Cl = Cn cos α − Ca sin α. Wake drag comes from the momentum deficit plus the static-pressure term.
- 3D: C_L = L/(q∞S), C_D = D/(q∞S), with half-wing loads doubled and the full-wing S.
- Efficiency: a = a₀ / (1 + a₀(1+τ)/(πA)), so τ = πA(1/a − 1/a₀) − 1. With δ = τ, C_Di = C_L²(1+δ)/(πA). The common linear fit range is −2° to 6° on the increasing sweeps.

## Report

- Edit the chapter files in `report/sections/`. `main.tex` only includes them.
- Compile with `report\build.cmd` (needs pdflatex), or upload the `report/` folder to Overleaf with `main.tex` as the main file.
- Put the Brightspace cover form beside `main.tex` as `frontpage.pdf`. Otherwise the cover uses `personal-details.tex`.
- Fill in `sections/contributions.tex`. It is a compulsory appendix.
- Figures used by LaTeX live in `report/figures/`. If you regenerate them, copy them from `data/processed/analysis/figures/`.

## Open items (check with the supervisor)

- 2D flow-visualisation and transition records
- The definition of the tunnel-wall correction factors (σ, wake-blockage factor). `corrections.verified` is still `false` in the config.
- The reference area used in the XFLR5 wing polar
- What the 3D `Fz` channel is, and the balance moment reference point
- Whether the 3D balance loads already include turntable or support corrections

## Working with Git

- Always `git pull` before you start working and before you push.
- Commit small, focused changes with a clear message. Do not commit `scripts/config/project.json`, `.venv/` or `data/processed/`; `.gitignore` already excludes them.
- For larger changes to the analysis code, use a branch and a pull request so the change can be reviewed.
- Never edit the raw exports in `data/raw/acquisition/`.
