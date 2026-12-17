from pathlib import Path
import shutil

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image

from build_pressure_comparison import build_pressure_figure

report = Path(__file__).resolve().parent
repo = report.parent
analysis = repo / "data/processed/analysis"
tables = analysis / "tables"
raw = repo / "data/raw/3d"
assets = report / "figures"
assets.mkdir(exist_ok=True)
for name in ["overlay_3d_cl_alpha","overlay_3d_drag_polar","overlay_3d_cdi_cl"]:
    shutil.copyfile(analysis / "figures" / f"{name}.pdf", assets / f"{name}.pdf")
photos = repo.parent / "Measurment images/3D"
for frame in [3, 13, 16]:
    with Image.open(next(photos.glob(f"{frame:02d}_*.jpg"))) as photo:
        photo.thumbnail((1400, 1400), Image.Resampling.LANCZOS)
        photo.convert("RGB").save(assets / f"tuft-{frame:02d}.jpg", quality=88, optimize=True)

plt.rcParams.update({"font.size": 10, "axes.labelsize": 11, "pdf.fonttype": 42})
colors = ["#135680","#aa432b","#407044","#6c4982","#55462b"]
angles = [0,4,10,12,15]
runs = [3,5,8,9,16]

def setup(ax, x, y):
    ax.set(xlabel=x, ylabel=y)
    ax.grid(alpha=.2)
    ax.set_axisbelow(True)

def save(fig, name):
    fig.savefig(assets / f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)

reference = pd.read_csv(report / "supporting-data" / "reference_conditions.csv")
fig, ax = plt.subplots(figsize=(6.8, 3.6), layout="constrained")
for direction, label, color, marker, style in [
    ("up", "Increasing", colors[0], "o", "-"),
    ("down", "Decreasing", colors[1], "s", "--"),
    ("turnaround", "Turnaround", colors[2], "^", "none"),
]:
    rows = reference[reference.model.eq("2d") & reference.sweep.eq(direction)]
    ax.plot(rows.alpha_deg, rows.static_difference_pa, linestyle=style, color=color,
            marker=marker, markersize=4, label=label)
setup(ax, r"$\alpha$ (deg)", r"Measured minus reference static pressure (Pa)")
ax.legend()
save(fig, "static_pressure_check")

loads = pd.read_csv(tables / "aerodynamic_coefficients.csv")
surface = loads.query("method == 'surface'")
section = loads.query("method == 'surface_wake'")
wake = pd.read_csv(tables / "wake_drag.csv")
cp = pd.read_csv(tables / "pressure_coefficients.csv")
polar = pd.read_csv(raw / "numerical_polar.csv").query("model == '2d'")
numcp = pd.read_csv(raw / "numerical_cp.csv").query("alpha_deg == 4")

fig, ax = plt.subplots(figsize=(6.8,3.5),layout="constrained")
for color, run, angle, marker in zip(colors,runs,angles,["o","s","^","D","v"]):
    rows = cp[cp.run_id.eq(f"2d_{run:02d}")]
    for side, style in [("upper","-"),("lower","--")]:
        g = rows[rows.surface.eq(side)].sort_values("x_c")
        ax.plot(g.x_c,g.cp,style,color=color,marker=marker,ms=3,
                label=f"{angle}°" if side == "upper" else "_nolegend_")
setup(ax,"$x/c$","$C_p$")
ax.invert_yaxis()
ax.legend(ncol=3,loc="lower right")
save(fig,"section-cp")

fig, ax = plt.subplots(figsize=(6.8,3.4),layout="constrained")
for color, run, angle, style in zip(colors,runs,angles,["-","--","-.",":","-"]):
    g = pd.read_csv(tables / f"wake_profile_{run:03d}.csv")
    ax.plot(g.y_m*1000,g.u_over_u_inf,style,color=color,label=f"{angle}°")
ax.axhline(1,color="0.35",lw=.7)
setup(ax,"Rake coordinate $y$ (mm)",r"$U/U_\infty$")
ax.legend(ncol=3,loc="lower right")
save(fig,"wake-profiles")

def points(ax, data, key, tag, color, marker):
    for branch, fill in [("up", "none"),("down", color)]:
        g = data[data.sweep.eq(branch)]
        ax.plot(g.alpha_deg,g[key],ls="none",marker=marker,ms=4,mec=color,mfc=fill,
                label=f"{tag} ({branch})")

fig, axs = plt.subplots(2,2,figsize=(7.3,5.25),layout="constrained")
for ax,key,symbol in zip(axs.flat,["cl","cd","cm_c4","x_cp_c"],
                         ["$C_l$","$C_d$","$C_{m,c/4}$","$x_{cp}/c$"]):
    src = surface if key != "x_cp_c" else surface[surface.cn.abs().ge(.1)]
    points(ax,src,key,"Pressure",colors[0],"o")
    if key in ["cl","cd"]:
        points(ax,section,key,"Pressure + wake" if key=="cl" else "Wake",colors[1],"s")
    setup(ax,r"$\alpha$ (deg)",symbol)
axs[0,1].legend(fontsize=8,loc="upper left")
save(fig,"section-loads")

fig, ax = plt.subplots(figsize=(6.7,3.05),layout="constrained")
for key,label,color,style in [("cd_momentum","Momentum deficit",colors[0],"--"),
                               ("cd_static","Static pressure",colors[1],":"),
                               ("cd_wake","Sum",colors[2],"-")]:
    g=wake[wake.sweep.eq("up")]
    ax.plot(g.alpha_deg,g[key],ls=style,color=color,marker="o",ms=3,label=label)
setup(ax,r"$\alpha$ (deg)","$C_d$")
ax.legend()
save(fig,"wake-terms")

