import sys
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
import pandas as pd


REPO = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"C:\low-speed-wind-tunnel-test")
DATA_DIR = REPO / "report" / "supporting-data"
SWEEP = "up"


LSB_REGIONS = {
    0: (0.69, 0.82, 0.91),   # plateau Cp ~ -0.26, recovery to Cp ~ +0.05
    4: (0.55, 0.69, 0.77),   # plateau Cp ~ -0.48, recovery to Cp ~ -0.11
    6: (0.51, 0.60, 0.64),   # plateau Cp ~ -0.62, recovery to Cp ~ -0.34
}

COLOURS = {0: "#135680", 4: "#aa432b", 6: "#407044"}
MARKERS = {0: "o", 4: "s", 6: "^"}

LABEL_POS = {0: (0.98, 0.08, "bottom"), 4: (0.98, 0.92, "top"), 6: (0.98, 0.92, "top")}
PLATEAU_FILL = "#f2c14e"     # yellow: laminar separation
RECOVERY_FILL = "#8fb8de"    # blue: transition + reattachment

OUT_DIR = Path(__file__).resolve().parent
OUT_NAME = "lsb_upper_surface"


cp = pd.read_csv(DATA_DIR / "pressure_coefficients.csv")
ref = pd.read_csv(DATA_DIR / "reference_conditions.csv")
ref_2d = ref[(ref["model"] == "2d") & (ref["sweep"] == SWEEP)]


def find_run(alpha):
    """Return (run_id, Reynolds number) of the run at this angle and sweep."""
    match = ref_2d[(ref_2d["alpha_deg"] - alpha).abs() < 1e-6]
    if match.empty:
        raise SystemExit(f"No {SWEEP}-sweep run found at alpha = {alpha} deg.")
    row = match.iloc[0]
    return row["run_id"], row["reynolds"]



plt.rcParams.update({
    "font.size": 10,
    "axes.labelsize": 12,
    "legend.fontsize": 9,
    "pdf.fonttype": 42,
})

angles = list(LSB_REGIONS.keys())
fig, axes = plt.subplots(len(angles), 1, figsize=(6.5, 7.2),
                         sharex=True, layout="constrained")

used = []   # (alpha, run_id, Re) for the caption
for ax, alpha in zip(axes, angles):
    run_id, re = find_run(alpha)
    used.append((alpha, run_id, re))

    upper = cp[(cp["run_id"] == run_id) & (cp["surface"] == "upper")].sort_values("x_c")
    x = upper["x_c"]
    minus_cp = -upper["cp"]

    x_plat_start, x_plat_end, x_rec_end = LSB_REGIONS[alpha]

    # Shaded regions (drawn first, so the data line sits on top)
    ax.axvspan(x_plat_start, x_plat_end, color=PLATEAU_FILL, alpha=0.35, linewidth=0)
    ax.axvspan(x_plat_end, x_rec_end, color=RECOVERY_FILL, alpha=0.45, linewidth=0)

    # Measured upper-surface -Cp: markers at the taps, straight lines between them
    ax.plot(x, minus_cp, "-", color=COLOURS[alpha], marker=MARKERS[alpha],
            markersize=4, linewidth=1.3)

    # Mean plateau level as a thin dashed line across the plateau
    in_plateau = (x >= x_plat_start - 1e-6) & (x <= x_plat_end + 1e-6)
    plateau_level = minus_cp[in_plateau].mean()
    ax.hlines(plateau_level, x_plat_start, x_plat_end, colors="0.25",
              linestyles="--", linewidth=0.9)

    # Panel label inside the axes (not a title, per Appendix C)
    lx, ly, lva = LABEL_POS[alpha]
    ax.text(lx, ly, rf"$\alpha = {alpha}^\circ$, $Re = {re/1e5:.2f}\times10^5$",
            transform=ax.transAxes, va=lva, ha="right", fontsize=10,
            bbox=dict(facecolor="white", edgecolor="0.7", boxstyle="round,pad=0.25"))

    ax.axhline(0, color="0.4", linewidth=0.6)
    ax.set_ylabel(r"$-C_p$ (upper surface)")
    ax.grid(True, alpha=0.3)
    ax.set_xlim(-0.02, 1.02)

axes[-1].set_xlabel(r"$x/c$")

# One legend for the whole figure, above the panels (so it covers no data)
legend_items = [
    Patch(facecolor=PLATEAU_FILL, alpha=0.35, label="Plateau: laminar separation"),
    Patch(facecolor=RECOVERY_FILL, alpha=0.45, label="Recovery: transition and reattachment"),
    Line2D([0], [0], color="0.25", linestyle="--", linewidth=0.9, label="Mean plateau level"),
]
fig.legend(handles=legend_items, loc="outside upper center", ncol=3, frameon=False)


pdf_path = OUT_DIR / f"{OUT_NAME}.pdf"
png_path = OUT_DIR / f"{OUT_NAME}.png"
fig.savefig(pdf_path, bbox_inches="tight")
fig.savefig(png_path, dpi=200, bbox_inches="tight")
plt.close(fig)


print(f"Saved: {pdf_path}")
print(f"Saved: {png_path}\n")
print(f"{'alpha':>5}  {'run':>6}  {'Re':>8}  {'plateau x/c':>13}  {'recovery x/c':>13}")
for alpha, run_id, re in used:
    s, e, r = LSB_REGIONS[alpha]
    print(f"{alpha:>5}  {run_id:>6}  {re:>8,.0f}  {s:.2f} - {e:.2f}    {e:.2f} - {r:.2f}")

re_min = min(re for _, _, re in used)
re_max = max(re for _, _, re in used)
if f"{re_min/1e5:.2f}" == f"{re_max/1e5:.2f}":
    re_text = rf"$Re = {re_min/1e5:.2f}\times10^5$"          # all runs round to the same value
else:
    re_text = rf"$Re = {re_min/1e5:.2f}$--${re_max/1e5:.2f}\times10^5$"
print("\nSuggested LaTeX caption:")
print(
    r"\caption{Measured upper-surface pressure distribution of the SD6060 airfoil at "
    r"$\alpha = 0^\circ$, $4^\circ$ and $6^\circ$ (increasing sweep, "
    rf"{re_text}). "
    r"Yellow: pressure plateau caused by laminar separation; blue: sharp pressure "
    r"recovery caused by transition and turbulent reattachment. Region limits are "
    r"set by the pressure-tap spacing.}"
)