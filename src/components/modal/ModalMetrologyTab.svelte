<script>
  import { getMondrianConformalBand } from '../../utils/conformalLookup.js';
  import conformalReport from '../../../public/data/conformal_calibration_report.json';
  let { anime, lang = 'ru' } = $props();
  const isEn = $derived(lang === 'en');

  function formatBimodalityStatus(raw) {
    const s = String(raw || '').trim();
    if (!s) return isEn ? 'Stable consensus' : 'Устойчивый консенсус';
    if (!isEn) return s;
    const exact = {
      'Устойчивый консенсус': 'Stable consensus',
      'Умеренный разброс': 'Moderate spread',
      'Недостаточно данных': 'Insufficient data',
    };
    if (exact[s]) return exact[s];
    const m = s.match(/^Поляризация\s*\/\s*атака 1\/10\s*\((.+)\)$/i);
    if (m) return `Polarized / 1/10 spike (${m[1]})`;
    return s;
  }
  const conformalBand = $derived(
    getMondrianConformalBand(anime.cqi_rank ?? anime.cqi, anime.confidence_tier, conformalReport)
  );

  const histEntries = $derived.by(() => {
    const h = anime.score_histogram || {};
    const keys = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '10'];
    const total = keys.reduce((acc, k) => acc + Number(h[k] || 0), 0);
    const maxVal = Math.max(1, ...keys.map((k) => Number(h[k] || 0)));
    return keys.map((k) => {
      const count = Number(h[k] || 0);
      return {
        label: k,
        count,
        pct: total > 0 ? (count / total) * 100 : 0,
        heightPct: (count / maxVal) * 100,
      };
    });
  });

  const hasHistogram = $derived(histEntries.some((e) => e.count > 0));
</script>

