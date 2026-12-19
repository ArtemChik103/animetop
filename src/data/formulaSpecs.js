export const FORMULA_TABS = [
  { id: 'core', label: 'Ядро Honest CQI', activeClass: 'border-emerald-400 text-emerald-300 font-bold bg-emerald-500/10' },
  { id: 'absa_badges', label: 'ABSA и Бейджи', activeClass: 'border-cyan-400 text-cyan-300 font-bold bg-cyan-500/10' },
  { id: 'validation', label: 'OOT Валидация и Ablation', activeClass: 'border-indigo-400 text-indigo-300 font-bold bg-indigo-500/10' },
  { id: 'dpp_xai', label: 'DPP, Кондорсе и XAI', activeClass: 'border-purple-400 text-purple-300 font-bold bg-purple-500/10' },
];

export const FORMULA_SPECS = {
  core: {
    badge: 'КУРАТОРСКИЙ CQI v1.3',
    title: 'Кураторский CQI v1.3 (ядро v1.2 • 5 платформ • LLM-ABSA)',
    summary: 'Отвечает на вопрос «что считают великим взыскательные зрители по всему миру?»: асимметричный кластер знатоков (MAL, AniList, Bangumi, AniDB, Filmarks), очистка Passion от гейтвей-эффекта, индекс непопсового гения по гистограммам 1–10, лифт нишевых шедевров и центрирование строгости рецензентов.',
    metaLines: ['5 платформ: MAL / AL / BGM / AniDB / FM', 'Знатоки 65% (до 75%) / Запад 35%', '540 оффлайн LLM-ABSA (Groq qwen3.8-27b)'],
    theme: 'emerald',
    formulaTitle: 'Ключевые уравнения ядра v1.2',
    formulas: [
      'w_E^eff = min(0.82, w_E + 0.10·tanh(max(0, z_Conn − z_West) / 0.60))  (без d·tanh(d)≥0 бага)',
      'Δ_cur = 0.36·tanh((Δ_cult + Δ_peak + (Δ_niche − Δ̄_niche)) / 0.36)  — единое насыщение',
      'N_eff(S₁) = max(N_West(S₁), κ_BGM · N_Bangumi(S₁))  — без двойного бонуса дунхуа',
      's̃_{u,i} = s_{u,i} − (s̄_{u,shrunk} − μ_rev),  Δ_rev = 0.30·tanh(0.28·n_eff/(n_eff+7)·(μ_rev−Base)/0.30)',
    ],
    notes: [
      'Gateway-Adjusted Passion (OLS на 2 378 тайтлах AniList): убирает «эффект первого аниме» у мега-блокбастеров',
      'Excess 10s (PeakIntensity): по реальным гистограммам 1–10 (без WAR-единиц) награждает бескомпромиссные 10/10',
      'Quality-Gated Niche Lift: центрирован по когорте, считает N_eff = max(N_West, κ_BGM·N_BGM) и обнуляется для дунхуа без данных BGM',
      'Reviewer Mean-Centering (8 782 автора, 5 116 с ≥2 отзывами): уравнивает суровых критиков и добрых фанатов',
      'Долгострои (One Piece 1999, Conan 1996) имеют age_months от startDate и σ_age = 0 без ложной иконки ⏳',
    ],
    cardsTitle: 'Почему эти механизмы работают',
    cards: [
      { title: '1. Кластер знатоков (асим.)', color: 'text-emerald-400', body: 'Когда Bangumi / AniDB / Filmarks оценивают тайтл выше MAL, вес знатоков растёт с 65% до 75%.' },
      { title: '2. CultResidual + Excess 10s', color: 'text-cyan-400', body: 'Отделяет культовые шедевры и смелые 10/10 работы от безопасных массовых «ровных девяток».' },
      { title: '3. Воронка и корневой N(S₁)', color: 'text-indigo-400', body: 'Полный BFS по графу PREQUEL/PARENT защищает рейтинг от сиквел-буста и ложных нишевых бонусов.' },
      { title: '4. Reviewer Mean-Centering', color: 'text-amber-400', body: 'Центрирование авторов по реальным историям отзывов + Student-t (ν=4) + Kish n_eff.' },
    ],
  },
  absa_badges: {
    badge: 'LLM-ABSA И БЕЙДЖИ',
    title: 'Гибридный LLM-ABSA (540 профилей), честные пропуски и бейджи',
    summary: 'В v1.3 собраны 540 оффлайн LLM-ABSA профилей (Groq qwen/qwen3.8-27b: 100/100 Топ-100, 248/250 Топ-250, 536/582 каталога — 100% тайтлов с отзывами) с русскими pros/cons. Для 46 релизов без текстовых рецензий честно выводится Н/Д; бейджи GEM, WAR и EDT опираются на строгие квантили и реальные гистограммы 1–10.',
    metaLines: ['LLM-ABSA: 540 профилей (536/582 каталога)', 'Лексиконный порог: ≥ 5 упоминаний', 'WAR: гистограммы MAL + AniList'],
    theme: 'teal',
    formulaTitle: 'Правила аспектов и бейджей',
    formulas: [
      'Aspect_k(i) = None («Недостаточно данных») при Mentions_k(i) < 5',
      'GEM ⇔ Members(i) ≤ P_20 (< 150K) ∧ ¬IsSequel ∧ ¬MegaFranchise ∧ CQI_rank ≥ P_65',
      'WAR ⇔ (p_1 ≥ 0.028 ∧ Med ≥ 8.0) ∨ (p_{1..3} ≥ 0.040 ∧ Med ≥ 8.0 ∧ BC > 0.555)',
      'EDT «Скрытый триумф» ⇔ Z(P_i - E_i) в верхних 12% коллекции',
    ],
    notes: [
      'Per-Axis Z-Norm: каждая из 5 осей нормируется по своей медиане и MAD, устраняя перекос в пользу анимации',
      'Ось Sound отделена от сюжетной музыкальной драмы (жанр Music использует строгие продакшн-маркеры OST/BGM/Audio)',
      'Бейдж GEM исключает сиквелы и тайтлы с крупными связанными записями в графе AniList (в т.ч. спин-оффы мега-франшиз)',
      'Бейдж WAR объединяет 1–10 гистограммы MAL (J-хвост атак 1/10) и AniList (p_1, p_low и бимодальность BC)',
    ],
  },
  validation: {
    badge: 'OUT-OF-TIME И ABLATION',
    title: 'Честная Out-of-Time валидация (2019–2022 → 2026)',
    summary: 'Бенчмарк оценивает предсказание устоявшегося кросс-платформенного консенсуса 2026 года строго по ранним текстовым рецензиям (до финала + 45 дней) без заглядывания в будущее — поэтому у сырого бейзлайна высокий шум.',
    metaLines: ['Выборка: N = 118 (ранние отзывы)', 'ΔRMSE: −30.7% [CI: −0.45, −0.34]', 'ΔSpearman ρ: +0.0833 [CI: +0.01, +0.16]'],
    theme: 'emerald',
    formulaTitle: 'Абляция v1.2 + 1000x парный бутстрап (OOT 2019–2022 → 2026)',
    formulas: [
      'Baseline (Raw Early Reviews):   RMSE = 1.2892 | MAE = 0.9786 | Spearman ρ = 0.1264',
      'Full Model (k_EB=7, cool=0.08): RMSE = 0.8930 | MAE = 0.6231 | Spearman ρ = 0.2097',
      'Без Student-t (IRLS ν=4):       RMSE = 0.9054 | MAE = 0.6750 | Spearman ρ = 0.1383  (обвал ρ!)',
      'Без EB Shrinkage:               RMSE = 1.3114 | MAE = 0.9710 | Spearman ρ = 0.2123  (взрыв RMSE!)',
      'Без экзогенных весов (Kish):    RMSE = 0.9299 | Без Cooling: RMSE = 0.9008, ρ = 0.2103',
    ],
    notes: [
      '1000x бутстрап 95% ДИ: ΔRMSE ∈ [−0.4522, −0.3363], Δρ ∈ [+0.0130, +0.1584] — улучшение статистически значимо',
      'Структурная валидация Retention (N = 1598): поправка на CR_expected повышает Spearman ρ с 0.5843 до 0.6205',
      'Компромисс v1.2: ослабление k_EB (14 → 7) усиливает голос критиков (RMSE 0.72 → 0.89 при стабильном ρ ≈ 0.21)',
    ],
  },
};

