import numpy as np
import time
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import *
from constellation import create_walker_constellation
from rolling_framework import RollingFramework
from visualization import generate_html_report

def main():
    print("Python executable:", sys.executable)
    print("Working directory:", os.getcwd())
    print("NumPy version:", np.__version__)
    print("NumPy path:", np.__file__)
    print("=" * 60)
    print("HRP-BWOA: Multi-constraint Task Planning for")
    print("Mega-constellation Situational Awareness")
    print("=" * 60)

    print()
    print("Generating sensing constellation...")
    sensing_sats = create_walker_constellation(
        SENSING_TOTAL_SATS, SENSING_PLANES, SENSING_PHASE_FACTOR,
        SENSING_ALTITUDE_KM, SENSING_INCLINATION_DEG, SENSING_ECCENTRICITY)
    print(f"  Sensing: {len(sensing_sats)} satellites")

    print("Generating target constellation...")
    target_sats = create_walker_constellation(
        TARGET_TOTAL_SATS, TARGET_PLANES, TARGET_PHASE_FACTOR,
        TARGET_ALTITUDE_KM, TARGET_INCLINATION_DEG, TARGET_ECCENTRICITY)
    print(f"  Target: {len(target_sats)} satellites")

    from datetime import datetime
    epoch_dt = datetime(2023, 1, 1, 0, 0, 0)
    j2000 = datetime(2000, 1, 1, 12, 0, 0)
    epoch_t = (epoch_dt - j2000).total_seconds()

    print()
    print(f"Simulation: {TOTAL_SIM_HOURS}h, {NUM_ROLLING_WINDOWS} windows x {ROLLING_WINDOW_HOURS}h")
    print(f"BWOA: pop={BWOA_POPULATION}, iter={BWOA_ITERATIONS}")
    print(f"Constraints: dmin={D_MIN}s, Emin={E_MIN}, tcharge={T_SUN_CHARGE}s, tdata={T_DATA_PROCESS}s")
    print()

    # Run HRP-BWOA
    framework = RollingFramework(sensing_sats, target_sats, epoch_t)
    completed, all_results, runtime = framework.run()

    # Simplified traditional method comparison
    print()
    print("Running traditional method comparison...")
    from task_assignment import TaskAssignment
    from orbit import compute_visible_windows
    from task_model import MetaTask
    from bwoa import BWOA_Scheduler

    total_duration = TOTAL_SIM_HOURS * 3600.0
    remaining_sats_list = target_sats
    idx_map_full = {new: old for new, old in enumerate(range(len(target_sats)))}

    t0 = time.time()
    vw_raw, _, _, _ = compute_visible_windows(
        sensing_sats, remaining_sats_list, 0, total_duration, TIME_STEP, SENSING_RANGE_KM, epoch_t)
    vw_traditional = {}
    for (sat_idx, new_tgt), windows in vw_raw.items():
        vw_traditional[(sat_idx, idx_map_full[new_tgt])] = windows

    assigner_trad = TaskAssignment(remaining_sats_list, sensing_sats, vw_traditional)
    assignments_time = assigner_trad.assign_by_time()
    traditional_executed = set()
    for sat_idx, task_list in assignments_time.items():
        meta_tasks = [MetaTask(sat_idx, tgt, ts, te) for tgt, ts, te in task_list if te - ts >= D_MIN]
        if len(meta_tasks) > 0:
            scheduler = BWOA_Scheduler(meta_tasks, 1.0)
            best_sol, best_fit, _ = scheduler.optimize()
            selected = np.where(best_sol == 1)[0]
            for idx in selected:
                traditional_executed.add(meta_tasks[idx].target_idx)
    traditional_time = time.time() - t0
    print(f"  Traditional method: {len(traditional_executed)} tasks in {traditional_time:.1f}s")

    comparison = {
        "HRP-BWOA": {"tasks": len(completed), "time": runtime},
        "Traditional": {"tasks": len(traditional_executed), "time": traditional_time},
    }

    # Generate HTML report with interactive Plotly charts
    print()
    print("Generating HTML report...")
    report_path = os.path.join(os.path.dirname(__file__), "report.html")
    generate_html_report(all_results, comparison, len(target_sats), runtime, report_path)

    print()
    print("=" * 60)
    print("SIMULATION COMPLETE")
    print(f"HRP-BWOA:       {len(completed)}/{len(target_sats)} ({len(completed)/len(target_sats)*100:.1f}%) in {runtime:.1f}s")
    print(f"Traditional:     {len(traditional_executed)}/{len(target_sats)} ({len(traditional_executed)/len(target_sats)*100:.1f}%) in {traditional_time:.1f}s")
    print(f"Open report:     {report_path}")
    print("=" * 60)

if __name__ == "__main__":
    main()
