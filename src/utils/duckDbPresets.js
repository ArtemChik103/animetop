/**
 * Prebuilt DuckDB-WASM SQL query presets extracted from DuckDbSandbox.svelte.
 * Queries run client-side against `anime` (catalog.parquet) and `reading` (reading.parquet).
 */

export const DUCKDB_PRESETS = [
  {
    id: 'top_cqi_vs_mal',
    labelRu: 'Топ-15 CQI vs MAL',
    labelEn: 'Top-15 CQI vs MAL',
    sql: `SELECT global_rank, title_en, year, studio, ROUND(mal_score, 2) AS mal, ROUND(cqi_rank, 2) AS cqi, ROUND(delta_vs_mal, 2) AS delta
FROM anime
ORDER BY cqi_rank DESC
LIMIT 15;`,
  },
  {
    id: 'east_west_gap',
    labelRu: 'Разрыв Восток − Запад',
    labelEn: 'Biggest East−West Gaps',
    sql: `SELECT title_en, year, members, ROUND(z_east, 2) AS z_east, ROUND(z_west, 2) AS z_west, ROUND(z_east - z_west, 2) AS ew_gap
FROM anime
WHERE members >= 25000 AND z_east IS NOT NULL AND z_west IS NOT NULL
ORDER BY ABS(z_east - z_west) DESC
LIMIT 15;`,
  },
  {
    id: 'hidden_gems',
    labelRu: 'Нишевые находки (<200K)',
    labelEn: 'Niche Gems (<200K)',
    sql: `SELECT title_en, year, members, ROUND(cqi_rank, 2) AS cqi, ROUND(mal_score, 2) AS mal, ROUND(delta_vs_mal, 2) AS delta
FROM anime
WHERE is_hidden_gem = true AND members < 200000
ORDER BY cqi_rank DESC
LIMIT 15;`,
  },
  {
    id: 'reading_formats',
    labelRu: 'Чтение: манга vs манхва',
    labelEn: 'Reading: Formats Avg',
    sql: `SELECT reading_category, COUNT(*) AS titles, ROUND(AVG(cqi_rank), 3) AS avg_cqi,
       ROUND(AVG(score_anilist), 2) AS avg_al, ROUND(AVG(score_bangumi), 2) AS avg_bgm
FROM reading
GROUP BY reading_category
ORDER BY avg_cqi DESC;`,
  },
  {
    id: 'studio_mean',
    labelRu: 'Студии (n ≥ 10)',
    labelEn: 'Studios Mean CQI (n≥10)',
    sql: `SELECT studio, COUNT(*) AS n, ROUND(AVG(cqi_rank), 3) AS mean_cqi,
       ROUND(AVG(delta_vs_mal), 3) AS mean_delta
FROM anime
WHERE studio IS NOT NULL AND studio != '' AND studio != 'Unknown'
GROUP BY studio
HAVING COUNT(*) >= 10
ORDER BY mean_cqi DESC
LIMIT 15;`,
  },
  {
    id: 'hype_drops_2026',
    labelRu: 'Просадки хайпа 2026',
    labelEn: '2026 Hype Drops',
    sql: `SELECT title_en, studio, ROUND(mal_score, 2) AS mal, ROUND(cqi_rank, 2) AS cqi,
       ROUND(cqi_rank - mal_score, 2) AS cqi_minus_mal, confidence_tier
FROM anime
WHERE year = 2026 AND mal_score >= 7.5
ORDER BY (cqi_rank - mal_score) ASC
LIMIT 15;`,
  },
  {
    id: 'top_adapted_pairs',
    labelRu: 'Лучшие экранизации',
    labelEn: 'Top Adapted Pairs',
    sql: `SELECT r.en AS source_title, r.reading_category AS fmt, ROUND(r.cqi_rank, 2) AS source_cqi,
       ROUND(a.cqi_rank, 2) AS anime_cqi, ROUND(a.cqi_rank - r.cqi_rank, 2) AS adapt_delta, a.studio
FROM reading r
JOIN anime a ON r.anime_mal_id = a.mal_id
WHERE r.anime_mal_id IS NOT NULL
ORDER BY (a.cqi_rank - r.cqi_rank) DESC
LIMIT 15;`,
  },
  {
    id: 'format_summary',
    labelRu: 'Сводка по форматам',
    labelEn: 'Format Breakdown',
    sql: `SELECT format_type, COUNT(*) AS n, ROUND(AVG(cqi_rank), 3) AS avg_cqi,
       ROUND(AVG(mal_score), 3) AS avg_mal, ROUND(AVG(retention_rate), 1) AS avg_ret
FROM anime
GROUP BY format_type
ORDER BY n DESC;`,
  },
  {
    id: 'sequel_vs_root_ip',
    labelRu: 'Сиквел vs S1 (IP)',
    labelEn: 'Sequel vs Own S1',
    sql: `SELECT r.title_en AS root_title, COUNT(*) AS sequels,
       ROUND(AVG(s.mal_score - r.mal_score), 3) AS avg_d_mal,
       ROUND(AVG(s.cqi_rank - r.cqi_rank), 3) AS avg_d_cqi
FROM anime s
JOIN anime r ON s.franchise_id = CAST(r.mal_id AS VARCHAR)
WHERE s.is_sequel = true AND s.mal_id != r.mal_id AND r.members >= 50000
GROUP BY r.title_en
HAVING COUNT(*) >= 2
ORDER BY avg_d_cqi ASC
LIMIT 15;`,
  },
  {
    id: 'sakuga_west_lift',
    labelRu: 'Сакуга и перевес Запада',
    labelEn: 'Sakuga West Lift',
    sql: `SELECT title_en, year, ROUND(absa_animation, 2) AS anim, ROUND(absa_plot, 2) AS plot,
       ROUND(z_east - z_west, 2) AS ew_gap, ROUND(cqi_rank - mal_score, 2) AS cqi_minus_mal
FROM anime
WHERE members >= 50000 AND absa_animation >= 8.5 AND z_east IS NOT NULL AND z_west IS NOT NULL
ORDER BY (z_east - z_west) ASC
LIMIT 15;`,
  },
  {
    id: 'missing_platform_ci',
    labelRu: 'ДИ и смещение по obs (2..5)',
    labelEn: 'Missing-Platform CI (obs 2..5)',
    sql: `SELECT (LENGTH(observed_platforms) - LENGTH(REPLACE(observed_platforms, '|', '')) + 1) AS obs_count,
       COUNT(*) AS n, ROUND(AVG(cqi_rank), 3) AS avg_cqi,
       ROUND(AVG(delta_vs_mal), 3) AS avg_delta,
       ROUND(AVG(ci_95_high - ci_95_low), 4) AS avg_ci95_width
FROM anime
WHERE observed_platforms IS NOT NULL AND observed_platforms != ''
GROUP BY 1
ORDER BY 1 ASC;`,
  },
  {
    id: 'divisive_2020_2026',
    labelRu: 'Самые спорные 2020–2026',
    labelEn: 'Most Divisive 2020–2026',
    sql: `SELECT title_en, year, members, ROUND(z_east - z_west, 2) AS ew_gap,
       ROUND(absa_disagreement, 2) AS absa_mae, ROUND(delta_vs_mal, 2) AS delta
FROM anime
WHERE year >= 2020 AND members >= 25000 AND z_east IS NOT NULL AND z_west IS NOT NULL AND absa_disagreement IS NOT NULL
ORDER BY (ABS(z_east - z_west) * (1 + absa_disagreement)) DESC
LIMIT 15;`,
  },
  {
    id: 'pre2000_classic_gaps',
    labelRu: 'Классика <2000 без восточных платформ',
    labelEn: 'Pre-2000 Classics w/ Gaps',
    sql: `SELECT title_en, year, ROUND(cqi_rank, 3) AS cqi, ROUND(mal_score, 2) AS mal,
       observed_platforms
FROM anime
WHERE year < 2000 AND (LENGTH(observed_platforms) - LENGTH(REPLACE(observed_platforms, '|', '')) + 1) < 5
ORDER BY cqi_rank DESC
LIMIT 20;`,
  },
  {
    id: 'studio_adaptation_pairs',
    labelRu: 'Лифт экранизаций по студиям',
    labelEn: 'Adaptation Lift by Studio',
    sql: `SELECT a.studio, COUNT(*) AS n_pairs,
       ROUND(AVG(r.cqi_rank), 3) AS avg_src_cqi,
       ROUND(AVG(a.cqi_rank), 3) AS avg_anime_cqi,
       ROUND(AVG(a.cqi_rank - r.cqi_rank), 3) AS avg_delta
FROM reading r
JOIN anime a ON CAST(r.anime_mal_id AS VARCHAR) = CAST(a.mal_id AS VARCHAR)
WHERE r.anime_mal_id IS NOT NULL AND a.studio != 'Unknown'
GROUP BY a.studio
HAVING COUNT(*) >= 4
ORDER BY avg_delta DESC
LIMIT 20;`,
  },
  {
    id: 'ew_flip_by_decade',
    labelRu: 'Переворот Восток−Запад по эпохам',
    labelEn: 'East−West Flip by Decade',
    sql: `SELECT (FLOOR(year / 10) * 10)::INT || 's' AS decade,
       COUNT(*) AS n,
       ROUND(AVG(z_east - z_west), 3) AS mean_ew,
       ROUND(AVG(CASE WHEN is_sequel = false THEN z_east - z_west END), 3) AS standalone_ew,
       ROUND(100.0 * AVG(CASE WHEN z_east > z_west THEN 1.0 ELSE 0.0 END), 1) AS east_higher_pct
FROM anime
WHERE year >= 1960 AND z_east IS NOT NULL AND z_west IS NOT NULL
GROUP BY 1
ORDER BY 1 ASC;`,
  },
  {
    id: 'genre_adaptation_delta',
    labelRu: 'Δ экранизаций по жанрам',
    labelEn: 'Adaptation Delta by Genre',
    sql: `SELECT a.primary_genre AS genre,
       COUNT(*) AS n_pairs,
       ROUND(AVG(r.cqi_rank), 3) AS avg_src_cqi,
       ROUND(AVG(a.cqi_rank), 3) AS avg_anime_cqi,
       ROUND(AVG(a.cqi_rank - r.cqi_rank), 3) AS mean_delta
FROM reading r
JOIN anime a ON CAST(r.anime_mal_id AS VARCHAR) = CAST(a.mal_id AS VARCHAR)
WHERE r.anime_mal_id IS NOT NULL AND a.primary_genre IS NOT NULL AND a.primary_genre != ''
GROUP BY 1
HAVING COUNT(*) >= 6
ORDER BY mean_delta DESC;`,
  },
  {
    id: 'ew_absa_era_compare',
    labelRu: 'ABSA 1990s vs 2020s (E−W)',
    labelEn: 'ABSA 1990s vs 2020s (E−W)',
    sql: `SELECT CASE WHEN year < 2000 THEN 'pre-2000' WHEN year >= 2020 THEN '2020s' ELSE '2000s-2010s' END AS era,
       COUNT(*) AS n,
       ROUND(AVG(z_east - z_west), 3) AS mean_ew,
       ROUND(AVG(absa_animation), 2) AS avg_anim,
       ROUND(AVG(absa_plot), 2) AS avg_plot,
       ROUND(AVG(absa_characters), 2) AS avg_chars
FROM anime
WHERE z_east IS NOT NULL AND z_west IS NOT NULL AND absa_animation IS NOT NULL
GROUP BY 1
ORDER BY 1 ASC;`,
  },
  {
    id: 'reading_status_bias',
    labelRu: 'Reading: статус vs CQI',
    labelEn: 'Reading: Status vs CQI',
    sql: `SELECT status,
       reading_category AS medium,
       COUNT(*) AS n,
       ROUND(AVG(cqi_rank), 3) AS avg_cqi,
       ROUND(AVG(east_z - west_z), 3) AS mean_ew
FROM reading
WHERE status IN ('FINISHED', 'RELEASING', 'CANCELLED')
GROUP BY 1, 2
HAVING COUNT(*) >= 5
ORDER BY medium ASC, status ASC;`,
  },
  {
    id: 'mnar_bounds',
    labelRu: 'MNAR: пропуски Востока',
    labelEn: 'MNAR: Missing East Bounds',
    sql: `SELECT (LENGTH(observed_platforms) - LENGTH(REPLACE(observed_platforms, '|', '')) + 1) AS obs_count,
       COUNT(*) AS n,
       ROUND(AVG(cqi_rank), 3) AS mean_cqi,
       ROUND(AVG(cqi_rank) + 0.65 * (5 - AVG(LENGTH(observed_platforms) - LENGTH(REPLACE(observed_platforms, '|', '')) + 1)) / 3.0 * -0.35, 3) AS mnar_minus_half_sd,
       ROUND(AVG(cqi_rank) + 0.65 * (5 - AVG(LENGTH(observed_platforms) - LENGTH(REPLACE(observed_platforms, '|', '')) + 1)) / 3.0 * 0.35, 3) AS mnar_plus_half_sd
FROM anime
WHERE observed_platforms IS NOT NULL AND observed_platforms != ''
GROUP BY 1
ORDER BY 1 ASC;`,
  },
  {
    id: 'rev_adj_2020s_drag',
    labelRu: 'rev_adj просадки 2020-х',
    labelEn: 'rev_adj 2020s Drag vs East',
    sql: `SELECT title_en, year, ROUND(mal_score, 2) AS mal, ROUND(cqi_rank, 3) AS cqi_on,
       ROUND(cqi_rank - rev_adj, 3) AS cqi_off, ROUND(rev_adj, 3) AS rev_adj,
       ROUND(z_east, 2) AS z_east
FROM anime
WHERE year >= 2020 AND rev_adj < -0.05 AND z_east IS NOT NULL
ORDER BY rev_adj ASC
LIMIT 15;`,
  },
  {
    id: 'platform_composition',
    labelRu: 'Состав платформ (BGM vs WEST)',
    labelEn: 'Platform Composition (BGM vs WEST)',
    sql: `SELECT
  CASE WHEN observed_platforms LIKE '%bangumi%' THEN 'HAS_BGM' ELSE 'NO_BGM' END AS bgm_grp,
  CASE WHEN observed_platforms LIKE '%anidb%' THEN 'HAS_ADB' ELSE 'NO_ADB' END AS adb_grp,
  COUNT(*) AS n,
  ROUND(AVG(cqi_rank - mal_score), 3) AS mean_delta,
  ROUND(AVG(year), 1) AS mean_year
FROM anime
GROUP BY 1, 2
ORDER BY mean_delta DESC;`,
  },
  {
    id: 'studio_olm_vs_tms',
    labelRu: 'OLM vs TMS vs Toei vs bones',
    labelEn: 'OLM vs TMS vs Toei vs bones',
    sql: `SELECT studio, COUNT(*) AS n,
       ROUND(AVG(cqi_rank - mal_score), 3) AS raw_delta,
       ROUND(SUM(CASE WHEN observed_platforms LIKE '%bangumi%' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS bgm_pct,
       ROUND(SUM(CASE WHEN observed_platforms LIKE '%anidb%' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS adb_pct
FROM anime
WHERE studio IN ('OLM', 'TMS Entertainment', 'Toei Animation', 'bones')
GROUP BY 1
ORDER BY raw_delta DESC;`,
  },
  {
    id: 'v2_shadow_top_movers',
    labelRu: 'v2.0 half<6y топ сдвигов',
    labelEn: 'v2.0 half<6y Top Movers',
    sql: `SELECT title_en, year, ROUND(cqi_rank, 3) AS v1_cqi,
       ROUND(cqi_rank - CASE WHEN year >= 2022 THEN 0.5 * rev_adj ELSE 0.0 END, 3) AS v2_half_under_6,
       ROUND(-CASE WHEN year >= 2022 THEN 0.5 * rev_adj ELSE 0.0 END, 3) AS shift
FROM anime
WHERE year >= 2022 AND ABS(rev_adj) >= 0.05
ORDER BY ABS(rev_adj) DESC
LIMIT 15;`,
  },
];
