# AnimeTop — System Architecture

AnimeTop is a static, zero-backend analytical platform that computes the **Honest CQI (Composite Quality Index)** across 83 curated anime collections (3,704 unique anime and donghua titles, 1960–2026, 5,095 slots) plus the Reading Edition (777 manga, light novel, manhwa, manhua, and web novel titles, 251 creators), and ships a fast Astro + Svelte 5 web app, static JSON API v1, SVG badges, embeddable iframes, and Chrome/Firefox browser extensions.

## High-Level Data Pipeline

```mermaid
flowchart LR
    subgraph Sources["Upstream Sources (Cached)"]
        MAL["MyAnimeList / Jikan / Parquet"]
        AL["AniList GraphQL (scores, tags, reviews)"]
        SH["Shikimori (scores, RU titles)"]
        BG["Bangumi (CN scores & votes)"]
        AD["AniDB (hardcore DB scores & votes)"]
        FM["Filmarks (JP cinema/series scores & votes)"]
    end

    subgraph Core["Python Statistical Core (src/animetop)"]
        NORM["Zero-Drift Calibration\n(Median/MAD + ECDF + Scale Shift)"]
        REV["Author-Centered Reviews\n(Student-t + Empirical Bayes)"]
        SEQ["Franchise Funnel DAG\n(Sequel Selection Bias B_seq)"]
        ABSA["Blind ABSA v2 (Groq Qwen)\nref_mal_omitted=true"]
        CQI["Honest CQI Engine\n4 Presets + Pareto + Bootstrap CI"]
    end

    subgraph Artifacts["Static Build & Distribution"]
        COLS["18 Collections JSON\n+ catalog_index.json\n+ catalog_lite.json"]
        API["Static API v1\n/api/v1/*.json\n/badge/{id}.svg\n/embed/{id}/"]
        WEB["Astro 5 + Svelte 5\nGitHub Pages + PWA"]
        EXT["MV3 Chrome / Firefox\nBrowser Extension v1.3.0"]
    end

    Sources --> NORM
    Sources --> REV
    Sources --> SEQ
    REV --> ABSA
    NORM --> CQI
    REV --> CQI
    SEQ --> CQI
    ABSA --> CQI
    CQI --> COLS
    COLS --> API
    COLS --> WEB
    API --> EXT
```

## Key Components

| Layer | Path | Responsibility |
|---|---|---|
| Core Math | `src/animetop/core/` | `cqi.py` (4 scoring presets), `cultural.py` (5-platform zero-drift consensus), `reviews.py` (Mean-Centering + Student-t EB), `sequel.py` (franchise funnel discount), `validation.py` (OOT & connoisseur holdout benchmarks). |
| Data Builders | `scripts/build_all_collections.py` | Orchestrates 18 collections (All-Time Top-250, 2026 seasons, 2020–2026 years, 3 classic eras, 3 themed shelves: `movies-top`, `niche-gems`, `donghua-top`), `catalog_index.json`, and lean `catalog_lite.json`. |
| Audits & Trackers | `scripts/audit_absa_v2.py`, `scripts/evaluate_winter_2027_predictions.py` | Blind ABSA calibration audit (proving zero MAL-anchoring) and frozen `t=0` Winter 2027 pedigree forecast tracker. |
| Frontend | `src/pages/`, `src/components/`, `src/layouts/Layout.astro` | Astro SSG pages (`/`, `/catalog/`, `/franchises/`, `/creators/`, `/lab/`, `/versus/`, `/developers/`, `/anime/[id]/`, `/embed/[id]/`), Svelte 5 islands, global `Ctrl+K` command palette, `RU/EN` i18n, PWA `sw.js`. |
| Browser Extensions | `extension/`, `extension_firefox/` | MV3 content scripts injecting Honest CQI badges & hover cards across MAL, AniList, Shikimori, Bangumi, and AniDB using static `/api/v1/lookup.json`. |
| CI/CD | `.github/workflows/` | `ci.yml` (`ruff`, `mypy`, `svelte-check`, `pytest`, frontend unit tests, Astro build), `pages.yml` (subpath `/animetop/` deploy), `e2e.yml` (Playwright + subpath QA + Lighthouse budget), `refresh-data.yml` (scheduled cache & data refresh). |

## Statistical Integrity Rules

1. **Zero Synthetic Data:** Automated guard tests verify zero fabricated reviews in aggregated JSONs and collections.
2. **Cross-Collection Zero-Drift:** Every title appearing in multiple collections (`all-time`, years, eras, themed shelves) carries identical `cqi`, `cqi_rank`, and `delta` values.
3. **Blind ABSA:** All 531+ `balanced_v2` profiles are generated with `ref_mal_omitted: true`, preventing MAL score anchoring.
4. **Honest Validation:** Editorial tilts (`passion_adj`, `peak_adj`) are openly documented on `/lab/` alongside paired bootstrap 95% confidence intervals rather than tuned against a constant benchmark.
