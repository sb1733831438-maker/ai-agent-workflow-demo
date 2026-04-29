"""
Configuration parameters for the HRP-BWOA task planning simulation.
All values from the paper''s Tables 1 and 2.
"""

# =============================================================================
# Sensing Constellation (Walker-delta) - Table 2
# =============================================================================
SENSING_ALTITUDE_KM = 490.0
SENSING_INCLINATION_DEG = 43.0
SENSING_TOTAL_SATS = 99
SENSING_PLANES = 33
SENSING_SATS_PER_PLANE = 3
SENSING_PHASE_FACTOR = 1
SENSING_ECCENTRICITY = 0.0

# =============================================================================
# Target Mega-Constellation (Starlink V1.5-like) - Section 4
# =============================================================================
TARGET_ALTITUDE_KM = 540.0
TARGET_INCLINATION_DEG = 53.2
TARGET_TOTAL_SATS = 1400
# Paper uses actual Starlink TLE data with 1397 sats after filtering
# We approximate with Walker-delta: 1400 = 40 planes x 35 sats/plane
TARGET_PLANES = 40
TARGET_SATS_PER_PLANE = 35
TARGET_PHASE_FACTOR = 1
TARGET_ECCENTRICITY = 0.0

# =============================================================================
# Task Constraints - Table 1
# =============================================================================
D_MIN = 10.0
E_PER_TASK = 0.1
E_MIN = 0.2
T_SUN_CHARGE = 3600.0
T_DATA_PROCESS = 120.0

# =============================================================================
# Attitude Maneuver Parameters - Section 4.1
# =============================================================================
OMEGA_MAX = 1.0
J_INERTIA = 15.0
T_MAX_TORQUE = 0.2
OMEGA_MAX_RAD = OMEGA_MAX * 3.141592653589793 / 180.0
A_MAX = T_MAX_TORQUE / J_INERTIA
DELTA_MAX = OMEGA_MAX_RAD**2 / A_MAX

# =============================================================================
# BWOA Parameters - Section 4.1
# =============================================================================
BWOA_POPULATION = 50
BWOA_ITERATIONS = 10
BWOA_PI = 0.5
BWOA_B = 1.0

# =============================================================================
# Rolling Planning Framework - Section 4
# =============================================================================
ROLLING_WINDOW_HOURS = 1.6
TOTAL_SIM_HOURS = 12.0
NUM_ROLLING_WINDOWS = 7

# =============================================================================
# Earth and Orbit Constants
# =============================================================================
EARTH_RADIUS_KM = 6371.0
EARTH_MU = 398600.4418
EARTH_J2 = 1.08262668e-3

# =============================================================================
# Sensing Payload
# =============================================================================
SENSING_RANGE_KM = 350.0

# =============================================================================
# Time and Simulation
# =============================================================================
TIME_STEP = 15.0
EPOCH = "2023-01-01 00:00:00"
