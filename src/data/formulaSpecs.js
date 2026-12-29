import { LIVE_STATS } from './liveFormulaStats.js';

/** @param {any} n @param {number} [d] */
const fmt = (n, d = 3) => (n != null && Number.isFinite(Number(n)) ? Number(n).toFixed(d) : '—');
/** @param {any} n @param {number} [d] */
const sfmt = (n, d = 3) => {
  if (n == null || !Number.isFinite(Number(n))) return '—';
  const v = Number(n);
  return `${v >= 0 ? '+' : ''}${v.toFixed(d)}`;
};
/** @param {any} n @param {string} [locale] */
const fmtInt = (n, locale = 'ru-RU') => (n != null && Number.isFinite(Number(n)) ? Number(n).toLocaleString(locale) : '—');

export const FORMULA_TABS = [
  { id: 'core', label: 'Ядро Honest CQI', labelEn: 'Honest CQI Core', activeClass: 'border-emerald-400 text-emerald-300 font-bold bg-emerald-500/10' },
  { id: 'absa_badges', label: 'ABSA и Бейджи', labelEn: 'ABSA & Badges', activeClass: 'border-cyan-400 text-cyan-300 font-bold bg-cyan-500/10' },
  { id: 'validation', label: 'OOT Валидация и Ablation', labelEn: 'OOT Validation & Ablation', activeClass: 'border-indigo-400 text-indigo-300 font-bold bg-indigo-500/10' },
  { id: 'dpp_xai', label: 'DPP, Кондорсе и XAI', labelEn: 'DPP, Condorcet & XAI', activeClass: 'border-purple-400 text-purple-300 font-bold bg-purple-500/10' },
];

