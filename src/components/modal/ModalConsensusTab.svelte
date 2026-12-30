<script>
  import { formatEdtBadge } from '../../utils/formatters.js';

  let { anime, animeList = [], lang = 'en', onSelectAnime = null } = $props();
  const isEn = $derived(lang === 'en');
  const conformalBounds = $derived(anime.conformal_prediction?.conformal_interval_95 || anime.ci_95 || null);
  const franchiseSiblings = $derived.by(() => {
    const fKey = anime.sequel_info?.franchise_id || anime.sequel_info?.root_title;
    if (!fKey || !animeList?.length) return [];
    return animeList
      .filter((it) => (it.sequel_info?.franchise_id || it.sequel_info?.root_title) === fKey)
      .sort((a, b) => (a.sequel_info?.depth ?? 0) - (b.sequel_info?.depth ?? 0) || (b.members ?? 0) - (a.members ?? 0));
  });
  const maxFranchiseMembers = $derived(
    Math.max(
      anime.sequel_info?.members_root || anime.members || 1,
      ...franchiseSiblings.map((s) => s.members || 0),
      1
    )
  );
</script>

<div class="space-y-5">
  <!-- Row 1: Franchise Funnel & Student-t / Moulin -->
  <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
    <div class="rounded-xl border border-indigo-700/60 bg-indigo-950/30 p-5 space-y-3">
      <div class="flex items-center justify-between gap-2">
        <span class="text-xs font-bold text-indigo-300 flex items-center gap-1.5">
          <span class="rounded bg-indigo-500/20 px-2 py-0.5 text-[10px] border border-indigo-500/40 font-mono">Franchise Funnel</span>
          <span>{isEn ? 'Sequel Funnel' : 'Воронка сиквела'}</span>
        </span>
        <span class="font-mono text-xs font-bold {anime.sequel_info?.is_sequel ? 'text-amber-300' : 'text-emerald-400'}">
          {anime.sequel_info?.is_sequel ? `-${anime.sequel_info.discount.toFixed(3)}` : '0.000'}
        </span>
      </div>
      <p class="text-xs text-slate-300">
        {anime.sequel_info?.note || (isEn ? 'Cross-season audience retention relative to franchise entry point.' : 'Межсезонное дожитие аудитории относительно точки входа во франшизу.')}
      </p>
      <div class="bg-slate-900/90 p-3 rounded-lg border border-slate-800 text-xs font-mono space-y-1.5">
        <div class="flex justify-between gap-2">
          <span class="text-slate-400 font-sans">{isEn ? 'Franchise root (S₁):' : 'Корень франшизы (S₁):'}</span>
          <strong class="text-slate-200 truncate max-w-[180px]" title={anime.sequel_info?.root_title}>{anime.sequel_info?.root_title || anime.en}</strong>
        </div>
        <div class="flex justify-between">
          <span class="text-slate-400 font-sans">{isEn ? 'Funnel ratio r_funnel:' : 'Дожитие воронки r_funnel:'}</span>
          <strong class="text-indigo-300">{((anime.sequel_info?.r_funnel ?? anime.sequel_info?.retention_ratio ?? 1.0) * 100).toFixed(1)}%</strong>
        </div>
        <div class="flex justify-between">
          <span class="text-slate-400 font-sans">{isEn ? 'Root audience (AniList):' : 'Аудитория корня (AniList):'}</span>
          <strong class="text-slate-300">{(anime.sequel_info?.members_root ?? anime.members ?? 0).toLocaleString()}</strong>
        </div>
      </div>
    </div>

    <div class="rounded-xl border border-purple-700/60 bg-purple-950/30 p-5 space-y-3">
      <div class="flex items-center justify-between gap-2">
        <span class="text-xs font-bold text-purple-300 flex items-center gap-1.5">
          <span class="rounded bg-purple-500/20 px-2 py-0.5 text-[10px] border border-purple-500/40 font-mono">Student-t / Moulin</span>
          <span>{isEn ? 'Review Aggregation' : 'Агрегация отзывов'}</span>
        </span>
        <span class="font-mono text-xs font-bold text-purple-300">
          n = {anime.n_revs ?? 0}
        </span>
      </div>
      <p class="text-xs text-slate-300">
        {isEn
          ? 'Robust Student-t mean (ν=4) with Moulin generalized median (exogenous non-meme reaction weights) and Kish effective sample size.'
          : 'Робастное среднее Стьюдента (ν=4) с экзогенной медианой Мулена (веса реакций без мемов не зависят от самой оценки) и эффективным объёмом Киша.'}
      </p>
      <div class="bg-slate-900/90 p-3 rounded-lg border border-slate-800 text-xs font-mono space-y-1.5">
        <div class="flex justify-between">
          <span class="text-slate-400 font-sans">{isEn ? 'Student-t IRLS (reviews):' : 'Student-t IRLS (отзывы):'}</span>
          <strong class="text-indigo-300">{(anime.rev_score ?? anime.mal_score)?.toFixed(2)}</strong>
        </div>
        <div class="flex justify-between">
          <span class="text-slate-400 font-sans">{isEn ? 'Moulin generalized median:' : 'Экзогенная медиана Мулена:'}</span>
          <strong class="text-emerald-400">{(anime.strategy_proof?.moulin_median ?? anime.cqi)?.toFixed(3)}</strong>
        </div>
        <div class="flex justify-between">
          <span class="text-slate-400 font-sans">{isEn ? 'Review lift in CQI:' : 'Сдвиг рецензий в CQI:'}</span>
          <strong class="text-slate-200">{(anime.rev_adj ?? 0) >= 0 ? '+' : ''}{(anime.rev_adj ?? 0).toFixed(3)}</strong>
        </div>
      </div>
    </div>
  </div>

  <!-- Row 2: EDT Expectations & Condorcet / Conformal -->
  <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
    <div class="rounded-xl border border-slate-800 bg-slate-950/60 p-5 space-y-3">
      <div class="flex items-center justify-between gap-2">
        <span class="text-xs font-bold text-slate-200 flex items-center gap-1.5">
          <span class="rounded bg-amber-500/20 px-2 py-0.5 text-[10px] text-amber-300 border border-amber-500/40 font-mono">EDT Quantiles</span>
          <span>{isEn ? 'Expectations vs Delivery' : 'Ожидания vs Реальность'}</span>
        </span>
        <span class="font-mono text-xs font-bold text-amber-300">
          Z = {(anime.edt?.disconfirmation_z ?? 0) >= 0 ? '+' : ''}{(anime.edt?.disconfirmation_z ?? 0).toFixed(2)}
        </span>
      </div>
      <p class="text-xs text-slate-300">
        {formatEdtBadge(anime.edt?.status_badge || (isEn ? 'Meets expectations' : 'Соответствует ожиданиям'), lang)}
      </p>
      <div class="bg-slate-900/90 p-3 rounded-lg border border-slate-800 text-xs font-mono space-y-1.5">
        <div class="flex justify-between">
          <span class="text-slate-400 font-sans">{isEn ? 'Prior expectation E:' : 'Априорные ожидания E:'}</span>
          <strong class="text-slate-300">{anime.edt?.expectation_e?.toFixed(2) ?? '—'}</strong>
        </div>
        <div class="flex justify-between">
          <span class="text-slate-400 font-sans">{isEn ? 'Actual delivery P:' : 'Фактическая доставка P:'}</span>
          <strong class="text-emerald-400">{anime.edt?.perceived_p?.toFixed(3) ?? anime.cqi?.toFixed(3)}</strong>
        </div>
        <div class="flex justify-between">
          <span class="text-slate-400 font-sans">{isEn ? 'Residual P − E:' : 'Остаток P − E:'}</span>
          <strong class="{(anime.edt?.disconfirmation_d ?? 0) >= 0 ? 'text-emerald-400' : 'text-rose-400'}">
            {(anime.edt?.disconfirmation_d ?? 0) >= 0 ? '+' : ''}{(anime.edt?.disconfirmation_d ?? 0).toFixed(3)}
          </strong>
        </div>
      </div>
    </div>

    <div class="rounded-xl border border-slate-800 bg-slate-950/60 p-5 space-y-3">
      <div class="flex items-center justify-between gap-2">
        <span class="text-xs font-bold text-slate-200 flex items-center gap-1.5">
          <span class="rounded bg-slate-800 px-2 py-0.5 text-[10px] border border-slate-700 font-mono">Conformal / Condorcet</span>
          <span>{isEn ? 'Consensus & Bounds' : 'Консенсус и границы'}</span>
        </span>
        <span class="font-mono text-xs font-bold text-indigo-300">
          Kemeny #{anime.kemeny_rank || anime.rank}
        </span>
      </div>
      <p class="text-xs text-slate-300">
        {isEn
          ? 'Compares CQI rank against nonparametric Condorcet rank over observed platforms with 95% uncertainty interval.'
          : 'Сравнение ранга CQI с непараметрическим рангом Кондорсе по наблюдаемым платформам и 95% интервал неопределённости.'}
      </p>
      <div class="bg-slate-900/90 p-3 rounded-lg border border-slate-800 text-xs font-mono space-y-1.5">
        <div class="flex justify-between">
          <span class="text-slate-400 font-sans">{isEn ? '95% Confidence interval:' : '95% Доверительный интервал:'}</span>
          <strong class="text-indigo-300">
            [{(conformalBounds?.[0] ?? (anime.cqi - 0.1)).toFixed(2)}, {(conformalBounds?.[1] ?? (anime.cqi + 0.1)).toFixed(2)}]
          </strong>
        </div>
        <div class="flex justify-between">
          <span class="text-slate-400 font-sans">{isEn ? 'CQI vs Kemeny rank:' : 'Ранг CQI vs Kemeny:'}</span>
          <strong class="text-slate-200">#{anime.rank} vs #{anime.kemeny_rank || anime.rank}</strong>
        </div>
      </div>
    </div>
  </div>

  {#if franchiseSiblings.length >= 2}
    <div class="rounded-xl border border-indigo-700/50 bg-slate-950/60 p-5 space-y-3">
      <div class="flex items-center justify-between gap-2">
        <h4 class="text-xs font-bold uppercase tracking-wider text-indigo-300">
          {isEn ? `Franchise Funnel in Collection (${franchiseSiblings.length})` : `Воронка франшизы в коллекции (${franchiseSiblings.length})`}
        </h4>
        <span class="text-[10px] font-mono text-slate-400">{isEn ? 'Audience vs S₁' : 'Аудитория относительно S₁'}</span>
      </div>
      <div class="space-y-2">
        {#each franchiseSiblings as sib (sib.id)}
          {@const wPct = Math.max(6, Math.round(((sib.members || 0) / maxFranchiseMembers) * 100))}
          {@const isCur = String(sib.id) === String(anime.id)}
          <button
            type="button"
            onclick={() => onSelectAnime?.(sib)}
            class="w-full text-left rounded-lg border px-3 py-2 transition cursor-pointer {isCur ? 'border-indigo-500/70 bg-indigo-950/50' : 'border-slate-800 bg-slate-900/60 hover:bg-slate-800/70'}"
          >
            <div class="flex items-center justify-between gap-2 text-xs">
              <span class="font-semibold truncate {isCur ? 'text-white' : 'text-slate-300'}">
                {sib.en}
                <span class="text-[10px] font-mono text-slate-500 ml-1">d={sib.sequel_info?.depth ?? 0}</span>
              </span>
              <span class="font-mono font-bold text-indigo-300 shrink-0">
                {(sib.cqi_rank ?? sib.cqi)?.toFixed(2)}
                <span class="text-[10px] text-slate-400 ml-1">{Math.round(((sib.members || 0) / maxFranchiseMembers) * 100)}%</span>
              </span>
            </div>
            <div class="mt-1.5 h-1.5 rounded-full bg-slate-800 overflow-hidden">
              <div class="h-full rounded-full {isCur ? 'bg-indigo-400' : 'bg-cyan-500/60'}" style="width: {wPct}%"></div>
            </div>
          </button>
        {/each}
      </div>
    </div>
  {/if}
</div>
