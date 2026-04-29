
import numpy as np
from numpy import pi

def create_walker_constellation(L, P, F, altitude_km, inclination_deg, eccentricity=0.0, raan0_offset=0.0):
    """Create a Walker-delta constellation.

    Args:
        L: Total number of satellites
        P: Number of orbital planes
        F: Phase factor (0 to P-1)
        altitude_km: Orbit altitude above Earth surface
        inclination_deg: Inclination in degrees
        eccentricity: Orbit eccentricity
        raan0_offset: Initial RAAN offset for first plane

    Returns:
        List of dicts, each with satellite orbital elements
    """
    if L % P != 0:
        raise ValueError(f'L ({L}) must be divisible by P ({P})')

    N = L // P  # satellites per plane
    a = 6371.0 + altitude_km  # semi-major axis in km
    i_rad = inclination_deg * pi / 180.0

    satellites = []
    for p in range(P):
        # RAAN for this plane
        raan = raan0_offset + 2.0 * pi * p / P
        for s in range(N):
            # Mean anomaly: standard Walker-delta formula
            # Phase offset between planes: 2*pi*F/L
            M = 2.0 * pi * s / N + 2.0 * pi * p * F / L
            satellites.append({
                'a': a,
                'e': eccentricity,
                'i_rad': i_rad,
                'raan0': raan % (2.0 * pi),
                'argp0': 0.0,
                'M0': M % (2.0 * pi),
                'plane': p,
                'index_in_plane': s,
            })

    return satellites
