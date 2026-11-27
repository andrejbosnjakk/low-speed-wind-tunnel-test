"""SI units throughout. See docs/calculations.md for conventions and sources."""
import numpy as np


def reference(temperature_c, p_atm_pa, delta_pb_pa, pt_inf_pa, chord_m, coefficients, *, pressure_datum='absolute'):
    t = temperature_c + 273.15
    if not np.isfinite([t,p_atm_pa,chord_m,delta_pb_pa]).all() or t <= 0 or p_atm_pa <= 0 or chord_m <= 0 or delta_pb_pa < 0:
        raise ValueError("Temperature, atmospheric pressure, chord or calibration pressure is invalid")
    rho = p_atm_pa / (287.05 * t)
    mu = 1.716e-5 * (t / 273.15)**1.5 * (273.15 + 110.4) / (t + 110.4)
    q = np.polynomial.polynomial.polyval(delta_pb_pa, coefficients)
    if pressure_datum not in ('absolute','scanner','unavailable'):
        raise ValueError('Unknown pressure datum')
    if not np.isfinite(q) or q <= 0 or (pressure_datum=='absolute' and np.isfinite(pt_inf_pa) and pt_inf_pa <= q):
        raise ValueError("Nonphysical reference dynamic/static pressure")
    u = np.sqrt(2 * q / rho)
    return dict(temperature_k=t, rho_kg_m3=rho, mu_pa_s=mu, q_pa=q,
                p_inf_pa=pt_inf_pa-q, u_inf_m_s=u, reynolds=rho*u*chord_m/mu)


def surface_forces(frame, p_inf, q, alpha_deg, xref=0.25):
    """Piecewise-linear Cp on a closed CCW contour, upper TE->LE->lower TE.

    x aft, z up; positive Cl up, Cd downstream, Cm nose up. Pressure drag only.
    Endpoint measurements required; no implicit pressure extrapolation.
    """
    parts = []
    for side, ascending in [('upper', False), ('lower', True)]:
        g = frame[frame.surface == side].sort_values('x_c', ascending=ascending)
        if len(g) < 3 or g.x_c.duplicated().any():
            raise ValueError(f"{side}: need >=3 unique x/c points")
        if abs(g.x_c.min()) > 1e-6 or abs(g.x_c.max()-1) > 1e-6:
            raise ValueError(f"{side}: include LE x/c=0 and TE x/c=1 pressures; no extrapolation")
        parts.append(g)
    import pandas as pd
    contour = pd.concat(parts)
    x, z = contour.x_c.to_numpy(), contour.z_c.to_numpy()
    if abs(parts[0].iloc[-1].z_c-parts[1].iloc[0].z_c) > 1e-6:
        raise ValueError("Upper/lower leading-edge coordinates do not meet")
    if abs(parts[0].iloc[0].z_c-parts[1].iloc[-1].z_c) > 1e-6:
        raise ValueError("Contour requires a closed trailing edge")
    cp = (contour.p_pa.to_numpy()-p_inf)/q
    xx, zz, pp = [np.append(v, v[0]) for v in (x, z, cp)]
    dx, dz = np.diff(xx), np.diff(zz)
    area = np.sum(xx[:-1]*zz[1:]-xx[1:]*zz[:-1])/2
    if area <= 0:
        raise ValueError("Surface geometry must enclose a positive area")
    # Three-point Gauss integration exactly integrates linear Cp times linear position.
    nodes, weights = np.polynomial.legendre.leggauss(3)
    t = (nodes+1)/2
    p = pp[:-1,None]*(1-t)+pp[1:,None]*t
    xp = xx[:-1,None]+dx[:,None]*t
    zp = zz[:-1,None]+dz[:,None]*t
    meanp = (pp[1:]+pp[:-1])/2
    ca, cn = -np.sum(meanp*dz), np.sum(meanp*dx)
    cm = -np.sum((p*((xp-xref)*dx[:,None]+zp*dz[:,None])) @ (weights/2))
    a = np.deg2rad(alpha_deg)
    return dict(cn=cn, ca=ca, cl=cn*np.cos(a)-ca*np.sin(a),
                cd=ca*np.cos(a)+cn*np.sin(a), cm_c4=cm,
                x_cp_c=xref-cm/cn if abs(cn)>1e-8 else np.nan)


def wake_drag(frame, rho, u_inf, p_inf, q, chord):
    g = frame.sort_values('y_m')
    if len(g)<3 or g.y_m.duplicated().any():
        raise ValueError("Wake needs >=3 distinct transverse positions")
    dp = g.pt_pa.to_numpy()-g.ps_pa.to_numpy()
    if np.any(dp < 0):
        raise ValueError("Wake total pressure is below static pressure")
    u = np.sqrt(2*dp/rho)
    momentum = np.trapezoid(rho*u*(u_inf-u), g.y_m)
    pressure = np.trapezoid(p_inf-g.ps_pa.to_numpy(), g.y_m)
    return dict(cd_wake=(momentum+pressure)/(q*chord),
                cd_momentum=momentum/(q*chord), cd_static=pressure/(q*chord),
                drag_n_per_m=momentum+pressure), u


