import { LIVE_STATS } from './liveFormulaStats.js';

/** @param {any} n @param {number} [d] */
const fmt = (n, d = 3) => (n != null && Number.isFinite(Number(n)) ? Number(n).toFixed(d) : '—');
/** @param {any} n @param {number} [d] */
const sfmt = (n, d = 3) => {
  if (n == null || !Number.isFinite(Number(n))) return '—';
  const v = Number(n);
  return `${v >= 0 ? '+' : ''}${v.toFixed(d)}`;
};
/** @param {any} n */
const fmtInt = (n) => (n != null && Number.isFinite(Number(n)) ? Number(n).toLocaleString('ru-RU') : '—');

export const FORMULA_TABS = [
  { id: 'core', label: 'Ядро Honest CQI', activeClass: 'border-emerald-400 text-emerald-300 font-bold bg-emerald-500/10' },
  { id: 'absa_badges', label: 'ABSA и Бейджи', activeClass: 'border-cyan-400 text-cyan-300 font-bold bg-cyan-500/10' },
  { id: 'validation', label: 'OOT Валидация и Ablation', activeClass: 'border-indigo-400 text-indigo-300 font-bold bg-indigo-500/10' },
  { id: 'dpp_xai', label: 'DPP, Кондорсе и XAI', activeClass: 'border-purple-400 text-purple-300 font-bold bg-purple-500/10' },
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
