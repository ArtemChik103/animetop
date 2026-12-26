"""
Parallel DAG runner for the AnimeTop post-build audit & export suite.
Executes independent statistical audits concurrently while preserving exact upstream dependencies:
  Stage 1 (parallel): staff_search, export_dataset_tables, era_evolution, retro_2026,
                      oot_ablation, absa_v2, signal_dilution, shrinkage, disagreement,
                      affine_cv, weight_sweep, eb_vs_curator, reading_validation,
                      data_health_matrix, winter_2027_eval
  Stage 2 (serial):   run_reading_absa_gap_audit.py (attaches ABSA profiles to reading_catalog.json)
  Stage 3 (parallel): reading_era_evolution, adaptation_paradox, generate_svg_badges, verify_all_requirements
  Stage 4 (optional): --with-notebook re-executes notebooks/reproduce_honest_cqi.ipynb
"""

from __future__ import annotations

import argparse
import concurrent.futures
import os
import subprocess
import sys
import time
from typing import List, Tuple

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(BASE_DIR, "scripts")

# Longest-Processing-Time-First (LPT) ordering minimizes tail stragglers across the worker pool.
STAGE_1: List[List[str]] = [
    ["run_oot_ablation.py"],
    ["run_shrinkage_audit.py"],
    ["run_signal_dilution_audit.py"],
    ["run_eb_vs_curator_audit.py"],
    ["run_affine_absa_cv.py"],
    ["run_absa_weight_sweep.py"],
    ["build_data_health_matrix.py"],
    ["export_dataset_tables.py"],
    ["run_reading_validation_audit.py"],
    ["run_absa_disagreement_audit.py"],
    ["audit_absa_v2.py"],
    ["build_era_evolution_report.py"],
    ["build_staff_search.py"],
    ["evaluate_winter_2027_predictions.py", "--checkpoint", "auto"],
    ["build_2026_retro_report.py"],
]
STAGE_2: List[List[str]] = [["run_reading_absa_gap_audit.py"]]
STAGE_3: List[List[str]] = [
    ["build_reading_era_evolution.py"],
    ["build_adaptation_paradox_report.py"],
    ["generate_svg_badges.py"],
    ["verify_all_requirements.py"],
]


def _run_script(cmd_args: List[str]) -> Tuple[str, int, float, str]:
    label = " ".join(cmd_args)
    full_cmd = [sys.executable, "-u", os.path.join(SCRIPTS_DIR, cmd_args[0]), *cmd_args[1:]]
    t0 = time.perf_counter()
    proc = subprocess.run(full_cmd, cwd=BASE_DIR, capture_output=True, text=True, encoding="utf-8", errors="replace")
    dt = time.perf_counter() - t0
    tail = "\n".join((proc.stdout + proc.stderr).strip().splitlines()[-3:])
    return label, proc.returncode, dt, tail


def _run_stage(name: str, jobs: List[List[str]], workers: int) -> bool:
    t0 = time.perf_counter()
    print(f"=== {name} ({len(jobs)} jobs, workers={workers}) ===", flush=True)
    ok = True
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, min(workers, len(jobs)))) as pool:
        futs = [pool.submit(_run_script, j) for j in jobs]
        for fut in concurrent.futures.as_completed(futs):
            label, rc, dt, tail = fut.result()
            status = "OK" if rc == 0 else f"FAIL({rc})"
            print(f"  [{status}] {dt:5.1f}s  {label}", flush=True)
            if rc != 0:
                ok = False
                if tail:
                    print(f"    {tail}", flush=True)
    print(f"--- {name} finished in {time.perf_counter() - t0:.1f}s ---", flush=True)
    return ok


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=min(6, os.cpu_count() or 4))
    ap.add_argument("--with-notebook", action="store_true")
    args = ap.parse_args()

    t_all = time.perf_counter()
    if not _run_stage("Stage 1 (independent audits & exports)", STAGE_1, args.workers):
        sys.exit(1)
    if not _run_stage("Stage 2 (Reading ABSA attach)", STAGE_2, 1):
        sys.exit(1)
    if not _run_stage("Stage 3 (downstream reports, badges, verify)", STAGE_3, args.workers):
        sys.exit(1)
    if args.with_notebook:
        t_nb = time.perf_counter()
        print("=== Stage 4 (reproduce_honest_cqi.ipynb) ===", flush=True)
        proc = subprocess.run(
            ["jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace", "notebooks/reproduce_honest_cqi.ipynb"],
            cwd=BASE_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0:
            print(proc.stdout + proc.stderr, file=sys.stderr)
            sys.exit(proc.returncode)
        print(f"  [OK] {time.perf_counter() - t_nb:5.1f}s  reproduce_honest_cqi.ipynb", flush=True)
    print(f"ALL_AUDITS_DONE in {time.perf_counter() - t_all:.1f}s", flush=True)


if __name__ == "__main__":
    main()
