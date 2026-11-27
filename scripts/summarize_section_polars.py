"""Summarize the group's XFLR5 SD6060 section polars without extrapolating them."""
import argparse
import re
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
COLUMNS = ['alpha_deg', 'cl', 'cd', 'cd_pressure', 'cm', 'xtr_upper_c', 'xtr_lower_c']


def read_polar(path):
    source = path.read_text(encoding='utf-8-sig')
    condition = re.search(r'Mach\s*=\s*([\d.]+)\s+Re\s*=\s*([\d.]+)\s*e\s*([+-]?\d+)\s*Ncrit\s*=\s*([\d.]+)', source)
    if not condition or not re.search(r'^\s*Calculated polar for:\s*sd6060\s*$', source, re.I | re.M):
        raise ValueError(f'{path.name}: expected an SD6060 section polar with Mach, Re and Ncrit')
    header = next(i for i, line in enumerate(source.splitlines()) if re.match(r'\s*alpha\s+CL\s+CD\s+CDp\s+Cm\b', line))
    rows = [[float(word) for word in line.split()[:len(COLUMNS)]]
            for line in source.splitlines()[header+2:] if line.strip()]
    polar = pd.DataFrame(rows, columns=COLUMNS).sort_values('alpha_deg')
    if polar.empty or not np.isfinite(polar[COLUMNS]).all().all() or polar.alpha_deg.duplicated().any() or (polar.cd <= 0).any():
        raise ValueError(f'{path.name}: invalid polar rows')
    mach, re_base, re_exp, ncrit = condition.groups()
    return polar.assign(reynolds=round(float(re_base)*10**int(re_exp)), mach=float(mach),
                        ncrit=float(ncrit), source_file=path.name, lift_to_drag=polar.cl/polar.cd)


def lift_fit(polar, upper=4):
    selected = polar[polar.alpha_deg.between(0, upper)]
    if len(selected) < 3:
        raise ValueError('Need at least three points in the lift fit interval')
    x, y = np.deg2rad(selected.alpha_deg), selected.cl
    slope, intercept = np.polyfit(x, y, 1)
    r2 = 1 - np.sum((y - (slope*x + intercept))**2)/np.sum((y - y.mean())**2)
    return slope, np.rad2deg(-intercept/slope), r2, len(selected)


def summarize(polar):
    slope, zero, r2, n = lift_fit(polar)
    best, peak, low = (polar.loc[i] for i in [polar.lift_to_drag.idxmax(), polar.cl.idxmax(), polar.cd.idxmin()])
    zero_brackets = polar[(polar.cl.shift() < 0) & (polar.cl >= 0)]
    zero_crossing = np.nan
    if len(zero_brackets) == 1:
        i = polar.index.get_loc(zero_brackets.index[0])
        bracket = polar.iloc[i-1:i+1]
        zero_crossing = np.interp(0, bracket.cl, bracket.alpha_deg)
    return dict(reynolds=polar.reynolds.iloc[0], mach=polar.mach.iloc[0], ncrit=polar.ncrit.iloc[0],
                points=len(polar), alpha_min_deg=polar.alpha_deg.min(), alpha_max_deg=polar.alpha_deg.max(),
                a0_per_rad=slope, fit_r2=r2, fit_points=n, a0_0_to_3_per_rad=lift_fit(polar, 3)[0],
                a0_0_to_5_per_rad=lift_fit(polar, 5)[0], fit_zero_lift_deg=zero, bracketed_zero_lift_deg=zero_crossing,
                cl_peak_sample=peak.cl, alpha_at_peak_cl_deg=peak.alpha_deg,
                cd_min_sample=low.cd, alpha_at_min_cd_deg=low.alpha_deg,
                best_lift_to_drag=best.lift_to_drag, alpha_at_best_lift_to_drag_deg=best.alpha_deg)


def geometry(path):
    x, z = np.loadtxt(path, skiprows=1).T
    leading_edge = np.argmin(x)
    grid = np.linspace(x[leading_edge], min(x[0], x[-1]), 4001)
    upper = np.interp(grid, x[:leading_edge+1][::-1], z[:leading_edge+1][::-1])
    lower = np.interp(grid, x[leading_edge:], z[leading_edge:])
    thickness, camber = upper-lower, (upper+lower)/2
    i, j = np.argmax(thickness), np.argmax(camber)
    return dict(max_thickness_c=thickness[i], x_at_max_thickness_c=grid[i],
                max_camber_c=camber[j], x_at_max_camber_c=grid[j])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--polars', type=Path, default=ROOT/'xflr5/polars/Wind_tunnel_test')
    parser.add_argument('--output', type=Path, default=ROOT/'data/processed/section_polars')
    args = parser.parse_args()
    polars = sorted((read_polar(p) for p in args.polars.glob('*.txt')), key=lambda p: p.reynolds.iloc[0])
    if not polars:
        parser.error('No polar exports found')
    args.output.mkdir(parents=True, exist_ok=True)
    pd.concat(polars).to_csv(args.output/'section_polars.csv', index=False)
    pd.DataFrame(map(summarize, polars)).to_csv(args.output/'section_summary.csv', index=False)
    pd.DataFrame([geometry(ROOT/'airfoil/sd6060.dat')]).to_csv(args.output/'section_geometry.csv', index=False)
    fig, axes = plt.subplots(2, 2, figsize=(10, 7), layout='constrained')
    for polar in polars:
        reynolds = polar.reynolds.iloc[0]
        style = dict(lw=2 if reynolds==213000 else 1, alpha=1 if reynolds==213000 else .65)
        label = f'{reynolds/1000:g}k'
        axes[0,0].plot(polar.alpha_deg, polar.cl, label=label, **style)
        axes[0,1].plot(polar.cd, polar.cl, **style)
        axes[1,0].plot(polar.alpha_deg, polar.cm, **style)
        axes[1,1].plot(polar.alpha_deg, polar.xtr_upper_c, **style)
    axes[0,0].legend(title='Re', ncols=2, fontsize=8)
    for ax, xlabel, ylabel in zip(axes.flat, [r'$\alpha$ [deg]', '$C_d$ [-]', r'$\alpha$ [deg]', r'$\alpha$ [deg]'],
                                  ['$C_l$ [-]', '$C_l$ [-]', '$C_m$ [-]', r'Upper transition $x/c$ [-]']):
        ax.set(xlabel=xlabel, ylabel=ylabel)
        ax.grid(alpha=.24)
    fig.suptitle('SD6060 section polars · XFLR5 predictions')
    for extension in ('pdf', 'png'):
        fig.savefig(args.output/f'section_polars.{extension}', dpi=170)
    print(f'Summarized {len(polars)} section polars in {args.output}')


if __name__ == '__main__':
    main()
