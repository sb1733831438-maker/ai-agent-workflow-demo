
import numpy as np
from collections import defaultdict
from bwoa import BWOA_Scheduler
from config import E_MIN, E_PER_TASK, D_MIN, T_DATA_PROCESS, BWOA_POPULATION, BWOA_ITERATIONS

def insertion_rescheduling(unassigned_targets, sat_assignments, sat_states, visible_windows):
    """Insertion re-scheduling: for unassigned tasks in window 1, insert into
    other satellites' schedules if they have available power and time.
    (Eq. in paper Section 3.2.3)

    Returns: updated sat_assignments, still_unassigned
    """
    updated = False
    still_unassigned = []

    for tgt_idx in unassigned_targets:
        inserted = False
        # Find all satellites with visible windows for this target
        candidates = []
        for (sat_idx, ti), windows in visible_windows.items():
            if ti == tgt_idx and len(windows) > 0:
                candidates.append((sat_idx, windows))

        # Sort by satellite index (lower index preferred per paper)
        candidates.sort(key=lambda x: x[0])

        for sat_idx, windows in candidates:
            # Check if satellite has sufficient battery
            if sat_states[sat_idx].battery < E_MIN:
                continue

            # Check if there's a time slot that fits
            existing_tasks = sat_assignments.get(sat_idx, [])
            for w in windows:
                t_s, t_e = w
                if t_e - t_s < D_MIN:
                    continue

                # Check if this window conflicts with existing tasks
                fits = True
                for et_tgt, et_s, et_e in existing_tasks:
                    if t_s < et_e and t_e > et_s:  # Overlap
                        fits = False
                        break
                    # Check time gap
                    gap_before = t_s - et_e if t_s > et_e else float('inf')
                    gap_after = et_s - t_e if et_s > t_e else float('inf')
                    if 0 < gap_before < T_DATA_PROCESS:
                        fits = False
                        break
                    if 0 < gap_after < T_DATA_PROCESS:
                        fits = False
                        break

                if fits:
                    if sat_idx not in sat_assignments:
                        sat_assignments[sat_idx] = []
                    sat_assignments[sat_idx].append((tgt_idx, t_s, t_e))
                    sat_states[sat_idx].battery -= E_PER_TASK
                    inserted = True
                    updated = True
                    break

            if inserted:
                break

        if not inserted:
            still_unassigned.append(tgt_idx)

    return sat_assignments, still_unassigned, updated

def full_rescheduling(unassigned_targets, sat_assignments, sat_states,
                      visible_windows, sensing_sats_orbit, target_sats_orbit, epoch_t):
    """Full re-scheduling: add unassigned tasks to other satellites' task pools
    and re-run BWOA. Greedy acceptance (only keep if improves completion count).

    Returns: updated sat_assignments, still_unassigned
    """
    from task_model import MetaTask

    still_unassigned = []
    original_total = sum(len(v) for v in sat_assignments.values())

    for tgt_idx in unassigned_targets:
        best_sat = None
        best_improvement = 0
        best_new_assignments = None

        for (sat_idx, ti), windows in visible_windows.items():
            if ti != tgt_idx:
                continue

            # Build meta-tasks for this satellite including the new task
            existing_meta = []
            if sat_idx in sat_assignments:
                for et_tgt, et_s, et_e in sat_assignments[sat_idx]:
                    existing_meta.append(MetaTask(sat_idx, et_tgt, et_s, et_e))

            for w in windows:
                if w[1] - w[0] >= D_MIN:
                    existing_meta.append(MetaTask(sat_idx, tgt_idx, w[0], w[1]))

            if len(existing_meta) == 0:
                continue

            current_count = len(sat_assignments.get(sat_idx, []))
            # Refund battery for old assignments before BWOA re-optimization
            corrected_battery = min(1.0, sat_states[sat_idx].battery + current_count * E_PER_TASK)
            scheduler = BWOA_Scheduler(existing_meta, corrected_battery)
            best_sol, best_fit, _ = scheduler.optimize()

            improvement = best_fit - current_count

            if improvement > best_improvement:
                best_improvement = improvement
                best_sat = sat_idx
                best_old_count = current_count
                # Build new assignment list
                selected = np.where(best_sol == 1)[0]
                new_tasks = []
                for idx in selected:
                    mt = existing_meta[idx]
                    new_tasks.append((mt.target_idx, mt.t_start, mt.t_end))
                best_new_assignments = new_tasks

        # Greedy: accept if improves
        if best_sat is not None and best_improvement > 0:
            sat_assignments[best_sat] = best_new_assignments
            # Update battery by the net change (not the full new count)
            sat_states[best_sat].battery -= (len(best_new_assignments) - best_old_count) * E_PER_TASK
        else:
            still_unassigned.append(tgt_idx)

    return sat_assignments, still_unassigned
