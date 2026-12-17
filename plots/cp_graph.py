import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

REPO = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"C:\low-speed-wind-tunnel-test")
DATA_DIR = REPO / "report" / "supporting-data"

ANGLES_DEG = [0, 4, 10, 15]   # angles of attack to plot
SWEEP = "up"                  # "up" = increasing-alpha sweep, "down" = decreasing

COLOURS = ["#135680", "#aa432b", "#407044", "#6c4982", "#55462b", "#b07c00"]
MARKERS = ["o", "s", "^", "D", "v", "P"]

OUT_DIR = Path(__file__).resolve().parent
OUT_NAME = "cp_distribution"

cp = pd.read_csv(DATA_DIR / "pressure_coefficients.csv")
ref = pd.read_csv(DATA_DIR / "reference_conditions.csv")

ref_2d = ref[(ref["model"] == "2d") & (ref["sweep"] == SWEEP)]


selected = []   # list of (alpha, run_id, Re)
for alpha in ANGLES_DEG:
    match = ref_2d[(ref_2d["alpha_deg"] - alpha).abs() < 1e-6]
    if match.empty:
        print(f"Warning: no {SWEEP}-sweep run at alpha = {alpha} deg, skipped.")
        continue
    row = match.iloc[0]
    selected.append((alpha, row["run_id"], row["reynolds"]))

if not selected:
    raise SystemExit("None of the requested angles were found. Check ANGLES_DEG and SWEEP.")

plt.rcParams.update({
    "font.size": 10,
    "axes.labelsize": 12,
    "legend.fontsize": 9,
    "pdf.fonttype": 42,      # keeps text editable/searchable in the PDF
})

fig, ax = plt.subplots(figsize=(6.5, 4.0), layout="constrained")

for i, (alpha, run_id, re) in enumerate(selected):
    colour = COLOURS[i % len(COLOURS)]
    marker = MARKERS[i % len(MARKERS)]
    run = cp[cp["run_id"] == run_id]

    for surface, linestyle in [("upper", "-"), ("lower", "--")]:
        side = run[run["surface"] == surface].sort_values("x_c")
        ax.plot(
            side["x_c"],
            -side["cp"],                      # plot -Cp, so suction is up
            linestyle=linestyle,
            color=colour,
            marker=marker,
            markersize=3.5,
            markerfacecolor=colour if surface == "upper" else "white",
            linewidth=1.2,
            label=rf"$\alpha = {alpha:g}^\circ$" if surface == "upper" else "_nolegend_",
        )

# Legend entries that explain the line styles
ax.plot([], [], "k-", linewidth=1.2, label="Upper surface")
ax.plot([], [], "k--", linewidth=1.2, label="Lower surface")

ax.axhline(0, color="0.4", linewidth=0.6)
ax.set_xlabel(r"$x/c$")
ax.set_ylabel(r"$-C_p$")
ax.set_xlim(-0.02, 1.02)   # small margin so the leading-edge taps are visible
ax.grid(True, which="major", alpha=0.3)   # horizontal AND vertical grid lines
ax.legend(ncol=2, loc="upper right", frameon=True)


pdf_path = OUT_DIR / f"{OUT_NAME}.pdf"
png_path = OUT_DIR / f"{OUT_NAME}.png"
fig.savefig(pdf_path, bbox_inches="tight")
fig.savefig(png_path, dpi=200, bbox_inches="tight")
plt.close(fig)


re_values = [re for _, _, re in selected]
re_min, re_max = min(re_values), max(re_values)
angle_list = ", ".join(f"{a:g}" for a, _, _ in selected)
sweep_word = "increasing" if SWEEP == "up" else "decreasing"

print(f"Saved: {pdf_path}")
print(f"Saved: {png_path}")
print("\nRuns used:")
for alpha, run_id, re in selected:
    print(f"  alpha = {alpha:>5g} deg   run {run_id}   Re = {re:,.0f}")

print("\nSuggested LaTeX caption:")
print(
    r"\caption{Measured pressure distribution over the SD6060 airfoil at "
    rf"$\alpha = {angle_list}^\circ$ ({sweep_word} sweep), "
    rf"$Re = {re_min/1e5:.2f}$--${re_max/1e5:.2f} \times 10^5$. "
    r"Solid lines: upper surface; dashed lines: lower surface. "
    r"Markers indicate the pressure-tap locations.}"
)