export const FORMULA_SPECS = {
  core: {
    badge: `КУРАТОРСКИЙ CQI v${LIVE_STATS.version}`,
    title: `Кураторский CQI v${LIVE_STATS.version} (ядро v1.2 • ${LIVE_STATS.catalogCount} тайтлов • 2-Model ABSA)`,
    summary: 'Отвечает на вопрос «что считают великим взыскательные зрители по всему миру?»: асимметричный кластер знатоков (MAL, AniList, Bangumi, AniDB, Filmarks), очистка Passion от гейтвей-эффекта, индекс непопсового гения по гистограммам 1–10, лифт нишевых шедевров и центрирование строгости рецензентов.',
    metaLines: [
      `5 платформ: ${fmtInt(LIVE_STATS.allFivePlatforms)}/${fmtInt(LIVE_STATS.catalogCount)} полных (MAL/AL/BGM/ADB/FM)`,
      `Коллекций: ${LIVE_STATS.collectionsCount} • Знатоки 65% (до 75%)`,
      `LLM-ABSA balanced_v2 (${fmtInt(LIVE_STATS.dualModelCount)} с 2-мод. ансамблем)`,
    ],
    theme: 'emerald',
    formulaTitle: 'Ключевые уравнения ядра v1.2',
    formulas: [
      'w_E^eff = min(0.82, w_E + 0.10·tanh(max(0, z_Conn − z_West) / 0.60))  (без d·tanh(d)≥0 бага)',
      'Δ_cur = 0.36·tanh((Δ_cult + Δ_peak + (Δ_niche − Δ̄_niche)) / 0.36)  — единое насыщение',
      'N_eff(S₁) = max(N_West(S₁), κ_BGM · N_Bangumi(S₁))  — без двойного бонуса дунхуа',
      's̃_{u,i} = s_{u,i} − (s̄_{u,shrunk} − μ_rev),  Δ_rev = cap·tanh(w_rev·n_eff/(n_eff+k_EB)·(μ_rev−Base)/cap)',
      'B_seq(i) = 0 при r_funnel ≥ 0.70; иначе −α·ln(r_funnel / 0.70), cap 0.14 (Зал славы: dz=1.0, α=0.18, cap=0.35)',
    ],
    notes: [
      'Gateway-Adjusted Passion (OLS на 2 378 тайтлах AniList): убирает «эффект первого аниме» у мега-блокбастеров',
      'Excess 10s (PeakIntensity): по реальным гистограммам 1–10 (без WAR-единиц) награждает бескомпромиссные 10/10',
      'Quality-Gated Niche Lift: центрирован по когорте, считает N_eff = max(N_West, κ_BGM·N_BGM) и обнуляется для дунхуа без данных BGM',
      `Reviewer Mean-Centering (в т.ч. ${fmtInt(LIVE_STATS.anilistAuthorsCount)} профилей авторов AniList): уравнивает суровых критиков и добрых фанатов`,
      'Долгострои (One Piece 1999, Conan 1996) имеют age_months от startDate и σ_age = 0 без ложной иконки ⏳',
    ],
    cardsTitle: 'Почему эти механизмы работают',
    cards: [
      { title: '1. Кластер знатоков (асим.)', color: 'text-emerald-400', body: 'Когда Bangumi / AniDB / Filmarks оценивают тайтл выше MAL, вес знатоков растёт с 65% до 75%.' },
      { title: '2. CultResidual + Excess 10s', color: 'text-cyan-400', body: 'Отделяет культовые шедевры и смелые 10/10 работы от безопасных массовых «ровных девяток».' },
      { title: '3. Воронка и корневой N(S₁)', color: 'text-indigo-400', body: 'Полный BFS по графу PREQUEL/PARENT с мягкой мёртвой зоной 70% для мягких пресетов и строгой воронкой в Зале славы.' },
      { title: '4. Reviewer Mean-Centering', color: 'text-amber-400', body: 'Центрирование авторов по реальным историям отзывов + Student-t (ν=4) + Kish n_eff.' },
    ],
  },
  absa_badges: {
    badge: 'LLM-ABSA И БЕЙДЖИ',
    title: `Гибридный 2-модельный LLM-ABSA (${fmtInt(LIVE_STATS.dualModelCount)} ансамбль • ${fmtInt(LIVE_STATS.absaAuditN)} аудит)`,
    summary: `Оффлайн LLM-ABSA работает в режиме balanced_v2 (без привязки к Ref MAL) с двумя слепыми моделями (Qwen + Gemini 3.5 Flash Lite, n=${LIVE_STATS.interModelN}, ρ=${fmt(LIVE_STATS.interModelRho)}, ICC=${fmt(LIVE_STATS.interModelIcc)}). EN-переводы: ${fmtInt(LIVE_STATS.whyLovedEnCount)}/${fmtInt(LIVE_STATS.whyLovedCount)}. Подключены реальные теги AniList.`,
    metaLines: [
      `ABSA balanced_v2: ρ vs rev_adj = ${sfmt(LIVE_STATS.absaRhoRev)} • vs MAL = ${sfmt(LIVE_STATS.absaRhoMal)}`,
      'Лексиконный порог: ≥ 5 упоминаний',
      'WAR: гистограммы MAL + AniList',
    ],
    theme: 'teal',
    formulaTitle: 'Правила аспектов и бейджей',
    formulas: [
      'Aspect_k(i) = None («Недостаточно данных») при Mentions_k(i) < 5',
      'GEM ⇔ Members(i) ≤ P_20 (< 150K) ∧ ¬IsSequel ∧ ¬MegaFranchise ∧ CQI_rank ≥ P_65',
      'WAR ⇔ (p_1 ≥ 0.025 ∧ Med ≥ 8.0) ∨ (p_{1..3} ≥ 0.038 ∧ Med ≥ 8.0 ∧ BC > 0.555) [AniList] или J-хвост p_1 ≥ 0.021 ∧ p_1 ≥ 3·p_2 [MAL]',
      'EDT «Скрытый триумф» ⇔ Z(P_i - E_i) в верхних 12% коллекции',
    ],
    notes: [
      'Per-Axis Z-Norm: каждая из 5 осей нормируется по своей медиане и MAD, устраняя перекос в пользу анимации',
      'Ось Sound отделена от сюжетной музыкальной драмы (жанр Music использует строгие продакшн-маркеры OST/BGM/Audio)',
      'Бейдж GEM исключает сиквелы и тайтлы с крупными связанными записями в графе AniList (в т.ч. спин-оффы мега-франшиз)',
      'При наличии двух слепых моделей выводится показатель межмодельного расхождения (absa_disagreement)',
    ],
  },
  validation: {
    badge: 'OUT-OF-TIME И ABLATION',
    title: 'Честная Out-of-Time валидация (2019–2022 → 2026)',
    summary: 'Бенчмарк оценивает предсказание устоявшегося кросс-платформенного консенсуса 2026 года строго по ранним текстовым рецензиям (до финала + 45 дней) без заглядывания в будущее — поэтому у сырого бейзлайна высокий шум.',
    metaLines: [
      `N = ${LIVE_STATS.ootPriorN} (OOT) • N = ${LIVE_STATS.holdoutAllN} (Holdout) • N = ${LIVE_STATS.fiveYearN} (5yr)`,
      `Ниша <400K (n=${LIVE_STATS.holdoutNicheN}): rev_adj ${sfmt(LIVE_STATS.nicheWestRevDelta)} (P=${fmt(LIVE_STATS.nicheWestRevP)})`,
      `Pareto-пик rev_multiplier: 1.0 (ρ=${fmt(LIVE_STATS.paretoPeakRho, 4)})`,
    ],
    theme: 'emerald',
    formulaTitle: `Честные бенчмарки v${LIVE_STATS.version} (автосинхронизация из отчётов)`,
    formulas: [
      `Прокси ранних отзывов (N=${LIVE_STATS.ootPriorN}): Raw RMSE=${fmt(LIVE_STATS.ootRawRmse, 4)} ρ=${fmt(LIVE_STATS.ootRawRho, 4)}`,
      `Trade-off vs LOO (prior+Δ_rev): const=${fmt(LIVE_STATS.ootConstRmse, 4)} | LOO=${fmt(LIVE_STATS.ootLooRmse, 4)} | Blend=${fmt(LIVE_STATS.ootBlendRmse, 4)} ρ=${fmt(LIVE_STATS.ootBlendRho, 4)}`,
      `Ниша <400K (n=${LIVE_STATS.holdoutNicheN}, 2000x): West+Rev vs West Δρ=${sfmt(LIVE_STATS.nicheWestRevDelta, 4)} [${fmt(LIVE_STATS.nicheWestRevCiLow)}, ${fmt(LIVE_STATS.nicheWestRevCiHigh)}] P(>0)=${fmt(LIVE_STATS.nicheWestRevP)}`,
      `Редакц. добавки (n=${LIVE_STATS.holdoutAllN}):   West+passion+peak Δρ=${sfmt(LIVE_STATS.editorialDelta, 4)} [${fmt(LIVE_STATS.editorialCiLow)}, ${fmt(LIVE_STATS.editorialCiHigh)}] P(>0)=${fmt(LIVE_STATS.editorialP)}`,
      `5-летняя выживаемость (N=${LIVE_STATS.fiveYearN}): rev_adj ρ=${sfmt(LIVE_STATS.fiveYearRevRho)} | passion ρ=${sfmt(LIVE_STATS.fiveYearPassionRho)} | mal ρ=${sfmt(LIVE_STATS.fiveYearMalRho)}`,
    ],
    notes: [
      `В нише <400K (n=${LIVE_STATS.holdoutNicheN}) добавка текстовых рецензий rev_adj даёт Δρ=${sfmt(LIVE_STATS.nicheWestRevDelta, 4)} к West avg и Δρ=${sfmt(LIVE_STATS.nicheMalRevDelta, 4)} к MAL`,
      `Константа LOO (RMSE=${fmt(LIVE_STATS.ootLooRmse, 4)}) не умеет ранжировать (ρ=0), поэтому blend (RMSE=${fmt(LIVE_STATS.ootBlendRmse, 4)}, ρ=${fmt(LIVE_STATS.ootBlendRho, 4)}) отражает осознанный компромисс`,
      'Редакционные сдвиги passion_adj и peak_adj честно помечены как кураторская надбавка, а не статистический предиктор восточного среднего',
      `Все цифры выше генерируются автоматически скриптом export_dataset_tables.py из JSON-аудитов (без ручного хардкода)`,
    ],
  },
};

