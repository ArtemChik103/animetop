# Changelog

All notable changes to AnimeTop are documented in this file.

## [v1.83.0] — 2027-01-02 (rev_adj Source-Provenance Audit, Reading Live Apples-to-Apples Check, ReviewSortExplorer, rev_source Badges & Ext v2.31.0, BibTeX/APA, Cron Sync, T+7 Smoke Test, Helper Split & Chart 38)

### `rev_adj` Source-Provenance Audit & Live Real-Data Expansion (`scripts/build_v183_provenance_audit.py`)
- **Era Provenance Skew Mapped (`public/data/rev_adj_provenance_audit.json`, `rev_source_map.json`: `2,988` non-empty keys; `v1.x` catalog frozen):** `<2000` is **`82.4%`** legacy Jikan (`supp_only`, `0` `newest_only`), `2000–2014` **`53.5%`**, `2015–2021` **`31.0%`**, and `2022–2026` **`73.0%`** unreviewed (`none`). `newest_only` (`n=65`) carries **`mean rev_adj = −0.0502★`** and **`Δρ = −0.0244`** vs `z_east`, compared with `both_new_supp` (`n=941`, `Δρ = −0.0148`), `none` (`n=850`, `Δρ = −0.0025`), and `supp_only` (`n=1,982`, `Δρ = −0.0006`).
- **Triple-Source Shift (`n=97` exact same anime):** `live sort=newest 7.294★` > `legacy Jikan 7.000★` > `live sort=suggested 6.775★` (`Jikan − live suggested = +0.225★`, `newest − Jikan = +0.294★`).
- **Live MAL HTML & Reading Ceiling (`0` blocks, `0` synthetics):** Added **`+25`** top `2022–2026` anime `sort=newest` entries (`mal_reviews_newest_cache.json.gz`: `1,071 → 1,096` keys, leaving `jikan_reviews_supplement.json.gz` untouched so `v1.x` rankings stay frozen) and **`+24`** live Reading `sort=suggested` pairs (`data/reading_mal_reviews_suggested_live.json.gz`: `16+y n=8` shows `newest − suggested = +0.817★ [+0.157, +1.465]*`, `≤4★: 8.1% → 19.0%`). Confirmed `0/134` live AniList GraphQL reviews and `0/15` live MAL manga reviews on `Reading no_absa` (`877/1,024` honest ceiling).

### Product Showcase, Transparency & `Ext v2.31.0`
- **Interactive `ReviewSortExplorer.svelte` & Chart `38`:** Mounted tabbed SVG explorer (`Live vs Mixed`, `% ≤4★`, `Score Std`, `Helpful Votes`, `Reading Corpus`) on `/story/#review-sort-mechanics` and `/lab/#v2-rfc`, and visually verified `docs/release_v140/38_v183_rev_provenance_and_reading_apples.png`.
- **Per-Title `rev_source` Pills & Citation Cards:** Added `src/utils/revSource.js` (`Rev: Jikan` / `Rev: Mixed` / `Rev: Newest`) on `/anime/[id]/` and lazily inside **Extension / Userscript `v2.31.0`** (`0` `innerHTML`, fetches `/api/v1/rev-source-map.json`), plus BibTeX/APA copy cards on `/developers/` and the `#jikan-confound` case study on `/methodology/`. Updated `docs/V2_SPEC_RFC.md` to `v1.2`.

### Cron Automation, `T+7` Smoke Test & Helper Decomposition
- **Weekly Cron & `T+7` Readiness:** Wired `build_all_scientific_audits.py --fast`, `build_v183_provenance_audit.py`, and `build_winter_2027_checkpoint_chart.py --dry-run` into `.github/workflows/refresh-data.yml`, and added `tests/test_winter_2027_t7_smoke.py` covering synthetic in-memory `rated > 0` (`matched_titles=12`) without touching frozen `*_t0.json`.
- **Architecture Cleanup:** Extracted pure review/baseline/platform logic into `src/animetop/core/enricher_review_metrics.py` (`enricher_helpers.py: 632 → 464` lines), removed unused `tr` import in `GlobalCatalogView.svelte`, mirrored `3` new `/api/v1/` endpoints (`84` resources, `6.17 MB`), and executed both notebooks through `v1.83`.

## [v1.82.0] — 2027-01-02 (Apples-to-Apples Live Review-Sort Mechanics n=115, Reading ABSA Ceiling 877/1,024, Story Ch.06, Promotion Gate Scorecard, GlobalCatalogFilterBar, Ext v2.30.0 & Chart 37)

### Live HTML Review-Sort Mechanics & Scraper-Era Confound Discovery (`scripts/build_v182_review_mechanics.py`)
- **Expanded Dedicated `sort=suggested` Cache (`89 → 149` keys, `0` collisions):** Politely fetched `60` live HTML `sort=suggested` pages (`20` `6–10y`, `20` `11–15y`, `20` `16+y`, `1.7s` delay + jitter, `0` blocks) matching titles already in `mal_reviews_newest_cache.json.gz`.
- **Confound Overturned (`review_sort_mechanics_v182.json`, `n=115` strictly disjoint live-HTML pairs):** Removing legacy Jikan mixing proves `newest − suggested` stays **positive in all 5 age buckets** (`0–2y: +0.699★`, `3–5y: +0.600★`, `6–10y: +0.245★`, `11–15y: +0.526★`, `16+y: +0.459★`). Across every era, MAL `sort=suggested` **nearly doubles `≤4★` reviews** (`12.5–13.5% → 21.2–25.8%`), raises score std (`1.96–2.17 → 2.24–2.45`), and lifts `helpful_count` `16×–60×` (`3–6 → 86–195`). The apparent negative dip on `11–16+y` in `v1.81`'s mixed curve came from warmer legacy Jikan reviews. Still, live `newest − MAL` drops steepest on `0–5y` hits (`−0.923★` to `−0.972★` vs `−0.534★` to `−0.668★` on `6–16+y`). Cross-corpus Reading Edition (`138` disjoint pairs) stays flat near `−0.28★` across `6–16+y`.
- **Updated `docs/V2_SPEC_RFC.md` to `v1.1`:** Documents why `v2.0` must age-gate `rev_adj` itself for `age < 6` rather than switching to `sort=suggested`.

### Honest Reading ABSA Ceiling (`public/data/reading_absa_ceiling_v182.json`)
- **Zero-Network Verification (`877/1,024`, `85.6%`):** Confirmed `0/147` `no_absa` entries have `>=2` cached Bangumi comments (`31` have only `1` short comment, `116` have `0`), `0` have cached AniList reviews, and `0` have cached MAL reviews. No synthetic or 1-comment scores were fabricated.

### Story Chapter `06`, Promotion Gate, Cleanup & `Ext v2.30.0`
- **Product Showcase:** Added Chapter `06` (`#review-sort-mechanics`) to `src/components/StoryPage.astro` (EN & RU), mounted `src/components/V2PromotionGateScorecard.astro` on `/winter-2027/` and `/lab/#v2-rfc`, replaced stale hardcoded `496` in `LabPage.astro`, visually verified Chart `37` (`docs/release_v140/37_v182_review_mechanics_and_reading_ceiling.png`), and updated **Extension / Userscript `v2.30.0`** tooltip text (`0` `innerHTML`).
- **Maintainability & Bundle:** Extracted `src/components/GlobalCatalogFilterBar.svelte` (`GlobalCatalogView.svelte: 619 → 475` lines), added unified `scripts/build_all_scientific_audits.py` runner, mirrored `review_sort_mechanics_v182.json`, `reading_absa_ceiling_v182.json`, and `v182_audit_impact_report.json` in `/api/v1/` (`81` resources, `6.13 MB`), and executed both notebooks through `v1.82`.

## [v1.81.0] — 2027-01-02 (Powered Disjoint newest-vs-suggested n=868, Final Bangumi Ceiling +12/+4, v2-shadow UI/Ext v2.29.0, Winter Checkpoint Chart & Chart 36)

### Powered Disjoint `sort=newest` vs `sort=suggested` Audit (`868` pairs)
- **Dedicated `data/mal_reviews_suggested_cache.json.gz` (`scripts/fetch_mal_suggested_audit.py`):** Politely collected `sort=suggested` reviews (`+88`, total `89`) and `0–2y (2025–2026)` `sort=newest` reviews (`+20`, total `1,071`; `stopped=False`) into separate caches so sorts never collide. Added permanent guard `test_mal_reviews_no_sort_collision()` in `tests/test_cache_schemas.py`.
- **Strictly Monotonic Reversal (`rev_adj_newest_vs_suggested.json`, `n=963` matched, `868` disjoint pairs):** `0–2y (h=23)`: **`+0.699★`**, `3–5y (h=32)`: **`+0.600★`**, `6–10y (h=118)`: **`+0.038★`**, `11–15y (h=205)`: **`−0.084★`**, `16+y (h=490)`: **`−0.383★`**. Added bootstrap 95% CIs and live display inside `V179SciencePanel.astro`.
- **Why `0–5y` Reviews Sit Below MAL Headline:** Paired checks show MAL's `sort=suggested` feed runs **even harsher** than `sort=newest` on recent hits (`0–2y`: `newest − MAL = −0.966★`, `suggested − MAL = −1.636★`; `3–5y`: `−0.923★` vs `−1.523★`), e.g. *Solo Leveling* (`8.12 / 5.50 / 3.85`), *Re:ZERO S3* (`8.41 / 5.75 / 4.75`), *Frieren S2* (`8.83 / 7.95 / 5.65`), and *Frieren S1* (`9.24 / 7.45 / 6.40`).

### Final Bangumi Sweep & Ceiling (`public/data/bangumi_ceiling_v181.json`)
- **Anime (`data/bangumi_cache.json`: `3,592 → 3,604` unique, `3,354` active in catalog):** Probed `60` remaining non-OVA candidates and manually verified **`+12`** exact year/episode/platform matches (`36259`, `2147`, `9645`, `6560`, `783`, `33035`, `3356`, `11595`, `3008`, `45558`, `5023`, `5476`; rejected `36480`, `64505`, `50207`). Rebuilt all `83` collections (`unk_studios=0`, `no_ru=0`, `miss_pc=0`, `miss_wl_en=0`, `obs=4: 1,275 → 1,279`, `obs=3: 968 → 965`, `high: 2,165 → 2,167`, `true_unmatched_series: 60 → 49`, `structural: 112 (23.1%)`).
- **Reading Edition (`906/1,024` Bangumi, `+4`):** Probed all `63` remaining `manga`, `light_novel`, and `manhua` gaps; verified **`+4`** matches (*Magus of the Library* `227320`, *NieR:Automata: Long Story Short* `227249`, *Dragon Quest: Adventure of Dai* `43561`, *Feng Shen Ji III* `77284`; rejected `10` volume/databook/wrong-series collisions). Remaining `118` gaps are dominated by `manhwa` (`50`) and `manhua` (`42`).

### `v2-shadow` UI, Extension `v2.29.0`, Checkpoint Tool & Archive
- **Read-only `v2.0` Shadow Preview (`v1.x` frozen):** Added `v2-shadow: OFF/ON` toggle in `GlobalCatalogView.svelte` / `globalCatalogFilter.js` (`half_under_6`), `v2-shadow Δ` pills on `AnimeDetailPage.astro` and **Extension / Userscript `v2.29.0`** (`0` `innerHTML`, `SCHEMA_VERSION=18`, synced `DEC_MEANS`/`REMAKE_INDEX`), plus batch `v2_shadow_biggest_shifts` inside `animetop_mcp.py:audit_mal_xml`.
- **Winter 2027 Prep & Maintenance:** Added one-command `scripts/build_winter_2027_checkpoint_chart.py` (`--dry-run` verified in-memory), visually verified Chart `36` (`docs/release_v140/36_v181_newest_vs_suggested_powered_and_bangumi_ceiling.png`), archived `42` older bullets (`v1.28–v1.69`) from `README.md` into `docs/ARCHIVE_RELEASES.md`, executed both notebooks through `v1.81`, and mirrored `bangumi_ceiling_v181.json` and `v181_audit_impact_report.json` in `/api/v1/` (`78` resources, `6.12 MB`).

## [v1.80.0] — 2027-01-02 (Powered 3–5y sort=newest Check, Disjoint Overlap Fix, +9/+5 Verified Bangumi Matches, api_v1_manifest Split, Story Chapter 05 & Chart 35)

### Powered `sort=newest` Review Check & Self-Overlap Bug Fix (`scripts/audits/rev_newest_cause.py`)
- **`3–5y (2022–2024)` Sample Nearly Tripled (`n: 13 → 37`, total `920 → 944`):** Fetched `sort=newest` (1 page, `+490` MAL reviews across `25/25` titles) and mirrored all `24` `len==20` keys into `data/mal_reviews_newest_cache.json.gz` (`1,027 → 1,051`; raw `jikan_reviews_supplement.json` cleanly removed). Pooled `3–5y` `newest − MAL` drops to **`−0.799★ [−1.047, −0.547]`** (original `n=13`: `−0.473★`; targeted top-`|rev_adj|` `n=24`: `−0.975★`, e.g. *Solo Leveling* `−2.62★`, *Re:ZERO S3* `−2.66★`).
- **Disjoint-Username `newest − helpful` Fix:** Removed the `helpful_count >= 5` self-overlap fallback inside `rev_newest_cause.py` that recycled contrarian rants from `sort=newest` itself (which falsely spiked `3–5y` to `+1.363★`). Under strict disjoint usernames, `3–5y` shifts to **`−0.231★` (`h_n=5`)**, `6–10y` **`+0.038★` (`h_n=118`)**, `11–15y` **`−0.084★` (`h_n=205`)**, and `16+y` **`−0.383★` (`h_n=490`)**.

