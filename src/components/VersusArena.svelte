<script>
  import { onMount, untrack } from 'svelte';
  import { handleImageError, resolvePosterUrl } from '../utils/imageFallback.js';
  import { downloadComparePng } from '../utils/exportCard.js';
  import { fetchAniListWatchlist, fetchShikimoriWatchlist } from '../utils/watchlist.js';
  import { loadLang } from '../utils/i18n.js';

  let { items = [], totalCount = 0, initialLang = null } = $props();
  const basePrefix = (import.meta.env.BASE_URL || '/').replace(/\/+$/, '');
  let allItems = $state(untrack(() => items));
  let lang = $state(untrack(() => (initialLang === 'en' ? 'en' : 'ru')));
  let mode = $state('arena'); // 'arena' | 'studio' | 'shared' | 'quiz'
  let idA = $state(untrack(() => String(items[0]?.mal_id || items[0]?.id || '820')));
  let idB = $state(untrack(() => String(items[1]?.mal_id || items[1]?.id || '52991')));
  let studioA = $state('Kyoto Animation');
  let studioB = $state('Madhouse');
  let toast = $state('');

  const DUEL_PRESETS = [
    { a: '820', b: '5114', label: 'LoGH vs FMA:B' },
    { a: '9253', b: '4181', label: 'Steins;Gate vs Clannad: AS' },
    { a: '52991', b: '11061', label: 'Frieren vs HxH 2011' },
  ];

  // Shared Picks (Two Lists Side-by-Side) state
  let user1Name = $state('');
  let user1Src = $state('anilist'); // 'anilist' | 'shikimori'
  let user2Name = $state('');
  let user2Src = $state('anilist');
  let sharedLoading = $state(false);
  let sharedError = $state('');
  let sharedResult = $state(/** @type {any} */ (null));

  /** @param {string} pa @param {string} pb */
  function applyPreset(pa, pb) {
    idA = pa;
    idB = pb;
    syncUrl();
  }

  async function exportArenaDuelPng() {
    if (!a || !b) return;
    await downloadComparePng(a, b);
    toast = lang === 'en' ? '1v1 PNG 1200×630 saved!' : 'PNG дуэли 1200×630 скачан!';
    setTimeout(() => { toast = ''; }, 2400);
  }

  /** @param {Record<string, any>} entries */
  function buildFiveDimProfile(entries) {
    const keys = ['plot', 'animation', 'sound', 'characters', 'pacing'];
    const sums = [0, 0, 0, 0, 0];
    const cnts = [0, 0, 0, 0, 0];
    for (const it of allItems) {
      const e = entries[String(it.mal_id || it.id)];
      if (!e || e.status === 'Plan to Watch' || Number(e.score || 0) < 8) continue;
      keys.forEach((k, idx) => {
        const v = asp(it, k);
        if (v != null) { sums[idx] += v; cnts[idx] += 1; }
      });
    }
    return keys.map((_, idx) => (cnts[idx] > 0 ? sums[idx] / cnts[idx] : null));
  }

  /** @param {number[]|Array<number|null>} prof @param {any} it */
  function cosine5D(prof, it) {
    const keys = ['plot', 'animation', 'sound', 'characters', 'pacing'];
    let dot = 0, na = 0, nb = 0, used = 0;
    keys.forEach((k, idx) => {
      const p = prof[idx];
      const v = asp(it, k);
      if (p != null && v != null) {
        const pc = p - 7.0;
        const vc = v - 7.0;
        dot += pc * vc;
        na += pc * pc;
        nb += vc * vc;
        used += 1;
      }
    });
    if (used < 2 || na === 0 || nb === 0) return 0.5;
    return Math.max(0, Math.min(1, (dot / (Math.sqrt(na) * Math.sqrt(nb)) + 1) / 2));
  }

  async function computeSharedPicks() {
    sharedError = '';
    sharedResult = null;
    const n1 = user1Name.trim();
    const n2 = user2Name.trim();
    if (!n1 || !n2) {
      sharedError = lang === 'en' ? 'Enter both nicknames.' : 'Введите оба никнейма.';
      return;
    }
    sharedLoading = true;
    try {
      const [w1, w2] = await Promise.all([
        user1Src === 'shikimori' ? fetchShikimoriWatchlist(n1) : fetchAniListWatchlist(n1),
        user2Src === 'shikimori' ? fetchShikimoriWatchlist(n2) : fetchAniListWatchlist(n2),
      ]);
      const e1 = w1.entries || {};
      const e2 = w2.entries || {};
      const prof1 = buildFiveDimProfile(e1);
      const prof2 = buildFiveDimProfile(e2);
      const overlap = [];
      for (const it of allItems) {
        const mid = String(it.mal_id || it.id);
        const r1 = e1[mid];
        const r2 = e2[mid];
        if (r1 && r2 && Number(r1.score) >= 1 && Number(r2.score) >= 1) {
          overlap.push({ it, s1: Number(r1.score), s2: Number(r2.score), diff: Math.abs(Number(r1.score) - Number(r2.score)) });
        }
      }
      const compatPct = overlap.length > 0
        ? Math.round(Math.max(0, 100 - (overlap.reduce((s, x) => s + x.diff, 0) / overlap.length) * 18))
        : null;
      const sharedFavs = [...overlap].filter((x) => x.s1 >= 8 && x.s2 >= 8).sort((x, y) => (y.s1 + y.s2) - (x.s1 + x.s2)).slice(0, 5);
      const disputes = [...overlap].sort((x, y) => y.diff - x.diff).filter((x) => x.diff >= 2).slice(0, 5);
      const picks = allItems
        .filter((it) => {
          const mid = String(it.mal_id || it.id);
          const s1 = e1[mid]?.status;
          const s2 = e2[mid]?.status;
          return (!s1 || s1 === 'Plan to Watch') && (!s2 || s2 === 'Plan to Watch');
        })
        .map((it) => {
          const c1 = cosine5D(prof1, it);
          const c2 = cosine5D(prof2, it);
          const cqi = Number(it.cqi_rank ?? it.cqi ?? 7.5);
          const joint = 0.35 * c1 + 0.35 * c2 + 0.30 * Math.max(0, Math.min(1, (cqi - 6.8) / 2.6));
          return { it, c1, c2, joint, matchPct: Math.round(Math.min(99, 52 + joint * 46)) };
        })
        .sort((x, y) => y.joint - x.joint)
        .slice(0, 10);
      sharedResult = {
        n1, n2, count1: w1.count, count2: w2.count,
        overlapCount: overlap.length, compatPct, sharedFavs, disputes, picks,
      };
    } catch (err) {
      sharedError = err?.message || (lang === 'en' ? 'Failed to load one of the lists.' : 'Не удалось загрузить один из списков.');
    } finally {
      sharedLoading = false;
    }
  }

  const studioProfiles = $derived.by(() => {
    /** @type {Map<string, any[]>} */
    const groups = new Map();
    for (const it of allItems) {
      const st = String(it.studio || '').trim();
      if (!st || st === 'Unknown') continue;
      if (!groups.has(st)) groups.set(st, []);
      groups.get(st).push(it);
    }
    const list = [];
    for (const [name, arr] of groups.entries()) {
      if (arr.length < 3) continue;
      const cqis = arr.map((x) => Number(x.cqi_rank ?? x.cqi ?? 0)).filter((v) => v > 0);
      if (!cqis.length) continue;
      const avgCqi = cqis.reduce((s, v) => s + v, 0) / cqis.length;
      const avgMal = arr.reduce((s, x) => s + Number(x.mal_score ?? 0), 0) / arr.length;
      const masters = arr.filter((x) => Number(x.cqi_rank ?? 0) >= 8.5).length;
      /** @type {Record<string, number|null>} */
      const aspects = {};
      for (const [k] of DIMS) {
        const vs = arr.map((x) => asp(x, k)).filter((v) => v != null);
        aspects[k] = vs.length ? vs.reduce((s, v) => s + v, 0) / vs.length : null;
      }
      const best = [...arr].sort((x, y) => Number(y.cqi_rank ?? 0) - Number(x.cqi_rank ?? 0)).slice(0, 3);
      list.push({
        name,
        count: arr.length,
        avgCqi,
        avgMal,
        avgDelta: avgCqi - avgMal,
        masterPct: Math.round((masters / arr.length) * 100),
        aspects,
        best,
      });
    }
    return list.sort((x, y) => y.avgCqi - x.avgCqi);
  });
  const stAObj = $derived(studioProfiles.find((s) => s.name === studioA) || studioProfiles[0]);
  const stBObj = $derived(studioProfiles.find((s) => s.name === studioB) || studioProfiles[1] || studioProfiles[0]);

  // Higher / Lower quiz state
  let quizA = $state(/** @type {any} */ (null));
  let quizB = $state(/** @type {any} */ (null));
  let quizAnswered = $state(false);
  let quizCorrect = $state(false);
  let streak = $state(0);
  let bestStreak = $state(0);

  const byId = $derived(new Map(allItems.map((x) => [String(x.mal_id || x.id), x])));
  const a = $derived(byId.get(idA) || allItems[0]);
  const b = $derived(byId.get(idB) || allItems[1] || allItems[0]);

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
    if (allItems.length < 4) return;
    const pool = allItems.slice(0, Math.min(allItems.length, 320));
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
    if (allItems.length < 2) return;
    const pool = allItems.slice(0, Math.min(allItems.length, 250));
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

  function exportStudioDuelPng() {
    if (!stAObj || !stBObj) return;
    const W = 1200;
    const H = 630;
    const canvas = document.createElement('canvas');
    canvas.width = W;
    canvas.height = H;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    ctx.fillStyle = '#090d16';
    ctx.fillRect(0, 0, W, H);
    const grad = ctx.createLinearGradient(0, 0, W, 0);
    grad.addColorStop(0, '#f59e0b');
    grad.addColorStop(0.5, '#6366f1');
    grad.addColorStop(1, '#06b6d4');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, W, 7);

    ctx.fillStyle = '#94a3b8';
    ctx.font = 'bold 16px monospace';
    ctx.fillText('ANIMETOP • HONEST CQI • STUDIO VS STUDIO', 48, 50);

    ctx.fillStyle = '#f59e0b';
    ctx.font = 'bold 42px system-ui, sans-serif';
    ctx.fillText(stAObj.name.slice(0, 22), 48, 114);
    ctx.fillStyle = '#cbd5e1';
    ctx.font = 'bold 26px monospace';
    ctx.fillText(`avg ${stAObj.avgCqi.toFixed(2)}  •  Δ ${stAObj.avgDelta >= 0 ? '+' : ''}${stAObj.avgDelta.toFixed(2)}  •  ${stAObj.count} titles`, 48, 152);

    ctx.fillStyle = '#64748b';
    ctx.font = 'bold 34px system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('VS', W / 2, 114);

    ctx.textAlign = 'right';
    ctx.fillStyle = '#22d3ee';
    ctx.font = 'bold 42px system-ui, sans-serif';
    ctx.fillText(stBObj.name.slice(0, 22), W - 48, 114);
    ctx.fillStyle = '#cbd5e1';
    ctx.font = 'bold 26px monospace';
    ctx.fillText(`avg ${stBObj.avgCqi.toFixed(2)}  •  Δ ${stBObj.avgDelta >= 0 ? '+' : ''}${stBObj.avgDelta.toFixed(2)}  •  ${stBObj.count} titles`, W - 48, 152);

    ctx.textAlign = 'left';
    const startY = 228;
    const rowH = 58;
    DIMS.forEach(([k, lblEn, lblRu], idx) => {
      const y = startY + idx * rowH;
      const va = stAObj.aspects[k];
      const vb = stBObj.aspects[k];
      ctx.fillStyle = '#1e293b';
      ctx.fillRect(140, y - 14, 340, 18);
      ctx.fillRect(720, y - 14, 340, 18);
      if (va != null) {
        ctx.fillStyle = '#f59e0b';
        const w = Math.min(340, Math.max(8, (va / 10) * 340));
        ctx.fillRect(480 - w, y - 14, w, 18);
      }
      if (vb != null) {
        ctx.fillStyle = '#06b6d4';
        const w = Math.min(340, Math.max(8, (vb / 10) * 340));
        ctx.fillRect(720, y - 14, w, 18);
      }
      ctx.font = 'bold 20px monospace';
      ctx.fillStyle = va != null && (vb == null || va >= vb) ? '#fde68a' : '#94a3b8';
      ctx.textAlign = 'right';
      ctx.fillText(va != null ? va.toFixed(2) : '—', 124, y + 2);
      ctx.textAlign = 'center';
      ctx.fillStyle = '#e2e8f0';
      ctx.font = 'bold 18px system-ui, sans-serif';
      ctx.fillText(lang === 'en' ? lblEn : lblRu, W / 2, y + 2);
      ctx.textAlign = 'left';
      ctx.font = 'bold 20px monospace';
      ctx.fillStyle = vb != null && (va == null || vb >= va) ? '#a5f3fc' : '#94a3b8';
      ctx.fillText(vb != null ? vb.toFixed(2) : '—', 1076, y + 2);
    });

    ctx.fillStyle = '#0f172a';
    ctx.fillRect(48, 526, W - 96, 62);
    ctx.strokeStyle = '#334155';
    ctx.strokeRect(48, 526, W - 96, 62);
    ctx.fillStyle = '#cbd5e1';
    ctx.font = '15px monospace';
    ctx.textAlign = 'left';
    ctx.fillText(`Top: ${(stAObj.best[0]?.en || '').slice(0, 34)} (${Number(stAObj.best[0]?.cqi_rank ?? 0).toFixed(2)})`, 68, 563);
    ctx.textAlign = 'right';
    ctx.fillText(`Top: ${(stBObj.best[0]?.en || '').slice(0, 34)} (${Number(stBObj.best[0]?.cqi_rank ?? 0).toFixed(2)})`, W - 68, 563);

    ctx.textAlign = 'center';
    ctx.fillStyle = '#64748b';
    ctx.font = '14px monospace';
    ctx.fillText('artemchik103.github.io/animetop/versus/', W / 2, 614);

    const link = document.createElement('a');
    link.download = `animetop_studio_${stAObj.name.toLowerCase().replace(/[^a-z0-9]+/g, '_')}_vs_${stBObj.name.toLowerCase().replace(/[^a-z0-9]+/g, '_')}.png`;
    link.href = canvas.toDataURL('image/png');
    link.click();
    toast = lang === 'en' ? 'Studio PNG 1200×630 downloaded!' : 'PNG дуэли студий скачан!';
    setTimeout(() => { toast = ''; }, 2400);
  }

  onMount(async () => {
    lang = initialLang === 'en' ? 'en' : loadLang();
    const onLang = (e) => { if (e?.detail === 'en' || e?.detail === 'ru') lang = e.detail; };
    window.addEventListener('animetop-lang-change', onLang);
    if (!totalCount || allItems.length < totalCount) {
      try {
        const res = await fetch(`${basePrefix}/data/catalog_lite.json`);
        if (res.ok) {
          const full = await res.json();
          if (Array.isArray(full) && full.length > allItems.length) {
            allItems = full;
          }
        }
      } catch { /* ignore */ }
    }
    try {
      bestStreak = Number(localStorage.getItem('animetop_hl_best') || 0);
      const q = new URLSearchParams(window.location.search);
      const qa = q.get('a');
      const qb = q.get('b');
      if (qa && byId.has(qa)) idA = qa;
      if (qb && byId.has(qb)) idB = qb;
      if (q.get('mode') === 'quiz') mode = 'quiz';
      if (q.get('mode') === 'studio') mode = 'studio';
      if (q.get('mode') === 'shared') mode = 'shared';
    } catch { /* ignore */ }
    pickQuizPair();
    return () => window.removeEventListener('animetop-lang-change', onLang);
  });