export const FORMULA_SPECS_EN = {
  core: {
    badge: `CURATOR CQI v${LIVE_STATS.version}`,
    title: `Curator CQI v${LIVE_STATS.version} (core v1.2 • ${LIVE_STATS.catalogCount} titles • 2-Model ABSA)`,
    summary: 'Answers "what do discerning viewers worldwide consider great?": asymmetric connoisseur cluster (MAL, AniList, Bangumi, AniDB, Filmarks), gateway-adjusted passion, excess-10s peak index from 1–10 histograms, quality-gated niche lift, and reviewer mean-centering.',
    metaLines: [
      `5 platforms: ${fmtInt(LIVE_STATS.allFivePlatforms, 'en-US')}/${fmtInt(LIVE_STATS.catalogCount, 'en-US')} complete (MAL/AL/BGM/ADB/FM)`,
      `Collections: ${LIVE_STATS.collectionsCount} • Connoisseurs 65% (up to 75%)`,
      `LLM-ABSA balanced_v2 (${fmtInt(LIVE_STATS.dualModelCount, 'en-US')} dual-model)`,
    ],
    theme: 'emerald',
    formulaTitle: 'Core Equations (v1.2)',
    formulas: [
      'w_E^eff = min(0.82, w_E + 0.10·tanh(max(0, z_Conn − z_West) / 0.60))',
      'Δ_cur = 0.36·tanh((Δ_cult + Δ_peak + (Δ_niche − Δ̄_niche)) / 0.36)  — shared saturation',
      'N_eff(S₁) = max(N_West(S₁), κ_BGM · N_Bangumi(S₁))  — no double donghua bonus',
      's̃_{u,i} = s_{u,i} − (s̄_{u,shrunk} − μ_rev),  Δ_rev = cap·tanh(w_rev·n_eff/(n_eff+k_EB)·(μ_rev−Base)/cap)',
      'B_seq(i) = 0 if r_funnel ≥ 0.70; else −α·ln(r_funnel / 0.70), cap 0.14 (HoF: dz=1.0, α=0.18, cap=0.35)',
    ],
    notes: [
      'Gateway-Adjusted Passion (OLS on 2,378 AniList titles): strips the "first anime" effect from mainstream hits',
      'Excess 10s (PeakIntensity): uses real 1–10 histograms (excluding review-bombed 1/10 spikes)',
      'Quality-Gated Niche Lift: cohort-centered, uses N_eff = max(N_West, κ_BGM·N_BGM), disabled for donghua without Bangumi',
      `Reviewer Mean-Centering (incl. ${fmtInt(LIVE_STATS.anilistAuthorsCount, 'en-US')} AniList reviewer profiles): balances harsh critics vs lenient fans`,
      'Long-running series (One Piece 1999, Conan 1996) track age_months from startDate with σ_age = 0',
    ],
    cardsTitle: 'Why These Mechanisms Work',
    cards: [
      { title: '1. Connoisseur Cluster (Asym.)', color: 'text-emerald-400', body: 'When Bangumi / AniDB / Filmarks rate a title above MAL, their weight rises smoothly from 65% to 75%.' },
      { title: '2. CultResidual + Excess 10s', color: 'text-cyan-400', body: 'Separates uncompromising 10/10 masterpieces from safe mainstream crowd-pleasers.' },
      { title: '3. Sequel Funnel & Root N(S₁)', color: 'text-indigo-400', body: 'Full BFS over PREQUEL/PARENT graph with 70% deadzone in Curator and strict penalty in Hall of Fame.' },
      { title: '4. Reviewer Mean-Centering', color: 'text-amber-400', body: 'Centers authors using real rating histories + Student-t IRLS (ν=4) + Kish effective sample size.' },
    ],
  },
  absa_badges: {
    badge: 'LLM-ABSA & BADGES',
    title: `Hybrid 2-Model LLM-ABSA (${fmtInt(LIVE_STATS.dualModelCount, 'en-US')} ensemble • ${fmtInt(LIVE_STATS.absaAuditN, 'en-US')} audit)`,
    summary: `Offline LLM-ABSA runs in blind balanced_v2 mode (zero MAL score anchoring) across two independent models (Qwen + Gemini 3.5 Flash Lite, n=${LIVE_STATS.interModelN}, ρ=${fmt(LIVE_STATS.interModelRho)}, ICC=${fmt(LIVE_STATS.interModelIcc)}). EN summaries: ${fmtInt(LIVE_STATS.whyLovedEnCount, 'en-US')}/${fmtInt(LIVE_STATS.whyLovedCount, 'en-US')}.`,
    metaLines: [
      `ABSA balanced_v2: ρ vs rev_adj = ${sfmt(LIVE_STATS.absaRhoRev)} • vs MAL = ${sfmt(LIVE_STATS.absaRhoMal)}`,
      'Lexicon threshold: ≥ 5 mentions',
      'Review-bombing: MAL + AniList histograms',
    ],
    theme: 'teal',
    formulaTitle: 'Aspect & Badge Rules',
    formulas: [
      'Aspect_k(i) = None ("Insufficient data") when Mentions_k(i) < 5',
      'GEM ⇔ Members(i) ≤ P_20 (< 150K) ∧ ¬IsSequel ∧ ¬MegaFranchise ∧ CQI_rank ≥ P_65',
      'WAR ⇔ (p_1 ≥ 0.025 ∧ Med ≥ 8.0) ∨ (p_{1..3} ≥ 0.038 ∧ Med ≥ 8.0 ∧ BC > 0.555) [AniList] or J-tail p_1 ≥ 0.021 ∧ p_1 ≥ 3·p_2 [MAL]',
      'EDT "Hidden Triumph" ⇔ Z(P_i − E_i) in top 12% of the collection',
    ],
    notes: [
      'Per-Axis Z-Norm normalizes all 5 axes by median/MAD to remove animation-rating inflation',
      'Sound separates real OST/audio/voice-acting praise from music-plot drama',
      'GEM excludes sequels and entries linked to mega-franchises in AniList relations',
      'Dual-model profiles surface inter-model disagreement (absa_disagreement) transparently',
    ],
  },
  validation: {
    badge: 'OUT-OF-TIME & ABLATION',
    title: 'Honest Out-of-Time Validation (2019–2022 → 2026)',
    summary: 'Predicts settled 2026 cross-platform consensus strictly from early authored reviews (up to finale + 45 days) with zero future peeking.',
    metaLines: [
      `N = ${LIVE_STATS.ootPriorN} (OOT) • N = ${LIVE_STATS.holdoutAllN} (Holdout) • N = ${LIVE_STATS.fiveYearN} (5yr)`,
      `Niche <400K (n=${LIVE_STATS.holdoutNicheN}): rev_adj ${sfmt(LIVE_STATS.nicheWestRevDelta)} (P=${fmt(LIVE_STATS.nicheWestRevP)})`,
      `Pareto peak rev_multiplier: 1.0 (ρ=${fmt(LIVE_STATS.paretoPeakRho, 4)})`,
    ],
    theme: 'emerald',
    formulaTitle: `Live Benchmarks v${LIVE_STATS.version} (auto-synced from audits)`,
    formulas: [
      `Early review proxy (N=${LIVE_STATS.ootPriorN}): Raw RMSE=${fmt(LIVE_STATS.ootRawRmse, 4)} ρ=${fmt(LIVE_STATS.ootRawRho, 4)}`,
      `Trade-off vs LOO (prior+Δ_rev): const=${fmt(LIVE_STATS.ootConstRmse, 4)} | LOO=${fmt(LIVE_STATS.ootLooRmse, 4)} | Blend=${fmt(LIVE_STATS.ootBlendRmse, 4)} ρ=${fmt(LIVE_STATS.ootBlendRho, 4)}`,
      `Niche <400K (n=${LIVE_STATS.holdoutNicheN}, 2000x): West+Rev vs West Δρ=${sfmt(LIVE_STATS.nicheWestRevDelta, 4)} [${fmt(LIVE_STATS.nicheWestRevCiLow)}, ${fmt(LIVE_STATS.nicheWestRevCiHigh)}] P(>0)=${fmt(LIVE_STATS.nicheWestRevP)}`,
      `Editorial lifts (n=${LIVE_STATS.holdoutAllN}):    West+passion+peak Δρ=${sfmt(LIVE_STATS.editorialDelta, 4)} [${fmt(LIVE_STATS.editorialCiLow)}, ${fmt(LIVE_STATS.editorialCiHigh)}] P(>0)=${fmt(LIVE_STATS.editorialP)}`,
      `5-year survival (N=${LIVE_STATS.fiveYearN}): rev_adj ρ=${sfmt(LIVE_STATS.fiveYearRevRho)} | passion ρ=${sfmt(LIVE_STATS.fiveYearPassionRho)} | mal ρ=${sfmt(LIVE_STATS.fiveYearMalRho)}`,
    ],
    notes: [
      `In niche <400K (n=${LIVE_STATS.holdoutNicheN}), rev_adj adds Δρ=${sfmt(LIVE_STATS.nicheWestRevDelta, 4)} vs West avg and Δρ=${sfmt(LIVE_STATS.nicheMalRevDelta, 4)} vs MAL`,
      `LOO constant (RMSE=${fmt(LIVE_STATS.ootLooRmse, 4)}) cannot rank (ρ=0); blend reflects a deliberate ranking-vs-RMSE trade-off`,
      'Editorial shifts (passion_adj, peak_adj) are labeled transparently as curatorial taste, not Eastern-average predictors',
      'All values above are generated automatically by export_dataset_tables.py from committed audit JSONs',
    ],
  },
};