### Verified Bangumi Closure (`+9` Anime, `+5` Reading — Zero Duplicates)
- **Anime (`bangumi_cache.json`: `3,583 → 3,592` unique; active `3,342 → 3,351`):** Manually verified type, year, episode count, and uniqueness before adding `37936` (*Fog Hill of Five Elements*, `305515`), `60108` (*One Piece Log: Fish-Man Island Saga*, `518603`), `50672` (*Sasaki and Miyano OVA*, `366566`), `27947` (*Lupin the 3rd Part IV*, `115661`), `27663` (*Baby Steps 2*, `113906`), `137` (*Hunter x Hunter: Yorknew City*, `10356`), `2355` (*Devilman: The Demon Bird*, `24154`), `1316` (*Idaten Jump*, `47534`), and `5306` (*Tales of Symphonia: Tethe'alla Arc*, `4480`). Rejected `10370` (*Metal Fury* 2011 vs *Baku* 2010 mismatch). Rebuilt all `83` collections (`unk_studios=0`, `no_ru=0`, `miss_pc=0`, `miss_wl_en=0`, `obs=4: 1,266 → 1,275`, `obs=3: 977 → 968`, `high: 2,161 → 2,165`, missing Bangumi `496 → 487`, true unmatched `69 → 60`).
- **Reading Edition (`902/1,024` Bangumi, `+5`):** Added verified `bgm_id` entries for *JoJo* Parts `3` (`52967`), `4` (`52968`), `5` (`52969`), `9` (`347031`), and *Killing Slimes for 300 Years* light novel (`208489`, rejecting manga `218425`). Rejected *Umineko EP1* manga collision (`92958`), *NieR* guidebooks, and *JoJo Part 1/2* mismatch; skipped ambiguous *Steins;Gate* combined novel (`40575`).

### Architecture, Story Arc Wrap-Up & Readiness Guards
- **Extracted `scripts/api_v1_manifest.mjs` (`astro.config.mjs`: `623 → 206` lines):** Moved `indexEndpoints`, `apiMirrorPairs`, `openapiPaths`, and `summaryLinks` into a single declarative module and updated all referencing tests while keeping the `<640`-line guard strictly on `astro.config.mjs`. Converted `appCollectionLoader.js` helpers to `async function` (`pnpm run check`: `0 errors, 0 warnings, 0 hints`).
- **Chart `35`, Story Chapter `05` & Dynamic Lab Header:** Added visually verified `docs/release_v140/35_v180_newest_cause_powered_and_arc_summary.png`, mounted Chapter `05` (`#arc-summary`) in `src/components/StoryPage.astro` (EN & RU, linking `docs/V2_SPEC_RFC.md` and `/lab/#v179-audits`), and replaced hardcoded `496` in `V179SciencePanel.astro` with live `{bt.missing_bangumi_total}`.
- **Readiness & Bundle:** Expanded `scripts/verify_winter_2027_readiness.py` to enforce `astro.config.mjs < 640` and `sync_ext_offline_tables.py --check`. Refreshed `v1.76`–`v1.79` audits, published `v180_audit_impact_report.json` (`/api/v1/v180-audit-impact.json`), executed both notebooks through `v1.80`, and expanded `dist_dataset/` to **`76` resources (`6.12 MB`)**. Frozen `v1.x` formula and all `9` baseline files remain untouched (`Winter 2027 T−6d`).

## [v1.79.0] — 2027-01-02 (Bangumi 496 Missingness Taxonomy, Reading Composition, newest-vs-helpful Cause, Chart 34, eastern_combo UI/Ext v2.28.0, +3 DuckDB, +2 MCP & Rehearsal)

### Scientific Audits & Chart `34` (`scripts/build_v179_audits.py`)
- **`496` Missing `Bangumi` Taxonomy (`bangumi_missingness_taxonomy.json`):** Classified every title lacking an active Bangumi score: **`103` (`20.8%`)** are structural/merged/filtered (`4` verified parent-merged IDs `11741`/`10863`/`37095`/`50360`, `20` likely merged split-cours/OVAs, `30` `<10` votes, `49` cached filtered), **`163`** standalone OVA/special gaps, **`161`** western-only archive tail (`obs=2`), and only **`69`** true unmatched series (`1.8%` of catalog).
- **Reading Edition Platform Composition (`reading_platform_composition.json`, `n=1,024`):** Unlike anime (`Bangumi +0.3835*`), Reading shows near-zero platform-flag distortion: `Bangumi` **`−0.0592`**, `Shikimori` **`−0.0016`**, `MangaDex` **`+0.0231`** (`adj R²: 0.3173 → 0.3193`).
- **Causal `sort=newest` vs `helpful` Gradient (`rev_adj_newest_vs_suggested.json`, `n=920`):** Direct cache comparison reveals a monotonic age gradient in `newest − helpful` (`0–2y: +0.429`, `3–5y: +0.287`, `6–10y: +0.121`, `11–15y: +0.012`, `16+y: −0.190`), while **`3–5y (2022–2024)`** hits the steepest negative `newest − MAL` gap (**`−0.472` stars**).
- **Chart `34` & SSR Lab Panel:** Generated `docs/release_v140/34_v179_bangumi_taxonomy_reading_comp_and_rev_cause.png` (visually verified) and mounted `V179SciencePanel.astro` on `/lab/#v179-audits`.

### Product, DuckDB, MCP & Extension `v2.28.0`
- **`eastern_combo` Transparency Badges (`src/utils/easternCombo.js`):** Added live `BGM+FM+ADB` / `WEST_ONLY` / **`Merged BGM`** pills linking to `/lab/#v2-rfc` on `/anime/[id]/` and inside `ModalCulturalTab.svelte` (`v2.0` RFC §2.2, zero formula mutation).
- **`+3` DuckDB-WASM Presets (`src/utils/duckDbPresets.js`):** Added `platform_composition`, `studio_olm_vs_tms`, and `v2_shadow_top_movers`.
- **`+2` Offline CLI/MCP Tools (`scripts/animetop_mcp.py`):** Added `shadow-diff <mal_id>` (`tool_compare_v1_vs_v2`) and `platforms <mal_id>` (`tool_explain_missing_platforms`).
- **Extension / Userscript `v2.28.0` (`0` `innerHTML`, `SCHEMA_VERSION=18`):** Added `eastern_combo` / `Merged BGM` pills and popup links to `/lab/#v2-rfc` and `/lab/#v179-audits`.

### CI, Winter 2027 Rehearsal & Refactoring
- **CI Guard & Rehearsal:** Added `python scripts/sync_ext_offline_tables.py --check` to `.github/workflows/ci.yml`, wired `build_v179_audits.py` into `.github/workflows/refresh-data.yml`, and added `tests/test_winter_2027_switch_rehearsal.py` covering all `v1.75–v1.79` scripts and all `6` frozen baseline SHA-256 digests.
- **Decomposition:** Extracted `src/utils/exportListCards.js` (`exportCard.js`: `674 → 475` lines), `src/animetop/core/enricher_output.py` (from `enricher.py`), and `src/utils/appCollectionLoader.js` (from `App.svelte`). Executed both notebooks through `v1.79` and mirrored `3` new `/api/v1/` reports (`75` resources, `6.12 MB`).

## [v1.78.0] — 2027-01-02 (Platform Composition Audit, OLM/TMS LOFO Robustness, v2.0 RFC Shadow Diff Explorer, Chart 33, Synced Ext Tables, MAL XML E2E & Mobile FCP Trim)

### Scientific Audits, `v2.0` RFC & Chart `33` (`scripts/build_v178_audits.py`)
- **Platform Composition Decomposition (`platform_composition_audit.json`, `n=3,838`):** Controlling for era, format, sequel status, and `log10(members)`, adding platform flags jumps `adj R²` from **`0.4067 → 0.5027`**. **`Bangumi`** presence shifts `CQI − MAL` by **`+0.3835*`** (`p < 0.0001`), while **`Filmarks`** (`+0.0132`) and **`AniDB`** (`−0.0074`) stay near zero. Crucially, the **`era_2020s − pre2000`** shift does **not** attenuate (**`−0.3826 → −0.3840`**, `Δ = −0.0014`), proving the historical taste flip is real while missing `Bangumi` (`n=496`) causes level bias (`WEST_ONLY` mean **`−0.0616`** vs `BGM` mean **`+0.4504`**).
- **Studio Premium LOFO & Winsorized Audit (`studio_olm_lofo_audit.json`):** **`OLM` (`n=69`)** is **not** a *Pokémon* outlier (`HC3 = +0.235*`, `winsorized 2.5–97.5% = +0.232*`, ex-*Pokémon* **`+0.211*`**, `still_sig=True`). **`TMS Entertainment` (`n=102`)** stays robustly negative (`HC3 = −0.136*`), **`Toei Animation` (`n=277`)** holds (`−0.040*`), while **`bones` (`n=71`, `HC3 = −0.050*`)** drops below significance without *Bungo Stray Dogs* (`−0.0397`, `still_sig=False`).
- **Full-Catalog `v2.0` Shadow Diff (`v2_shadow_catalog_diff.json`, `v1.x` frozen):** Computes exact rank/score churn for **`half_under_6`** (`ρ=0.99956`, `churn=1`, `3–5y Δρ=+0.0125`), **`ramp_4_7`** (`ρ=0.99853`, `churn=2`, `3–5y Δρ=+0.0185`), and exploratory **`half_plus_plat`** (`ρ=0.98776`, `churn=1`).
- **`docs/V2_SPEC_RFC.md` & Chart `33`:** Published the formal `Honest CQI v2.0` specification RFC (promotion gated on `Winter 2027 T+30`) and visually verified `docs/release_v140/33_v178_platform_composition_and_olm_lofo.png`.

### Product, Automation, Tests & Mobile Perf
- **Interactive `v1.x ↔ v2.0-shadow` Explorer (`/lab/#v2-rfc`):** Mounted pure SSR `V178SciencePanel.astro` with `V2ShadowDiffExplorer.svelte` (variant switcher, `ρ`, Top-100 churn, risers/fallers with direct `/anime/[id]/` links).
- **Synced Extension Offline Tables (`scripts/sync_ext_offline_tables.py`):** Wrapped `DEC_MEANS` and `REMAKE_INDEX` in `extension/content.js` with sync markers and added `--check` guards in both `tests/test_v178_invariants.py` and `tests/frontend/v178_features.test.mjs` so extension tables never drift from live JSON audits (`0` `innerHTML`).
- **Real MAL XML Upload E2E (`tests/test_browser_e2e.py`):** Added full Playwright `set_input_files` test on `/dna/#mal-shelf-audit` verifying `E−W Lean` rendering and `.png` download of the `1200×630` Shelf Audit card.
- **Mobile `/` Critical Payload Trim (`HomePage.astro`):** Stripped unused `description` / `description_en` prose (`17.2 KB` raw JSON) from the `ssrManifest` prop hydrated on `/` and `/ru/` (verified `0` Svelte consumers).
- **Final `Filmarks` Tail & Notebooks:** Launched bounded `--offset 50 --only-uncached` tail pass to exhaust the remaining `42/92` uncached targets; executed both Jupyter notebooks through `v1.78`; mirrored all `3` new audits in `/api/v1/` (`astro.config.mjs` `598` lines `< 640`), `build_open_dataset_bundle.py` (`72` resources, `6.10 MB`), `check_docs_consistency.py`, and `.github/workflows/refresh-data.yml`.

## [v1.77.0] — 2027-01-02 (v2.0 Shadow rev_adj Gates, Studio/Length Controls, Adaptation Gap, obs_gain Experiment, Chart 32, /dna/ Shelf Audit & Ext v2.27.0)

### Scientific Audits & Chart `32` (`scripts/build_v177_audits.py`)
- **`v2.0` Shadow `rev_adj` Age Gates (`rev_adj_v2_shadow_age_gate.json`, `v1.x` frozen):** Evaluated 6 age-gated alternatives against held-out East consensus (`z_east`, `1,000×` paired bootstrap, 5-fold CV). **`half_under_6`** (`0.5×` weight below age 6) lifts **`3–5y (2022–2024)`** by **`+0.0125`** and **`2020s`** by **`+0.0049`** while staying near-neutral overall (**`−0.0002`**) with **Top-100 churn = `1`**. **`smooth_ramp_4_to_7`** gains **`+0.0185`** in `3–5y` (`churn=2`). Frozen `v1.x` remains unchanged until `v2.0` RFC.
- **Controlled Studio Premium & Season Length (`studio_length_controlled.json`, `n=3,838`, `adj R²=0.4692`):** After controlling for era, format, sequel status, `log10(members)`, `obs_count`, and season length with `500×` franchise-cluster bootstrap, only **`4/16`** major studios (`n>=25`) keep significant `CQI−MAL` effects: **`OLM` (`+0.2229*`)**, **`Toei Animation` (`−0.0440*`)**, **`bones` (`−0.0512*`)**, and **`TMS Entertainment` (`−0.1369*`)**. Relative to `1-cour (2–13 ep)`, `single` films/specials show **`+0.1107*`** while `14–26`, `27–52`, and `53+` run **`−0.1042*`**, **`−0.0778*`**, and **`−0.1209*`**.
- **Controlled Adaptation Gap (`adaptation_gap_controlled.json`, `n=330`):** Decomposed `Anime CQI − Source CQI` (`adj R²=0.3005`): raw gap **`−0.2103`** deepens to **`−0.3644`** after equalizing observed platform counts between anime and reading entries.
- **Quasi-Experimental `obs_gain` Audit (`obs_gain_natural_experiment.json`, `v1.64.0 → current`):** Across **`467`** titles that genuinely gained observed platforms, **`2→3+`** shifted **`+0.418`** (`n=108`), **`3→4+`** shifted **`−0.025`** (`n=122`), **`4→5`** shifted **`−0.035`** (`n=237`), and unchanged controls shifted **`+0.004`** (`n=3,354`). **`Top-100 overlap: 97.0%`**, empirically confirming `MNAR` stability bounds.
- **2026 1-Year Cohort Audit (`winter_2026_1yr_decay.json`, read-only):** Logged **`148`** `2026` titles (`mean Δ(CQI−MAL) = −0.1913`, `mean E−W = −0.2275`) without touching frozen `retro_2026_final_snapshot.json`.
- **Chart `32` & SSR Lab Panel:** Generated `docs/release_v140/32_v177_shadow_studio_adapt_and_obs_exp.png` (visually verified, zero legend overlaps) and mounted `V177SciencePanel.astro` on `/lab/#v177-audits`.

### Product, UX, Notebooks & Extension `v2.27.0`
- **Direct `/dna/#mal-shelf-audit` + Shareable PNG (`MalShelfAuditCard.svelte`, `src/utils/shelfAuditCard.js`):** Users can now upload MAL XML / Shikimori JSON directly on `/dna/` and download a `1200×630` browser-local Shelf Audit PNG (E−W lean, `You − CQI`, top `rev_adj` impacts, genre-matched unwatched gems).
- **Interactive Science Widgets:** Added `RevAdjAgeCurveChart.svelte` on `/story/` & `/ru/story/` and `RemakeSequelExplorer.svelte` (filters + sort + direct `/versus/` links for all `16` remake pairs) inside `/lab/#v176-audits`.
- **Extension / Userscript `v2.27.0` (`0` `innerHTML`, `SCHEMA_VERSION` stays `18`):** Added offline **era-equivalent MAL** badges (using exact `decade_inflation_report.json` means) and **paired Remake vs Original `ΔCQI / ΔMAL`** pills linking directly to `/versus/`, plus popup links to `#v176-audits`, `#v177-audits`, and `/dna/#mal-shelf-audit`.
- **Notebooks Caught Up (`v1.74 → v1.77`):** Added executed `v1.75–v1.77` verification cells to both `notebooks/animetop_honest_cqi_eda.ipynb` and `notebooks/reproduce_honest_cqi.ipynb` (`nbconvert --execute --inplace`).

### Engineering, Winter 2027 Readiness & API v1
- **Data Gap Audit & Filmarks Hygiene:** Cataloged all `38` single-platform Reading Edition entries (`22` manhwa, `9` web_novel, `6` manhua, `1` light_novel) and ran a bounded `Filmarks` `--all-missing --only-uncached` pass while manually guarding against known live-action movie collisions (such as `12893`).
- **E2E Reliability & Expanded A11y:** Added `daemon_threads = True` and `request_queue_size = 64` to `_ReusableServer` in `tests/test_browser_e2e.py` to eliminate Windows `ERR_CONNECTION_REFUSED` flakes; extended `scripts/audit_a11y.py` to cover `/story/`, `/ru/story/`, `/anime/820/`, and `/ru/anime/820/`; fixed `text-slate-500` contrast hints in `StoryPage.astro`.
- **Refactoring & Automation:** Extracted `src/utils/malXmlExport.js` and `src/utils/shelfAuditCard.js` from `exportCard.js`, and `src/utils/clientActionHelpers.js` for `App.svelte` and `GlobalCatalogView.svelte`. Added `docs/WINTER_2027_RUNBOOK.md`, wired `build_controlled_audits.py`, `build_v176_audits.py`, and `build_v177_audits.py` into `.github/workflows/refresh-data.yml`, and mirrored all `5` new JSON reports in `/api/v1/` (`astro.config.mjs` `589` lines `< 640`), `build_open_dataset_bundle.py`, and `check_docs_consistency.py`.

## [v1.76.0] — 2027-01-02 (CI & Digest Fixes, Svelte no-undef Guard, Controlled Sequel/Remake/rev_adj-Age Audits, Chart 31 & Browser MAL Audit)

### Reliability, CI & Data Ceiling Fixes
- **Fixed `AnimeTop CI` Linux Fallback (`scripts/animetop_mcp.py`):** Updated `audit_mal_xml` to read nested `row["cultural"]["z_east"]` / `row["cultural"]["z_west"]` when falling back from Parquet to `catalog_index.json`.
- **Fixed `cron_health_digest.json` (`scripts/build_monday_cron_digest.py`):** Resolved the stale key mismatch (`multi_platform_count` → `multi_platform_titles`), restoring `reading_multi_platform: 0 → 986` and syncing version metadata.
- **Diagnosed `20` Cached-Review `0M` ABSA Titles (`absa_ceiling_report.json`):** Confirmed all `20` titles (including *Ragna Crimson*, *To Every You I’ve Loved Before*, *JoJo: Phantom Blood*, and *Witch from Mercury - PROLOGUE*) are already evaluated in `data/absa_llm_cache.json` by Qwen, which honestly returned `null` craft axes on sparse or lost-media reviews.
- **Added Zero-Dependency Svelte `no-undef` Guard (`scripts/check_svelte_undefs.mjs`):** Wired into `pnpm run check` using `svelte/compiler` AST traversal (skipping TypeScript type nodes) to catch missing imports and undefined callback arguments across all `83` components before browser QA.

### Scientific Audits & Chart `31` (`scripts/build_v176_audits.py`)
- **Controlled Within-Franchise Sequel Decay (`franchise_sequel_controlled.json`, `n=563`, `216` franchises):** After controlling for `obs_count`, year gap, studio changes, episode length, and `rev_adj` with franchise-cluster bootstrap (`1,000×`), `MAL` still rises (`+0.0799`) while `Honest CQI` drops (**`−0.1988 [−0.2488, −0.1396]*`**; ex-funnel **`−0.124`**, no-rev **`−0.176`**).
- **Paired Remake vs Original Audit (`remake_comparison_audit.json`, `16` verified pairs):** Across iconic pairs (*Fullmetal Alchemist*, *Hunter x Hunter*, *Fruits Basket*, *Spice and Wolf*, *Rurouni Kenshin*, *Ranma ½*, *LoGH*, *Trigun*, *Dororo*, *Kanon*, *Hellsing*, *Evangelion*, *Kino's Journey*, *Dragon Quest: Dai*, *Devilman*, *Berserk*), `MAL` favors remakes (`+0.0906`, `56.2%` wins) whereas `Honest CQI` stays neutral (**`−0.0359 [−0.3449, +0.2840]`**, `50.0%` wins; mean `E−W` shift **`−0.2087`**).
- **`rev_adj` Age Curve (`rev_adj_age_curve.json`):** Pinpointed the exact `sort=newest` drift window: **`3–5y (2022–2024)`** significantly hurts East consensus (**`Δρ = −0.0176 [−0.0328, −0.0036]*`**, `n=280`), crossing positive at **`6–10y (2017–2021)`** (`+0.0018`, `n=472`).
- **Reading `web_novel` Ceiling (`reading_web_novel_ceiling.json`):** Confirmed `84` web novels (`75` Bangumi, `0` AniList, `71` ABSA) and `0` locally cached reviews across all `147` `Reading no_absa` entries.
- **Chart `31` & Pure SSR Lab Panel:** Published `docs/release_v140/31_v176_sequel_remake_and_rev_age.png` (visually verified) and mounted `V176SciencePanel.astro` on `/lab/#v176-audits`.

### Product, Winter 2027 Readiness & Refactoring
- **Browser-Local MAL XML Shelf Audit (`src/utils/malShelfAudit.js`, `WatchlistDrawer.svelte`):** Displays East−West taste lean, `You − CQI`, top `rev_adj` impacts on watched titles, and genre-matched unwatched gems with zero server upload.
- **Unified `rev_adj: ON/OFF` & Era Context:** Added `rev_adj` toggles to `CompareModal.svelte` and `VersusArena.svelte` (`/versus/`), plus a contextual decade-equivalent MAL badge (`src/utils/eraEquivalent.js`) on `/anime/[id]/` linking to `/story/#era-translator-title`.
- **Winter 2027 Pre-Flight (`2027-01-08` auto-switch):** Ran isolated dry-run verification confirming all `5` frozen SHA-256 baselines stay untouched and surfaced `v3_shadow` alongside `t0` (`12/12` overlap) on `/winter-2027/`.
- **Refactoring & API v1:** Extracted `src/utils/duckDbPresets.js` (`DuckDbSandbox.svelte`: `639 → ~390` lines) and `scripts/candidate_pool_queries.py` (`fetch_and_build_candidate_pools.py`: `703 → ~590` lines). Mirrored all `4` new reports in `astro.config.mjs` (`/api/v1/` & OpenAPI), `build_open_dataset_bundle.py` (`64` resources), and `check_docs_consistency.py`. Expanded `tests/test_browser_e2e.py` to cover `/story/`, `/ru/story/`, `/?rev=0`, `/lab/#v176-audits`, `/winter-2027/` `v3_shadow`, and `/versus/` `rev_adj`.

## [v1.75.0] — 2027-01-02 (Wikidata Bangumi +73, Controlled Audits, /story/ Essay, MCP Audit, Chart 30 & Ext v2.26.0)

### Cross-ID Coverage & Ceiling Audits
- **Wikidata Cross-ID Bangumi Backfill (`scripts/backfill_bangumi_wikidata.py`, `+73` verified IDs → `3,583` unique, `0` collisions):** Mapped `P4086 → P5732` and verified every hit against `api.bgm.tv/v0/subjects/{id}` (`type=2`, `|Δyear| <= 1`, uniqueness, `votes >= 5`), lifting active catalog coverage to `3,342` (`+27` newly gained active Bangumi scores, `42` updated titles, `mean ΔCQI = +0.2235`). Notable jumps: *GoShogun: The Time Étranger* (`+1.036`), *Doraemon: A Grandmother's Recollections* (`+0.822`), *Doraemon: The Day When I Was Born* (`+0.699`), *Zoids* (`+0.592`), *Mobile Suit Gundam ZZ* (`+0.574`), and *Crayon Shin-chan: The Adult Empire Strikes Back* (`+0.501`). Catalog stands at **`3,838` unique titles** (`removed: ['49733', '62856']`, `added: ['50672']`), `obs={2: 346, 3: 977, 4: 1,266, 5: 1,249}`, and `conf={high: 2,161, medium: 1,506, low: 171}` (`absa_0m: 165`, `no_wl: 144`).
- **Platform Pilot & AOD `2026-27` Audit (`platform_pilot_report.json`, `absa_ceiling_report.json`):** Downloaded `manami-project/anime-offline-database` release `2026-27` (`59.44 MB`, `41,537` entries) and confirmed **zero** `bgm.tv`/`bangumi.tv` URLs across all `399` remaining missing-Bangumi entries. Kept `NO_NEW_RATING_PLATFORM_ADDED_USE_CROSS_ID` (Annict `401`, Anikore TLS timeout, Douban anti-bot, redundant Western trackers rejected). Classified the `165` `0M` ABSA titles (`20` with cached review keys, only `5` with `>=50K` members) and `Reading web_novel` (`84` total, `75` Bangumi, `0` AniList).

### Controlled Scientific Audits & Chart `30`
- **Modularized `scripts/audits/` package (`build_controlled_audits.py`: `745 → <60` lines):**
  - `east_west_absa_controlled.json` (`n=1,342`, `adj R²: 0.131 → 0.574`): With era, format, sequel, `obs_count`, `log10(members)`, and genre controls, **Characters** loses significance (`p_perm=0.0849`, franchise-cluster CI crosses `0`); **Animation** remains borderline (`p_perm=0.0350`, standalone `-0.146*`).
  - `reading_status_controlled.json` (`n=1,002`): Controlling for category and age compresses `RELEASING − FINISHED` from `-0.2245*` to **`-0.0589*`** (`adj R²=0.823`), while the `2020s` vs pre-2000 East–West shift intensifies from `-0.8936*` to **`-1.4356*`** (manga-only `-1.4107*`).
  - `mnar_sensitivity_bounds.json`: Stabilized IPW shifts mean CQI mildly (`Bangumi 7.772→7.736`, `Filmarks 7.829→7.724`, `AniDB 7.943→7.688`); extreme `±0.50 SD` MNAR perturbations keep `ρ = 0.9931–0.9944` and **`92–96%` Top-100 overlap**.
  - `rev_adj_oot_validation.json` & `rev_adj_2020s_ablation.json`: Six-variant East-blind ablation confirms a genuine era trade-off (`OFF` / `OFF 2020s` improve `2020s` agreement by **`+0.0087* [0.0009, 0.0173]`** with `3` Top-100 churn for `OFF 2020s`, yet lose `-0.0012*` overall; era-centering is worse on both). Frozen v1.x CQI stays unchanged while users gain toggles everywhere.
- **Shadow v3 Adaptation Model & Full Report Refresh:** Added `adaptation_2027_predictions_v3_shadow.json` (leaving frozen `*_t0.json` untouched; 5-fold CV `v3_genre_eb_only RMSE=0.3895, ρ=0.5298`). Re-ran all `12` core scientific reports on the updated `3,838` catalog (`lopo_ablation`, `era_calibration_stability`, `decade_inflation`, `east_west_decade_shift`, `east_west_absa_drivers`, `length_format`, `genre_adaptation_matrix`, `reading_status_and_decade_shift`, `missing_platform_bias`, `rev_sensitivity_and_classic_gaps`, `studio_source_selection_bias`, `bootstrap_ci`).
- **Chart `30`:** Published `docs/release_v140/30_v175_controlled_audits_and_mnar.png` via `scripts/build_v175_chart30.py` (visually audited for clean label clearance).

### Interactive Tools, Performance, Hygiene & Extension `v2.26.0`
- **60-Year Visual Essay & Era Score Translator:** Added `/story/` and `/ru/story/` (`StoryPage.astro`, CSS scroll-driven `animation-timeline: view()` with `prefers-reduced-motion`) and interactive **`EraScoreTranslator.svelte`** (native range slider + `<output>`, `@supports` progress fallback, real decade means). Mounted `ControlledAuditsPanel.astro` on `/lab/#controlled-audits`.
- **`rev_adj: ON/OFF` Toggle Everywhere:** Exposed live `rev_adj` toggling on the main **`/`** dashboard (`SmartToolbar.svelte`, `leaderboardFilter.js`, `urlState.js` `?rev=0`, `App.svelte`), `/catalog/` (`globalCatalogFilter.js`), and CLI/MCP (`--no-rev-adj`). Also fixed the missing `saveCustomWeights` import in `App.svelte` that aborted `onMount` URL-state sync (caught by live browser QA).
- **Offline CLI & MCP Server (`scripts/animetop_mcp.py`):** Added `audit <mal_export.xml>` subcommand and `tool_audit_mal_xml` MCP tool for local MAL XML shelf audits (E−W lean, `rev_adj` impacts, unwatched niche gems, Reading source picks). Added two DuckDB-WASM presets (`mnar_bounds`, `rev_adj_2020s_drag`) in `DuckDbSandbox.svelte`.
- **Performance & Refactoring:** Slimmed `dist/` (`539.63 → 489.5 MB`, `-50.1 MB` via `public/no-poster.svg`, lazy share fetch, `.ad-*` classes, and `scripts/optimize_dist_assets.mjs` stripping `18` unused keys from `collections_lite`: `26.25 → 24.27 MB`), added `build_all_collections.py --incremental` (`597.8s → 4.04s` warm cache), and extracted `AppLazyViews.svelte` and `catalogHelpers.js`.
- **CHANGELOG Backfill & CI Guards:** Hand-rewrote all `47` backfilled release sections (`v1.28.0..v1.74.0`) matching `v1.27.0` editorial quality (`0` boilerplate). Hardened `scripts/check_docs_consistency.py` to ban boilerplate tokens and require `/api/v1/` mirrors for all `9` new `v1.75.0` reports (`astro.config.mjs` & `build_open_dataset_bundle.py`).
- **Extension / Userscript `v2.26.0`:** Added `⚠ 2020s drift · Story ↗` pill on `2020+` titles with `rev_adj < -0.05` and popup links to `/story/` & `/lab/#controlled-audits` (`0` `innerHTML`).

## [v1.74.0] — 2027-01-02 (Bangumi +47 Classics, Reading Simpson Audit, Chart 29 & Ext v2.25.0)

### Coverage & Data Quality
- **Bangumi Classic Rescue (`+47` verified IDs → `3,510` unique, `0` collisions):** Added *Macross Frontier: Wings of Farewell*, *Astro Boy (2003)*, *Black Magic M-66*, *Hikaru no Go: Hokuto Cup*, *Rakugo Shinjuu Yotarou*, *Slam Dunk Movie 1/2*, *Tenchi Muyo! Ryo-Ohki S2/S3*, *LoGH Gaiden: Golden Wings*, *Emma S2*, *Dog of Flanders*, *Case Closed: Conan vs. Kid vs. Yaiba*, *Fights Break Sphere 3Y*, *A Will Eternal S2*, *All Saints Street 2/3/4*, *Lupin the 3rd Ep 0*, *Digimon Frontier Movie*, *Slayers Great*, and *Urusei Yatsura Movie 3*.
- **Catalog Confidence Shifts (`v174_audit_impact_report.json`):** `obs=2` dropped **`394 → 363`**, `4/5` rose **`1,242 → 1,259`**, `high` rose **`2,153 → 2,158`**, and `low` fell **`175 → 173`** (`561` titles updated, `mean ΔCQI = +0.0387`).

### Scientific Audits & Charts
- **Reading Edition EW Reversal & Simpson's Paradox (`reading_status_and_decade_shift.json`, `n=1,024`, `ew=897`):** Confirmed the same East–West flip in Reading (**`2020s − 1990s = −0.7454 [−0.9514, −0.5338]*`**) and found that the pooled ongoing penalty (**`RELEASING − FINISHED CQI = −0.2243*`**) disappears within pure manga (**`+0.0330`**, non-significant).
- **Chart `29`:** Published `docs/release_v140/29_v174_reading_status_and_ew.png` alongside generator `scripts/build_v174_chart29.py`.

### Frontend, Tooling & Extension `v2.25.0`
- Mounted pure SSR `EastWestAbsaDriversPanel.astro` on `/lab/#east-west-absa-drivers` and added two DuckDB-WASM SQL presets (`ew_absa_era_compare`, `reading_status_bias`).
- Extracted pure initialization helpers into `src/utils/appBootHelpers.js` from `App.svelte`.
- Shipped **Extension / Userscript `v2.25.0`** (`0` `innerHTML`), re-ran both notebooks (`14` and `20` cells), verified Winter 2027 pre-season readiness (`T−6`, `adaptation aired=1/12, hash_ok=True`), and expanded the open dataset bundle to **`51` resources (`6.01 MB`)**.

## [v1.73.0] — 2027-01-02 (East–West ABSA Drivers, Bangumi +43, Filmarks +4 & Chart 28)

### Scientific Audits & Charts
- **East–West ABSA Driver Analysis (`east_west_absa_drivers.json`, `n=1,331`, 2,000× bootstrap):** Standardized Ridge (`λ=1.0`) showed the largest pre-2000 → 2020s slope shift on **Characters** (`−0.3564 → −0.0386`, `diff = +0.3178 [+0.0291, +0.6070]*`), while **Animation** tilted toward a West premium (`−0.0103 → −0.1730`) and **Plot** rose (`+0.0320 → +0.1451`). Published chart `docs/release_v140/28_v173_east_west_absa_drivers.png`.

### Coverage & Blind 2M ABSA
- **Bangumi (`+43` verified, `+42` active → `3,463` unique IDs):** Recovered *Kanon (2006)*, *Time of Eve*, *Kara no Kyoukai Ch. 5*, *Madoka Movie 2*, *YuruYuri S3*, *Ranma ½ S2*, *Gintama. Slip Arc*, *xxxHOLiC Movie*, *Cyber City Oedo 808*, *Link Click S3P1*, and classics.
- **Filmarks (`+4` → `2,488` valid):** Added exact matches and reverted live-action false positive `12893` (2013 film). Confirmed `MangaDex RU` ceiling (`0/160` new hits).
- **Direct MAL `sort=newest` Reviews & ABSA (`3,825` ensemble keys, `MAE = 0.724`):** Fetched **`+119`** reviews across `9/12` titles (`3,130` keys, confirming auto-`.gz` cleanup). Catalog reached **`3,839` titles**, `2M: 3,670 → 3,673` (`0M: 168 → 166`), `5/5: 1,247`, `high: 2,140 → 2,153`, `low: 177 → 175`, `obs=2: 417 → 394` (`296` updated).

### Frontend, Refactoring & Dataset
- Mounted pure SSR `EastWestDecadeShiftPanel.astro` on `/lab/#east-west-decade-shift`, added two DuckDB presets (`ew_flip_by_decade`, `genre_adaptation_delta`), and added `requestfailed` logging to mobile Playwright E2E.
- Split `scripts/generate_release_charts.py` into `scripts/release_charts_part2.py` (`1,098 → 555` lines), refreshed both notebooks, added `tests/test_v173_invariants.py`, and grew the bundle to **`49` resources (`6.01 MB`)**.

## [v1.72.0] — 2027-01-01 (60-Year East–West Flip, Bangumi +12 Wave & Chart 27)

### Scientific Audits & Charts
- **60-Year East–West Taste Reversal (`east_west_decade_shift.json`, `n=3,421`, 2,000× bootstrap):** Tracked the monotonic collapse from **`1960s +0.8940`** to **`2020s −0.1156`**: **`2020s − 1990s` = `−0.9141 [−0.9634, −0.8654]`** overall, **`−0.8235`** for standalone titles, and **`−0.5765`** on the `obs=5` slice. Published chart `docs/release_v140/27_v172_east_west_decade_flip.png`.

### Coverage, Guards & UI
- Added **`+12`** verified Bangumi IDs (`+11` active, `3,420` unique, `0` collisions) and closed **`+2`** `1M → 2M` blind ABSA titles (`3,821` ensemble keys, `MAE = 0.725`, catalog `2M: 3,668 → 3,670`, `0M: 170 → 168`, `high: 2,135 → 2,140`, `obs=2: 423 → 417`, `13` updated).
- Mounted pure SSR `GenreAdaptationMatrixPanel.astro` (`0 KB` JS) on `/lab/#genre-adaptation-matrix`.
- Added permanent `test_filmarks_year_mismatch_guard()` in `tests/test_cache_schemas.py` and automatic `.json.gz` cleanup (`compress_gz=True`) in `scripts/fetch_mal_reviews_direct.py`.
- Published `public/data/v172_audit_impact_report.json`, updated both notebooks, and expanded the dataset bundle to **`47` resources (`6.00 MB`)**.

## [v1.71.0] — 2027-01-01 (Bangumi 9 Collision Repairs, 27 Blockbusters & Genre Adaptation Matrix)

### Bangumi Integrity & Backfill (`3,408` unique IDs)
- Audited `34` suspicious bindings (`match_conf < 80` or `|Δyear| ≥ 2`) and repaired **`9` season/OVA/film collisions** (*Cencoroll 2*, *DanMachi S2*, *Sailor Moon Crystal S3*, *Papa no Iukoto OVA*, *Squid Girl OVA/S2*, *RADIANT S2*, *Senyuu. 2*, *MHA: Heroes Rising*), removing wrong IDs `43683`, `10020`, and `2303` (`−1.181` max shift).
- Recovered **`27` missing blockbusters**: *Re:ZERO S2P2*, *Tensura S2P2*, *Steins;Gate Movie*, *Madoka Rebellion*, *JoJo Stone Ocean P2*, *Attack on Titan*, *Golden Kamuy S2–S4*, *Silver Spoon S1–S2*, *Kara no Kyoukai Ch. 1–4/7* (up to `+0.796`), *Love Live! S1–S2*, *OPM/Oregairu/KONOSUBA OVAs*, and *Fairy Tail Final*.
- Added permanent `test_bangumi_year_mismatch_guard()` in `tests/test_cache_schemas.py`.

### Blind ABSA, Genre Matrix & Tooling
- Swept `63` unchecked `0M` titles (`+38` MAL reviews, `3,118` keys), lifting the blind ABSA ensemble to **`3,819`** (`MAE = 0.724`, catalog `2M: 3,659 → 3,668`, `0M: 179 → 170`, `no_wl: 157 → 145`). Confidence shifted to `high: 2,124 → 2,135`, `low: 186 → 177`, `5/5: 1,243 → 1,246`, `obs=2: 436 → 423` (`1,238` updated).
- Published `public/data/genre_adaptation_matrix.json` (**`Music +0.0090`** vs **`Horror −0.4571`**), chart `docs/release_v140/26_v171_genre_adaptation_matrix.png`, pure SSR `StudioSourceSelectionPanel.astro` on `/lab/#studio-source-selection`, and two DuckDB presets (`pre2000_classic_gaps`, `studio_adaptation_pairs`).
- Minified `5` reports and `2` writers, re-ran both notebooks, and expanded the bundle to **`45` resources (`5.99 MB`)**.

## [v1.70.0] — 2027-01-01 (Pre-2000 Bangumi Rescues, Pom Poko Filmarks, Source-Selection Audit & Ext v2.24.0)

### Coverage & Blind ABSA Recovery
- Closed `1M`-cached ABSA gaps with `scripts/recover_absa_1m_pairs.py` (`gem_ok=3, qwen_ok=1`), lifting ensemble **`3,804 → 3,807`** (`MAE = 0.724`, catalog `2M: 3,656 → 3,659`, `0M: 182 → 179`).
- Manually fixed **`2` Bangumi collisions** (`4664` → `45` *Rurouni Kenshin* `bgm=2712`, `1095` → `9979` / `324` → `8484` *Patlabor*) and rescued **`+17` active classics** (*Gunbuster*, *Diebuster* `+0.806`, *The Ideon: Be Invoked*, *Sailor Moon R Movie*, *YAWARA!*, and `8` *Initial D* stages → **`3,379` unique IDs**, `0` collisions).
- Recovered *Pom Poko* (`94,254` marks) from `1960–1999 obs=4` Filmarks (`2,484` valid). Overall: **`5/5: 1,240 → 1,243`**, **`high: 2,118 → 2,124`**, **`obs=2: 443 → 436`**.

### Audits, Refactoring & Extension `v2.24.0`
- Published `public/data/studio_source_selection_bias.json` (`dedup_n=293`, `OLS slope = −0.0046`, `ρ(src,anime) = 0.5330`, top studio `Bones +0.230`) and chart `docs/release_v140/25_v170_studio_source_selection.png`.
- Mounted SSR `RevAdjSensitivityPanel.astro` on `/lab/#rev-adj-sensitivity`, extracted `scripts/release_charts_common.py`, shipped **Extension / Userscript `v2.24.0`** (`0` `innerHTML`), normalized notebook cell IDs, minified `7` report writers, verified Winter 2027 dry-run (`rated=2/40`), and expanded the bundle to **`43` resources (`5.99 MB`)**.

## [v1.69.0] — 2027-01-01 (rev_adj Sensitivity Audit, Chart 24, Classic ABSA & Cache Minification)

### Coverage Ceilings & Classic ABSA
- Checked `86/86` `2000–2019 obs=4` Filmarks targets (`0` new matches — platform ceiling confirmed). Switched `dedup_filmarks_cache.py` to minified output (`594.6 → 427.3 KB`, `0` dupes) and minified `collections_manifest.json`.
- Checked `60` Bangumi JP targets (`+1` cached `6209 Macross 7 Plus`, `v=5` below threshold, `3,363` unique IDs). Aborted AniDB cleanly after canary returned `200` and request `1/45` hit `500: banned`.
- Fetched **`+12`** classic MAL `sort=newest` reviews (`8/40`, `1,026` keys) and raised blind ABSA to **`3,804`** (`MAE = 0.724`, catalog `2M: 3,652 → 3,656`, `0M: 186 → 182`, `no_wl: 160 → 157`, `low: 188 → 186`, translated `1886` `why_loved_en`).

### Audits, Lab UI & Dataset
- Published `public/data/rev_sensitivity_and_classic_gaps.json` (`rev_adj` ON vs OFF `ρ = 0.9965`, Top-100 churn `17/100`, `900` pre-2000 gaps) and chart `docs/release_v140/24_v169_rev_sensitivity_and_classic_gaps.png`.
- Mounted pure SSR `MissingPlatformBiasPanel.astro` (`0 KB` JS) on `/lab/#missing-platform-bias`, added two DuckDB presets (`missing_platform_ci`, `divisive_2020_2026`), updated both notebooks, and grew the bundle to **`41` resources (`6.02 MB`)**.

## [v1.68.0] — 2027-01-01 (Filmarks 2020–2026 Tail, ABSA 3,800, Retro Diff UI & Missing-Platform Bias)

### Coverage & Blind ABSA Milestone
- Finished the `118`-title `2020–2026` Filmarks tail sweep (**`+6`** exact JP matches incl. *Milky☆Subway* `14,869`, *Doraemon* `17,082`, *The Last Blossom* `7,078`; reverted false positive `59807` and tightened `n_jp_base` matching → **`2,483` valid**).
- Fetched **`+161`** direct MAL `sort=newest` reviews (`19/35` titles, `986` keys), crossing **`3,800`** blind ABSA ensembles (`MAE = 0.724`, catalog `2M: 3,646 → 3,652`, `0M: 192 → 186`, `no_wl: 168 → 160`, `high: 2,118`, `low: 188`, `5/5: 1,240`).
- Confirmed Reading Edition MangaDex and Bangumi ceilings (`897/1,024` scores, `914` unique `bgm_id`), `candidates_2026_year` (`431`), and refreshed all three `2027` radars on `2027-01-01`.

### Audits, Refactoring & Bundle
- Published `public/data/missing_platform_bias_report.json` (`CI obs2/obs5 = 1.382×`), `public/data/v168_audit_impact_report.json`, and chart `docs/release_v140/23_v168_missing_platform_bias.png`.
- Added read-only `Retro2026PostAuditDiff.astro` (`0 KB` JS) on `/retro-2026/`, extracted static `/api/v1/` generation into `scripts/emit_api_v1.mjs` (`astro.config.mjs`: `901 → 589` lines), minified `4` `public/data/*.json` files, updated both notebooks, and expanded the bundle to **`39` resources (`6.00 MB`)**.

## [v1.67.0] — 2027-01-01 (Blind 2M ABSA +44, Filmarks +10, Retro 2026 Diff & Ext v2.23.0)

### Coverage & Integrity Guards
- Fetched **`+236`** direct MAL `sort=newest` reviews (`20/42` titles) and ran `scripts/recover_absa_0m_v167.py`: catalog `2M: 3,604 → 3,646`, `0M: 234 → 192`, `no_wl: 181 → 168`, ensemble **`3,796`** (`MAE = 0.725`, `100%` `pros_cons_en`).
- Added **`+10`** exact `2020–2026` Filmarks matches (`2,467 → 2,477`, incl. *A Whisker Away*, *JoJo Stone Ocean Cour 2*, *PSYCHO-PASS: Providence*, *Blue Box S2*, *Takopii no Genzai*, *Black Clover S2*). AniDB remained in cool-down.
- Added permanent anime Bangumi uniqueness and Filmarks `/vod`/zero-vote guards to `tests/test_cache_schemas.py`, guarded `scripts/freeze_retro_2026_final.py` with `--force`, and wired dedup/Filmarks/diff steps into `.github/workflows/refresh-data.yml`.

### Audits, Extension `v2.23.0` & Hygiene
- Published read-only `public/data/year_2026_post_audit_diff.json` (`#1` unchanged, `5/10` shifted, *Black Clover S2* `#4 → #18`, *Takopii no Genzai* entered at `#8`), `v167_audit_impact_report.json` (`high: 2,098 → 2,112`), and chart `docs/release_v140/22_v167_absa_and_year2026_diff.png`.
- Minified `8` `data/*.json` files (`−129.3 KB`), shipped **Extension / Userscript `v2.23.0`** (`0` `innerHTML`), and expanded the bundle to **`37` resources (`6.16 MB`)**.

## [v1.66.0] — 2026-12-31 (AniDB obs=4 +92, 5/5=1,240, 100% pros_cons_en & −925 KB Minification)

### Coverage & Localization
- Added `--prefer-obs4` to `scripts/fetch_anidb_cache.py`, recovering **`+92`** blockbuster AniDB ratings (*Tokyo Ghoul*, *Akame ga Kill!*, *No Game, No Life*, *Seven Deadly Sins*, *Fate/stay night UBW*, *Haruhi*, *Spice and Wolf*, *Ergo Proxy*, *Monogatari*, *Claymore*, *Shiki*, *FMP!*, *Texhnolyze*) before cleanly stopping on HTTP `500: banned` (`1,740` valid).
- Added *Dr. STONE: STONE WARS* on Filmarks (`21,064` marks, `2,467` valid) and lifted **`5/5: 1,146 → 1,240 (+94)`**, **`high: 2,096 → 2,098`**.
- Translated **`52/52`** remaining missing `pros_cons_en` entries (`3,887` keys — **`100%`** coverage).

### Hygiene & Dataset
- Minified `8` large `data/*.json` files (**`−925.1 KB`**), verified Winter 2027 dry-run (`40` tracked, `1` rated), re-ran `notebooks/animetop_honest_cqi_eda.ipynb` (`7` cells, `81 KB`), published `v166_audit_impact_report.json`, and grew the bundle to **`35` resources (`6.14 MB`)**.

## [v1.65.0] — 2026-12-31 (obs=4 Sweep: +26 BGM, +80 Filmarks, +99 AniDB → 5/5=1,146)

### Coverage Surge (`high: 2,037 → 2,096`, `5/5: 1,002 → 1,146`)
- Closed **`26`** `obs=4` Bangumi gaps (`3,362` unique IDs, `0` dupes; rebound `bgm=203387` from OVA to *Natsume S6*).
- Added `scripts/backfill_filmarks_obs4.py` (`+80` verified blockbusters: *The Boy and the Heron*, *Conan*, *Mirai*, *AoT S2*, *MHA S2/S3/S6/S7*, *Orb*, *SPY×FAMILY Cour 2*, *Promare*, *Mob Psycho 100 III*; fixed `6310` `votes: 0 → 169` → `0` zero-vote, `2,466 / 3,963`).
- Added **`+99`** AniDB scores (`1,648 / 1,701`, compacted cache `−110.8 KB`).

### CI, Charts & Dataset
- Set `SKIP_OG: '1'` in `.github/workflows/e2e.yml` for faster E2E runs, published chart `docs/release_v140/21_v164_dedup_and_coverage.png` and `v165_audit_impact_report.json`, re-ran `notebooks/reproduce_honest_cqi.ipynb`, and grew the bundle to **`34` resources (`6.13 MB`)**.

## [v1.64.0] — 2026-12-31 (Bangumi Dedup −182, Filmarks /vod Fix +114, AniDB +98 → 5/5=1,002)

### Deduplication & Recovery (`5/5: 895 → 1,002`, `high: 2,010 → 2,037`)
- Created `scripts/audit_dedup_anime_bangumi.py`: resolved `170` shared groups, removed **`182` duplicate `bangumi_id` bindings** (`0` remaining), and recovered **`+48`** unique matches (incl. *Vivy*, *Demon Slayer Mugen Train Movie*, *Spice and Wolf II*, *Higurashi Kai*, *Gundam 00*, *Saekano S2*, *MUSHI-SHI Next Passage 2*, *Dr. STONE Cour 2/3*, *Takagi-san S2*, *Honey and Clover II*, *Space Dandy 2* → `3,336` unique IDs).
- Fixed the `/vod` URL vote-scraping bug across **`40/40`** Filmarks entries in `scripts/fetch_filmarks_cache.py` and recovered **`+114`** movies (`2,386 / 3,961`, `0` `/vod`).
- Added **`+98`** AniDB scores (`1,549 / 1,601`) and assigned `2645` to *Shin-Ei Animation* (`0` `Unknown` studios).

### Winter 2027 & Dataset
- Verified Winter 2027 readiness (`1/12` adaptation pairs aired, `hash_ok=True`, `rmse=0.178`), aligned `spring_2027_radar.json` metadata (`fetched_at`, `source`), updated `docs/WINTER_2027_LAUNCH_RUNBOOK.md` and `docs/WINTER_2027_POSTMORTEM_TEMPLATE.md`, published `anime_bangumi_dedup_report.json` and `v164_audit_impact_report.json`, and expanded the bundle to **`33` resources (`6.13 MB`)**.

## [v1.63.0] — 2026-12-31 (Mega-Hit Bangumi JP/CN +18, Filmarks +38 Movies & Impact Audit)

- Added `scripts/backfill_bangumi_top_missing.py` plus `6` manual probes, recovering **`+18`** Bangumi mega-hits (*JUJUTSU KAISEN S2*, *Baccano!*, *Solo Leveling S2*, *MHA S2–S4/S6/S7*, *Kuroko 2/3*, *ID: INVADED*, *Black Clover S2*, *Gantz*, *Hajime no Ippo*) → **`5/5: 864 → 895`**, **`obs=2: 392 → 382`**, **`high: 2,007 → 2,010`**.
- Recovered **`+38`** valid Filmarks movie scores (`2,272 / 3,961`) and enabled compact JSON output in `scripts/fetch_filmarks_cache.py`.
- Published `public/data/bangumi_jp_impact_report.json` (`55` updated titles, `16` newly active Bangumi scores, `mean ΔCQI = −0.0385`, mirrored at `/api/v1/bangumi-jp-impact.json`).
- Refreshed `spring_2027_radar.json` (`40` titles), synced `.github/workflows/refresh-data.yml` and `e2e.yml` with `check_api_v1_schema.py`, and updated `docs/DATASET_CARD.md`.

## [v1.62.0] — 2026-12-31 (JP/CN Bangumi +42, Shared Worker Pool, Decay Ablation & API Guard)

- Added `scripts/backfill_bangumi_jp_native.py` (**`+42`** matches, `low_conf=35`: *Slam Dunk* `8.6 / 9,534`, *The Idol Master* `8.3 / 9,023`, *Takagi-san S3* `8.0 / 8,723`, *A Whisker Away*, *BELLE*, *Spirit Circle*, *BAKI-DOU*) → **`low: 187 → 186`**, **`obs=2: 398 → 392`**, **`5/5: 862 → 864`**.
- Shared a single persistent `ProcessPoolExecutor` across the giant `all-time` and `era-*` pools (`727.6s → 556.4s` full rebuild).
- Added `no_mean_rev` ablation to the `2022–2023` decay OOT benchmark (`em_std=1.294`, `nomr_rho=0.5145`), added `scripts/check_api_v1_schema.py` to `.github/workflows/ci.yml`, enabled stale ZIP cleanup in `scripts/package_extension.py`, minified `filmarks_cache.json` (`−161.9 KB`), refreshed `winter_2027_radar.json`, and updated `notebooks/reproduce_honest_cqi.ipynb` (`13` cells).

## [v1.61.0] — 2026-12-31 (Parallel Builds, 2022–2023 Decay OOT, Reading Format Calibration & Ext v2.22.0)

### Performance & Pool Verification
- Parallelized giant `all-time` and `era-*` enrichment across item-level `ProcessPoolExecutor` (`727.6s → 580.0s`).
- Empirically verified AniList's `pop ≥ 500` ceiling for `2001–2005` (`modern_under_3x_count = 0`, `boundary_truncated_count = 1`).
- Added `4` exact Bangumi matches (*Baki Hanma*, *KENGAN ASHURA S2*, *Aoashi S2*, *Ranma ½ (2024) S3*, `3,411` cached) and **`+26`** direct MAL reviews (*Baki Hanma +20*, *KENGAN ASHURA S2 +6*).

### Audits, Charts, CI & Extension `v2.22.0`
- Published `public/data/rating_decay_oot_2022_2023.json` (`n=44`), `public/data/reading_format_calibration_report.json` (`JP/KR/CN`), charts `19_rating_decay_2022_2023_oot.png` and `20_reading_format_calibration.png`, and full `/api/v1/` mirrors plus `openapi.json` entries.
- Serialized tag-triggered release workflows (`c4252ddf`) with GitHub Actions `concurrency` groups to prevent duplicate releases.
- Shipped **Extension / Userscript `v2.22.0`** (`Fall 2027` link, era cohort pills, `0` `innerHTML`) and expanded the bundle to **`30` resources**.

## [v1.60.0] — 2026-12-31 (2006–2008 3× Backfill, Fall 2027 Radar, Charts 17–18 & HF EDA Notebook)

- Backfilled `2006–2008` annual pools to `300+` candidates (`≥3×`), extended `Filmarks 2020–2026`, and collected **`+103`** newcomer MAL reviews.
- Added `public/data/fall_2027_radar.json` (`scripts/fetch_fall_2027_radar.py`), charts `17_lopo_ablation.png` and `18_era_calibration_stability.png`, and `/api/v1/` mirrors for `lopo-ablation.json`, `era-calibration-stability.json`, `bootstrap-ci.json`, `summer-2027-t0.json`, and `dataset-changelog.json`.
- Created and executed `notebooks/animetop_honest_cqi_eda.ipynb` (loading Hugging Face Parquet with local fallback) and enabled automatic Hugging Face sync on `v*` release tags via `HF_TOKEN` in `.github/workflows/release-dataset.yml`.

## [v1.59.0] — 2026-12-31 (Summer 2027 t0, LOPO & Era Stability, WebP OG Cards & Ext v2.21.0)

- Froze **Summer 2027 `t0`** (`public/data/summer_2027_predictions_t0.json`, SHA-256 `5f0aa79919ad…`), completed Winter 2027 rehearsal, backfilled `2001–2009`/boundary pools, and fixed Reading ABSA cache clobbering during weekly cron runs.
- Added `scripts/run_lopo_ablation.py`, `scripts/run_era_calibration_stability.py`, `scripts/build_bootstrap_ci_report.py`, and `scripts/build_dataset_changelog.py` (`docs/DATASET_CHANGELOG.md`, `public/data/dataset_changelog.json`).
- Converted per-title OG cards to WebP `840×441 q=48` (**`og=90.9 MB`**, **`−51.7 MB`** vs JPEG, `dist=539.6/720 MB`).
- Fixed Desktop `/catalog/` font-swap CLS (`17c2bf64`) by applying `font-display: optional` to Latin *Plus Jakarta Sans*.
- Shipped **Extension / Userscript `v2.21.0`** (EN-default links, `HIGH`/`LOW`/`SRC` pills, Winter 2027 popup pulse, `0` `innerHTML`).

## [v1.58.0] — 2026-12-31 (English Default Root /, Russian /ru/ & Legacy /en/* Redirects)

- Promoted **English** to the default root across all `22` routes (`5,527` pages, `hreflang="en"` and `x-default`), moved the full **Russian** dashboard to `/ru/*` (`hreflang="ru"`, `RU / EN` toggle in navigation), and preserved every legacy external `/en/*` URL (Reddit, Dev.to, Firefox AMO, Zenodo, Hugging Face, Greasy Fork) via lightweight `src/components/RedirectStub.astro` stubs (`<meta refresh>` + `canonical` + `location.replace` preserving query strings and hashes, `0` 404s).
- Updated `src/utils/i18n.js`, `src/layouts/Layout.astro`, `sitemap.xml.ts`, `llms.txt.ts`, `feed.xml.ts`, `feed-gems.xml.ts`, `public/sw.js`, `scripts/audit_a11y.py`, `tests/test_browser_e2e.py`, and shipped **Extension / Userscript `v2.20.0`**.

## [v1.57.0] — 2026-12-30 (Within-Franchise Sequel Decay, 5D ABSA Ridge, OG 840×441 & Ext v2.19.0)

### Scientific Audits & Charts (`15–16`)
- **Within-Franchise Sequel Decay (`build_franchise_sequel_decay_report.py`, `franchise_sequel_decay_report.json`):** Across `216` franchises / `560` paired sequels vs `S1`, **`ΔMAL = +0.080 [+0.047, +0.113]`** while **`ΔCQI = −0.207 [−0.241, −0.171]`** (still `−0.132` even without the funnel discount; `S4+` beats `S1` on MAL `58.7%` of the time vs `22.9%` on CQI).
- **5D ABSA Impact Decomposition (`build_absa_impact_report.py`, `absa_impact_report.json`):** Ridge (`λ=1.0`) + bootstrap CIs showed **Animation** drives the Western premium in `E−W` (`n=1,327, CV-R²=0.123, β = −0.156*`) and the MAL bonus in `CQI−MAL` (`n=1,422, CV-R²=0.085, β = −0.098*`), while **Pacing** leans East in the notable `≥25K` slice (`+0.047*`).
- Published charts `15_franchise_sequel_decay.png` and `16_absa_impact_decomposition.png`, added `/insights/` panels, DuckDB recipes (`Sequel vs Own S1`, `Sakuga West Lift`), a `Cite (DOI)` button in `DuckDbSandbox.svelte`, and SHA-256 `t0/v2_t0` badges on `/movers/`.

### Security, Dist Budget & Automation
- **Extension / Userscript `v2.19.0`:** Removed **every `innerHTML` sink** from `content.js` and `popup.js` (pure DOM API), adding polarization chips (`East Cult`/`West Fav`), `Sequel S{n}`, and a `SQL` button.
- Resized OG cards to `840×441 q=48` (`−18.2%`, `~−31 MB` across full build), added `scripts/check_dist_budget.py` to `.github/workflows/ci.yml`, `scripts/sync_hf_dataset.py` to `release-dataset.yml`, and `scripts/build_monday_cron_digest.py` (`cron_health_digest.json`) to `refresh-data.yml`.
- Extracted `src/utils/appStateHelpers.js` from `App.svelte` and expanded `dist_dataset/` to **`23` resources**.

## [v1.56.0] — 2026-12-30 (Length & Format Audit, Charts 13–14, DuckDB Share & astro-island Externalization)

### Scientific Audits & DuckDB
- **Length, Format & Sequel Audit (`build_length_format_report.py`, `length_format_report.json`, `/api/v1/length-format.json`):** Standalone entries (`n=3,175`: `CQI 7.667 vs MAL 7.287, Δ=+0.380, E−W=+0.601`) diverge sharply from sequels (`n=660`: `CQI 7.907 vs MAL 8.060, Δ=−0.153, E−W=−0.050`, **`−0.533` shift**). Mean TV length collapsed **`4.5×`** (`1960s: 64.3 eps → 2020s: 14.3 eps`).
- Added a `Reading vs Anime` SVG chart to `V155SciencePanels.svelte`, published `13_reading_vs_anime_trends.png` and `14_length_and_format_effect.png`, and added `#sql=...` share links, `Copy Markdown`, and `+3` presets (`2026 Hype Drops`, `Top Adapted Pairs`, `Format Breakdown`) to `DuckDbSandbox.svelte`.

### Deployment Hygiene & Docs
- Externalized Astro's identical `4.9 KB` inline `astro-island` runtime across `~7,700` HTML pages into one cacheable `dist/_astro/astro-island-rt.js` (**`−35.86 MB`** deployed).
- Re-verified `BGM 466006` (`207/207` Reading Bangumi cache HTTP 200), ran Winter 2027 dry-run (`40 tracked, 1 rated`), and grew `dist_dataset/` to **`21` resources (`6.02 MB`)**.
- Preceding docs & publishing hygiene (`64bafc96`–`c734af75`): added Zenodo DOI `10.5281/zenodo.25789759`, Hugging Face dataset link & Viewer configs (`pechkurofff/animetop-honest-cqi`), Greasy Fork userscript metadata & link (`613818`), Firefox AMO `data_collection_permissions=[none]`, author metadata (`pechkurofff`), and skipped gitignored `dist_dataset/` in clean CI test runners.

## [v1.55.0] — 2026-12-30 (Browser DuckDB-WASM SQL Sandbox, 3 New Science Reports & Charts 11–12)

- **Browser SQL Sandbox (`src/components/DuckDbSandbox.svelte`):** Added a lazy client-side DuckDB-WASM sandbox on `/developers/` & `/en/developers/` (loaded from CDN only on click → **`0 KB`** initial bundle impact), with `5` ready SQL presets over `catalog.parquet` and `reading.parquet`, `Copy CSV`, and an accessible results table.
- **Three New Cross-Domain Reports (`V155SciencePanels.svelte` on `/insights/` + `/api/v1/` mirrors):**
  - *Reading vs Anime Score Trends* (`reading_vs_anime_inflation_report.json`, `n=1,016`): opposite 1990s → 2020s trends — Reading Bangumi **`−1.160`** (`slope −0.425/dec, ρ=−0.5260`), AniList `−0.322`, CQI `−0.477` vs. Anime Bangumi **`+0.321`**, AniList `+1.468`, CQI `+0.487`.
  - *Studio × Genre Specialization Matrix* (`studio_genre_specialization.json`, `77` studios / `721` EB pairs, `k=4.0`, `Top CQI / Largest (n)` toggle).
  - *Most Divisive & Culturally Polarizing* (`most_divisive_report.json`, `1,897` notable `≥25K` titles: `#1 div = No Game, No Life (2.887)`, `#1 East Cult = FMAB 4-Koma (+1.872)`, `#1 West Fav = Gintama: THE VERY FINAL (−1.872)`).
- Published charts `11_studio_genre_specialization.png` and `12_most_divisive_1960_2026.png`, wired hooks in `refresh-data.yml`, hardened `release-extension.yml` against tag races (`5c2d574e`), and grew `dist_dataset/` to **`20` resources (`6.02 MB`)**.

## [v1.54.0] — 2026-12-30 (100% 7-Decade Bangumi Sweep, Chart 10 & −1.50 MB Cache Hygiene)

- **7-Decade Bangumi Sweep (`3,385 → 3,407` cached, `3,217 → 3,239 / 3,835` active):** Completed `1990s (155, +22!)`, `1980s (84)`, `1970s (14)`, and `1960s (29)` passes — cutting **`obs=2: 418 → 399 (−19)`** and **`low: 190 → 188`** (`obs=3: 1,126`, `obs=4: 1,449`, `obs=5: 861`, `high: 2,004`, `0` `Unknown` studios; `Studio Adaptation: 313 pairs, Δ = −0.215`).
- **Chart `10` & Impact Panel:** Added `docs/release_v140/10_bangumi_plus271_impact.png` (`high: 620 → 759`, `low: 83 → 42`, `manhwa −62.5`) and `#bangumi-plus271-impact` inside `ReadingValidationLab.svelte` (`/lab/`).
- **Ceiling Checks & Hygiene (`−1.50 MB` lossless):** Verified all `116` Reading items with `mal_id` missing Shikimori (`0` rated → ceiling `714/1,024`) and `wn_4639 Brave Story` (`body` field fix). Minified `pros_cons_en_cache.json` (`−288.8 KB`) and `anime_top50_enriched.json` (`−348.8 KB`), and gzipped `reading_reviews_anilist.json → .json.gz` (`1.43 MB → 576 KB`, updating all 5 readers).
- Extracted `src/animetop/core/enricher_post.py` from `enricher.py`, added `docs/WINTER_2027_LAUNCH_RUNBOOK.md`, hardened `release-dataset.yml` against tag races (`be9e7237`), and re-ran `notebooks/reproduce_honest_cqi.ipynb` (`17` resources, `5.72 MB`).

## [v1.53.0] — 2026-12-30 (0 Unknown Studios, Bangumi +43, Reading 2M ABSA 865/877 & Ext v2.18.0)

- **Anime Bangumi (`2010s +19`, `2000s +24` → `+43`, `3,385` cached / `3,217` active):** Cut **`obs=2: 445 → 418 (−27)`** and **`low: 204 → 190`** (`high: 2,004`, `5/5: 861`). Resolved the final `5` `Unknown` studios directly in `data/candidates/` and `anime_top50_enriched.json` (`MAPPA`, `Toei Animation`, `Laftel`, `Shin-Ei Animation, Titan Industries`, `Studio LAN`) → true **`0` `Unknown`**.
- **Reading MangaDex & `1M → 2M` ABSA:** `backfill_reading_mangadex_search.py --all-missing` added **`+28`** scores (`590 → 618 / 1,024`), and `scripts/recover_reading_1m_absa.py` recovered **`31/32`** (`qwen +16/17, gemini +15/15`), cutting `1M` entries `32 → 1` (`2M: 834 → 865 / 877`, `axes: 2,564 → 2,627`, cross-corpus `ρ(z): 0.3168 → 0.3312`).
- **Paired `+271` Bangumi Impact Audit (`run_reading_bangumi_impact_audit.py`, `/api/v1/reading-bangumi-impact.json`):** `high: 620 → 759 (+22.4%)`, `low: 83 → 42 (−49.4%)`, global `ρ = 0.9793`, largest shift on manhwa (`n=74, BGM−ref = −1.289, ΔCQI = −0.0687, −62.5` ranks). Reading `rev_adj` ablation (`n=400`) confirmed `KEEP_DIAGNOSTIC_ONLY` (`EB Δρ = +0.0015, P=0.5265`).
- Shipped **Extension / Userscript `v2.18.0`** (`ZH +0.555`, `n=60 KW p=0.714`, `5×2` popup with `2026 Summary` & `2026 JSON`), wired `merge_reading_bangumi_scores.py` / `freeze_retro_2026_final.py` / `build_year_2026_summary.py` into `refresh-data.yml`, extracted `src/utils/animeDetailData.ts` (`−79` lines from `AnimeDetailPage.astro`), and added `docs/PUBLISH_ARTICLE_2026_RU_EN.md`.

## [v1.52.0] — 2026-12-30 (Reading Bangumi 626 → 897/1,024, Anime 2020s +12 & Year 2026 Summary)

- **Reading & Anime Bangumi Surge:** Added **`+12`** Anime `2020s` matches (`3,330 → 3,342` cached, `3,164 → 3,174` active, `obs=2: 451 → 445`, `bangumi_cache.json` minified `721 → 559 KB`). Swept `298` Reading entries without `bgm_id` (`188` matches / `63.1%`, `171` scored, `914/914` unique `bgm_id`) and created `scripts/merge_reading_bangumi_scores.py` to merge **`+271`** Bangumi scores cleanly without losing ABSA/authors/reactions → **`with_bangumi: 626 → 897 / 1,024 (+43.3%)`**, **`multi_platform: 944 → 986 / 1,024 (96.3%)`**.
- **2026 Year in Review Fixes & Summary:** Fixed `seasons_summary` (`top_title`/`top_new_title`, `0` nulls, SHA-256 `07130e14db2d…`) in `retro_2026_final_snapshot.json` and generated `docs/YEAR_2026_SUMMARY.md` via `scripts/build_year_2026_summary.py`.
- Extracted `src/components/MethodologyCharts.astro` from `MethodologyPage.astro`, added the `Frozen Final Snapshot` badge on `/retro-2026/`, linked `1-Click Dataset Release (.tar.gz + SHA-256)` on `/developers/`, updated counts (`1,019 → 1,024`), and re-ran `notebooks/reproduce_honest_cqi.ipynb` (`16` resources, `5.71 MB`).

## [v1.51.0] — 2026-12-30 (100% Filmarks Check, Frozen 2026 Snapshot, Kruskal–Wallis p=0.714 & Release Workflow)

- **Coverage & Frozen 2026 Snapshot:** Checked all **`104`** remaining Filmarks titles (`2,220 → 2,226 / 3,941`, active `2,066 → 2,072`, `92` OVA/Special dupes filtered) and added **`+7`** `2020s` Bangumi matches (`3,323 → 3,330`) → `obs=2: 457 → 451`, `5/5: 861`, `high: 2,002`. Froze `public/data/retro_2026_final_snapshot.json` via `scripts/freeze_retro_2026_final.py` (`SHA-256: a6e6f0eb2540…`, `/api/v1/retro-2026-final.json`).
- **Expanded Bangumi ZH Within-Title Test (`n=40 → 60`, `12` per category, `60/60` `Qwen + Gemini`):** Within-title shift **`−0.555 [−0.780, −0.331]`**, `ρ_vs_mal = 0.5626`, `ρ_vs_bgm = 0.6680`, `OOF MAE: 0.850 → 0.723 → 0.686`, **Kruskal–Wallis `H = 2.1171, p = 0.7142`** (`GLOBAL_SHIFT_CONSISTENT`, `0/10` pairwise CIs exclude zero). Updated `/lab/#bangumi-zh-audit` and chart `09_bangumi_within_title_shift.png`.
- Added `.github/workflows/release-dataset.yml` to publish `animetop-dataset-vX.Y.Z.tar.gz`, `SHA256SUMS`, and `datapackage.json` on every `v*` tag (`16` resources, `5.69 MB`), minified `5` large `data/` caches (**`−2.07 MB`**), and extracted `src/animetop/core/validation_diagnostics.py` from `validation.py`.

## [v1.50.0] — 2026-12-30 (113/113 Uniform Qwen+Gemini Bangumi ZH, aspects_aligned & Ext v2.17.0)

- **Uniform `113/113` Bangumi ZH 2M ABSA:** Re-scored all `24/24` fallback slots (`gpt-oss-120b → gemini-3.5-flash-lite`, `0` fallbacks left) via `run_reading_bangumi_absa.py --recover-fallback` — **`Bangumi ZH ρ(Q,G): 0.8267 → 0.8768 (+0.0501)`**, **`MAE: 0.585 → 0.553`**. Overall Reading 2M ABSA hit **`834` active pairs** (`ρ = 0.8622`, `MAE = 0.4335`, `2,564` axes, `324` source↔anime pairs, `721` MAL reactions).
- Added non-destructive `aspects_aligned` layer while preserving raw blind scores as canonical (full pool `n=877`: `raw ρ = 0.3841` vs `shifted 0.3394`) and published chart `docs/release_v140/09_bangumi_within_title_shift.png`.
- Fetched **`+21`** MAL manga reviews (*Drama Queens +20*, *The Evil Ring +1*), **`+3`** 2026 Filmarks scores (`2,220 / 3,929`), ran Winter 2027 dry-run (`40 tracked, 1 rated`), added `docs/ZENODO_HF_CHECKLIST.md`, and re-ran `notebooks/reproduce_honest_cqi.ipynb`.
- Shipped **Extension / Userscript `v2.17.0`** (`"ars":"bgm"` flag & `ZH +0.584` badge), stripped default `poster` from `catalog_lite.json` (`3,346.8 → 3,233.6 KB`, **`−113.2 KB`** reconstructed in `src/utils/catalogLite.js`), and extracted `src/animetop/core/enricher_media.py`.

## [v1.49.0] — 2026-12-30 (Bangumi Search Backfill +137, Reading 877/1,024 ABSA & Within-Title Audit)

- **Reading Bangumi Search (`scripts/backfill_reading_bangumi_search.py`):** Added **`137/190`** unique `bgm_id` links (`manhua: 98, light_novel: 14, manhwa: 13, web_novel: 11, manga: 1`), fetched **`+74`** comment threads (`207` cached, `100%` HTTP 200), and grew Bangumi ZH ABSA to **`113` titles** (`111` 2M pairs, `ρ(Q,G)=0.8267, MAE=0.585, ρ_vs_bgm=0.741`), lifting Reading ABSA to **`877/1,024 (85.6%)`** (`2M: 793 → 834`, `why_loved_en = 877`, `main_complaint_en = 860`, `paired: 321 → 323`).
- **Within-Title Shift Audit (`scripts/run_bangumi_within_title_audit.py`, `n=40`, `8`/category):** Separated catalog composition (`47.5%` manhua mix) from genuine ZH rater strictness: naive `−1.113` vs true within-title **`−0.584 [−0.826, −0.332]`**, `5-fold OOF MAE: 0.802 → 0.646 (shift) → 0.626 (affine)`.
- Added `/lab/#bangumi-zh-audit`, `/api/v1/reading-bangumi-within-title.json`, compact `ZH` badge in `ReadingCatalogView.svelte`, lazy `public/data/reading_text.json` split (`reading_lite.json`: **`1,012.8 → 745.7 KB`, `−26.4%`**), minified `data/reading_raw_cache.json` (`4.67 → 2.53 MB`), updated `docs/DATASET_CARD.md`, and extracted `src/components/AnimeDetailSections.astro` from `AnimeDetailPage.astro`.

## [v1.48.0] — 2026-12-30 (Reading Bangumi Dedup, 70/70 2M ZH ABSA & Adaptation 2027 Evaluator)

- Created `scripts/audit_dedup_reading_bangumi.py` to remove `40` wrong `bgm_id` sequel/adaptation bindings across `31` shared IDs (guard in `tests/test_cache_schemas.py`).
- Collected **`70/70`** real Bangumi ZH threads (`scripts/fetch_reading_bangumi_reviews.py` → `reading_bangumi_reviews.json.gz`) and executed blind 2M ABSA (`scripts/run_reading_bangumi_absa.py` → `reading_bangumi_absa_audit.json`: **`70/70` pairs, `ρ(Q,G)=0.8811, MAE=0.543, ρ_vs_bgm=0.8147`**), raising Reading ABSA **`764 → 834 / 1,024`** (`2M: 723 → 793`, `paired: 300 → 321`) with a `Bangumi ZH` badge on `/reading/[id]/`.
- Added `scripts/evaluate_adaptation_2027_predictions.py` (wired into `refresh-data.yml`, `0/12 hash_ok=True`), confirmed `3,629` Anime 2M ensembles as the cache ceiling, added `.zenodo.json`, `CITATION.cff`, HF YAML header + `reading.parquet`/`reading.csv` in `build_open_dataset_bundle.py` (`13` resources, `5.63 MB`), refreshed `docs/store/05_tierlist_maker.png` and `06_5d_similarity_graph.png`, and extracted `src/animetop/core/enricher_scoring.py`.

## [v1.47.0] — 2026-12-30 (Slim AnimeModal −90.9%, 100% EN Pros/Cons, Bangumi Pilot & Sitemap Fix)

- **Slim `AnimeModal.js` (`773.0 → 70.1 KB`, `−90.9%`):** Removed 4 static heavy JSON imports from `ModalOverviewTab.svelte` and served `pros_en`/`cons_en`, `arb_3m`, `decay_2_4y`, and `studio_adapt` lazily via `/api/v1/anime/{mid}.json`, guarded by a `< 180 KB` chunk cap in `tests/test_astro_build.py`.
- Completed **`100%` English pros/cons** (`2,000 → 3,835 / 3,835`) and piloted Reading Bangumi ZH reviews (`scripts/pilot_reading_bangumi_reviews.py`: `48/48`, `490` rated comments, `34` reviews, flagging collisions `290411` & `118878`).
- Added `README.en.md`, `Retro2026ShareBar.svelte` (Recap PNG + copy link), `#studio-adaptation-index` links on `ReadingDetailPage.astro`, `mc_en` in **Extension / Userscript `v2.16.0`**, refreshed `docs/store/` screenshots, and fixed **`sitemap.xml` (`7,705 → 9,754` URLs)** by restoring `/retro-2026/` and all `2,048` Reading pages.
- Extracted `LabResearchAccordions.astro` from `LabPage.astro` and `src/animetop/core/cqi_models.py` from `cqi.py`, and confirmed AniList GraphQL schema via Winter 2027 dry-run.

## [v1.46.0] — 2026-12-30 (De-Confounded 2–4Y Decay, Franchise-Dedup Studio Index & Ext v2.15.0)

- **De-Confounded `2–4Y` Rating Decay (`scripts/build_rating_decay_model.py`):** Isolated `sort=suggested` vs `sort=newest` confounding by restricting to the clean **`2006–2019`** chronological cohort with `+2..4Y` horizon and calendar-year centering (**`N=826, OOT=230: RMSE=0.8842 vs zero=0.9895 / const=1.0176, ρ=0.3905, centered ρ=0.4063, metadata-only ρ=0.0366`**). Updated `docs/release_v140/08_recency_decay_forecast.png`.
- Added franchise-deduplicated **`1 pair per franchise` (`292` pairs)** and per-axis Z-shift views to `studio_adaptation_index.json` (`Artland +0.201`, `ufotable +0.170`, `Studio Pierrot +0.153`, `Kyoto Animation +0.147`, `Hal Film Maker +0.147`, `Bones +0.146`), `StudioAdaptationPanel.svelte`, and chart `07_studio_adaptation_index.png`.
- Wired `2–4Y` and `Adapt` chips into `AnimeDetailPage.astro`, `ModalOverviewTab.svelte`, and **Extension / Userscript `v2.15.0`**. Added `sitemap.xml.ts`, `robots.txt`, `retro-2026.jpg` OG banner, tag-triggered `e2e.yml`, `pros_en`/`cons_en` **`Top-2000`**, `backfill_reading_mal_ids.py` (`+5` `mal_id` / `+2` RU), and extracted `src/animetop/core/enricher_drift.py`.

## [v1.45.0] — 2026-12-29 (Dynamic llms.txt, Studio Adaptation Index, /retro-2026/ & Adaptation 2027 t0)

- Replaced static `public/llms.txt` with dynamic `src/pages/llms.txt.ts` and published **`public/data/studio_adaptation_index.json`** (`314` unique pairs, mean `Δ = −0.210`; EB leaders `david production +0.180`, `Studio Pierrot +0.170`, `Hal Film Maker +0.147`, `Kyoto Animation +0.146`, `Shaft +0.127`, `Bones +0.107`), `public/data/rating_decay_report.json` (`OOT=141: RMSE=0.9542 vs zero=1.3476, ρ=0.6961`), and charts `07–08`.
- Launched **`/retro-2026/`** & **`/en/retro-2026/`** (`Retro2026Page.astro`), froze **`adaptation_2027_predictions_t0.json`** (`12` pairs, `SHA-256: 8b7ebcced725…`), scheduled automatic Winter 2027 switch in `refresh-data.yml` for **`2027-01-08`**, and added `4` `/api/v1/` mirrors.
- Closed EN prose gaps (`754/754` Reading `main_complaint_en`, `3,650/3,650` Anime `main_complaint_en`, `1,000/1,000` `pros_en`/`cons_en`), added `+22` RU titles (`3,743`), **`+5` web novels (`79 → 84`, Reading `1,024`)**, ensemble `3,749 → 3,751` (`n=3,620, ρ=0.7686, ICC=0.7604, MAE=0.635`).
- Created `docs/DATASET_CARD.md`, `CITATION.cff`, and `scripts/build_open_dataset_bundle.py` (`11` resources, `5.04 MB`); extracted `src/utils/exportSocialCards.js` and `src/animetop/core/validation_benchmarks.py`.

## [v1.44.0] — 2026-12-29 (3-Pass UI/UX & a11y Audit, Decade Inflation, EN Formula Specs & Reading 2M 720)

- Completed a 3-pass UI/UX and accessibility polish across `84` files (fixed `reading_lite.json` `platform_scores`, `_is_season_newcomer()` in Retro 2026, `/methodology/` empty cards, `/movers/` `rank_delta=0`, `/lab/` accordions, `/reading/creators/` pagination, EN labels across modals/views, `0px` mobile overflow at `390×844`, and `>=24px` touch targets from `7d9ee322` / `8b841419`).
- Fully translated `src/data/formulaSpecs.js` and **`500/500`** Top-500 `pros_en`/`cons_en` (`data/pros_cons_en_cache.json`).
- Published `public/data/decade_inflation_report.json` (`MAL 1960s→2020s: 6.443→7.969 (+1.526)`, `AniList +1.991`, `Honest CQI Δ: +0.555 → −0.105`) and charts `05_oof_routing_tradeoff.png` & `06_decade_inflation.png`.
- Fixed Reading review masking (`1` short AniList review hiding rich MAL prose) → recovered `13/13` classic pairs (`2M: 708 → 720`, `299` cross-corpus pairs, `ρ=0.8354`).
- Added `scripts/verify_winter_2027_readiness.py`, gzipped the last `2` raw review caches (**`−12.74 MB`**), and added `public/llms.txt` & `docs/SCRIPTS_INDEX.md`.

## [v1.43.0] — 2026-12-29 (Slim /reading/ −94.2% HTML, OOF Routing Audit, Cache Guards & Ext v2.14.0)

- Built singleton `src/utils/readingLiteLoader.js` so `4` Reading islands share one lazy `fetch('/data/reading_lite.json')` instead of 4× inline hydration: **`dist/reading/index.html` `6,910.5 → 400.3 KB` (`−94.2%`)**, SSR `308 → 11 ms`, **`dist/`: `667.32 → 654.64 MB`**.
- Added `tests/test_cache_schemas.py` (`anilist_tags`, `bangumi` uniqueness & collision guard, `ru_titles`, `filmarks` unique URLs).
- Arbitrated fresh `openai/gpt-oss-120b` disputes (`308 → 315` lookup) and added `scripts/run_arbitration_routing_oof.py`, proving a symmetric trade-off (`Pre-2010 → 2M / 2010+ → 3M`: `+0.0994*` vs `rev_adj` but `−0.0933*` vs `east_z`) → honest **`KEEP_2M_MEAN_IN_CATALOG`**.
- Ran `scripts/backfill_2020s_low_conf.py` (`tags +9`, `+3` MAL `sort=newest` reviews), shipped **Extension / Userscript `v2.14.0`** (offline popup search & `#guess-who-agreed` link), extracted `src/components/AppHeroBanner.svelte`, and added Winter ↔ Spring 2027 readiness cards.

## [v1.42.0] — 2026-12-29 (Lazy /lab/ Islands −77.7% HTML, Priority Backfill, 3M Slice Audit & Forest Plot)

- Switched `DisagreementExplorer.svelte` and `ArbitrationExplorer.svelte` to lazy client fetch (`disagreement_explorer_data.json` `428.8 KB`, `absa_arbitration_list.json` `74.9 KB`), slashing **`dist/lab/index.html` `1,884.7 → 420.4 KB` (`−77.7%`)** and extracting interactive `src/components/RankTrajectoryChart.svelte` (Top-15 hover highlight).
- Added `scripts/backfill_priority_gaps.py` (wired into `refresh-data.yml` with `|Δyear| <= 1` and gzip sync): **`+46`** direct MAL `sort=newest` reviews (`7/7`), lifted *BNA* (`40060`) `low → medium`, matched *Holy Knight Light* (`45574`, `obs=2: 459 → 458`), and blocked the *Tom & Jerry* `132372` collision.
- Added `edge_item_type`/`edge_title` to all `13` `boundary_truncated_collections`, published `public/data/absa_arbitration_slice_audit.json` (`2M mean` vs `3M median`: `3M` lifts `rev_adj` on disputes/Horror/Ecchi/Mecha/2020s, while `2M` wins vs `east_z` everywhere `0.3952 vs 0.2232`), generated chart `docs/release_v140/04_dispute_odds_ratios.png` (forest plot), linked Top-3 disputes from `/methodology/`, and added `3M Arb → Gemini` assertion in `test_extension_e2e.py`.

## [v1.41.0] — 2026-12-29 (high ≥ 2,002, all-time 9,028, 0 Unknown Studios, Dispute Odds Ratios & Ext v2.13.0)

- Crossed three archive milestones: **`high` conf `1,999 → 2,002 / 3,835` (`52.2%`)**, unified **`all-time` pool `8,835 → 9,028`** (`+207` candidates across `2001–2005`, `2017/2021/2022/2024–2026`; `5/5: 858 → 860`, `obs=2: 465 → 459`, `Filmarks: 2,057 → 2,065`, `boundary_truncated: 15 → 13`), and **`0 / 3,835` `Unknown` studios** (`MAL 3098 → Sunrise`).
- Published Fisher odds-ratio dispute audit `public/data/absa_dispute_rates.json` (baseline `8.44%`: **`Horror 14.12% (OR=1.88, p=0.0103*)`**, `Ecchi 12.80%`, `Mecha 11.33%`, **`2020s 11.11% (OR=1.48, p=0.0082*)`**) and added the **"Who did gpt-oss-120b agree with?"** quiz to `ArbitrationExplorer.svelte`.
- Added `4` `/api/v1/` mirrors (`ranking-sensitivity`, `absa-arbitration-list`, `absa-arbitration-lookup`, `absa-dispute-rates`), `top_priority_gaps` (`50` popular gaps) in `data_health_matrix.json`, fixed `og:image` dimensions `1200×630 → 960×504` in `Layout.astro`, shipped **Extension / Userscript `v2.13.0`**, and verified `7/7` live routes `200 OK`.

## [v1.40.0] — 2026-12-29 (Winter 2027 RSS/PR Alerts, Arbitration Explorer, Sensitivity Matrix & HTML −22 MB)

- Added Winter 2027 checkpoint `DONE` / `Live Pulse` entries to `/feed.xml` (fixing regex & RSS link in `2ccc5e60`), head-to-head tables to `generate_pr_summary.py`, and `docs/WINTER_2027_POSTMORTEM_TEMPLATE.md`.
- Upgraded `actions/upload-artifact@v4 → @v7` in `release-extension.yml`, compressed `mal_reviews_top500.csv → .csv.gz` (**`125.82 → 44.29 MB`, `−81.53 MB`**), and introduced shared `.ad-*` CSS classes for `/anime/[id]/` (**`−22.05 MB`**, `dist/: 691.13 → 669.39 MB`).
- Recovered **`+4/19`** Gemini `qwen_only` ABSA entries (`3,746 → 3,749` ensemble, `qwen_only: 47 → 44`) and added **`+44`** `2006–2009` candidates (`all-time: 8,791 → 8,835`, fixing `keep_n` guard).
- Shipped `ArbitrationExplorer.svelte` (`308` disputes), `RankingSensitivityPanel.svelte` (Top-100 overlap across `6` regimes: `LCB −90% 96%`, `Critics 89%`, `Hall of Fame 75%`, `Reviews-First 72%`, **`MAL Raw 52%`**), `2026 Recap PNG` in `AnimeDnaPanel.svelte`, and `3` PNG charts in `docs/release_v140/`.

## [v1.39.0] — 2026-12-29 (Slim OG/Posters −166 MB, Qwen ABSA Recovery & 3M Arbitration UI)

- Slashed deployment size **`~841 → 691.13 MB`**: `dist/og/` `250.6 → 172.43 MB` (`960×504 q=52`, **`−78.2 MB`**) and `dist/posters/` `168.6 → 80.24 MB` (`w≤320 q=72`, **`−88.4 MB`**, keeping full originals in `public/posters/`). Added unified `load_json_or_gz()` in `src/animetop/core/io_utils.py`, removed `4` uncompressed duplicate review JSON caches (`−133.20 MiB`), and bumped `public/sw.js` to `animetop-v1.39.0`.
- Recovered **`+43/57`** Qwen null-ABSA titles → ensemble **`3,704 → 3,746`** (`2M: 3,583 → 3,625`, `qwen_only: 89 → 47`, `ρ=0.7689, MAE=0.6346`, sweep kept **`KEEP_BALANCED_50_50`**). Tightened exact-match Reading author coverage **`994 → 998 / 1,019` (`97.9%`)**.
- Surfaced **3-Model Blind Arbitration (`gpt-oss-120b`)** in `ModalOverviewTab` and `ConformalReliabilityPanel` (`308` lookup entries), `50%..95%` nominal selector, `Raw CQI ↔ Z-aligned` toggle in `SourceVsAnimeScatter`, `review-backed` / `rating-only` pills on `/reading/`, `conf90 ± / LCB` on `/anime/[id]/`, `Live Pulse` on `/winter-2027/`, and E2E waits for lazy chunks (`5e3a5890`).

## [v1.38.0] — 2026-12-29 (2001–2009 Pools +361, 0 Unknown Studios, 3M Arbitration & Ext v2.12.0)

- Expanded `2001–2009` (`+313`) and `2017–2018` (`+48`) pools (**`+361`** candidates, `all-time: 8,433 → 8,791`, `boundary_truncated: 17 → 15`), archived `3,996` unused posters (`176.37 MB`) to `data/posters_archive/`, and reached **`0 / 3,834 Unknown` studios**.
- Recovered **`+248/267`** Gemini ABSA entries (`2M: 3,381 → 3,583`, `qwen_only: 302 → 89`, ensemble **`3,704`**) and **`92/92`** empty `why_loved`/`why_loved_en` entries.
- Ran blind **3rd-model arbitration (`openai/gpt-oss-120b`)** on `>1.5` disagreements (`306/307` anime + `8/8` Reading → `absa_arbitration_report.json`: vs `rev_adj`, `Gemini +0.1615`, `gpt-oss-120b +0.1488`, `Qwen −0.0733`, votes `Gemini 177 vs Qwen 127`; vs `east_z`, `2M mean +0.3947`).
- Raised Reading authors **`725 → 994 / 1,019` (`97.5%`)**, published `reading_absa_cross_corpus_calibration.json` (`n=285, ρ(raw)=0.1738 → ρ(z)=0.3370`), EB-smoothed Mondrian `low` (`±0.343 → ±0.456`, OOF `90.25%`) with `LCB −90%` sort lens, added `reaction_cqi_ablation_report.json` (`promote=False`), `spring_2027_audit.json`, stripped full `dist/data/collections/` (**`−52.6 MB`**), launched **`/winter-2027.ics`**, and unified Extension + Userscript **`v2.12.0`** via `scripts/build_userscript.py`.

## [v1.37.0] — 2026-12-29 (Dual-Queue 2010–2026 Pools +502, Boundary Check, Mondrian CI & W27 v2)

- Added dual-queue **`Popularity + Score DESC`** scraping (`--score-tail-min`, `--pop-pages`) to `scripts/fetch_year_candidates.py` — **`+502`** candidates across `2010–2026` (`all-time: 7,981 → 8,433`; all `17` years `2010–2026` reached **`≥3.0×`**, `under_3x: 35 → 30`, `modern_under_3x: 14 → 9`, `8` new Top-100 entries, `720` unused posters archived).
- Added **`Boundary Truncation Check`** to `data_health_matrix.json` (`2010–2015`: `0` truncation, headroom `21–129`; `17` flags in `2016–2026` tail).
- Updated **Winter 2027 `v2`** (`Golden Kamuy → Brain's Base`, `0` Unknown studios, `#1 = 8.03`, frozen `t0`/`v2_t0` untouched), added **Mondrian OOF `90%` intervals** (`src/utils/conformalLookup.js`, `n=3,373: OOF 90%=90.04% ±0.487`), **`2M disagree`** badge (`|Q−G|>1.5`, `7.04%`), continuation hints (`ch`/`vol`/`st`) on `/anime/[id]/`, and compressed `preset_scores` inside `collections_lite/*.json` (`−50.3%` total).
- Deduplicated `92` Filmarks OVA/Special URLs (`2,207/3,916`), added `docs/store/05_mal_reviews_sort_bias.png`, and synced `refresh-data.yml` & E2E tests.

## [v1.36.0] — 2026-12-29 (collections_lite −41%, Spring 2027 t0 Freeze, Conformal Audit & Ext v2.11.0)

- Introduced slim **`collections_lite/*.json`** (`−41%`) with lazy modal detail hydration from `/api/v1/anime/{id}.json` while keeping full `dist/data/collections/` intact.
- Froze **`spring_2027_predictions_t0.json`** (`40` titles, `SHA-256: a37f0104c35e…`, canonical LF hash fixed in `73535b02`) as the second prospective benchmark alongside Winter 2027.
- Published 5-fold OOF **`conformal_calibration_report.json`** (`n=3,377`: **`OOF 90%=90.1% (±0.480)`**, `95%=95.0% (±0.593)` vs parametric `ci_95=10.0%`), **`absa_disagreement_root_cause.json`** (Anime `mean=0.6795, >1.5: 7.05%` vs Reading `mean=0.3859, >1.5: 1.13%`), `ConformalReliabilityPanel.svelte` on `/lab/`, and quadrant `SourceVsAnimeScatter.svelte` on `/reading/` (`role="group"` a11y fixed in `73535b02`).
- Added **`+73`** `2010–2020` candidates (`under_3x: 37 → 35`, `modern_under_3x: 16 → 14`, `214` posters archived), Filmarks OVA/Special auto-dedup (`2,055 → 2,062` active), hardened `fetch_anidb_cache.py` (`4.5s+jitter`, dedup), unified the last `3` `index`/`embed` page pairs, and shipped **Extension / Userscript `v2.11.0`** (`Sort Bias` banner on MAL `/reviews`).

## [v1.35.0] — 2026-12-28 (761/761 2M Reading ABSA, 3,491 Anime Ensemble, 11 Unified Hubs & Bias Quiz)

- Cleared the Groq Qwen backlog across **`274/274` Reading titles** (**`761/761 = 100%` 2M cache**, `web_novel 45/45`, `n=708, 2,123 axes: ρ=0.8337 (+0.0363), bias=+0.0143`, `285` source↔anime pairs) and added **`+421` Anime Qwen (`3,812`)**, **`+422` Gemini (`3,794`)**, and **`+378` `why_loved_en` (`3,605/3,605 = 100%`)** → ensemble **`3,491`** (`n=3,391: ρ=0.8011, ICC=0.7937, MAE=0.593`, `no_absa_plot: 368 → 235`).
- Added **`+40`** `2011–2020` candidates (`under_3x: 38 → 37`, `180` posters archived), **`+52`** MAL reviews (`analysis_2x_no_meme ρ_east=0.4994`, `mal_sort_bias n=891: std −17.5%`).
- Shipped `SpotTheBiasQuiz.svelte` (`/methodology/#spot-the-bias`), `Top Unadapted` filter on `/reading/`, `6` new `ApiExplorer.svelte` endpoints, **`11` unified RU/EN Astro hubs** (`22` thin wrappers; `data-i18n` & optional pandas test guards restored in `d7fbe5ab`), and `tests/test_reading_exports_and_audits.py`.

## [v1.34.0] — 2026-12-27 (Reading sort=newest Reactions, reading.csv/parquet & Ext v2.10.0)

- Switched Reading Edition `mal_reactions` to unbiased `sort=newest` (`159` titles `==20`) and ran 2,000× bootstrap `rev_adj` ablation (`n=387`: `EB Δρ = +0.0022 [−0.0274, +0.0320], P=0.564` → **`KEEP_DIAGNOSTIC_ONLY`**).
- Exported open Reading tables **`reading.csv` (`313 KB`) & `reading.parquet` (`178 KB`, `1,019×47`)** mirrored in `/api/v1/`, added the Reading `−32.2%` dumbbell SVG (*Berserk*, *Solo Leveling*, *Vinland Saga*) on `/methodology/`, added `universe_capped` (`≤2,000`) to `data_health_matrix.json`, and eliminated `PytestConfigWarning` in `pyproject.toml`.
- Fetched **`+52`** MAL reviews (`3,069` keys), saved `~147 KB` of RU/EN template duplication across `DevelopersPage`, `InsightsPage`, `ReadingDetailPage`, and `AnimeDetailPage`, added E2E coverage for modern hubs, and shipped **Extension / Userscript `v2.10.0`** (`ABSA 2M/1M/prose`, `MAE`, `/methodology/#sort-bias`).

## [v1.33.0] — 2026-12-27 (Reading sort=newest Bias −32.2%, DisagreementExplorer, /movers/ & Unified Lab)

- Independently confirmed MAL's engagement bias on **Reading Edition** (`159/159` `sort=newest`, `n=155` paired: **`std −32.2%`**, `0.9069 → 0.6151`; *Berserk* `6.15 → 8.45`, *Solo Leveling* `4.35 → 6.15`, *Vinland Saga* `7.30 → 9.05`) and reaction weights (`analysis_2x_no_meme 0.3356` vs `overall 0.3081` vs `funny_only 0.2936`).
- Added truthful `absa_active_models` (`{2: 437, 1: 300, 0: 24}`), interactive `DisagreementExplorer.svelte` (Anime + Reading `Qwen↔Gemini`), **`/movers/` & `/en/movers/`** digest with Winter 2027 countdown (`T−19d`), unified RU/EN `MethodologyPage.astro` and `LabPage.astro` (restoring `#rank-trajectory` bump chart in `13a3124e`).
- Added `/api/v1/reading-reaction-weights.json`, `/api/v1/reading-mal-sort-bias.json`, **`+89`** candidates (`2010–2023`, `under_3x: 42 → 38/83`), synced `refresh-data.yml`, and re-ran `notebooks/reproduce_honest_cqi.ipynb`.

## [v1.32.0] — 2026-12-27 (Reading Qwen↔Gemini MAE Badge, Methodology SVG Charts & MangaDex Search)

- Re-executed `notebooks/reproduce_honest_cqi.ipynb` for `v1.32` (`3,833` anime, `eb_log_members k=3.0`, `analysis_2x_no_meme`, `mal_sort_bias`, `5-Year Survival east_guard`, `1,019` Reading, `ρ=0.7974`).
- Added per-title **`Qwen↔Gemini MAE`** (`absa_disagreement`) badge on `/reading/[id]/` and `/en/reading/[id]/`, `2` inline-SVG charts on `/methodology/` (dumbbell `sort=suggested → sort=newest` and `Raw Mean` / `Student-t IRLS` / `Median` bombing curves), and global `/methodology/` nav links.
- Added `/api/v1/mal-sort-bias.json`, `/api/v1/reading-absa-calibration.json`, and polite title-search backfill `scripts/backfill_reading_mangadex_search.py`.

## [v1.31.0] — 2026-12-27 (Synced Weekly CI, OG Cache Fix, /methodology/ Long-Read & Ext v2.9.0)

- Synced `.github/workflows/refresh-data.yml` with all `v1.27–v1.30` scripts and removed `pkg_ver` from the cache key in `scripts/generate_og_cards.py` so version bumps stop invalidating all `4,852` OG cards.
- Launched **`/methodology/` & `/en/methodology/`** ("Why Not Trust Raw MAL Scores?"), added **`+13`** Bangumi matches, updated `README.md` and `/developers/`, and shipped **Extension / Userscript `v2.9.0`** with **Reading Edition hover previews** (`RX`, 5D bars, `why_loved`, `anime_delta`).

## [v1.30.0] — 2026-12-27 (Reading Affine CV, MAL Sort Bias −17.3%, MangaDex RU & Ext v2.8.0)

- Ran 5-fold CV affine calibration for Reading ABSA (`n=437`, `ρ=0.7974`, `MAE raw=0.3895 → shift=0.4016 → affine=0.4057`, `bias=−0.075`) and audited **MAL `sort=suggested` vs `sort=newest`** (`n=892`, **`std −17.3%`**, `|d|>1: 172 → 133`, inspecting *Frieren*, *FLCL*, *Toradora!*, *Paprika*).
- Added Reading coverage matrix to `data_health_matrix.json`, live `k_sweep` slider in `LabInteractiveSliders.svelte`, **`+34`** RU Reading titles via MangaDex `altTitles["ru"]` (`708 → 742/1,019`), **`100%` `why_loved_en` (`3,229/3,229`)**, slimmed `catalog_lite.json` (`3,680 → 3,343 KB`) and `reading_lookup.json v2` (`1,038 → 475.6 KB`, `−54.2%`).
- Finished EN localization of `AnimeModal`, added `--qwen-only` to `build_reading_absa_cache.py`, added Winter 2027 `pending → done` transition test, and shipped **Extension / Userscript `v2.8.0`**.

## [v1.29.0] — 2026-12-27 (5-Year Survival Audit, Moulin 2× Parity, Reading MAL Reactions & Ext v2.7.0)

- Published the **5-Year Survival Audit (`N=1,205`)**: `mal + rev_adj ρ = 0.5419` vs `MAL 0.5248`; active `≥150K` slice: `EB rev_adj 0.6172` vs `0.5833`; `<100K/30+` guard: without EB `Δρ = −0.0314`.
- Wired `analysis_2x_no_meme` parity into `strategy_proof_aggregation.py`, attached Reading MAL reactions (`717/1,019`), and ran the first Reading inter-model ABSA audit (`n=487`, `ρ=0.7974`, `MAE=0.3895`).
- Surfaced `EB w_rev`, `Qwen↔Gemini MAE`, and reactions in `AnimeModal` & `/reading/[id]/`, added `.json.gz` cache guards, and shipped **Extension / Userscript `v2.7.0`**.

## [v1.28.0] — 2026-12-27 (eb_log_members Shrinkage, Direct MAL Backfill, analysis_2x_no_meme & Ext v2.6.0)

### Direct MAL Reviews & Bias Guard (Preceding `c27cb466` / `a6f124e1` & `3cc4fed3`)
- Replaced discontinued public `api.jikan.moe` v4 (retired Oct 2026) with a polite direct public MAL reviews fetcher (`1.0s+jitter`, honest UA, lazy `requests` import for CI): captured **`31,414` `sort=suggested` reviews** (`30,180` w/ 7-bucket reactions, `316` meme-flagged) in `data/jikan_reviews_supplement.json.gz` and **`18,060` chronological `sort=newest` reviews** across all `903` `≥20`-review titles in `data/mal_reviews_newest_cache.json.gz`.
- Lifted Anime MAL review coverage `778 → 3,688 / 3,832` (**`96.2%`**) and added direct MAL manga/LN/manhwa reviews (`820/820`, `724` w/ reviews, `+6,621` reviews in `reading_mal_reviews.json.gz`), raising Reading ABSA **`445 → 761 / 1,019` (`74.7%`)** + **`+34`** Bangumi books (`610`).

### Statistical Core Promotion & Blind 2M ABSA
- Promoted East-blind **`eb_log_members (k=3.0)`** shrinkage into Honest CQI `v1.28.0` (eliminating signal dilution: overall `Δρ −0.0135 → +0.0005`, High conf `+0.0031 P=0.991`, `3/3` East `+0.0127 P=1.000`, `150K–400K +0.0173 P=0.993`), keeping `rev_adj_raw` and `rev_shrink_w`.
- Promoted **`analysis_2x_no_meme`** reaction weights (`n=1,850`, `+0.0228 ρ` vs `East_z` over overall `helpful_count`).
- Anime blind 2M ABSA hit **`3,391` Qwen / `3,372` Gemini / `3,082` ensemble** (`n=2,990, ρ=0.8054, ICC=0.7976, MAE=0.597`, EN `3,293`, `why_loved` `3,229`, `mal_reactions` `2,881`).

### Coverage, UI & Extension `v2.6.0`
- Backfilled Filmarks votes (`213/213`, `0` dupes), Bangumi (`3,318`), RU (`+8`), tags (`+189`), and studios (`+3`); restored `public/posters/36704.webp` from archive.
- Added the MAL 7-bucket reactions widget + anti-meme badge, `Qwen/Gemini` agreement badge & `/lab/` filter, `EB/Flat` toggle, Winter 2027 countdown banner, archive poster recovery guard, and **Extension / Userscript `v2.6.0`**.

## [v1.27.0] — 2026-12-26 (Unified Funnels, 1,019 Reading Edition, Science Lab & Ext v2.5.0)

### Candidate Funnels & Catalog Scale (`3 704 → 3 832` Anime, `777 → 1 019` Reading)
- **Unified `all-time` & `era-*` Candidate Pools (`scripts/build_all_collections.py`, `scripts/collections_builder/specs.py`):**
  - Replaced the legacy `560`-item `all-time` slice with `_load_unified_candidate_pool()` merging canonical `CANDIDATE_FILE_MAP` pools (strictly excluding 7 obsolete `candidates_year_*.json` stub files and `20200000..20299999` pseudo-IDs → `0` synthetic IDs leaked).
  - Vectorized `_build_dense_preference_matrix()` with NumPy float32 row strips in `src/animetop/core/kemeny_young.py` (with strict `cast(List[List[float]], ...)` typing for `mypy`).
  - Expanded 47 yearly candidate pools (`1980–2026`, `scripts/fetch_year_candidates.py` optimized with in-memory caches, `--skip-if-ge`, 16 CDN threads): `2026: 320`, `2025: 314`, `2024: 317`, `2023–2011: 262–305`, `2010–2000: 88–227`, `1999–1980` down to `min_pop=1500`.
  - Candidate ratios (`public/data/data_health_matrix.json`): `all-time` **`7 829` (`15.66×`)**, `era-2010s` **`2 778` (`21.37×`)**, `era-2000s` **`1 593` (`31.86×`)**, `era-classic` **`1 115` (`37.17×`)**; `under_3x_count` dropped **`68 → 42`**.
  - **Honest Top-500 / Era Turnover vs `pre_v127_all_time_era.json`:** `all-time` (`261` entered / `261` exited: *Maison Ikkoku*, *HUNTER×HUNTER: Greed Island Final*, *Anne of Green Gables*, *Gundam 0080*, *Ojamajo Doremi Dokkaan!*), `era-2010s` (`53` entered: *Kill la Kill*, *Heartcatch Precure!*, *Hyouka*, *Yamato 2199*, *Penguindrum*), `era-2000s` (`22` entered: *Greed Island Final*, *FLCL*, *Haibane Renmei*, *Toradora!*), `era-classic` (`11` entered).
- **Coverage & Archive Hygiene:**
  - Anime (`3 832` unique titles, `5 222` positions, `83` collections): `0` missing/external local `.webp` posters, `unknown_studio: 55 → 10` (`+35` resolved via AniList/Shikimori), Bangumi **`3 165`** (`+85` net), Filmarks **`2 062`** (`+56` net, `2 182/3 867` unique cached, `0` duplicate URLs), AniDB **`1 301`** (untouched), RU Cyrillic **`3 740` (`97.6%`)**, `tags_top: 3 535`, `why_loved / why_loved_en`: **`1 932 / 1 932` (`100%`)**, dual-model ensemble: **`1 687`** (`1 771` cached, `ρ=0.7441`, `ICC=0.731`, `MAE=0.644`).
  - Compressed `data/posters_archive/` (`2 784` JPG `239.3 MB` → WebP `100.4 MB`, `−138.9 MB` via Git LFS).
  - Updated `scripts/verify_all_requirements.py` with historical range guard (`expected..100` for `1960–2003`) and pseudo-ID leak check on `all_time_top100.json`.

### Reading Edition Expansion (`777 → 1 019` Titles)
- Expanded across all 5 categories (`manga: 340`, `light_novel: 200`, `manhwa: 200`, `manhua: 200`, `web_novel: 79`; `1 019/1 019` local covers, `multi_platform: 913` / `89.6%`, `Bangumi: 576`, `MangaDex: 567`, `Shikimori: 707`, `RU: 708`, `linked_anime: 331`).
- Expanded Reading blind 2-model ABSA (`390 → 445` attached, `175` paired source-vs-anime profiles), `reading_validation_report.json` (`drop_rho=-0.4155`, `adapt_rho=0.4828`, `n=331`), and `adaptation_paradox_report.json` (`331` pairs, `45` studios, `44` directors).
- Mounted `ReadingAdaptationCohorts.svelte` (`reading_adaptation_cohorts.json`, `331` pairs) on `/reading/` & `/en/reading/`.

### Science Lab, Winter 2027 Readiness & Spring 2027 Radar
- Added `V127ScienceLab.svelte` (`eb_diff_explorer.json` on `3 832` titles + `review_bombing_stress.json` on `80` real cohorts) on `/lab/` & `/en/lab/`.
- Added `CohortAgingPanel.svelte` (`cohort_aging_report.json`, `drifts n=142`) on `/insights/` & `/en/insights/`.
- Added `scripts/fetch_spring_2027_radar.py` (`public/data/spring_2027_radar.json`, 40 titles) & `Spring2027RadarPanel.svelte` on `/winter-2027/` & `/en/winter-2027/`.
- Added isolated `tmp_path` fixture rehearsal test `tests/test_winter_2027_rehearsal.py` (`BASE_DIR` patched so frozen `t0` / `v2_t0` & real checkpoints remain untouched).

### Performance, Product & Extension `v2.5.0`
- **Lazy `catalog_text.json` Split (`scripts/collections_builder/index_builder.py`, `src/utils/catalogLite.js`):** extracted `why_loved`, `why_loved_en`, `tl`, `tl_c` into `public/data/catalog_text.json` (`831.8 KB`), slimming `catalog_lite.json` from `~4.35 MB` → **`3.49 MB`** (even with `+128` new titles!) and loading prose asynchronously on `/catalog/`, `/dna/`, `/versus/`, and global search.
- **Compare with Friend 2.0 PNG (`1200×630`):** added `encodeDnaShareCode`, `decodeDnaShareCode`, `compareFriendDna` (`src/utils/profileBackup.js`), `downloadFriendCompareCardPng` (`src/utils/exportCard.js`), and UI inside `AnimeDnaHub.svelte` (`?sync=...&user=...` auto-sync).
- **Dynamic Version Label:** `src/pages/anime/[id].astro` & `en/anime/[id].astro` derive `Honest CQI vX.Y` from `package.json`.
- **Browser Extension & Userscript `v2.5.0`:** added **RanobeDB** & **NovelUpdates** slug matching (`by_slug` in `reading_lookup.json`), `Sync → DNA` button on Shikimori/AniList watched lists, `SCHEMA_VERSION = 14`, rebuilt `animetop-extension-v2.5.0.zip` & `animetop-extension-firefox-v2.5.0.zip`.

## [v1.26.4] — 2026-12-26 (CI I/O & LFS Slim Pack)

### Infrastructure & Asset Optimization
- **Git LFS WebP Migration (`public/posters/`: `582.9 MB` JPG → `171.8 MB` WebP, `−411.1 MB` / `−70.5%`!):**
  - Migrated all `3 707` active `public/posters/*.jpg` posters to committed `public/posters/*.webp` (reusing `.astro/webp_cache/`, `quality=82, method=4`), updated `.gitattributes` to track `public/posters/*.webp` in Git LFS (keeping `*.jpg` rule for historical commits), and rewrote `250/280` JSON files (`data/posters_cache.json`, `data/collections/`, `data/candidates/`, `public/data/`, `public/animetop_export.json`).
  - Simplified `scripts/optimize_dist_posters.py` to hardlink committed `.webp` straight into `dist/posters/` (zero re-encoding, zero SHA-256 scan of 583 MB, retains `.jpg` fallback).
  - Updated `src/animetop/core/enricher_helpers.py`, `scripts/build_all_collections.py`, `scripts/collections_builder/index_builder.py`, and `scripts/fetch_year_candidates.py` to prefer/save `.webp` directly (with `.jpg` fallback for legacy archive files).
- **Zero-Cache CI/E2E & Parallel `e2e.yml`:**
  - Added `OG_SMOKE=1` mode to `scripts/generate_og_cards.py` (generates only the 4 section banners + `820.jpg` in `<0.5s` for CI/E2E smoke checks; `pages.yml` still generates all `4 485` production OG cards).
  - `.github/workflows/ci.yml`: removed `actions/cache` (`−417.6 MB` transfer/run) and enabled `OG_SMOKE: '1'`.
  - `.github/workflows/pages.yml`: dropped `.astro/webp_cache` from `actions/cache` (`−173.3 MB`), keeping only `.astro/og_cache`.
  - `.github/workflows/e2e.yml`: split sequential single job into **2 parallel jobs** (`subpath-qa` with `SKIP_OG: '1'` and `e2e-and-audits` with `OG_SMOKE: '1'`), removing all `actions/cache` transfer (`−417.6 MB`).

## [v1.26.3] — 2026-12-26 (Tier-3 Speedup Pack)

### Performance & Exactness
- **Kemeny-Young `O(j-i)` Incremental Swaps (`build_all_collections.py`: `397.6s → 36.98s`, `10.75×` faster!):**
  - `src/animetop/core/kemeny_young.py`: profiled `enrich_dataset()` with `cProfile` (`90.0%` / `27.99s` of `31.19s` on `2026-summer` spent in `62.5M` `dict.get()` calls inside `compute_kemeny_score()`!). Replaced full `O(N²)` rescoring on each bounded swap (`j < i + 5`) with a dense 2D matrix and exact `O(j-i) ≤ 4` incremental delta (exact IEEE-754 half-point arithmetic, verified `inc == dense_exact` across `2026-summer`, `all-time`, `2014`, `2017`, `2025`).
  - Also fixed a rare asymmetric tie-epsilon quirk (`>` vs `abs < 1e-4`) in both `_build_dense_preference_matrix` and `build_pairwise_preference_matrix` (`0.0000` `cqi_rank`/`rank` drift across all 83 collections; only 4 collections shifted `kemeny_rank` by 1–3 slots).
- **Faster Astro SSR (`10 292` routes: `41.55s → 26.51s`, `1.57×` faster!) & Dev Flags:**
  - New `src/utils/animeSimilar.ts`: bitmask `Uint32Array` genre Jaccard + flat 5D scalar cosine + inline Top-6 selection + shared `globalThis` RU/EN memo (eliminates redundant scans/sorts across `7 408` `/anime/` & `/en/anime/` pages).
  - Hardlinks (`os.link` with `shutil.copy2` fallback) in `scripts/optimize_dist_posters.py` and `scripts/generate_og_cards.py` for instant warm-cache materialization.
  - Added optional `ASTRO_MINIMAL=1` (Top-200 anime + Top-100 Reading; `1 930` pages, `5.19s` route gen / `13.30s` Vite+routes) and `SKIP_OG=1` flags for fast local UI iteration and intermediate CI subpath checks.
- **Faster CI Workflows & Audits:**
  - `.github/workflows/e2e.yml`: set `SKIP_OG: '1'` on the throwaway `/animetop/` subpath check build and replaced 4× `npx --yes lighthouse` calls with one `npm install -g lighthouse --no-audit --no-fund`.
  - `.github/workflows/ci.yml`: switched non-E2E `pytest` to `pytest -n auto -q`.
  - `scripts/run_all_audits.py`: Longest-Processing-Time-First (LPT) ordering in Stage 1 (`28.9s` total uncontended).
  - `src/animetop/core/validation.py`: `orjson` fast loader for `full_aggregated_reviews.json` + chunked vectorized `scipy.stats.rankdata(..., axis=1)` in `_paired_bootstrap_ci`.
  - `scripts/run_shrinkage_audit.py`: hoisted NumPy arrays outside CV `k_grid` loops and parallelized the pair of bootstrap calls per fold.

## [v1.26.2] — 2026-12-26 (Tier-2 Speedup Pack)

### Performance (Zero Formula / Ranking / Data Changes)
- **Fast Astro Build (`5m33s` v1.26.0 / `4m36s` v1.26.1 → `1m04s` warm cache, `5.2×` faster!):**
  - `astro.config.mjs`: added `prepareFastPublicDir()` (`.astro/public_build/`, hardlinking everything in `public/` except raw Git LFS `public/posters/` `582.9 MB`) during `astro build` only (`pnpm run dev` and `astro check` keep `public/` untouched). `Collecting build info` dropped **`2m25s → 247ms` (`587×` faster!)**.
  - Extracted **`scripts/optimize_dist_posters.py`** (avoids Windows `ENAMETOOLONG` and keeps Python lintable): generates `dist/posters/*.webp` directly from `public/posters/*.jpg` + `.astro/webp_cache/` via `ThreadPoolExecutor(8)`, zero raw JPG copying/deletion.
  - Added `toWebp` mode to `resolvePosterUrl()` in `src/utils/imageFallback.js` and wired it into `Layout.astro`, `anime/[id].astro`, `en/anime/[id].astro`, `embed/[id].astro`, and `en/embed/[id].astro` so SSR pages emit `.webp` natively — cutting post-build rewriting from **`14 915` files → `99/143` targeted data/api/hub files (`104×` fewer files walked!)**.
  - Unified `src/pages/anime/[id].astro` with `en/anime/[id].astro` (reads `public/data/catalog_index.json` once instead of parsing all `83` collection JSONs / `47.2 MB`), replaced static ES imports of `anilist_staff_cache.json` and `absa_en_cache.json` with `globalThis`-cached `fs.readFileSync`, and switched `developers.astro` / `en/developers.astro` / `reading/[id].astro` / `en/reading/[id].astro` to `catalog_lite.json`.
- **Slim Static Embeds (`17 954 → 10 292` pages, `−7 662` micro-pages):**
  - Kept flagship static iframes for **Top-500 All-Time anime** (`embed/[id].astro`, `en/embed/[id].astro`, incl. `820`) and **Top-150 Reading** (`reading/embed/[id].astro`, `en/reading/embed/[id].astro`, incl. `31706`), while SVG badges remain generated for all `3 704` anime + `777` reading titles. Updated `developers.astro`, `en/developers.astro`, and `anime/[id].astro` / `en/anime/[id].astro` so non-Top-500 pages show only the SVG badge snippet (zero dead iframe URLs).
- **Compressed & Parallel OG Cards (`dist/og`: `353.8 MB → 241.0 MB`, `−32%`!):**
  - `scripts/generate_og_cards.py`: switched `1200×630` card JPEGs to `quality=58, optimize=True, progressive=True` (banners `q=72` progressive), bumped cache key with `"q": 58`, and parallelized cold rendering with `ThreadPoolExecutor(8)` + thread-local FreeType font cache.
- **Incremental Collection Builds & Honest Threading Benchmark:**
  - Added `--ids <id1,id2,...>` incremental mode to `scripts/build_all_collections.py` (**`20.4s`** for single-collection rebuild vs `~398s` full — **`19.5×` faster!**).
  - Full benchmark proved `ThreadPoolExecutor(8)` suffered CPython GIL contention on CPU-bound `enrich_dataset()` (`470.2s` vs `397.6s` sequential), so full builds reverted to clean sequential (`0.0000` ranking drift across all 83 collections).
- **Faster Vectorized Audits (`run_all_audits.py`: `46.3s → 29.3s`, `~29×` faster than `~850s` serial!):**
  - Chunked `scipy.stats.rankdata(..., axis=1)` + `ThreadPoolExecutor` across CV/slices in `scripts/run_shrinkage_audit.py` (`41.2s → 22.6s`), `scripts/run_signal_dilution_audit.py` (`32.4s → 13.2s`), `src/animetop/core/validation.py` (`run_oot_ablation.py` `34.8s → 24.5s`), `scripts/run_eb_vs_curator_audit.py` (`17.0s → 12.9s`), `scripts/run_affine_absa_cv.py` (`21.5s → 9.2s`), and `scripts/run_absa_weight_sweep.py` (`14.6s → 8.1s`). Verified exact matches on `shrinkage`, `signal_dilution`, `oot_ablation`, and `eb_vs_curator` (and benign `0.0001` tie-tolerance diff in the two ABSA CV bootstrap CIs).

## [v1.26.1] — 2026-12-26 (Speedup Pack)

### Performance (Zero Formula / Data / UI Changes)
- **Parallel Audit DAG & Vectorized Bootstrap (`~14.2 min` serial → `46.3s`, `18.4×` faster!):**
  - New **`scripts/run_all_audits.py`** running all 20 independent exports/audits/verifiers in a 3-stage `ThreadPoolExecutor` DAG (optional `--with-notebook`).
  - Replaced pure-Python `while`-loop `_rankdata` & `random.randrange` bootstrap loops with C/Cython `scipy.stats.rankdata` + `np.random.default_rng` in `src/animetop/core/validation_stats.py`, `src/animetop/core/validation.py`, `scripts/run_shrinkage_audit.py` (`325.1s → 41.2s`, `7.9×`), `scripts/run_oot_ablation.py` (`221.8s → 34.8s`, `6.4×`), `scripts/run_signal_dilution_audit.py` (`175.3s → 32.4s`, `5.4×`), and `scripts/run_eb_vs_curator_audit.py` (`91.1s → 17.0s`, `5.4×`).
- **Faster Astro Build (`5m33s → 4m32s`, `−57s`):**
  - Replaced the 3,704-branch regex alternation `ids_pat` inside `astro.config.mjs` `optimizeDistAssets()` with a single-pass `set`-lookup regex while skipping `posters/`, `og/`, and `posters_reading/` directories (`17 954` pages, `330 740` links, `0` broken).
- **Network Keep-Alive, GraphQL Batching & Fail-Fast Retries:**
  - `scripts/fetch_filmarks_cache.py`: persistent `requests.Session()` keep-alive, `_polite_wait(delay)` (`delay - elapsed` between starts, eliminating double sleeps), `timeout=12`, and skips `_fetch_detail_votes` for URLs already held in `known_urls`.
  - `scripts/fetch_missing_reviews_anilist.py`: persistent `requests.Session()` keep-alive and larger GraphQL alias batches (`4 → 10` titles/request).
  - `scripts/fetch_reading_catalog.py`: added `--only-slice <name>` and incremental `reading_raw_cache.json` persistence after every slice.
  - `scripts/build_all_collections.py`: switched `ProcessPoolExecutor(4)` → `ThreadPoolExecutor(min(8, cpu))` so read-only caches stay shared in RAM on Windows.
  - `scripts/build_absa_llm_cache.py`: tightened retry budget (`attempt >= 2` on `5xx`/network, `429` cap `30s`) for fast fail-fast.
- **Parallel Tests:** `pytest -n auto -q` cut test time `91.0s → 43.6s` (`2.1×` faster).

## [v1.26.0] — 2026-12-26

### Added & Changed
- **Deepened `1990–1999` Classic Era (`83` Collections `1960–2026`, `3 704` Unique Anime, `5 095` Slots!):**
  - Expanded **`1990–1999`** up to `70`/year (`+293` unique anime, crossing **`5 000+` total slots!**): `1999: 43→70`, `1998: 42→70`, `1997: 31→64`, `1996: 36→70`, `1995: 37→70`, `1994: 34→62`, `1993: 27→52`, `1992: 17→46`, `1991: 21→48`, `1990: 15→43` (`12/12` missing posters fetched locally, `0` violations in `verify_all_requirements.py`).
  - Backfilled **`fix_rounded_mal_scores.py`** (`1990–1999`: **`+286`** exact 2-decimal MAL scores & RU), **`fix_unknown_studios.py`** (`34/41` + `69/78` resolved → only **`9`** `Unknown` studios left across `3 704` anime = **`99.8%` studio coverage!**), `anilist_tags_cache: 4 236 (+297)`, `anilist_staff_cache: 3 829 (+331, directors=2 974, composers=2 377)`.
  - Excluded build-time-only **`catalog_index.json` (`10.14 MB`!)** from deployed `dist/data/` in `astro.config.mjs` (and removed dead fallback in `App.svelte`/`GlobalCatalogView.svelte`), guarded by `test_astro_build.py`.
- **Cross-Platform Surges (`Bangumi 3 080+`, `Filmarks 2 099` cache!) & All-Time ABSA Records (`ICC = 0.7316`, `ABSA v2 ρ = +0.5558`):**
  - **Bangumi (`+238`):** `2 974 → 3 212/3 703` (`votes_bangumi>0: 2 847 → 3 080`, first time `3 000+`!).
  - **Filmarks (`+156` net, `0` duplicate URLs):** `1 943 → 2 099/3 619` (`78` dupes auto-dropped, `votes_filmarks>0: 1 714 → 1 847`); **AniDB:** `1 381` active (single polite probe returned `500: banned`, stopped immediately).
  - **`obs_platforms={2: 424, 3: 1 031, 4: 1 378, 5: 871}`**, **`conf: high 908 / medium 1 650 / low 1 146`**, **`RU: 3 614/3 704 (97.6%)`**, **`tags: 3 577/3 704 (96.6%)`**, **`why_loved / why_loved_en: 1 940/1 940 (100.0%)`**.
  - **Blind 2M ABSA (`+116` AniList reviews across `92` classic 1990s titles; Qwen `2 044`, Gemini `2 024`, ensemble `1 764`, EN `1 965`, active dual `1 697`):** confirmed ALL `1 955` eligible anime are audited by both models (`191` honest Gemini-all-null in the `219` Qwen-only cohort).
    - **Inter-model (`n=1 696`):** **`ρ = 0.7454`**, **`r = 0.7625`**, **`ICC(2,1) = 0.7316`**, **`MAE = 0.649`**, **`aligned MAE = 0.6366`**, **`bias = -0.367`**.
    - **ABSA v2:** **`ρ vs rev_adj = +0.5558`** vs `MAL +0.3588` *(new all-time high!)*.
    - **5-Year Survival (`N=696`):** **`rev_adj ρ = +0.5740`** vs `MAL +0.5548`.
    - **3-Platform Holdout (`N=486`):** **`West+Rev vs West Δρ=+0.0592 (P=1.000 ★)`**, **`MAL+Rev vs MAL Δρ=+0.0444 (P=1.000 ★)`**.
    - **Signal Dilution (`N=3 280`):** **`High (n=908) +0.0232 P=1.0 ★`**, **`3/3 East (n=871) +0.0178 P=0.9995 ★`**, **`150K–400K (n=359) +0.0356 P=1.0 ★`**.
    - **EB Shrinkage (`N=3 280`):** `eb_2d_log_neff +0.0016` vs West / `+0.0035` vs Flat (`P=1.000 ★`); **EB vs Curator (`N=3 704`):** `Δρ=+0.0034 (P=1.0)`, overlap `87/100`; **Affine CV:** `KEEP_MEAN_SHIFT_EQUIVALENT`; **Pareto `wG`:** `KEEP_BALANCED_50_50_LOW_LEAK`.
- **Reading Edition Major Leap (`632 → 777` Titles, `390` ABSA, `251` Creators, `100%` Local Covers!):**
  - Expanded `scripts/fetch_reading_catalog.py` (`classic_1990s_manga` + widened slices) → **`777` titles** (`manga: 305`, `light_novel: 150`, `manhwa: 150`, `manhua: 120`, `web_novel: 52`; **`multi_platform: 716 (92.1%)`**, **`linked_anime: 290 (+49)`**, **`Bangumi: 499 (+74)`**, **`MangaDex: 449 (+92)`**, **`Shikimori/RU: 554 (+104)`**). Closed both missing covers (`33285` *Holyland*, `30057` *Hana-Kimi*) → **`777/777 = 100.0%` local covers!**
  - Fetched **`+129` real AniList reviews** across `56` titles (`725` keys) and grew blind **Reading ABSA `334 → 390` (`387/390 = 99.2%` dual-model**, `3` deterministic Gemini HTTP `400`s kept Qwen-only; `390/390` EN; `paired=163`). **`drop_rho = -0.3160 (n=742)`**, **`adapt_rho = +0.5257 (n=290, +0.0660 jump!, mean Δ = -0.209)`**.
  - Fixed literal `class="... {expr}"` Tailwind badge interpolation bug in `reading/[id].astro` & `en/reading/[id].astro` (`class={`...`}`).
  - New **Reading Authors & Artists Hub** (`/reading/creators/` & `/en/reading/creators/`, `fetch_reading_authors_anilist.py` + `ReadingCreatorsHub.svelte`, **`725/777` titled, `251` creators, `166` with `≥2` works**), **`/reading/embed/[id]/` & `/en/reading/embed/[id]/`**, and **`?a=&b=` permalink sharing** in `ReadingComparePanel.svelte`.
- **2026 Retro, EB Adaptation Paradox + Regression-to-Mean, Winter 2027 `Top Movers`, Extension `v2.4.0` & Refactoring:**
  - New **`build_2026_retro_report.py`** (`100` titles, `avg CQI=7.921 vs MAL=8.084`, refreshed `50/50` Fall 2026 entries) + **`Retro2026Panel.svelte`** on `/insights/#2026-retro` & `/en/insights/#2026-retro`.
  - Upgraded **`build_adaptation_paradox_report.py`** + **`AdaptationParadoxPanel.svelte`** with **Empirical Bayes shrinkage (`k=3.0 → μ=-0.209`, `290` pairs, `37` studios, `32` directors)**: top EB studios `Shaft (−0.021, n=21)`, `Studio Pierrot (−0.021, n=11)`, `david production (−0.042, n=4)`; top directors `Akiyuki Shinbou (−0.021, n=21)`, `Kenji Kodama (−0.029, n=2)`, `Morio Asaka (−0.061, n=3)`; **Regression-to-the-Mean check** (`ρ=+0.0706`; `≥8.50: −0.256`, `8.00–8.49: −0.192`, `<8.00: −0.331`).
  - Added **`Top Movers vs t0`** live block in `Winter2027Tracker.svelte` (auto-activates from `data/winter_2027_live_snapshot.json`; frozen `t0`/`v2_t0` untouched).
  - Mirrored **`/api/v1/retro-2026.json`**, **`/api/v1/reading-creators.json`**, and **`/api/v1/winter-2027-lookup.json`** in `astro.config.mjs`.
  - Shipped **Extension & Userscript `v2.4.0`** (`SCHEMA_VERSION = 13`): **Winter 2027 `t0 → v2` forecast badge** on tracked MAL/AniList/Shikimori shows, updated `popup.html` (fixed stale `v1.8` → `v2.4` + Reading/Winter 2027/Roulette/Retro links), updated `CHROMEWEBSTORE.md`, regenerated `docs/store/*.png` (`EXT v2.4`).
  - Extracted **`src/utils/appRankHelpers.js`** from `App.svelte`, added `tests/frontend/v126_features.test.mjs` (**`47/47`** frontend tests green), and re-executed `notebooks/reproduce_honest_cqi.ipynb` on `3 704`-row `catalog.parquet`.

## [v1.25.0] — 2026-12-26

### Added & Changed
- **Deepened `2000–2003` Era (`83` Collections `1960–2026`, `3 411` Unique Titles, `4 803` Slots):**
  - Expanded **`2000–2003`** up to `100`/year via `fetch_year_candidates.py --min-pop 1500 --use-start-date --merge-existing` (`+101` titles: `2000-year: 54→88` `#1 Hajime no Ippo 7.564`, `2001-year: 66→100` `#1 Spirited Away 7.571`, `2002-year: 83→100` `#1 Princess Tutu 7.680`, `2003-year: 84→100` `#1 Kino's Journey 7.654`; `20` unused posters archived to `data/posters_archive/` → `3 414` active, `0` violations in `verify_all_requirements.py`).
  - Backfilled **`fix_unknown_studios.py`** (`64/73` pre-existing classic unknowns patched, `73 → 9`; new `2000–2003` wave left `41` minor unknowns for a future sweep) and closed the last **`2`** empty `why_loved_en` entries (`2414`, `2286`) → **`1 850/1 850 = 100.0%` English summary coverage!**
  - Updated `DECADES` in `src/pages/insights.astro` & `src/pages/en/insights.astro` from `1970–1989` to **`1960–1989`** so all `56` classic 1960s pioneer titles appear in the decade trajectory chart (and fixed RU metadata typo).
- **Cross-Platform Coverage & New Scientific Records (`ρ = 0.7406`, `ICC = 0.7174`, `ABSA v2 ρ = +0.5446`):**
  - **`fix_rounded_mal_scores.py` (`2000–2003`):** `+114` exact 2-decimal MAL scores & RU titles (`RU: 3 330/3 411 = 97.6%`, `tags: 3 308/3 411 = 97.0%`, `anilist_tags_cache: 3 939`, `anilist_staff_cache: 3 532`, `staff_search: 1 306`, `franchises_index: 231`).
  - **Bangumi (`+60`):** `2 914 → 2 974/3 411` (`votes_bangumi>0: 2 795 → 2 847`); **Filmarks (`+62` matched, `11` dupes dropped, `0` duplicate URLs):** `1 892 → 1 943/3 246` (`votes_filmarks>0: 1 675 → 1 714`); **AniDB:** `1 381` active (polite single probe returned `500: banned` → aborted immediately with zero retries).
  - **`obs_platforms={2: 381, 3: 886, 4: 1 284, 5: 860}`**, **`conf: high 895 / medium 1 533 / low 983`**, **`rating_timeline_cache: 9 038` (`5 596` with `≥2` years)**.
  - **Blind 2M ABSA (`+80` AniList reviews across `57` titles; Qwen `1 952`, Gemini `1 932`, ensemble `1 719`, EN `1 875`, active dual `1 651`):**
    - **Inter-model / Disagreement (`n=1 651`):** **`ρ = 0.7406`** *(first time >0.74!)*, **`ICC(2,1) = 0.7174`**, **`raw MAE = 0.6521`**, **`aligned MAE = 0.6369`**, **`bias = -0.376`**.
    - **ABSA v2 (`n=1 828`):** **`ρ vs rev_adj = +0.5446`** vs `MAL +0.3345`.
    - **Signal Dilution (`N=3 030`):** **`High (n=895) +0.0252 P=1.0 ★`**, **`3/3 East (n=860) +0.0189 P=1.0 ★`** *(climbed `0.0097 → 0.0176 → 0.0189`!)*, **`150K–400K (n=359) +0.0360 P=1.0 ★`**.
    - **3-Platform Holdout (`N=486`):** **`West+Rev = 0.5659`** vs `West 0.5063` (**`Δρ=+0.0596, P=1.000 ★`**), **`MAL+Rev = 0.5923`** vs `MAL 0.5475` (**`Δρ=+0.0448, P=1.000 ★`**).
    - **5-Year Survival (`N=707`):** **`rev_adj ρ = +0.5702`** vs `MAL +0.5605`; **EB Shrinkage (`N=3 030`):** `eb_2d_log_neff` **`+0.0020`** vs West / **`+0.0039`** vs Flat `P=1.000 ★` (`eb_3d_age_volume +0.0020 / +0.0038 P=0.999 ★`); **EB vs Curator (`N=3 411`):** `Δρ=+0.0036 (P=0.9995)`, Top-100 overlap `87/100`, niche `53→44`.
    - **Pareto `wG` Sweep (`n=1 651`):** `KEEP_BALANCED_50_50_LOW_LEAK`; **Affine CV:** `KEEP_MEAN_SHIFT_EQUIVALENT`.
- **Reading Era Evolution, 3-Click Roulette, Live Lab Sliders & Winter 2027 Scatter:**
  - New **`scripts/build_reading_era_evolution.py`** → `public/data/reading_era_evolution_report.json` (`6` eras, `6` peaks: `Anime 2010–14 (8.01)`, `Manga 2010–14 (8.55)`, `Light Novel 2000s (8.48)`, `Manhwa 2015–19 (8.27)`, `Manhua 2010–14 (7.75)`, `Web Novel 2020–26 (8.29)`) + **`ReadingEraChart.svelte`** and **`ReadingRouletteWidget.svelte`** (`391` unadapted gems) on `/reading/` & `/en/reading/`.
  - New **`LabInteractiveSliders.svelte`** (live `wG` & `EB k` sliders) in `LabInsightsPanels.svelte` and interactive **`t0` vs `v2_t0` Disagreement Scatter SVG** in `Winter2027Tracker.svelte`.
  - Added Winter 2027 live snapshot block in `scripts/generate_pr_summary.py` and mocked `week2` collector test (`test_winter_2027_live_collector_mock`) in `tests/test_winter_2027_readiness.py` (frozen `t0`/`v2_t0` untouched).
- **Static API v1 Mirrors, Store Assets & Refactoring:**
  - Mirrored **`/api/v1/reading-lite.json`** and **`/api/v1/adaptation-paradox.json`** in `astro.config.mjs` (`index.json` + `openapi.json`) and added 3 quick-query presets + `yearMin=1960` in `ApiExplorer.svelte`.
  - Updated `scripts/generate_store_assets.py` (dynamic extension badge `HONEST CQI • EXT v2.3` replacing hardcoded `v1.9`, widened & centered marquee button) and regenerated `docs/store/*.png`.
  - Extracted **`GlobalCatalogWizard.svelte`** (`−76` lines in `GlobalCatalogView.svelte`, `'1970–2026'` → `'1960–2026'`), bumped `exportCard.js` / `sw.js` / `pyproject.toml` / `package.json` to `1.25.0`, added `tests/frontend/v125_features.test.mjs` (`44/44` frontend tests green), and re-executed `notebooks/reproduce_honest_cqi.ipynb` on `3 411`-row `catalog.parquet`.

## [v1.24.0] — 2026-12-25

### Added & Changed
- **67-Year Complete Anime Archive (`1960–2026`, `83` Collections, `3 310` Unique Titles, `4 702` Slots):**
  - Opened **1960–1969** (`56` classic pioneer titles, `56/56` local posters: `1969` `#1 Puss 'n Boots`, `1968` `#1 Sabu & Ichi`, `1967` `#1 Speed Racer`, `1966` `#1 Mahoutsukai Sally`, `1965` `#1 Kimba the White Lion`, `1964` `#1 Uproar in Heaven`, `1963` `#1 Astro Boy`, `1962` `#1 Tales of the Street Corner`, `1961` `#1 Anju to Zushioumaru`, `1960` `#1 Alakazam the Great`).
  - Deepened **`1970–1979` (`28 → 78`, `+50`)** and **`1980–1989` (`134 → 258`, `+124`)** via new `--min-pop` / `--use-start-date` / `--merge-existing` flags in `scripts/fetch_year_candidates.py` (all 4 missing classic posters downloaded locally).
  - Updated `specs.py`, `specs_data.py`, `build_all_collections.py` (`era-classic: 1960–1999`), `build_era_evolution_report.py` (**`1960–2026`, `67` years, `14` 5y buckets**), `run_shrinkage_audit.py`, `verify_all_requirements.py`, `test_all_collections.py`, and `frontend.test.mjs`.
  - Fixed `unknown_studio` for `501` (*Doraemon 1973* → `Nippon TV Douga`) and `33672` (*Doraemon Movie 37* → `Shin-Ei Animation`) from Shikimori API. *(Note: `73` newly imported 1960s–1980s entries still await `fix_unknown_studios.py` backfill; `2` classics lack `why_loved_en`.)*
- **Historic Cross-Platform Coverage Surge (`5/5`: `720 → 860`, `AniDB +301`, `Filmarks +210` net, `Bangumi +115`):**
  - **AniDB came back online!** Two polite waves (`delay=2.5s`, immediate stop on `500: banned` at Wave 2 `[111/250]`) added **`+301` permanent AniDB ratings** (`votes_anidb>0: 1 079 → 1 381` in `catalog.parquet`!).
  - **Filmarks `2000–2004` (`+125`, `7` dupes dropped), `1995–1999` (`+19`), and `1960–1989` (`+83`, `10` dupes dropped)** → **`1 682 → 1 892/3 145` (`+210` net, `0` duplicate URLs)**, **`votes_filmarks>0: 1 501 → 1 675`!**
  - **Bangumi `1960–1989`**: **`2 799 → 2 914/3 310` (`+115` new classic scores, `votes_bangumi>0: 2 680 → 2 795`)**; **`fix_rounded_mal_scores.py`**: **`+226`** exact 2-decimal MAL scores & RU titles across `1960–1989` (`RU: 3 227/3 310 = 97.5%`, `tags: 3 218/3 310 = 97.2%`, `staff_cache: 3 418`).
  - **`obs_platforms={2: 346, 3: 843, 4: 1 261, 5: 860}`** (`4/5: 1 095 → 1 261`, **`5/5: 720 → 860`!**), **`conf: high 893 (+69) / medium 1 501 (+137) / low 916`**.
- **All-Time Scientific & ABSA Records (`Reading 334/334 100% Dual-Model!`, `ICC=0.7080`, `ABSA v2 ρ=+0.5394`):**
  - **Anime ABSA (`+52` classic reviews across `47` titles):** Qwen `1 895`, Gemini `1 875` (`58/58` zero errors!), ensemble `1 679`, EN `1 827` (`3` placeholder strings normalized to dict schema).
  - **Inter-model (`n=1 611`):** **`ρ = 0.7340`**, **`ICC(2,1) = 0.7080`**, **`raw MAE = 0.6572`**, **`aligned MAE = 0.6385`**, **`bias = -0.387`**.
  - **ABSA v2 (`n=1 781`):** **`ρ vs rev_adj = +0.5394`** vs `MAL +0.3241`.
  - **Signal Dilution (`N=2 964`):** **`High (n=893) +0.0243 P=1.0 ★`**, **`3/3 East (n=860!) +0.0176 P=1.0 ★`** *(effect nearly doubled vs `+0.0097` in v1.23!)*, **`150K–400K +0.0360 P=1.0 ★`**.
  - **EB Shrinkage (`N=2 964`):** `eb_2d_log_neff` `+0.0021` vs West / `+0.0041` vs Flat `P=1.000 ★`; `eb_3d_age_volume` `+0.0019` / `+0.0039` `P=1.000 ★`; `EB vs Curator (N=3 310): Δρ=+0.0038 P=0.9995, overlap 88/100`.
  - **Leakage-guarded `wG` Weight Sweep (`n=1 611`):** upgraded `scripts/run_absa_weight_sweep.py` with paired balanced bootstrap & `mal_leakage_delta_vs_w50` → **`KEEP_BALANCED_50_50_LOW_LEAK`** (`Δbal=+0.0060 [0.0001, 0.0115]` comes with **`ΔMAL leak = +0.0374`**, `0.1928 → 0.2302`); surfaced in `LabInsightsPanels.svelte`.
  - **Reading Edition (`632` titles):** closed all remaining `16/16` Gemini audits → **`334/334` = `100.0%` FULL blind dual-model (`0` single-model!)**, `drop_rho=-0.2974 (n=597)`, `adapt_rho=+0.4597 (n=241)`.
- **Directors Adaptation Paradox, Winter 2027 Live Collector, `reading_lite.json`, DNA v2, Extension `v2.3.0` & Refactoring:**
  - Extended `build_adaptation_paradox_report.py` + `AdaptationParadoxPanel.svelte` with **22 directors (`≥2` pairs)** (`Naokatsu Tsuda +0.144`, `Morio Asaka −0.003`, `Takahiro Oomori −0.020` vs `Masayuki Kojima −0.754`, `Mitsuru Hongou −0.721`, `Shinji Takamatsu −0.667`) + Studios/Directors toggle.
  - Added read-only **`scripts/fetch_winter_2027_live.py`** (`--dry-run` verified: `40/40` AniList, `38/40` Shikimori) and wired into `.github/workflows/refresh-data.yml` (freezes `t0`/`v2_t0` untouched).
  - Emitted **`public/data/reading_lite.json` (`502.6 KB` vs `955.2 KB`, `−47.4%`)** and switched `ReadingCatalogView.svelte`, `reading.astro`, and `en/reading.astro` to it.
  - Added **Adaptation Paradox mini-verdict** (`↑ Anime +X` / `↓ Source +X · studio`) on `/anime/[id]/` & `/en/anime/[id]/`.
  - Upgraded **`profileBackup.js` (`animetop_profile_v2` incl. `readingList`)**, **`AnimeDnaPanel.svelte`**, and `exportCard.js` (`v1.24` PNG `1200×630` with Reading DNA stats).
  - Shipped **Extension & Userscript `v2.3.0`** (`SCHEMA_VERSION = 12`): **inline `R-CQI` chips** on manga/LN browse grids (`MAL`, `AniList`, `Shikimori`, `MangaDex`) + **`Copy MD Badge`** button on page cards.
  - Extracted **`GlobalCatalogRadar.svelte`** (`−80` lines in `GlobalCatalogView.svelte`) and **`AppStatusBanners.svelte`** (`−41` lines in `App.svelte`); added `tests/frontend/v124_features.test.mjs` (`42/42` frontend tests green); re-executed `notebooks/reproduce_honest_cqi.ipynb` on `3 310`-row `catalog.parquet`.

## [v1.23.0] — 2026-12-25

### Added & Changed
- **Reading Edition Expanded (`519 → 632` Titles, `+113` Classic Pre-2006 Manga & WNs):**
  - Expanded `scripts/fetch_reading_catalog.py` with `classic_manga_jp` (`startDate_lesser: 20060101`), `manga_jp: 180`, and `web_novel: 110` → **`632` titles** (`manga: 242`, `light_novel: 120`, `manhwa: 121`, `manhua: 95`, `web_novel: 54`, `578` multi-platform, `425` Bangumi, `357` MangaDex, `450` Shikimori/RU, `577/578` local covers, **`241` linked anime adaptations**).
  - Fetched **`+288` real AniList reviews** across `90` new titles (`578` keys cached) and grew blind **Reading ABSA `244 → 334`** (`318` dual-model + `16` honestly Qwen-only where Gemini returned HTTP `400`/SSL EOF; `334` `why_loved_en`).
  - **Reading Validation & Gap Audits (`n=632`):** `drop_rho = -0.2974 (n=597)`, `adapt_rho = +0.4597 (n=241, mean Δ = -0.240)`; within-corpus z-scored deltas (`paired=147`, raw cross-corpus shift `-0.942`): **`plot z=+0.243 (89A/47S)`**, **`characters z=+0.199 (85A/49S)`**, **`animation/art z=+0.033 (39A/31S)`**, **`pacing z=+0.021 (56A/50S)`**.
- **Filmarks Backfill (`1 501` Active Votes!) & Coverage Gains (`73` Collections, `3 080` Titles, `4 472` Slots):**
  - Backfilled **Filmarks `2005–2009` (`+43` matched, `17` dupes dropped)** and **`2015–2019` (`+30` matched, `4` dupes dropped)** → **`1 630 → 1 682/2 761 (+52 net, 0 duplicate URLs)`** (`votes_filmarks>0: 1 458 → 1 501` in `catalog.parquet`, first time 1 500+!).
  - **`obs_platforms={2: 286, 3: 979, 4: 1 095, 5: 720}`** (`4/5: 1 069 → 1 095`, `5/5: 720`), **`conf: high 824 / medium 1 364 / low 892`** (`low` dropped `911 → 892` below 900!), `Bangumi votes>0: 2 680`, `AniDB: 1 079`, `RU: 3 001 (97.4%)`, `tags: 3 000 (97.4%)`, `0` violations (`verify_all_requirements.py`).
  - Re-ran full audit suite (`N=2 794`): **Inter-model (`n=1 571`): `ρ = 0.7306`, `raw MAE = 0.6579`, `aligned MAE = 0.6374`, `bias = -0.3975`**; **ABSA v2 (`n=1 736`): `ρ vs rev_adj = +0.5337`** vs `MAL +0.3153`; **EB vs Curator (`N=3 080`): `Δρ=+0.0045 (P=0.9995), overlap 89/100`**; **Signal Dilution (`N=2 794`): `High +0.0232 P=1.0 ★`, `3/3 East +0.0097 P=0.971 ★`, `150K–400K +0.0381 P=1.0 ★`**; re-executed `notebooks/reproduce_honest_cqi.ipynb`.
- **Adaptation Paradox, 7-Method EB CI Chart, API Explorer & Winter 2027 Countdown:**
  - New `scripts/build_adaptation_paradox_report.py` (`adaptation_paradox_report.json`, **`241` pairs, `32` studios with `≥2` pairs**: best adapters `ufotable +0.041`, `david production +0.024`, `Tokyo Movie Shinsha +0.014`; strongest sources `LIDENFILMS −0.593`, `Kinema Citrus −0.509`, `Ajiado −0.505`) + **`AdaptationParadoxPanel.svelte`** on `/reading/` & `/en/reading/`.
  - Fixed `eb_3d_age_volume` omission in `scripts/run_shrinkage_audit.py` (**now all 7 methods reported**, `N=2 794`: `eb_2d_log_neff` `+0.0027` vs West / `+0.0047` vs Flat `P=1.000 ★`, `eb_3d_age_volume` `+0.0025` / `+0.0046` `P=1.000 ★`) + added **7-method 95% Bootstrap CI SVG chart** in `LabInsightsPanels.svelte`.
  - New **`ApiExplorer.svelte`** on `/developers/` & `/en/developers/` (live in-browser query builder for Anime & Reading with copyable `cURL+jq` / `pandas` snippets) and live **`T−Xd` countdown (`2027-01-15`)** in `Winter2027Tracker.svelte`.
- **Perf Slimming (`19.2 KB` vs `332.6 KB`), Extension `v2.2.0` & Refactoring:**
  - Emitted slim **`public/data/anime_to_reading.json` (`19.2 KB`, ~20× smaller than `reading_lookup.json`)** in `scripts/generate_svg_badges.py` and switched `LeaderboardTable.svelte` to it for faster `/` & `/en/` loads.
  - Shipped **Extension & Userscript `v2.2.0`** (`SCHEMA_VERSION = 11`, `lookup.json` now includes `y` year field, fixed `e.cqi` decade-percentile lookup in `extension/content.js` & mirrored **Era Percentile** + **`→ Compare with Source`** in `extension/animetop-honest-cqi.user.js`, bumped `CHROMEWEBSTORE.md` & tests).
  - Extracted **`src/components/VersusSharedPanel.svelte`** from `src/components/VersusArena.svelte` (`−62` lines) and added `tests/frontend/v123_features.test.mjs` (`39/39` frontend tests green).

## [v1.22.0] — 2026-12-25

### Added & Changed
- **57-Year Complete Anime Archive (`1970–2026`, `73` Collections, `3 080` Unique Titles, `4 472` Slots):**
  - Added 10 classic 1970s annual collections (`28/28` local posters, `28/28` exact Shikimori MAL scores, `+26` RU, `+25/26` Bangumi `type=2`, `+20/26` Filmarks `0` dupes, `+26` tags, `+60` staff, `+53` real AniList reviews across `21/26` titles, `21/21` blind Qwen ABSA): **`1979-year` (`6`, `#1 Lady Oscar: The Rose of Versailles 8.805`)**, **`1978-year` (`6`, `#1 Treasure Island 8.594`)**, **`1977-year` (`3`, `#1 Lupin the 3rd Part 2 8.429`)**, **`1976-year` (`2`, `#1 3000 Leagues in Search of Mother 8.329`)**, **`1975-year` (`1`, `#1 UFO Robo Grendizer 7.755`)**, **`1974-year` (`3`, `#1 Heidi, Girl of the Alps 8.462`)**, **`1973-year` (`3`, `#1 Doraemon 8.020`)**, **`1972-year` (`2`, `#1 Mazinger Z 7.736`)**, **`1971-year` (`1`, `#1 Lupin the 3rd 8.373`)**, **`1970-year` (`1`, `#1 Tomorrow's Joe 8.853`)**.
  - **Targeted Backfills:** **Filmarks `2010–2014` (`+69` matched, `25` dupes removed) + `1970–1979` (`+20` matched, `0` dupes) → `1 566 → 1 630/2 665 (+64 net, 0 dupes)`**; **Bangumi `2 766 → 2 799/3 080 (+33)`** (`votes_bangumi>0: 2 680`, `votes_filmarks>0: 1 458`, `votes_anidb>0: 1 079`); **`RU: 3 001/3 080 (97.4%)`**, **`tags_top: 3 000/3 080 (97.4%)`**, **`4/5` platforms `1 008 → 1 069`**, **`2`-platform `297 → 288`**, **`low` conf `923 → 911` even with `+27` new titles!**
  - **All-Time Scientific Records:** **Inter-model (`n=1 571`): `ρ = 0.7306`, `ICC(2,1) = 0.7033`, `raw MAE = 0.6579`, `aligned MAE = 0.6374`, `bias = -0.398`** (`1 640` dual ensemble, `1 755` `why_loved`, `1 752` EN = `99.8%`, `25/25` translated via Groq fallback after Google returned `400: User location is not supported` on 15 new 1970s Gemini audit calls); **ABSA v2 (`n=1 737`): `ρ vs rev_adj = +0.5337`** vs `MAL +0.3152`; **5-Yr Survival (`N=715`): `rev_adj ρ = +0.5632`**; **Reading Validation (`n=519`): `adapt_rho = +0.5331` (`mean Δ = -0.285`)**, `drop_rho = -0.3465`; **Signal Dilution (`N=2 792`): `High +0.0238 P=1.0 ★`, `3/3 East +0.0101 P=0.9685 ★`, `150K–400K +0.0383 P=1.0 ★`**; **2D EB-Shrink (`N=2 792`): vs Flat `+0.0049 (P=1.000 ★)`**; **EB vs Curator (`N=3 080`): `Δρ=+0.0047 P=1.0, overlap 89/100`**.
- **57-Year Evolution Chart, Z-Normalized `Source vs Anime`, Adaptive 3D EB:**
  - New `scripts/build_era_evolution_report.py` (`era_evolution_report.json`, `27.4 KB`) + interactive `EraEvolutionChart.svelte` on `/insights/` & `/en/insights/` (5-year / per-year toggle across `MAL vs CQI`, `East−West z`, `Coverage %`, `Avg Eps`).
  - Upgraded `scripts/run_reading_absa_gap_audit.py` + `SourceVsAnimeHub.svelte` with **within-corpus z-scored deltas** (`paired=108`, raw positivity shift `-0.97` vs unconfounded **`plot z=+0.178 (64A/38S)`**, **`animation/art z=+0.128 (31A/21S)`**, **`characters z=+0.123 (60A/41S)`**, **`pacing z=+0.009 (44A/37S)`**).
  - Added 3D age+volume EB shrinkage candidate (`eb_3d_age_volume`) to `scripts/run_shrinkage_audit.py`.
- **Payload Slimming (`catalog_lite.json` `−505 KB`!), UX & Refactoring:**
  - Compact wire encoding (`ps/pv/ct/ft/cultural_lite.zs/packed tl`) in `scripts/collections_builder/index_builder.py` + backward-compatible `src/utils/catalogLite.js` wired into all 8 consumers: **`catalog_lite.json` dropped `4 161.6 → 3 656.7 KB`** even with `+27` new titles!
  - Added **Source-material quick-link badge (`КНИГА`/`SRC`)** in `LeaderboardTable.svelte` (linking adapted anime straight to `/reading/[id]/` via `reading_lookup.json.by_anime`) and **PNG `1200×630` share export** in `ReadingComparePanel.svelte`. *(Username import for AniList/Shikimori in `AnimeDnaHub` and PNG export in `VersusArena` were already live.)*
  - Extracted pure filter/sort engine `src/utils/globalCatalogFilter.js` from `GlobalCatalogView.svelte`.
- **CI, Winter 2027 Readiness & Auto-Release Workflow:**
  - Added mock `week2` paired head-to-head stress test (`test_winter_2027_week2_mock_head_to_head_scoring` in `tests/test_winter_2027_readiness.py`, verifying `expectation_index` & `v2_expectation`, Kendall τ, Top-K, 4-bin calibration without touching frozen files).
  - Gated unreachable `api.jikan.moe` behind manual `run_jikan` flag in `.github/workflows/refresh-data.yml`.
  - Fixed `PytestDeprecationWarning` (`asyncio_default_fixture_loop_scope = "function"` in `pyproject.toml`), removed `40` orphan `.pyc` files (including `narrative_tda`), added **`.github/workflows/release-extension.yml`** (auto-attaches Chrome/Firefox ZIPs + `.user.js` to GitHub Releases on every `v*` tag), and re-executed `notebooks/reproduce_honest_cqi.ipynb` on `3 080`-row `catalog.parquet`.
  - Note: `task-1973` (`2000–2014` AniList reviews) yielded `+14` across `4/160` titles; Reading MangaDex had `0` pending unmatched entries; `backfill_reading_gaps.py` Bangumi `retry_native` yielded `+0/25` and was stopped politely.

## [v1.21.0] — 2026-12-25

### Added & Changed
- **47-Year Anime Archive (`1980–2026`, `63` Collections, `3 053` Unique Titles, `4 444` Slots):**
  - Added 10 classic 1980s annual collections (`134/134` local posters, `132/134` exact Shikimori MAL scores, `+124` RU titles, `+107/124` Bangumi `type=2`, `+124` tags, `+158` staff, `+276` real AniList reviews across `83/128` titles, `79/79` blind Qwen + Gemini ABSA + EN): **`1989-year` (`20`, `#1 Mobile Suit Gundam 0080: War in the Pocket 8.794`)**, **`1988-year` (`21`, `#1 Legend of the Galactic Heroes 9.273`)**, **`1987-year` (`21`, `#1 Royal Space Force: The Wings of Honnêamise 8.463`)**, **`1986-year` (`16`, `#1 Maison Ikkoku 8.784`)**, **`1985-year` (`13`, `#1 Mobile Suit Zeta Gundam 8.679`)**, **`1984-year` (`9`, `#1 Macross: Do You Remember Love? 8.653`)**, **`1983-year` (`12`, `#1 Armored Trooper Votoms 8.443`)**, **`1982-year` (`11`, `#1 The Ideon: Be Invoked 8.330`)**, **`1981-year` (`6`, `#1 Taiyou no Kiba Dougram 8.410`)**, **`1980-year` (`5`, `#1 Tomorrow's Joe 2 9.257`)**.
  - Backfilled **`Filmarks 1990–1994` (`+30` matched, `0` dupes)** and **`Filmarks 1980–1989` (`+47` matched, `3` TV-vs-Movie/OVA dupes removed by `dedup_filmarks_cache.py`)**: **`1 492 → 1 566/2 564 (+74 net, 0 duplicate URLs)`** (`votes_filmarks>0: 1 408` in `catalog.parquet`).
  - Active coverage (`3 053×56` parquet, `0` unused posters out of `3 056`): **`obs_platforms={2: 297, 3: 1 039, 4: 1 008, 5: 709}`**, **`conf: high 811 / medium 1 319 / low 923`**, **`votes_bangumi>0: 2 646`**, **`votes_anidb>0: 1 079`**, **`RU: 2 974/3 053 (97.4%)`**, **`tags_top: 2 974/3 053 (97.4%)`**, `catalog_lite.json = 4 161.6 KB`, `search_index.json = 855.5 KB`.
- **All-Time Scientific Records (`ICC(2,1) > 0.70`, `ABSA v2 ρ=+0.5322`, `West+Rev=0.5644`):**
  - **Inter-model (`n=1 564`):** **`ρ = 0.7289`**, **`ICC(2,1) = 0.7024`** *(first time >0.70!)*, **`raw MAE = 0.6584`**, **`aligned MAE = 0.6373`**, **`bias = -0.399`** (`1 633` dual-model ensemble, `1 564` active dual, **`1 730` `why_loved`**, **`1 727` `why_loved_en` = 99.8%**).
  - **ABSA v2 (`n=1 713`):** **`ρ(ABSA, rev_adj) = +0.5322`** vs `MAL +0.3116`.
  - **3-Platform Holdout (`N=486`):** **`West+Rev = 0.5644`** vs `West 0.5043` (**`Δρ=+0.0601, P=1.000 ★`**), **`MAL+Rev = 0.5892`** vs `MAL 0.5432` (**`Δρ=+0.0460, P=1.000 ★`**); niche `<400K` (`N=254`): `West+Rev vs West +0.0519 (P=0.989 ★)`.
  - **Signal Dilution (`N=2 756`):** `High (n=811): +0.0243 P=1.0 ★`, `3/3 East (n=709): +0.0102 P=0.9705 ★`, `150K–400K (n=358): +0.0384 P=0.9995 ★`.
  - **2D EB-Shrink (`N=2 756`):** `vs Flat: +0.0051 (P=1.000 ★)`; **`EB vs Curator (N=3 053): Δρ=+0.0048 (P=1.0), Top-100 overlap=89/100, niche 53→48`**.
  - **5-Yr Survival (`N=715`):** `rev_adj ρ = +0.5597` vs `MAL +0.5663`.
  - **ABSA Pareto Weight Sweep (`scripts/run_absa_weight_sweep.py`, `n=1 564`):** wired `absa_affine_calibration_report.json` + 11-point `wG · Gemini + (1-wG) · Qwen` Pareto SVG curve into `/lab/` & `/en/lab/` (`LabInsightsPanels.svelte`). Kept **`w=0.50/0.50`** in production (`rev=0.5972`, `east=0.2863`, `mal_leak=0.1774`) rather than chasing `wG=0.3` which leaks more MAL reputation (`mal_leak=0.2217`).
- **Reading Edition 100% Dual-Model Blind ABSA (`176 → 244/244`, `0` misses) & UI Integration:**
  - Fetched remaining **`+129` AniList reviews (`68` titles, `465/465` keys cached)**; upgraded `build_reading_absa_cache.py` to retry both missing Qwen (`8`) and missing Gemini (`4` + `28` HTTP-400 batch edges individually) → **`244/244` FULL dual-model** (`manhua: 2 → 24`, `manhwa: 13 → 47`, `light_novel: 50 → 60`, `manga: 111 → 113`, `web_novel: 0`).
  - Wired 5D ABSA mini-bars, `why_loved`, `"Has ABSA"` filter, and `reading_absa_gap_report.json` (`paired=107`: `pacing −0.537`, `animation/art −0.935`, `plot −1.007`, `characters −1.298`) into `ReadingCatalogView.svelte`, `SourceVsAnimeHub.svelte`, and `ReadingComparePanel.svelte` (`adapt_rho=0.5214, drop_rho=-0.3465`).
- **Product, Extension `v2.1.0`, Refactoring & Reproducibility:**
  - Added Reading Edition (`519` titles, `public/data/reading_search.json`, `69.2 KB`) to global **`Ctrl+K`** palette (`Layout.astro` amber `READ` badge).
  - Added **`What to Read Next`** (`readNextPicks`, 3 genre-matched Reading picks) and fixed direct `/reading/${sourceWork.id}/` link on `/anime/[id].astro` & `/en/anime/[id].astro`.
  - Shipped **Extension & Userscript `v2.1.0`** (`SCHEMA_VERSION=10`): 5D ABSA mini-bars + `why_loved` on Reading card + `"Source rated +X higher"` amber box on anime pages via `reading_lookup.json.by_anime` (`332.6 KB`).
  - Extracted static tables into `scripts/collections_builder/specs_data.py` from `specs.py`, improved `generate_pr_summary.py` (`#prev→#rank`), re-executed `notebooks/reproduce_honest_cqi.ipynb` on `3 053`-row `catalog.parquet`, and verified `refresh-data.yml` `dry_run=true` on GitHub Actions (`51759568580`, `240 passed`, `ALL AUDIT CHECKS PASSED`).
- **Honest Upstream & Data Limitations Documented:**
  - **`api.jikan.moe`:** tested via GitHub Actions `ubuntu-latest` dry-run `51759568580`; returns `Errno 101: Network is unreachable` even from GH runners — polite circuit breaker stops cleanly at `[1/20]` without hanging; AniList GraphQL remains the primary review source.
  - **`Unknown` studios (`10/3 053`):** genuinely uncredited/indie titles (`2150` *Moomin*, `5458` *Battle City Special*, `13629` *Pendulum*, `13767` *Junjou Romantica OVA*, `1859` *Grappler Baki 1994*, `3914` *1001 Nights*, `3745` *Crayon Shin-chan: Buri Buri*, `2210` *Other Worlds*, `2033` *Tamala 2010*, `1285` *MD Geist* — only US licensors listed on AniList); left unfabricated.
  - **Reading residual gaps (`519` titles):** `manhua` (`no_ru=71, no_bgm=61, no_md=23`), `manhwa` (`no_ru=44, no_bgm=64, no_md=28`), `light_novel` (`no_ru=42, no_bgm=20, no_md=120` — MangaDex hosts comics only), `manga` (`no_ru=18, no_bgm=16, no_md=26`), `web_novel` (`no_bgm=14`, `0` AniList IDs/ABSA).

## [v1.20.0] — 2026-12-25

### Added & Changed
- **37-Year Anime Archive (`1990–2026`, `53` Collections, `2 929` Unique Titles, `4 310` Slots):**
  - Added early-90s annual collections (`114/114` local posters, `112/114` exact Shikimori MAL scores, `+109` RU titles, `+91/111` Bangumi, `+110` tags, `+144` staff, `+165` AniList reviews across `64/112` titles, `63/63` blind Qwen + Gemini ABSA + EN): **`1994-year` (`34`, `#1 Mobile Fighter G Gundam 8.345`)**, **`1993-year` (`27`, `#1 Slam Dunk 8.721`)**, **`1992-year` (`17`, `#1 Yu Yu Hakusho: Ghostfiles 8.695`)**, **`1991-year` (`21`, `#1 Dear Brother 8.519`)**, **`1990-year` (`15`, `#1 Moomin 8.342`)**.
  - Backfilled **`Filmarks 2000–2004`**: `+99` matched, `4` duplicate URLs removed by `dedup_filmarks_cache.py` (**`1 492/2 355` valid unique**, `1 452` active, `0` dupes); **`fix_unknown_studios.py`** resolved **`126/132` (`Unknown`: `132 → 9`)**; **`Bangumi: 2 539` active (`2 659` cache)**; **`RU: 2 852/2 929 (97.4%)`**; **`tags_top: 2 852/2 929 (97.4%)`**; **`4/5` platforms `851 → 942`**; **`low` conf `911 → 900`**.
- **Variance-Preserving ABSA Ensemble & Scientific Records:**
  - `scripts/run_affine_absa_cv.py` (`n=1 507`) proved Gemini tracks review prose much more strongly (`ρ vs rev_adj = 0.5958`, `MAL` leakage `0.091`, `σ=1.316`) than Qwen (`0.5125`, `MAL` leakage `0.269`, `σ=1.169`), and `affine_ols` compression HURT external criterion validity (`0.6007 → 0.5814`). Switched `scripts/build_absa_ensemble.py` to **variance-preserving `mean_shift`** (`1 576` dual profiles, `1 507` active, `1 676` EN).
  - **Records:** **`ABSA v2 (n=1 637): ρ vs rev_adj = +0.5316` (+0.0097!)** vs `MAL +0.3111`; **`Inter-model (n=1 507): ρ=0.7237, ICC(2,1)=0.6944, raw MAE=0.6666, aligned MAE=0.6426, bias=-0.409`**; **`5-Yr Survival (N=697): rev_adj ρ=+0.5624`**; **`Signal Dilution (N=2 643): High +0.0240 P=1.0 ★, 3/3 East +0.0105 P=0.9785 ★, 150K–400K +0.0385 P=1.0 ★`**; **`2D EB-Shrink vs Flat: +0.0054 P=1.000 ★`**; **`EB vs Curator (N=2 929): Δρ=+0.0052 P=1.0, overlap 88/100, niche 52→46`**.
- **Reading Edition Blind 2M ABSA & Gap Backfill:**
  - Fetched **`+815` real AniList manga/LN reviews** (`176/240` titles) via `scripts/fetch_reading_reviews_anilist.py`, ran blind **`scripts/build_reading_absa_cache.py`** (`176` profiles: `qwen=168`, `gemini=172`), and built **`scripts/run_reading_absa_gap_audit.py`** (`107` Source-vs-Anime pairs with cross-corpus positivity shift note: `pacing −0.503` vs `animation/art −0.914`, `plot −0.997`, `characters −1.303`).
  - `scripts/backfill_reading_gaps.py`: **Bangumi `type=1`: `326 → 344 (+18)`**, **multi-platform: `463 → 466/519 (89.8%)`**.
- **Payload Slimming, Poster Archive, CI & Product:**
  - Slimmed `catalog_lite.json` (`4 102.4 → 3 992.7 KB` at `+110` titles) and shortened `search_index.json` keys (`933.4 → 822.1 KB`, backward-compatible reader in `Layout.astro`).
  - Archived **`863` unreferenced candidate posters (`133.96 MB`)** from `public/posters/` → `data/posters_archive/` (Git LFS tracked in `.gitattributes`).
  - Upgraded `refresh-data.yml`: added Filmarks new-URL discovery, `enrich_web_novels_deep.py`, `fetch_jikan_reviews_supplement.py --missing-only` *(also wired into `build_absa_llm_cache.py`, `audit_absa_inter_model.py`, `build_rating_timeline_cache.py`; note `api.jikan.moe` timed out TLS locally and runs on GitHub runners)*, and immutable Winter 2027 checkpoint snapshots.
  - Upgraded `Winter2027Tracker.svelte` & `evaluate_winter_2027_predictions.py` with **Kendall τ**, **Top-K hit rate**, **4-bin calibration curve SVG**, and `done` checkpoint fix.
  - Extended `scripts/generate_og_cards.py` with cached **Reading Edition OG cards** (`dist/og/reading/`), added **`/en/embed/[id].astro`**, and shipped **Extension & Userscript `v2.0.0`** with **`mangadex.org` (`266` UUIDs)** + **`+ Reading List` (`?action=plan`)** + Playwright E2E test.
  - Refactored `src/components/AppModals.svelte` (from `App.svelte`) and `src/animetop/core/validation_stats.py` (from `validation.py`).

## [v1.19.0] — 2026-12-24

### Added & Changed
- **5× Build Speedup & Payload/CI Optimizations:**
  - Cached `catalog_index.json` and precomputed normalized 5D vectors + genre Sets once in `globalThis` inside `src/pages/anime/[id].astro` and `src/pages/en/anime/[id].astro` (eliminating ~39 GB of repeated `JSON.parse()` calls per build).
  - Upgraded `actions/cache@v4` → **`actions/cache@v6`** (Node 24 native) across `ci.yml`, `pages.yml`, and `e2e.yml`.
  - Trimmed falsy/empty optional keys in `catalog_lite.json` (`4 102.4 KB` even at `2 819` titles) and compacted `search_index.json` (`933.4 KB`).
  - Dry-run verified Winter 2027 paired evaluator (`t0`: 37 matched, `v2_t0`: 40 matched) cleanly without touching frozen files.
- **Exact MAL Score Backfill (`2000–2016` & `1995–1999`) & Zero-Drift Sync:**
  - New `scripts/fix_rounded_mal_scores.py` replaced **`2 185`** rounded AniList fallback scores across 18 candidate files (`2000–2016`) + **`181`** across `1995–1999` with authentic 2-decimal MAL scores from Shikimori (`+812` Cyrillic RU titles cached).
  - Synced canonical `anilist_id`/`popularity`/`mal_score` mismatches (`51039`, `61469`, and 6 minor 0.01–0.02 diffs) — **`test_cross_collection_zero_drift_invariants` 17/17 green**.
- **32-Year Anime Archive (`1995–2026`, `48` Collections, `2 819` Unique Titles, `4 196` Slots):**
  - Added golden 90s annual collections (`189/189` local posters): **`1999-year` (`43`, `#1 ONE PIECE 8.967`)**, **`1998-year` (`42`, `#1 Cowboy Bebop 8.968`)**, **`1997-year` (`31`, `#1 Berserk 8.848`)**, **`1996-year` (`36`, `#1 Sailor Moon Sailor Stars 8.554`)**, **`1995-year` (`37`, `#1 Neon Genesis Evangelion 8.700`)**.
  - Backfilled **`Bangumi: 2 416 → 2 568/2 819 (+152)`**, **`Filmarks: 1 319 → 1 397 (+78 net, 0 dupes; verified Rurouni Kenshin 1997 movies/14972)`**, **`RU: 2 744/2 819 (97.3%)`**, **`tags_top: 2 742` (`3 335` cache)**, **`staff_cache: 2 926`**, **`+491` classic AniList reviews (`120` titles)**, and **`124`** blind classic 2M ABSA profiles (**`1 681` Qwen / `1 661` Gemini / `1 525` OOF-Affine Ensemble / `1 456` active dual-model / `1 613` EN**).
  - **Records:** **`ABSA v2 (n=1 578): ρ vs rev_adj = +0.5219`** vs `MAL +0.2869`; **`Inter-model (n=1 457): ρ=0.717, ICC(2,1)=0.6778, MAE=0.673`**; **`Signal Dilution (N=2 549): 150K–400K +0.0386 P=1.0 ★, High +0.0236 P=1.0 ★, 3/3 East +0.0105 P=0.974 ★`**; **`2D EB-Shrink (N=2 549): vs Flat +0.0054 P=1.000 ★`**; **`EB vs Curator (N=2 819): Δρ=+0.0053 P=1.0 ★, overlap 89/100, niche 52→47 (KEEP_OPTIONAL_PRESET)`**; **`5-Yr Survival (N=727): rev_adj ρ=+0.5119`**.
- **Reading Edition Expanded (`405 → 519` Titles, `463` Multi-Platform, `0` Missing Covers) + New UX:**
  - Deep-enriched web novels via `scripts/enrich_web_novels_deep.py` (Shikimori `/api/ranobe/{id}` real votes + `status_dist` + `native` → Bangumi `type=1`): **`52/54` real votes**, **`40/54` Bangumi**, `web_novel low` dropped **`55/55 → 15/54`**.
  - Totals: **`manga: 130`, `light_novel: 120`, `manhwa: 120`, `manhua: 95`, `web_novel: 54`**, **`multi_platform: 463/519 (89.2%)`**, **`Bangumi: 326`**, **`MangaDex: 268`**, **`Shikimori/RU: 344`**, **`175` anime adaptations**, **`adapt_rho = +0.5245` (`mean Δ = -0.305`)**, **`drop_rho = -0.3465` (`n=484`)**.
  - Added cross-media recommender **`ReadingDnaRecommender.svelte`** + **`readingRecommender.js`** ("What to Read from Your Anime DNA" + "No Anime Yet"), **`ReadingComparePanel.svelte`** (`1v1` Reading compare + CSV export), and "No Anime" filter in `ReadingCatalogView.svelte`.
- **Refactoring & Reproducibility:**
  - Extracted `src/animetop/core/cqi_primitives.py` from `cqi.py`; re-executed `notebooks/reproduce_honest_cqi.ipynb` on `2 819`-row `catalog.parquet`; `mypy src scripts` **0 errors (112 files)**, `ruff` clean, `test:frontend` **27/27**.

## [v1.18.0] — 2026-12-24

### Added & Changed
- **Winter 2027 Pre-Registered Freeze (`t0` vs `v2_t0`) & CI Speedups:**
  - Frozen `data/winter_2027_predictions_v2_t0.json` (`40/40`, `sha256=f2c1a427366e...`) alongside immutable `winter_2027_predictions_t0.json`; upgraded `scripts/evaluate_winter_2027_predictions.py` to score both models head-to-head (`Spearman ρ`, `RMSE`, `MAE`); guarded `refresh-data.yml` after `2027-01-15` + added bounded Reading refresh + skipped banned live AniDB scrape (`500: banned`).
  - Added `actions/cache@v4` for `.astro/webp_cache` and `.astro/og_cache` across `ci.yml`, `pages.yml`, and `e2e.yml`; stripped **`3.86 MB`** of raw `reviews` from `public/data/collections/year_2005..2009.json`.
- **Reading Edition Major Upgrade (`405` Titles, `319` Multi-Platform, `/reading/[id]/` & Source vs Anime):**
  - Fixed Shikimori Light Novel endpoint bug (`/api/mangas` → **`/api/ranobe`**) and preserved `shiki_web_novels` across weekly refreshes in `scripts/fetch_reading_catalog.py`.
  - **`multi_platform_titles: 198 → 319/405 (+121)`**, **`Bangumi: 66 → 208 (+142)`**, **`MangaDex: 150 → 204 (+54)`**, **`Shikimori: 218 → 273 (+55)`**, **`RU: 217 → 272 (+55)`**. `light_novel` `low` conf collapsed **`85 → 6`** (`H=47, M=37, L=6`); `manhua` `low` collapsed **`39 → 8`**.
  - Added static detail pages **`/reading/[id]/` & `/en/reading/[id]/`**, interactive **`SourceVsAnimeHub.svelte`** scatter & comparison lists (`136` pairs), local reading tracker **`src/utils/readingList.js`** + unified JSON backup in `/dna/`, and Reading SVG badges (`/badge/reading-{id}.svg` in `astro.config.mjs`).
  - Added empirical validation audit **`scripts/run_reading_validation_audit.py`** on `/lab/`: **`adapt_rho: +0.3941 → +0.4898`** (`mean Δ = -0.322`, `drop_rho = -0.3387`, `n=350`).
- **27-Year Anime Archive (`2000–2026`, `43` Collections, `2 648` Unique Titles, `4 007` Slots):**
  - Added **`2004-year` (`100`, `#1 Monster`)**, **`2003-year` (`84`, `#1 Kino's Journey`)**, **`2002-year` (`83`, `#1 Princess Tutu`)**, **`2001-year` (`66`, `#1 Spirited Away`)**, and **`2000-year` (`54`, `#1 Hajime no Ippo: The Fighting!`)** with `390/390` local posters and zero cross-collection drift.
  - Backfilled **`Bangumi: 1 985 → 2 416/2 648 (+431)`**, **`Filmarks: 1 236 → 1 319 (+83 net, 0 dupes)`**, **`ru_titles_cache: 2 453 → 2 822` (`2 577/2 648 = 97.3%` Cyrillic!)**, **`anilist_tags_cache: 2 735 → 3 147` (`2 574/2 648`)**, **`anilist_staff_cache: 2 360 → 2 738`**, and rescued **`67`** previously all-null Gemini ABSA pairs (**`1 436` ensemble, `1 374` active dual-model, `n=1 375: ρ=0.7171, ICC=0.6687, MAE=0.68`**).
- **Scientific Audits, Extension `v1.9.0` & Refactoring:**
  - Zero-leakage **`EB-Shrink` vs `Curator` stress-test** (`scripts/run_eb_vs_curator_audit.py`, `N=2 648`): East-blind **`Δρ=+0.0041 (P=0.9995 ★)`**, Top-100 overlap **`89/100`**, niche `<200K` **`50 → 44`** — honest verdict: **`KEEP_OPTIONAL_PRESET`**.
  - **ABSA v2 (`n=1 464`)**: `ρ(ABSA, rev_adj) = +0.514` vs `MAL +0.2733`; **5-Yr Survival (`N=679`)**: `rev_adj ρ = +0.5261`; **Signal Dilution (`N=2 399`)**: High `+0.0233 P=1.0 ★`, 3/3 East `+0.0117 P=0.9835 ★`, 150K–400K `+0.0309 P=1.0 ★`; **2D EB-Shrink (`N=2 399`)**: vs Flat **`+0.0039 P=0.999 ★`**.
  - **Extension & Userscript `v1.9.0`**: added Reading Edition overlay badges on MAL/AniList/Shikimori manga & LN pages via `reading_lookup.json`, rebuilt Chrome/Firefox ZIPs, removed `v1.8.0` ZIPs.
  - Extracted `src/animetop/core/preset_configs.py` and `src/utils/canvasHelpers.js`; `mypy src scripts` **0 errors (109 files)**, `ruff` clean, `test:frontend` **26/26**.

## [v1.17.0] — 2026-12-23

### Added & Changed
- **Reading Edition — Manga, Light Novels, Manhwa, Manhua & Web Novels (`/reading/` & `/en/reading/`):**
  - New zero-synthetic multi-platform scoring core ([`src/animetop/core/reading_cqi.py`](src/animetop/core/reading_cqi.py), unit tests in `tests/test_reading_cqi.py`) + fetchers ([`scripts/fetch_reading_catalog.py`](scripts/fetch_reading_catalog.py), [`scripts/fetch_web_novels_shiki.py`](scripts/fetch_web_novels_shiki.py)).
  - **`405` real titles (`400` local covers in `public/posters_reading/`, `11.1 MB`, Git LFS, `0` remote URLs):** **`manga: 100`** (`#1 Berserk 9.22`, `#2 Steel Ball Run 9.21`), **`light_novel: 90`** (`#1 Re:ZERO 8.69`), **`manhwa: 90`** (`#1 The Greatest Estate Developer 8.88`), **`manhua: 70`** (`#1 Here U Are 8.44`), **`web_novel: 55`** (`#1 Guimi Zhi Zhu / Lord of Mysteries 8.81`, `#2 Omniscient Reader's Viewpoint 8.73`, honest `votes=0` / `conf=low`).
  - Coverage: **`198` multi-platform titles**, **Shikimori: `218`**, **RU Cyrillic: `217`**, **MangaDex: `150`**, **Bangumi books: `66`**.
  - **Cross-Media Linking (`136` anime adaptations):** direct **"Первоисточник / Source Material"** badge on `/anime/[id]/` and `/en/anime/[id]/` comparing Reading CQI vs Anime CQI; static API endpoints **`/api/v1/reading.json`** & **`/api/v1/reading-summary.json`**.
- **Anime Catalog Expanded to `2 276` Unique Titles (`38` Collections, `3 620` Slots, 22-Year Archive `2005–2026`):**
  - Added 5 golden-era annual collections (`100` titles each, `0` remote posters, `0` MD5 collisions): **`2009-year`** (`#1 FMA: Brotherhood 9.084`), **`2008-year`** (`#1 Clannad: After Story 9.177`), **`2007-year`** (`#1 Gurren Lagann 8.918`), **`2006-year`** (`#1 Gintama 8.970`), **`2005-year`** (`#1 MUSHI-SHI 8.916`).
  - **Backfill:** **`Bangumi 1 659 → 1 985/2 276` (`1 870` votes >0 in parquet)**, **`Filmarks 1 046 → 1 236` (`1 117` votes >0, `0` duplicate URLs; restored canonical `3297` *ARIA The ORIGINATION* & hardened `dedup_filmarks_cache.py`)**, **`ru_titles_cache 1 993 → 2 453` (`2 209/2 276 = 97.1%` Cyrillic!)**, **`anilist_tags_cache 2 303 → 2 735` (`2 170/2 276`)**, **`anilist_staff_cache 1 892 → 2 360`**, **`+574` AniList reviews (`227` titles)**, **`rating_timeline_cache 9 034` (`5 579` ≥2y)**.
- **Major Scientific Upgrades (OOF Affine ABSA + Significant 2D East-Blind EB-Shrink):**
  - **Blind 2-Model ABSA Record:** `Qwen 1 557` / `Gemini 1 546` / **`1 369` OOF-Affine Ensemble** (`1 308` active dual-model, **`why_loved: 1 472`, `why_loved_en: 1 471 = 99.9%`**). Inter-model: **`n=1 309, ρ=0.7185, ICC(2,1)=0.6752 (+0.0384!), MAE=0.679`**. ABSA v2 (`n=1 465`): **`ρ(ABSA, rev_adj) = +0.5132`** (first time >0.50!) vs `MAL +0.2742`.
  - **OOF-Validated Affine Calibration (`scripts/build_absa_ensemble.py`):** beats mean-shift on 5-fold CV across all 5 axes (`mean aligned MAE: 0.720 → 0.639`); root-cause diagnostic explains `2021–2023` & `Mecha`/`Ecchi` spread (Gemini `std` 20–45% wider than Qwen) and removes 61 archived-outside-catalog pairs from slices.
  - **2D East-Blind EB-Shrinkage Breakthrough (`N=2 005`, `eb_2d_log_neff`, `k=16.0`):** **`vs West Δρ=+0.0055`, `vs Flat Δρ=+0.0050 (P=0.999 ★)`** — now available as the optional **`EB-Shrink`** preset in `SmartToolbar` / `App.svelte` without altering the default `Curator` formula!
  - **Signal Dilution (`N=2 005`):** `High (n=778): +0.0236 P=1.0000 ★`, `3/3 East (n=712): +0.0117 P=0.9880 ★`, `150K–400K (n=352): +0.0326 P=1.0000 ★`. **5-Year Survival (`N=544`):** `rev_adj ρ = +0.5735` vs `MAL +0.5368`.
- **New Public Routes, Build Caching, Payload & Refactoring:**
  - **`/winter-2027/` & `/en/winter-2027/`** (`Winter2027Tracker.svelte`): pre-registered `t0` (SHA-256) vs EB `v2` forecast tracker before mid-Jan 2027 airing.
  - **`/dna/` & `/en/dna/`** (`AnimeDnaHub.svelte`): shareable 3-click onboarding hub combining `My Anime DNA` (1200×630 PNG + JSON backup) & `Hidden Gem Roulette`.
  - **Build & payload optimization:** SHA-256 cached WebP (`astro.config.mjs`) and OG card generation (`generate_og_cards.py` with dynamic version/counts), `App.svelte` back on lean `catalog_lite.json` (`timeline_trend` + `cultural_lite` + `tl_c`).
  - **Refactored monoliths & hygiene:** extracted `src/utils/leaderboardFilter.js` & `src/utils/watchlistActions.js` from `App.svelte` / `WatchlistDrawer.svelte`; removed 13 old extension ZIPs; **`mypy src scripts`: 0 errors (102 files)**; re-executed `reproduce_honest_cqi.ipynb` on `2 276`-row `catalog.parquet` (`ruff` clean); updated `sw.js`, `sitemap.xml`, `llms.txt`, `openapi.json`, `audit_a11y.py` (28 routes).

## [v1.16.0] — 2026-12-23

### Added & Changed
- **Catalog Expanded to `1 812` Unique Titles (`33` Collections, `3 120` Slots, Annual Archive `2010–2026`):**
  - Added 5 golden-era annual collections (`100` titles each, `0` remote posters after caching `14833.jpg` locally): **`2014-year`** (`#1 Ping Pong the Animation 8.944`, avg `7.977`), **`2013-year`** (`#1 Gintama: The Final Chapter - Be Forever Yorozuya 8.778`, avg `7.945`), **`2012-year`** (`#1 Gintama Season 2 Part 2 8.924`, avg `8.002`), **`2011-year`** (`#1 Steins;Gate 9.135`, avg `7.936`), and **`2010-year`** (`#1 The Tatami Galaxy 8.913`, avg `7.914`).
  - Refactored `fetch_year_candidates.py` with parallel poster downloads (`ThreadPoolExecutor(8)`, sequential AniList GraphQL).
- **Platform, RU, Tag, Staff, Review & Blind 2-Model ABSA Backfill:**
  - **Observed Platforms:** `{2: 170, 3: 418, 4: 512, 5: 712}` (`5/5`: **`712 / 1 812`**); `confidence_tier`: **`high: 770, medium: 655, low: 387`**.
  - **Votes `>0` in `catalog.parquet` (`1 812 × 56`):** Bangumi **`1 544`** (`1 659` cache, `+367`), AniDB **`1 083`** (`1 200` cache), Filmarks **`954`** (`1 046` matched / `1 672` cache, **`0` duplicate URLs** after auto-deduplicating `35` OVA/Special/Cour-2 entries via `scripts/dedup_filmarks_cache.py` + `tests/test_filmarks_invariants.py`).
  - **Shikimori RU & AniList:** `ru_titles_cache.json` **`1 554 → 1 993`** (**`1 754 / 1 812 = 96.8%` Cyrillic!**), `anilist_tags_cache.json` **`1 856 → 2 303`** (`tags_top: 1 748 / 1 812`), `anilist_staff_cache.json` **`1 442 → 1 892`** (`staff_search.json: 827` entries), `fetch_missing_reviews_anilist.py` **`+894` real reviews across `236` titles**, `rating_timeline_cache.json` **`9 033` titles (`5 576` with `≥2` years)**.
  - **Blind 2-Model ABSA (`Qwen + Gemini 3.5 Flash Lite`):** `absa_llm_cache.json` **`1 116 → 1 341`**, `absa_gemini_audit_cache.json` **`1 105 → 1 330`**, `absa_ensemble_cache.json` **`1 023 → 1 204`** (`1 143` active dual-model in catalog; `absa_en_cache.json: 1 273`, **`why_loved: 1 257`, `why_loved_en: 1 256` = `99.9%`**).
- **New Scientific Audits & `/lab/` Insights (`LabInsightsPanels.svelte`):**
  - **Empirical Bayes Shrinkage Audit (`scripts/run_shrinkage_audit.py`, `N=1 642`):** flat `rev_adj` `+0.0016 [-0.0047, +0.0078], P=0.6955` vs East-blind **`eb_members` (`+0.0036 [+0.0001, +0.0071], P=0.9770 ★`)** and **`eb_log_members` (`+0.0041 [+0.0002, +0.0079], P=0.9795 ★`)** against West average; `eb_log_members` vs flat `+0.0025, P=0.9250`.
  - **Signal-Dilution Diagnostic (`N=1 642`):** overall `+0.0016 (P=0.6955)`, strongly significant on **`High` confidence (`n=770, +0.0212 [0.0097, 0.0331], P=0.9995 ★`)**, **`3/3 East` (`n=712, +0.0117 [0.0008, 0.0224], P=0.9845 ★`)**, and **`150K–400K` (`n=332, +0.0318 [0.0144, 0.0512], P=1.0000 ★`)** vs thin `<150K` (`n=1 109, −0.0095`).
  - **ABSA v2 & Disagreement Audit:** **ABSA v2 (`n=1 252`): `ρ vs rev_adj = +0.4841`** vs `MAL +0.2231`; Inter-Model **`n=1 146, ρ = 0.7159, ICC(2,1) = 0.6368, MAE = 0.69`**; Disagreement Audit (`scripts/run_absa_disagreement_audit.py`, **`n=1 204`**: **`ρ = 0.7301`**, raw MAE `0.6951` → aligned MAE `0.6467`, bias `−0.4557`), 5-fold CV affine calibration beats mean-shift across all 5 axes.
  - **5-Year Survival (`N=397`):** **`rev_adj ρ = +0.6049`** vs `mal_score ρ = +0.4900`.
  - **Data Health Matrix (`scripts/build_data_health_matrix.py`) & Winter 2027 `t0` vs `v2` (`scripts/build_winter_2027_v2.py`):** frozen `winter_2027_predictions_t0.json` kept strictly immutable alongside parallel EB-calibrated `v2` (`#1 Guimi Zhi Zhu: Wu Mian Ren Pian 8.10`, `#2 The Fable S2 8.10`, `#3 ghost – end of night 8.08`, `#4 Medalist Movie 8.08`, `#5 Golden Kamuy Final 8.08`).
- **Product, Modular Refactoring, CI & Extension `v1.8.0`:**
  - **My Anime DNA (`AnimeDnaPanel.svelte`, `profileBackup.js`)** with `1200×630` PNG export and unified `localStorage` JSON backup/restore, plus **Hidden Gem Roulette (`GemRouletteWidget.svelte`)**.
  - **Modularized monoliths:** `scripts/collections_builder/` (`specs.py`, `io_utils.py`, `index_builder.py`), `GlobalCatalogGrid.svelte`, `VersusStudioPanel.svelte`, `VersusQuizPanel.svelte`.
  - **Extension & Userscript `v1.8.0`:** hover previews (`E−W gap`, `rev_adj`, `confidence`, `why_loved`), `+ Backlog` sync, rebuilt Chrome & Firefox ZIPs.
  - **CI & Hygiene:** `scripts/generate_pr_summary.py` PR diff summary & `dedup_filmarks_cache.py` in `refresh-data.yml`, fixed `export_dataset_tables.py` ordering after `run_oot_ablation.py` so `liveFormulaStats.js` never lags, removed unused `public/data/anime_top50_enriched.json`, kept `App.svelte` on `catalog_index.json` for `HypeRadarView`, updated `package.json`, `pyproject.toml`, `exportCard.js`, and `i18n.js` to `v1.16.0`.

## [v1.15.0] — 2026-12-23

### Added & Changed
- **Catalog Expanded to `1 367` Unique Titles (`28` Collections, `2 620` Slots, Annual Archive `2015–2026`):**
  - Added **`2016-year`** (`year_2016.json`, `100` titles; `#1 Your Name. 8.73`, `Avg CQI: 7.944`, `why_loved=64`, `5/5: 13`, `low: 37`) and **`2015-year`** (`year_2015.json`, `100` titles; `#1 Gintama Season 3 9.10`, `Avg CQI: 7.953`, `why_loved=57`, `5/5: 42`, `low: 24`), generated via reusable [`scripts/fetch_year_candidates.py`](scripts/fetch_year_candidates.py) with local posters (`0` remote posters).
  - Refreshed Fall 2026 metadata (`season_2026_fall.json`, `50` titles via `refresh_fall_2026_metadata.py`) and verified frozen **`winter_2027_predictions_t0.json`** (`frozen_at: 2026-12-22`, SHA-256 intact, `40` titles / `37` predicted).
- **Platform, RU, Tag, Staff & Blind 2-Model ABSA Backfill:**
  - **Observed `5/5` Platforms:** **`668 → 710 / 1 367`** (`{2: 99, 3: 227, 4: 331, 5: 710}`); `confidence_tier`: **`high: 743, medium: 410, low: 214`**.
  - **Platform Votes `>0` in `catalog.parquet` (`1 367 × 56`):** Bangumi **`1 070 → 1 178`** (`1 292/1 368` cache), AniDB **`1 018 → 1 082`** (`+66` before polite `500` abort), Filmarks **`716 → 778`** (`+106` matches, cleaned **`26` duplicate OVA/Special/Cour-2 TV-URL entries**!).
  - **Shikimori RU & AniList:** `ru_titles_cache.json` **`1 387 → 1 554`** (**`1 317/1 367 = 96.3%` Cyrillic!**), `anilist_tags_cache.json` **`1 685 → 1 856`** (`tags_top: 1 313/1 367 = 96.0%`), `anilist_staff_cache.json` **`1 005 → 1 442`** (`staff_search.json`: `690` entries), `fetch_missing_reviews_anilist.py` **`+479` real authored reviews across `126` titles**.
  - **Blind 2-Model ABSA (`Qwen + Gemini 3.5 Flash Lite`):** `absa_llm_cache.json` **`1 000 → 1 116`**, `absa_gemini_audit_cache.json` **`989 → 1 105`**, `absa_ensemble_cache.json` **`933 → 1 023`** (`964` active dual-model pairs; `n=967`, **`ρ=0.7048`, `ICC(2,1)=0.624`, `MAE=0.705`**); **`why_loved: 1 034`, `why_loved_en: 1 034` (`100.0%` EN parity!)**.
  - **`2019-year` kept improving:** `low` confidence **`7 → 4`**, `why_loved: 66 → 76`.
- **Signal-Dilution Diagnostic & New Benchmark Highs:**
  - New [`scripts/run_signal_dilution_audit.py`](scripts/run_signal_dilution_audit.py) + interactive **`SignalDilutionLab.svelte`** on `/lab/` & `/en/lab/` (`N=1 268`, exact `validation.py` formula): proves why `West+Rev` dilutes on the full pool (`+0.0044 [-0.0024, +0.0116], P=0.892`) while staying strongly significant on **`High` confidence (`n=743, Δρ=+0.0184, P=0.9995 ★`)**, **`3/3 East` (`n=710, Δρ=+0.0114, P=0.9855 ★`)**, and **`150K–400K` (`n=296, Δρ=+0.0341, P=1.0000 ★`)** vs thin `<150K` (`−0.0090`), `Medium` (`−0.0090`), and `1/3 East` (`−0.0029`).
  - **Strict 3-Platform Holdout (`N=486`):** **`West+Rev = 0.5473`** (Pareto peak `0.5473`) vs `MAL = 0.5054` (`Δρ=+0.0419 [0.010, 0.0726], P=0.998 ★`); niche `<400K` (`N=254`): **`Δρ=+0.0594 [0.015, 0.1067], P=0.995 ★`**.
  - **ABSA v2 Audit (`N=1 031`):** **`ρ(ABSA, rev_adj) = +0.4489`** (up from `+0.4403`), **`ρ(ABSA, CQI_rank) = +0.4394`** vs `ρ(ABSA, MAL) = +0.2063`.
  - **5-Year Survival (`N=230`):** `rev_adj ρ = +0.5827` vs `mal_score = +0.3688`.
- **Product, UX, Parity, Perf & Build Hygiene:**
  - **Decoupled `pnpm run build` from legacy `src/main.py enrich`** (`build: astro build`, `build:all`, `enrich:legacy`) + regression guard test in `tests/frontend/frontend.test.mjs`.
  - **Bundled local Cyrillic font (`@fontsource/manrope/cyrillic-400..800.css`)** after checking `@fontsource/plus-jakarta-sans` lacks `А-Яа-яЁё`, plus ultra-compact **`public/data/search_index.json` (`527.1 KB` vs `2 048.3 KB` `catalog_lite.json`)** for `Ctrl+K`.
  - **Full `/en/anime/[id]/` parity:** Share Card PNG, 5D similar grid, timeline SVG, staff & franchise links, embed iframe & SVG badge, zero-CLS nav bar.
  - **Franchise Progress Tracker** on `/franchises/` & `/en/franchises/` (`%`, `NEXT` entry highlight, inline watched toggle, progress filters & sort).
  - **Standalone ("No Prequel Needed") filter** in `/catalog/`, `/en/catalog/`, and `Tonight's Pick` wizard.
  - **Research CSV/JSON Export (`ResearchExportBar.svelte`)** on `/lab/`, `/en/lab/`, `/insights/`, and `/en/insights/`.
  - **Browser Extension & Userscript `v1.7.0`:** bulk list-page overlay on MAL/AniList/Shikimori (`GEM`, `LOW`, `1v1` links & floating `Highlight GEMs` bar) + Playwright E2E test; Chrome & Firefox ZIPs rebuilt.
  - **Fixed Linux CI CLS regressions** on `/anime/820/` (`0.3158 → 0.0012`) and `/catalog/` (`0.1187 → 0.0023`), bringing all 4 Lighthouse CI routes to **`100/100/100/100`**, plus dynamic `package.json` version reading in `astro.config.mjs`, `llms.txt.ts`, and `test_astro_build.py`.

## [v1.14.0] — 2026-12-23

### Added & Changed
- **Catalog Expanded to `1 206` Unique Titles (`26` Collections, `2 420` Slots, Annual Archive `2017–2026`):**
  - Added **`2018-year`** (`year_2018.json`, `100` titles; `#1 Violet Evergarden`, `Avg CQI: 8.031`, `high: 53, medium: 38, low: 9`, `5/5: 59`, `bgm=92, adb=88, fm=58, why_loved=76`) and **`2017-year`** (`year_2017.json`, `100` titles; `#1 March comes in like a lion Season 2`, `Avg CQI: 7.967`, `high: 27, medium: 54, low: 19`, `bgm=87, adb=75, fm=32, why_loved=59`).
  - `0` remote posters across all `26` collections (all `2018/2017` posters cached locally in `public/posters/`).
- **Massive Backfill & `2019-year` Turnaround:**
  - **`2019-year`:** `low` confidence dropped **`63 → 7` (`−89%`)**; `2`-platform-only dropped **`63 → 3`**; `5/5` platforms **`21 → 53`**; `bgm 29 → 91`, `adb 27 → 86`, `fm 24 → 57`, `why_loved 30 → 66`.
  - **Observed `5/5` Platforms:** **`512 → 668 / 1 206`** (`{2: 65, 3: 179, 4: 294, 5: 668}`); `confidence_tier`: **`high: 687, medium: 356, low: 163`** (down from `208` low despite `+159` new titles!).
  - **Platform Votes `>0` in `catalog.parquet` (`1 206 × 56`):** Bangumi **`850 → 1 070`**, AniDB **`813 → 1 018`**, Filmarks **`559 → 716`** (cleaned `13` duplicate OVA/Special Filmarks TV-URL matches!).
  - **AniList & Shikimori:** `anilist_tags_cache.json` **`1 352 → 1 689`** (`tags_top: 1 154/1 206`), `anilist_reviews_supplement.json` **`+195` titles / `+925` real authored reviews**, `rating_timeline_cache.json` **`9 028` titles (`5 565` with `≥2` yrs)**, `ru_titles_cache.json` **`1 174 → 1 387` (`1 157/1 206 = 95.9%` Cyrillic)**.
  - **Blind 2-Model ABSA (`Qwen + Gemini 3.5 Flash Lite`):** `absa_llm_cache.json` hit **`1 000`** blind profiles (`+195`), `absa_gemini_audit_cache.json` hit **`989`** (`+199`), `absa_ensemble_cache.json` **`763 → 933`** (`MAE 0.738 → 0.728`), **`877` active dual-model pairs** (`ρ = 0.7029 → 0.7122`, `ICC(2,1) = 0.5855 → 0.6136`, `MAE = 0.744 → 0.718`); **`why_loved: 921`**, **`why_loved_en: 920` (`99.9%`)**.
- **Updated Scientific Benchmarks:**
  - **ABSA v2 (`N=919`):** `ρ(ABSA, rev_adj) = +0.4403` (was `+0.4217`) vs `ρ(ABSA, MAL) = +0.2099` (was `+0.2389`).
  - **Strict 3-Platform Holdout (`N=486`):** `West+Rev = 0.5472` vs `MAL = 0.5058` (`Δρ = +0.0414 [0.0121, 0.0713], P(>0) = 0.999 ★`); `MAL+Rev = 0.5578`; Niche `<400K` (`N=254`): `West+Rev vs West Δρ = +0.0576 [0.014, 0.102], P(>0) = 0.997 ★`; **Pareto peak `0.5472`**.
  - **Expanded Catalog Holdout (`N=1 141`, `<400K N=959`, incl. sparser 1-eastern titles):** honestly reported `West+Rev vs West Δρ = +0.0051 [-0.0033, +0.0135], P(>0) = 0.872` (not significant at 95%).
  - **5-Year Survival (`N=230`):** `rev_adj ρ = +0.5827` vs `mal_score = +0.3688`.
- **Product, UX & Extension `v1.6.0`:**
  - **Data Confidence Filter (`all / no_low / high`)** across `App.svelte`, `SmartToolbar.svelte`, and `GlobalCatalogView.svelte`.
  - **Clickable `/insights/` & `/en/insights/`:** decade rows, genre bars, and studio cards link straight into `/catalog/?decade=|genre=|studio=`, plus **East-Favored / West-Favored Studios** gap panels.
  - **Personal Backlog Advisor (`Plan to Watch` sorter + PNG `1200×630`):** `WatchlistDrawer.svelte` + `downloadBacklogCardPng` in `exportCard.js`.
  - **Longevity Curve Overlay in `/versus/`:** side-by-side yearly review rating SVG curves using compact `tl` points in `catalog_lite.json`.
  - **Browser Extension & Userscript `v1.6.0`:** `HIGH/MED/LOW CONF` pill, list filters (`hideLowConf`, `hideMv`, `minDelta ≥ +0.3`), `/insights/` link, `SCHEMA_VERSION=7`, `lookup.json` `ct`/`mv` fields, rebuilt Chrome & Firefox ZIPs.
- **A11y `100`, Mobile E2E, Winter 2027 & Repo Hygiene:**
  - Fixed `heading-order` (`<h3>` → `<h2>`) in `App.svelte` targeting **Lighthouse Accessibility `100/100`**.
  - Upgraded `.github/workflows/e2e.yml` Lighthouse CI to audit **`/` (Desktop & Mobile), `/catalog/`, and `/anime/820/`**.
  - Added **`test_e2e_mobile_viewport_390x844`** in `tests/test_browser_e2e.py` (overflow + touch modal checks), **`tests/test_winter_2027_readiness.py`** (freeze SHA-256 + `20270115` trigger + dry-run), and `v1.6.0` assertions in `tests/test_extension_e2e.py`.
  - Moved `data/collections/*.json` (`all_time_top100.json` `42 MB`) to **Git LFS** in `.gitattributes` (all 4 workflows use `lfs: true`) and removed unused `asyncio_default_fixture_loop_scope` warning from `pyproject.toml`.

## [v1.13.0] — 2026-12-23

### Added & Changed
- **Catalog Crosses `1 000+` Titles (`24` Collections, `2 220` Slots, `1 047` Unique Titles):**
  - Added **`2019-year`** (`year_2019.json`, `100` titles from `197` AniList candidates; `#1 Attack on Titan S3 Part 2`, `#2 Mob Psycho 100 II`, `#3 Symphogear XV`). Annual archive now covers **`2019–2026`**.
  - **Pure Themed Shelves:** fixed `iyashikei_top.json` (`#1 ARIA The ORIGINATION`, `#2 MUSHI-SHI`, `#3 Nichijou`), `psych_mystery.json` (`#1 Steins;Gate`, `#2 Monster`, `#3 MUSHI-SHI`), `scifi_cyberpunk.json` (`#1 LoGH`, `#2 Steins;Gate`, `#3 Gintama S3`), and `short_gems.json` (excluded MV/promo shorts).
  - **MV / PV / Promo Short Isolation (`src/animetop/core/classification.py`):** shared backend/frontend classifier excludes genuine MVs, trailers, teaser PVs, and 1-ep gacha promo shorts (`Heaven Official's Blessing Short Film`, `IRIS OUT`, `Honkai: Star Rail`, `Genshin Impact`, `GOTCHA!`, `Idol`, `Kawaki wo Ameku`, `BLEACH 20th Trailer`, `HOLOLIVE ALTERNATIVE`) from canonical leaderboards while preserving real movies and concert films — and **fixed the `59193` false positive** (*Mushoku Tensei S3*) in `moodFilter.js`.
  - **Seasonal 2026 Default Purity:** `newOnly = true` by default on `season_2026` collections so actual 2026 releases lead (`#1 False Memory`, `#2 Re:ZERO S4`, `#3 Mushoku Tensei S3`) while `ONE PIECE` / `Chiikawa` / `Conan` stay neatly accessible in the collapsible ongoing block.
- **Data Backfill & Audits:**
  - **Filmarks `--retry-misses` (`50` movie-prioritized misses):** recovered **`25/50` (`50%` hit rate!)** → **`574 → 599/870`** scored (`votes_fm>0: 536 → 559` in `catalog.parquet`), including *The Tale of The Princess Kaguya* (`85K`), *Whisper of the Heart* (`229K`), *Tokyo Godfathers* (`56K`), *100 METERS* (`92K`), *5 Centimeters per Second* (`159K`), *HAIKYU!! Dumpster Battle* (`71K`), *Demon Slayer: Infinity Castle* (`116K`), *Gundam Hathaway* (`31K`).
  - **ABSA All-Null Repair & Ensemble:** dropped and re-audited `29/29` recoverable all-null Gemini entries (`n=751 → 758`, `ρ = 0.7029`, `ICC = 0.5855`, `MAE = 0.744`); rebuilt **`absa_ensemble_cache.json` (`763` dual-model profiles, `MAE = 0.738`; `757/780` active in catalog = `97.1%`)**; `why_loved_en`: **`780/780` (100%)**.
  - **AniList Tags & 5/5 Coverage:** `anilist_tags_cache.json` **`1 344 → 1 352`**; **`5/5` observed platforms crossed 500: `489 → 512 / 1 047`** (`{2: 145, 3: 140, 4: 250, 5: 512}`).
  - **Updated Audits:** ABSA v2 (`N=778`, `ρ vs rev_adj = +0.4217` vs `MAL +0.2389`), expanded holdout (`N=908`, niche `<400K N=739`: `West+Rev vs West Δρ=+0.0168 [+0.0059, +0.0288] P(>0)=0.999 ★`, `MAL+Rev vs MAL Δρ=+0.0108 [+0.0010, +0.0205] P(>0)=0.985 ★`), 3-platform All-Time holdout (`N=488`: `West+Rev ρ = 0.5351` vs `MAL 0.4963`, `Δρ=+0.0388`, `P(>0)=0.995 ★`), **Pareto `rev_multiplier=1.0` jumped `0.5086 → 0.5351` (`+0.0265`!)**, **5-year survival (`N=198`): `rev_adj ρ = +0.5740`**.
  - **Russian Localization & Zero-Drift `2019-year`:** aligned `37` overlapping `2019-year` titles to authoritative `mal_score`/`members`, cached all `100%` of `year_2019` posters locally (`0` remote URLs), and expanded `ru_titles_cache.json` (`1 076 → 1 174`, **`1 010/1 047 = 96.5%`** Cyrillic RU titles).
- **Product, UX & EN Parity:**
  - **Data Confidence Tier (`confidence_score 0..100`, `high / medium / low`):** `high: 587, medium: 252, low: 208`, surfaced in `LeaderboardTable`, `AnimeModal`, `catalog.csv`, and `catalog.parquet` (`1 047 × 56`).
  - **Genres, Eras & Studios Map (`/insights/` & `/en/insights/`):** decade CQI vs MAL SVG trend (`1970–2026`), `East−West gap`, avg episodes, high-confidence `%`, genre bars, and top studios (`22` routes in `audit_a11y.py`, `sw.js`, `sitemap.xml`).
  - **Exportable Checklist Progress Card PNG (`1200×630`):** `downloadChecklistCardPng` in `exportCard.js` + `GlobalCatalogView.svelte`.
  - **Smart `Ctrl+K` Command Palette (`Layout.astro`):** themed shelf shortcuts, trope/tag/RU-EN synonym matching (`«таймлуп»`, `«уют»`, `«космос»`, `«детектив»`, etc.), and **`"как X"` / `"like X"`** instant similarity picks.
  - **EN Localization Cleanup:** removed hardcoded Russian strings across `GlobalCatalogView.svelte`, `AnimeGrid.svelte` (added `lang` prop), `AnimeModal.svelte`, `FormulaModal.svelte`, `TimeTestView.svelte`, `SmartToolbar.svelte`, `WhatIfSimulator.svelte`, and `Navbar.svelte`.
- **CI, Tests & Repo Hygiene:**
  - **4-Category Lighthouse CI Gate (`.github/workflows/e2e.yml`):** upgraded to check `performance` (`≥95` Desktop / `≥92` Mobile), **`accessibility ≥ 95`**, **`best-practices ≥ 95`**, and **`seo ≥ 95`** (gzipped).
  - **Tests:** added `tests/test_classification_v113.py` and expanded `tests/test_browser_e2e.py` (EN leak check on `/en/catalog/`, `Checklist PNG`, smart `Ctrl+K` `"таймлуп"` & `"like Frieren"`, `FranchisesHub` search, persistent `"My Preset"` across `/` and `/en/catalog/`, `HypeRadarView` tab, `/insights/` & `/en/insights/`, `PNG 1200×630` in `AnimeModal`).
  - **Safe `git gc`** (zero history rewrite) to pack loose objects.

## [v1.12.0] — 2026-12-23

### Added & Changed
- **Data Coverage & 100% Bilingual/2-Model Blind ABSA:**
  - **Two-Model Blind ABSA Reliability (`Qwen + Gemini 3.5 Flash Lite`, `790/790` cached):** `n=751` matched pairs, composite Spearman **`ρ = 0.7054`** (`+0.0551` vs `v1.11.0`), **`ICC(2,1) = 0.5867`**, `MAE = 0.743`, `bias = -0.571`; rebuilt **`absa_ensemble_cache.json` (`753` dual-model profiles, `748/781` active in catalog, `95.8%`)**.
  - **100% English ABSA Parity:** `translate_absa_en.py --provider gemini` closed the final `27` titles (**`why_loved`: `781` / `why_loved_en`: `781`** in catalog, `790` cached).
  - **Eastern Platform Backfill:** `AniDB 798 → 897` (exhausted mapped catalog, `847` valid, **`+88`** new; `votes_adb>0: 734 → 811` in `catalog.parquet`), `Bangumi 896 → 927/977` (`+31`; `votes_bgm>0: 827 → 849`), `Filmarks 801 → 870` (`555 → 574` valid, `+19`; `votes_fm>0: 521 → 536`). Observed **`5/5` platforms: `472 → 489/978`** (`{2: 80, 3: 138, 4: 271, 5: 489}`).
  - **Tags & Longitudinal Timelines:** `anilist_tags_cache.json` **`1 313 → 1 344`** (`919/978` with `tags_top`); merged real dated reviews from `anilist_reviews_supplement.json` into `scripts/build_rating_timeline_cache.py` (**`8 981` titles, `5 495` with `≥2` years**).
  - **Updated Audits & Reproducibility Notebook:** ABSA v2 blind audit (`N=779`, `ρ vs rev_adj = +0.4209`, `ρ vs MAL = +0.2430`), holdout (`N=898`, niche `<400K N=731`: `West+Rev vs West Δρ=+0.0179 [+0.0072, +0.0293] P(>0)=1.000 ★`, `MAL+Rev vs MAL Δρ=+0.0121 [+0.0029, +0.0216] P(>0)=0.995 ★`), **5-year survival (`N=198`): `rev_adj ρ = +0.5710`** vs `mal_score ρ = +0.3521`, `Pareto rev_multiplier=1.0` peak (`0.5086`); `notebooks/reproduce_honest_cqi.ipynb` re-executed cleanly.
- **5 New Zero-Drift Themed Shelves (`18 → 23` collections, `2 120` slots):** `short-gems` (`≤13` eps, `60`), `psych-mystery` (`60`), `scifi-cyberpunk` (`60`), `grounded-sports` (`40`), and `iyashikei` (`50`). Updated `verify_all_requirements.py`, `test_all_collections.py`, `test_astro_build.py`, `frontend.test.mjs`, and `refresh-data.yml`.
- **Product, UX & Analytics Features:**
  - **Hype & Overrating Radar (`HypeRadarView.svelte`):** unified 2×2 interactive map (`East−West gap × timeline_trend`) with quadrant picks (`Timeless Classics`, `Hidden Sleepers`, `Cooled Hype`, `Polarizing Cults`).
  - **Persistent "My Preset" (`src/utils/customPreset.js`):** saves custom `w_rev / w_cur / w_seq` What-If weights in `localStorage` and applies them consistently across `App.svelte` and `GlobalCatalogView.svelte` (with one-click reset pill).
  - **Hide MV / Promo / Short Films Toggle (`src/utils/moodFilter.js`):** filters MVs, trailers, PVs, and promo shorts without misclassifying genuine feature films (`Spirited Away`, `End of Evangelion`, `Revue Starlight Movie`).
  - **1-Click Share Card PNG (`1200×630`):** added `downloadAnimeCardPng` (`exportCard.js`) + `AnimeShareButton.svelte` across `AnimeModal`, `/anime/[id]/`, and `/en/anime/[id]/`.
  - **Live Dynamic Formula Stats (`src/data/liveFormulaStats.js`):** auto-generated by `scripts/export_dataset_tables.py` so `formulaSpecs.js` never holds stale hardcoded numbers.
  - **Slim `/franchises/` & `/en/franchises/` Hubs:** extracted `FranchisesHub.svelte` + `public/data/franchises_index.json` (`176` series, `93.8 KB`) with instant search, sorting, and 24 SSR cards.
  - **New Routes & Machine-Readable Endpoints:** `/en/privacy/`, `#rank-trajectory` Bump Chart on `/en/lab/`, `/llms.txt`, and `/api/v1/summary.json` (indexed in `sitemap.xml`, `openapi.json`, `api/v1/index.json`, `sw.js`, and `audit_a11y.py`).
  - **Auto-Triggered Winter 2027 Generation:** `.github/workflows/refresh-data.yml` automatically generates Winter 2027 candidates once `date >= 20270115`.
  - **Stricter CI Performance Gates:** raised `.github/workflows/e2e.yml` Lighthouse budgets to **`95` Desktop / `92` Mobile** (gzipped).
- **Browser Extension & Userscript `v1.5.0`:**
  - **Inline Overlay CQI Badges on Shikimori & AniList Card Grids** (`article.c-anime`, `.b-catalog_entry`, `.media-card`, `.entry-card`, `.seasonal-anime`, `a.cover`) with duplicate-card protection and `MutationObserver` support.
  - **2-Model ABSA Disagreement Pill (`±dis · 2M`)** in detail cards & tooltips.
  - **Quick "Compare 1v1 ⚔" Action Link** (`/versus/?a=<mal_id>`) inside the page overlay card.
  - Synced `extension/animetop-honest-cqi.user.js`, bumped `SCHEMA_VERSION = 6` / `manifest.json` / `popup.html` to `v1.5.0`, rebuilt `animetop-extension-v1.5.0.zip` and `animetop-extension-firefox-v1.5.0.zip`.
- **Tests:** added `tests/frontend/v112_features.test.mjs` (`sharedPicks`, `moodFilter`, `customPreset`), `tests/test_franchise_dag_alternative.py`, and Shikimori/AniList card-grid + `Compare 1v1` + `±dis` checks in `tests/test_extension_e2e.py`.

## [v1.11.0] — 2026-12-22

### Added & Changed
- **Data Backfill Across Reviews, Eastern Platforms & Blind ABSA:**
  - `fetch_missing_reviews_anilist.py` added **`1 223` real authored AniList reviews across `245` previously unreviewed titles** (`anilist_reviews_supplement.json`: `345` titles, `2 468` reviews, **`1 332` zero-drift author baselines** after merging `570` newly aligned baselines into `user_means`). Fixed `fetch_anilist_reviews_supplement.py` to stay strictly additive without truncating cached full-body reviews.
  - **`All-Time Reviewer Mean-Centering`:** gaps dropped `53/250 → 3/250` (**98.8% coverage** in Top-250) and `98/500 → 29/500` (**94.2%** across Top-500).
  - **Groq `qwen/qwen3.8-27b` blind ABSA `balanced_v2` (`--no-ref-mal`):** `+252` new profiles (`553 → 805` cached, `0` errors); catalog **`why_loved`: `537 → 784/977`**, **`why_loved_en`: `530 → 757/977`** (added `--provider groq` fallback with 429 key rotation to `translate_absa_en.py`).
  - **Two-Model Blind ABSA Ensemble (`Qwen + Gemini 3.5 Flash Lite`):** completed `+208` pending Gemini audit pairs (`n=530`, composite `ρ=0.6503`, `ICC=0.5114`, `MAE=0.788`, `bias=-0.632`); rebuilt **`absa_ensemble_cache.json` (`330 → 532` dual-model profiles, `530/977` active in catalog)**.
  - **ABSA v2 Blind Audit (`N=782`):** `ρ(ABSA, rev_adj) = +0.4217` vs `ρ(ABSA, MAL) = +0.2445`.
  - **Eastern Backfill:** `AniDB 681 → 798` cached (`590 → 675/977` observed; aborted cleanly on `500: banned`), `Filmarks 504 → 555` valid (`486 → 534/977` observed), `Bangumi 827/977` observed (also wired `fetch_bangumi_cache.py` into `refresh-data.yml`).
  - **Root-Cause Bugfix (`cultural.platform_votes`):** fixed `scripts/build_all_collections.py` so real Bangumi/AniDB/Filmarks vote counts propagate to all 15 main collections, `catalog_index.json`, `catalog_lite.json`, `catalog.csv`, and `catalog.parquet` (`827` Bangumi, `734` AniDB, `521` Filmarks non-zero rows instead of `0`!).
- **Mobile Performance & Realistic Gzipped CI Lighthouse:** slimmed `/` and `/en/` SSR payloads to the first `15` above-the-fold rows with immediate `onMount` hydration and `decoding="sync"` on Top-3 posters; added `scripts/serve_dist_gzip.py` and switched `.github/workflows/e2e.yml` from uncompressed `http-server` to gzipped static serving; raised CI `axe-core` gate to **`--fail-on serious` across all 19 routes**.
- **Product & Viral Features:**
  - **"My Anime Taste" `1200×630` PNG** (`exportCard.js` + `WatchlistDrawer.svelte`): adds Top-3 genres, avg `Δ vs MAL`, favorite studio, and `%` match to the closest Honest CQI preset.
  - **1v1 Duel `1200×630` PNG + Quick Debate Presets** (`LoGH vs FMA:B`, `Steins;Gate vs Clannad: AS`, `Frieren vs HxH 2011`) in `VersusArena.svelte`.
  - **"Two Lists Side-by-Side" (Shared Picks)** mode in `VersusArena.svelte`: enter two AniList/Shikimori nicknames to see overlap, shared favorites, disputes, and Top-10 unwatched titles ranked by dual 5D cosine similarity + Honest CQI.
  - **Enhanced Mood Picker** (`GlobalCatalogView.svelte`): added `short (≤13 eps)` filter (`episodes` now exposed in `catalog_index`/`catalog_lite`), `CQI ≥ 8.2` toggle, `Hide watched` toggle, and **"I'm Feeling Lucky"** random pick button.
  - **Staff & Studio Search in `Ctrl+K`** (`scripts/build_staff_search.py` → `public/data/staff_search.json`, `506` entries).
- **Scientific Transparency & Data Science:**
  - **Executable Notebook (`notebooks/reproduce_honest_cqi.ipynb`):** loads public `catalog.parquet` (or local fallback), plots East vs West scatter, prints `genre_z` leaders, and runs 2000× paired bootstrap CI on `rev_adj` (all cells executed cleanly!).
  - **Expanded Holdout Validation (`N=878`, niche `<400K N=712`):** `West+Rev vs West avg` **`Δρ=+0.0197 [0.0088, 0.0316] P(>0)=0.999`**, `MAL+Rev vs MAL` **`Δρ=+0.0136 [0.0038, 0.0241] P(>0)=0.996`**, `5-year survival N=192` (`rev_adj ρ=+0.453` vs `mal ρ=+0.1415`), `Pareto rev_multiplier=1.0` global peak (`0.5184`).
  - **"Where the Sequel Truly Beat the Original"** net-uplift ranking section (`CQI_rank(sequel) − CQI_rank(root)` after `B_seq`) on `/franchises/` & `/en/franchises/`.
  - **Winter 2027 `t=0` Baseline Preserved:** `evaluate_winter_2027_predictions.py --checkpoint auto` remains honestly `PENDING`.
- **SEO & Engineering Hygiene:**
  - **7 New Static `/en/` Hub Pages (`<html lang="en">`, `hreflang`, `sitemap.xml`):** `/en/franchises/`, `/en/creators/`, `/en/lab/`, `/en/versus/`, `/en/tierlist/`, `/en/explore/`, `/en/developers/`. Added `initialLang` props to `VersusArena`, `SimilarityGraph`, and `TierListBuilder`.
  - **Separate `/feed-gems.xml` RSS 2.0 Feed** (Top-25 niche gems `<200K`).
  - **Principled `ALTERNATIVE` Graph Rule** in `franchise_dag.py`: links `MOVIE`/`SPECIAL`/`OVA` entries without `PREQUEL`/`PARENT` ancestors to higher-popularity `TV` counterparts (`MAL 7472` `Gintama - The Movie` → `franchise_id=918`, `discount=0.10`, verified across 13 cached movie/special entries).
  - **Poster MD5 Dedup Guard** for `Douluo Dalu:` mini-arcs in `scripts/build_all_collections.py`.

## [v1.10.0] — 2026-12-22

### Added & Changed
- **Scaled Catalog (`662 → 978` unique titles, `1 267 → 1 850` slots):** `All-Time 400 → 500` (`LoGH` #1, `Joe 2` #2, `Clannad: AS` #3, `Steins;Gate` #4, `FMA:B` #5 — all 5/5 platforms in Top-5!), annual tops `2020–2026` `50 → 100`, `era-2010s 80 → 130`, `era-2000s 34 → 50`, `era-classic 23 → 30`, `movies-top 75 → 100`, `niche-gems 75 → 100`, `donghua-top 30 → 40`; `285` posters restored/fetched (`77` new AniList covers + `262+23` archived JPGs).
- **Major Metadata & Eastern Coverage Backfill:** Bangumi `599 → 896` (`826/978` observed in catalog), AniDB `518 → 645` valid (`589/978` observed), Filmarks `428 → 504` valid (`485/978` observed), AniList tags `1 031 → 1 313` (`901/978` with `tags_top`), AniList staff `580 → 1 005` (`675` directors, `568` composers), Shikimori RU `833 → 1 076` (`914/978` Cyrillic).
- **Two-Model Blind 5D ABSA Ensemble (`Qwen + Gemini 3.5 Flash Lite`):** `scripts/build_absa_ensemble.py` → `data/absa_ensemble_cache.json` (**`330` dual-model blind profiles**, `328` active in catalog; per-axis bias-aligned `0.5·Qwen + 0.5·Gemini_aligned`, aligned `MAE = 0.735`). Inter-model reliability grew sharply at `n=330` (vs `n=98`): composite **`ρ = 0.6500`**, **`ICC(2,1) = 0.5076`**, **`MAE = 0.759`**, `pacing ρ = 0.7329`, `sound ICC = 0.7209`, `animation ICC = 0.6979`. Wired into `enricher.py` / `catalog_index.json` (`absa_models`, `absa_disagreement`). *(Remaining 209 pending titles skipped cleanly when Gemini API returned `HTTP 400 FAILED_PRECONDITION` location error.)*
- **Mobile Performance & Slim Subpages:** trimmed `src/styles/global.css` from 20 `.woff2` subsets (`cyrillic-ext`/`vietnamese`/`latin-ext`/`latin`) down to `latin-{400..800}.css` (zero visual loss for RU/EN); slimmed `/versus/`, `/explore/`, and `/tierlist/` SSR props to 30–36 lean items with async `catalog_lite.json` hydration (including `similar_to` edges).
- **Static English SEO Pages (`/en/`, `/en/catalog/`, `/en/anime/[id]/`):** true `<html lang="en">` SSR pages with English metadata, `hreflang="ru" / "en" / "x-default"` alternates (`Layout.astro`), `sitemap.xml` entries, and zero-CLS hydration. Finished remaining RU strings in `?lang=en` (`pluralizeTitles`, `formatAspectLabel`, `formatReleaseType`, `formatCulturalBadge`, `formatEdtBadge`, `LeaderboardTable`, `App.svelte`).
- **Open Research Exports (`CSV` & `Parquet`):** `scripts/export_dataset_tables.py` emits `public/data/catalog.csv` (`534.1 KB`) and `public/data/catalog.parquet` (`263.4 KB`), mirrored to `/api/v1/catalog.{csv,parquet}`, `openapi.json`, `api/v1/index.json`, and `/developers/`.
- **Zero-Touch Winter 2027 Generator (`scripts/fetch_season_candidates.py`):** CLI `--season WINTER --year 2027 --limit 120` wired as an optional dispatch input in `.github/workflows/refresh-data.yml`.
- **Top-15 Rank Trajectory Bump Chart (`/lab/#rank-trajectory`)** reading `rank_history_summary.json` (1-week baseline cards now, automatic multi-week SVG trajectories once `≥ 2` snapshots exist), linked from `/feed.xml`.
- **Studio vs Studio `1200×630` PNG Export** (`VersusArena.svelte`) for sharing studio 5D fingerprints.
- **Browser Extension & Userscript `v1.4.0`:** added `RU / EN` summary toggle (`why_loved_en` vs `why_loved`), `z_genre` badge, fixed popup header `v1.2 → v1.4`, exposed `zg` in `/api/v1/lookup.json`, bumped `SCHEMA_VERSION = 5`, synced `animetop-honest-cqi.user.js`, rebuilt `animetop-extension-v1.4.0.zip` and `animetop-extension-firefox-v1.4.0.zip`.
- **Automated `axe-core` WCAG 2.1 AA Audit (`scripts/audit_a11y.py`):** added pinned `axe-core 4.14.1` `devDependency` and CI step in `.github/workflows/e2e.yml` covering all 12 main & `/en/` routes.
- **Updated `public/sw.js` (`animetop-v1.10.0`), `package.json`, `pyproject.toml`, `docs/LAUNCH_POST_DRAFT.md`, and `extension/CHROMEWEBSTORE.md`.**

## [v1.9.0] — 2026-12-22

### Added & Changed
- **Live `refresh-data.yml` Dry Run Verified:** run `50957626431` passed end-to-end in `3m04s` (Shikimori, Filmarks, AniDB, Winter 2027 radar/eval, 18 collections, rank snapshot, OOT, `verify_all_requirements`, `pytest`).
- **Inter-Model Blind ABSA Reliability Audit (`Qwen` vs `Gemini 3.5 Flash Lite`):** `scripts/audit_absa_inter_model.py` → `data/absa_inter_model_report.json` (`n=98` matched blind profiles, `ref_mal_omitted=true`, composite `ρ=0.5669`, `pacing ρ=0.7265`, `sound ρ=0.6613`, `animation ρ=0.6166`, `ICC=0.3851`, `MAE=0.859`, `bias=-0.614` Gemini stricter), rendered on `/lab/`.
- **100% `RU / EN` Parity (Zero-CLS):** translated `533/533` `why_loved` / `main_complaint` summaries into `data/absa_en_cache.json` via `gemini-3.5-flash-lite` (`scripts/translate_absa_en.py`); localized all 18 collection `label_en` / `status_badge_en` / `description_en`, hero banner, `SeasonSelector`, `ModalOverviewTab`, `GlobalCatalogView`, and `VersusArena`. Removed silent `navigator.language` hydration flip caught by CI Lighthouse (`CLS 0.99 → ~0.02`); switching works via `?lang=en`, `localStorage`, and the header toggle.
- **Scaled Catalog (`580 → 662` unique titles, `1 030 → 1 267` slots):** expanded `all-time` `250 → 400`, `era-2010s` `50 → 80`, `era-2000s` `30 → 34`, `era-classic` `20 → 23`, `movies-top` `50 → 75`, `niche-gems` `50 → 75`; restored `76` cached posters automatically from `data/posters_archive/`; ABSA `v2` matched profiles rose `534 → 540`.
- **Genre-Relative Honest CQI (`z_genre`):** computed per-genre z-score across the catalog and added **"Within Genre (`z_genre`)"** sorting in `/catalog/`.
- **Tier-List Maker (`/tierlist/`):** interactive `S / A / B / C / D` builder with `localStorage` persistence, auto-fill from watchlist/Top-16, and one-click `1200×630` Canvas PNG export.
- **Interactive 5D Similarity Graph (`/explore/`):** radial cluster explorer combining 5D ABSA cosine similarity, genre Jaccard, and LLM `similar_to` mentions.
- **Studio vs Studio Head-to-Head Mode (`/versus/`):** compare `Kyoto Animation`, `Madhouse`, `ufotable`, `Shaft`, etc. by average CQI, `Δ vs MAL`, `% ≥ 8.5`, 5D studio fingerprint, and top titles.
- **Single-Row `Navbar` (`1280px`) & `/developers/` Subpath Fix:** compact `"Разделы / Explore ▾"` dropdown menu keeping the header single-row at `1280px`; fixed public `/animetop` snippet URLs on `/developers/`.
- **OpenAPI 3.1 Specification (`/api/v1/openapi.json`):** generated automatically in `astro.config.mjs` and linked from `/developers/`.
- **Store Submission Readiness (`/privacy/` + Branding Assets):** added zero-tracking `/privacy/` page plus `icon_128x128.png`, `promo_tile_440x280.png`, and `marquee_1400x560.png` in `docs/store/` (`scripts/generate_store_assets.py`).
- **Weekly Rank History Archive (`data/history/`):** `scripts/archive_rank_history.py` seeded `2026-W52.json` (`400` entries) and `public/data/rank_history_summary.json`, wired into `refresh-data.yml`.
- **Winter 2027 Multi-Checkpoint Tracker (`week2 / week6 / final`):** upgraded `evaluate_winter_2027_predictions.py` to record timestamped checkpoint evaluations once aired.
- **Mobile Lighthouse Budget & Internal Link Auditor:** added `scripts/check_dist_links.py` (`0` broken links across all HTML pages) and Mobile Lighthouse CI gate in `.github/workflows/e2e.yml`.
- **Updated `public/sw.js` (`animetop-v1.9.0`), `Ctrl+K` Command Palette, and `sitemap.xml` (`/tierlist/`, `/explore/`, `/privacy/`).**

## [v1.8.0] — 2026-12-22

### Added & Changed
- **3 New Zero-Drift Themed Collections (`15 → 18`):** added `movies-top` (Top-50 Movies & Specials), `niche-gems` (Top-50 Niche Gems `<200K` members), and `donghua-top` (Top-30 Chinese Donghua) with identical scores vs `all-time` (`SeasonSelector` section 5).
- **Lean `catalog_lite.json` & Command Palette (`Ctrl+K` / `Cmd+K` / `/`):** global keyboard launcher in `Layout.astro` and async `/catalog/` hydration now load compact `catalog_lite.json` instead of full `1.5 MB` `catalog_index.json`.
- **1v1 Battle Arena & Higher/Lower Quiz (`/versus/`):** shareable head-to-head duels (`?a=&b=`) with 5D aspect comparison and a `localStorage`-persisted Higher/Lower Honest CQI quiz.
- **Developers Hub (`/developers/`):** complete static API v1 reference, interactive searchable iframe embed preview, SVG badge builder, and one-click copy snippets.
- **Winter 2027 `t=0` Forecast Tracker:** locked baseline `data/winter_2027_predictions_t0.json` (`37/40` predicted, SHA-256 checksum) + `scripts/evaluate_winter_2027_predictions.py` + live tracker card on `/lab/`.
- **ABSA `balanced_v2` Blind Calibration Audit & East/West Confidence Gating:** `scripts/audit_absa_v2.py` → `data/absa_calibration_report.json` (`531+` blind profiles, `ref_mal_omitted=true`, `ρ(ABSA, rev_adj)=+0.3622` > `ρ(ABSA, MAL)=+0.2472`) + `minVotes` filter, vote badges, and `1/3` single-platform flag in `EastWestClashView`.
- **ABSA & Review Supplement:** wired `data/anilist_reviews_supplement.json` into `build_absa_llm_cache.py` and fetched `+48` real AniList reviews across previously unreviewed titles (`+3` new blind `balanced_v2` profiles, `553` cached total).
- **Expanded `RU / EN` Parity, Era Progress & Full Backup:** completed `RU / EN` translations across `SmartToolbar`, `Navbar`, `GlobalCatalogView`, `TimeTestView`, `WhatIfSimulator`, `WatchlistDrawer`, `/versus/`, and `/developers/`; added per-era/collection progress bars and full JSON Backup Export/Import (`watchlist`, `bookmarks`, `lang`, `versusBestStreak`).
- **SEO, a11y, CI & OSS Launch Kit:** `rel="canonical"`, `og:url`, skip-to-content link, Lighthouse Desktop budget in `e2e.yml`, `refresh-data.yml` upgraded to `18` collections + `fetch_anidb_cache.py --limit 15` + Winter 2027 evaluation, `scripts/capture_store_screenshots.py`, `docs/ARCHITECTURE.md` (Mermaid), `CONTRIBUTING.md`, `SECURITY.md`, GitHub issue templates, and `docs/LAUNCH_POST_DRAFT.md`.
- **Non-destructive Git Compaction:** ran `git gc --aggressive` (loose objects compacted from `344 / 112.52 MiB` down to `0`).

## [v1.7.0] — 2026-12-22

### Fixed (Critical & Functional Bugs)
- **Fixed broken posters under GitHub Pages subpath (`/animetop/`):** eliminated double `/animetop/animetop/posters/*.webp` prefix on all `580` `/anime/[id]/` pages, SSR `/catalog/`, and homepage `<link rel="preload">` (`astro.config.mjs`, `Layout.astro`, `anime/[id].astro`, `imageFallback.js` `resolvePosterUrl`).
- **Fixed all `107` dead `.jpg` poster references on `/franchises/`:** `optimizeDistAssets()` now walks all `.html`, `.json`, `.js`, and `.xml` files in `dist/` with an idempotent prefix-aware regex.
- **Added inline SVG `onerror` fallbacks** on static `<img>` elements in `/anime/[id]/` and `/franchises/`.
- **Slashed `/catalog/` HTML from `2.65 MB` → `~120 KB`:** `catalog.astro` passes a lean 60-card SSR projection and `GlobalCatalogView.svelte` hydrates full `catalog_index.json` asynchronously.
- **Fixed `?lang=en` loss in `urlState.js`**, auto-loading `globalCatalog` on `#taste=...`, immediate `ensureActiveFullData()` + global lookup for `?anime=`, preset-accurate `capC` in What-If (`0.00 / 0.36 / 0.42`), raw backticks in `/lab/` and `TimeTestView`, stale `12` collections label, and unified version strings (`v1.7`).

### Added & Changed
- **LLM-ABSA `balanced_v2` catalog backfill:** expanded `why_loved` and `main_complaint` from `262/580 (45.2%)` to **`530/580 (91.4%)`** and `similar_to` to **`524/580 (90.3%)`** across the entire catalog via Groq `qwen/qwen3.8-27b` (`+272` updated, zero `Ref MAL`).
- **Eastern platform polish:** added `+2` AniDB (`518/554` valid — 100% of Fribb-mappable titles) and `+3` Filmarks (`428/603` valid — 0 uncached left in active 580).
- **Winter 2027 Pre-Season Staff Radar:** `scripts/fetch_winter_2027_radar.py` → `public/data/winter_2027_radar.json` (`40` AniList GraphQL titles, `37` matched with historical director/composer/writer/studio/prequel pedigree), integrated into `/catalog/`.
- **Enhanced `/anime/[id]/` and `/creators/`:** inline SVG rating timeline chart, `1v1` compare deep link, clickable creator & franchise anchor links, **Director × Studio duos**, and **creator vs studio median**.
- **RSS Feed (`/feed.xml`), Embed Widget (`/embed/[id]/`) & SVG Badges (`/badge/[id].svg`):** zero-git-bloat build outputs wired into `api/v1/index.json` and `Layout.astro`.
- **Expanded `RU / EN` i18n across subpages & modals** (`/catalog/`, `/franchises/`, `/creators/`, `/lab/`, `/anime/[id]/`, `AnimeModal`, `CompareModal`, `FormulaModal`, `WatchlistDrawer`), plus **archive watch progress** and **shareable `#pick=...` top-10 links** in `/catalog/`.
- **Extension & Userscript `v1.3.0`:** **Firefox MV3** (`browser_specific_settings.gecko` + `animetop-extension-firefox-v1.3.0.zip`), **Bangumi / AniDB / Filmarks** overlays via `/api/v1/east-lookup.json`, live `chrome.storage.onChanged` updates, sub-route filter, toggleable MAL Top sort restore, and synced `animetop-honest-cqi.user.js`.
- **Lossless gzip review storage:** replaced tracked `data/full_aggregated_reviews.json` (`61.76 MB`) with `data/full_aggregated_reviews.json.gz` (`20.36 MB`, zero GitHub `>50 MB` warning, transparent fallback in all Python readers).
- **Dedicated E2E & Subpath QA workflow (`.github/workflows/e2e.yml`):** builds with `ASTRO_BASE=/animetop/`, checks zero double base prefixes / dead `.jpg` refs / `/catalog/` size, and runs Playwright browser + extension E2E tests.
- **Safer `rank_diff.json` rotation:** `update_rank_snapshot.py` preserves baseline snapshot unless it is `≥ 6` days old (or `--force-snapshot`).
- **Synced `README.md`, `collections_manifest.json` (`Осень 2026` finalized `22.12.2026`), and `public/sw.js` (`animetop-v1.7.0`).**

## [v1.6.0] — 2026-12-22

### Added & Changed
- **Creators Hub (`/creators/`):** fetched real AniList staff graph (`data/anilist_staff_cache.json`, `580/580` entries: `397` directors, `347` composers) and built rankings by average Honest CQI and Δ vs MAL.
- **Open Validation Lab (`/lab/`):** interactive SVG Pareto curves (`rev_multiplier` peak at `1.0×`, `C_max` trade-off), 2000x paired bootstrap 95% CI forest plot (`p < 0.05` on niche `<400K`), 5-year longitudinal survival, and biggest divergences vs MAL.
- **Tonight's Pick Wizard (`/catalog/`):** instant top-5 picker by format, era, and vibe/trope with `why_loved` summaries.
- **Fall 2026 live refresh (`2026-12-22`):** updated all 50 active Fall 2026 entries from AniList GraphQL (`Steel Ball Run`, `Apothecary Diaries S3`, `Aoashi S2` transitioned to `Finished Airing`).
- **Backfilled 5/5 remaining ABSA `why_loved` profiles** (`17074`, `41402`, `50346`, `40748`, `50796`) via Groq `qwen/qwen3.8-27b` (`balanced_v2`, `ref_mal_omitted: true`) — All-Time now **`248/250`** (remaining 2 have 0 reviews upstream).
- **Fixed `anilist-lookup.json` to 100% coverage** (`580/580` entries including 16 `10xxxxxx` donghua/specials with internal IDs) and added compact 4-preset scores (`ps`) to `lookup.json`.
- **Browser Extension & Tampermonkey `v1.2.0`:** popup preset switcher (`Curator` / `Critics` / `Reviews` / `HoF`), lazy 5D ABSA mini-charts + `Bangumi/AniDB/Filmarks` + `why_loved` from `/api/v1/anime/{id}.json`, MAL Top Anime one-click `Sort by Honest CQI` button, `extension/CHROMEWEBSTORE.md`, `scripts/package_extension.py` (`animetop-extension-v1.2.0.zip`), and Playwright E2E test (`tests/test_extension_e2e.py`).
- **Expanded `RU / EN` i18n** (`?lang=en`, `<html lang>`, `SmartToolbar`, `Navbar`, `LeaderboardTable`, `App` chrome).
- **Polished `OG` cards, `rank_diff.json`, and PWA `sw.js`:** human-readable format labels (`TV`, `Movie / Special`, `ONA`), clipped top accent bar inside rounded card, tie-break noise filtering (`|score_delta| >= 0.005`), and `stale-while-revalidate` caching for `/api/v1/` and `/franchises/`, `/creators/`, `/lab/`.

## [v1.5.0] — 2026-12-22

### Added & Changed
- **GitHub Metadata & Actions (Node 24):** updated repository description and topics, published Release `v1.4.2`, upgraded all 3 workflows to `checkout@v7`, `pnpm/action-setup@v6`, `setup-node@v7`, `setup-python@v7`, `upload-artifact@v7`, `upload-pages-artifact@v5`, `deploy-pages@v5`, and `create-pull-request@v8`.
- **Lighthouse Mobile `92 → 100/100`:** deferred full collection JSON hydration via `requestIdleCallback`, scoped heavy `backdrop-blur` to `sm:`+ viewports, and added `perf-card` content-visibility on `/catalog/` & `/franchises/`. Mobile `TBT` dropped `355ms → 65ms` (`CLS = 0`, Desktop remains `100/100`).
- **Full-Catalog Holdout (`n = 551`), Pareto Sweep & 5-Year Survival (`n = 145`):**
  - On niche titles `<400K` (`n = 425`), `rev_adj` achieves **statistically significant `p < 0.05`**: `West + rev_adj` vs `West avg` `Δρ = +0.0297` (`[+0.0098, +0.0511]`, `P(>0) = 0.999`); `MAL + rev_adj` vs `MAL` `+0.0195` (`[+0.0024, +0.0377]`, `P(>0) = 0.988`).
  - Pareto sensitivity sweep confirmed `rev_multiplier = 1.0` is the exact peak (`ρ = 0.5278`).
  - Non-eastern 5-year longitudinal survival (`n = 145`): `rev_adj` correlates `ρ = +0.4542` with late review mean (`passion_adj`: `+0.1108` vs `mal_score`: `+0.0225`).
- **Data backfill:** fetched 12 new valid AniDB entries (`516/552` cached).
- **Static JSON API v1 (`dist/api/v1/`):** zero-git-bloat build-time endpoints (`index.json`, `catalog.json`, `top50.json`, `lookup.json`, `anilist-lookup.json`, `anime/{mal_id}.json`).
- **OpenGraph `1200×630` JPEG cards (`dist/og/`):** generated via Pillow (`scripts/generate_og_cards.py`) for `/`, `/catalog/`, `/franchises/`, and every `/anime/[id]/` page with `twitter:card = summary_large_image`.
- **Franchises Hub (`/franchises/`):** chronological watch orders, funnel discounts, and inline SVG quality curves per franchise.
- **Weekly Rank Diff (`scripts/update_rank_snapshot.py`):** tracks risers/fallers (`data/rank_snapshot.json` + `public/data/rank_diff.json`), wired into `refresh-data.yml` and rendered in the dashboard hero when changes exist.
- **RU / EN i18n switcher (`src/utils/i18n.js`):** lightweight dictionary toggle in Navbar, persisted in `localStorage`.
- **Shareable Taste Compatibility (`src/utils/tasteShare.js`):** encodes top 25 rated IDs into `#taste=...` URL hash for backend-free friend matching inside `WatchlistDrawer`.
- **Browser Extension MV3 (`extension/`):** lightweight Chrome/Edge/Brave Manifest V3 overlay displaying Honest CQI, `Δ vs MAL`, archive rank, and badges on MAL, Shikimori, and AniList (including SPA navigation).

## [v1.4.2] — 2026-12-20

### Added & Changed
- Added 2000x paired bootstrap 95% confidence intervals and niche (`<400K` root members, `n = 80`) slice to `connoisseur_holdout_benchmark` in `src/animetop/core/validation.py` and `oot_ablation_report.json`.
- Framed `passion_adj` and `peak_adj` explicitly as editorial curatorial tilt additives rather than predictors of eastern connoisseur consensus (`Δρ = -0.0852`, 95% CI `[-0.1381, -0.0360]`, `P(>0) = 0.001`).
- Documented `curator_rev_blend` vs `constant_mean` / `loo_prior_only` as an explicit RMSE vs ranking trade-off (`+0.0173` RMSE vs LOO anchor, `-74.6%` RMSE vs raw early reviews, Spearman `0.1786`).
- Extended synthetic-token guardrail test (`test_zero_synthetic_legacy_reviews_anywhere`) to cover `data/absa_llm_cache.json` (`549` entries; `61469` Steel Ball Run verified clean) and added `test_oot_report_has_bootstrap_cis_and_honest_tradeoff`.
- Measured production `dist/` via Lighthouse: Desktop **`100/100`** (`FCP 0.3s`, `LCP 0.3s`, `CLS 0.001`, `TBT 29ms`), Mobile **`92/100`** (`FCP 1.1s`, `LCP 1.1s`, `CLS 0`, `TBT 355ms`); updated `scripts/audit_perf.py` to report cold/warm Chromium phases transparently.
- Added `dry_run` input to `.github/workflows/refresh-data.yml` and verified a live `workflow_dispatch` run (`#50623996076`, green, `114 passed`).

### Maintenance Notice (Git History Rewrite)
- On `2026-12-20`, `1,977` already-deleted candidate poster JPGs were removed from git history via `git-filter-repo` (shrinking `.git` from **`251.04 MB` → `69.84 MB`, `-72.2%`**) with an identical `HEAD^{tree}` (`ef90ed0e30c60611629586a78ef9b6119c91d3d0`).
- `master` (`dade91b → df05613`) and tags `v1.3.0`–`v1.4.2` were updated via `--force-with-lease`. **If you cloned this repository prior to `2026-12-20`, create a fresh clone** (`git pull --ff-only` will fail). Any leftover gitignored local `data/posters_archive/` directory (`~94 MB`) can be safely deleted if no longer needed.
- `data/full_aggregated_reviews.json` (`61.32 MB` uncompressed, `~20.2 MB` zlib-packed in git) is intentionally kept outside Git LFS so CI and `refresh-data.yml` can read it directly without `git lfs pull`.

## [v1.4.1] — 2026-12-20
- Removed legacy hardcoded synthetic reviews from `scripts/apply_episodes_data_driven.py` and added a regression guard test.
- Added polite AniList authored reviews supplement (`scripts/fetch_anilist_reviews_supplement.py`, `1,192` reviews, `760` zero-drift author baselines), lifting active `Reviewer Mean-Centering` to **`245/250` (`98%`)** of All-Time and **100% of Top-12**.
- Added `production_prior_oot` and zero-leakage `connoisseur_holdout_benchmark`.
- Fixed `scripts/audit_perf.py` FCP measurement (removed fake `0ms` fallback).
- Fixed `refresh-data.yml` (`real_mal_reviews.parquet` timeline guard, `--ignore` for dist/E2E tests in data-only runs, `12 → 15` collections).

## [v1.4.0] — 2026-12-20
- Upgraded offline LLM-ABSA cache to `balanced_v2` (without `Ref MAL`), expanded Filmarks/Bangumi/AniDB/RU/tropes/tags coverage across 15 collections (`900` entries, `579` unique anime).
- Added Global Catalog `/catalog/`, East vs West clash, Time-Test, 5D recommendations, Shikimori/AniList import, PWA manifest/service worker, JSON-LD SEO pages, and `refresh-data.yml`.
- Removed `1,982` unused candidate poster JPGs from `public/posters/`.

## [v1.3.0] — 2026-12-18
- Five real platforms (MAL, AniList, Bangumi, AniDB, Filmarks), 300 Groq `qwen/qwen3.8-27b` LLM-ABSA profiles, All-Time Top-250, global catalog index, PNG/PTW exports, CI and GitHub Pages workflows.
