<script>
  let { radar = null, springAudit = null, lang = 'ru', basePrefix = '' } = $props();
  let items = $derived((radar?.items || []).slice(0, 12));
  const studioMap = $derived.by(() => {
    /** @type {Record<string, { studio: string, source: string }>} */
    const m = {};
    for (const ov of springAudit?.studio_overrides || []) {
      if (ov?.anilist_id && ov?.verified_studio) {
        m[String(ov.anilist_id)] = { studio: String(ov.verified_studio), source: String(ov.source || '') };
      }
    }
    return m;
  });
</script>

{#if items.length > 0}
  <section class="rounded-2xl border border-cyan-900/50 bg-slate-900/90 p-5 sm:p-6 shadow-xl space-y-4" id="spring-2027-radar">
    <div class="flex flex-wrap items-baseline justify-between gap-2">
      <div>
        <span class="rounded-full bg-cyan-500/15 border border-cyan-500/30 px-2.5 py-0.5 text-[10px] font-bold uppercase text-cyan-300">Early Preview</span>
        <h2 class="text-lg font-black text-white mt-2">
          {lang === 'en' ? 'Spring 2027 Staff & Studio Radar' : 'Радар весны 2027 (студии и авторы)'}
        </h2>
        <p class="text-xs text-slate-400">
          {lang === 'en'
            ? `EB-shrunk expectations across ${radar.count} upcoming Spring 2027 titles from AniList.`
            : `EB-сжатый прогноз по ${radar.count} анонсам весны 2027 из AniList (без слепого бонуса сиквелам).`}
        </p>
      </div>
    </div>
    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 text-xs">
      {#each items as it}
        <div class="rounded-xl border border-slate-800 bg-slate-950/75 p-3.5 space-y-1.5">
          <div class="flex items-start justify-between gap-2">
            <div class="font-bold text-slate-100 leading-snug line-clamp-2">{it.en}</div>
            <span class="font-mono font-black text-cyan-300 shrink-0">{Number(it.eb_expectation).toFixed(2)}</span>
          </div>
          <div class="text-[11px] text-slate-400">
            {#if studioMap[String(it.anilist_id)]}
              <span class="text-cyan-300 font-semibold" title={studioMap[String(it.anilist_id)].source}>{studioMap[String(it.anilist_id)].studio}*</span>
            {:else}
              {it.studio}
            {/if}{it.studio_avg_cqi ? ` · avg ${it.studio_avg_cqi}` : ''}{it.episodes ? ` · ${it.episodes} ep` : ''}
          </div>
          {#if it.prequel}
            <a href={`${basePrefix}${lang === 'en' ? '/en' : ''}/anime/${it.prequel.mal_id}/`} class="block text-[10px] font-mono text-emerald-300 hover:underline truncate">
              ← {it.prequel.en} (CQI {Number(it.prequel.cqi_rank || 0).toFixed(2)})
            </a>
          {/if}
        </div>
      {/each}
    </div>
    {#if (springAudit?.unknown_studios_resolved_non_destructively || 0) > 0}
      <p class="text-[10px] font-mono text-slate-400">
        {lang === 'en'
          ? '* Studio verified post-freeze via official announcement (companion spring_2027_audit.json); frozen t0 SHA-256 baseline remains untouched.'
          : '* Студия подтверждена после заморозки по официальному анонсу (spring_2027_audit.json); замороженный t0 SHA-256 не изменён.'}
      </p>
    {/if}
  </section>
{/if}
