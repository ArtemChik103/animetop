<script lang="ts">
  import { onMount } from 'svelte';

  interface DisagreeRow {
    id: string;
    corpus: 'anime' | 'reading';
    en: string;
    sub: string; // genre or reading_category
    year: number | null;
    mae: number;
    cqi: number;
    href: string;
  }

  let {
    rows = [],
    lang = 'en',
    basePrefix = '',
  }: {
    rows?: DisagreeRow[];
    lang?: 'ru' | 'en';
    basePrefix?: string;
  } = $props();

  const isEn = $derived(lang === 'en');
  const lp = $derived(isEn ? '' : '/ru');
  let loadedRows = $state<DisagreeRow[]>([]);
  let loading = $state(false);
  const allRows = $derived(rows.length > 0 ? rows : loadedRows);

  onMount(async () => {
    if (rows.length > 0) return;
    loading = true;
    try {
      const res = await fetch(`${basePrefix}/data/disagreement_explorer_data.json`);
      if (res.ok) {
        const raw = await res.json();
        if (Array.isArray(raw)) {
          loadedRows = raw.map((d) => ({
            id: String(d.id),
            corpus: d.c === 'r' ? 'reading' : 'anime',
            en: String(d.en || d.id),
            sub: String(d.sub || ''),
            year: d.y != null ? Number(d.y) : null,
            mae: Number(d.mae || 0),
            cqi: Number(d.cqi || 0),
            href: `${basePrefix}${lp}/${d.c === 'r' ? 'reading' : 'anime'}/${d.id}/`,
          }));
        }
      }
    } finally {
      loading = false;
    }
  });

  let corpus = $state<'all' | 'anime' | 'reading'>('all');
  let minMae = $state<number>(0.85);
  let decade = $state<string>('all');
  let query = $state<string>('');
  let sortDir = $state<'desc' | 'asc'>('desc');

  const filtered = $derived.by(() => {
    const q = query.trim().toLowerCase();
    const out = allRows.filter((r) => {
      if (corpus !== 'all' && r.corpus !== corpus) return false;
      if (r.mae < minMae) return false;
      if (decade !== 'all') {
        const dNum = Number(decade);
        if (!r.year || Math.floor(r.year / 10) * 10 !== dNum) return false;
      }
      if (q && !r.en.toLowerCase().includes(q) && !r.sub.toLowerCase().includes(q)) return false;
      return true;
    });
    return out.sort((a, b) => (sortDir === 'desc' ? b.mae - a.mae : a.mae - b.mae)).slice(0, 40);
  });

  const animeCount = $derived(allRows.filter((r) => r.corpus === 'anime').length);
  const readingCount = $derived(allRows.filter((r) => r.corpus === 'reading').length);
</script>

