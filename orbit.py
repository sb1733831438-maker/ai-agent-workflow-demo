
import numpy as np
from numpy import pi
from numpy.linalg import norm
from utils import eci_at_time, sun_position_eci, earth_shadow

def compute_visible_windows(sensing_sats, target_sats, t_start, t_end, time_step,
                            sensing_range, epoch_t):
    """Compute all visible time windows between sensing and target satellites.

    Args:
        sensing_sats: list of dicts with keys a, e, i_rad, raan0, argp0, M0
        target_sats: list of dicts with same keys
        t_start, t_end: time range in seconds from epoch
        time_step: time resolution in seconds
        sensing_range: max detectable distance in km
        epoch_t: epoch offset

    Returns:
        dict mapping (sat_idx, target_idx) -> list of [t_start, t_end] windows
    """
    times = np.arange(t_start, t_end + time_step, time_step)
    n_times = len(times)
    n_sensing = len(sensing_sats)
    n_target = len(target_sats)

    # Pre-compute all positions (this is the expensive part)
    sensing_pos = np.zeros((n_sensing, n_times, 3))
    target_pos = np.zeros((n_target, n_times, 3))

    for j, sat in enumerate(sensing_sats):
        for k, t in enumerate(times):
            r, _ = eci_at_time(sat['a'], sat['e'], sat['i_rad'],
                               sat['raan0'], sat['argp0'], sat['M0'],
                               t, epoch_t)
            sensing_pos[j, k] = r

    for i, tgt in enumerate(target_sats):
        for k, t in enumerate(times):
            r, _ = eci_at_time(tgt['a'], tgt['e'], tgt['i_rad'],
                               tgt['raan0'], tgt['argp0'], tgt['M0'],
                               t, epoch_t)
            target_pos[i, k] = r

    # Compute all pairwise distances and find windows
    windows = {}
    for j in range(n_sensing):
        for i in range(n_target):
            dists = norm(sensing_pos[j] - target_pos[i], axis=1)
            visible = dists <= sensing_range

            # Find contiguous visible intervals
            if not np.any(visible):
                continue

            # Find edges of visible regions
            changes = np.diff(np.concatenate([[False], visible, [False]]).astype(int))
            starts = np.where(changes == 1)[0]
            ends = np.where(changes == -1)[0]

            for s, e in zip(starts, ends):
                if e > s:
                    tw = [times[min(s, len(times)-1)], times[min(e-1, len(times)-1)]]
                    key = (j, i)
                    if key not in windows:
                        windows[key] = []
                    windows[key].append(tw)

    return windows, sensing_pos, target_pos, times

def compute_sunlight_windows(sat_orbit, t_start, t_end, time_step, epoch_t):
    """Compute sunlight windows for a satellite."""
    times = np.arange(t_start, t_end + time_step, time_step)
    sun_positions = np.array([sun_position_eci(t + epoch_t) for t in times])
    sunlight = np.zeros(len(times), dtype=bool)
    for k, t in enumerate(times):
        r, _ = eci_at_time(sat_orbit['a'], sat_orbit['e'], sat_orbit['i_rad'],
                           sat_orbit['raan0'], sat_orbit['argp0'], sat_orbit['M0'],
                           t, epoch_t)
        sunlight[k] = earth_shadow(r, sun_positions[k])

    windows = []
    if np.any(sunlight):
        changes = np.diff(np.concatenate([[False], sunlight, [False]]).astype(int))
        starts = np.where(changes == 1)[0]
        ends = np.where(changes == -1)[0]
        for s, e in zip(starts, ends):
            if e > s:
                windows.append([times[min(s, len(times)-1)], times[min(e-1, len(times)-1)]])

    return windows
