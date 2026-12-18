"""Run Out-of-Time validation and module ablation study, saving report to data/oot_ablation_report.json."""

import json
import os
import sys

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src_dir = os.path.join(base_dir, "src")
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from animetop.core.validation import run_oot_ablation_study


def main() -> None:
    report = run_oot_ablation_study(2019, 2022)
    out_path = os.path.join(base_dir, "data", "oot_ablation_report.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    # Also copy into public/data/ for frontend inspection if needed
    pub_path = os.path.join(base_dir, "public", "data", "oot_ablation_report.json")
    os.makedirs(os.path.dirname(pub_path), exist_ok=True)
    with open(pub_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
