##wake velocity profiles for alpha

import numpy as np
import pandas as pd  
import matplotlib.pyplot as plt 

ANGLES=[0, 4, 10, 15]

wake=pd.read_csv("data/raw/3d/wake.csv") #reads wake.csv into a table
ref=pd.read_csv("report/supporting-data/reference_conditions.csv") #read reference conditions into a table
ref=ref[(ref.model=="2d")&(ref.sweep=="up")] #2d run measured while alpha increases


fig, ax=plt.subplots(figsize=(6.4, 4.6))
markers=["o", "s", "^", "D", "v"]


for alpha, m in zip(ANGLES, markers):
    run = ref[ref.alpha_deg == alpha].iloc[0]
    q_inf = run.q_pa


    w = wake[wake.run_id == run.run_id].sort_values("y_m")

    
    u = np.sqrt(np.clip((w.pt_pa - w.ps_pa) / q_inf, 0, None))

    ax.plot(u, w.y_m * 1000, "-", marker=m, ms=4, label=rf"$\alpha = {alpha}^\circ$")
    print(f"alpha = {alpha:>2} deg: min U/U_inf = {u.min():.3f} "
          f"at y = {w.y_m.values[u.argmin()] * 1000:.1f} mm")

ax.axvline(1.0, color="k", lw=0.8)   #
ax.set_xlabel(r"$U/U_\infty$ (-)")
ax.set_ylabel(r"Rake position $y$ (mm)")
ax.grid(alpha=0.35)
ax.legend()
fig.savefig("wake-velocity.pdf", bbox_inches="tight")
print("Saved wake-velocity.pdf")