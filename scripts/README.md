# AE2130-II analysis tools

The Python analysis and local dashboard live in `scripts/`. CSV templates are in `data/templates/` and the blank LaTeX scaffold is in `report/`. The analysis writes figures and tables together under `data/processed/analysis/` for review in the dashboard.

On Windows, run `scripts/setup.cmd` once, then double-click `scripts/start_dashboard.cmd`. On macOS or Linux, run these commands from the repository root with Python 3.11 or later:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
test -f scripts/config/project.json || cp scripts/config/project.example.json scripts/config/project.json
python scripts/run.py dashboard
```

Open `http://127.0.0.1:8765` while the dashboard is running. For command-line analysis use `python scripts/run.py analyze`. To try the workflow with synthetic data, run `python scripts/run.py demo` and select **Synthetic example** in the dashboard.

For 3D analysis, verify the prefilled full-wing geometry against the lab setup. Import run conditions and calibrated half-wing loads and tare using `runs.csv` and `balance.csv`. The pipeline doubles the corrected 3D loads after tare subtraction. Set `geometry.balance_load_basis` to `full_wing` only if your input loads and tare already represent the full wing. Keep the original tunnel export separately. Use [airfoil/sd6060.dat](../airfoil/sd6060.dat) for XFLR5 and the existing AVL model. The airfoil coordinates describe the solver geometry. Surface pressure integration still needs actual tap locations. Import XFLR5 or AVL polars using `numerical_polar.csv`. The efficiency calculation also needs processed 2D lift data in the selected pre-stall fit range. The pipeline currently derives those 2D coefficients from the 2D measurement CSVs.

See the [CSV guide](docs/csv-format.md) for the input mapping and [calculation notes](docs/calculations.md) for units, tare, moment reference, and correction assumptions. The lab exports may need conversion to the provided headers. Input data, local settings, and generated results stay local by default.

Run `python -m unittest discover -s scripts/tests -v` from the repository root to check the analysis code.
