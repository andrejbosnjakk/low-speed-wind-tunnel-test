# Comparison of the 2D aerodynamic forces: XFOIL vs wind tunnel experiment


import pandas as pd
import matplotlib.pyplot as plt


blue = "#1f5f8b"
red = "#c0392b"


exp = pd.read_csv("report/supporting-data/aerodynamic_coefficients.csv")
exp = exp[(exp["model"] == "2d") & (exp["method"] == "surface_wake")]
up = exp[exp["sweep"] == "up"].sort_values("alpha_deg")
down = exp[exp["sweep"] == "down"].sort_values("alpha_deg")

xfoil = pd.read_csv("data/raw/3d/numerical_polar.csv")
xfoil = xfoil[xfoil["model"] == "2d"].sort_values("alpha_deg")
xfoil = xfoil[xfoil["alpha_deg"] <= 16]          # same range as the experiment

fig, ax = plt.subplots(2, 2, figsize=(8, 7))


plots = [
    ("alpha_deg", "cl", r"$\alpha$ (deg)", r"$C_l$", "Lift", "top left"),
    ("cd", "cl", r"$C_d$", r"$C_l$", "Drag polar", "bottom right"),
    ("alpha_deg", "cd", r"$\alpha$ (deg)", r"$C_d$", "Drag", "top left"),
    ("alpha_deg", "cm_c4", r"$\alpha$ (deg)", r"$C_{m,c/4}$", "Moment", "bottom left"),
]

for a, (x, y, xlabel, ylabel, title, where) in zip(ax.flat, plots):
    a.plot(up[x], up[y], "o", color=blue, ms=5, label=r"Experiment, increasing $\alpha$")
    a.plot(down[x], down[y], "o", color=blue, mfc="white", ms=5, label=r"Experiment, decreasing $\alpha$")
    a.plot(xfoil[x], xfoil[y], "-", color=red, lw=1.5, label="XFOIL viscous")
    a.set_xlabel(xlabel)
    a.set_ylabel(ylabel)
    a.grid(alpha=0.3)
    a.axhline(0, color="grey", lw=0.6)
    
    if where == "top left":
        a.text(0.04, 0.94, title, transform=a.transAxes, ha="left", va="top",
               bbox=dict(boxstyle="round", fc="white", ec="lightgrey"))
    elif where == "bottom left":
        a.text(0.04, 0.06, title, transform=a.transAxes, ha="left", va="bottom",
               bbox=dict(boxstyle="round", fc="white", ec="lightgrey"))
    else:
        a.text(0.96, 0.06, title, transform=a.transAxes, ha="right", va="bottom",
               bbox=dict(boxstyle="round", fc="white", ec="lightgrey"))


handles, labels = ax[0, 0].get_legend_handles_labels()
fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False)

plt.tight_layout(rect=[0, 0, 1, 0.95])
plt.savefig("xfoil-vs-experiment.pdf", bbox_inches="tight")
print("plot saved as xfoil-vs-experiment.pdf")
