<script lang="ts">
  interface QuizCard {
    id: string;
    corpus: 'anime' | 'reading';
    en: string;
    mal_score: number;
    suggested_mean: number;
    newest_mean: number;
  }

  let {
    cards = [],
    lang = 'ru',
  }: {
    cards: QuizCard[];
    lang?: 'ru' | 'en';
  } = $props();

  const isEn = $derived(lang === 'en');
  let idx = $state(0);
  let guess = $state(7.5);
  let revealed = $state(false);
  let totalErr = $state(0);
  let answered = $state(0);
  let copied = $state(false);

  const cur = $derived(cards[idx] || null);
  const done = $derived(cards.length > 0 && answered >= cards.length);
  const avgErr = $derived(answered > 0 ? totalErr / answered : 0);

  function submitGuess() {
    if (!cur || revealed) return;
    totalErr += Math.abs(guess - cur.newest_mean);
    answered += 1;
    revealed = true;
  }

  function nextCard() {
    if (idx + 1 < cards.length) {
      idx += 1;
      guess = 7.5;
      revealed = false;
    }
  }

  function restart() {
    idx = 0;
    guess = 7.5;
    revealed = false;
    totalErr = 0;
    answered = 0;
    copied = false;
  }

  async function shareResult() {
    const msg = isEn
      ? `Spot the Bias (AnimeTop): avg error ${avgErr.toFixed(2)} pts vs real sort=newest across ${answered} MAL titles! https://artemchik103.github.io/animetop/en/methodology/#spot-the-bias`
      : `Угадай смещение MAL (AnimeTop): средняя ошибка ${avgErr.toFixed(2)} балла на ${answered} реальных тайтлах! https://artemchik103.github.io/animetop/methodology/#spot-the-bias`;
    try {
      await navigator.clipboard.writeText(msg);
      copied = true;
      setTimeout(() => { copied = false; }, 1800);
    } catch { /* ignore */ }
  }
</script>

<section id="spot-the-bias" class="rounded-2xl border border-amber-700/50 bg-slate-900/90 p-6 space-y-4 scroll-mt-20">
  <div class="flex flex-wrap items-center justify-between gap-2">
    <div>
      <div class="text-xs font-mono text-amber-300 font-bold">
        {isEn ? 'Interactive Mini-Game • 100% Real MAL Data' : 'Интерактивная мини-игра • 100% реальные данные MAL'}
      </div>
      <h2 class="text-xl font-black text-white">
        {isEn ? 'Spot the Bias: Guess the real sort=newest average' : 'Угадай смещение MAL: какой балл у sort=newest?'}
      </h2>
    </div>
    {#if cards.length > 0}
      <span class="rounded-full border border-slate-700 bg-slate-950 px-3 py-1 font-mono text-xs text-slate-300">
        {Math.min(answered + (revealed ? 0 : 1), cards.length)} / {cards.length}
        {#if answered > 0} • MAE {avgErr.toFixed(2)}{/if}
      </span>
    {/if}
  </div>

  {#if cur}
    <div class="rounded-2xl border border-slate-800 bg-slate-950/80 p-5 space-y-4">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div class="space-y-0.5">
          <span class={`inline-block rounded border px-1.5 py-0.5 font-mono text-[10px] font-bold uppercase ${cur.corpus === 'anime' ? 'border-cyan-700/60 bg-cyan-950/40 text-cyan-300' : 'border-amber-700/60 bg-amber-950/40 text-amber-300'}`}>
            {cur.corpus}
          </span>
          <h3 class="text-lg font-black text-white">{cur.en}</h3>
        </div>
        <div class="text-right font-mono">
          <div class="text-[10px] uppercase text-slate-400">{isEn ? 'Page-1 sort=suggested avg' : 'Среднее sort=suggested (стр. 1)'}</div>
          <div class="text-2xl font-black text-rose-400">{cur.suggested_mean.toFixed(2)}</div>
        </div>
      </div>

      <div class="space-y-2">
        <div class="flex justify-between font-mono text-xs text-slate-300">
          <span>{isEn ? 'Your guess for chronological sort=newest mean:' : 'Твой прогноз для честного sort=newest:'}</span>
          <strong class="text-emerald-300 text-sm">{guess.toFixed(2)}</strong>
        </div>
        <input
          type="range"
          min="4.0"
          max="9.8"
          step="0.05"
          bind:value={guess}
          disabled={revealed}
          aria-label={isEn ? 'Guess sort=newest mean score' : 'Прогноз среднего sort=newest'}
          class="w-full accent-emerald-400 cursor-pointer disabled:opacity-60"
        />
        <div class="flex justify-between font-mono text-[10px] text-slate-500">
          <span>4.0</span><span>6.0</span><span>8.0</span><span>9.8</span>
        </div>
      </div>

      {#if !revealed}
        <button
          type="button"
          onclick={submitGuess}
          class="rounded-xl border border-emerald-500/60 bg-emerald-600/20 hover:bg-emerald-600/35 px-4 py-2 text-xs font-bold text-emerald-200 cursor-pointer transition"
        >
          {isEn ? 'Reveal Real Score' : 'Показать реальный балл'}
        </button>
      {:else}
        <div class="rounded-xl border border-emerald-800/50 bg-emerald-950/25 p-4 space-y-2 text-xs font-mono">
          <div class="grid grid-cols-3 gap-2 text-center">
            <div><div class="text-[10px] text-slate-400 uppercase">suggested</div><div class="text-lg font-bold text-rose-400">{cur.suggested_mean.toFixed(2)}</div></div>
            <div><div class="text-[10px] text-slate-400 uppercase">newest</div><div class="text-lg font-black text-emerald-400">{cur.newest_mean.toFixed(2)}</div></div>
            <div><div class="text-[10px] text-slate-400 uppercase">MAL score</div><div class="text-lg font-bold text-slate-200">{cur.mal_score.toFixed(2)}</div></div>
          </div>
          <div class="text-center text-slate-300">
            {isEn ? 'Bias gap (newest − suggested):' : 'Смещение (newest − suggested):'}{' '}
            <strong class="text-emerald-300">{cur.newest_mean - cur.suggested_mean >= 0 ? '+' : ''}{(cur.newest_mean - cur.suggested_mean).toFixed(2)}</strong>
            {' · '}
            {isEn ? 'Your error:' : 'Твоя ошибка:'} <strong class="text-amber-300">{Math.abs(guess - cur.newest_mean).toFixed(2)}</strong>
          </div>
        </div>
        <div class="flex flex-wrap gap-2">
          {#if !done}
            <button type="button" onclick={nextCard} class="rounded-xl border border-cyan-500/60 bg-cyan-950/50 hover:bg-cyan-900/60 px-4 py-2 text-xs font-bold text-cyan-200 cursor-pointer transition">
              {isEn ? 'Next Title →' : 'Следующий тайтл →'}
            </button>
          {:else}
            <button type="button" onclick={shareResult} class="rounded-xl border border-amber-500/60 bg-amber-950/50 hover:bg-amber-900/60 px-4 py-2 text-xs font-bold text-amber-200 cursor-pointer transition">
              {copied ? (isEn ? 'Copied!' : 'Скопировано!') : (isEn ? 'Share Result' : 'Поделиться результатом')}
            </button>
            <button type="button" onclick={restart} class="rounded-xl border border-slate-700 bg-slate-900 hover:bg-slate-800 px-4 py-2 text-xs font-semibold text-slate-200 cursor-pointer transition">
              {isEn ? 'Play Again' : 'Сыграть ещё'}
            </button>
          {/if}
        </div>
      {/if}
    </div>
  {/if}
</section>
