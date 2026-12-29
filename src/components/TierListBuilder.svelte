<script>
  import { onMount, untrack } from 'svelte';
  import { handleImageError, resolvePosterUrl } from '../utils/imageFallback.js';
  import { loadLang } from '../utils/i18n.js';
  import { hydrateCatalogLite } from '../utils/catalogLite.js';

  let { items = [], totalCount = 0, initialLang = null } = $props();
  const basePrefix = (import.meta.env.BASE_URL || '/').replace(/\/+$/, '');
  let allItems = $state(untrack(() => items));
  let lang = $state(untrack(() => (initialLang === 'en' ? 'en' : 'ru')));
  let query = $state('');
  let activeTier = $state('S');
  let toast = $state('');

  const TIERS = [
    { id: 'S', label: 'S', bg: '#be123c', descRu: 'Шедевры', descEn: 'Masterpieces' },
    { id: 'A', label: 'A', bg: '#92400e', descRu: 'Отлично', descEn: 'Great' },
    { id: 'B', label: 'B', bg: '#047857', descRu: 'Хорошо', descEn: 'Good' },
    { id: 'C', label: 'C', bg: '#1d4ed8', descRu: 'Норм', descEn: 'Solid' },
    { id: 'D', label: 'D', bg: '#475569', descRu: 'Мимо', descEn: 'Skip' },
  ];

  /** @type {Record<string, string[]>} */
  let tiers = $state({ S: [], A: [], B: [], C: [], D: [] });
  const byId = $derived(new Map(allItems.map((x) => [String(x.mal_id || x.id), x])));
  const placedIds = $derived(new Set(Object.values(tiers).flat()));

  const pool = $derived.by(() => {
    const q = query.trim().toLowerCase();
    return allItems
      .filter((it) => {
        const id = String(it.mal_id || it.id);
        if (placedIds.has(id)) return false;
        if (!q) return true;
        return `${it.en || ''} ${it.ru || ''} ${it.studio || ''}`.toLowerCase().includes(q);
      })
      .slice(0, 48);
  });

  function saveState() {
    try {
      localStorage.setItem('animetop_tierlist_v1', JSON.stringify(tiers));
    } catch { /* ignore */ }
  }

  /** @param {string} id @param {string} tierId */
  function assign(id, tierId) {
    /** @type {Record<string, string[]>} */
    const next = { S: [], A: [], B: [], C: [], D: [] };
    for (const t of TIERS) next[t.id] = (tiers[t.id] || []).filter((x) => x !== id);
    if (next[tierId] && !next[tierId].includes(id)) next[tierId].push(id);
    tiers = next;
    saveState();
  }

  /** @param {string} id */
  function removeItem(id) {
    /** @type {Record<string, string[]>} */
    const next = { S: [], A: [], B: [], C: [], D: [] };
    for (const t of TIERS) next[t.id] = (tiers[t.id] || []).filter((x) => x !== id);
    tiers = next;
    saveState();
  }

  function autoFillWatchlist() {
    try {
      const wl = JSON.parse(localStorage.getItem('animetop_watchlist') || '{}');
      const entries = wl?.entries || {};
      /** @type {Record<string, string[]>} */
      const next = { S: [], A: [], B: [], C: [], D: [] };
      let added = 0;
      for (const [id, e] of Object.entries(entries)) {
        if (!byId.has(String(id))) continue;
        const sc = Number(e?.score || 0);
        if (sc >= 9) next.S.push(String(id));
        else if (sc === 8) next.A.push(String(id));
        else if (sc === 7) next.B.push(String(id));
        else if (sc === 6) next.C.push(String(id));
        else if (sc > 0) next.D.push(String(id));
        else continue;
        added++;
      }
      if (added === 0) {
        // Fallback: seed Top-16 by Honest CQI
        allItems.slice(0, 5).forEach((it) => next.S.push(String(it.mal_id || it.id)));
        allItems.slice(5, 11).forEach((it) => next.A.push(String(it.mal_id || it.id)));
        allItems.slice(11, 16).forEach((it) => next.B.push(String(it.mal_id || it.id)));
        toast = lang === 'en' ? 'Seeded from Honest CQI Top-16' : 'Заполнено из Топ-16 Honest CQI';
      } else {
        toast = lang === 'en' ? `Filled ${added} rated titles!` : `Добавлено оценок: ${added}!`;
      }
      tiers = next;
      saveState();
      setTimeout(() => { toast = ''; }, 2400);
    } catch { /* ignore */ }
  }

  function clearAll() {
    tiers = { S: [], A: [], B: [], C: [], D: [] };
    saveState();
  }

  async function loadPosterImg(url) {
    return new Promise((resolve) => {
      const img = new Image();
      img.crossOrigin = 'anonymous';
      img.onload = () => resolve(img);
      img.onerror = () => resolve(null);
      img.src = url;
    });
  }

  async function exportPng() {
    const W = 1200;
    const H = 630;
    const canvas = document.createElement('canvas');
    canvas.width = W;
    canvas.height = H;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    ctx.fillStyle = '#090d16';
    ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = '#10b981';
    ctx.fillRect(0, 0, W, 5);
    ctx.fillStyle = '#ffffff';
    ctx.font = 'bold 26px system-ui, sans-serif';
    ctx.fillText('AnimeTop • Honest CQI Tier List', 30, 44);
    ctx.fillStyle = '#94a3b8';
    ctx.font = '14px monospace';
    ctx.fillText('artemchik103.github.io/animetop/tierlist/', 840, 42);

    const rowH = 104;
    const startY = 66;
    for (let r = 0; r < TIERS.length; r++) {
      const t = TIERS[r];
      const y = startY + r * (rowH + 6);
      ctx.fillStyle = '#111827';
      ctx.fillRect(30, y, W - 60, rowH);
      ctx.fillStyle = t.bg;
      ctx.fillRect(30, y, 76, rowH);
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 34px system-ui, sans-serif';
      ctx.fillText(t.label, 56, y + 63);

      const ids = (tiers[t.id] || []).slice(0, 14);
      for (let c = 0; c < ids.length; c++) {
        const it = byId.get(ids[c]);
        if (!it) continue;
        const x = 118 + c * 74;
        const pUrl = resolvePosterUrl(it.poster, basePrefix);
        const im = await loadPosterImg(pUrl);
        if (im) {
          ctx.drawImage(im, x, y + 6, 64, 92);
        } else {
          ctx.fillStyle = '#1e293b';
          ctx.fillRect(x, y + 6, 64, 92);
        }
      }
    }

    const link = document.createElement('a');
    link.download = 'animetop_tierlist_1200x630.png';
    link.href = canvas.toDataURL('image/png');
    link.click();
    toast = lang === 'en' ? 'PNG 1200×630 downloaded!' : 'PNG 1200×630 скачан!';
    setTimeout(() => { toast = ''; }, 2400);
  }

  onMount(async () => {
    const qLang = new URLSearchParams(window.location.search).get('lang');
    lang = initialLang === 'en' || qLang === 'en' ? 'en' : 'ru';
    const onLang = (e) => { if (e?.detail === 'en' || e?.detail === 'ru') lang = e.detail; };
    window.addEventListener('animetop-lang-change', onLang);
    if (!totalCount || allItems.length < totalCount) {
      try {
        const res = await fetch(`${basePrefix}/data/catalog_lite.json`);
        if (res.ok) {
          const full = await res.json();
          if (Array.isArray(full) && full.length > allItems.length) {
            allItems = hydrateCatalogLite(full);
          }
        }
      } catch { /* ignore */ }
    }
    try {
      const saved = JSON.parse(localStorage.getItem('animetop_tierlist_v1') || 'null');
      if (saved && typeof saved === 'object') {
        tiers = {
          S: Array.isArray(saved.S) ? saved.S : [],
          A: Array.isArray(saved.A) ? saved.A : [],
          B: Array.isArray(saved.B) ? saved.B : [],
          C: Array.isArray(saved.C) ? saved.C : [],
          D: Array.isArray(saved.D) ? saved.D : [],
        };
      }
    } catch { /* ignore */ }
    return () => window.removeEventListener('animetop-lang-change', onLang);
  });
