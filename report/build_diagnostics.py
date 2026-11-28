"""Rebuild report diagnostics from the normalized wind-tunnel analysis."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

report = Path(__file__).resolve().parent
analysis = report.parent / "data/processed/analysis/tables"
support = report / "supporting-data"
assets = report / "figures"
assets.mkdir(exist_ok=True)
c, area, span, height = .16, .132292, .8338, .60
ar = span**2/area
navy, rust, green, purple, grey = "#135680", "#ab402d", "#386843", "#694784", "#595959"
plt.rcParams.update({"font.size":11, "axes.labelsize":11, "pdf.fonttype":42})

def save(fig, name):
    fig.savefig(assets/f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)

def sub(*shape, size=(7.0, 5.3)):
    return plt.subplots(*shape, figsize=size, layout="constrained")

def axis(ax, x, y):
    ax.set(xlabel=x, ylabel=y)
    ax.grid(alpha=.18)
    ax.set_axisbelow(True)

def curve(ax, x, y, label=None, color=navy, ls="-", marker="o"):
    ax.plot(x, y, color=color, ls=ls, marker=marker, ms=4, mfc="white", label=label)

def branch(ax, frame, x, y):
    for direction, colour, ls, mark in (("up",navy,"-","o"),("down",rust,"--","s")):
        g = frame[frame.sweep.eq(direction)]
        curve(ax, g[x], g[y], direction.capitalize(), colour, ls, mark)

def read(name):
    return pd.read_csv(support/f"{name}.csv")

ref = read("reference_conditions")
coef = read("aerodynamic_coefficients")
section = coef.query("method == 'surface_wake'")
surface = coef.query("method == 'surface'")
wing = coef.query("method == 'balance'")
press = read("pressure_coefficients").merge(ref[["run_id","sweep"]],on="run_id")
polars = read("numerical_polars")
wake = read("wake_drag")
cp_solver = read("numerical_cp").query("alpha_deg == 4")
samples = [("2d_03",0,navy),("2d_08",10,green),("2d_12",14,purple),("2d_16",15,rust)]

fig, axs = sub(2,1,size=(7.0,4.7))
g = press[press.run_id.eq("2d_05")]
for side,color,mark in (("upper",navy,"o"),("lower",rust,"s")):
    gg=g[g.surface.eq(side)].sort_values("x_c")
    curve(axs[0],gg.x_c,gg.z_c,side.capitalize(),color,"-",mark)
axis(axs[0],"$x/c$","$z/c$")
axs[0].legend(loc="upper right")
for side,color,mark,y in (("upper",navy,"o",1),("lower",rust,"s",0)):
    gg=g[g.surface.eq(side)]
    curve(axs[1],gg.x_c,np.full(len(gg),y),None,color,"none",mark)
axs[1].set_yticks([0,1],["Lower","Upper"])
axs[1].set(ylim=(-.55,1.55),xlim=(-.025,1.025))
axis(axs[1],"$x/c$","Tap surface")
save(fig,"diagnostic-tap-layout")
print("tap counts and spacing")
for side,g in g.groupby("surface"):
    print(side,len(g), np.diff(np.sort(g.x_c)).max(),g[g.x_c.le(.10)].shape[0])

fig, axs = sub(2,1)
for model,color,mark in [("2d",navy,"o"),("3d",rust,"s")]:
    g=ref[ref.model.eq(model)].reset_index(drop=True)
    n=np.arange(1,len(g)+1)
    curve(axs[0],n,g.u_inf_m_s,model.upper(),color,marker=mark)
    curve(axs[1],n,g.reynolds/1e3,model.upper(),color,marker=mark)
axs[0].axhline(16,color=grey,ls=":",label="Nominal")
axis(axs[0],"Record index within configuration",r"$U_\infty$ (m/s)")
axis(axs[1],"Record index within configuration","$Re/10^3$")
axs[0].legend(ncols=3)
save(fig,"diagnostic-reference")

fig, axs = sub(2,1,size=(7.0,5.1))
for sample,angle,color in samples:
    g=press[press.run_id.eq(sample)]
    upper=g[g.surface.eq("upper")].sort_values("x_c")
    lower=g[g.surface.eq("lower")].sort_values("x_c")
    x=np.unique(np.r_[0,upper.x_c,lower.x_c,1])
    difference=np.interp(x,lower.x_c,lower.cp)-np.interp(x,upper.x_c,upper.cp)
    curve(axs[0],x,difference,f"{angle}°",color,marker=None)
    acc=np.r_[0,np.cumsum(np.diff(x)*(difference[1:]+difference[:-1])/2)]
    curve(axs[1],x,acc,None,color,marker=None)
    cn=float(section.loc[section.run_id.eq(sample),"cn"].iloc[0])
    print("loading",angle,"quarter",np.interp(.25,x,acc),"half",np.interp(.5,x,acc),"result",acc[-1], "Cn",cn)
axis(axs[0],"$x/c$",r"$C_{p,\mathrm{lower}}-C_{p,\mathrm{upper}}$")
axis(axs[1],"$x/c$","Cumulative normal coefficient")
axs[0].legend(ncols=4)
save(fig,"diagnostic-loading")

upper = press[press.surface.eq("upper")]
mins = upper.loc[upper.groupby("run_id").cp.idxmin()].copy()
fig, axs = sub(2,1,size=(7.0,4.8))
branch(axs[0],mins,"alpha_deg","cp")
branch(axs[1],mins,"alpha_deg","x_c")
axis(axs[0],r"$\alpha$ (deg)","Minimum sampled $C_p$")
axis(axs[1],r"$\alpha$ (deg)","Tap location $x/c$")
axs[0].legend()
save(fig,"diagnostic-suction")

refs = ref.set_index("run_id")
wake_metrics = []
wake_profiles = {}
for idx in range(1,40):
    profile = pd.read_csv(analysis/f"wake_profile_{idx:03d}.csv")
    run = profile.run_id.iloc[0]
    rr = refs.loc[run]
    wake_profiles[run]=profile
    yy=profile.y_m.to_numpy()
    uu=profile.u_over_u_inf.to_numpy()
    static=(rr.p_inf_pa-profile.ps_pa.to_numpy())/(rr.q_pa*c)
    momentum=2*uu*(1-uu)/c
    integral=lambda vals,y: np.trapezoid(vals,y)
    row={"run_id":run,"alpha_deg":rr.alpha_deg,"sweep":rr.sweep,"u_min":min(uu),
         "y_min_mm":1e3*yy[np.argmin(uu)],"edge_high_pct":100*(uu[-1]-1),"edge_low_pct":100*(uu[0]-1),
         "momentum_cd":integral(momentum,yy),"static_cd":integral(static,yy)}
    for dx in (0,.006,.012):
        start,end=yy[0]+dx,yy[-1]-dx
        inner=np.r_[start,yy[(yy>start)&(yy<end)],end]
        row[f"cd_trim_{round(dx*1000)}"]=integral(np.interp(inner,yy,static+momentum),inner)
    row["edge_max_pct"]=max(abs(row["edge_high_pct"]),abs(row["edge_low_pct"]))
    wake_metrics.append(row)
wm=pd.DataFrame(wake_metrics)
assert np.allclose(wm.merge(wake,on="run_id").cd_trim_0, wm.merge(wake,on="run_id").cd_wake)
wm.to_csv(support/"wake_diagnostics.csv",index=False)
print("wake selected")
print(wm[wm.run_id.isin([s[0] for s in samples]+["2d_05","2d_09"])].round(5).to_string(index=False))

fig, axs = sub(2,1, size=(7,5.3))
for run,angle,color in [samples[0],samples[1],samples[-1]]:
    g=wake_profiles[run]
    rr=refs.loc[run]
    local=g.u_over_u_inf
    yy=g.y_m*1000
    curve(axs[0],yy,2*local*(1-local),f"{angle}°",color,marker=None)
    curve(axs[1],yy,(rr.p_inf_pa-g.ps_pa)/rr.q_pa,None,color,marker=None)
for ax in axs:
    ax.axhline(0,color=grey,ls=":")
axis(axs[0],"$y$ (mm)",r"$2(U/U_\infty)(1-U/U_\infty)$")
axis(axs[1],"$y$ (mm)",r"$(p_\infty-p_s)/q_\infty$")
axs[0].legend(ncols=3)
save(fig,"diagnostic-wake-integrands")

fig, axs = sub(2,1)
branch(axs[0],wm,"alpha_deg","edge_max_pct")
axs[0].axhline(2,ls=":",color=grey,label="Edge criterion")
axs[0].legend(ncols=3)
up=wm[wm.sweep.eq("up")]
for dx,col,ls,mk in [(0,navy,"-","o"),(6,rust,"--","s"),(12,green,":","^")]:
    curve(axs[1],up.alpha_deg,up[f"cd_trim_{dx}"],f"{dx} mm per edge",col,ls,mk)
axs[1].legend(ncols=3)
axis(axs[0],r"$\alpha$ (deg)","Largest edge speed mismatch (%)")
axis(axs[1],r"$\alpha$ (deg)","Integrated wake $C_d$")
save(fig,"diagnostic-wake-coverage")

def exact_pairs(df, columns):
    up = df[df.sweep.eq("up")].set_index("alpha_deg")
    down = df[df.sweep.eq("down")].set_index("alpha_deg")
    return down[columns].subtract(up[columns],axis="index").dropna(how="all").sort_index()

pairs_2d=exact_pairs(section,["cl","cd","cm_c4"])
pairs_3d=exact_pairs(wing,["cl","cd"])
print("paired 2d",pairs_2d.round(5).to_string())
print("paired 3d",pairs_3d.round(5).to_string())
fig, axs=sub(2,2,size=(7.2,5.5))
for row,(pairs,model) in enumerate(((pairs_2d,"Airfoil"),(pairs_3d,"Wing"))):
    for j,(key,sym) in enumerate((("cl","l" if row==0 else "L"),("cd","d" if row==0 else "D"))):
        ax=axs[row,j]
        values=pairs[key].dropna()
        ax.axhline(0,color=grey,ls=":")
        curve(ax,values.index,values,model,navy if row==0 else rust,ls="none",marker="o" if j==0 else "s")
        ax.set_title(model,loc="left",fontsize=10)
        axis(ax,r"$\alpha$ (deg)",fr"$\Delta C_{sym}$, down $-$ up")
save(fig,"diagnostic-sweeps")

fig, axs=sub(2,1)
for ax,key,sym in zip(axs,["lift_n","drag_n"],["$L$ (N)","$D$ (N)"]):
    branch(ax,wing.reset_index(drop=True),"alpha_deg",key)
    axis(ax,r"$\alpha$ (deg)",sym)
axs[0].legend()
save(fig,"diagnostic-wing-forces")

fig, axs=sub(2,1,size=(7,5.0))
for data,key,lab,color,mark in [(section,"section","Airfoil",navy,"o"),(wing,"wing","Wing",rust,"s")]:
    g=data[data.sweep.eq("up") & data.cl.gt(0) & data.cd.gt(0)].copy()
    g["lift_drag"]=g.cl/g.cd
    curve(axs[0],g.alpha_deg,g.lift_drag,lab,color,"-",mark)
    if key=="wing":
        gg=g[g.alpha_deg.ge(10)]
        curve(axs[1],gg.alpha_deg,gg.cl,lab,color,"-",mark)
    else:
        gg=g[g.alpha_deg.ge(10)]
        curve(axs[1],gg.alpha_deg,gg.cl,lab,color,"-",mark)
    peak=g.loc[g.lift_drag.idxmax()]
    print("L/D",key,peak.alpha_deg,peak.lift_drag,peak.cl,peak.cd)
axis(axs[0],r"$\alpha$ (deg)","Lift-to-drag ratio")
axis(axs[1],r"$\alpha$ (deg)","Lift coefficient")
axs[0].legend()
save(fig,"diagnostic-performance")

common=np.array(sorted(set(section.query("sweep=='up'").alpha_deg)&set(wing.query("sweep=='up'").alpha_deg)))
window_rows=[]
for low in [-4,-2,0]:
    for high in [4,6,8]:
        angles=common[(common>=low)&(common<=high)]
        if len(angles)<4:
            continue
        sec=section[section.sweep.eq("up") & section.alpha_deg.isin(angles)].sort_values("alpha_deg")
        wi=wing[wing.sweep.eq("up") & wing.alpha_deg.isin(angles)].sort_values("alpha_deg")
        a0=np.polyfit(np.deg2rad(angles),sec.cl,1)[0]
        a=np.polyfit(np.deg2rad(angles),wi.cl,1)[0]
        tau=np.pi*ar*(1/a-1/a0)-1
        k,d0=np.polyfit(wi.cl**2,wi.cd,1)
        window_rows.append((low,high,len(angles),a0,a,tau,d0,k,1/(np.pi*ar*k)))
windows=pd.DataFrame(window_rows,columns=["alpha_min","alpha_max","count","a0","a","tau","cd0","k","e_polar"])
windows.to_csv(support/"lift_fit_window_diagnostics.csv",index=False)
print("fit choices",windows.round(5).to_string(index=False))
fig, axs=sub(2,1)
labels=[f"{low:g} to {high:g}°" for low,high in zip(windows.alpha_min,windows.alpha_max)]
ii=np.arange(len(labels))
curve(axs[0],ii,windows.a0,"Airfoil",navy,"none","o")
curve(axs[0],ii,windows.a,"Wing",rust,"none","s")
axs[0].legend()
curve(axs[1],ii,windows.tau,None,green,"none","D")
axs[1].axhline(0,color=grey,ls=":")
for ax in axs:
    ax.set_xticks(ii,labels)
axis(axs[0],"Fit interval (deg)",r"Lift slope (rad$^{-1}$)")
axis(axs[1],"Fit interval (deg)",r"$\tau$")
save(fig,"diagnostic-efficiency-fit")

diff=read("numerical_differences").merge(ref[["run_id","alpha_deg"]],on="run_id")
fig,axs=sub(3,1,size=(7,6.2))
for ax,key,sym in zip(axs,["delta_cl","delta_cd","delta_cm_c4"],["$C_l$","$C_d$","$C_{m,c/4}$"]):
    g=diff.query("model=='2d' and method=='surface_wake'").copy()
    g[key]=-g[key]
    branch(ax,g,"alpha_deg",key)
    ax.axhline(0,color=grey,ls=":")
    axis(ax,r"$\alpha$ (deg)",f"XFOIL $-$ test {sym}")
axs[0].legend()
save(fig,"diagnostic-section-residual")
g2=diff.query("model=='2d' and method=='surface_wake' and sweep=='up'")
print("2D resid pre",(-g2[g2.alpha_deg.le(8)][["delta_cl","delta_cd","delta_cm_c4"]]).agg(["mean","min","max"]).round(5).to_string())

fig,axs=sub(2,1)
cp_diff=[]
for side,col,mk in (("upper",navy,"o"),("lower",rust,"s")):
    obs=press[press.run_id.eq("2d_05") & press.surface.eq(side)].sort_values("x_c")
    for regime,ls in [("viscous","-"),("inviscid","--")]:
        n=cp_solver[cp_solver.surface.eq(side) & cp_solver.regime.eq(regime)].groupby("x_c",as_index=False).cp.mean().sort_values("x_c")
        mask=obs.x_c.between(n.x_c.min(),n.x_c.max())
        coord=obs.loc[mask,"x_c"]
        error=np.interp(coord,n.x_c,n.cp)-obs.loc[mask,"cp"]
        ax=axs[0] if side=="upper" else axs[1]
        curve(ax,coord,error,regime.capitalize(),col,ls,mk)
        cp_diff.append((side,regime,len(error),error.mean(),np.sqrt(np.mean(error**2))))
for ax,side in zip(axs,["Upper","Lower"]):
    ax.axhline(0,color=grey,ls=":")
    ax.set_title(side+" surface",loc="left",fontsize=10)
    axis(ax,"$x/c$","Solver $-$ test $C_p$")
axs[0].legend(ncols=2)
save(fig,"diagnostic-cp-residual")
print("Cp residual",cp_diff)

g=diff.query("model=='3d' and method=='balance'").copy()
fig,axs=sub(2,1,size=(7,5.0))
for ax,key,sym in zip(axs,["delta_cl","delta_cd"],["$C_L$","$C_D$"]):
    g[key]=-g[key]
    branch(ax,g,"alpha_deg",key)
    ax.axhline(0,ls=":",color=grey)
    axis(ax,r"$\alpha$ (deg)",f"LLT $-$ test {sym}")
axs[0].legend()
save(fig,"diagnostic-wing-residual")
print("wing signed",g[g.sweep.eq("up")][["delta_cl","delta_cd"]].agg(["mean","min","max"]).round(5).to_string())

llt=polars[polars.model.eq("3d")].sort_values("alpha_deg").copy()
llt["profile"]=llt.cd-llt.cdi
ind=read("induced_drag").query("sweep=='up'").sort_values("alpha_deg")
fig,axs=sub(2,1,size=(7,5.4))
for ax,wkey,nkey,sym in zip(axs,["cdi_estimate","cd_remainder_estimate"],["cdi","profile"],
                             ["$C_{Di}$","$C_D-C_{Di}$"]):
    gg=ind[ind.alpha_deg.le(13.4)]
    curve(ax,gg.alpha_deg,gg[wkey],"Inferred from test",navy,"none","o")
    ng=llt[llt.alpha_deg.between(-4,13.4)]
    curve(ax,ng.alpha_deg,ng[nkey],"XFLR5 LLT",rust,"-",None)
    axis(ax,r"$\alpha$ (deg)",sym)
axs[0].legend()
save(fig,"diagnostic-drag-partition")
print("LLT components",llt[llt.alpha_deg.isin([4,10,12])][["alpha_deg","cdi","profile"]].to_string(index=False))


# Probe how the inferred span factors respond to the measured inputs.
primary=windows.query("alpha_min==-2 and alpha_max==6").iloc[0]
a0_grid=np.linspace(4.9,6.4,160)
a_grid=np.linspace(3.75,4.85,160)
x,y=np.meshgrid(a0_grid,a_grid)
tau_map=np.pi*ar*(1/y-1/x)-1
fig,ax=sub(size=(7,4.9))
levels=np.arange(-.6,.81,.2)
contour=ax.contour(x,y,tau_map,levels=levels,colors=grey,linewidths=.8)
ax.clabel(contour,inline=True,fmt="%.1f")
zero=ax.contour(x,y,tau_map,levels=[0],colors=green,linewidths=2)
ax.clabel(zero,fmt={0:"Elliptic reference"})
curve(ax,windows.a0,windows.a,"Measured fit windows",navy,"none","o")
curve(ax,[primary.a0],[primary.a],"Primary interval",rust,"none","D")
ax.legend(loc="upper right")
axis(ax,r"Section slope $a_0$ (rad$^{-1}$)",r"Wing slope $a$ (rad$^{-1}$)")
save(fig,"diagnostic-tau-map")

sample=wing[wing.sweep.eq("up") & wing.alpha_deg.between(-2,6)].copy()
sample["cl2"]=sample.cl**2
sample["cd_fit"]=primary.cd0+primary.k*sample.cl2
profile=np.linspace(0,.34,100)
fig,axs=sub(2,1,size=(7,5.2))
curve(axs[0],sample.cl2,sample.cd,"Balance",navy,"none","o")
curve(axs[0],profile,primary.cd0+primary.k*profile,"Total-drag fit",rust,"-",None)
curve(axs[1],sample.alpha_deg,1e3*(sample.cd-sample.cd_fit),None,navy,"none","o")
axs[1].axhline(0,color=grey,ls=":")
axs[0].legend()
axis(axs[0],"$C_L^2$","$C_D$")
axis(axs[1],r"$\alpha$ (deg)",r"$(C_D-C_{D,\mathrm{fit}})\times 10^3$")
save(fig,"diagnostic-polar-residual")

# Compare at equal coefficient over the monotone pre-peak section branch.
sec=section[section.sweep.eq("up") & section.alpha_deg.between(-2,10)].sort_values("cl")
g=wing[wing.sweep.eq("up") & wing.alpha_deg.between(0,10)].sort_values("cl").copy()
assert sec.cl.is_monotonic_increasing and sec.cl.is_unique and g.cl.between(sec.cl.min(),sec.cl.max()).all()
g["section_cd_at_equal_cl"]=np.interp(g.cl,sec.cl,sec.cd)
g["wing_minus_section_cd"]=g.cd-g.section_cd_at_equal_cl
g["slope_based_cdi"]=(1+primary.tau)*g.cl**2/(np.pi*ar)
g[["alpha_deg","cl","cd","section_cd_at_equal_cl","wing_minus_section_cd","slope_based_cdi"]].to_csv(support/"equal_lift_drag_diagnostics.csv",index=False)
print("equal-lift diagnostic",g[["alpha_deg","cl","cd","section_cd_at_equal_cl","wing_minus_section_cd","slope_based_cdi"]].round(5).to_string(index=False))
fig,axs=sub(2,1,size=(7,5.3))
curve(axs[0],g.cl,g.cd,"Wing balance",navy,"-","o")
curve(axs[0],g.cl,g.section_cd_at_equal_cl,"Section wake at equal lift",green,"--","s")
curve(axs[1],g.cl,g.wing_minus_section_cd,"Wing minus section",navy,"-","o")
curve(axs[1],g.cl,g.slope_based_cdi,"Provisional induced drag",rust,"--","D")
axis(axs[0],"Lift coefficient","Drag coefficient")
axis(axs[1],"Lift coefficient","Drag contribution")
for ax in axs: ax.legend()
save(fig,"diagnostic-equal-lift")


case=section[section.sweep.eq("up")].copy()
sigma=np.pi**2*(c/height)**2/48
case["eps_solid"]=.264*sigma
case["eps_wake"]=c*case.cd/(2*height)
case["cl_scenario"]=case.cl*(1-2*(case.eps_solid+case.eps_wake)-sigma)
case["cd_scenario"]=case.cd*(1-3*case.eps_solid-2*case.eps_wake)
case[["alpha_deg","cl","cd","cl_scenario","cd_scenario","eps_solid","eps_wake"]].to_csv(support/"wall_scenario_diagnostics.csv",index=False)
fig,axs=sub(2,1,size=(7,5.4))
solver=polars[polars.model.eq("2d") & polars.alpha_deg.between(0,16)]
near=case[case.alpha_deg.between(0,16)]
for ax,key,sym in zip(axs,["cl","cd"],["$C_l$","$C_d$"]):
    curve(ax,near.alpha_deg,near[key],"Raw test",navy,"-","o")
    curve(ax,near.alpha_deg,near[key+"_scenario"],"Wall scenario",green,"--","s")
    curve(ax,solver.alpha_deg,solver[key],"XFOIL",rust,":",None)
    axis(ax,r"$\alpha$ (deg)",sym)
axs[0].legend(ncols=3)
save(fig,"diagnostic-wall-solver")


import sys
sys.path.insert(0,str(report.parent/"scripts"))
from summarize_section_polars import read_polar

xfoil=read_polar(report.parent/"xflr5/polars/Wind_tunnel_test/T1_Re0.170_M0.05_N9.0.txt")
xfoil=xfoil[xfoil.alpha_deg.between(-4,16)].copy()
xfoil["drag_remainder"]=xfoil.cd-xfoil.cd_pressure
xfoil[["alpha_deg","cl","cd","cd_pressure","drag_remainder","xtr_upper_c","xtr_lower_c"]].to_csv(
    support/"section_transition_diagnostics.csv",index=False)
fig,axs=sub(2,1,size=(7,5.5))
curve(axs[0],xfoil.alpha_deg,xfoil.xtr_upper_c,"Upper",navy,"-",None)
curve(axs[0],xfoil.alpha_deg,xfoil.xtr_lower_c,"Lower",rust,"--",None)
curve(axs[1],xfoil.alpha_deg,xfoil.cd,"Total",navy,"-",None)
curve(axs[1],xfoil.alpha_deg,xfoil.cd_pressure,"Pressure component",rust,"--",None)
curve(axs[1],xfoil.alpha_deg,xfoil.drag_remainder,"Remainder",green,":",None)
for ax in axs:
    ax.axvline(11.25,color=grey,ls=":",lw=1)
    ax.legend(loc="upper left",ncols=2)
axis(axs[0],r"$\alpha$ (deg)",r"Predicted $x_\mathrm{tr}/c$")
axis(axs[1],r"$\alpha$ (deg)","Drag coefficient")
save(fig,"diagnostic-section-transition")
