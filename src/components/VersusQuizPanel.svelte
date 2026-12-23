<script>
  import { handleImageError, resolvePosterUrl } from '../utils/imageFallback.js';

  let {
    quizA = null,
    quizB = null,
    quizAnswered = false,
    quizCorrect = false,
    lang = 'ru',
    basePrefix = '',
    onAnswer = () => {},
    onNext = () => {},
  } = $props();
</script>

{#if quizA && quizB}
  <div class="space-y-4 text-center">
    <h2 class="text-lg sm:text-xl font-black text-white">
      {lang === 'en' ? 'Which anime ranks higher by Honest CQI?' : 'Какое аниме выше по рейтингу Honest CQI?'}
    </h2>
    <div class="grid grid-cols-1 md:grid-cols-2 gap-5">
      {#each [{ side: 'a', it: quizA }, { side: 'b', it: quizB }] as q (q.side)}
        <button
          type="button"
          onclick={() => onAnswer(q.side)}
          class="rounded-2xl border bg-slate-900/90 hover:border-emerald-400 p-5 flex gap-4 items-center text-left transition cursor-pointer {quizAnswered ? (Number(q.it.cqi_rank ?? 0) >= Number((q.side === 'a' ? quizB : quizA).cqi_rank ?? 0) ? 'border-emerald-500 bg-emerald-950/25' : 'border-rose-600/60 bg-rose-950/20') : 'border-slate-700'}"
        >
          <img src={resolvePosterUrl(q.it.poster, basePrefix)} alt={q.it.en} width="84" height="120" referrerpolicy="no-referrer" onerror={(e) => handleImageError(e, q.it.en, q.it.primary_genre, q.it.studio)} class="w-[84px] h-[120px] rounded-xl object-cover border border-slate-700 shrink-0 bg-slate-950" />
          <div class="min-w-0 flex-1 space-y-1.5">
            <div class="text-base font-black text-white line-clamp-2">{q.it.en}</div>
            <div class="text-xs text-slate-400">{q.it.studio} • {q.it.year || '—'}</div>
            {#if quizAnswered}
              <div class="font-mono text-lg font-black text-emerald-400">
                CQI {Number(q.it.cqi_rank ?? 0).toFixed(2)}
                <span class="text-xs text-slate-400 ml-1">(MAL {Number(q.it.mal_score ?? 0).toFixed(2)})</span>
              </div>
            {:else}
              <div class="text-xs font-mono text-indigo-300">MAL {Number(q.it.mal_score ?? 0).toFixed(2)} • CQI ???</div>
            {/if}
          </div>
        </button>
      {/each}
    </div>
    {#if quizAnswered}
      <div class="flex flex-wrap items-center justify-center gap-3 pt-2">
        <span class="text-sm font-bold {quizCorrect ? 'text-emerald-400' : 'text-rose-400'}">
          {quizCorrect ? (lang === 'en' ? 'Correct!' : 'Верно!') : (lang === 'en' ? 'Missed!' : 'Мимо!')}
        </span>
        <button type="button" onclick={onNext} class="rounded-xl bg-indigo-600 hover:bg-indigo-500 px-4 py-2 text-xs font-bold text-white cursor-pointer">
          {lang === 'en' ? 'Next pair →' : 'Следующая пара →'}
        </button>
      </div>
    {/if}
  </div>
{/if}
