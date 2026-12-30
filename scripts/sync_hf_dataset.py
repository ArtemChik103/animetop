"""
Sync dist_dataset/ to Hugging Face Dataset repo (`pechkurofff/animetop-honest-cqi`).
Supports --dry-run to validate the bundle without uploading.
Uses HF_TOKEN from environment or existing local `huggingface_hub` login (never logs tokens).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUNDLE_DIR = ROOT / "dist_dataset"
DEFAULT_REPO = "pechkurofff/animetop-honest-cqi"


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Sync AnimeTop open dataset bundle to Hugging Face Hub.")
    parser.add_argument("--repo", default=DEFAULT_REPO, help="HF dataset repo id (owner/name)")
    parser.add_argument("--dry-run", action="store_true", help="Verify bundle and print files without uploading")
    parser.add_argument("--rebuild", action="store_true", help="Rebuild dist_dataset/ before syncing")
    args = parser.parse_args()

    if args.rebuild or not (BUNDLE_DIR / "datapackage.json").exists():
        sys.path.insert(0, str(ROOT / "scripts"))
        import build_open_dataset_bundle

        build_open_dataset_bundle.main()

    dp_path = BUNDLE_DIR / "datapackage.json"
    dp = json.loads(dp_path.read_text(encoding="utf-8"))
    ver = str(dp.get("version") or "unknown")
    files = sorted(p for p in BUNDLE_DIR.iterdir() if p.is_file())
    tot_mb = sum(p.stat().st_size for p in files) / (1024 * 1024)
    print(f"[INFO] Bundle v{ver}: {len(files)} files ({tot_mb:.2f} MB) -> {args.repo}")

    if args.dry_run:
        for f in files:
            print(f"  - {f.name} ({f.stat().st_size} B)")
        print("[OK] Dry-run complete (nothing uploaded).")
        return

    from huggingface_hub import HfApi

    token = os.environ.get("HF_TOKEN") or None
    api = HfApi(token=token)
    me = api.whoami()
    print(f"[INFO] Authenticated as: {me.get('name', 'unknown')}")
    res = api.upload_folder(
        folder_path=str(BUNDLE_DIR),
        repo_id=args.repo,
        repo_type="dataset",
        commit_message=f"chore(dataset): sync AnimeTop Honest CQI v{ver}",
        delete_patterns=["*.tmp"],
    )
    print(f"[OK] Uploaded v{ver} to https://huggingface.co/datasets/{args.repo} ({res})")


if __name__ == "__main__":
    main()
