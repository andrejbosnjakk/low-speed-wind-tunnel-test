# AE2130-II Low-Speed Wind Tunnel Test, group 6

Code and data for the group 6 report of the TU Delft course AE2130-II. An SD6060 model was tested in the TU Delft low-speed tunnel (SLT) on 27 November 2026, as a 2D airfoil and as a 3D reflection-plate half-wing, and compared with XFOIL and XFLR5 v6.62.

## Contents

| Folder | Contents |
|---|---|
| `data/raw/acquisition/` | Original tunnel exports of the 2D and 3D tests, unedited |
| `data/raw/3d/` | Analysis input CSVs for both tests (runs, surface pressures, wake rake, balance, numerical results) |
| `data/processed/` | Derived ambient and reference conditions |
| `scripts/` | Analysis package: reference conditions, pressure and wake integration, wall corrections, balance reduction, lift slopes, τ and induced drag, with tests |
| `plots/` | Scripts that produce the result figures, and the CSVs they read |
| `xflr5/polars/` | XFLR5 project, XFOIL polars and Cp distributions, LLT and VLM2 wing polars |
| `airfoil/` | SD6060 coordinates |

## Usage

Requires Python 3.11 or later.

**Windows:** run `scripts\setup.cmd` once, then `scripts\analyze.cmd`.

**macOS / Linux**, from the repository root:
```
python -m pip install -r requirements.txt
cp scripts/config/project.example.json scripts/config/project.json
python scripts/run.py analyze
```

The results go to `data/processed/analysis/` as figures and tables. To regenerate the report figures afterwards, run the scripts in `plots/` from the repository root. They write their output to `plots/figures/`:

| Script | Figures |
|---|---|
| `plots/build_llt_figures.py` | 3D wing vs XFLR5 LLT: lift, drag, induced drag |
| `plots/build_viscosity.py` | Viscous vs inviscid XFOIL and VLM2 |
| `plots/build_pressure_comparison.py` | Measured vs XFOIL pressure distributions |
| `plots/build_diagnostics.py` | Wake coverage, fit windows, wall corrections, residuals |
| `plots/build_figures.py` | Remaining figures (also needs the tuft photos, which are not included) |
| `plots/spanwise_cl/sect5.py` | Spanwise lift distribution |
| `scripts/centre_of_pressure.py` | Centre of pressure |

To run the tests: `python -m unittest discover -s scripts/tests`

## Notes on the data

- **Model:** chord 0.16 m. The 2D model has a 0.40 m span. The 3D half-wing has a 0.4169 m semi-span; coefficients use the mirrored full wing (S = 0.132292 m², aspect ratio 5.26).
- **Test conditions:** about 16 m/s, Re ≈ 1.7 × 10⁵.
- **2D channels:** P001–P049 are surface taps, P050–P097 wake rake total pressures, P098–P109 wake rake static pressures.
- **3D channels:** Fy is lift and Fx is drag (wind axes, half-wing loads). Fz is unidentified, so no 3D pitching moment is reported.
- **`P_bar`** in the raw exports is in hPa, although the header says Pa.

Formulas, units and sign conventions are documented in [`scripts/docs/calculations.md`](scripts/docs/calculations.md).
