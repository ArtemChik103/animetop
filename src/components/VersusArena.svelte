<script>
  import { onMount, untrack } from 'svelte';
  import { handleImageError, resolvePosterUrl } from '../utils/imageFallback.js';
  import { loadLang } from '../utils/i18n.js';

  let { items = [] } = $props();
  const basePrefix = (import.meta.env.BASE_URL || '/').replace(/\/+$/, '');
  let lang = $state('ru');
  let mode = $state('arena'); // 'arena' | 'quiz'
  let idA = $state(untrack(() => String(items[0]?.mal_id || items[0]?.id || '820')));
  let idB = $state(untrack(() => String(items[1]?.mal_id || items[1]?.id || '52991')));
  let toast = $state('');

  // Higher / Lower quiz state
  let quizA = $state(/** @type {any} */ (null));
  let quizB = $state(/** @type {any} */ (null));
  let quizAnswered = $state(false);
  let quizCorrect = $state(false);
  let streak = $state(0);
  let bestStreak = $state(0);

  const byId = $derived(new Map(items.map((x) => [String(x.mal_id || x.id), x])));
  const a = $derived(byId.get(idA) || items[0]);
  const b = $derived(byId.get(idB) || items[1] || items[0]);

  const DIMS = [
    ['plot', 'Plot', 'Сюжет'],
    ['animation', 'Animation', 'Анимация'],
    ['sound', 'Sound', 'Звук'],
    ['characters', 'Characters', 'Персонажи'],
    ['pacing', 'Pacing', 'Темп'],
  ];

  /** @param {any} it @param {string} k */
  function asp(it, k) {
    const v = it?.aspects?.[k];
    if (v == null) return null;
    const n = Number(typeof v === 'object' ? v.score : v);
    return Number.isFinite(n) ? n : null;
  }

  function pickQuizPair() {
    if (items.length < 4) return;
    const pool = items.slice(0, Math.min(items.length, 320));
    let i = Math.floor(Math.random() * pool.length);
    let j = Math.floor(Math.random() * pool.length);
    let tries = 0;
    while (
      (i === j || Math.abs(Number(pool[i].cqi_rank ?? 0) - Number(pool[j].cqi_rank ?? 0)) < 0.08) &&
      tries < 40
    ) {
      j = Math.floor(Math.random() * pool.length);
      tries++;
    }
    quizA = pool[i];
    quizB = pool[j];
    quizAnswered = false;
  }

  /** @param {'a'|'b'} pick */
  function answerQuiz(pick) {
    if (!quizA || !quizB || quizAnswered) return;
    const sa = Number(quizA.cqi_rank ?? quizA.cqi ?? 0);
    const sb = Number(quizB.cqi_rank ?? quizB.cqi ?? 0);
    const win = pick === 'a' ? sa >= sb : sb >= sa;
    quizCorrect = win;
    quizAnswered = true;
    if (win) {
      streak += 1;
      if (streak > bestStreak) {
        bestStreak = streak;
        try { localStorage.setItem('animetop_hl_best', String(bestStreak)); } catch { /* ignore */ }
      }
    } else {
      streak = 0;
    }
  }

  function randomArenaDuel() {
    if (items.length < 2) return;
    const pool = items.slice(0, Math.min(items.length, 250));
    const i = Math.floor(Math.random() * pool.length);
    let j = Math.floor(Math.random() * pool.length);
    while (j === i) j = Math.floor(Math.random() * pool.length);
    idA = String(pool[i].mal_id || pool[i].id);
    idB = String(pool[j].mal_id || pool[j].id);
    syncUrl();
  }

  function syncUrl() {
    if (typeof window === 'undefined') return;
    const u = new URL(window.location.href);
    u.searchParams.set('a', idA);
    u.searchParams.set('b', idB);
    window.history.replaceState({}, '', u.toString());
  }

  function copyDuelLink() {
    syncUrl();
    navigator.clipboard?.writeText(window.location.href).catch(() => {});
    toast = lang === 'en' ? 'Duel link copied!' : 'Ссылка на дуэль скопирована!';
    setTimeout(() => { toast = ''; }, 1800);
  }

  onMount(() => {
    lang = loadLang();
    const onLang = (e) => { if (e?.detail === 'en' || e?.detail === 'ru') lang = e.detail; };
    window.addEventListener('animetop-lang-change', onLang);
    try {
      bestStreak = Number(localStorage.getItem('animetop_hl_best') || 0);
      const q = new URLSearchParams(window.location.search);
      const qa = q.get('a');
      const qb = q.get('b');
      if (qa && byId.has(qa)) idA = qa;
      if (qb && byId.has(qb)) idB = qb;
      if (q.get('mode') === 'quiz') mode = 'quiz';
    } catch { /* ignore */ }
    pickQuizPair();
    return () => window.removeEventListener('animetop-lang-change', onLang);
  });
