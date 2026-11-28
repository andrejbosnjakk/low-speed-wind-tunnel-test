AE2130-II Low-speed wind tunnel test, group 6

Open main.pdf for the compiled report. It has 38 pages under the course
counting rules, including references, and 44 pages in all.

Compile main.tex from this directory using build.cmd (requires pdflatex).
The project also compiles using Tectonic or the Codex LaTeX editor.
For Overleaf, upload the source ZIP as a project and choose main.tex.
All figures used by LaTeX are bundled in figures/.

Edit cover fields in personal-details.tex. The supervisor and delivery date
were intentionally left blank. The cover is the project's LaTeX adaptation
of the Brightspace form.

The supporting-data directory contains the run-level CSVs behind the
results and tables. The rebuild script build_figures.py works from this
report directory in the original course workspace and uses the existing
processed analysis and lab photographs. The companion build_diagnostics.py
adds measured-data diagnostics and needs the full pipeline outputs.

The report documents the remaining verification items: 2D flow-visualization
and transition records, the tunnel-wall correction definition, the XFLR5
reference-area setting, and the 3D balance moment channel. The wall
correction in the report is an explicitly identified sensitivity estimate.