def correction(cl, cd, cm, chord, height, cfg):
    if not cfg['verified'] or cfg['sigma'] is None:
        raise ValueError("Tunnel correction formula and sigma await verification")
    sigma = float(cfg['sigma'])
    if height <= 0 or sigma < 0:
        raise ValueError("Invalid tunnel height or sigma")
    esb = cfg['lambda']*sigma
    ewk = cfg['wake_factor']*chord*cd/height
    eps = esb+ewk
    return dict(sigma=sigma, epsilon_solid=esb, epsilon_wake=ewk,
                delta_cl_solid=-2*esb*cl, delta_cl_wake=-2*ewk*cl,
                delta_cl_interference=cfg['lift_sigma_factor']*sigma*cl,
                cl_corrected=cl*(1-2*eps+cfg['lift_sigma_factor']*sigma),
                cd_corrected=cd*(1-2*eps+cfg['drag_solid_factor']*esb))


def fit_lift(alpha_deg, cl):
    x, y = np.deg2rad(alpha_deg), np.asarray(cl)
    if len(np.unique(x)) < 3:
        raise ValueError("Lift fit requires at least three distinct angles in chosen linear range")
    slope, intercept = np.polyfit(x, y, 1)
    if slope <= 0:
        raise ValueError("Lift slope must be positive")
    residual = y-(slope*x+intercept)
    se = np.sqrt(np.sum(residual**2)/(len(x)-2)/np.sum((x-x.mean())**2))
    return dict(slope_per_rad=slope, slope_se_per_rad=se,
                zero_lift_alpha_deg=np.rad2deg(-intercept/slope))


def efficiency(a0, a, aspect_ratio):
    """Effective lift-slope correction and the course's conditional drag estimate."""
    if not np.isfinite([a0, a, aspect_ratio]).all() or min(a0, a, aspect_ratio) <= 0:
        raise ValueError('Lift slopes and aspect ratio must be positive and finite')
    tau = np.pi*aspect_ratio*(1/a-1/a0)-1
    return dict(tau=tau, delta=tau, e=1/(1+tau) if tau>-1 else np.nan)


def balance_coefficients(force_1, force_2, moment, alpha_deg, q, area, chord, axes, x_ref_c, xref=0.25):
    """Convert tare-subtracted balance loads to wind-axis coefficients with Cm about xref.

    axes='wind': force_1=lift (up, normal to U), force_2=drag (downstream).
    axes='body': force_1=normal force (up, normal to chord), force_2=axial force (aft, along chord).
    moment: nose-up about the balance reference point at x_ref_c (fraction of chord aft of LE,
    on the chord line). Transfer: M_xref = M_ref + (xref - x_ref_c) c N; the axial force acts
    along the chord line and adds no moment.
    """
    if axes not in ('wind','body'):
        raise ValueError("balance.axes must be 'wind' or 'body'")
    if np.isfinite(moment) and (x_ref_c is None or not np.isfinite(x_ref_c)):
        raise ValueError('Set balance.moment_reference_x_c (balance moment axis, x/c from LE)')
    if q <= 0 or area <= 0 or chord <= 0:
        raise ValueError('q, area and chord must be positive')
    a = np.deg2rad(alpha_deg)
    if axes == 'wind':
        lift, drag = force_1, force_2
        normal = lift*np.cos(a)+drag*np.sin(a)
        axial = drag*np.cos(a)-lift*np.sin(a)
    else:
        normal, axial = force_1, force_2
        lift = normal*np.cos(a)-axial*np.sin(a)
        drag = normal*np.sin(a)+axial*np.cos(a)
    m_xref = moment+(xref-x_ref_c)*chord*normal if np.isfinite(moment) else np.nan
    qs = q*area
    return dict(cl=lift/qs, cd=drag/qs, cn=normal/qs, ca=axial/qs, cm_c4=m_xref/(qs*chord),
                lift_n=lift, drag_n=drag, moment_nm=m_xref)


def finite_wing_slopes(a0, aspect_ratio):
    """Reference 3D lift slopes from a 2D slope (per rad): elliptic lifting line and Helmbold."""
    k = a0/(np.pi*aspect_ratio)
    return dict(lifting_line=a0/(1+k), helmbold=a0/(np.sqrt(1+k**2)+k))


def drag_polar_fit(cl, cd, aspect_ratio):
    """Fit CD = CD0 + CL^2/(pi AR e) -> CD0, e (parabolic polar, linear range only)."""
    x = np.asarray(cl)**2
    if len(np.unique(x)) < 3:
        raise ValueError('Drag polar fit needs at least three distinct CL values')
    k, cd0 = np.polyfit(x, np.asarray(cd), 1)
    if k <= 0:
        raise ValueError('Drag polar slope must be positive')
    return dict(cd0=cd0, e_polar=1/(np.pi*aspect_ratio*k), k=k)
