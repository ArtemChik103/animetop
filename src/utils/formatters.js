/**
 * Shared formatting and localization helpers for the AnimeTop UI.
 */

/**
 * Returns the grammatically correct plural form for "тайтл" (RU) or "title(s)" (EN).
 * @param {number} n
 * @param {'ru'|'en'} [lang='ru']
 * @returns {string}
 */
export function pluralizeTitles(n, lang = 'ru') {
  const num = Math.abs(Math.trunc(Number(n) || 0));
  if (lang === 'en') return num === 1 ? 'title' : 'titles';
  const mod100 = num % 100;
  const mod10 = num % 10;
  if (mod100 >= 11 && mod100 <= 19) return 'тайтлов';
  if (mod10 === 1) return 'тайтл';
  if (mod10 >= 2 && mod10 <= 4) return 'тайтла';
  return 'тайтлов';
}

/**
 * Formats an audience/member count cleanly for compact UI display.
 * @param {number | null | undefined} count
 * @returns {string}
 */
export function formatMembers(count) {
  const n = Number(count);
  if (!Number.isFinite(n) || n <= 0) return '—';
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(2)}M`;
  if (n >= 1_000) return `${Math.round(n / 1_000)}K`;
  return String(Math.round(n));
}

/**
 * Strips decorative emoji characters and fixes orphaned spacing before closing parens.
 * @param {string | null | undefined} text
 * @returns {string}
 */
export function cleanBadgeText(text) {
  if (!text) return '';
  return String(text)
    .replace(/[\u{1F300}-\u{1FAFF}\u2600-\u27BF\uFE0F]/gu, '')
    .replace(/\s+\)/g, ')')
    .replace(/\s{2,}/g, ' ')
    .trim();
}

/** @type {Record<string, string>} */
export const ASPECT_LABELS_RU = {
  plot: 'Сюжет',
  story: 'Сюжет',
  animation: 'Анимация',
  sound: 'Звук',
  characters: 'Персонажи',
  pacing: 'Темп',
};

/** @type {Record<string, string>} */
export const ASPECT_LABELS_EN = {
  plot: 'Plot',
  story: 'Plot',
  animation: 'Animation',
  sound: 'Sound',
  characters: 'Characters',
  pacing: 'Pacing',
};

/**
 * Translates an aspect key to its localized display label.
 * @param {string} key
 * @param {'ru'|'en'} [lang='ru']
 * @returns {string}
 */
export function formatAspectLabel(key, lang = 'ru') {
  const map = lang === 'en' ? ASPECT_LABELS_EN : ASPECT_LABELS_RU;
  return map[String(key || '').toLowerCase()] || key;
}

/** @type {Record<string, string>} */
export const RELEASE_FORMAT_LABELS_RU = {
  tv_series: 'TV',
  tv_ongoing: 'TV (онгоинг)',
  ona_series: 'ONA',
  ona_ongoing: 'ONA (онгоинг)',
  ova: 'OVA',
  movie_special: 'Фильм / Спешл',
  long_running: 'Долгострой',
};

/** @type {Record<string, string>} */
export const RELEASE_FORMAT_LABELS_EN = {
  tv_series: 'TV',
  tv_ongoing: 'TV (airing)',
  ona_series: 'ONA',
  ona_ongoing: 'ONA (airing)',
  ova: 'OVA',
  movie_special: 'Movie / Special',
  long_running: 'Long-running',
};

/**
 * Translates raw format_type enums (e.g. long_running, ona_series) to clean UI labels.
 * @param {string | null | undefined} fmt
 * @param {'ru'|'en'} [lang='ru']
 * @returns {string}
 */
export function formatReleaseType(fmt, lang = 'ru') {
  const key = String(fmt || 'TV').trim();
  const map = lang === 'en' ? RELEASE_FORMAT_LABELS_EN : RELEASE_FORMAT_LABELS_RU;
  return map[key.toLowerCase()] || key;
}

/** @type {Record<string, string>} */
const CULTURAL_BADGES_EN = {
  'Азиатский фаворит': 'East Favorite',
  'Высокий консенсус': 'High Consensus',
  'Выше на AniList': 'Higher on AniList',
  'Выше на MAL': 'Higher on MAL',
  'Глобальный шедевр': 'Global Classic',
  'Дунхуа-релиз (CN)': 'Donghua (CN)',
  'Международный релиз': 'Global Release',
  'Одобрение аудитории': 'Audience Approved',
  'Расхождение платформ': 'Platform Split',
  'Японский фаворит': 'Japan Favorite',
};

/** @type {Record<string, string>} */
const EDT_BADGES_EN = {
  'Ниже ожиданий аудитории': 'Below Expectations',
  'Скрытый триумф (Топ-12% сверх ожиданий)': 'Hidden Triumph (Top 12%)',
  'Соответствует ожиданиям': 'Meets Expectations',
};

/**
 * Localizes a cultural consensus badge string.
 * @param {string | null | undefined} text
 * @param {'ru'|'en'} [lang='ru']
 * @returns {string}
 */
export function formatCulturalBadge(text, lang = 'ru') {
  const clean = cleanBadgeText(text);
  if (!clean || lang !== 'en') return clean;
  return CULTURAL_BADGES_EN[clean] || clean;
}

/**
 * Localizes an EDT disconfirmation verdict badge string.
 * @param {string | null | undefined} text
 * @param {'ru'|'en'} [lang='ru']
 * @returns {string}
 */
export function formatEdtBadge(text, lang = 'ru') {
  const clean = cleanBadgeText(text);
  if (!clean || lang !== 'en') return clean;
  return EDT_BADGES_EN[clean] || clean;
}

/**
 * Rebuilds the exact additive waterfall breakdown for a selected preset payload.
 * @param {any} item
 * @param {any} ps
 */
export function rebuildShapWaterfall(item, ps) {
  if (!item || !ps) return item?.shap;
  const finalCqi = Number(ps.cqi ?? item.cqi ?? 7.5);
  const malScore = Number(item.mal_score ?? item.score ?? 7.5);
  const calBase = Number(ps.calibrated_base ?? item.calibrated_base ?? malScore);
  const revAdj = Number(ps.rev_adj ?? item.rev_adj ?? 0);
  const retAdj = Number(ps.ret_adj ?? item.ret_adj ?? 0);
  const passionAdj = Number(ps.passion_adj ?? item.passion_adj ?? 0);
  const peakAdj = Number(ps.peak_adj ?? item.peak_adj ?? 0);
  const nicheAdj = Number(ps.niche_adj ?? item.niche_adj ?? 0);
  const curatorialComp = Number(ps.curatorial_compression ?? 0);
  const bSeq = Number(ps.b_seq ?? item.sequel_info?.discount ?? 0);
  const cooling = Number(ps.cooling_drift ?? item.cooling_drift ?? 0);

  /** @type {Array<{feature: string, impact: number, running_total: number, type: string, description: string}>} */
  const steps = [];
  let running = malScore;

  steps.push({
    feature: 'Исходный рейтинг MAL',
    impact: Number(malScore.toFixed(3)),
    running_total: Number(running.toFixed(3)),
    type: 'base',
    description: `Официальный рейтинг MyAnimeList (${malScore.toFixed(2)})`,
  });

  const cpDelta = Number((calBase - malScore).toFixed(3));
  if (Math.abs(cpDelta) >= 0.002) {
    running += cpDelta;
    const obs = (item.cultural?.observed_platforms || ['mal', 'anilist']).join(', ');
    steps.push({
      feature: 'Кросс-платформенная калибровка (Probit/MAD-Z)',
      impact: cpDelta,
      running_total: Number(running.toFixed(3)),
      type: cpDelta >= 0 ? 'positive' : 'negative',
      description: `Выравнивание по наблюдаемым платформам (${obs})`,
    });
  }
  if (Math.abs(revAdj) >= 0.002) {
    running += revAdj;
    steps.push({
      feature: 'Сигнал рецензий (Student-t IRLS)',
      impact: Number(revAdj.toFixed(3)),
      running_total: Number(running.toFixed(3)),
      type: revAdj >= 0 ? 'positive' : 'negative',
      description: `Центрированный сдвиг по ${item.n_revs ?? 0} отзывам с Empirical Bayes сжатием`,
    });
  }
  if (Math.abs(retAdj) >= 0.002) {
    running += retAdj;
    steps.push({
      feature: 'Удержание аудитории (Статусы)',
      impact: Number(retAdj.toFixed(3)),
      running_total: Number(running.toFixed(3)),
      type: retAdj >= 0 ? 'positive' : 'negative',
      description: `Дожитие ${item.retention?.retention_rate ?? 90}% относительно нормы формата`,
    });
  }
  if (Math.abs(passionAdj) >= 0.002) {
    running += passionAdj;
    steps.push({
      feature: 'Культовость без гейтвей-эффекта (CultResidual)',
      impact: Number(passionAdj.toFixed(3)),
      running_total: Number(running.toFixed(3)),
      type: passionAdj >= 0 ? 'positive' : 'negative',
      description: `Избранное сверх нормы для аудитории корня и балла (Z = ${(item.passion_z ?? 0) >= 0 ? '+' : ''}${Number(item.passion_z ?? 0).toFixed(2)})`,
    });
  }
  if (Math.abs(peakAdj) >= 0.002) {
    running += peakAdj;
    steps.push({
      feature: 'Индекс непопсового гения (Excess 10s)',
      impact: Number(peakAdj.toFixed(3)),
      running_total: Number(running.toFixed(3)),
      type: peakAdj >= 0 ? 'positive' : 'negative',
      description: `Доля 10/10 относительно среднего без WAR-атак (Z = ${(item.peak_z ?? 0) >= 0 ? '+' : ''}${Number(item.peak_z ?? 0).toFixed(2)})`,
    });
  }
  if (Math.abs(nicheAdj) >= 0.002) {
    running += nicheAdj;
    steps.push({
      feature: 'Лифт нишевых шедевров (Δ_niche, центр.)',
      impact: Number(nicheAdj.toFixed(3)),
      running_total: Number(running.toFixed(3)),
      type: nicheAdj >= 0 ? 'positive' : 'negative',
      description: 'Центрированный нишевый вклад относительно глобальной аудитории',
    });
  }
  if (Math.abs(curatorialComp) >= 0.002) {
    running += curatorialComp;
    steps.push({
      feature: 'Насыщение кураторского лифта (tanh)',
      impact: Number(curatorialComp.toFixed(3)),
      running_total: Number(running.toFixed(3)),
      type: curatorialComp >= 0 ? 'positive' : 'negative',
      description: 'Общий гладкий предел суммы CultResidual + Excess 10s + Δ_niche',
    });
  }
  if (bSeq >= 0.002) {
    const seqImpact = Number((-bSeq).toFixed(3));
    running += seqImpact;
    steps.push({
      feature: 'Воронка франшизы (Sequel Funnel)',
      impact: seqImpact,
      running_total: Number(running.toFixed(3)),
      type: 'negative',
      description: `Компенсация ошибки выжившего (дожитие r = ${item.sequel_info?.retention_ratio ?? 1.0})`,
    });
  }
  if (cooling >= 0.002) {
    const coolImpact = Number((-cooling).toFixed(3));
    running += coolImpact;
    steps.push({
      feature: 'Поправка на возраст / остывание',
      impact: coolImpact,
      running_total: Number(running.toFixed(3)),
      type: 'negative',
      description: `Эмпирическое остывание нового релиза (возраст ${item.age_months ?? 0} мес.)`,
    });
  }

  const residual = Number((finalCqi - running).toFixed(3));
  if (Math.abs(residual) >= 0.005) {
    steps.push({
      feature: 'Граничная калибровка шкалы',
      impact: residual,
      running_total: Number(finalCqi.toFixed(3)),
      type: residual >= 0 ? 'positive' : 'negative',
      description: 'Гладкое ограничение шкалы [1.0, 10.0]',
    });
  } else if (steps.length > 1 && residual !== 0) {
    const last = steps[steps.length - 1];
    last.impact = Number((last.impact + residual).toFixed(3));
    last.running_total = Number(finalCqi.toFixed(3));
  }

  steps.push({
    feature: 'Итоговый CQI',
    impact: Number(finalCqi.toFixed(3)),
    running_total: Number(finalCqi.toFixed(3)),
    type: 'total',
    description: `Точечная оценка: ${finalCqi.toFixed(3)} (Ранг-скор: ${Number(ps.cqi_rank ?? finalCqi).toFixed(3)})`,
  });

  return {
    base_value: Number(malScore.toFixed(3)),
    final_cqi: Number(finalCqi.toFixed(3)),
    waterfall_steps: steps,
  };
}
