<script>
  import { formatAspectLabel } from '../../utils/formatters.js';

  let { anime, lang = 'ru' } = $props();
  const isEn = $derived(lang === 'en');
  const AXES = ['plot', 'animation', 'sound', 'characters', 'pacing'];
  const EN_AXIS = { plot: 'Plot', animation: 'Animation', sound: 'Sound', characters: 'Characters', pacing: 'Pacing' };
</script>

<div class="space-y-6">
  <div class="rounded-xl border border-slate-800 bg-slate-950/60 p-5">
    <div class="flex flex-wrap items-center justify-between gap-2 mb-4">
      <div>
        <h3 class="text-base font-bold text-white">{isEn ? '5-Axis Aspect Profile (Honest ABSA)' : '5-Осевой профиль аспектов (Честный ABSA)'}</h3>
        <p class="text-xs text-slate-400 mt-0.5">
          {isEn
            ? 'Built strictly from real review prose (blind 2-model LLM ABSA or lexicon with ≥ 5 mentions), never tuned to final CQI.'
            : 'Профиль строится по реальным текстам рецензий (оффлайн LLM ABSA или лексикон с порогом ≥ 5 упоминаний) и не подгоняется под итоговый CQI.'}
        </p>
      </div>
      <div class="flex items-center gap-2">
        {#if anime.absa_source?.startsWith('llm:')}
          <span class="rounded-lg bg-emerald-500/20 px-2 py-1 text-[10px] font-mono font-bold text-emerald-300 border border-emerald-500/40" title={anime.absa_source}>
            LLM ABSA
          </span>
        {/if}
        {#if anime.aspect_score !== null && anime.aspect_score !== undefined}
          <span class="rounded-lg bg-indigo-500/20 px-2.5 py-1 text-xs font-mono font-bold text-indigo-300 border border-indigo-500/40">
            {isEn ? 'Mean' : 'Среднее'}: {Number(anime.aspect_score).toFixed(2)}
          </span>
        {/if}
      </div>
    </div>

    {#if anime.aspects}
      <div class="space-y-3.5">
        {#each AXES as k}
          {@const rawVal = anime.aspects[k]}
          {@const score = rawVal === null || rawVal === undefined ? null : Number(typeof rawVal === 'object' ? rawVal.score : rawVal)}
          {@const mentions = anime.aspect_mentions?.[k]}
          {@const isLlm = Boolean(anime.absa_is_llm || anime.absa_source?.startsWith('llm:'))}
          {@const conf = anime.aspect_confidence?.[k] || (score === null ? 'insufficient' : 'medium')}
          <div>
            <div class="flex justify-between items-center text-xs font-semibold mb-1 gap-2">
              <div class="flex items-center gap-2">
                <span class="{score === null ? 'text-slate-500' : 'text-slate-200'} tracking-wide">
                  {isEn ? (EN_AXIS[k] || k) : formatAspectLabel(k)}
                </span>
                {#if score !== null}
                  {#if isLlm || mentions === null || mentions === undefined}
                    <span class="text-[10px] font-mono px-1.5 py-0.2 rounded border {conf === 'high' ? 'bg-emerald-950/50 text-emerald-400 border-emerald-800/50' : 'bg-slate-900 text-slate-400 border-slate-700'}">
                      LLM · {conf === 'high' ? (isEn ? 'high' : 'выс.') : conf === 'medium' ? (isEn ? 'med' : 'сред.') : (isEn ? 'low' : 'низ.')}
                    </span>
                  {:else}
                    <span class="text-[10px] font-mono px-1.5 py-0.2 rounded border {conf === 'high' ? 'bg-emerald-950/50 text-emerald-400 border-emerald-800/50' : 'bg-slate-900 text-slate-400 border-slate-700'}">
                      {mentions} {isEn ? 'mentions' : 'упом.'}
                    </span>
                  {/if}
                {/if}
              </div>
              {#if score === null}
                <span class="font-mono text-slate-500 text-xs">{isEn ? 'Insufficient data (< 5 mentions)' : 'Недостаточно данных (< 5 упом.)'}</span>
              {:else}
                <span class="font-mono text-indigo-400 font-bold">{score.toFixed(2)} / 10.0</span>
              {/if}
            </div>
            <div class="h-2 w-full rounded-full bg-slate-800/90 overflow-hidden">
              {#if score === null}
                <div class="h-full bg-slate-700/40 rounded-full w-full"></div>
              {:else}
                <div class="h-full bg-gradient-to-r from-indigo-500 to-cyan-500 rounded-full" style="width: {Math.min(100, score * 10)}%"></div>
              {/if}
            </div>
          </div>
        {/each}
      </div>
    {/if}
  </div>
</div>
