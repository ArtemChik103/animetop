<script>
  import { handleImageError } from '../utils/imageFallback.js';
  import { formatReleaseType } from '../utils/formatters.js';

  let {
    animeList = [],
    selectedAnime = null,
    isOpen = false,
    lang = 'ru',
    onClose = null,
    onSelectAnime = null,
  } = $props();
  const isEn = $derived(lang === 'en');

  let activeId = $state(null);

  $effect(() => {
    if (selectedAnime?.id) {
      activeId = selectedAnime.id;
    } else if (animeList.length > 0 && !animeList.some(a => String(a.id) === String(activeId))) {
      activeId = animeList[0].id;
    }
  });

  function handleKeydown(e) {
    if (isOpen && e.key === 'Escape') {
      onClose?.();
    }
  }

  let activeAnime = $derived(
    animeList.find(a => String(a.id) === String(activeId)) || selectedAnime || animeList[0] || {}
  );

  let advisorData = $derived.by(() => {
    if (!activeAnime) return null;
    const totalEps = Number(activeAnime.episodes_total || activeAnime.episodes_aired || 12);
    const fmt = String(activeAnime.format_type || activeAnime.category || '').toLowerCase();
    const isMovie = fmt.includes('movie') || totalEps <= 1;
    const cr = activeAnime.retention?.completion_ratio;
    const pacingRaw = activeAnime.aspects?.pacing;
    const pacingScore = pacingRaw !== null && pacingRaw !== undefined
      ? Number(typeof pacingRaw === 'object' ? pacingRaw.score : pacingRaw)
      : null;
    const genres = activeAnime.genres || [];

    const hasHooks = genres.some(g => ['Thriller', 'Mystery', 'Suspense', 'Action', 'Sci-Fi'].includes(g));
    const isRelaxed = genres.some(g => ['Slice of Life', 'Comedy', 'Romance'].includes(g));

    let bingeScore = isMovie ? 9.5 : (totalEps <= 13 ? 7.6 : totalEps <= 26 ? 6.8 : 5.4);
    let weeklyScore = isMovie ? 2.5 : (totalEps <= 13 ? 5.2 : totalEps <= 26 ? 6.6 : 7.8);
    if (hasHooks && !isMovie) bingeScore += 1.0;
    if (isRelaxed && !isMovie) weeklyScore += 1.1;
    if (pacingScore !== null) {
      bingeScore += (pacingScore - 8.0) * 0.4;
    }
    bingeScore = Number(Math.max(1.0, Math.min(10.0, bingeScore)).toFixed(1));
    weeklyScore = Number(Math.max(1.0, Math.min(10.0, weeklyScore)).toFixed(1));

    const optimalFormat = isMovie ? 'single_session' : (bingeScore >= weeklyScore ? 'binge_rush' : 'weekly_savor');
    const badgeRu = isMovie
      ? (isEn ? 'Feature film (1 session)' : 'Полнометражный просмотр (1 сеанс)')
      : optimalFormat === 'binge_rush'
        ? (isEn ? 'Best binged' : 'Лучше залпом (Binge)')
        : (isEn ? 'Best paced weekly' : 'Лучше дозированно (Weekly)');
    const recRu = isMovie
      ? (isEn ? 'Compact standalone runtime designed to watch in a single sitting.' : 'Короткий цельный хронометраж рассчитан на просмотр за один вечер.')
      : optimalFormat === 'binge_rush'
        ? (isEn ? 'Compact season or high plot momentum: episodes flow well back-to-back without long breaks.' : 'Компактный сезон или высокая событийная плотность: серии отлично смотрятся подряд без долгих пауз.')
        : (isEn ? 'Longer run or contemplative pacing: ideal at 1–3 episodes per sitting to avoid burnout.' : 'Длинная дистанция или размеренная атмосфера: оптимально смотреть по 1–3 серии за раз без выгорания.');
    const scheduleTip = isMovie
      ? (isEn ? 'One complete sitting' : 'Один цельный просмотр')
      : totalEps <= 13
        ? (isEn ? 'Sessions of 3–4 episodes (2–3 evenings)' : 'Сессии по 3–4 серии (2–3 вечера)')
        : (isEn ? 'Steady pace of 2–3 episodes per day' : 'Регулярный график по 2–3 серии в день');

    const dropPct = activeAnime.retention?.drop_rate;
    const fatigueDanger = dropPct != null && dropPct > 10
      ? (isEn ? 'Elevated' : 'Повышенная')
      : (totalEps > 30 ? (isEn ? 'Moderate' : 'Умеренная') : (isEn ? 'Low' : 'Низкая'));

    return {
      bingeScore,
      weeklyScore,
      optimalFormat,
      badgeRu,
      recRu,
      scheduleTip,
      fatigueDanger,
      streamModel: formatReleaseType(activeAnime.format_type || activeAnime.category, lang),
      cliffhangerFactor: hasHooks ? 0.78 : 0.45,
      emotionalAftertaste: isRelaxed || genres.includes('Drama') ? 0.75 : 0.55,
      pacingDisplay: pacingScore !== null ? `${pacingScore.toFixed(1)} / 10` : (isEn ? 'N/A (< 5 mentions)' : 'Н/Д (< 5 упом.)'),
      completionDisplay: cr != null ? `${Math.round(cr * 100)}%` : `${activeAnime.retention?.retention_rate ?? '—'}%`,
      totalEps,
    };
  });
