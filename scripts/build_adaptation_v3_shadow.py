"""
Shadow v3 Source-to-Anime Adaptation Model (v1.75.0 track B).
NEVER modifies frozen adaptation_2027_predictions_t0.json or any *_t0.json file.

Compares 4 models via 5-fold cross-validation on real historical Reading -> Anime pairs:
  1. naive_source_copy: pred_anime = source_cqi
  2. global_delta_prior: pred_anime = source_cqi + mean_train_delta
  3. t0_studio_eb: global_delta_prior + studio EB uplift (matches frozen t0 structure)
  4. v3_genre_cat_absa_ridge: Ridge on source_cqi + reading_category + genre delta priors
     + source 5D ABSA aspects (plot, art, worldbuilding, characters, pacing) + studio EB.

Outputs public/data/adaptation_2027_predictions_v3_shadow.json.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
READING_PATH = ROOT / "public" / "data" / "reading_catalog.json"
T0_PATH = ROOT / "public" / "data" / "adaptation_2027_predictions_t0.json"
GENRE_MAT_PATH = ROOT / "public" / "data" / "genre_adaptation_matrix.json"
STUDIO_IDX_PATH = ROOT / "public" / "data" / "studio_adaptation_index.json"
CATALOG_PATH = ROOT / "public" / "data" / "catalog_index.json"
OUT_PATH = ROOT / "public" / "data" / "adaptation_2027_predictions_v3_shadow.json"

R_AXES = ["plot", "art", "worldbuilding", "characters", "pacing"]
CORE_GENRES = [
    "Action", "Adventure", "Comedy", "Drama", "Ecchi", "Fantasy",
    "Horror", "Mecha", "Music", "Mystery", "Psychological", "Romance",
    "Sci-Fi", "Slice of Life", "Sports", "Supernatural", "Thriller",
]


def _genre_map_from_items(items: List[Dict[str, Any]]) -> Dict[str, List[float]]:
    out: Dict[str, List[float]] = {}
    for x in items:
        d = float(x["delta"])
        for g in x["genres"]:
            out.setdefault(g, []).append(d)
    return out


def _ridge_fit(X: np.ndarray, y: np.ndarray, lam: float = 10.0) -> np.ndarray:
    reg = np.eye(X.shape[1]) * lam
    reg[0, 0] = 0.0
    return np.linalg.solve(X.T @ X + reg, X.T @ y)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    reading: List[Dict[str, Any]] = json.loads(READING_PATH.read_text(encoding="utf-8"))
    t0_doc: Dict[str, Any] = json.loads(T0_PATH.read_text(encoding="utf-8"))
    studio_doc: Dict[str, Any] = json.loads(STUDIO_IDX_PATH.read_text(encoding="utf-8"))
    catalog: List[Dict[str, Any]] = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))

    studio_by_mal: Dict[str, str] = {}
    genres_by_mal: Dict[str, List[str]] = {}
    for it in catalog:
        mid = str(it.get("mal_id") or it.get("id") or "")
        if mid:
            studio_by_mal[mid] = str(it.get("studio") or "").strip().lower()
            genres_by_mal[mid] = list(it.get("genres") or [])

    studio_eb: Dict[str, float] = {}
    for row in studio_doc.get("studios_franchise_dedup") or studio_doc.get("studios") or []:
        nm = str(row.get("name") or "").strip().lower()
        if nm:
            studio_eb[nm] = float(row.get("eb_uplift_vs_avg") or 0.0)

    by_id: Dict[str, Dict[str, Any]] = {str(x.get("id")): x for x in reading}

    # Build deduplicated historical pairs (1 per anime mal_id)
    seen_mal: set[str] = set()
    pairs: List[Dict[str, Any]] = []
    for x in reading:
        ad = x.get("anime_adaptation")
        if not isinstance(ad, dict) or x.get("adaptation_delta") is None:
            continue
        mid = str(ad.get("mal_id") or "")
        if not mid or mid in seen_mal:
            continue
        seen_mal.add(mid)
        src = float(x.get("cqi_rank") or x.get("cqi") or 0.0)
        anm = float(ad.get("cqi_rank") or (src + float(x["adaptation_delta"])))
        asp = x.get("aspects") or {}
        st_key = studio_by_mal.get(mid, "")
        pairs.append({
            "reading_id": str(x.get("id")),
            "mal_id": mid,
            "src_cqi": src,
            "anime_cqi": anm,
            "delta": anm - src,
            "cat": str(x.get("reading_category") or "manga"),
            "genres": list(x.get("genres") or genres_by_mal.get(mid) or []),
            "studio_eb": studio_eb.get(st_key, 0.0),
            "aspects": {a: float(asp[a]) if asp.get(a) is not None else None for a in R_AXES},
        })

    n = len(pairs)
    rng = np.random.default_rng(42)
    perm = rng.permutation(n)
    k_folds = 5
    folds = np.array_split(perm, k_folds)

    y_actual = np.array([p["anime_cqi"] for p in pairs])
    pred_naive = np.array([p["src_cqi"] for p in pairs])
    pred_global = np.zeros(n)
    pred_studio = np.zeros(n)
    pred_genre_eb = np.zeros(n)
    pred_v3 = np.zeros(n)

    def _feat(p: Dict[str, Any], g_prior: Dict[str, float], g_mean: float, asp_means: Dict[str, float], asp_sds: Dict[str, float]) -> np.ndarray:
        # Center genres delta relative to global mean (with EB shrinkage k=15)
        g_ds = [g_prior[g] - g_mean for g in p["genres"] if g in g_prior]
        g_feat = float(np.mean(g_ds)) if g_ds else 0.0
        cat_ln = 1.0 if p["cat"] == "light_novel" else 0.0
        cat_wn = 1.0 if p["cat"] == "web_novel" else 0.0
        cat_mh = 1.0 if p["cat"] == "manhwa" else 0.0
        a_feats = [
            ((p["aspects"][a] - asp_means[a]) / asp_sds[a]) if p["aspects"][a] is not None else 0.0
            for a in R_AXES
        ]
        # Note: studio_eb comes from studio_adaptation_index; in CV we shrink it inside Ridge to prevent overfit
        return np.array([1.0, p["src_cqi"] - 8.2, g_feat, p["studio_eb"], cat_ln, cat_wn, cat_mh, *a_feats], dtype=float)

    for fi in range(k_folds):
        val_idx = set(folds[fi].tolist())
        tr = [pairs[i] for i in range(n) if i not in val_idx]
        tr_deltas = [p["delta"] for p in tr]
        g_mean = float(np.mean(tr_deltas))
        g_map = _genre_map_from_items(tr)
        # Empirical Bayes genre delta prior (k=15)
        g_eb = {g: (sum(vs) + 15.0 * g_mean) / (len(vs) + 15.0) for g, vs in g_map.items()}
        asp_means: Dict[str, float] = {}
        asp_sds: Dict[str, float] = {}
        for a in R_AXES:
            vs = [p["aspects"][a] for p in tr if p["aspects"][a] is not None]
            asp_means[a] = float(np.mean(vs)) if vs else 7.5
            asp_sds[a] = float(np.std(vs)) if len(vs) > 2 and np.std(vs) > 1e-6 else 1.0

        X_tr = np.vstack([_feat(p, g_eb, g_mean, asp_means, asp_sds) for p in tr])
        y_tr = np.array([p["delta"] for p in tr])
        w = _ridge_fit(X_tr, y_tr, lam=25.0)

        for i in folds[fi]:
            p = pairs[i]
            pred_global[i] = p["src_cqi"] + g_mean
            pred_studio[i] = p["src_cqi"] + g_mean + p["studio_eb"]
            g_ds = [g_eb[g] - g_mean for g in p["genres"] if g in g_eb]
            pred_genre_eb[i] = p["src_cqi"] + g_mean + (float(np.mean(g_ds)) if g_ds else 0.0)
            xf = _feat(p, g_eb, g_mean, asp_means, asp_sds)
            pred_v3[i] = p["src_cqi"] + float(xf @ w)

    def _metrics(pred: np.ndarray) -> Dict[str, float]:
        err = pred - y_actual
        return {
            "rmse": round(float(np.sqrt(np.mean(err ** 2))), 4),
            "mae": round(float(np.mean(np.abs(err))), 4),
            "spearman_rho": round(float(stats.spearmanr(pred, y_actual).statistic), 4),
            "bias": round(float(np.mean(err)), 4),
        }

    # Fit full model for shadow 2027 predictions
    g_mean_full = float(np.mean([p["delta"] for p in pairs]))
    g_map_full = _genre_map_from_items(pairs)
    g_eb_full = {g: (sum(vs) + 15.0 * g_mean_full) / (len(vs) + 15.0) for g, vs in g_map_full.items()}
    asp_m_full = {}
    asp_s_full = {}
    for a in R_AXES:
        vs = [p["aspects"][a] for p in pairs if p["aspects"][a] is not None]
        asp_m_full[a] = float(np.mean(vs)) if vs else 7.5
        asp_s_full[a] = float(np.std(vs)) if len(vs) > 2 and np.std(vs) > 1e-6 else 1.0
    X_full = np.vstack([_feat(p, g_eb_full, g_mean_full, asp_m_full, asp_s_full) for p in pairs])
    y_full = np.array([p["delta"] for p in pairs])
    w_full = _ridge_fit(X_full, y_full, lam=25.0)
    feat_names = ["intercept", "src_cqi_c", "genre_eb_shift", "studio_eb", "cat_ln", "cat_wn", "cat_mh", *[f"absa_{a}_z" for a in R_AXES]]

    shadow_items = []
    for t0_it in t0_doc.get("items") or []:
        rid = str(t0_it.get("reading_id") or "")
        rd = by_id.get(rid) or {}
        src = float(t0_it.get("source_cqi") or 0.0)
        st_eb = float(t0_it.get("studio_eb_uplift") or 0.0)
        asp_rd = rd.get("aspects") or {}
        fake_p = {
            "src_cqi": src,
            "genres": list(rd.get("genres") or []),
            "cat": str(t0_it.get("reading_category") or rd.get("reading_category") or "manga"),
            "studio_eb": st_eb,
            "aspects": {a: float(asp_rd[a]) if asp_rd.get(a) is not None else None for a in R_AXES},
        }
        g_ds = [g_eb_full[g] - g_mean_full for g in fake_p["genres"] if g in g_eb_full]
        g_shift = float(np.mean(g_ds)) if g_ds else 0.0
        xf = _feat(fake_p, g_eb_full, g_mean_full, asp_m_full, asp_s_full)
        pred_d_v3 = float(xf @ w_full)
        shadow_items.append({
            "season": t0_it.get("season"),
            "mal_id": t0_it.get("mal_id"),
            "anime_en": t0_it.get("anime_en"),
            "studio": t0_it.get("studio"),
            "reading_id": rid,
            "reading_category": fake_p["cat"],
            "genres": fake_p["genres"],
            "source_cqi": src,
            "t0_predicted_anime_cqi": t0_it.get("predicted_anime_cqi"),
            "t0_predicted_delta": t0_it.get("predicted_delta_vs_source"),
            "v3_genre_eb_shift": round(g_shift, 4),
            "v3_predicted_delta": round(pred_d_v3, 4),
            "v3_predicted_anime_cqi": round(src + pred_d_v3, 3),
            "diff_v3_minus_t0": round((src + pred_d_v3) - float(t0_it.get("predicted_anime_cqi") or 0.0), 3),
            "has_source_absa": any(v is not None for v in fake_p["aspects"].values()),
        })

    # Also evaluate delta-prediction correlation (harder metric than anime_cqi correlation)
    out = {
        "schema": "adaptation_2027_v3_shadow_v1",
        "generated_at": "2027-01-02",
        "note": "Shadow experimental model — frozen adaptation_2027_predictions_t0.json (SHA-256 8b7ebcced725…) is untouched.",
        "t0_sha256_ref": t0_doc.get("sha256"),
        "historical_pairs_n": n,
        "cv_folds": k_folds,
        "global_mean_delta": round(g_mean_full, 4),
        "cv_results": {
            "naive_source_copy": _metrics(pred_naive),
            "global_delta_prior": _metrics(pred_global),
            "t0_global_plus_studio_eb": _metrics(pred_studio),
            "v3_genre_eb_only": _metrics(pred_genre_eb),
            "v3_shadow_ridge_full": _metrics(pred_v3),
        },
        "cv_delta_rho_v3_vs_actual": round(float(stats.spearmanr(pred_v3 - pred_naive, y_actual - pred_naive).statistic), 4),
        "ridge_lambda": 25.0,
        "ridge_coefficients": {nm: round(float(val), 4) for nm, val in zip(feat_names, w_full, strict=True)},
        "caveat": "studio_eb inside historical CV uses pre-computed studio_adaptation_index (mild optimistic bias for t0_studio_eb and v3_shadow_ridge_full vs strictly out-of-fold studio EB); evaluate prospectively on Winter/Spring 2027.",
        "items": shadow_items,
    }
    OUT_PATH.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[OK] {OUT_PATH.name} (n={n}): {out['cv_results']}")


if __name__ == "__main__":
    main()