</script>

<div class="space-y-5">
  <div class="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-800 bg-slate-900/90 p-4">
    <div class="flex flex-wrap items-center gap-2 text-xs">
      <span class="text-slate-400 font-semibold">{lang === 'en' ? 'Target tier:' : 'Куда добавлять:'}</span>
      {#each TIERS as t (t.id)}
        <button
          type="button"
          onclick={() => (activeTier = t.id)}
          style={activeTier === t.id ? `background:${t.bg}` : ''}
          class="px-3 py-1 rounded-lg font-black cursor-pointer transition {activeTier === t.id ? 'text-white shadow' : 'bg-slate-950 border border-slate-700 text-slate-300'}"
        >{t.label}</button>
      {/each}
    </div>
    <div class="flex flex-wrap items-center gap-2 text-xs">
      <button type="button" onclick={autoFillWatchlist} class="rounded-xl border border-indigo-500/50 bg-indigo-950/60 hover:bg-indigo-900/60 px-3 py-1.5 font-semibold text-indigo-200 cursor-pointer">
        {lang === 'en' ? 'Auto-fill (Watchlist / Top-16)' : 'Автозаполнить (Оценки / Топ-16)'}
      </button>
      <button type="button" onclick={exportPng} class="rounded-xl bg-emerald-700 hover:bg-emerald-600 px-3.5 py-1.5 font-bold text-white cursor-pointer">
        {toast || (lang === 'en' ? 'Export PNG 1200×630' : 'Скачать PNG 1200×630')}
      </button>
      <button type="button" onclick={clearAll} class="rounded-xl border border-slate-700 bg-slate-950 hover:bg-slate-800 px-3 py-1.5 text-slate-300 cursor-pointer">
        {lang === 'en' ? 'Clear' : 'Очистить'}
      </button>
    </div>
  </div>

  <!-- Tier rows -->
  <div class="space-y-2">
    {#each TIERS as t (t.id)}
      <div class="flex items-stretch rounded-2xl border border-slate-800 bg-slate-900/90 overflow-hidden min-h-[104px]">
        <div style={`background:${t.bg}`} class="w-20 shrink-0 flex flex-col items-center justify-center text-white font-black">
          <span class="text-2xl">{t.label}</span>
          <span class="text-[10px] font-semibold">{lang === 'en' ? t.descEn : t.descRu}</span>
        </div>
        <div class="flex-1 flex flex-wrap gap-2 p-2.5 items-center">
          {#each tiers[t.id] || [] as id (id)}
            {@const it = byId.get(id)}
            {#if it}
              <button
                type="button"
                onclick={() => removeItem(id)}
                title={`${it.en} — ${lang === 'en' ? 'click to remove' : 'клик чтобы убрать'}`}
                class="group relative w-[58px] h-[84px] rounded-lg overflow-hidden border border-slate-700 hover:border-rose-500 cursor-pointer shrink-0 bg-slate-950 p-0"
              >
                <img src={resolvePosterUrl(it.poster, basePrefix)} alt={it.en} width="58" height="84" referrerpolicy="no-referrer" onerror={(e) => handleImageError(e, it.en, it.primary_genre, it.studio)} class="w-full h-full object-cover" />
                <span class="absolute inset-x-0 bottom-0 bg-black/75 text-[10px] font-mono text-white px-0.5 truncate">{Number(it.cqi_rank ?? 0).toFixed(1)}</span>
              </button>
            {/if}
          {:else}
            <span class="text-xs text-slate-400 px-2">{lang === 'en' ? 'Click any poster below to add' : 'Нажмите на постер ниже, чтобы добавить'}</span>
          {/each}
        </div>
      </div>
    {/each}
  </div>

  <!-- Pool -->
  <div class="rounded-2xl border border-slate-800 bg-slate-900/80 p-4 space-y-3">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div>
        <h2 class="text-sm font-black text-white">{lang === 'en' ? 'Archive Posters' : 'Постеры архива'} ({pool.length})</h2>
        <p class="text-[11px] text-slate-400 mt-0.5">
          {lang === 'en'
            ? `Click a poster to add it to tier ${activeTier}. Showing top 48 — search by title or studio across all ${allItems.length} titles.`
            : `Нажмите на постер, чтобы добавить его в тир ${activeTier}. Показаны первые 48 — поиск работает по всем ${allItems.length} тайтлам.`}
        </p>
      </div>
      <input type="text" bind:value={query} placeholder={lang === 'en' ? 'Filter title or studio...' : 'Фильтр по названию или студии...'} class="w-full sm:w-72 rounded-xl border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-100 placeholder-slate-500 focus:border-indigo-500 focus:outline-none" />
    </div>
    <div class="grid grid-cols-4 sm:grid-cols-6 md:grid-cols-8 lg:grid-cols-12 gap-2">
      {#each pool as it (it.mal_id || it.id)}
        {@const id = String(it.mal_id || it.id)}
        <button
          type="button"
          onclick={() => assign(id, activeTier)}
          title={`${it.en} (CQI ${Number(it.cqi_rank ?? 0).toFixed(2)})`}
          class="group relative aspect-[2/3] rounded-lg overflow-hidden border border-slate-700 hover:border-emerald-400 cursor-pointer bg-slate-950 p-0"
        >
          <img src={resolvePosterUrl(it.poster, basePrefix)} alt={it.en} width="76" height="114" loading="lazy" referrerpolicy="no-referrer" onerror={(e) => handleImageError(e, it.en, it.primary_genre, it.studio)} class="w-full h-full object-cover" />
          <span class="absolute inset-x-0 bottom-0 bg-slate-950/85 text-[10px] font-mono text-emerald-300 px-1 truncate">{Number(it.cqi_rank ?? 0).toFixed(2)}</span>
        </button>
      {/each}
    </div>
  </div>
</div>
