<script>
  let { shapData = null, lang = 'ru' } = $props();
  const isEn = $derived(lang === 'en');

  let steps = $derived(shapData?.waterfall_steps || []);
  let finalCqi = $derived(shapData?.final_cqi || 7.50);

  /** @type {Record<string, string>} */
  const FEATURE_EN = {
    'Исходный рейтинг MAL': 'Baseline MAL Score',
    'Кросс-платформенная калибровка (Probit/MAD-Z)': 'Cross-Platform Calibration (Probit/MAD-Z)',
    'Сигнал рецензий (Student-t IRLS)': 'Review Signal (Student-t IRLS)',
    'Удержание аудитории (Статусы)': 'Audience Retention (Completion)',
    'Культовость без гейтвей-эффекта (CultResidual)': 'Cult Loyalty (CultResidual)',
    'Индекс непопсового гения (Excess 10s)': 'Peak 10/10 Share (Excess 10s)',
    'Лифт нишевых шедевров (Δ_niche, центр.)': 'Niche Masterpiece Lift (Δ_niche)',
    'Насыщение кураторского лифта (tanh)': 'Curatorial Lift Cap (tanh)',
    'Воронка франшизы (Sequel Funnel)': 'Franchise Funnel Adjustment',
    'Поправка на возраст / остывание': 'Age / Cooling Drift',
    'Граничная калибровка шкалы': 'Boundary Scale Calibration',
    'Итоговый CQI': 'Final CQI',
  };

  function featureLabel(raw) {
    if (!isEn) return raw;
    return FEATURE_EN[raw] || raw;
  }

  function stepDesc(raw) {
    if (!isEn || !raw) return raw;
    return String(raw)
      .replace(/^Официальный рейтинг MyAnimeList/, 'Official MyAnimeList rating')
      .replace(/^Выравнивание по наблюдаемым платформам/, 'Aligned across observed platforms')
      .replace(/^Центрированный сдвиг по (\d+) отзывам с Empirical Bayes сжатием/, 'Centered shift from $1 reviews with EB shrinkage')
      .replace(/^Дожитие ([\d.]+)% относительно нормы формата/, 'Retention $1% vs format baseline')
      .replace(/^Избранное:\s*([\d.]+%)\s*сверх нормы для аудитории корня и балла/, 'Favorites: $1 above norm for root audience and score')
      .replace(/^Избранное сверх нормы для аудитории корня и балла/, 'Favorites above norm for root audience and score')
      .replace(/^Доля 10\/10 относительно среднего без WAR-атак/, 'Share of 10/10 ratings vs baseline (WAR-filtered)')
      .replace(/\sп\.п\./g, ' pp')
      .replace(/^Центрированный нишевый вклад относительно глобальной аудитории/, 'Centered niche contribution vs global audience')
      .replace(/\(корень:/g, '(root:')
      .replace(/^Общий гладкий предел суммы CultResidual \+ Excess 10s \+ Δ_niche/, 'Smooth cap across CultResidual + Excess 10s + Δ_niche')
      .replace(/^Компенсация ошибки выжившего \(дожитие r =/, 'Survivor-bias adjustment (funnel r =')
      .replace(/^Эмпирическое остывание нового релиза \(возраст ([\d.]+) мес\.\)/, 'Empirical cooling for new release (age $1 mo.)')
      .replace(/^Гладкое ограничение шкалы/, 'Smooth scale clamp')
      .replace(/^Честная точечная оценка качества:/, 'Honest point estimate:')
      .replace(/^Точечная оценка:/, 'Point estimate:')
      .replace(/\(Ранг-скор:/, '(Rank score:');
  }

  function getBarWidth(impact) {
    const absVal = Math.abs(impact);
    return Math.min(100, Math.max(8, absVal * 35));
  }
</script>

<div class="rounded-xl border border-slate-800 bg-slate-900/80 p-5 shadow-xl backdrop-blur-sm">
 <div class="mb-4 flex items-center justify-between border-b border-slate-800/80 pb-3">
 <div>
 <h3 class="text-base font-bold text-white flex items-center gap-2">
 <span class="inline-block w-2.5 h-2.5 rounded-full bg-indigo-400"></span>
        {isEn ? 'CQI Breakdown (Waterfall)' : 'Разбор оценки CQI (Waterfall)'}
 </h3>
 <p class="text-xs text-slate-400 mt-0.5">
        {isEn ? 'Additive contribution of each factor to the final score' : 'Вклад каждого фактора в итоговый индекс качества'}
 </p>
 </div>
 <div class="text-right">
 <div class="text-xs text-slate-400">{isEn ? 'Final CQI' : 'Итоговый CQI'}</div>
 <div class="text-lg font-black text-indigo-400">{finalCqi.toFixed(3)}</div>
 </div>
 </div>

  {#if steps.length === 0}
 <div class="py-6 text-center text-xs text-slate-500">
      {isEn ? 'Breakdown data unavailable' : 'Данные разбора оценки недоступны'}
 </div>
  {:else}
 <div class="space-y-2.5">
      {#each steps as step, idx}
 <div class="group relative rounded-lg border border-slate-800/60 bg-slate-950/40 p-2.5 transition hover:border-slate-700 hover:bg-slate-950/80">
 <div class="flex items-center justify-between text-xs">
 <div class="flex items-center gap-2 max-w-[65%]">
 <span class="font-mono text-[10px] text-slate-500 w-4 text-right">#{idx + 1}</span>
 <span class="font-medium text-slate-200 truncate">{featureLabel(step.feature)}</span>
 </div>
 <div class="flex items-center gap-3">
 <span class="font-mono font-bold text-xs {step.type === 'positive' ? 'text-emerald-400' : step.type === 'negative' ? 'text-rose-400' : step.type === 'total' ? 'text-indigo-300' : 'text-slate-300'}">
                {step.type === 'base' || step.type === 'total' ? '' : (step.impact >= 0 ? '+' : '')}{step.impact.toFixed(3)}
 </span>
 <span class="inline-block w-14 text-right font-mono text-[11px] text-slate-400 bg-slate-800/50 px-1.5 py-0.5 rounded">
                = {step.running_total.toFixed(3)}
 </span>
 </div>
 </div>

 <!-- Micro visual bar -->
 <div class="mt-2 h-1.5 w-full rounded-full bg-slate-800/60 overflow-hidden flex">
            {#if step.type === 'base'}
 <div class="h-full bg-slate-500 rounded-full" style="width: 75%"></div>
            {:else if step.type === 'positive'}
 <div class="h-full bg-emerald-500 rounded-full ml-auto" style="width: {getBarWidth(step.impact)}%"></div>
            {:else if step.type === 'negative'}
 <div class="h-full bg-rose-500 rounded-full mr-auto" style="width: {getBarWidth(step.impact)}%"></div>
            {:else}
 <div class="h-full bg-gradient-to-r from-indigo-500 to-purple-500 rounded-full" style="width: 100%"></div>
            {/if}
 </div>

 <div class="mt-1.5 text-[11px] text-slate-400 group-hover:text-slate-300">
            {stepDesc(step.description)}
 </div>
 </div>
      {/each}
 </div>
  {/if}
</div>
