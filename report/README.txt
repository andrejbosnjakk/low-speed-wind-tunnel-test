AE2130-II Low-speed wind tunnel test, group 6

Open main.pdf for the current compiled report. The 40-page body includes
references. The complete PDF has 47 pages.

Compile main.tex from this directory using build.cmd (requires pdflatex).
The project also compiles using Tectonic or the Codex LaTeX editor.
For Overleaf, upload the source ZIP as a project and choose main.tex.
All figures used by LaTeX are bundled in figures/.

Place the completed standard Brightspace form beside main.tex as
frontpage.pdf to use it as the cover. Otherwise the LaTeX cover uses the
group roster in personal-details.tex. The delivery date and unconfirmed
student details are blank. Fill in the contribution table in
sections/contributions.tex.

The supporting-data directory contains the run-level CSVs behind the
results and tables. Run build_pressure_comparison.py with Matplotlib to
rebuild the 0- and 10-degree pressure figure from the bundled CSVs.
The rebuild script build_figures.py works from this
report directory in the original course workspace and uses the existing
processed analysis and lab photographs. The companion build_diagnostics.py
adds measured-data diagnostics and needs the full pipeline outputs.

The report documents the remaining verification items: 2D flow-visualization
and transition records, the tunnel-wall correction definition, the XFLR5
reference-area setting, and the 3D balance moment channel. The wall
correction in the report is an explicitly identified sensitivity estimate.
