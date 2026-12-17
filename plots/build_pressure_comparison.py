"""Rebuild the additional-incidence pressure comparison from the report CSVs."""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def build_pressure_figure():
    report = Path(__file__).resolve().parent
    support = report / "supporting-data"
    with (support / "pressure_coefficients.csv").open(newline="", encoding="utf-8") as file:
        measured = list(csv.DictReader(file))
    with (support / "numerical_cp.csv").open(newline="", encoding="utf-8") as file:
        numerical = list(csv.DictReader(file))

    with plt.rc_context({"font.size": 10, "pdf.fonttype": 42}):
        fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9), layout="constrained")
        for ax, (angle, run) in zip(axes, [(0, "2d_03"), (10, "2d_08")]):
            for regime, color, style in [("viscous", "#135680", "-"), ("inviscid", "#aa432b", "--")]:
                for side in ("upper", "lower"):
                    points = sorted(
                        (float(row["x_c"]), float(row["cp"]))
                        for row in numerical
                        if float(row["alpha_deg"]) == angle and row["regime"] == regime
                        and row["surface"] == side
                    )
                    ax.plot(*zip(*points), style, color=color, linewidth=1.2,
                            label=regime.capitalize() if side == "upper" else "_nolegend_")
            for side, marker in [("upper", "o"), ("lower", "s")]:
                points = [(float(row["x_c"]), float(row["cp"])) for row in measured
                          if row["run_id"] == run and row["surface"] == side]
                ax.plot(*zip(*points), linestyle="none", marker=marker, color="black",
                        markerfacecolor="none", markersize=3.4, label=f"Measured {side}")
            ax.set(title=rf"$\alpha = {angle}^\circ$", xlabel="$x/c$", ylabel="$C_p$",
                   xlim=(-0.025, 1.025))
            ax.grid(alpha=0.2)
            ax.invert_yaxis()
        axes[1].legend(loc="upper right", fontsize=8, ncols=2)
        fig.savefig(report / "figures" / "cp-additional-incidences.pdf")
        plt.close(fig)


if __name__ == "__main__":
    build_pressure_figure()
