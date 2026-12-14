"""Build the three LLT comparison PDFs for Group 6, Section 4.2.

Run python report/build_llt_figures.py from the repository root.
The processed LLT polar already uses the experimental reference area.
The tunnel induced drag is a provisional estimate using delta = tau,
not a separate force-balance measurement.
"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from matplotlib.ticker import MultipleLocator

REPORT = Path(__file__).resolve().parent
DATA = REPORT / "supporting-data"


def load_series(filename, filters, induced_column):
    with (DATA / filename).open(encoding="utf-8-sig", newline="") as source:
        rows = [row for row in csv.DictReader(source)
                if all(row[key] == value for key, value in filters.items())]
    if not rows or len({row.get("reynolds") for row in rows}) != 1:
        raise ValueError(f"Expected one matching series in {filename}")
    rows.sort(key=lambda row: float(row["alpha_deg"]))
    data = {key: np.array([float(row[key]) for row in rows])
            for key in ("alpha_deg", "cl", "cd", induced_column)}
    if len(np.unique(data["alpha_deg"])) != len(rows) or not all(np.isfinite(v).all() for v in data.values()):
        raise ValueError(f"Check for duplicate angles or non-finite data in {filename}")
    return data


def build_figures():
    llt = load_series("numerical_polars.csv",
                      {"model": "3d", "solver": "XFLR5 LLT", "regime": "viscous"}, "cdi")
    tunnel = load_series("induced_drag.csv",
                         {"model": "3d", "method": "balance", "sweep": "up"}, "cdi_estimate")
    output = REPORT / "figures"
    output.mkdir(exist_ok=True)
    for number, y, ylabel in [(1, "cl", r"$C_L$"), (2, "cd", r"$C_D$"), (3, "cdi", r"$C_{D_i}$")]:
        induced = y == "cdi"
        x = "cl" if induced else "alpha_deg"
        # Show positive lift for the induced-drag comparison and the tunnel
        # incidence range for the other plots. Do not extrapolate to stall.
        lower = 0 if induced else tunnel["alpha_deg"].min()
        sim = {k: v[llt[x] >= lower] for k, v in llt.items()}
        obs = {k: v[tunnel[x] >= lower] for k, v in tunnel.items()}
        fig, ax = plt.subplots(figsize=(7.2, 4.1), layout="constrained")
        ax.plot(obs[x], obs["cdi_estimate" if induced else y], "o", ms=4.5,
                color="#00699e", markerfacecolor="white", zorder=3,
                label="Lift-slope estimate (provisional)" if induced else "Wind tunnel (increasing angle)")
        ax.plot(sim[x], sim[y], color="#e24c15", lw=1.6, label="XFLR5 viscous LLT")
        ax.set_xlabel(r"$C_L$" if induced else r"Angle of attack $\alpha$ (°)")
        ax.set_ylabel(ylabel, rotation=0, labelpad=15)
        ax.xaxis.set_major_locator(MultipleLocator(0.1 if induced else 2))
        if induced:
            ax.set_xlim(left=0)
        if y != "cl":
            ax.set_ylim(bottom=0)
        ax.grid(color="#dce6eb", linewidth=0.6)
        ax.set_axisbelow(True)
        for spine in ax.spines.values():
            spine.set_color("#627684")
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1), ncol=2, frameon=False)
        fig.savefig(output / f"LLT-4-{number}.pdf", metadata={"CreationDate": None})
        plt.close(fig)


if __name__ == "__main__":
    build_figures()
