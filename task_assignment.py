
import numpy as np
from collections import defaultdict

class TaskAssignment:
    """Multi-satellite task assignment with three parallel mechanisms."""

    def __init__(self, target_sats, sensing_sats, visible_windows):
        self.target_sats = target_sats
        self.sensing_sats = sensing_sats
        self.visible_windows = visible_windows  # dict: (sat_idx, target_idx) -> list of [t_start, t_end]

    def assign_by_time(self):
        """Time allocation: assign task to satellite with earliest visible window."""
        assignments = defaultdict(list)  # sat_idx -> list of (target_idx, t_start, t_end)
        assigned_targets = set()

        # Build list of all meta-tasks with their earliest window
        all_meta = []
        for (sat_idx, tgt_idx), windows in self.visible_windows.items():
            if tgt_idx in assigned_targets:
                continue
            earliest = min(windows, key=lambda w: w[0])
            all_meta.append((tgt_idx, sat_idx, earliest[0], earliest[1]))

        # Sort by window start time
        all_meta.sort(key=lambda x: x[2])

        for tgt_idx, sat_idx, t_s, t_e in all_meta:
            if tgt_idx not in assigned_targets:
                assignments[sat_idx].append((tgt_idx, t_s, t_e))
                assigned_targets.add(tgt_idx)

        return assignments

    def assign_by_conflict(self):
        """Conflict allocation (Eqs. 11-12): assign to satellite with lowest conflict degree."""
        assignments = defaultdict(list)
        assigned_targets = set()

        # Group windows by target
        target_windows = defaultdict(list)
        for (sat_idx, tgt_idx), windows in self.visible_windows.items():
            for w in windows:
                target_windows[tgt_idx].append((sat_idx, w[0], w[1]))

        for tgt_idx, windows in target_windows.items():
            if tgt_idx in assigned_targets:
                continue

            # Group by satellite
            sat_windows = defaultdict(list)
            for sat_idx, t_s, t_e in windows:
                sat_windows[sat_idx].append((t_s, t_e))

            # Compute conflict degree for each satellite (Eq. 11-12)
            best_sat = None
            best_conflict = float('inf')

            for sat_idx, ws in sat_windows.items():
                # Simple conflict: total overlap length normalized
                ws_sorted = sorted(ws, key=lambda w: w[0])
                overlap_total = 0.0
                for i, (s1, e1) in enumerate(ws_sorted):
                    for j, (s2, e2) in enumerate(ws_sorted):
                        if i != j:
                            o_s = max(s1, s2)
                            o_e = min(e1, e2)
                            if o_e > o_s:
                                overlap_total += (o_e - o_s)
                n = len(ws)
                conflict_degree = overlap_total / n if n > 0 else float('inf')
                if conflict_degree < best_conflict:
                    best_conflict = conflict_degree
                    best_sat = sat_idx

            if best_sat is not None:
                earliest = min(sat_windows[best_sat], key=lambda w: w[0])
                assignments[best_sat].append((tgt_idx, earliest[0], earliest[1]))
                assigned_targets.add(tgt_idx)

        return assignments

    def assign_by_opportunity(self):
        """Opportunity allocation (Eq. 13): assign to satellite with highest total visible time."""
        assignments = defaultdict(list)
        assigned_targets = set()

        target_windows = defaultdict(list)
        for (sat_idx, tgt_idx), windows in self.visible_windows.items():
            for w in windows:
                target_windows[tgt_idx].append((sat_idx, w[0], w[1]))

        for tgt_idx, windows in target_windows.items():
            if tgt_idx in assigned_targets:
                continue

            sat_total_time = defaultdict(float)
            sat_first_window = {}
            for sat_idx, t_s, t_e in windows:
                sat_total_time[sat_idx] += (t_e - t_s)
                if sat_idx not in sat_first_window or t_s < sat_first_window[sat_idx][0]:
                    sat_first_window[sat_idx] = (t_s, t_e)

            if not sat_total_time:
                continue

            best_sat = max(sat_total_time, key=sat_total_time.get)
            s, e = sat_first_window[best_sat]
            assignments[best_sat].append((tgt_idx, s, e))
            assigned_targets.add(tgt_idx)

        return assignments

    def run_parallel(self):
        """Run all three mechanisms and return the best result."""
        results = {}

        for name, method in [('time', self.assign_by_time),
                              ('conflict', self.assign_by_conflict),
                              ('opportunity', self.assign_by_opportunity)]:
            assignments = method()
            total_tasks = sum(len(v) for v in assignments.values())
            results[name] = (assignments, total_tasks)

        # Select best mechanism
        best_name = max(results, key=lambda k: results[k][1])
        return results, best_name

def create_meta_tasks_from_assignments(assignments, visible_windows):
    """Convert assignments to meta-task objects."""
    from task_model import MetaTask
    meta_tasks_per_sat = defaultdict(list)

    for sat_idx, tasks in assignments.items():
        for tgt_idx, t_s, t_e in tasks:
            # Find the actual window from visible_windows
            if (sat_idx, tgt_idx) in visible_windows:
                mt = MetaTask(sat_idx, tgt_idx, t_s, t_e)
                meta_tasks_per_sat[sat_idx].append(mt)

    return meta_tasks_per_sat
