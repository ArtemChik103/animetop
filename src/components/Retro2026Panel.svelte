<script>
  let { report = null, lang = 'ru', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');
  let tab = $state('top'); // 'top' | 'newcomers' | 'risers' | 'overhyped'

  const rows = $derived.by(() => {
    if (!report) return [];
    if (tab === 'newcomers') return report.top10_newcomers || [];
    if (tab === 'risers') return report.biggest_risers_vs_mal || [];
    if (tab === 'overhyped') return report.biggest_overhyped_vs_mal || [];
    return report.top10_overall || [];
  });
</script>

{#if report && (report.seasons?.length || 0) > 0}
  <section id="2026-retro" class="rounded-3xl border border-indigo-500/35 bg-gradient-to-br from-indigo-950/35 via-slate-900/90 to-emerald-950/25 p-5 sm:p-7 shadow-xl space-y-5">
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div>
        <span class="inline-flex items-center rounded-full border border-indigo-500/40 bg-indigo-500/15 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-indigo-300">
          {isEn ? `Year in Review • Snapshot ${report.snapshot_date}` : `Итоги 2026 года • срез ${report.snapshot_date}`}
        </span>
        <h2 class="text-xl sm:text-2xl font-black text-white mt-1.5">
          {isEn ? '2026 Retrospective: Hype vs Honest CQI' : 'Итоги 2026 года: Хайп vs Honest CQI'}
        </h2>
        <p class="text-xs text-slate-300 mt-1">
          {isEn
            ? `Across ${report.total_year_titles} ranked 2026 titles: Avg Honest CQI ${Number(report.avg_cqi).toFixed(2)} vs MAL ${Number(report.avg_mal).toFixed(2)} (Δ ${Number(report.avg_delta) >= 0 ? '+' : ''}${Number(report.avg_delta).toFixed(2)}).`
            : `По ${report.total_year_titles} тайтлам 2026 года: средний Honest CQI ${Number(report.avg_cqi).toFixed(2)} vs MAL ${Number(report.avg_mal).toFixed(2)} (Δ ${Number(report.avg_delta) >= 0 ? '+' : ''}${Number(report.avg_delta).toFixed(2)}).`}
        </p>
      </div>
      <a href={`${basePrefix}${isEn ? '/en' : ''}/?c=2026-year`} class="rounded-xl border border-indigo-600/60 bg-indigo-950/50 hover:bg-indigo-900/60 px-3 py-1.5 text-xs font-semibold text-indigo-200 transition">
        {isEn ? 'Open 2026 Top-100 →' : 'Открыть Топ-100 2026 →'}
      </a>
    </div>

    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
      {#each report.seasons as s (s.id)}
        <a href={`${basePrefix}${isEn ? '/en' : ''}/?c=${encodeURIComponent(s.id)}`} class="rounded-2xl border border-slate-800 bg-slate-950/85 hover:border-indigo-500/60 p-4 space-y-2 transition">
          <div class="flex items-center justify-between font-mono text-[11px]">
            <span class="font-bold text-white">{s.label}</span>
            <span class="text-slate-400">n={s.count} • {s.high_conf_pct}% hi</span>
          </div>
          <div class="flex items-baseline gap-2 font-mono">
            <span class="text-xl font-black text-emerald-400">{Number(s.avg_cqi).toFixed(2)}</span>
            <span class="text-[11px] text-slate-400">MAL {Number(s.avg_mal).toFixed(2)}</span>
          </div>
          {#if s.top_new_title}
            <div class="text-[11px] text-slate-300 line-clamp-1">
              <span class="text-amber-300 font-semibold">{isEn ? 'Top New:' : 'Новичок #1:'}</span> {isEn ? s.top_new_title.en : (s.top_new_title.ru || s.top_new_title.en)}
            </div>
          {/if}
        </a>
      {/each}
    </div>

    <div class="space-y-3">
      <div class="flex flex-wrap gap-1.5 text-xs">
        <button type="button" onclick={() => (tab = 'top')} class="rounded-xl border px-3 py-1.5 font-semibold cursor-pointer {tab === 'top' ? 'border-emerald-400 bg-emerald-950/50 text-emerald-200' : 'border-slate-700 bg-slate-950 text-slate-300'}">{isEn ? 'Top-10 Overall' : 'Топ-10 года'}</button>
        <button type="button" onclick={() => (tab = 'newcomers')} class="rounded-xl border px-3 py-1.5 font-semibold cursor-pointer {tab === 'newcomers' ? 'border-cyan-400 bg-cyan-950/50 text-cyan-200' : 'border-slate-700 bg-slate-950 text-slate-300'}">{isEn ? 'Top Newcomers' : 'Лучшие новинки'}</button>
        <button type="button" onclick={() => (tab = 'risers')} class="rounded-xl border px-3 py-1.5 font-semibold cursor-pointer {tab === 'risers' ? 'border-amber-400 bg-amber-950/50 text-amber-200' : 'border-slate-700 bg-slate-950 text-slate-300'}">{isEn ? 'Underrated vs MAL ↑' : 'Недооценённые ↑'}</button>
        <button type="button" onclick={() => (tab = 'overhyped')} class="rounded-xl border px-3 py-1.5 font-semibold cursor-pointer {tab === 'overhyped' ? 'border-rose-400 bg-rose-950/50 text-rose-200' : 'border-slate-700 bg-slate-950 text-slate-300'}">{isEn ? 'Overhyped vs MAL ↓' : 'Переоценённые ↓'}</button>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-2.5 text-xs">
        {#each rows as r, i (r.mal_id)}
          <a href={`${basePrefix}${isEn ? '/en' : ''}/anime/${r.mal_id}/`} class="flex items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-950/80 hover:border-cyan-500/50 px-3.5 py-2.5 transition">
            <div class="min-w-0">
              <div class="font-bold text-white truncate">#{i + 1} {isEn ? r.en : (r.ru || r.en)}</div>
              <div class="text-[10px] text-slate-400 font-mono truncate">{r.studio} • {r.season}</div>
            </div>
            <div class="text-right font-mono shrink-0">
              <div class="font-black text-emerald-400">{Number(r.cqi_rank).toFixed(2)}</div>
              <div class="text-[10px] {r.delta >= 0 ? 'text-emerald-300' : 'text-rose-400'}">Δ {r.delta >= 0 ? '+' : ''}{Number(r.delta).toFixed(2)}</div>
            </div>
          </a>
        {/each}
      </div>
    </div>

    {#if report.studios?.length}
      <div class="flex flex-wrap gap-2 font-mono text-[11px] pt-1">
        <span class="text-slate-400 self-center">{isEn ? 'Top Studios (≥2):' : 'Студии года (≥2):'}</span>
        {#each report.studios.slice(0, 8) as st (st.studio)}
          <a href={`${basePrefix}${isEn ? '/en' : ''}/catalog/?studio=${encodeURIComponent(st.studio)}`} class="rounded-lg border border-slate-800 bg-slate-950 hover:border-indigo-400 px-2.5 py-1 text-slate-200 transition">
            {st.studio} <strong class="text-emerald-300">{Number(st.avg_cqi).toFixed(2)}</strong> ({st.n})
          </a>
        {/each}
      </div>
    {/if}
  </section>
{/if}