export const MODULE_GRID_TABS = {
  dpp_xai: {
    badge: 'АНАЛИТИКА И XAI',
    title: 'Кондорсе Kemeny-Young, DPP и Аддитивный Водопад',
    summary: 'Прозрачное объяснение каждого балла, кросс-платформенный Кондорсе-ранг по наблюдаемым площадкам и диверсифицированные подборки.',
    items: [
      { title: '1. Kemeny-Young (Observed)', tag: 'Condorcet', formula: 'π* = argmin_π Σ_p Kendall_tau(π, R_p)', desc: 'Считается строго по реально наблюдаемым платформам без принудительной подгонки к CQI.' },
      { title: '2. DPP Диверсификация', tag: 'Kulesza & Taskar', formula: 'P(Y) ∝ det(L_Y), L_ij = q_i · q_j · S_ij', desc: 'Выделяет разнообразную по жанрам и профилю десятку без перекоса в один архетип.' },
      { title: '3. Точный водопад CQI (XAI)', tag: 'Zero Residual', formula: 'CQI = Base + Rev + Ret + CultRes + Peak + Niche + Sat_tanh − B_seq − Cool', desc: 'Каждый шаг водопада в точности равен слагаемому формулы без «магического остатка».' },
      { title: '4. Экзогенная медиана Мулена', tag: 'Moulin 1980', formula: 'SP = Med({x_i} ∪ {p_k}) с весами w_i(exog)', desc: 'Веса зависят только от лайков, длины и тега юмора — никогда от самой оценки x_i.' },
    ],
  },
};