</script>

<div class="space-y-6">
  <div class="flex flex-wrap items-center justify-between gap-3">
    <div class="inline-flex rounded-xl border border-slate-700 bg-slate-950 p-1 text-xs">
      <button type="button" onclick={() => (mode = 'arena')} class="px-3.5 py-1.5 rounded-lg font-bold cursor-pointer {mode === 'arena' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'}">
        {lang === 'en' ? '1v1 Battle Arena' : 'Битва 1v1'}
      </button>
      <button type="button" onclick={() => (mode = 'quiz')} class="px-3.5 py-1.5 rounded-lg font-bold cursor-pointer {mode === 'quiz' ? 'bg-emerald-600 text-white' : 'text-slate-400 hover:text-white'}">
        {lang === 'en' ? 'Higher / Lower Quiz' : 'Угадай выше/ниже'}
      </button>
    </div>

    {#if mode === 'arena'}
      <div class="flex items-center gap-2 text-xs">
        <button type="button" onclick={randomArenaDuel} class="rounded-xl border border-amber-500/50 bg-amber-950/50 hover:bg-amber-900/50 px-3 py-1.5 font-semibold text-amber-200 cursor-pointer">
          {lang === 'en' ? 'Random duel' : 'Случайная пара'}
        </button>
        <button type="button" onclick={copyDuelLink} class="rounded-xl border border-indigo-500/50 bg-indigo-950/50 hover:bg-indigo-900/50 px-3 py-1.5 font-semibold text-indigo-200 cursor-pointer">
          {toast || (lang === 'en' ? 'Share duel' : 'Поделиться дуэлью')}
        </button>
      </div>
    {:else}
      <div class="text-xs font-mono text-slate-300">
        {lang === 'en' ? 'Streak' : 'Серия'}: <strong class="text-emerald-400">{streak}</strong> •
        {lang === 'en' ? 'Best' : 'Рекорд'}: <strong class="text-amber-300">{bestStreak}</strong>
      </div>
    {/if}
  </div>

  {#if mode === 'arena' && a && b}
    <div class="grid grid-cols-1 md:grid-cols-2 gap-5">
      {#each [
        { slot: 'a', item: a, color: 'border-indigo-500/40', val: idA },
        { slot: 'b', item: b, color: 'border-purple-500/40', val: idB },
      ] as s (s.slot)}
        <div class="rounded-2xl border {s.color} bg-slate-900/90 p-5 space-y-4 shadow-xl">
          <select
            aria-label={`Select anime ${s.slot.toUpperCase()}`}
            value={s.val}
            onchange={(e) => {
              if (s.slot === 'a') idA = e.currentTarget.value;
              else idB = e.currentTarget.value;
              syncUrl();
            }}
            class="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-100"
          >
            {#each items as it (it.mal_id || it.id)}
              <option value={String(it.mal_id || it.id)}>#{it.global_rank || '?'} {it.en} ({Number(it.cqi_rank ?? 0).toFixed(2)})</option>
            {/each}
          </select>
          <div class="flex gap-4 items-start">
            <img src={resolvePosterUrl(s.item.poster, basePrefix)} alt={s.item.en} width="96" height="138" referrerpolicy="no-referrer" onerror={(e) => handleImageError(e, s.item.en, s.item.primary_genre, s.item.studio)} class="w-24 h-[138px] rounded-xl object-cover border border-slate-700 shrink-0 bg-slate-950" />
            <div class="min-w-0 flex-1 space-y-2">
              <a href={`${basePrefix}/anime/${s.item.mal_id || s.item.id}/`} class="text-lg font-black text-white hover:text-indigo-300 line-clamp-2 leading-tight block">{s.item.en}</a>
              <div class="text-xs text-slate-400">{s.item.studio} • {s.item.year || '—'}</div>
              <div class="flex flex-wrap gap-2 font-mono">
                <span class="rounded-lg bg-emerald-950/70 border border-emerald-700/50 px-2.5 py-1 text-base font-black text-emerald-400">{Number(s.item.cqi_rank ?? 0).toFixed(2)}</span>
                <span class="rounded-lg bg-slate-950 border border-slate-800 px-2 py-1 text-xs text-slate-300">MAL {Number(s.item.mal_score ?? 0).toFixed(2)}</span>
                <span class="rounded-lg bg-slate-950 border border-slate-800 px-2 py-1 text-xs {Number(s.item.delta ?? 0) >= 0 ? 'text-emerald-300' : 'text-rose-400'}">Δ {Number(s.item.delta ?? 0) >= 0 ? '+' : ''}{Number(s.item.delta ?? 0).toFixed(2)}</span>
              </div>
              {#if s.item.why_loved}
                <p class="text-[11px] text-slate-300 line-clamp-3">{s.item.why_loved}</p>
              {/if}
            </div>
          </div>
        </div>
      {/each}
    </div>

    <div class="rounded-2xl border border-slate-800 bg-slate-900/90 p-5 space-y-3 shadow-xl">
      <h2 class="text-sm font-black uppercase tracking-wider text-slate-300 text-center">
        {lang === 'en' ? '5D Aspect Head-to-Head' : 'Сравнение 5D-профиля'}
      </h2>
      {#each DIMS as [k, lblEn, lblRu]}
        {@const va = asp(a, k)}
        {@const vb = asp(b, k)}
        <div class="grid grid-cols-12 items-center gap-2 text-xs font-mono">
          <div class="col-span-2 text-right font-bold {va != null && (vb == null || va > vb) ? 'text-emerald-400' : 'text-slate-400'}">{va != null ? va.toFixed(1) : '—'}</div>
          <div class="col-span-3 h-2.5 rounded-full bg-slate-800 overflow-hidden flex justify-end">
            {#if va != null}<div class="h-full bg-indigo-500 rounded-full" style={`width:${Math.min(100, va * 10)}%`}></div>{/if}
          </div>
          <div class="col-span-2 text-center font-sans text-[11px] text-slate-300 font-semibold">{lang === 'en' ? lblEn : lblRu}</div>
          <div class="col-span-3 h-2.5 rounded-full bg-slate-800 overflow-hidden">
            {#if vb != null}<div class="h-full bg-purple-500 rounded-full" style={`width:${Math.min(100, vb * 10)}%`}></div>{/if}
          </div>
          <div class="col-span-2 font-bold {vb != null && (va == null || vb > va) ? 'text-emerald-400' : 'text-slate-400'}">{vb != null ? vb.toFixed(1) : '—'}</div>
        </div>
      {/each}
    </div>
  {:else if quizA && quizB}
    <div class="space-y-4 text-center">
      <h2 class="text-lg sm:text-xl font-black text-white">
        {lang === 'en' ? 'Which anime ranks higher by Honest CQI?' : 'Какое аниме выше по рейтингу Honest CQI?'}
      </h2>
      <div class="grid grid-cols-1 md:grid-cols-2 gap-5">
        {#each [{ side: 'a', it: quizA }, { side: 'b', it: quizB }] as q (q.side)}
          <button
            type="button"
            onclick={() => answerQuiz(/** @type {'a'|'b'} */ (q.side))}
            class="rounded-2xl border bg-slate-900/90 hover:border-emerald-400 p-5 flex gap-4 items-center text-left transition cursor-pointer {quizAnswered ? (Number(q.it.cqi_rank ?? 0) >= Number((q.side === 'a' ? quizB : quizA).cqi_rank ?? 0) ? 'border-emerald-500 bg-emerald-950/25' : 'border-rose-600/60 bg-rose-950/20') : 'border-slate-700'}"
          >
            <img src={resolvePosterUrl(q.it.poster, basePrefix)} alt={q.it.en} width="84" height="120" referrerpolicy="no-referrer" onerror={(e) => handleImageError(e, q.it.en, q.it.primary_genre, q.it.studio)} class="w-[84px] h-[120px] rounded-xl object-cover border border-slate-700 shrink-0 bg-slate-950" />
            <div class="min-w-0 flex-1 space-y-1.5">
              <div class="text-base font-black text-white line-clamp-2">{q.it.en}</div>
              <div class="text-xs text-slate-400">{q.it.studio} • {q.it.year || '—'}</div>
              {#if quizAnswered}
                <div class="font-mono text-lg font-black text-emerald-400">
                  CQI {Number(q.it.cqi_rank ?? 0).toFixed(2)}
                  <span class="text-xs text-slate-400 ml-1">(MAL {Number(q.it.mal_score ?? 0).toFixed(2)})</span>
                </div>
              {:else}
                <div class="text-xs font-mono text-indigo-300">MAL {Number(q.it.mal_score ?? 0).toFixed(2)} • CQI ???</div>
              {/if}
            </div>
          </button>
        {/each}
      </div>
      {#if quizAnswered}
        <div class="flex flex-wrap items-center justify-center gap-3 pt-2">
          <span class="text-sm font-bold {quizCorrect ? 'text-emerald-400' : 'text-rose-400'}">
            {quizCorrect ? (lang === 'en' ? 'Correct!' : 'Верно!') : (lang === 'en' ? 'Missed!' : 'Мимо!')}
          </span>
          <button type="button" onclick={pickQuizPair} class="rounded-xl bg-indigo-600 hover:bg-indigo-500 px-4 py-2 text-xs font-bold text-white cursor-pointer">
            {lang === 'en' ? 'Next pair →' : 'Следующая пара →'}
          </button>
        </div>
      {/if}
    </div>
  {/if}
</div>
