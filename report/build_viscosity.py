"""Run python report/build_viscosity.py to reproduce Section 5.2.

2D pressure uses measured taps and XFOIL at Re=170000. The 3D VLM2
exports use the rectangular XFLR5 reference area. Convert coefficients
once to the mirrored experimental wing area before comparing with balance
data. No stall extrapolation or interpolation across missing points.
"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import MultipleLocator

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "supporting-data"
POLARS = ROOT.parent / "xflr5/polars/Wind_tunnel_test"
OUT = ROOT / "figures"
AREA_RATIO = (0.834 * 0.160) / (2 * 0.066146)
BLUE, RED, TEAL = "#155B9B", "#CE491C", "#00796B"


def records(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def polar(regime):
    path = POLARS / f"VLM2_{regime}_16ms.txt"
    lines = path.read_text().splitlines()
    if "VLM2" not in lines[3] or ("Inviscid" in lines[3]) != (regime == "Inviscid"):
        raise ValueError(f"Unexpected analysis in {path}")
    if lines[7].split()[:6] != ["alpha", "Beta", "CL", "CDi", "CDv", "CD"]:
        raise ValueError(f"Unexpected column order in {path}")
    a, beta, cl, cdi, cdv, cd, speed = np.loadtxt(
        path, skiprows=8, usecols=(0, 1, 2, 3, 4, 5, 11), unpack=True
    )
    if not (np.all(speed == 16) and np.all(beta == 0) and np.allclose(np.diff(a), 0.1)):
        raise ValueError(f"Check speed, sideslip or angle spacing in {path}")
    np.testing.assert_allclose(cd, cdi + cdv, atol=1.1e-6, rtol=0)
    return a, cl * AREA_RATIO, cdi * AREA_RATIO, cdv * AREA_RATIO, cd * AREA_RATIO


def finish(fig, name, handles):
    fig.legend(handles=handles, loc="upper center", ncol=len(handles), frameon=False)
    for ax in fig.axes:
        ax.grid(color="#DEE6EB", lw=0.6)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(rect=(0, 0, 1, 0.91))
    fig.savefig(OUT / f"viscosity-{name}.pdf", metadata={"CreationDate": None})
    plt.close(fig)


def pressure():
    runs = {r["run_id"] for r in records("reference_conditions.csv")
            if r["model"] == "2d" and r["sweep"] == "up"}
    taps = [r for r in records("pressure_coefficients.csv") if r["run_id"] in runs]
    predictions = [r for r in records("numerical_cp.csv") if float(r["reynolds"]) == 170000]
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.9), sharex=True)
    for ax, alpha in zip(axes, [0, 4, 10]):
        for side, marker in [("upper", "o"), ("lower", "^")]:
            def points(rows):
                return np.array(sorted((float(r["x_c"]), float(r["cp"])) for r in rows
                                       if r["surface"] == side and float(r["alpha_deg"]) == alpha)).T

            x, y = points(taps)
            ax.plot(x, y, marker, ms=3.8, color=BLUE, mfc="white", zorder=3, label=f"Measured {side}")
            for mode, color, style in [("viscous", RED, "-"), ("inviscid", TEAL, "--")]:
                x, y = points(r for r in predictions if r["regime"] == mode)
                ax.plot(x, y, style, color=color, label=f"XFOIL {mode}")
        ax.set(title=rf"$\alpha={alpha}^\circ$", xlabel="$x/c$", xlim=(-0.03, 1.03))
        ax.invert_yaxis()
    axes[0].set_ylabel("$C_p$")
    lines = axes[0].lines
    finish(fig, "cp", [lines[i] for i in (0, 3, 1, 2)])


def wing():
    av, lv, iv, pv, dv = polar("Viscous")
    ai, li, ii, pi, di = polar("Inviscid")
    # Both VLM2 runs use the same potential-flow lift and induced drag.
    np.testing.assert_array_equal(ai[:len(av)], av)
    np.testing.assert_allclose([lv, iv], [li[:len(av)], ii[:len(av)]], atol=1e-6)
    np.testing.assert_allclose(pi, 0, atol=1e-6)
    angle, lift, drag = np.array([
        [float(r[k]) for k in ("alpha_deg", "cl", "cd")]
        for r in records("induced_drag.csv")
        if r["model"] == "3d" and r["method"] == "balance" and r["sweep"] == "up"
    ]).T
    for name, ylabel, measured, visc, inv in [
        ("lift", "$C_L$", lift, lv, li),
        ("drag", "$C_D$", drag, dv, di),
    ]:
        fig, ax = plt.subplots(figsize=(7.4, 4.2))
        ax.plot(angle, measured, "o", color=BLUE, mfc="white", ms=4.5, zorder=3, label="Tunnel (increasing angle)")
        ax.plot(av, visc, color=RED, lw=2.5, label="Viscous VLM2")
        ax.plot(ai, inv, "--", color=TEAL, lw=1.5, label="Inviscid VLM2")
        ax.set(xlabel=r"Angle of attack $\alpha$ (°)", ylabel=ylabel)
        ax.xaxis.set_major_locator(MultipleLocator(2))
        if name == "drag":
            ax.set_ylim(bottom=0)
        finish(fig, name, ax.lines)

    fig, ax = plt.subplots(figsize=(7.4, 4.2))
    ax.plot(av, dv, color=RED, label="Total drag")
    ax.plot(av, iv, "--", color=TEAL, label="Induced drag")
    ax.plot(av, pv, color=BLUE, label="Viscous profile drag")
    ax.set(xlabel=r"Angle of attack $\alpha$ (°)", ylabel="Drag coefficient", ylim=(0, None))
    ax.xaxis.set_major_locator(MultipleLocator(2))
    finish(fig, "components", ax.lines)
    print(f"VLM2: {len(av)} viscous and {len(ai)} inviscid points. Common range {av[0]} to {av[-1]} deg.")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    pressure()
    wing()