</script>

<div class="space-y-6">
  <div class="flex flex-wrap items-center justify-between gap-3">
    <div class="inline-flex flex-wrap rounded-xl border border-slate-700 bg-slate-950 p-1 text-xs">
      <button type="button" onclick={() => (mode = 'arena')} class="px-3.5 py-1.5 rounded-lg font-bold cursor-pointer {mode === 'arena' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'}">
        {lang === 'en' ? '1v1 Battle Arena' : 'Битва 1v1'}
      </button>
      <button type="button" onclick={() => (mode = 'studio')} class="px-3.5 py-1.5 rounded-lg font-bold cursor-pointer {mode === 'studio' ? 'bg-amber-700 text-white' : 'text-slate-400 hover:text-white'}">
        {lang === 'en' ? 'Studio vs Studio' : 'Студия vs Студия'}
      </button>
      <button type="button" onclick={() => (mode = 'shared')} class="px-3.5 py-1.5 rounded-lg font-bold cursor-pointer {mode === 'shared' ? 'bg-cyan-700 text-white' : 'text-slate-400 hover:text-white'}">
        {lang === 'en' ? 'Two Lists (Shared)' : 'Два списка рядом'}
      </button>
      <button type="button" onclick={() => (mode = 'quiz')} class="px-3.5 py-1.5 rounded-lg font-bold cursor-pointer {mode === 'quiz' ? 'bg-emerald-700 text-white' : 'text-slate-400 hover:text-white'}">
        {lang === 'en' ? 'Higher / Lower Quiz' : 'Угадай выше/ниже'}
      </button>
    </div>

    {#if mode === 'arena'}
      <div class="flex flex-wrap items-center gap-2 text-xs">
        <button type="button" onclick={exportArenaDuelPng} class="rounded-xl border border-emerald-500/50 bg-emerald-950/60 hover:bg-emerald-900/60 px-3 py-1.5 font-semibold text-emerald-200 cursor-pointer">
          {lang === 'en' ? 'Export PNG (1200×630)' : 'PNG 1200×630'}
        </button>
        <button type="button" onclick={randomArenaDuel} class="rounded-xl border border-amber-500/50 bg-amber-950/50 hover:bg-amber-900/50 px-3 py-1.5 font-semibold text-amber-200 cursor-pointer">
          {lang === 'en' ? 'Random duel' : 'Случайная пара'}
        </button>
        <button type="button" onclick={copyDuelLink} class="rounded-xl border border-indigo-500/50 bg-indigo-950/50 hover:bg-indigo-900/50 px-3 py-1.5 font-semibold text-indigo-200 cursor-pointer">
          {toast || (lang === 'en' ? 'Share duel' : 'Поделиться дуэлью')}
        </button>
      </div>
    {:else if mode === 'studio'}
      <div class="flex items-center gap-2 text-xs">
        <button type="button" onclick={exportStudioDuelPng} class="rounded-xl border border-cyan-500/50 bg-cyan-950/60 hover:bg-cyan-900/60 px-3 py-1.5 font-semibold text-cyan-200 cursor-pointer">
          {toast || (lang === 'en' ? 'Export PNG (1200×630)' : 'Скачать PNG (1200×630)')}
        </button>
      </div>
    {:else if mode === 'shared'}
      <div class="text-xs font-mono text-slate-400">
        {lang === 'en' ? '100% browser-local • AniList / Shikimori' : '100% локально • AniList / Shikimori'}
      </div>
    {:else}
      <div class="text-xs font-mono text-slate-300">
        {lang === 'en' ? 'Streak' : 'Серия'}: <strong class="text-emerald-400">{streak}</strong> •
        {lang === 'en' ? 'Best' : 'Рекорд'}: <strong class="text-amber-300">{bestStreak}</strong>
      </div>
    {/if}
  </div>

  {#if mode === 'arena' && a && b}
    <div class="flex flex-wrap items-center gap-2 text-[11px]">
      <span class="text-slate-400 font-semibold">{lang === 'en' ? 'Quick debates:' : 'Готовые споры:'}</span>
      {#each DUEL_PRESETS as dp (dp.label)}
        <button type="button" onclick={() => applyPreset(dp.a, dp.b)} class="rounded-lg border border-slate-700 bg-slate-900 hover:border-indigo-400 px-2.5 py-1 font-semibold text-slate-200 cursor-pointer transition">
          {dp.label}
        </button>
      {/each}
    </div>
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
            {#each allItems as it (it.mal_id || it.id)}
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
              {#if lang === 'en' ? (s.item.why_loved_en || s.item.why_loved) : s.item.why_loved}
                <p class="text-[11px] text-slate-300 line-clamp-3">{lang === 'en' ? (s.item.why_loved_en || s.item.why_loved) : s.item.why_loved}</p>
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
  {:else if mode === 'studio' && stAObj && stBObj}
    <div class="grid grid-cols-1 md:grid-cols-2 gap-5">
      {#each [
        { slot: 'a', st: stAObj, color: 'border-amber-500/40', val: studioA },
        { slot: 'b', st: stBObj, color: 'border-cyan-500/40', val: studioB },
      ] as s (s.slot)}
        <div class="rounded-2xl border {s.color} bg-slate-900/90 p-5 space-y-4 shadow-xl">
          <select
            aria-label={`Select studio ${s.slot.toUpperCase()}`}
            value={s.st.name}
            onchange={(e) => {
              if (s.slot === 'a') studioA = e.currentTarget.value;
              else studioB = e.currentTarget.value;
            }}
            class="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-100"
          >
            {#each studioProfiles as sp (sp.name)}
              <option value={sp.name}>{sp.name} ({sp.count} titles • avg {sp.avgCqi.toFixed(2)})</option>
            {/each}
          </select>
          <div class="grid grid-cols-3 gap-2 font-mono text-center">
            <div class="rounded-xl bg-slate-950 border border-slate-800 p-2.5">
              <div class="text-[9px] text-slate-400 font-sans uppercase">Avg CQI</div>
              <div class="text-lg font-black text-emerald-400">{s.st.avgCqi.toFixed(2)}</div>
            </div>
            <div class="rounded-xl bg-slate-950 border border-slate-800 p-2.5">
              <div class="text-[9px] text-slate-400 font-sans uppercase">Δ vs MAL</div>
              <div class="text-lg font-black {s.st.avgDelta >= 0 ? 'text-emerald-300' : 'text-rose-400'}">{s.st.avgDelta >= 0 ? '+' : ''}{s.st.avgDelta.toFixed(2)}</div>
            </div>
            <div class="rounded-xl bg-slate-950 border border-slate-800 p-2.5">
              <div class="text-[9px] text-slate-400 font-sans uppercase">≥ 8.5</div>
              <div class="text-lg font-black text-amber-300">{s.st.masterPct}%</div>
            </div>
          </div>
          <div class="space-y-1.5 text-xs">
            <div class="text-[10px] font-bold uppercase text-slate-400">{lang === 'en' ? 'Top Archived Titles' : 'Лучшие тайтлы в архиве'}</div>
            {#each s.st.best as bt (bt.mal_id || bt.id)}
              <a href={`${basePrefix}/anime/${bt.mal_id || bt.id}/`} class="flex justify-between rounded-lg bg-slate-950/70 hover:bg-slate-800 px-2.5 py-1.5">
                <span class="truncate text-slate-200">{bt.en}</span>
                <span class="font-mono text-emerald-400 ml-2 shrink-0">{Number(bt.cqi_rank ?? 0).toFixed(2)}</span>
              </a>
            {/each}
          </div>
        </div>
      {/each}
    </div>
    <div class="rounded-2xl border border-slate-800 bg-slate-900/90 p-5 space-y-3 shadow-xl">
      <h2 class="text-sm font-black uppercase tracking-wider text-slate-300 text-center">
        {lang === 'en' ? '5D Studio Fingerprint' : '5D-почерк студий'}
      </h2>
      {#each DIMS as [k, lblEn, lblRu]}
        {@const va = stAObj.aspects[k]}
        {@const vb = stBObj.aspects[k]}
        <div class="grid grid-cols-12 items-center gap-2 text-xs font-mono">
          <div class="col-span-2 text-right font-bold {va != null && (vb == null || va > vb) ? 'text-amber-300' : 'text-slate-400'}">{va != null ? va.toFixed(2) : '—'}</div>
          <div class="col-span-3 h-2.5 rounded-full bg-slate-800 overflow-hidden flex justify-end">
            {#if va != null}<div class="h-full bg-amber-500 rounded-full" style={`width:${Math.min(100, va * 10)}%`}></div>{/if}
          </div>
          <div class="col-span-2 text-center font-sans text-[11px] text-slate-300 font-semibold">{lang === 'en' ? lblEn : lblRu}</div>
          <div class="col-span-3 h-2.5 rounded-full bg-slate-800 overflow-hidden">
            {#if vb != null}<div class="h-full bg-cyan-500 rounded-full" style={`width:${Math.min(100, vb * 10)}%`}></div>{/if}
          </div>
          <div class="col-span-2 font-bold {vb != null && (va == null || vb > va) ? 'text-cyan-300' : 'text-slate-400'}">{vb != null ? vb.toFixed(2) : '—'}</div>
        </div>
      {/each}
    </div>
  {:else if mode === 'shared'}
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
      <button type="button" disabled={sharedLoading} onclick={computeSharedPicks} class="rounded-xl bg-emerald-700 hover:bg-emerald-600 disabled:opacity-50 px-4 py-2 text-xs font-bold text-white cursor-pointer">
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
                <a href={`${basePrefix}/anime/${p.it.mal_id || p.it.id}/`} class="flex items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-950/80 hover:border-emerald-500/50 px-3 py-2 text-xs transition">
                  <span class="truncate text-slate-200"><strong class="font-mono text-slate-400 mr-1.5">#{i + 1}</strong>{p.it.en}</span>
                  <span class="font-mono shrink-0 flex gap-1.5"><span class="text-cyan-300 font-bold">{p.matchPct}%</span><span class="text-emerald-400 font-bold">{Number(p.it.cqi_rank ?? 0).toFixed(2)}</span></span>
                </a>
              {/each}
            </div>
          </div>
        </div>
      {/if}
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
