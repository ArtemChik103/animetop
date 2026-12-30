<script>
  let {
    lang = 'en',
    basePrefix = '',
    user1Src = $bindable('anilist'),
    user1Name = $bindable(''),
    user2Src = $bindable('anilist'),
    user2Name = $bindable(''),
    sharedLoading = false,
    sharedError = '',
    sharedResult = null,
    onCompute,
  } = $props();
</script>

<div class="rounded-2xl border border-cyan-800/60 bg-slate-900/90 p-5 space-y-4 shadow-xl">
  <div>
    <h2 class="text-base font-black text-white">
      {lang === 'en' ? 'Two Lists Side-by-Side — Shared Picks' : 'Два списка рядом — что посмотреть вдвоём'}
    </h2>
    <p class="text-xs text-slate-400 mt-1">
      {lang === 'en'
        ? 'Enter two public AniList or Shikimori usernames to find overlap and unwatched anime matching both 5D taste profiles.'
        : 'Введите два публичных ника AniList или Shikimori: покажем общие оценки и топ-10 непросмотренных тайтлов, которые зайдут обоим по 5D-вкусу и Honest CQI.'}
    </p>
  </div>
  <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
    <div class="flex gap-2">
      <select aria-label="List 1 source" bind:value={user1Src} class="rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-slate-200">
        <option value="anilist">AniList</option>
        <option value="shikimori">Shikimori</option>
      </select>
      <input type="text" bind:value={user1Name} placeholder={lang === 'en' ? 'Nickname #1...' : 'Никнейм #1...'} class="flex-1 min-w-0 rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-100 placeholder-slate-400" />
    </div>
    <div class="flex gap-2">
      <select aria-label="List 2 source" bind:value={user2Src} class="rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-slate-200">
        <option value="anilist">AniList</option>
        <option value="shikimori">Shikimori</option>
      </select>
      <input type="text" bind:value={user2Name} placeholder={lang === 'en' ? 'Nickname #2...' : 'Никнейм #2...'} class="flex-1 min-w-0 rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-100 placeholder-slate-400" />
    </div>
  </div>
  <button type="button" disabled={sharedLoading} onclick={() => onCompute?.()} class="rounded-xl bg-emerald-700 hover:bg-emerald-600 disabled:opacity-50 px-4 py-2 text-xs font-bold text-white cursor-pointer">
    {sharedLoading ? (lang === 'en' ? 'Comparing...' : 'Сравнение...') : (lang === 'en' ? 'Find shared picks' : 'Подобрать общее')}
  </button>
  {#if sharedError}
    <div class="rounded-xl border border-rose-700/60 bg-rose-950/40 px-3 py-2 text-xs text-rose-300">{sharedError}</div>
  {/if}
  {#if sharedResult}
    <div class="space-y-4 pt-3 border-t border-slate-800">
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-2 text-center font-mono text-xs">
        <div class="rounded-xl bg-slate-950 border border-slate-800 p-2.5"><div class="text-[10px] font-sans text-slate-400">{sharedResult.n1}</div><div class="text-lg font-black text-indigo-300">{sharedResult.count1}</div></div>
        <div class="rounded-xl bg-slate-950 border border-slate-800 p-2.5"><div class="text-[10px] font-sans text-slate-400">{sharedResult.n2}</div><div class="text-lg font-black text-cyan-300">{sharedResult.count2}</div></div>
        <div class="rounded-xl bg-slate-950 border border-slate-800 p-2.5"><div class="text-[10px] font-sans text-slate-400">{lang === 'en' ? 'Rated overlap' : 'Общих оценок'}</div><div class="text-lg font-black text-white">{sharedResult.overlapCount}</div></div>
        <div class="rounded-xl bg-slate-950 border border-slate-800 p-2.5"><div class="text-[10px] font-sans text-slate-400">{lang === 'en' ? 'Taste match' : 'Совпадение'}</div><div class="text-lg font-black text-emerald-400">{sharedResult.compatPct != null ? `${sharedResult.compatPct}%` : 'N/A'}</div></div>
      </div>
      {#if sharedResult.sharedFavs.length > 0 || sharedResult.disputes.length > 0}
        <div class="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
          {#if sharedResult.sharedFavs.length > 0}
            <div class="rounded-xl border border-emerald-800/50 bg-emerald-950/20 p-3 space-y-1">
              <div class="font-bold text-emerald-300 uppercase text-[10px]">{lang === 'en' ? 'Shared favorites' : 'Общие фавориты'}</div>
              {#each sharedResult.sharedFavs as f (f.it.mal_id || f.it.id)}
                <div class="flex justify-between gap-2"><span class="text-slate-200 truncate">{f.it.en}</span><span class="font-mono text-emerald-300 shrink-0">{f.s1} / {f.s2}</span></div>
              {/each}
            </div>
          {/if}
          {#if sharedResult.disputes.length > 0}
            <div class="rounded-xl border border-rose-800/50 bg-rose-950/20 p-3 space-y-1">
              <div class="font-bold text-rose-300 uppercase text-[10px]">{lang === 'en' ? 'Biggest disputes' : 'Главные споры'}</div>
              {#each sharedResult.disputes as d (d.it.mal_id || d.it.id)}
                <div class="flex justify-between gap-2"><span class="text-slate-200 truncate">{d.it.en}</span><span class="font-mono text-rose-300 shrink-0">{d.s1} vs {d.s2}</span></div>
              {/each}
            </div>
          {/if}
        </div>
      {/if}
      <div class="space-y-2">
        <h3 class="text-xs font-bold uppercase tracking-wider text-amber-300">{lang === 'en' ? 'Top-10 Unwatched Picks for Both' : 'Топ-10 непросмотренных для обоих'}</h3>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
          {#each sharedResult.picks as p, i (p.it.mal_id || p.it.id)}
            <a href={`${basePrefix}${lang === 'en' ? '' : '/ru'}/anime/${p.it.mal_id || p.it.id}/`} class="flex items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-950/80 hover:border-emerald-500/50 px-3 py-2 text-xs transition">
              <span class="truncate text-slate-200"><strong class="font-mono text-slate-400 mr-1.5">#{i + 1}</strong>{p.it.en}</span>
              <span class="font-mono shrink-0 flex gap-1.5"><span class="text-cyan-300 font-bold">{p.matchPct}%</span><span class="text-emerald-400 font-bold">{Number(p.it.cqi_rank ?? 0).toFixed(2)}</span></span>
            </a>
          {/each}
        </div>
      </div>
    </div>
  {/if}
</div>
