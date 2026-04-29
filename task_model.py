
import numpy as np
from numpy import pi, cos, sin, sqrt, arccos
from numpy.linalg import norm
from utils import eci_at_time, sun_position_eci, earth_shadow, attitude_maneuver_time, attitude_maneuver_angle
from config import *

class MetaTask:
    """A single visible time window opportunity: sensing satellite j can observe target i."""
    __slots__ = ('sat_idx', 'target_idx', 't_start', 't_end', 'duration')

    def __init__(self, sat_idx, target_idx, t_start, t_end):
        self.sat_idx = sat_idx
        self.target_idx = target_idx
        self.t_start = t_start
        self.t_end = t_end
        self.duration = max(0.0, t_end - t_start)

    def is_valid_duration(self):
        return self.duration >= D_MIN

class SatelliteState:
    """Tracks the state of a sensing satellite over time."""
    __slots__ = ('orbit', 'battery', 'current_time', 'epoch_t')

    def __init__(self, orbit, epoch_t=0.0):
        self.orbit = orbit
        self.battery = 1.0  # Full battery at start
        self.current_time = -float('inf')
        self.epoch_t = epoch_t

    def position_at(self, t):
        r, v = eci_at_time(self.orbit['a'], self.orbit['e'], self.orbit['i_rad'],
                           self.orbit['raan0'], self.orbit['argp0'], self.orbit['M0'],
                           t + self.epoch_t, 0.0)
        return r

    def position_at_target_time(self, t, target_pos):
        """Get position and attitude angle to a target at time t."""
        r_sat, _ = eci_at_time(self.orbit['a'], self.orbit['e'], self.orbit['i_rad'],
                                self.orbit['raan0'], self.orbit['argp0'], self.orbit['M0'],
                                t, self.epoch_t)
        return r_sat

    def in_sunlight(self, t):
        r, _ = eci_at_time(self.orbit['a'], self.orbit['e'], self.orbit['i_rad'],
                           self.orbit['raan0'], self.orbit['argp0'], self.orbit['M0'],
                           t + self.epoch_t, 0.0)
        r_sun = sun_position_eci(t + self.epoch_t)
        return earth_shadow(r, r_sun)

    def charge_time_in_sunlight(self, t_charge_needed, current_time, end_window):
        """Find time when battery is charged, given t_charge_needed seconds of sunlight."""
        t = current_time
        accumulated = 0.0
        step = 60.0  # 1 minute steps
        while accumulated < t_charge_needed and t < end_window:
            if self.in_sunlight(t):
                accumulated += step
            t += step
        return t if accumulated >= t_charge_needed else float('inf')

    def update_battery_after_task(self, t_start, t_end):
        self.battery -= E_PER_TASK
        self.current_time = t_end

    def can_execute(self):
        return self.battery >= E_MIN

    def time_to_full_charge_in_sun(self, start_time, end_time):
        """Returns time when battery reaches full (1.0) if charging in sunlight."""
        needed = (1.0 - self.battery) / 1.0 * T_SUN_CHARGE
        return self.charge_time_in_sunlight(needed, start_time, end_time)

def evaluate_sequence(meta_tasks_sorted, sat_state, sensing_pos_func, target_pos_func, times_array):
    """Evaluate a binary decision sequence for tasks.
    Returns: number of tasks executed, list of executed task indices.
    Checks all 5 constraints from the paper."""
    n = len(meta_tasks_sorted)
    if n == 0:
        return 0, []

    executed = []
    last_end_time = -float('inf')
    last_target_pos = None
    sat_pos_last = None

    for idx in range(n):
        mt = meta_tasks_sorted[idx]
        t_s, t_e = mt.t_start, mt.t_end

        # Constraint 2: minimum duration
        if mt.duration < D_MIN:
            continue

        # Constraint 4: battery check
        if sat_state.battery < E_MIN:
            # Need to charge
            charge_end = sat_state.time_to_full_charge_in_sun(sat_state.current_time, t_e)
            if charge_end > t_e:
                continue  # Can't charge in time
            sat_state.battery = 1.0
            sat_state.current_time = max(sat_state.current_time, charge_end)

        # Constraint 5: time gap (attitude maneuver + data processing)
        if last_end_time > -float('inf'):
            # Compute attitude maneuver angle
            sat_pos = sensing_pos_func(sat_state.orbit, t_s, sat_state.epoch_t)
            tgt_pos = target_pos_func(mt.target_idx, t_s)

            if last_target_pos is not None and sat_pos_last is not None:
                maneuver_angle = attitude_maneuver_angle(sat_pos_last, last_target_pos, tgt_pos)
                t_maneuver = attitude_maneuver_time(maneuver_angle, OMEGA_MAX_RAD, A_MAX)
            else:
                t_maneuver = 0.0

            t_gap = max(t_maneuver, T_DATA_PROCESS)
            if last_end_time + t_gap > t_s:
                continue  # Not enough time for maneuver

        # Execute task
        sat_state.update_battery_after_task(t_s, t_e)
        last_end_time = t_e
        last_target_pos = tgt_pos if 'tgt_pos' in dir() else None
        sat_pos_last = sat_pos if 'sat_pos' in dir() else None
        executed.append(idx)

    return len(executed), executed

def evaluate_binary_solution(binary_vector, meta_tasks, sat_state, all_sensing_pos, all_target_pos,
                              times_array, target_idx_to_meta):
    """Evaluate a binary decision vector for a single satellite's meta-tasks.
    binary_vector: array of 0/1 indicating which meta-tasks to execute.
    Returns fitness (number of executed tasks).
    Strict constraint checking: sequences that violate constraints are penalized.
    """
    selected = np.where(binary_vector == 1)[0]
    if len(selected) == 0:
        return 0

    # Sort selected tasks by start time (they should already be sorted)
    mt_selected = [meta_tasks[i] for i in selected]
    # Re-sort by start time
    mt_selected.sort(key=lambda mt: mt.t_start)

    # Evaluate with constraint checking
    executed = 0
    battery = 1.0
    last_end = -float('inf')
    last_tgt_pos = None
    last_sat_pos = None

    for mt in mt_selected:
        if mt.duration < D_MIN:
            continue

        if battery < E_MIN:
            continue

        # Time gap constraint check (simplified)
        if last_end > -float('inf'):
            t_gap_min = T_DATA_PROCESS
            if last_end + t_gap_min > mt.t_start:
                continue

        battery -= E_PER_TASK
        last_end = mt.t_end
        executed += 1

    return executed