<section id="disagreement-explorer" class="rounded-2xl border border-rose-800/50 bg-slate-900/90 p-5 sm:p-6 shadow-xl space-y-4">
  <div class="flex flex-wrap items-center justify-between gap-2">
    <div>
      <h2 class="text-base sm:text-lg font-black text-rose-300">
        {isEn ? 'Disagreement Explorer: Qwen ↔ Gemini (Anime + Reading)' : 'Обозреватель расхождений: Qwen ↔ Gemini (Anime + Reading)'}
      </h2>
      <p class="text-xs text-slate-400 mt-0.5">
        {isEn
          ? (loading ? 'Loading blind-paired disagreement dataset…' : `Filter ${allRows.length} blind-paired titles (Anime: ${animeCount}, Reading: ${readingCount}) by corpus, decade, and minimum per-title MAE.`)
          : (loading ? 'Загружаю слепые пары расхождений…' : `Фильтр по ${allRows.length} слепым парам (Anime: ${animeCount}, Reading: ${readingCount}): корпус, декада и порог MAE.`)}
      </p>
    </div>
    <button
      type="button"
      onclick={() => (sortDir = sortDir === 'desc' ? 'asc' : 'desc')}
      class="rounded-xl border border-slate-700 bg-slate-950 hover:bg-slate-800 px-3 py-1.5 text-[11px] font-mono text-slate-200 cursor-pointer transition"
    >
      {sortDir === 'desc' ? (isEn ? 'Highest MAE ↓' : 'Макс. MAE ↓') : (isEn ? 'Lowest MAE ↑' : 'Мин. MAE ↑')}
    </button>
  </div>

  <div class="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs">
    <select
      bind:value={corpus}
      aria-label={isEn ? 'Corpus filter' : 'Корпус'}
      class="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-200"
    >
      <option value="all">{isEn ? `All (${allRows.length})` : `Все (${allRows.length})`}</option>
      <option value="anime">Anime ({animeCount})</option>
      <option value="reading">Reading ({readingCount})</option>
    </select>

    <select
      bind:value={minMae}
      aria-label={isEn ? 'Minimum MAE threshold' : 'Порог MAE'}
      class="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-200 font-mono"
    >
      <option value={0}>MAE ≥ 0.00</option>
      <option value={0.5}>MAE ≥ 0.50</option>
      <option value={0.85}>MAE ≥ 0.85</option>
      <option value={1.0}>MAE ≥ 1.00</option>
      <option value={1.25}>MAE ≥ 1.25</option>
    </select>

    <select
      bind:value={decade}
      aria-label={isEn ? 'Decade filter' : 'Декада'}
      class="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-200 font-mono"
    >
      <option value="all">{isEn ? 'All eras' : 'Все эпохи'}</option>
      <option value="2020">2020s</option>
      <option value="2010">2010s</option>
      <option value="2000">2000s</option>
      <option value="1990">1990s</option>
      <option value="1980">1980s</option>
      <option value="1970">1970s</option>
    </select>

    <input
      type="search"
      bind:value={query}
      placeholder={isEn ? 'Search title / genre…' : 'Поиск: тайтл / жанр…'}
      class="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-200 placeholder:text-slate-500"
    />
  </div>

  <div class="overflow-x-auto rounded-xl border border-slate-800 bg-slate-950/70">
    <table class="w-full text-left text-xs">
      <thead class="border-b border-slate-800 bg-slate-900/90 text-[10px] font-mono uppercase text-slate-400">
        <tr>
          <th class="px-3 py-2">{isEn ? 'Title' : 'Тайтл'}</th>
          <th class="px-3 py-2">{isEn ? 'Corpus' : 'Корпус'}</th>
          <th class="px-3 py-2">{isEn ? 'Genre / Format' : 'Жанр / Формат'}</th>
          <th class="px-3 py-2 text-right">{isEn ? 'Year' : 'Год'}</th>
          <th class="px-3 py-2 text-right">CQI</th>
          <th class="px-3 py-2 text-right">MAE</th>
        </tr>
      </thead>
      <tbody class="divide-y divide-slate-800/70">
        {#if filtered.length === 0}
          <tr>
            <td colspan="6" class="px-3 py-6 text-center text-slate-400">
              {isEn ? 'No titles match current filters.' : 'Нет тайтлов под выбранные фильтры.'}
            </td>
          </tr>
        {:else}
          {#each filtered as r (r.corpus + '-' + r.id)}
            <tr class="hover:bg-slate-900/70 transition">
              <td class="px-3 py-2 max-w-[260px] truncate">
                <a href={r.href} class="font-semibold text-slate-100 hover:text-cyan-300">{r.en}</a>
              </td>
              <td class="px-3 py-2">
                <span class={`rounded border px-1.5 py-0.5 text-[10px] font-mono font-bold ${r.corpus === 'anime' ? 'border-cyan-700/60 bg-cyan-950/40 text-cyan-300' : 'border-amber-700/60 bg-amber-950/40 text-amber-300'}`}>
                  {r.corpus}
                </span>
              </td>
              <td class="px-3 py-2 text-slate-400 font-mono text-[11px]">{r.sub || '—'}</td>
              <td class="px-3 py-2 text-right font-mono text-slate-400">{r.year ?? '—'}</td>
              <td class="px-3 py-2 text-right font-mono text-slate-200">{r.cqi.toFixed(2)}</td>
              <td class="px-3 py-2 text-right font-mono font-bold">
                <span class={r.mae < 0.5 ? 'text-emerald-400' : r.mae <= 0.85 ? 'text-cyan-300' : 'text-amber-300'}>
                  {r.mae.toFixed(3)}
                </span>
              </td>
            </tr>
          {/each}
        {/if}
      </tbody>
    </table>
  </div>
</section>
