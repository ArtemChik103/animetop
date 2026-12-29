<script>
  import { handleImageError } from '../utils/imageFallback.js';

  let {
    animeList = [],
    globalCatalog = [],
    lang = 'ru',
    onSelectAnime = null,
    onToggleCompare = null,
    compareIds = [],
  } = $props();

  let scope = $state('collection'); // 'collection' | 'global'
  let platformFocus = $state('all'); // 'all' | 'bangumi' | 'anidb' | 'filmarks'
  let minVotes = $state(0); // 0 | 200 | 1000 | 5000

  let pool = $derived(
    scope === 'global' && globalCatalog?.length > 0 ? globalCatalog : animeList
  );

  /** @param {any} it @param {string} pf */
  function votesFor(it, pf) {
    const pv = it?.cultural?.platform_votes || it?.platform_votes || {};
    if (pf === 'all') {
      const vals = [pv.bangumi, pv.anidb, pv.filmarks].filter((v) => Number(v) > 0).map(Number);
      return vals.length ? Math.max(...vals) : 0;
    }
    return Number(pv[pf] || 0);
  }

  /** @param {number} v */
  function fmtVotes(v) {
    if (!v || v <= 0) return '';
    return v >= 1000 ? `${(v / 1000).toFixed(v >= 10000 ? 0 : 1)}K` : String(v);
  }

  let clashes = $derived.by(() => {
    /** @type {Array<{ item: any, diff: number, zWest: number, zEast: number, note: string, votes: number, eastCount: number }>} */
    const rows = [];
    for (const it of pool) {
      const c = it.cultural || {};
      const cl = it.cultural_lite || {};
      const zW = c.z_west ?? it.west_z;
      const zE = c.z_east ?? it.east_z;
      const bgm = c.bangumi ?? cl.b;
      const adb = c.anidb ?? cl.a;
      const fm = c.filmarks ?? cl.f;
      const zs = c.z_scores || cl.zs || {};
      if (zW == null || zE == null) continue;
      if (platformFocus === 'bangumi' && bgm == null) continue;
      if (platformFocus === 'anidb' && adb == null) continue;
      if (platformFocus === 'filmarks' && fm == null) continue;

      const vCount = votesFor(it, platformFocus);
      if (minVotes > 0 && vCount > 0 && vCount < minVotes) continue;
      if (minVotes > 0 && vCount === 0) continue;

      let diff = Number(zE) - Number(zW);
      let note = 'Z_Conn − Z_West';
      if (platformFocus !== 'all' && zs[platformFocus] != null && zs.mal != null) {
        diff = Number(zs[platformFocus]) - Number(zs.mal);
        const lbl = platformFocus === 'bangumi' ? 'Bangumi' : platformFocus === 'anidb' ? 'AniDB' : 'Filmarks';
        note = `Z_${lbl} − Z_MAL`;
      }
      const eastCount = [bgm, adb, fm].filter((x) => x != null).length;
      rows.push({ item: it, diff, zWest: Number(zW), zEast: Number(zE), note, votes: vCount, eastCount });
    }
    return rows;
  });

  let eastLoved = $derived([...clashes].filter((r) => r.diff > 0.12).sort((a, b) => b.diff - a.diff).slice(0, 18));
  let westLoved = $derived([...clashes].filter((r) => r.diff < -0.12).sort((a, b) => a.diff - b.diff).slice(0, 18));
</script>

