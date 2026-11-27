"""Shared reference values and reduction formulas for the AE2130-II wind tunnel test.

Equations follow the AE2130-II report instructions (§3.1) and Anderson,
Fundamentals of Aerodynamics §5.3.
"""
import numpy as np

# --- Model geometry (manual Fig. 3.2) ---------------------------------------
CHORD = 0.16                 # m
HALF_SPAN_3D = 0.4169        # m (reflection-plate half model incl. wingtip)
S_3D = 0.066146              # m^2 (half model)
S_2D = 0.064                 # m^2 (2D setup, 0.4 m span)
B_FULL = 2 * HALF_SPAN_3D    # m, mirrored full wing
S_FULL = 2 * S_3D            # m^2
AR = B_FULL**2 / S_FULL      # ~5.26

# --- Gas constants ----------------------------------------------------------
M_AIR = 0.0289647            # kg/mol
R_UNIV = 8.314462618         # J/(mol K)
MU0, T0, S_SUTH = 1.716e-5, 273.15, 110.4


def density(p_atm, T_degC):
    """Ideal gas law, eq. (1). p_atm in Pa, T in degC."""
    return M_AIR * p_atm / (R_UNIV * (T_degC + 273.15))


def viscosity(T_degC):
    """Sutherland's law, eq. (2)."""
    T = T_degC + 273.15
    return MU0 * (T / T0) ** 1.5 * (T0 + S_SUTH) / (T + S_SUTH)


def q_inf(dPb):
    """Calibration curve, eq. (3): Delta P_b [Pa] -> dynamic pressure [Pa]."""
    return 0.211804 + 1.928442 * dPb + 1.879374e-4 * dPb**2


def reference_conditions(p_atm, T_degC, dPb, pt_inf):
    """Return dict with rho, mu, q, p_s, U, Re for one run."""
    rho = density(p_atm, T_degC)
    mu = viscosity(T_degC)
    q = q_inf(dPb)
    p_s = pt_inf - q                     # eq. (4)
    U = np.sqrt(2 * (pt_inf - p_s) / rho)  # Bernoulli
    Re = rho * U * CHORD / mu
    return dict(rho=rho, mu=mu, q=q, p_s=p_s, U=U, Re=Re)


def lift_slope(alpha_deg, CL, lo=-2.0, hi=6.0):
    """Linear fit of CL vs alpha in the linear range; returns slope per rad, alpha_L0 [deg]."""
    a = np.asarray(alpha_deg)
    m = (a >= lo) & (a <= hi)
    k, c0 = np.polyfit(np.radians(a[m]), np.asarray(CL)[m], 1)
    return k, -np.degrees(c0 / k)


def tau_from_slopes(a0, a, AR=AR):
    """Invert a = a0 / (1 + a0 (1+tau) / (pi AR)). Slopes per rad."""
    return (a0 / a - 1) * np.pi * AR / a0 - 1


def induced_drag(CL, delta, AR=AR):
    """CDi = CL^2 (1+delta) / (pi AR)."""
    return np.asarray(CL) ** 2 * (1 + delta) / (np.pi * AR)
