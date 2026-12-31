"""Invariants for v1.65.0: obs=4 BGM/Filmarks/AniDB recovery, 0 zero-vote Filmarks, SKIP_OG E2E, chart 21, 34 dataset resources."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_v165_three_east_caches_spotless() -> None:
    bgm = json.loads((ROOT / "data" / "bangumi_cache.json").read_text(encoding="utf-8"))
    bids = [int(v["bangumi_id"]) for v in bgm.values() if isinstance(v, dict) and v.get("bangumi_id")]
    assert len(bids) == len(set(bids)) and len(bgm) >= 3360

    fm = json.loads((ROOT / "data" / "filmarks_cache.json").read_text(encoding="utf-8"))
    vods = [k for k, v in fm.items() if isinstance(v, dict) and "/vod" in str(v.get("url") or "")]
    urls = [str(v["url"]).rstrip("/") for v in fm.values() if isinstance(v, dict) and float(v.get("score") or 0) > 0 and v.get("url")]
    zv = [k for k, v in fm.items() if isinstance(v, dict) and float(v.get("score") or 0) > 0 and int(v.get("votes") or 0) == 0]
    assert not vods and len(urls) == len(set(urls)) and not zv
    assert len(urls) >= 2460
    assert int(fm["6310"]["votes"]) == 169
    assert not fm["894"].get("score")  # Reverted Episode of Bardock mismatch

    adb = json.loads((ROOT / "data" / "anidb_cache.json").read_text(encoding="utf-8"))
    aids = [int(v["anidb_id"]) for v in adb.values() if isinstance(v, dict) and v.get("anidb_id")]
    valid_adb = sum(1 for v in adb.values() if isinstance(v, dict) and float(v.get("score") or 0) > 0 and int(v.get("votes") or 0) >= 20)
    assert len(aids) == len(set(aids)) and valid_adb >= 1645
    assert (ROOT / "data" / "anidb_cache.json").read_text(encoding="utf-8").count("\n") == 0


def test_v165_coverage_e2e_chart21_and_dataset() -> None:
    imp = json.loads((ROOT / "public" / "data" / "v165_audit_impact_report.json").read_text(encoding="utf-8"))
    assert imp["schema"] == "v165_audit_impact_v1"
    assert imp["obs_after"]["5"] >= 1140
    assert imp["conf_after"]["high"] >= 2090

    cat = json.loads((ROOT / "public" / "data" / "catalog_index.json").read_text(encoding="utf-8"))
    assert not [x for x in cat if not x.get("studio") or "unknown" in str(x.get("studio")).lower()]
    obs_c = Counter(len((x.get("cultural") or {}).get("observed_platforms") or []) for x in cat)
    assert obs_c[5] >= 1140

    e2e = (ROOT / ".github" / "workflows" / "e2e.yml").read_text(encoding="utf-8")
    assert e2e.count("SKIP_OG: '1'") >= 2

    c21 = ROOT / "docs" / "release_v140" / "21_v164_dedup_and_coverage.png"
    assert c21.exists() and c21.stat().st_size > 50_000

    bundle = (ROOT / "scripts" / "build_open_dataset_bundle.py").read_text(encoding="utf-8")
    assert "v165_audit_impact_report.json" in bundle

    nb = (ROOT / "notebooks" / "reproduce_honest_cqi.ipynb").read_text(encoding="utf-8")
    assert "v1.65" in nb and "v165_audit_impact_report.json" in nb
