# AE2130-II analysis tools

The Python analysis writes figures and tables to `data/processed/analysis/`. Open [`report/main.tex`](../report/main.tex) to work on the report, or run `report/build.cmd` on Windows to compile it with a local LaTeX installation. The CSV templates are in `data/templates/`.

On Windows, run `scripts/setup.cmd` once, then run `scripts/analyze.cmd` after the inputs are ready. On macOS or Linux, run these commands from the repository root with Python 3.11 or later:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
test -f scripts/config/project.json || cp scripts/config/project.example.json scripts/config/project.json
python scripts/run.py analyze
```

Figures are available as PDF, PNG and SVG under `data/processed/analysis/figures/`. Tables are available as CSV and LaTeX under `data/processed/analysis/tables/`. For a software check with synthetic data, run `python scripts/run.py demo` and open `data/processed/demo/analysis/`.

## 27 November campaign

To reproduce the campaign with copies of the original lab exports, place them at these local paths:

- data/raw/acquisition/2d/raw_2D_data.txt
- data/raw/acquisition/2d/SLT practical coordinates.xlsx
- data/raw/acquisition/3d/raw_3D_data.txt

Run python scripts/prepare_experimental_runs.py from a clean checkout after installing the dependencies and before creating scripts/config/project.json. It writes the normalized measurement CSVs, converts the tracked pressure distribution to numerical_cp.csv and creates the campaign configuration. It refuses to overwrite local files.

The repository already includes data/raw/3d/numerical_polar.csv with the corrected XFLR5 section sweep at Re = 170,000 and the viscous wing LLT sweep at 16 m/s. Its source files are xflr5/polars/Wind_tunnel_test/T1_Re0.170_M0.05_N9.0.txt and T1-16_0 m_s-LLT.txt in the same directory. The wing values for lift, total drag, and induced drag use the lab's full-wing area basis, with factor 0.133408 / 0.132292 assuming the solver used the rectangular model area. The wing Reynolds number, 167,801, is estimated from the solver speed, chord and mean measured air properties. The wing moment was omitted because its reference is unverified.

After preparation, run python scripts/run.py analyze. Original measurements and processed campaign outputs stay local.

For 3D analysis, verify the prefilled full-wing geometry against the lab setup. Import run conditions and calibrated half-wing loads and tare using `runs.csv` and `balance.csv`. The pipeline doubles the corrected 3D loads after tare subtraction. Set `geometry.balance_load_basis` to `full_wing` only if your input loads and tare already represent the full wing. Keep the original tunnel export separately. Use [airfoil/sd6060.dat](../airfoil/sd6060.dat) for XFLR5 and the existing AVL model. The airfoil coordinates describe the solver geometry. Surface pressure integration still needs actual tap locations. Import XFLR5 or AVL polars using `numerical_polar.csv`. The efficiency calculation also needs processed 2D lift data in the selected pre-stall fit range. The pipeline currently derives those 2D coefficients from the 2D measurement CSVs.

Also fill the `balance` block in `scripts/config/project.json`:
- `axes`: `wind` if the `lift_n`/`drag_n` columns are lift/drag, `body` if they are normal/axial force.
- `moment_reference_x_c`: x/c of the balance moment axis (e.g. turntable centre), 0.25 if the export is already about c/4.

The pipeline subtracts the tare in balance axes, scales half-wing loads, converts to wind axes and transfers the moment to c/4. Keep the original tunnel export separately. Use [airfoil/sd6060.dat](../airfoil/sd6060.dat) for XFLR5 and the existing AVL model. The airfoil coordinates describe the solver geometry. Surface pressure integration still needs actual tap locations.

Convert solver output with `python scripts/run.py import-polar --file ... --solver ... --model 3d --regime viscous --reynolds ...` (add `--format avl` for concatenated AVL `FT` dumps); rows are appended to `data/raw/3d/numerical_polar.csv`. Run solvers at the measured α values: comparisons only use exact-α matches within 5 % Re. The efficiency calculation also needs processed 2D lift data in the selected pre-stall fit range. Combined report figures (`overlay_3d_*`, `drag_polar_fit_3d`) appear once 3D balance data exists.

See the [CSV guide](docs/csv-format.md) for the input mapping and [calculation notes](docs/calculations.md) for units, tare, moment reference, and correction assumptions. The lab exports may need conversion to the provided headers. Input data, local settings, and generated results stay local by default.

Run `python -m unittest discover -s scripts/tests -v` from the repository root to check the analysis code.
