
import numpy as np
from numpy import sin, cos, sqrt, arccos, pi, cross
from numpy.linalg import norm

def eci_from_oe(a, e, i_rad, raan, argp, M, mu=398600.4418):
    """Convert orbital elements to ECI position (km) and velocity (km/s).
    Uses Newton-Raphson to solve Kepler's equation for eccentric anomaly."""
    if e < 1e-12:
        E = M
    else:
        E = M
        for _ in range(50):
            dE = (M - E + e * sin(E)) / (1.0 - e * cos(E))
            E += dE
            if abs(dE) < 1e-12:
                break
    nu = 2.0 * np.arctan2(sqrt(1.0 + e) * sin(E / 2.0), sqrt(1.0 - e) * cos(E / 2.0))
    r_norm = a * (1.0 - e * cos(E))
    r_orb = np.array([r_norm * cos(nu), r_norm * sin(nu), 0.0])
    p = a * (1.0 - e * e)
    v_orb = np.array([-sqrt(mu / p) * sin(nu), sqrt(mu / p) * (e + cos(nu)), 0.0])
    c_raan, s_raan = cos(raan), sin(raan)
    c_argp, s_argp = cos(argp), sin(argp)
    c_i, s_i = cos(i_rad), sin(i_rad)
    R11 = c_raan * c_argp - s_raan * s_argp * c_i
    R12 = -c_raan * s_argp - s_raan * c_argp * c_i
    R13 = s_raan * s_i
    R21 = s_raan * c_argp + c_raan * s_argp * c_i
    R22 = -s_raan * s_argp + c_raan * c_argp * c_i
    R23 = -c_raan * s_i
    R31 = s_argp * s_i
    R32 = c_argp * s_i
    R33 = c_i
    R = np.array([[R11, R12, R13], [R21, R22, R23], [R31, R32, R33]])
    return R @ r_orb, R @ v_orb

def j2_rates(a, e, i_rad, mu=398600.4418, J2=1.08262668e-3, Re=6371.0):
    """Secular J2 drift rates (rad/s)."""
    n = sqrt(mu / (a * a * a))
    factor = 1.5 * n * J2 * (Re / a)**2 / (1.0 - e * e)**2
    d_raan = -factor * cos(i_rad)
    d_argp = factor * (2.0 - 2.5 * sin(i_rad)**2)
    d_M = n + factor * sqrt(1.0 - e * e) * (1.0 - 1.5 * sin(i_rad)**2)
    return d_raan, d_argp, d_M

def eci_at_time(a, e, i_rad, raan0, argp0, M0, t, epoch_t=0.0,
                mu=398600.4418, J2=1.08262668e-3, Re=6371.0):
    """Get ECI position/velocity at time t (seconds from epoch)."""
    d_raan, d_argp, d_M = j2_rates(a, e, i_rad, mu, J2, Re)
    raan = (raan0 + d_raan * (t - epoch_t)) % (2.0 * pi)
    argp = (argp0 + d_argp * (t - epoch_t)) % (2.0 * pi)
    M = (M0 + d_M * (t - epoch_t)) % (2.0 * pi)
    return eci_from_oe(a, e, i_rad, raan, argp, M, mu)

def earth_shadow(r_sat, r_sun):
    """Check if satellite is in sunlight. r_sat, r_sun in ECI (km).
    Uses cylindrical shadow model (Eq. 8).
    Returns True if in sunlight."""
    Re = 6371.0
    r_sat_norm = norm(r_sat)
    r_sun_norm = norm(r_sun)
    cos_zeta = np.dot(r_sun, r_sat) / (r_sun_norm * r_sat_norm)
    if cos_zeta <= 0.0:
        return False
    zeta = arccos(min(cos_zeta, 1.0))
    return r_sat_norm * sin(zeta) >= Re

def sun_position_eci(t_seconds):
    """Approximate sun position in ECI (GCRS) at given time.
    t_seconds: seconds from J2000 (2000-01-01 12:00:00 TT)."""
    T = t_seconds / (36525.0 * 86400.0)
    lambda_sun = (280.460 + 36000.771 * T) % 360.0
    lambda_sun_rad = lambda_sun * pi / 180.0
    epsilon = (23.439291 - 0.0130042 * T) * pi / 180.0
    r_sun_au = 149597870.7
    return r_sun_au * np.array([cos(lambda_sun_rad),
                                 sin(lambda_sun_rad) * cos(epsilon),
                                 sin(lambda_sun_rad) * sin(epsilon)])

def attitude_maneuver_time(delta_rad, omega_max_rad, a_max):
    """Compute attitude maneuver time using Eq. 10."""
    delta_max = omega_max_rad**2 / a_max
    if delta_rad <= delta_max:
        return 2.0 * sqrt(delta_rad / a_max)
    else:
        return 2.0 * omega_max_rad / a_max + (delta_rad - omega_max_rad**2 / a_max) / omega_max_rad

def attitude_maneuver_angle(r_sat, r_target1, r_target2):
    """Compute attitude maneuver angle between two targets (Eq. 9)."""
    r_st1 = r_target1 - r_sat
    r_st2 = r_target2 - r_sat
    cos_angle = np.dot(r_st1, r_st2) / (norm(r_st1) * norm(r_st2))
    cos_angle = max(-1.0, min(1.0, cos_angle))
    return arccos(cos_angle)
