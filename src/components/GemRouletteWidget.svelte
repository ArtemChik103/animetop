<script>
  import { isMvOrPromoShort } from '../utils/moodFilter.js';

  let { items = [], watchedSet = new Set(), lang = 'ru', basePrefix = '' } = $props();

  let mood = $state('mind'); // 'mind' | 'cozy' | 'epic' | 'drama' | 'action'
  let length = $state('standalone'); // 'standalone' | 'short' | 'movie' | 'any'
  let niche = $state('gem'); // 'gem' | 'balanced' | 'canon'
  let seed = $state(0);

  const MOODS = [
    { id: 'mind', ru: 'Умный сюжет', en: 'Mind-Bending', genres: ['Mystery', 'Psychological', 'Thriller', 'Suspense'] },
    { id: 'cozy', ru: 'Уют / релакс', en: 'Cozy / Chill', genres: ['Slice of Life', 'Comedy'] },
    { id: 'drama', ru: 'Сильная драма', en: 'Emotional Drama', genres: ['Drama', 'Romance'] },
    { id: 'epic', ru: 'Масштаб / Sci-Fi', en: 'Epic / Sci-Fi', genres: ['Sci-Fi', 'Mecha', 'Adventure', 'Fantasy'] },
    { id: 'action', ru: 'Драйв и спорт', en: 'Action / Sports', genres: ['Action', 'Sports'] },
  ];

  let pool = $derived.by(() => {
    const mObj = MOODS.find((m) => m.id === mood) || MOODS[0];
    return items.filter((it) => {
      if (isMvOrPromoShort(it)) return false;
      const mid = String(it.mal_id || it.id);
      if (watchedSet?.has?.(mid)) return false;
      const gs = it.genres || [];
      if (!gs.some((g) => mObj.genres.includes(g))) return false;
      const fmt = String(it.format_type || '').toLowerCase();
      const eps = Number(it.episodes || 0);
      if (length === 'standalone' && it.is_sequel) return false;
      if (length === 'short' && !(eps >= 2 && eps <= 13 && !fmt.includes('movie'))) return false;
      if (length === 'movie' && !fmt.includes('movie')) return false;
      if (niche === 'gem' && !(it.is_hidden_gem || Number(it.delta ?? 0) >= 0.25)) return false;
      if (niche === 'canon' && Number(it.cqi_rank ?? it.cqi ?? 0) < 8.4) return false;
      return true;
    }).sort((a, b) => {
      const scoreA = Number(a.cqi_rank ?? a.cqi ?? 0) + (niche === 'gem' ? Number(a.delta ?? 0) * 0.6 : 0);
      const scoreB = Number(b.cqi_rank ?? b.cqi ?? 0) + (niche === 'gem' ? Number(b.delta ?? 0) * 0.6 : 0);
      return scoreB - scoreA;
    });
  });

  let picks = $derived.by(() => {
    if (!pool.length) return [];
    if (pool.length <= 3) return pool;
    const cap = Math.min(pool.length, 15);
    const slice = pool.slice(0, cap);
    const out = [];
    for (let i = 0; i < 3; i++) {
      const idx = (seed * 3 + i) % slice.length;
      if (!out.some((x) => (x.mal_id || x.id) === (slice[idx].mal_id || slice[idx].id))) {
        out.push(slice[idx]);
      }
    }
    return out;
  });

  function spin() {
    seed += 1;
  }
</script>