<div class="space-y-5">
  <div class="rounded-2xl border border-amber-800/50 bg-gradient-to-r from-amber-950/35 via-slate-900/90 to-indigo-950/35 p-5 shadow-xl">
    <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
      <div>
        <div class="inline-flex items-center gap-1.5 rounded-full bg-amber-500/15 border border-amber-500/30 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-amber-300 mb-2">
          {lang === 'en' ? 'East vs West • Platform Disagreements' : 'Восток vs Запад • Главные споры платформ'}
        </div>
        <h2 class="text-xl font-black text-white tracking-tight">
          {lang === 'en' ? 'Where connoisseurs and mass audiences disagree most' : 'Где знатоки и массовая аудитория расходятся сильнее всего'}
        </h2>
        <p class="text-xs text-slate-300 mt-1 max-w-2xl">
          {#if lang === 'en'}
            Compares probit-normalized <strong class="text-amber-300">Bangumi / AniDB / Filmarks</strong> against <strong class="text-indigo-300">MAL / AniList</strong>. Strictly observed ratings with vote-count confidence gating.
          {:else}
            Сравниваем пробит-нормированные оценки <strong class="text-amber-300">Bangumi / AniDB / Filmarks</strong> против <strong class="text-indigo-300">MAL / AniList</strong>. Только реальные наблюдаемые оценки с фильтром достоверности по числу голосов.
          {/if}
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-2 shrink-0">
        <div class="inline-flex rounded-lg border border-slate-700 bg-slate-950 p-0.5 text-[11px]">
          <button
            type="button"
            onclick={() => (scope = 'collection')}
            class="px-2.5 py-1 rounded-md font-semibold cursor-pointer {scope === 'collection' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-slate-200'}"
          >
            {lang === 'en' ? 'Collection' : 'Коллекция'}
          </button>
          <button
            type="button"
            onclick={() => (scope = 'global')}
            class="px-2.5 py-1 rounded-md font-semibold cursor-pointer {scope === 'global' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-slate-200'}"
          >
            {lang === 'en' ? `All (${globalCatalog?.length || pool.length})` : `Весь каталог (${globalCatalog?.length || pool.length})`}
          </button>
        </div>

        <select
          aria-label={lang === 'en' ? 'Compared platform' : 'Сравниваемая платформа'}
          bind:value={platformFocus}
          class="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200 focus:border-amber-400 focus:outline-none"
        >
          <option value="all">{lang === 'en' ? 'All East (Conn vs West)' : 'Все знатоки (Conn vs West)'}</option>
          <option value="bangumi">Bangumi (CN) vs MAL</option>
          <option value="anidb">AniDB vs MAL</option>
          <option value="filmarks">Filmarks (JP) vs MAL</option>
        </select>

        <select
          aria-label={lang === 'en' ? 'Minimum votes' : 'Мин. голосов на площадке'}
          bind:value={minVotes}
          class="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200 focus:border-cyan-400 focus:outline-none"
        >
          <option value={0}>{lang === 'en' ? 'Any votes' : 'Любое число голосов'}</option>
          <option value={200}>≥ 200 {lang === 'en' ? 'votes' : 'голосов'}</option>
          <option value={1000}>≥ 1K {lang === 'en' ? 'votes' : 'голосов'}</option>
          <option value={5000}>≥ 5K {lang === 'en' ? 'votes' : 'голосов'}</option>
        </select>
      </div>
    </div>

    <div class="mt-3 text-[11px] font-mono text-slate-400">
      {lang === 'en' ? 'Pairs analyzed' : 'Проанализировано пар с обеими группами'}: <strong class="text-white">{clashes.length}</strong> •
      {lang === 'en' ? 'East higher' : 'Знатоки выше'}: <strong class="text-amber-300">{eastLoved.length}</strong> •
      {lang === 'en' ? 'West higher' : 'Запад выше'}: <strong class="text-indigo-300">{westLoved.length}</strong>
    </div>
  </div>

  {#if clashes.length === 0}
    <div class="rounded-2xl border border-slate-800 bg-slate-900/70 p-10 text-center text-sm text-slate-400">
      {lang === 'en' ? 'Not enough observed pairs in this slice. Switch to All Catalog or lower minimum votes.' : 'В выбранном срезе недостаточно пар с обеими группами платформ. Переключитесь на «Весь каталог» или снизьте фильтр голосов.'}
    </div>
  {:else}
    <div class="grid grid-cols-1 xl:grid-cols-2 gap-5">
      <section class="space-y-3">
        <h3 class="text-sm font-extrabold uppercase tracking-wider text-amber-300 flex items-center gap-2">
          <span class="h-2.5 w-2.5 rounded-full bg-amber-400"></span>
          {lang === 'en' ? `Higher by Connoisseurs (${eastLoved.length})` : `Выше у знатоков (${eastLoved.length})`}
        </h3>
        <div class="space-y-2.5">
          {#each eastLoved as row (row.item.id)}
            {@const it = row.item}
            {@const c = it.cultural || {}}
            {@const pv = c.platform_votes || {}}
            <div class="flex gap-3 rounded-2xl border border-amber-800/40 bg-slate-900/80 hover:border-amber-500/60 p-3 transition">
              <button
                type="button"
                onclick={() => onSelectAnime && onSelectAnime(it)}
                class="shrink-0 bg-transparent border-0 p-0 cursor-pointer rounded-lg overflow-hidden"
                aria-label={`${lang === 'en' ? 'Open' : 'Открыть'} ${it.en}`}
              >
                <img src={it.poster || it.image} alt={it.en} width="56" height="80" loading="lazy" referrerpolicy="no-referrer" onerror={(e) => handleImageError(e, it.en, it.primary_genre, it.studio)} class="w-14 h-20 object-cover rounded-lg border border-slate-700 bg-slate-950" />
              </button>
              <div class="flex-1 min-w-0">
                <div class="flex items-start justify-between gap-2">
                  <button type="button" onclick={() => onSelectAnime && onSelectAnime(it)} class="text-left font-bold text-sm text-white hover:text-amber-300 truncate bg-transparent border-0 p-0 cursor-pointer">
                    {it.en}
                  </button>
                  <div class="shrink-0 flex items-center gap-1">
                    {#if row.eastCount === 1}
                      <span class="rounded bg-slate-800 border border-slate-700 px-1 py-0.5 text-[10px] font-mono text-slate-400" title={lang === 'en' ? 'Single eastern platform observed' : 'Наблюдается 1 восточная площадка'}>1/3</span>
                    {/if}
                    <span class="rounded bg-amber-500/20 border border-amber-500/40 px-2 py-0.5 text-[11px] font-mono font-bold text-amber-300">+{row.diff.toFixed(2)}σ</span>
                  </div>
                </div>
                {#if lang !== 'en' && it.ru && it.ru !== it.en}
                  <div class="text-[11px] text-slate-400 truncate">{it.ru}</div>
                {/if}
                <div class="mt-2 flex flex-wrap gap-1.5 text-[10px] font-mono">
                  <span class="rounded bg-slate-950 px-1.5 py-0.5 text-slate-300 border border-slate-800">MAL {Number(it.mal_score ?? 0).toFixed(2)}</span>
                  {#if c.bangumi != null}
                    <span class="rounded bg-amber-950/60 px-1.5 py-0.5 text-amber-200 border border-amber-800/50">BGM {Number(c.bangumi).toFixed(2)}{pv.bangumi ? ` (${fmtVotes(pv.bangumi)})` : ''}</span>
                  {/if}
                  {#if c.anidb != null}
                    <span class="rounded bg-orange-950/60 px-1.5 py-0.5 text-orange-200 border border-orange-800/50">AniDB {Number(c.anidb).toFixed(2)}{pv.anidb ? ` (${fmtVotes(pv.anidb)})` : ''}</span>
                  {/if}
                  {#if c.filmarks != null}
                    <span class="rounded bg-cyan-950/60 px-1.5 py-0.5 text-cyan-200 border border-cyan-800/50">FM {Number(c.filmarks).toFixed(2)}{pv.filmarks ? ` (${fmtVotes(pv.filmarks)})` : ''}</span>
                  {/if}
                  {#if onToggleCompare}
                    <button type="button" onclick={() => onToggleCompare(it.id)} class="ml-auto rounded border px-1.5 py-0.5 cursor-pointer {compareIds.includes(it.id) ? 'border-indigo-400 bg-indigo-500/30 text-white' : 'border-slate-700 text-slate-400 hover:text-white'}">1v1</button>
                  {/if}
                </div>
              </div>
            </div>
          {/each}
        </div>
      </section>

      <section class="space-y-3">
        <h3 class="text-sm font-extrabold uppercase tracking-wider text-indigo-300 flex items-center gap-2">
          <span class="h-2.5 w-2.5 rounded-full bg-indigo-400"></span>
          {lang === 'en' ? `Higher on West / MAL (${westLoved.length})` : `Выше у Запада / MAL (${westLoved.length})`}
        </h3>
        <div class="space-y-2.5">
          {#each westLoved as row (row.item.id)}
            {@const it = row.item}
            {@const c = it.cultural || {}}
            {@const pv = c.platform_votes || {}}
            <div class="flex gap-3 rounded-2xl border border-indigo-800/40 bg-slate-900/80 hover:border-indigo-500/60 p-3 transition">
              <button
                type="button"
                onclick={() => onSelectAnime && onSelectAnime(it)}
                class="shrink-0 bg-transparent border-0 p-0 cursor-pointer rounded-lg overflow-hidden"
                aria-label={`${lang === 'en' ? 'Open' : 'Открыть'} ${it.en}`}
              >
                <img src={it.poster || it.image} alt={it.en} width="56" height="80" loading="lazy" referrerpolicy="no-referrer" onerror={(e) => handleImageError(e, it.en, it.primary_genre, it.studio)} class="w-14 h-20 object-cover rounded-lg border border-slate-700 bg-slate-950" />
              </button>
              <div class="flex-1 min-w-0">
                <div class="flex items-start justify-between gap-2">
                  <button type="button" onclick={() => onSelectAnime && onSelectAnime(it)} class="text-left font-bold text-sm text-white hover:text-indigo-300 truncate bg-transparent border-0 p-0 cursor-pointer">
                    {it.en}
                  </button>
                  <div class="shrink-0 flex items-center gap-1">
                    {#if row.eastCount === 1}
                      <span class="rounded bg-slate-800 border border-slate-700 px-1 py-0.5 text-[10px] font-mono text-slate-400">1/3</span>
                    {/if}
                    <span class="rounded bg-indigo-500/20 border border-indigo-500/40 px-2 py-0.5 text-[11px] font-mono font-bold text-indigo-300">{row.diff.toFixed(2)}σ</span>
                  </div>
                </div>
                {#if lang !== 'en' && it.ru && it.ru !== it.en}
                  <div class="text-[11px] text-slate-400 truncate">{it.ru}</div>
                {/if}
                <div class="mt-2 flex flex-wrap gap-1.5 text-[10px] font-mono">
                  <span class="rounded bg-slate-950 px-1.5 py-0.5 text-slate-200 border border-slate-700">MAL {Number(it.mal_score ?? 0).toFixed(2)}</span>
                  {#if c.bangumi != null}
                    <span class="rounded bg-amber-950/60 px-1.5 py-0.5 text-amber-200 border border-amber-800/50">BGM {Number(c.bangumi).toFixed(2)}{pv.bangumi ? ` (${fmtVotes(pv.bangumi)})` : ''}</span>
                  {/if}
                  {#if c.anidb != null}
                    <span class="rounded bg-orange-950/60 px-1.5 py-0.5 text-orange-200 border border-orange-800/50">AniDB {Number(c.anidb).toFixed(2)}{pv.anidb ? ` (${fmtVotes(pv.anidb)})` : ''}</span>
                  {/if}
                  {#if c.filmarks != null}
                    <span class="rounded bg-cyan-950/60 px-1.5 py-0.5 text-cyan-200 border border-cyan-800/50">FM {Number(c.filmarks).toFixed(2)}{pv.filmarks ? ` (${fmtVotes(pv.filmarks)})` : ''}</span>
                  {/if}
                  {#if onToggleCompare}
                    <button type="button" onclick={() => onToggleCompare(it.id)} class="ml-auto rounded border px-1.5 py-0.5 cursor-pointer {compareIds.includes(it.id) ? 'border-indigo-400 bg-indigo-500/30 text-white' : 'border-slate-700 text-slate-400 hover:text-white'}">1v1</button>
                  {/if}
                </div>
              </div>
            </div>
          {/each}
        </div>
      </section>
    </div>
  {/if}
</div>
