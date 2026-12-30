<script>
  let { readingValidation = null, ebVsCurator = null, bangumiAudit = null, bangumiWithinTitle = null, bangumiAlignment = null, bangumiImpact = null, lang = 'en', basePrefix = '' } = $props();
  const isEn = $derived(lang === 'en');
</script>

<div class="space-y-6">
  <!-- EB-Shrink vs Curator Promotion Stress-Test -->
  {#if ebVsCurator?.overall_holdout}
    {@const ov = ebVsCurator.overall_holdout}
    {@const s5 = ebVsCurator.survival_5yr_le2021}
    {@const t100 = ebVsCurator.top100_stability}
    <section id="eb-vs-curator" class="rounded-2xl border border-amber-700/50 bg-slate-900/85 p-5 sm:p-6 shadow-xl space-y-4">
      <div class="flex flex-wrap items-start justify-between gap-3">
        <div>
          <span class="inline-block rounded-full border border-amber-500/40 bg-amber-500/15 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-amber-300">
            {isEn ? 'v2.0 Candidate Stress-Test' : 'Стресс-тест кандидата v2.0'}
          </span>
          <h2 class="text-base sm:text-lg font-black text-white mt-1">
            {isEn ? 'EB-Shrink (k=16) vs Curator Default Formula' : 'EB-Shrink (k=16) против базового Curator'}
          </h2>
          <p class="text-xs text-slate-400 mt-0.5 max-w-3xl">{ebVsCurator.verdict}</p>
        </div>
        <span class="rounded-xl border px-3 py-1.5 font-mono text-xs font-bold {ebVsCurator.recommend_promote_v2 ? 'border-emerald-500/50 bg-emerald-950/60 text-emerald-300' : 'border-slate-700 bg-slate-950 text-slate-300'}">
          {ebVsCurator.recommend_promote_v2 ? (isEn ? 'RECOMMEND PROMOTE' : 'РЕКОМЕНДУЕМ В v2.0') : (isEn ? 'KEEP OPTIONAL' : 'ОСТАВИТЬ ОПЦИЕЙ')}
        </span>
      </div>

      <div class="grid grid-cols-2 lg:grid-cols-4 gap-3 font-mono text-xs">
        <div class="rounded-xl border border-slate-800 bg-slate-950/80 p-3">
          <div class="text-[10px] text-slate-400">{isEn ? 'East Holdout Δρ' : 'Восточный Holdout Δρ'}</div>
          <div class="text-lg font-black {Number(ov.delta_rho) >= 0 ? 'text-emerald-400' : 'text-rose-400'}">{Number(ov.delta_rho) >= 0 ? '+' : ''}{Number(ov.delta_rho).toFixed(4)}</div>
          <div class="text-[10px] text-slate-400">P={ov.p_gt_zero} • n={ov.n}</div>
        </div>
        <div class="rounded-xl border border-slate-800 bg-slate-950/80 p-3">
          <div class="text-[10px] text-slate-400">{isEn ? '5-Yr Survival (≤2021)' : '5-летняя выживаемость'}</div>
          <div class="text-lg font-black {Number(s5?.delta_rho ?? 0) >= 0 ? 'text-cyan-300' : 'text-rose-400'}">{s5?.delta_rho != null ? `${s5.delta_rho >= 0 ? '+' : ''}${Number(s5.delta_rho).toFixed(4)}` : '—'}</div>
          <div class="text-[10px] text-slate-400">P={s5?.p_gt_zero ?? '—'} • n={s5?.n ?? 0}</div>
        </div>
        <div class="rounded-xl border border-slate-800 bg-slate-950/80 p-3">
          <div class="text-[10px] text-slate-400">{isEn ? 'Top-100 Overlap' : 'Стабильность Топ-100'}</div>
          <div class="text-lg font-black text-white">{t100.overlap_count}/100</div>
          <div class="text-[10px] text-slate-400">Jaccard {t100.jaccard} • ±{t100.mean_abs_rank_shift}</div>
        </div>
        <div class="rounded-xl border border-slate-800 bg-slate-950/80 p-3">
          <div class="text-[10px] text-slate-400">{isEn ? 'Niche Gems (<200K)' : 'Нишевые гемы (<200K)'}</div>
          <div class="text-lg font-black text-amber-300">{t100.niche_gems_lt200k_curator} → {t100.niche_gems_lt200k_eb}</div>
          <div class="text-[10px] text-slate-400">{isEn ? 'in Top-100' : 'в Топ-100'}</div>
        </div>
      </div>

      <div class="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[11px] font-mono">
        {#each Object.entries(ebVsCurator.by_era || {}) as [era, st] (era)}
          {#if st && !st.skipped}
            <div class="rounded-lg border border-slate-800 bg-slate-950/60 px-3 py-2">
              <div class="text-[10px] text-slate-400">{era} (n={st.n})</div>
              <div class="{Number(st.delta_rho) >= 0 ? 'text-emerald-300' : 'text-rose-400'} font-bold">Δρ {Number(st.delta_rho) >= 0 ? '+' : ''}{Number(st.delta_rho).toFixed(4)}</div>
              <div class="text-[10px] text-slate-400">P={st.p_gt_zero}</div>
            </div>
          {/if}
        {/each}
      </div>
    </section>
  {/if}

  <!-- Reading Edition Statistical Validation -->
  {#if readingValidation?.total_titles}
    {@const ag = readingValidation.adaptation_gap}
    {@const rt = readingValidation.retention_audit}
    <section id="reading-validation" class="rounded-2xl border border-cyan-800/50 bg-slate-900/85 p-5 sm:p-6 shadow-xl space-y-4">
      <div class="flex flex-wrap items-start justify-between gap-2">
        <div>
          <span class="inline-block rounded-full border border-cyan-500/40 bg-cyan-500/15 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-cyan-300">
            Reading Edition Audit
          </span>
          <h2 class="text-base sm:text-lg font-black text-white mt-1">
            {isEn ? `Empirical Audit: Manga, LN, Manhwa, Manhua & Web Novels (N=${readingValidation.total_titles})` : `Валидация Reading Edition (N=${readingValidation.total_titles})`}
          </h2>
          <p class="text-xs text-slate-400 mt-0.5">
            {isEn
              ? `Drop-rate vs score: ρ = ${rt.spearman_drop_vs_score} (n=${rt.n_with_drop_rate}). Source vs Anime: ρ = ${ag.spearman_source_vs_anime} (n=${ag.n_linked}, mean Δ = ${ag.mean_anime_minus_source >= 0 ? '+' : ''}${ag.mean_anime_minus_source}).`
              : `Доля бросивших vs балл: ρ = ${rt.spearman_drop_vs_score} (n=${rt.n_with_drop_rate}). Первоисточник vs Аниме: ρ = ${ag.spearman_source_vs_anime} (n=${ag.n_linked}, средняя Δ = ${ag.mean_anime_minus_source >= 0 ? '+' : ''}${ag.mean_anime_minus_source}).`}
          </p>
        </div>
        <a href={`${basePrefix}${isEn ? '' : '/ru'}/reading/#source-vs-anime`} class="rounded-xl border border-cyan-700/60 bg-cyan-950/50 hover:bg-cyan-900/60 px-3 py-1.5 text-xs font-semibold text-cyan-200 transition">
          {isEn ? 'Open Source vs Anime →' : 'Открыть Первоисточник vs Аниме →'}
        </a>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div class="rounded-xl border border-slate-800 bg-slate-950/80 p-3.5 space-y-2">
          <div class="text-[11px] font-bold text-slate-300 uppercase">{isEn ? 'Platform Pairwise Spearman ρ' : 'Корреляции платформ (Spearman ρ)'}</div>
          <div class="grid grid-cols-2 gap-2 font-mono text-[11px]">
            {#each readingValidation.platform_correlations || [] as pc (pc.pair)}
              <div class="rounded-lg border border-slate-800 bg-slate-900/70 px-2.5 py-1.5">
                <div class="text-[10px] text-slate-400">{pc.pair}</div>
                <div class="font-bold text-emerald-300">ρ = {pc.spearman_rho} <span class="text-[10px] text-slate-400">(n={pc.n})</span></div>
              </div>
            {/each}
          </div>
        </div>

        <div class="rounded-xl border border-slate-800 bg-slate-950/80 p-3.5 space-y-2">
          <div class="text-[11px] font-bold text-slate-300 uppercase">{isEn ? 'Category Coverage & Confidence' : 'Покрытие и точность по форматам'}</div>
          <div class="space-y-1.5 font-mono text-[11px]">
            {#each Object.entries(readingValidation.categories || {}) as [cid, st] (cid)}
              <div class="flex items-center justify-between gap-2 border-b border-slate-800/60 pb-1 last:border-b-0">
                <span class="text-slate-200 font-semibold">{cid} ({st.count})</span>
                <span class="text-slate-400">
                  <span class="text-emerald-300">H:{st.high}</span> •
                  <span class="text-cyan-300">M:{st.medium}</span> •
                  <span class="text-amber-300">L:{st.low}</span> •
                  RU:{st.with_ru}
                </span>
              </div>
            {/each}
          </div>
        </div>
      </div>

      {#if bangumiAudit || bangumiWithinTitle}
        {@const bgmN = bangumiAudit?.bangumi_entries_total ?? 0}
        {@const bgmRhoQg = bangumiAudit?.inter_model_2m?.spearman_rho ?? null}
        {@const bgmMae = bangumiAudit?.inter_model_2m?.mae ?? null}
        {@const bgmRhoScore = bangumiAudit?.external_validity?.spearman_vs_bgm_score ?? null}
        {@const rawShift = bangumiAudit?.mean_aspect_score?.raw_shift_bgm_minus_base ?? null}
        <div id="bangumi-zh-audit" class="rounded-xl border border-amber-700/50 bg-amber-950/20 p-4 space-y-3">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div>
              <div class="text-[11px] font-bold uppercase tracking-wider text-amber-300">
                {isEn ? 'Bangumi Comments (ZH) Blind 2-Model ABSA & Within-Title Shift' : 'Bangumi (ZH): слепой 2-модельный ABSA и внутритайтловый сдвиг'}
              </div>
              <p class="text-[11px] text-slate-400 mt-0.5">
                {isEn
                  ? 'Zero score anchoring. Separates true ZH reviewer harshness from catalog-composition differences on the exact same titles.'
                  : 'Без передачи оценок в LLM. Отделяет реальную строгость ZH-читателей от разницы состава каталогов на одних и тех же тайтлах.'}
              </p>
            </div>
            {#if bangumiWithinTitle?.recommendation}
              <span class="rounded-lg border px-2.5 py-1 font-mono text-[10px] font-bold {bangumiWithinTitle.recommendation === 'APPLY_SHIFT_ALIGNMENT' ? 'border-emerald-500/50 bg-emerald-950/60 text-emerald-300' : 'border-amber-500/50 bg-amber-950/60 text-amber-200'}">
                {bangumiWithinTitle.recommendation === 'APPLY_SHIFT_ALIGNMENT'
                  ? (isEn ? 'SHIFT ALIGN RECOMMENDED' : 'РЕКОМЕНДОВАН СДВИГ')
                  : (isEn ? 'KEEP ZH DOMAIN TAG' : 'ОСТАВИТЬ МЕТКУ ZH')}
              </span>
            {/if}
          </div>

          <div class="grid grid-cols-2 lg:grid-cols-4 gap-2.5 font-mono text-xs">
            {#if bangumiAudit}
              <div class="rounded-lg border border-slate-800 bg-slate-950/80 p-2.5">
                <div class="text-[10px] text-slate-400">{isEn ? 'Bangumi ZH ABSA' : 'Тайтлов Bangumi ZH'}</div>
                <div class="text-base font-black text-amber-300">{bgmN}</div>
                <div class="text-[10px] text-slate-400">{bgmRhoQg != null ? `ρ(Q,G)=${bgmRhoQg}` : '—'}{bgmMae != null ? ` • MAE=${bgmMae}` : ''}</div>
              </div>
              <div class="rounded-lg border border-slate-800 bg-slate-950/80 p-2.5">
                <div class="text-[10px] text-slate-400">{isEn ? 'External ρ vs BGM' : 'Валидность ρ vs BGM'}</div>
                <div class="text-base font-black text-emerald-300">{bgmRhoScore != null ? bgmRhoScore : '—'}</div>
                <div class="text-[10px] text-slate-400">{rawShift != null ? `${isEn ? 'Cross-set Δ' : 'Межвыб. Δ'}=${rawShift}` : 'ZH comments'}</div>
              </div>
            {/if}
            {#if bangumiWithinTitle?.n_pairs > 0}
              <div class="rounded-lg border border-slate-800 bg-slate-950/80 p-2.5">
                <div class="text-[10px] text-slate-400">{isEn ? 'Within-Title Shift' : 'Внутритайтл. сдвиг'}</div>
                <div class="text-base font-black text-cyan-300">
                  {bangumiWithinTitle.within_title_shift_bgm_minus_mal_al > 0 ? '+' : ''}{bangumiWithinTitle.within_title_shift_bgm_minus_mal_al}
                </div>
                <div class="text-[10px] text-slate-400">
                  CI95 [{bangumiWithinTitle.ci95_shift?.[0]}, {bangumiWithinTitle.ci95_shift?.[1]}] • n={bangumiWithinTitle.n_pairs}
                </div>
              </div>
              <div class="rounded-lg border border-slate-800 bg-slate-950/80 p-2.5">
                <div class="text-[10px] text-slate-400">{isEn ? '5-Fold OOF MAE' : '5-Fold OOF MAE'}</div>
                <div class="text-[11px] font-bold text-white leading-snug pt-0.5">
                  raw {bangumiWithinTitle.oof_mae?.raw ?? '—'} → shift {bangumiWithinTitle.oof_mae?.mean_shift ?? '—'} → aff {bangumiWithinTitle.oof_mae?.affine ?? '—'}
                </div>
                <div class="text-[10px] text-slate-400">
                  ρ(BGM,MAL)={bangumiWithinTitle.spearman_bgm_vs_mal_al_absa ?? '—'}
                </div>
              </div>
            {/if}
          </div>
          {#if bangumiWithinTitle?.kruskal_wallis_by_category?.p_value != null}
            {@const kw = bangumiWithinTitle.kruskal_wallis_by_category}
            <p class="text-[10px] font-mono text-cyan-200/90 border-t border-amber-800/40 pt-2">
              {isEn
                ? `Format heterogeneity (Kruskal–Wallis across 5 formats): H=${kw.h_statistic}, p=${kw.p_value} → ${kw.significant_p05 ? 'format-specific shifts differ significantly' : 'consistent with one global shift'}.`
                : `Различия между 5 форматами (Kruskal–Wallis): H=${kw.h_statistic}, p=${kw.p_value} → ${kw.significant_p05 ? 'сдвиги статистически различаются' : 'согласуются с единым глобальным сдвигом'}.`}
            </p>
          {/if}
          {#if bangumiAlignment?.raw_spearman_vs_ref_all != null}
            <p class="text-[10px] font-mono text-amber-200/85 border-t border-amber-800/40 pt-2">
              {isEn
                ? `Non-destructive check (all n=877): raw ρ vs ref_score = ${bangumiAlignment.raw_spearman_vs_ref_all} vs +${bangumiAlignment.shift_added_to_bangumi_zh} shift-aligned = ${bangumiAlignment.aligned_spearman_vs_ref_all}. Raw blind scores stay primary; aspects_aligned is exposed separately.`
                : `Неразрушающая проверка (все n=877): сырой ρ к ref_score = ${bangumiAlignment.raw_spearman_vs_ref_all} против сдвига +${bangumiAlignment.shift_added_to_bangumi_zh} = ${bangumiAlignment.aligned_spearman_vs_ref_all}. Сырые оценки остаются основными; aspects_aligned отдан отдельно.`}
            </p>
          {/if}
        </div>
      {/if}

      {#if bangumiImpact?.newly_scored_count > 0}
        <div id="bangumi-plus271-impact" class="rounded-xl border border-emerald-700/50 bg-emerald-950/15 p-4 space-y-3">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div>
              <div class="text-[11px] font-bold uppercase tracking-wider text-emerald-300">
                {isEn
                  ? `Paired Impact of +${bangumiImpact.newly_scored_count} Bangumi Ratings (${bangumiImpact.with_bangumi_before} → ${bangumiImpact.with_bangumi_after})`
                  : `Эффект +${bangumiImpact.newly_scored_count} новых оценок Bangumi (${bangumiImpact.with_bangumi_before} → ${bangumiImpact.with_bangumi_after})`}
              </div>
              <p class="text-[11px] text-slate-400 mt-0.5">
                {isEn
                  ? `Global rank stability ρ = ${bangumiImpact.global_rank_spearman} • High conf ${bangumiImpact.confidence_before?.high ?? 0} → ${bangumiImpact.confidence_after?.high ?? 0} • Low conf ${bangumiImpact.confidence_before?.low ?? 0} → ${bangumiImpact.confidence_after?.low ?? 0}`
                  : `Стабильность рангов ρ = ${bangumiImpact.global_rank_spearman} • High ${bangumiImpact.confidence_before?.high ?? 0} → ${bangumiImpact.confidence_after?.high ?? 0} • Low ${bangumiImpact.confidence_before?.low ?? 0} → ${bangumiImpact.confidence_after?.low ?? 0}`}
              </p>
            </div>
            <a href={`${basePrefix}/api/v1/reading-bangumi-impact.json`} class="rounded-lg border border-emerald-700/60 bg-emerald-950/40 px-2.5 py-1 font-mono text-[10px] font-semibold text-emerald-200 hover:bg-emerald-900/50 transition">
              JSON ↗
            </a>
          </div>
          <div class="grid grid-cols-2 sm:grid-cols-5 gap-2 font-mono text-[11px]">
            {#each Object.entries(bangumiImpact.by_category || {}) as [catKey, st] (catKey)}
              <div class="rounded-lg border border-slate-800 bg-slate-950/80 px-2.5 py-2">
                <div class="text-[10px] text-slate-400">{catKey.replace('_', ' ')} (n={st.n_added})</div>
                <div class="font-bold {Number(st.mean_rank_gain) >= 0 ? 'text-emerald-300' : 'text-rose-300'}">
                  {Number(st.mean_rank_gain) >= 0 ? '+' : ''}{st.mean_rank_gain} {isEn ? 'pos' : 'поз.'}
                </div>
                <div class="text-[10px] text-slate-400">
                  ΔCQI {Number(st.mean_delta_cqi) >= 0 ? '+' : ''}{st.mean_delta_cqi}
                </div>
              </div>
            {/each}
          </div>
        </div>
      {/if}
    </section>
  {/if}
</div>