export const MODULE_GRID_TABS = {
  dpp_xai: {
    badge: 'АНАЛИТИКА И XAI',
    title: 'Кондорсе Kemeny-Young, DPP и Аддитивный Водопад',
    summary: 'Прозрачное объяснение каждого балла, кросс-платформенный Кондорсе-ранг по наблюдаемым площадкам и диверсифицированные подборки.',
    items: [
      { title: '1. Kemeny-Young (Observed)', tag: 'Condorcet', formula: 'π* ≈ argmin_π Σ_p Kendall_tau(π, R_p)', desc: 'Локальная аппроксимация Кондорсе по всем 5 наблюдаемым площадкам (включая AniDB).' },
      { title: '2. DPP Диверсификация', tag: 'Kulesza & Taskar', formula: 'P(Y) ∝ det(L_Y), L_ij = q_i · q_j · S_ij', desc: 'Выделяет разнообразную по жанрам и профилю десятку без перекоса в один архетип.' },
      { title: '3. Аддитивный водопад CQI', tag: 'Zero Residual', formula: 'CQI = Base + Rev + Ret + CultRes + Peak + Niche + Sat_tanh − B_seq − Cool', desc: 'Точное разложение каждого слагаемого формулы (пересчитывается при смене пресета).' },
      { title: '4. Взвешенная медиана Мулена', tag: 'Proxy-Weights', formula: 'SP = Med({x_i} ∪ {p_k}) с весами w_i', desc: 'Веса учитывают длину обзора, тег юмора и helpful-оценки (proxy-сигнал качества).' },
    ],
  },
};

