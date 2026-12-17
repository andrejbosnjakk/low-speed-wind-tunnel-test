import sys
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import pandas as pd


REPO = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"C:\low-speed-wind-tunnel-test")
DATA_DIR = REPO / "report" / "supporting-data"
HERE = Path(__file__).resolve().parent
XFOIL_FILE = HERE / "xfoil_cp.csv"

ANGLES_DEG = [0, 4, 8, 12]      # add 14 for the stall case: [0, 4, 8, 12, 14]
SWEEP = "up"

C_EXP = "#135680"               # measured: blue markers
C_XF = "#aa432b"                # XFOIL: red lines

OUT_NAME = "cp_xfoil_vs_experiment"

cp = pd.read_csv(DATA_DIR / "pressure_coefficients.csv")
ref = pd.read_csv(DATA_DIR / "reference_conditions.csv")
ref_2d = ref[(ref["model"] == "2d") & (ref["sweep"] == SWEEP)]
xf = pd.read_csv(XFOIL_FILE)


def find_run(alpha):
    match = ref_2d[(ref_2d["alpha_deg"] - alpha).abs() < 1e-6]
    if match.empty:
        raise SystemExit(f"No {SWEEP}-sweep run at alpha = {alpha} deg.")
    row = match.iloc[0]
    return row["run_id"], row["reynolds"]



plt.rcParams.update({"font.size": 10, "axes.labelsize": 11,
                     "legend.fontsize": 9, "pdf.fonttype": 42})

n = len(ANGLES_DEG)
ncols = 2
nrows = (n + 1) // ncols
fig, axes = plt.subplots(nrows, ncols, figsize=(7.4, 3.0 * nrows),
                         sharex=True, layout="constrained", squeeze=False)
axes = axes.flatten()

used = []
for ax, alpha in zip(axes, ANGLES_DEG):
    run_id, re = find_run(alpha)
    used.append((alpha, run_id, re))
    meas = cp[cp["run_id"] == run_id]
    xfa = xf[(xf["alpha_deg"] - alpha).abs() < 1e-6]
    if xfa.empty:
        print(f"Warning: no XFOIL data at alpha = {alpha} deg in {XFOIL_FILE.name}")

    # XFOIL lines first, measured markers on top
    for surface, ls in [("upper", "-"), ("lower", "--")]:
        g = xfa[xfa["surface"] == surface].sort_values("x_c")
        ax.plot(g["x_c"], -g["cp"], ls, color=C_XF, linewidth=1.4)

    for surface, face in [("upper", C_EXP), ("lower", "white")]:
        g = meas[meas["surface"] == surface].sort_values("x_c")
        if surface == "lower":
            g = g[g["x_c"] > 0]   # the leading-edge tap (x/c = 0) is shared; show it once, as upper
        ax.plot(g["x_c"], -g["cp"], linestyle="none", marker="o", markersize=4,
                markerfacecolor=face, markeredgecolor=C_EXP, markeredgewidth=1.0)

    ax.text(0.97, 0.94, rf"$\alpha = {alpha}^\circ$", transform=ax.transAxes,
            ha="right", va="top", fontsize=10,
            bbox=dict(facecolor="white", edgecolor="0.7", boxstyle="round,pad=0.25"))
    ax.axhline(0, color="0.4", linewidth=0.6)
    ax.grid(True, alpha=0.3)
    ax.set_xlim(-0.02, 1.02)

for ax in axes[n:]:            # hide an empty panel if the number of angles is odd
    ax.set_visible(False)
for i, ax in enumerate(axes[:n]):
    if i % ncols == 0:
        ax.set_ylabel(r"$-C_p$")
    if i >= n - ncols:
        ax.set_xlabel(r"$x/c$")
        ax.tick_params(labelbottom=True)

legend_items = [
    Line2D([0], [0], linestyle="none", marker="o", markerfacecolor=C_EXP,
           markeredgecolor=C_EXP, label="Experiment, upper"),
    Line2D([0], [0], linestyle="none", marker="o", markerfacecolor="white",
           markeredgecolor=C_EXP, label="Experiment, lower"),
    Line2D([0], [0], color=C_XF, linestyle="-", label="XFOIL, upper"),
    Line2D([0], [0], color=C_XF, linestyle="--", label="XFOIL, lower"),
]
fig.legend(handles=legend_items, loc="outside upper center", ncol=4, frameon=False)


fig.savefig(HERE / f"{OUT_NAME}.pdf", bbox_inches="tight")
fig.savefig(HERE / f"{OUT_NAME}.png", dpi=200, bbox_inches="tight")
plt.close(fig)

print(f"Saved: {HERE / (OUT_NAME + '.pdf')}")
print(f"Saved: {HERE / (OUT_NAME + '.png')}\n")
for alpha, run_id, re in used:
    print(f"alpha = {alpha:>4g} deg   run {run_id}   Re = {re:,.0f}")

re_min = min(r for *_, r in used) / 1e5
re_max = max(r for *_, r in used) / 1e5
re_txt = (rf"$Re = {re_min:.2f}\times10^5$" if f"{re_min:.2f}" == f"{re_max:.2f}"
          else rf"$Re = {re_min:.2f}$--${re_max:.2f}\times10^5$")
angles_txt = ", ".join(f"{a:g}" for a in ANGLES_DEG)
print("\nSuggested LaTeX caption:")
print(
    r"\caption{Measured and computed pressure distributions over the SD6060 airfoil at "
    rf"$\alpha = {angles_txt}^\circ$. Markers: experiment (increasing sweep, {re_txt}; "
    r"filled: upper surface, open: lower surface). Lines: viscous XFOIL at "
    r"$Re = 1.7\times10^5$, $M = 0.05$, $N_{crit} = 9$ (solid: upper surface, "
    r"dashed: lower surface).}"
)