from pathlib import Path
import re
import matplotlib.pyplot as plt

half_span = 0.4169  # m (full span b = 0.8338 m)
target_alphas = [-3.0, 5.0, 12.0]  # degrees
script_dir = Path(__file__).resolve().parent

search_dirs = [
    script_dir,
    script_dir.parent,
    Path.cwd(),
    Path.home() / "Downloads",
]

found_files = {}
for folder in search_dirs:
    if folder.exists():
        for p in folder.glob("MainWing*.txt"):
            found_files[p.name] = p.resolve()

if not found_files:
    raise FileNotFoundError(
        "No 'MainWing*.txt' files found in plots/spanwise_cl, repo root, current folder, or Downloads."
    )


def parse_file(filepath: Path, half_span_m: float):
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        lines = [line.strip() for line in f if line.strip()]

    alpha_val = None
    for line in lines[:20]:
        m = re.search(r"Alpha\s*=\s*([+-]?\d+(?:\.\d+)?)", line, re.IGNORECASE)
        if m:
            alpha_val = float(m.group(1))
            break
    if alpha_val is None:
        m = re.search(r"_a=([+-]?\d+(?:\.\d+)?)", filepath.name)
        if m:
            alpha_val = float(m.group(1))

    header_idx = next(i for i, line in enumerate(lines) if line.startswith("y-span"))
    columns = lines[header_idx].split()
    y_idx = columns.index("y-span")
    cl_idx = columns.index("Cl")

    points = []
    for line in lines[header_idx + 1 :]:
        parts = line.split()
        if len(parts) < len(columns):
            break
        try:
            vals = [float(x) for x in parts[: len(columns)]]
        except ValueError:
            break
        points.append((abs(vals[y_idx]) / half_span_m, vals[cl_idx]))

    points.sort(key=lambda pair: pair[0])
    y_norm = [p[0] for p in points]
    cl_vals = [p[1] for p in points]
    return alpha_val, y_norm, cl_vals


parsed = []
for name, fpath in sorted(found_files.items()):
    alpha_val, y_norm, cl_vals = parse_file(fpath, half_span)
    if alpha_val is not None:
        parsed.append((alpha_val, name, y_norm, cl_vals))

# Match each requested target angle (-3, 5, 12) to the closest available exported file
selected = []
for target in target_alphas:
    if not parsed:
        break
    best = min(parsed, key=lambda item: abs(item[0] - target))
    if abs(best[0] - target) <= 0.5:
        selected.append(best)
    else:
        print(
            f"Warning: No exported file near alpha = {target:.1f} deg found "
            f"(closest available is {best[0]:.2f} deg in {best[1]})."
        )

if not selected:
    selected = sorted(parsed, key=lambda item: item[0])[:3]

print("Plotting angles:")
for alpha_val, name, _, _ in selected:
    print(f"  - alpha = {alpha_val:.2f} deg ({name})")

all_cl = [val for _, _, _, cl in selected for val in cl]
y_min, y_max = min(all_cl), max(all_cl)
pad = 0.08 * (y_max - y_min if y_max != y_min else 0.1)

n_plots = len(selected)
fig, axes = plt.subplots(
    1,
    n_plots,
    figsize=(4.6 * n_plots, 4.0),
    dpi=150,
    sharex=True,
    sharey=True,
)
if n_plots == 1:
    axes = [axes]

for ax, (alpha_val, _, y_norm, cl_vals) in zip(axes, selected):
    ax.plot(y_norm, cl_vals, marker="o", markersize=3, linewidth=1.5)
    ax.set_title(
        f"3D Spanwise Distribution XFLR5 Model\n($\\alpha = {alpha_val:.2f}^\\circ$)",
        fontsize=8.5,
        pad=8,
    )
    ax.set_xlabel(r"$|y| / (b/2)$", fontsize=8.5, labelpad=6)
    ax.set_xlim(0, 1.04)
    ax.set_ylim(y_min - pad, y_max + pad)
    ax.tick_params(labelsize=8)
    ax.grid(True, linestyle="--", alpha=0.5)

axes[0].set_ylabel(r"Local Lift Coefficient $c_l$", fontsize=8.5, labelpad=6)

fig.subplots_adjust(left=0.07, right=0.98, top=0.80, bottom=0.18, wspace=0.16)
out_path = script_dir / "sd6060_spanwise_comparison.png"
plt.savefig(out_path, dpi=300, bbox_inches="tight", pad_inches=0.18)
print(f"Saved figure to: {out_path}")
plt.show()