export const MODULE_GRID_TABS_EN = {
  dpp_xai: {
    badge: 'ANALYTICS & XAI',
    title: 'Kemeny-Young Condorcet, DPP & Additive Waterfall',
    summary: 'Exact attribution for every point, observed cross-platform Condorcet ordering, and diverse recommendation picks.',
    items: [
      { title: '1. Kemeny-Young (Observed)', tag: 'Condorcet', formula: 'π* ≈ argmin_π Σ_p Kendall_tau(π, R_p)', desc: 'Local Condorcet approximation across all 5 observed platforms (including AniDB).' },
      { title: '2. DPP Diversification', tag: 'Kulesza & Taskar', formula: 'P(Y) ∝ det(L_Y), L_ij = q_i · q_j · S_ij', desc: 'Selects a genre- and profile-diverse top 10 without collapsing into one archetype.' },
      { title: '3. Additive CQI Waterfall', tag: 'Zero Residual', formula: 'CQI = Base + Rev + Ret + CultRes + Peak + Niche + Sat_tanh − B_seq − Cool', desc: 'Exact decomposition of every scoring term, recomputed live across presets.' },
      { title: '4. Moulin Weighted Median', tag: 'Proxy-Weights', formula: 'SP = Med({x_i} ∪ {p_k}) with weights w_i', desc: 'Weights incorporate review length, humor filtering, and helpfulness reactions.' },
    ],
  },
};