sigma = np.pi**2 / 48 * (.16/.60)**2
solid = .264 * sigma
candidate = section.copy()
candidate["ewake"] = .16 * candidate.cd / (2*.60)
candidate["cl"] *= 1 - 2*(solid+candidate.ewake) - sigma
candidate["cd"] *= 1 - 2*(solid+candidate.ewake) - solid
fig, axs = plt.subplots(1,2,figsize=(7.3,2.9),layout="constrained")
for ax,key,sym in zip(axs,["cl","cd"],["$C_l$","$C_d$"]):
    for d,tag,color,mk,ls in [(section,"Uncorrected",colors[0],"o","-"),(candidate,"Correction scenario",colors[1],"s","--")]:
        g=d[d.sweep.eq("up")]
        ax.plot(g.alpha_deg,g[key],color=color,ls=ls,marker=mk,ms=3,mfc="none",label=tag)
    setup(ax,r"$\alpha$ (deg)",sym)
axs[1].legend(fontsize=8)
save(fig,"wall-sensitivity")
print(f"sigma={sigma:.6f}, solid={solid:.6f}")
print(candidate[candidate.sweep.eq("up") & candidate.alpha_deg.isin([4,10,14])][["alpha_deg","cl","cd","ewake"]].to_string(index=False))

fig, axs = plt.subplots(1,3,figsize=(7.8,3.15),layout="constrained")
for ax,key,sym in zip(axs,["cl","cd","cm_c4"],["$C_l$","$C_d$","$C_{m,c/4}$"]):
    points(ax,section,key,"Measured",colors[0],"o")
    g=polar[polar.alpha_deg.between(-4,16)]
    ax.plot(g.alpha_deg,g[key],color=colors[1],label="XFOIL viscous")
    setup(ax,r"$\alpha$ (deg)",sym)
axs[0].legend(fontsize=8,loc="lower right")
save(fig,"section-comparison")

fig, ax = plt.subplots(figsize=(6.8,3.55),layout="constrained")
for side, marker in [("upper","o"),("lower","s")]:
    g=cp[cp.run_id.eq("2d_05") & cp.surface.eq(side)]
    ax.plot(g.x_c,g.cp,ls="none",marker=marker,mfc="none",mec="black",ms=4,label=f"Measured {side}")
for kind,color,style in [("viscous",colors[0],"-"),("inviscid",colors[1],"--")]:
    for side in ["upper","lower"]:
        g=numcp[numcp.regime.eq(kind) & numcp.surface.eq(side)].sort_values("x_c")
        ax.plot(g.x_c,g.cp,ls=style,color=color,label=kind.capitalize() if side=="upper" else "_nolegend_")
setup(ax,"$x/c$","$C_p$")
ax.invert_yaxis()
ax.legend(ncol=2)
save(fig,"cp-solver")
build_pressure_figure()

fig, axs = plt.subplots(1,3,figsize=(8,2.0),layout="constrained")
x=np.linspace(0,1,160)
upper=.18*np.sqrt(x)*(1-x)+.025*np.sin(np.pi*x)
lower=-.09*np.sqrt(x)*(1-x)+.015*np.sin(np.pi*x)
for ax,title,split in zip(axs,["Low incidence","Intermediate incidence","High incidence"],[None,.62,.22]):
    ax.fill_between(x,lower,upper,color="0.9")
    ax.plot(x,upper,color="0.24",lw=1)
    ax.plot(x,lower,color="0.24",lw=1)
    back=np.linspace(0,1.32,180)
    base=np.interp(back,x,upper)
    if split is None:
        envelope=base+.025+.02*back
        label="Attached boundary layer"
        note_x=.52
    else:
        envelope=base+.026+.18*np.maximum(back-split,0)**1.15
        label="Possible separation" if split>.5 else "Separated shear layer"
        note_x=split
        ax.plot(split,np.interp(split,x,upper),"o",color=colors[1],ms=3)
        ax.fill_between(back,base,envelope,where=back>=split,color=colors[1],alpha=.12)
    ax.plot(back,envelope,color=colors[0],ls="--",lw=1.1)
    ax.annotate(label,xy=(note_x,np.interp(note_x,back,envelope)),xytext=(.08,.28),
                fontsize=8,arrowprops={"arrowstyle":"-","lw":.6})
    ax.annotate("Flow",xy=(.03,.14),xytext=(-.23,.14),fontsize=8,arrowprops={"arrowstyle":"->","lw":.6})
    ax.set(xlim=(-.25,1.34),ylim=(-.07,.37),title=title)
    ax.axis("off")
save(fig,"flow-regimes")



fig, axs = plt.subplots(1,3,figsize=(8,1.87),layout="constrained")
for ax,title,onset in zip(axs,["Low incidence","Intermediate incidence","High incidence"],[None,.76,.38]):
    ax.add_patch(plt.Rectangle((0,0),1.35,.66,fc="0.92",ec="0.22",lw=1))
    if onset is not None:
        span=np.linspace(0,1.35,100)
        line=.66*onset+.07*np.cos(span*2.05)
        ax.fill_between(span,line,.66,color=colors[1],alpha=.19)
        ax.plot(span,line,ls="--",color=colors[1],lw=1)
    for x0 in [.24,.67,1.09]:
        ax.annotate("",xy=(x0,.50 if onset is None else min(.46,.58*onset)),xytext=(x0,.10),
                    arrowprops={"arrowstyle":"->","color":colors[0],"lw":.9})
    ax.text(0,-.09,"Root",ha="left",fontsize=8)
    ax.text(1.35,-.09,"Tip",ha="right",fontsize=8)
    ax.set(xlim=(-.05,1.4),ylim=(-.16,.72),title=title)
    ax.axis("off")
save(fig,"wing-flow-regimes")
