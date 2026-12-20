export const FORMULA_TABS = [
  { id: 'core', label: 'Ядро Honest CQI', activeClass: 'border-emerald-400 text-emerald-300 font-bold bg-emerald-500/10' },
  { id: 'absa_badges', label: 'ABSA и Бейджи', activeClass: 'border-cyan-400 text-cyan-300 font-bold bg-cyan-500/10' },
  { id: 'validation', label: 'OOT Валидация и Ablation', activeClass: 'border-indigo-400 text-indigo-300 font-bold bg-indigo-500/10' },
  { id: 'dpp_xai', label: 'DPP, Кондорсе и XAI', activeClass: 'border-purple-400 text-purple-300 font-bold bg-purple-500/10' },
];

export const FORMULA_SPECS = {
  core: {
    badge: 'КУРАТОРСКИЙ CQI v1.4',
    title: 'Кураторский CQI v1.4 (ядро v1.2 • 5 платформ • LLM-ABSA v2)',
    summary: 'Отвечает на вопрос «что считают великим взыскательные зрители по всему миру?»: асимметричный кластер знатоков (MAL, AniList, Bangumi, AniDB, Filmarks), очистка Passion от гейтвей-эффекта, индекс непопсового гения по гистограммам 1–10, лифт нишевых шедевров и центрирование строгости рецензентов.',
    metaLines: ['5 платформ: MAL / AL / BGM / AniDB / FM', 'Знатоки 65% (до 75%) • 4-й пресет «Голос критиков» (58%)', 'LLM-ABSA balanced_v2 (без Ref MAL) + AniList теги'],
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
      'Reviewer Mean-Centering (8 782 автора, 5 116 с ≥2 отзывами): уравнивает суровых критиков и добрых фанатов',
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
    title: 'Гибридный LLM-ABSA (540 профилей), честные пропуски и бейджи',
    summary: 'В v1.4 оффлайн LLM-ABSA переведён на balanced_v2 (2 лучших, 2 критических и 2 полезных рецензии без привязки к Ref MAL) с русскими pros/cons, why_loved, main_complaint и similar_to. Дополнительно подключены реальные теги и вайбы AniList (584/584 тайтлов каталога).',
    metaLines: ['LLM-ABSA: balanced_v2 (без Ref MAL)', 'Лексиконный порог: ≥ 5 упоминаний', 'WAR: гистограммы MAL + AniList'],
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
      'LLM-ABSA не считает частоту ключевых слов — в UI честно выводится бейдж LLM · выс./сред./низ. без фиктивного числа упоминаний',
    ],
  },
  validation: {
    badge: 'OUT-OF-TIME И ABLATION',
    title: 'Честная Out-of-Time валидация (2019–2022 → 2026)',
    summary: 'Бенчмарк оценивает предсказание устоявшегося кросс-платформенного консенсуса 2026 года строго по ранним текстовым рецензиям (до финала + 45 дней) без заглядывания в будущее — поэтому у сырого бейзлайна высокий шум.',
    metaLines: ['Выборка: N = 118 (OOT) • N = 245 (Holdout)', 'Blend trade-off: RMSE 0.3279 (+0.0173 к LOO) • ρ=0.1786', 'Holdout: rev_adj положит. (+0.02…+0.05, ДИ через 0)'],
    theme: 'emerald',
    formulaTitle: 'Честные бенчмарки v1.4.2 (OOT + Trade-off + 2000x Bootstrap Holdout)',
    formulas: [
      'Прокси ранних отзывов (N=118):  Raw RMSE=1.2892 ρ=0.1264 → Full RMSE=0.8939 ρ=0.2123',
      'Trade-off vs LOO (prior+Δ_rev):  const=0.3079 | LOO=0.3106 (не ранжирует) | Blend=0.3279 ρ=0.1786',
      'Holdout (N=245, no BGM/ADB/FM):  MAL+Rev ρ=0.5427 (+0.022, p>0.05) | West+Rev ρ=0.5278 (vs MAL +0.007, ДИ ∋ 0)',
      'Редакционные добавки (не пред.): West+passion+peak ρ=0.4352 (Δρ=−0.085, ДИ [−0.138, −0.036], P(>0)=0.001)',
      'Mean-Centering All-Time:         245/250 (100% Топ-12) через MAL + AniList авторские истории',
    ],
    notes: [
      '1000x бутстрап против сырого среднего ранних отзывов: ΔRMSE ∈ [−0.4505, −0.3363], Δρ ∈ [+0.0162, +0.1595]; константа mean имеет более низкий RMSE (0.3079), но не умеет ранжировать',
      'rev_adj на holdout (2000x бутстрап) везде тянет вверх (+0.02…+0.05 к той же базе), но 95% ДИ на n=245 накрывает 0 — положительный, но не статистически значимый сигнал',
      'passion_adj и peak_adj — явные редакционные кураторские добавки (западная культовая лояльность и пиковые 10/10), статистически сдвигающие ранг от восточного среднего (вкл. нишу <400K)',
      'Структурная валидация Retention (N = 1598): поправка на CR_expected повышает Spearman ρ с 0.5843 до 0.6205',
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
