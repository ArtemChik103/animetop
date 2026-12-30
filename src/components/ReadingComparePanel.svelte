<script>
  import { onMount } from 'svelte';
  import { loadReadingList } from '../utils/readingList.js';
  import { fitText, loadPosterImage, triggerDownload } from '../utils/canvasHelpers.js';

  import { loadReadingLite } from '../utils/readingLiteLoader.js';

  let { items = null, lang = 'en', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');
  let loadedItems = $state(/** @type {any[]} */ ([]));
  const activeItems = $derived(Array.isArray(items) && items.length ? items : loadedItems);

  let leftId = $state('');
  let rightId = $state('');
  let readingCount = $state(0);
  let linkCopied = $state(false);

  const sorted = $derived([...activeItems].sort((a, b) => Number(b.cqi_rank ?? 0) - Number(a.cqi_rank ?? 0)));
  const left = $derived(sorted.find((x) => String(x.id) === String(leftId)) || sorted[0] || null);
  const right = $derived(sorted.find((x) => String(x.id) === String(rightId)) || sorted[1] || null);

  function syncIdsFromUrl(list) {
    const ordered = [...list].sort((a, b) => Number(b.cqi_rank ?? 0) - Number(a.cqi_rank ?? 0));
    const params = new URLSearchParams(window.location.search);
    const pa = params.get('a');
    const pb = params.get('b');
    if (pa && ordered.some((x) => String(x.id) === pa)) leftId = pa;
    else if (ordered[0]) leftId = String(ordered[0].id);
    if (pb && ordered.some((x) => String(x.id) === pb)) rightId = pb;
    else if (ordered[1]) rightId = String(ordered[1].id);
  }

  onMount(async () => {
    const rl = loadReadingList();
    readingCount = Object.keys(rl.entries || {}).length;
    if (Array.isArray(items) && items.length) {
      syncIdsFromUrl(items);
    } else {
      const data = await loadReadingLite(basePrefix);
      loadedItems = data;
      syncIdsFromUrl(data);
    }
  });

  async function copyCompareLink() {
    if (!left || !right) return;
    const url = new URL(window.location.href);
    url.searchParams.set('a', String(left.id));
    url.searchParams.set('b', String(right.id));
    url.hash = 'reading-compare';
    window.history.replaceState({}, '', url.toString());
    try {
      await navigator.clipboard.writeText(url.toString());
      linkCopied = true;
      setTimeout(() => (linkCopied = false), 1800);
    } catch {
      // ignore clipboard errors
    }
  }

  function exportReadingCsv() {
    const rl = loadReadingList();
    const byId = new Map(activeItems.map((x) => [String(x.id), x]));
    const rows = [['id', 'title', 'category', 'status', 'cqi_rank', 'updated_at']];
    for (const [id, ev] of Object.entries(rl.entries || {})) {
      const it = byId.get(String(id));
      rows.push([
        String(id),
        `"${String(ev.title || it?.en || '').replace(/"/g, '""')}"`,
        String(ev.category || it?.reading_category || ''),
        String(ev.status || ''),
        String(it?.cqi_rank ?? ''),
        String(ev.updatedAt || ''),
      ]);
    }
    const blob = new Blob([rows.map((r) => r.join(',')).join('\n')], { type: 'text/csv;charset=utf-8' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'animetop_reading_list.csv';
    a.click();
  }

  async function exportReadingComparePng() {
    if (!left || !right) return;
    const canvas = document.createElement('canvas');
    canvas.width = 1200;
    canvas.height = 630;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const grad = ctx.createLinearGradient(0, 0, 1200, 630);
    grad.addColorStop(0, '#0f172a');
    grad.addColorStop(1, '#1e1b4b');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 1200, 630);
    ctx.fillStyle = '#fbbf24';
    ctx.font = 'bold 20px monospace';
    ctx.fillText('ANIMETOP READING EDITION • 1v1 COMPARE', 56, 56);
    const [imgL, imgR] = await Promise.all([loadPosterImage(left), loadPosterImage(right)]);
    const cards = [
      { it: left, img: imgL, x: 56 },
      { it: right, img: imgR, x: 632 },
    ];
    for (const c of cards) {
      ctx.fillStyle = 'rgba(15, 23, 42, 0.85)';
      ctx.strokeStyle = '#334155';
      ctx.lineWidth = 2;
      ctx.fillRect(c.x, 96, 512, 460);
      ctx.strokeRect(c.x, 96, 512, 460);
      if (c.img) ctx.drawImage(c.img, c.x + 24, 124, 120, 174);
      ctx.fillStyle = '#e2e8f0';
      ctx.font = 'bold 24px sans-serif';
      ctx.fillText(fitText(ctx, isEn ? c.it.en : (c.it.ru || c.it.en), 320), c.x + 166, 160);
      ctx.fillStyle = '#fbbf24';
      ctx.font = 'bold 48px monospace';
      ctx.fillText(Number(c.it.cqi_rank ?? 0).toFixed(2), c.x + 166, 230);
      ctx.fillStyle = '#94a3b8';
      ctx.font = '16px monospace';
      ctx.fillText(`${c.it.reading_category} • Ref ${Number(c.it.ref_score ?? 0).toFixed(2)}`, c.x + 166, 266);
      const axNames = ['plot', 'art', 'worldbuilding', 'characters', 'pacing'];
      axNames.forEach((ax, i) => {
        const y = 340 + i * 38;
        const val = Number(c.it?.aspects?.[ax] ?? 0);
        ctx.fillStyle = '#94a3b8';
        ctx.font = '14px monospace';
        ctx.fillText(ax.toUpperCase(), c.x + 24, y);
        ctx.fillStyle = '#1e293b';
        ctx.fillRect(c.x + 166, y - 13, 250, 16);
        if (val > 0) {
          ctx.fillStyle = '#22d3ee';
          ctx.fillRect(c.x + 166, y - 13, Math.max(8, Math.min(250, (val / 10) * 250)), 16);
          ctx.fillStyle = '#f8fafc';
          ctx.fillText(val.toFixed(1), c.x + 430, y);
        }
      });
    }
    ctx.fillStyle = '#64748b';
    ctx.font = '15px monospace';
    ctx.fillText('artemchik103.github.io/animetop/reading/', 56, 598);
    canvas.toBlob((blob) => {
      if (blob) triggerDownload(blob, `reading_compare_${left.id}_vs_${right.id}.png`);
    }, 'image/png');
  }
</script>

{#if left && right}
  <section id="reading-compare" class="rounded-3xl border border-slate-800 bg-slate-900/85 p-5 sm:p-6 space-y-4 shadow-xl">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <div class="text-[10px] font-bold uppercase tracking-wider text-fuchsia-300">
          {isEn ? '1v1 Side-by-Side Compare' : 'Сравнение 1v1'}
        </div>
        <h2 class="text-lg font-black text-white">{isEn ? 'Compare Reading Titles' : 'Сравнить два тайтла Reading'}</h2>
      </div>
      <div class="flex flex-wrap items-center gap-2 text-xs">
        <span class="font-mono text-[11px] text-slate-400">{isEn ? `Tracked: ${readingCount}` : `В списке: ${readingCount}`}</span>
        <button type="button" onclick={copyCompareLink} class="rounded-xl border border-cyan-700/60 bg-cyan-950/40 hover:border-cyan-400 px-3 py-1.5 font-semibold text-cyan-200 cursor-pointer">
          {linkCopied ? (isEn ? 'Link Copied ✓' : 'Скопировано ✓') : (isEn ? 'Copy Link' : 'Ссылка 1v1')}
        </button>
        <button type="button" onclick={exportReadingComparePng} class="rounded-xl border border-fuchsia-700/60 bg-fuchsia-950/40 hover:border-fuchsia-400 px-3 py-1.5 font-semibold text-fuchsia-200 cursor-pointer">
          {isEn ? 'Share PNG' : 'PNG 1200×630'}
        </button>
        <button type="button" onclick={exportReadingCsv} class="rounded-xl border border-slate-700 bg-slate-950 hover:border-emerald-400 px-3 py-1.5 font-semibold text-slate-200 cursor-pointer">
          {isEn ? 'Export List CSV' : 'Экспорт списка CSV'}
        </button>
      </div>
    </div>

    <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
      <select bind:value={leftId} aria-label="First reading title" class="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-200">
        {#each sorted as x (x.id)}
          <option value={String(x.id)}>{x.en} ({Number(x.cqi_rank ?? 0).toFixed(2)})</option>
        {/each}
      </select>
      <select bind:value={rightId} aria-label="Second reading title" class="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-200">
        {#each sorted as x (x.id)}
          <option value={String(x.id)}>{x.en} ({Number(x.cqi_rank ?? 0).toFixed(2)})</option>
        {/each}
      </select>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
      {#each [left, right] as it, side (side)}
        {@const opp = side === 0 ? right : left}
        {@const win = Number(it.cqi_rank ?? 0) >= Number(opp.cqi_rank ?? 0)}
        <a href={`${basePrefix}${isEn ? '' : '/ru'}/reading/${it.id}/`} class="rounded-2xl border p-4 flex gap-3.5 transition {win ? 'border-emerald-500/50 bg-emerald-950/20' : 'border-slate-800 bg-slate-950/70'}">
          {#if it.poster}
            <img src={`${basePrefix}${it.poster}`} alt={it.en} loading="lazy" class="w-16 h-24 rounded-xl object-cover border border-slate-800 shrink-0" />
          {/if}
          <div class="min-w-0 flex-1 space-y-1.5 font-mono text-xs">
            <div class="text-[10px] uppercase text-amber-300">{it.reading_category} • {it.confidence_tier}</div>
            <div class="text-sm font-black font-sans text-white line-clamp-1">{isEn ? it.en : (it.ru || it.en)}</div>
            <div class="flex flex-wrap gap-3">
              <span class="text-lg font-black {win ? 'text-emerald-400' : 'text-slate-300'}">{Number(it.cqi_rank ?? 0).toFixed(2)}</span>
              <span class="text-slate-400 self-end">Ref {Number(it.ref_score ?? 0).toFixed(2)}</span>
              {#if it.drop_rate != null}
                <span class="text-slate-400 self-end">drop {(it.drop_rate * 100).toFixed(1)}%</span>
              {/if}
            </div>
            <div class="text-[10px] text-slate-400">
              {(it.observed_platforms || Object.keys(it.platform_scores || {})).join(' + ')}
              {#if it.anime_adaptation?.cqi_rank != null} • {isEn ? 'Anime' : 'Аниме'} {Number(it.anime_adaptation.cqi_rank).toFixed(2)}{/if}
            </div>
            {#if it.aspects}
              <div class="grid grid-cols-5 gap-1 pt-1">
                {#each [['plot', 'P'], ['art', 'Art'], ['worldbuilding', 'W'], ['characters', 'Ch'], ['pacing', 'Pa']] as [ak, lbl] (ak)}
                  {@const fv = it.aspects[ak] != null ? Number(it.aspects[ak]) : null}
                  <div class="space-y-0.5">
                    <div class="h-1.5 rounded-full bg-slate-800 overflow-hidden">
                      {#if fv != null}
                        <div class="h-full rounded-full bg-gradient-to-r from-amber-400 to-emerald-400" style="width:{Math.max(8, Math.min(100, ((fv - 4) / 6) * 100))}%"></div>
                      {/if}
                    </div>
                    <div class="text-[10px] text-center text-slate-400">{lbl}{fv != null ? ` ${fv.toFixed(1)}` : ''}</div>
                  </div>
                {/each}
              </div>
            {/if}
            {#if it.why_loved_en || it.why_loved}
              <p class="font-sans text-[10px] text-emerald-200/80 line-clamp-2 pt-0.5">{isEn ? (it.why_loved_en || it.why_loved) : (it.why_loved || it.why_loved_en)}</p>
            {/if}
          </div>
        </a>
      {/each}
    </div>
  </section>
{/if}
