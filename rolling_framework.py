import numpy as np
import time
from collections import defaultdict
from tqdm import tqdm
from config import *
from orbit import compute_visible_windows
from task_model import MetaTask, SatelliteState
from task_assignment import TaskAssignment
from bwoa import BWOA_Scheduler
from replanning import insertion_rescheduling, full_rescheduling

class RollingFramework:
    def __init__(self, sensing_sats, target_sats, epoch_t=0.0, num_windows=None):
        self.sensing_sats = sensing_sats
        self.target_sats = target_sats
        self.epoch_t = epoch_t
        self.num_windows = num_windows if num_windows is not None else NUM_ROLLING_WINDOWS
        self.sat_states = {j: SatelliteState(sat, epoch_t) for j, sat in enumerate(sensing_sats)}
        self.completed_targets = set()
        self.all_results = []

    def run(self):
        window_duration = ROLLING_WINDOW_HOURS * 3600.0
        total_start = time.time()
        for window in range(self.num_windows):
            t_start = window * window_duration
            t_end = t_start + window_duration
            remaining_targets = [i for i in range(len(self.target_sats))
                                 if i not in self.completed_targets]
            remaining_sats = [self.target_sats[i] for i in remaining_targets]
            idx_map = {new: old for new, old in enumerate(remaining_targets)}
            if len(remaining_targets) == 0:
                print("All targets completed!")
                break
            print()
            print(f"=== Window {window+1}/{self.num_windows}: {t_start/3600:.1f}h - {t_end/3600:.1f}h ===")
            print(f"Remaining targets: {len(remaining_targets)}")

            print("Computing visible windows...")
            t0 = time.time()
            visible_windows_raw, _, _, _ = compute_visible_windows(
                self.sensing_sats, remaining_sats, t_start + self.epoch_t, t_end + self.epoch_t, TIME_STEP,
                SENSING_RANGE_KM, self.epoch_t)
            visible_windows = {}
            for (sat_idx, new_tgt), windows in visible_windows_raw.items():
                visible_windows[(sat_idx, idx_map[new_tgt])] = windows
            dt = time.time() - t0
            print(f"  Found {len(visible_windows)} visible pairs in {dt:.1f}s")

            if len(visible_windows) == 0:
                print("No visible windows!")
                continue

            print("Parallel task assignment...")
            assigner = TaskAssignment(remaining_sats, self.sensing_sats, visible_windows)
            mechanism_results, best_mechanism = assigner.run_parallel()
            for name, (assignments, count) in mechanism_results.items():
                print(f"  {name}: {count} tasks")
            print(f"  Selected: {best_mechanism}")
            best_assignments = mechanism_results[best_mechanism][0]

            print("BWOA scheduling per satellite...")
            all_executed = set()
            final_assignments = {}
            sat_items = list(best_assignments.items())
            for sat_idx, task_list in tqdm(sat_items, desc="BWOA", unit="sat"):
                meta_tasks = []
                for tgt_idx, t_s, t_e in task_list:
                    mt = MetaTask(sat_idx, tgt_idx, t_s, t_e)
                    if mt.duration >= D_MIN:
                        meta_tasks.append(mt)
                if len(meta_tasks) == 0:
                    continue
                scheduler = BWOA_Scheduler(meta_tasks, self.sat_states[sat_idx].battery)
                best_sol, best_fit, _ = scheduler.optimize()
                selected = np.where(best_sol == 1)[0]
                executed_tasks = []
                for idx in selected:
                    mt = meta_tasks[idx]
                    executed_tasks.append((mt.target_idx, mt.t_start, mt.t_end))
                    all_executed.add(mt.target_idx)
                if executed_tasks:
                    final_assignments[sat_idx] = executed_tasks

            for sat_idx, executed in final_assignments.items():
                n = len(executed)
                self.sat_states[sat_idx].battery -= n * E_PER_TASK
                if executed:
                    self.sat_states[sat_idx].current_time = max(t[2] for t in executed)

            unassigned = [t for t in remaining_targets if t not in all_executed]
            print(f"Initial: {len(all_executed)} done, {len(unassigned)} missed")

            if len(unassigned) > 0:
                print("Re-planning...")
                if window == 0:
                    final_assignments, unassigned, updated = insertion_rescheduling(
                        unassigned, final_assignments, self.sat_states, visible_windows)
                    if updated:
                        for sat_idx, tasks in final_assignments.items():
                            for tgt_idx, _, _ in tasks:
                                all_executed.add(tgt_idx)
                        unassigned = [t for t in remaining_targets if t not in all_executed]
                        print(f"  After insertion: {len(all_executed)} done")
                if len(unassigned) > 0:
                    final_assignments, unassigned = full_rescheduling(
                        unassigned, final_assignments, self.sat_states,
                        visible_windows, self.sensing_sats, self.target_sats, self.epoch_t)
                    for sat_idx, tasks in final_assignments.items():
                        for tgt_idx, _, _ in tasks:
                            all_executed.add(tgt_idx)
                    print(f"  After full: {len(all_executed)} done, {len(unassigned)} missed")

            self.completed_targets.update(all_executed)
            coverage = len(self.completed_targets) / len(self.target_sats) * 100

            # Reset battery between windows (simplified charging model)
            # Paper: satellites charge for 1h when in sunlight
            # With 1.6h windows, plenty of charging opportunity across windows
            for j, state in self.sat_states.items():
                state.battery = 1.0  # Full recharge between windows

            self.all_results.append({
                "window": window, "executed": len(all_executed),
                "cumulative": len(self.completed_targets), "coverage": coverage,
                "mechanism": best_mechanism, "unassigned": len(unassigned)
            })
            print(f"Window {window+1}: cumulative {len(self.completed_targets)}/{TARGET_TOTAL_SATS} ({coverage:.1f}%)")

        self.total_runtime = time.time() - total_start
        print()
        print(f"HRP-BWOA DONE: {len(self.completed_targets)}/{TARGET_TOTAL_SATS} ({len(self.completed_targets)/TARGET_TOTAL_SATS*100:.1f}%) in {self.total_runtime:.1f}s")
        return self.completed_targets, self.all_results, self.total_runtime