<div class="space-y-5">
  <!-- Row 1: Temporal Empirical Bayes & Uncertainty -->
  <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
    <div class="rounded-xl border border-cyan-700/60 bg-cyan-950/20 p-4 sm:p-5 space-y-3">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <span class="text-xs font-bold text-cyan-300 flex items-center gap-1.5">
          <span class="rounded bg-cyan-500/20 px-2 py-0.5 text-[10px] border border-cyan-500/40 font-mono">Empirical Bayes</span>
          <span>{isEn ? 'Age & Stability' : 'Возраст и стабильность'}</span>
        </span>
        <span class="font-mono text-xs font-bold text-cyan-400">
          {anime.age_months ?? 24} {isEn ? 'mo.' : 'мес.'}
        </span>
      </div>
      <p class="text-xs text-slate-300 leading-relaxed">
        {isEn
          ? 'Releases younger than 24 months apply empirical cooling drift and age uncertainty σ_age, widening the rank confidence interval.'
          : 'Для релизов младше 24 месяцев учитывается эмпирическое остывание и возрастная неопределённость σ_age, расширяющая доверительный интервал ранга.'}
      </p>
      <div class="bg-slate-900/90 p-3 rounded-lg border border-slate-800 text-xs font-mono space-y-1.5">
        <div class="flex justify-between">
          <span class="text-slate-400 font-sans">{isEn ? 'Point estimate CQI (μ):' : 'Точечный прогноз CQI (μ):'}</span>
          <strong class="text-emerald-400">{anime.cqi?.toFixed(3)}</strong>
        </div>
        <div class="flex justify-between">
          <span class="text-slate-400 font-sans">{isEn ? 'Conservative CQI_rank:' : 'Консервативный CQI_rank:'}</span>
          <strong class="text-indigo-300">{(anime.cqi_rank ?? anime.cqi)?.toFixed(3)}</strong>
        </div>
        <div class="flex justify-between">
          <span class="text-slate-400 font-sans">{isEn ? 'Cooling drift adj.:' : 'Поправка на остывание:'}</span>
          <strong class="text-amber-300">{anime.cooling_drift > 0 ? `-${anime.cooling_drift.toFixed(3)}` : '0.000'}</strong>
        </div>
        <div class="flex justify-between pt-1 border-t border-slate-800">
          <span class="text-slate-400 font-sans">{isEn ? '95% CI' : '95% интервал'} (SE_total = {(anime.se_total ?? 0.02).toFixed(3)}):</span>
          <strong class="text-slate-200">
            [{((anime.ci_95?.[0]) ?? anime.cqi_lcb ?? anime.cqi).toFixed(2)}, {((anime.ci_95?.[1]) ?? anime.cqi).toFixed(2)}]
          </strong>
        </div>
        {#if conformalBand}
          <div class="flex justify-between pt-1 border-t border-slate-800/70">
            <span class="text-slate-400 font-sans" title={isEn ? '5-fold OOF Mondrian split-conformal West vs East cross-platform band' : '5-fold OOF Mondrian split-conformal кросс-платформенный коридор Запад vs Восток'}>
              {isEn ? `Cross-platform 90% (${conformalBand.tier}):` : `Запад↔Восток 90% (${conformalBand.tier}):`}
            </span>
            <strong class="text-cyan-300">
              [{conformalBand.lo90.toFixed(2)}, {conformalBand.hi90.toFixed(2)}] <span class="text-[10px] text-slate-400">±{conformalBand.hw90.toFixed(2)}</span>
            </strong>
          </div>
        {/if}
      </div>
    </div>

    <!-- Real Status Retention -->
    <div class="rounded-xl border border-indigo-700/60 bg-indigo-950/20 p-4 sm:p-5 space-y-3">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <span class="text-xs font-bold text-indigo-300 flex items-center gap-1.5">
          <span class="rounded bg-indigo-500/20 px-2 py-0.5 text-[10px] border border-indigo-500/40 font-mono">Status Retention</span>
          <span>{isEn ? 'Audience Retention' : 'Дожитие аудитории'}</span>
        </span>
        <span class="font-mono text-xs font-bold text-emerald-400">
          {anime.retention?.retention_rate ?? 90}%
        </span>
      </div>
      <p class="text-xs text-slate-300 leading-relaxed">
        {anime.retention?.note || (isEn ? 'Completion ratio derived from real AniList status distributions, length-adjusted.' : 'Доля завершивших просмотр по реальным статусам AniList с поправкой на длину тайтла.')}
      </p>
      <div class="bg-slate-900/90 p-3 rounded-lg border border-slate-800 text-xs font-mono space-y-1.5">
        {#if (anime.retention?.completed ?? 0) > 0 || (anime.retention?.dropped ?? 0) > 0}
          <div class="flex justify-between">
            <span class="text-slate-400 font-sans">{isEn ? 'Completed / Dropped:' : 'Завершили / Бросили:'}</span>
            <strong class="text-slate-200">{Number(anime.retention.completed).toLocaleString()} / {Number(anime.retention.dropped).toLocaleString()}</strong>
          </div>
        {/if}
        <div class="flex justify-between">
          <span class="text-slate-400 font-sans">{isEn ? `Smooth baseline (${anime.episodes_total ?? 12} ep.):` : `Гладкая норма кривой (${anime.episodes_total ?? 12} эп.):`}</span>
          <strong class="text-slate-300">{((anime.retention?.expected_baseline ?? 0.90) * 100).toFixed(1)}%</strong>
        </div>
        <div class="flex justify-between pt-1 border-t border-slate-800">
          <span class="text-slate-400 font-sans">{isEn ? 'Retention adjustment:' : 'Коррекция удержания:'}</span>
          <strong class="{(anime.ret_adj ?? 0) >= 0 ? 'text-emerald-400' : 'text-rose-400'}">
            {(anime.ret_adj ?? 0) >= 0 ? '+' : ''}{(anime.ret_adj ?? 0).toFixed(3)}
          </strong>
        </div>
      </div>
    </div>
  </div>

  <!-- Row 2: Real 1-10 Score Histogram & WAR Detection -->
  <div class="rounded-xl border border-slate-800 bg-slate-950/60 p-5 space-y-4">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div>
        <h3 class="text-base font-bold text-white">{isEn ? '1–10 Score Histogram & Polarization (WAR)' : 'Гистограмма оценок 1–10 и детектор поляризации (WAR)'}</h3>
        <p class="text-xs text-slate-400 mt-0.5">
          {isEn
            ? `Observed user score distribution (${anime.bimodality?.histogram_platform || 'AniList'}, ${anime.bimodality?.total_votes?.toLocaleString() || '0'} votes).`
            : `Реальное распределение пользовательских оценок (${anime.bimodality?.histogram_platform || 'AniList'}, ${anime.bimodality?.total_votes?.toLocaleString() || '0'} голосов).`}
        </p>
      </div>
      <span class="rounded px-2.5 py-1 text-xs font-mono font-bold border {anime.is_review_bombed ? 'bg-rose-500/20 text-rose-300 border-rose-500/40' : 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'}">
        {formatBimodalityStatus(anime.bimodality?.status)}
      </span>
    </div>

    {#if hasHistogram}
      <div class="grid grid-cols-10 gap-1.5 items-end pt-2">
        {#each histEntries as bar}
          <div class="text-center font-mono">
            <div class="text-[10px] text-slate-400 mb-1">{bar.pct >= 1 ? `${bar.pct.toFixed(0)}%` : ''}</div>
            <div class="h-24 bg-slate-900 rounded-t border border-slate-800/80 flex items-end justify-center p-1">
              <div
                class="w-full rounded-t {Number(bar.label) <= 3 ? 'bg-rose-500/80' : Number(bar.label) >= 8 ? 'bg-emerald-500/80' : 'bg-indigo-500/70'}"
                style="height: {Math.max(2, bar.heightPct)}%"
                title={isEn ? `Score ${bar.label}: ${bar.count} (${bar.pct.toFixed(1)}%)` : `Оценка ${bar.label}: ${bar.count} ({bar.pct.toFixed(1)}%)`}
              ></div>
            </div>
            <div class="text-[11px] font-bold text-slate-300 mt-1">{bar.label}</div>
          </div>
        {/each}
      </div>
    {:else}
      <div class="rounded-lg bg-slate-900/70 p-4 text-xs text-slate-400 border border-slate-800">
        {isEn ? `Detailed histogram unavailable; fell back to review scores (${anime.n_revs ?? 0}).` : `Подробная гистограмма оценок недоступна; использованы оценки рецензий (${anime.n_revs ?? 0}).`}
      </div>
    {/if}

    <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center text-xs font-mono pt-1">
      <div class="bg-slate-900 p-2.5 rounded-lg border border-slate-800">
        <div class="text-[10px] font-sans text-slate-400">{isEn ? '1/10 share (p₁)' : 'Доля 1/10 (p₁)'}</div>
        <div class="font-bold text-slate-200 mt-0.5">{((anime.bimodality?.p_1 ?? 0) * 100).toFixed(2)}%</div>
      </div>
      <div class="bg-slate-900 p-2.5 rounded-lg border border-slate-800">
        <div class="text-[10px] font-sans text-slate-400">{isEn ? '1–3/10 share (p_low)' : 'Доля 1–3/10 (p_low)'}</div>
        <div class="font-bold text-slate-200 mt-0.5">{((anime.bimodality?.p_low ?? 0) * 100).toFixed(2)}%</div>
      </div>
      <div class="bg-slate-900 p-2.5 rounded-lg border border-slate-800">
        <div class="text-[10px] font-sans text-slate-400">{isEn ? 'Sarle coeff. (BC)' : 'Коэф. Сари (BC)'}</div>
        <div class="font-bold text-indigo-300 mt-0.5">{(anime.bimodality?.bimodality_coefficient ?? 0).toFixed(3)}</div>
      </div>
      <div class="bg-slate-900 p-2.5 rounded-lg border border-slate-800">
        <div class="text-[10px] font-sans text-slate-400">{isEn ? 'Median / σ' : 'Медиана / σ'}</div>
        <div class="font-bold text-emerald-400 mt-0.5">{anime.bimodality?.median ?? anime.mal_score} / {(anime.bimodality?.std ?? 1.2).toFixed(2)}</div>
      </div>
    </div>
  </div>

  {#if anime.mal_reactions && Number(anime.mal_reactions.overall || 0) > 0}
    {@const mr = anime.mal_reactions}
    {@const bk = mr.buckets || {}}
    {@const tot = Math.max(1, Number(mr.overall || 1))}
    {@const rxRows = [
      ['Nice', bk.nice || 0, 'bg-emerald-500'],
      ['Love it', bk.love_it || 0, 'bg-pink-400'],
      ['Well-written', bk.well_written || 0, 'bg-cyan-400'],
      ['Informative', bk.informative || 0, 'bg-indigo-400'],
      ['Creative', bk.creative || 0, 'bg-purple-400'],
      ['Funny', bk.funny || 0, 'bg-amber-400'],
      ['Confusing', bk.confusing || 0, 'bg-rose-500'],
    ].filter((r) => Number(r[1]) > 0)}
    <div class="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-2.5">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <h3 class="text-xs font-bold uppercase tracking-wider text-slate-300">
          {isEn
            ? `MAL Review Reactions (${mr.reviews_with_rx} revs • ${Number(mr.overall).toLocaleString('en-US')})`
            : `Реакции MAL на рецензии (${mr.reviews_with_rx} отз. • ${Number(mr.overall).toLocaleString('ru-RU')})`}
        </h3>
        {#if Number(mr.meme_filtered || 0) > 0}
          <span class="rounded-lg border border-amber-600/50 bg-amber-950/40 px-2 py-0.5 text-[10px] font-mono text-amber-300">
            {isEn ? `Anti-meme damped: ${mr.meme_filtered}` : `Анти-мем: ослаблено ${mr.meme_filtered}`}
          </span>
        {/if}
      </div>
      <div class="flex h-2.5 w-full overflow-hidden rounded-full bg-slate-800">
        {#each rxRows as [, cnt, color]}
          <div class={String(color)} style="width: {Math.max(0.5, (Number(cnt) / tot) * 100).toFixed(2)}%"></div>
        {/each}
      </div>
      <div class="flex flex-wrap gap-1.5 text-[10px] font-mono">
        {#each rxRows as [lbl, cnt, color]}
          <span class="inline-flex items-center gap-1 rounded-md border border-slate-800 bg-slate-900/90 px-2 py-0.5 text-slate-200">
            <span class="inline-block w-1.5 h-1.5 rounded-full {String(color)}"></span>
            <span>{lbl}: {Number(cnt).toLocaleString(isEn ? 'en-US' : 'ru-RU')}</span>
          </span>
        {/each}
      </div>
    </div>
  {/if}
</div>
