#graph for center of pressure as function of alpha
import pandas as pd
import matplotlib.pyplot as plt

#to work with the 2d coeff
data=pd.read_csv("report/supporting-data/aerodynamic_coefficients.csv")
data=data[(data.model=="2d") & (data.method=="surface_wake")]

#keep only alpha>0 and |Cn|>=0.1 so the code doesnt fail
data=data[(data.alpha_deg>=0)&(data.cn.abs()>=0.1)]

fig, ax=plt.subplots(figsize=(6.4,4.6))

for sweep, label, marker, colour, face in [
    ("up", r"Increasing $\alpha$", "o", "#1f4e9c", "#1f4e9c"),
    ("down", r"Decreasing $\alpha$", "s", "#c0392b", "none"),
]:
    d=data[data.sweep==sweep].sort_values("alpha_deg")
    ax.plot(d.alpha_deg, d.x_cp_c, "-", marker=marker, ms=4,
            color=colour, mfc=face, label=label)

ax.axhline(0.25, color="k", lw=0.8, ls="--", label=r"$x/c = 0.25$")


ax.set_xlabel(r"$\alpha$ (deg)")
ax.set_ylabel(r"$x_{cp}/c$ (-)")
ax.grid(alpha=0.35)
ax.legend()
fig.savefig("centre-of-pressure.pdf", bbox_inches="tight")
print("Saved centre-of-pressure.pdf")
