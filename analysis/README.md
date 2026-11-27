# AE2130-II analysis tools

This folder contains the Python analysis pipeline, a local dashboard, CSV input templates, and a blank LaTeX report scaffold.

On Windows, run `setup.cmd` once, then double-click `start_dashboard.cmd`. On macOS or Linux, run these commands from this folder with Python 3.11 or later:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
test -f config/project.json || cp config/project.example.json config/project.json
python run.py dashboard
```

Open `http://127.0.0.1:8765` while the dashboard is running. For command-line analysis use `python run.py analyze`. To try the workflow with synthetic data, run `python run.py demo` and select **Synthetic example** in the dashboard.

For 3D analysis, enter the verified chord and mirrored full-wing span and area, then import run conditions and balance loads using `runs.csv` and `balance.csv`. If the corrected loads are for one half-wing, convert both the loads and corresponding tare to equivalent full-wing values for this configuration. Confirm the export convention first. Keep the original tunnel export separately. Import XFLR5 or AVL polars using `numerical_polar.csv`. The efficiency calculation also needs processed 2D lift data in the selected pre-stall fit range. The pipeline currently derives those 2D coefficients from the 2D measurement CSVs.

See the [CSV guide](docs/csv-format.md) for the input mapping and [calculation notes](docs/calculations.md) for units, tare, moment reference, and correction assumptions. The lab exports may need conversion to the provided headers. Input data, local settings, and generated results stay local by default.

Run `python -m unittest discover -s tests -v` from this folder to check the analysis code.