<section class="rounded-2xl border border-emerald-500/40 bg-gradient-to-r from-emerald-950/35 via-slate-900/90 to-indigo-950/35 p-4 sm:p-5 shadow-xl space-y-3">
  <div class="flex flex-wrap items-center justify-between gap-2">
    <div>
      <h2 class="text-sm font-black text-white">
        {lang === 'en' ? 'Hidden Gem Roulette (3 Clicks)' : 'Рулетка скрытых гемов (3 клика)'}
      </h2>
      <p class="text-[11px] text-slate-400">
        {lang === 'en'
          ? 'Pick mood, format, and niche level — get 3 justified picks with why they stand out.'
          : 'Выберите настроение, длину и уровень нишевости — получите 3 обоснованных рекомендации.'}
      </p>
    </div>
    <button type="button" onclick={spin} class="rounded-xl border border-emerald-400/60 bg-emerald-600/25 hover:bg-emerald-600/40 px-3.5 py-1.5 text-xs font-bold text-emerald-100 cursor-pointer">
      {lang === 'en' ? 'Spin again ↻' : 'Крутить ещё ↻'}
    </button>
  </div>

  <div class="grid grid-cols-1 md:grid-cols-3 gap-2 text-xs">
    <div class="flex flex-wrap gap-1.5">
      {#each MOODS as m (m.id)}
        <button type="button" onclick={() => { mood = m.id; seed = 0; }} class="rounded-lg border px-2 py-1 cursor-pointer {mood === m.id ? 'border-emerald-400 bg-emerald-600/30 text-white font-bold' : 'border-slate-700 bg-slate-950 text-slate-300'}">
          {lang === 'en' ? m.en : m.ru}
        </button>
      {/each}
    </div>
    <div class="flex flex-wrap gap-1.5">
      {#each [
        { id: 'standalone', ru: 'Без приквелов', en: 'Standalone' },
        { id: 'short', ru: '≤13 серий', en: '≤13 eps' },
        { id: 'movie', ru: 'Фильм', en: 'Movie' },
        { id: 'any', ru: 'Любое', en: 'Any' },
      ] as opt (opt.id)}
        <button type="button" onclick={() => { length = opt.id; seed = 0; }} class="rounded-lg border px-2 py-1 cursor-pointer {length === opt.id ? 'border-indigo-400 bg-indigo-600/30 text-white font-bold' : 'border-slate-700 bg-slate-950 text-slate-300'}">
          {lang === 'en' ? opt.en : opt.ru}
        </button>
      {/each}
    </div>
    <div class="flex flex-wrap gap-1.5">
      {#each [
        { id: 'gem', ru: 'Недооценённое', en: 'Underrated' },
        { id: 'balanced', ru: 'Баланс', en: 'Balanced' },
        { id: 'canon', ru: 'Канон ≥8.4', en: 'Canon ≥8.4' },
      ] as opt (opt.id)}
        <button type="button" onclick={() => { niche = opt.id; seed = 0; }} class="rounded-lg border px-2 py-1 cursor-pointer {niche === opt.id ? 'border-amber-400 bg-amber-600/30 text-white font-bold' : 'border-slate-700 bg-slate-950 text-slate-300'}">
          {lang === 'en' ? opt.en : opt.ru}
        </button>
      {/each}
    </div>
  </div>

  {#if picks.length === 0}
    <p class="text-xs text-slate-400">{lang === 'en' ? 'No matches — try switching niche level or format.' : 'Пусто — попробуйте сменить формат или уровень нишевости.'}</p>
  {:else}
    <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
      {#each picks as p (p.mal_id || p.id)}
        {@const delta = Number(p.delta ?? 0)}
        {@const why = lang === 'en' ? (p.why_loved_en || p.why_loved || '') : (p.why_loved || p.why_loved_en || '')}
        <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/anime/${p.mal_id || p.id}/`} class="rounded-xl border border-slate-700/80 hover:border-emerald-400/70 bg-slate-950/85 p-3.5 space-y-2 transition flex flex-col justify-between">
          <div class="space-y-1.5">
            <div class="flex items-center justify-between text-[10px] font-mono">
              <span class="text-emerald-400 font-bold">CQI {Number(p.cqi_rank ?? p.cqi ?? 0).toFixed(2)}</span>
              <span class="{delta >= 0 ? 'text-amber-300' : 'text-rose-400'}">MAL {Number(p.mal_score ?? 0).toFixed(2)} ({delta >= 0 ? '+' : ''}{delta.toFixed(2)})</span>
            </div>
            <div class="text-sm font-black text-white line-clamp-2">{p.en}</div>
            {#if why}
              <p class="text-[11px] text-slate-300 line-clamp-3">{why}</p>
            {/if}
          </div>
          <div class="text-[10px] font-mono text-indigo-300">
            {p.year || '—'} • {p.studio || 'Unknown'}{Number(p.rev_adj || 0) >= 0.1 ? (lang === 'en' ? ' • strong reviews' : ' • сильные рецензии') : ''}
          </div>
        </a>
      {/each}
    </div>
  {/if}
</section>
