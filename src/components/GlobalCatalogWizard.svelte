<script>
  let {
    lang = 'en',
    basePrefix = '',
    showWizard = $bindable(false),
    wizFormat = $bindable('any'),
    wizEra = $bindable('any'),
    wizVibe = $bindable('any'),
    wizMinCqi = $bindable(true),
    wizHideWatched = $bindable(false),
    wizStandalone = $bindable(false),
    availableTropes = [],
    tropeLabels = {},
    tropeLabelsEn = {},
    wizardPool = [],
    wizardPicks = [],
    luckyPick = null,
    onFeelLucky = () => {},
  } = $props();
</script>

<!-- Tonight's Pick Wizard -->
<div class="rounded-2xl border border-indigo-500/40 bg-gradient-to-r from-indigo-950/50 via-purple-950/30 to-slate-900/80 p-4 shadow-xl space-y-3">
  <div class="flex flex-wrap items-center justify-between gap-2">
    <div>
      <div class="text-sm font-black text-white">{lang === 'en' ? "Tonight's Pick (Top-5)" : 'Подбери на вечер (Топ-5 по вкусу)'}</div>
      <div class="text-[11px] text-slate-400">{lang === 'en' ? 'Choose format, era, and vibe for 5 top Honest CQI picks.' : 'Выберите формат, эпоху и настроение — мгновенно получите 5 лучших рекомендаций по Honest CQI.'}</div>
    </div>
    <div class="flex flex-wrap items-center gap-2">
      <button
        type="button"
        onclick={() => onFeelLucky()}
        class="rounded-xl border border-amber-400/50 bg-amber-950/50 hover:bg-amber-900/60 px-3 py-1.5 text-xs font-bold text-amber-200 cursor-pointer transition"
      >
        {lang === 'en' ? "I'm Feeling Lucky" : 'Мне повезёт'}
      </button>
      <button
        type="button"
        onclick={() => (showWizard = !showWizard)}
        class="rounded-xl border border-indigo-400/50 bg-indigo-600/30 hover:bg-indigo-600/50 px-3.5 py-1.5 text-xs font-bold text-indigo-100 cursor-pointer transition"
      >
        {showWizard ? (lang === 'en' ? 'Hide picks' : 'Скрыть подбор') : (lang === 'en' ? 'Pick Top-5' : 'Подобрать топ-5')}
      </button>
    </div>
  </div>
  {#if showWizard}
    <div class="grid grid-cols-1 sm:grid-cols-3 gap-2.5 pt-2 border-t border-slate-800/80">
      <select bind:value={wizFormat} aria-label={lang === 'en' ? 'Format' : 'Формат'} class="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-200">
        <option value="any">{lang === 'en' ? 'Any format' : 'Любой формат'}</option>
        <option value="movie">{lang === 'en' ? 'Movie / Special' : 'Полнометражка / спешл'}</option>
        <option value="short">{lang === 'en' ? 'Short series (≤13 eps)' : 'Короткий сериал (≤13 серий)'}</option>
        <option value="series">{lang === 'en' ? 'Series / ONA' : 'Сериал / ONA'}</option>
      </select>
      <select bind:value={wizEra} aria-label={lang === 'en' ? 'Era' : 'Эпоха'} class="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-200">
        <option value="any">{lang === 'en' ? 'Any era (1960–2026)' : 'Любая эпоха (1960–2026)'}</option>
        <option value="classic">{lang === 'en' ? 'Classic (< 2010)' : 'Классика (< 2010)'}</option>
        <option value="2010s">2010–2019</option>
        <option value="2020s">2020–2026</option>
      </select>
      <select bind:value={wizVibe} aria-label={lang === 'en' ? 'Mood / trope' : 'Настроение / троп'} class="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-200">
        <option value="any">{lang === 'en' ? 'Any vibe' : 'Любой вайб'}</option>
        {#each availableTropes as [tKey]}
          <option value={tKey}>{(lang === 'en' ? tropeLabelsEn[tKey] : tropeLabels[tKey]) || tKey}</option>
        {/each}
      </select>
    </div>
    <div class="flex flex-wrap items-center gap-4 text-xs text-slate-300">
      <label class="inline-flex items-center gap-1.5 cursor-pointer">
        <input type="checkbox" bind:checked={wizMinCqi} class="rounded border-slate-600 bg-slate-900 text-emerald-500" />
        <span>{lang === 'en' ? 'Only CQI ≥ 8.2' : 'Только CQI ≥ 8.2'}</span>
      </label>
      <label class="inline-flex items-center gap-1.5 cursor-pointer">
        <input type="checkbox" bind:checked={wizHideWatched} class="rounded border-slate-600 bg-slate-900 text-emerald-500" />
        <span>{lang === 'en' ? 'Hide watched' : 'Скрыть просмотренное'}</span>
      </label>
      <label class="inline-flex items-center gap-1.5 cursor-pointer">
        <input type="checkbox" bind:checked={wizStandalone} class="rounded border-slate-600 bg-slate-900 text-emerald-500" />
        <span>{lang === 'en' ? 'Standalone (no prequel needed)' : 'Без приквелов (standalone)'}</span>
      </label>
      <span class="font-mono text-[11px] text-slate-400">{lang === 'en' ? `Pool: ${wizardPool.length}` : `В пуле: ${wizardPool.length}`}</span>
    </div>
    {#if luckyPick}
      <a href={`${basePrefix}${lang === 'en' ? '' : '/ru'}/anime/${luckyPick.mal_id || luckyPick.id}/`} class="block rounded-xl border border-amber-400/60 bg-amber-950/30 hover:bg-amber-950/50 p-3.5 transition">
        <div class="flex items-center justify-between gap-2 text-[11px] font-mono">
          <span class="text-amber-300 font-bold">{lang === 'en' ? 'LUCKY PICK' : 'СЛУЧАЙНАЯ НАХОДКА'}</span>
          <span class="text-emerald-400 font-bold">CQI {Number(luckyPick.cqi_rank ?? luckyPick.cqi ?? 0).toFixed(2)} • MAL {Number(luckyPick.mal_score ?? 0).toFixed(2)}</span>
        </div>
        <div class="text-sm font-black text-white mt-1">{luckyPick.en}</div>
        {#if lang === 'en' ? (luckyPick.why_loved_en || luckyPick.why_loved) : luckyPick.why_loved}
          <div class="text-xs text-slate-300 mt-1 line-clamp-2">{lang === 'en' ? (luckyPick.why_loved_en || luckyPick.why_loved) : luckyPick.why_loved}</div>
        {/if}
      </a>
    {/if}
    {#if wizardPicks.length === 0}
      <p class="text-xs text-slate-400">{lang === 'en' ? 'No titles match this combination — try relaxing era or vibe.' : 'По этой комбинации тайтлов нет — попробуйте ослабить эпоху или вайб.'}</p>
    {:else}
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2.5 pt-1">
        {#each wizardPicks as pick, i (pick.mal_id || pick.id)}
          <a href={`${basePrefix}${lang === 'en' ? '' : '/ru'}/anime/${pick.mal_id || pick.id}/`} class="rounded-xl border border-slate-700/80 hover:border-emerald-400/60 bg-slate-950/80 p-3 flex flex-col justify-between gap-2 transition">
            <div>
              <div class="flex items-center justify-between text-[10px] font-mono">
                <span class="text-amber-300 font-bold">#{i + 1}</span>
                <span class="text-emerald-400 font-bold">CQI {Number(pick.cqi_rank ?? pick.cqi ?? 0).toFixed(2)}</span>
              </div>
              <div class="text-xs font-bold text-white mt-1 line-clamp-2">{pick.en}</div>
              {#if lang === 'en' ? (pick.why_loved_en || pick.why_loved) : pick.why_loved}
                <div class="text-[10px] text-slate-400 mt-1 line-clamp-2">{lang === 'en' ? (pick.why_loved_en || pick.why_loved) : pick.why_loved}</div>
              {/if}
            </div>
            <div class="text-[10px] font-mono text-slate-400">{pick.year || '—'} • MAL {Number(pick.mal_score ?? 0).toFixed(2)}</div>
          </a>
        {/each}
      </div>
    {/if}
  {/if}
</div>