</script>

<svelte:window onkeydown={handleKeydown} />

{#if isOpen}
 <div class="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-6 bg-slate-950/85 backdrop-blur-md overflow-y-auto">
   <button
     type="button"
     class="fixed inset-0 w-full h-full cursor-default -z-10 bg-transparent border-0"
     onclick={() => onClose?.()}
     aria-label={isEn ? 'Close advisor' : 'Закрыть советник'}
   ></button>
 <div
      role="dialog"
      aria-modal="true"
      class="relative w-full max-w-3xl max-h-[90vh] overflow-y-auto rounded-3xl border border-indigo-700/60 bg-slate-900 shadow-2xl text-slate-100 flex flex-col p-6 sm:p-8"
    >
 <!-- Close Button -->
 <button
        type="button"
        onclick={onClose}
        aria-label={isEn ? 'Close' : 'Закрыть'}
        class="absolute top-5 right-5 z-10 flex h-9 w-9 items-center justify-center rounded-full bg-slate-800 text-slate-400 hover:bg-slate-700 hover:text-white transition"
      >
 <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" /></svg>
 </button>

 <!-- Header -->
 <div class="border-b border-slate-800 pb-5 mb-6">
 <div class="flex items-center gap-2">
 <span class="rounded bg-indigo-500/20 text-indigo-400 font-mono text-xs font-bold px-2 py-0.5 border border-indigo-500/30">
            HONEST CQI
 </span>
 <span class="text-xs text-slate-400">{isEn ? 'Viewing format advisor' : 'Алгоритмический советник по формату просмотра'}</span>
 </div>
 <h2 class="text-2xl font-black text-white mt-1">{isEn ? 'Advisor: Binge vs Weekly' : 'Советник: Залпом vs По серии в неделю'}</h2>
 <p class="text-xs text-slate-400 mt-1">
          {isEn
            ? 'Factors in episode count, airing status, ABSA pacing, and rating cooling.'
            : 'Анализ учитывает число эпизодов, статус выхода, темп (ABSA) и кривую остывания.'}
 </p>

 <!-- Title Selector -->
 <div class="mt-4">
 <label for="binge-anime-select" class="block text-[11px] font-semibold text-slate-400 uppercase tracking-wider mb-1.5">
            {isEn ? 'Select a title:' : 'Выберите тайтл сезона:'}
 </label>
 <select
            id="binge-anime-select"
            bind:value={activeId}
            class="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-xs font-semibold text-slate-200 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500 transition"
          >
            {#each animeList as item}
 <option value={item.id}>#{item.rank} {item.en || item.title} ({item.primary_genre || 'Action'})</option>
            {/each}
 </select>
 </div>
 </div>

 <!-- Active Title Hero Card -->
      {#if activeAnime && advisorData}
 <div class="space-y-6">
 <div class="rounded-2xl border border-slate-800 bg-slate-950/70 p-5 flex flex-col sm:flex-row items-start sm:items-center gap-4">
 <img
              src={activeAnime.poster || activeAnime.image}
              alt={activeAnime.en}
              class="w-16 h-24 rounded-xl object-cover border border-slate-700 shrink-0 bg-slate-900"
              referrerpolicy="no-referrer"
              onerror={(e) => handleImageError(e, activeAnime.en, activeAnime.primary_genre, activeAnime.studio)}
            />
 <div class="flex-1 min-w-0">
 <div class="flex flex-wrap items-center gap-2 mb-1">
 <span class="text-xs text-indigo-400 font-bold">{activeAnime.studio}</span>
 <span class="text-xs text-slate-600">•</span>
 <span class="text-xs text-slate-400">{activeAnime.episodes_aired || activeAnime.episodes_total || 12} {isEn ? 'ep.' : 'эп.'}</span>
 <span class="text-xs text-slate-600">•</span>
 <span class="rounded bg-slate-800 px-2 py-0.5 text-[10px] text-slate-300 font-medium">
                  {advisorData.streamModel}
 </span>
 </div>
 <h3 class="text-base font-bold text-white truncate">{activeAnime.en || activeAnime.title}</h3>
 <div class="mt-2 inline-flex items-center gap-1.5 rounded-lg bg-indigo-950/60 border border-indigo-700/60 px-2.5 py-1 text-xs font-bold text-indigo-300">
 <span>{advisorData.badgeRu}</span>
 </div>
 </div>
 </div>

 <!-- Dual Scores Progress -->
 <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
 <!-- Binge Score Card -->
 <div class="rounded-2xl border border-slate-800 bg-slate-950/70 p-4">
 <div class="flex items-center justify-between mb-2">
 <span class="text-xs font-semibold text-slate-300">
                  {isEn ? 'Binge Watch' : 'Просмотр залпом (Binge)'}
 </span>
 <span class="font-mono text-sm font-bold text-indigo-400">
                  {advisorData.bingeScore} / 10
 </span>
 </div>
 <div class="w-full h-2.5 bg-slate-800 rounded-full overflow-hidden">
 <div
                  class="h-full bg-gradient-to-r from-indigo-500 to-cyan-400 rounded-full transition-all duration-500"
                  style="width: {advisorData.bingeScore * 10}%"
                ></div>
 </div>
 <div class="flex justify-between text-[10px] text-slate-400 mt-1.5">
 <span>{isEn ? 'Cliffhangers' : 'Клиффхэнгеры'}: {Math.round(advisorData.cliffhangerFactor * 100)}%</span>
 <span>{isEn ? 'Plot density' : 'Плотность сюжета'}</span>
 </div>
 </div>

 <!-- Weekly Savor Score Card -->
 <div class="rounded-2xl border border-slate-800 bg-slate-950/70 p-4">
 <div class="flex items-center justify-between mb-2">
 <span class="text-xs font-semibold text-slate-300">
                  {isEn ? 'Weekly Pace' : 'Еженедельный просмотр (Weekly)'}
 </span>
 <span class="font-mono text-sm font-bold text-amber-400">
                  {advisorData.weeklyScore} / 10
 </span>
 </div>
 <div class="w-full h-2.5 bg-slate-800 rounded-full overflow-hidden">
 <div
                  class="h-full bg-gradient-to-r from-amber-500 to-orange-400 rounded-full transition-all duration-500"
                  style="width: {advisorData.weeklyScore * 10}%"
                ></div>
 </div>
 <div class="flex justify-between text-[10px] text-slate-400 mt-1.5">
 <span>{isEn ? 'Emotional resonance' : 'Эмоциональное послевкусие'}: {Math.round(advisorData.emotionalAftertaste * 100)}%</span>
 <span>{isEn ? 'Reflection' : 'Рефлексия'}</span>
 </div>
 </div>
 </div>

 <!-- Recommendation Banner -->
 <div class="rounded-2xl border border-indigo-800/60 bg-gradient-to-br from-indigo-950/50 to-slate-950 p-5 space-y-3">
 <div class="flex items-center gap-2">
 <div class="flex h-7 w-7 items-center justify-center rounded-lg bg-indigo-500/20 text-indigo-300 text-xs font-bold border border-indigo-500/30">
                TIP
 </div>
 <div class="text-xs font-bold uppercase tracking-wider text-indigo-300">
                {isEn ? 'Recommended Watch Schedule' : 'Рекомендованный график просмотра'}
 </div>
 </div>
 <div class="text-sm font-semibold text-white">
              {advisorData.scheduleTip}
 </div>
 <p class="text-xs text-slate-300 leading-relaxed">
              {advisorData.recRu}
 </p>
 </div>

 <!-- Analytical Diagnostic Grid -->
 <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
          <div class="rounded-xl border border-slate-800 bg-slate-950/50 p-3 space-y-1">
            <span class="text-[11px] text-slate-400 font-medium">{isEn ? 'Audience retention' : 'Дожитие аудитории'}</span>
            <div class="text-xs font-bold text-slate-200 font-mono leading-snug">{advisorData.completionDisplay}</div>
          </div>
 <div class="rounded-xl border border-slate-800 bg-slate-950/50 p-3 space-y-1">
 <span class="text-[11px] text-slate-400 font-medium">{isEn ? 'Pacing score (ABSA)' : 'Оценка темпа (ABSA)'}</span>
 <div class="text-xs font-bold text-emerald-400 font-mono">{advisorData.pacingDisplay}</div>
 </div>
 <div class="rounded-xl border border-slate-800 bg-slate-950/50 p-3 space-y-1">
 <span class="text-[11px] text-slate-400 font-medium">{isEn ? 'Fatigue risk' : 'Опасность усталости от повторов'}</span>
 <div class="text-xs font-bold text-indigo-300">{advisorData.fatigueDanger}</div>
 </div>
 </div>
 </div>
      {/if}
 </div>
 </div>
{/if}
