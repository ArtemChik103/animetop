<script>
  import decadeReport from '../../public/data/decade_inflation_report.json';
  import eraReport from '../../public/data/era_calibration_stability_report.json';

  let { lang = 'en' } = $props();
  const isEn = $derived(lang === 'en');

  const decades = $derived(decadeReport?.rows || []);
  let sourceIdx = $state(6); // default: 2020s
  let targetIdx = $state(3); // default: 1990s
  let malInput = $state(8.0);

  const srcRow = $derived(decades[sourceIdx] || decades[0]);
  const tgtRow = $derived(decades[targetIdx] || decades[0]);

  const malShift = $derived((tgtRow?.mal_mean ?? 0) - (srcRow?.mal_mean ?? 0));
  const equivalentMal = $derived(Math.max(1, Math.min(10, Number((malInput + malShift).toFixed(2)))));
  const cqiShift = $derived((tgtRow?.cqi_mean ?? 0) - (srcRow?.cqi_mean ?? 0));
  const equivalentCqi = $derived(Math.max(1, Math.min(10, Number((malInput + (srcRow?.mean_delta ?? 0) + cqiShift).toFixed(2)))));
  const malAtSrc = $derived(malInput + (srcRow?.mean_delta ?? 0));
  const bgmShift = $derived((tgtRow?.bangumi_mean ?? 0) - (srcRow?.bangumi_mean ?? 0));
  const equivalentBgm = $derived(Math.max(1, Math.min(10, Number((malInput + bgmShift).toFixed(2)))));

  const sliderProgressStyle = $derived(
    `--attr-min: 5.5; --attr-max: 9.5; --control-value: ${malInput};`
  );
  const eraPairs = $derived(eraReport?.eras || []);
</script>

<section
  aria-labelledby="era-translator-title"
  class="era-translator rounded-3xl border border-indigo-500/35 bg-gradient-to-br from-slate-900/95 via-slate-900 to-indigo-950/35 p-5 sm:p-7 shadow-xl space-y-5"
>
  <div class="flex flex-wrap items-start justify-between gap-3">
    <div class="space-y-1">
      <span class="inline-flex items-center rounded-full border border-indigo-500/35 bg-indigo-500/15 px-2.5 py-0.5 text-[10px] font-mono font-bold uppercase tracking-wider text-indigo-300">
        {isEn ? 'Interactive • Real Decade Means' : 'Интерактив • Реальные средние эпох'}
      </span>
      <h3 id="era-translator-title" class="text-xl font-black text-white">
        {isEn ? 'Era Score Translator' : 'Переводчик оценок между эпохами'}
      </h3>
      <p class="text-xs text-slate-300 max-w-2xl">
        {isEn
          ? 'Because MAL average ratings inflated +1.52 points from the 1960s to 2020s while Bangumi shifted far less, an 8.0 means very different things across eras. Adjust the slider to translate a score using observed AnimeTop decade means.'
          : 'Средний балл MAL вырос на +1.52 с 1960-х до 2020-х, тогда как Bangumi сдвинулся заметно слабее. Подвигайте ползунок, чтобы перевести оценку между эпохами по реальным средним AnimeTop.'}
      </p>
    </div>
    <span class="rounded-xl border border-slate-700 bg-slate-950/80 px-2.5 py-1 text-[11px] font-mono text-slate-400">
      n = {Number(decadeReport?.total_titles || 0).toLocaleString(isEn ? 'en-US' : 'ru-RU')}
    </span>
  </div>

  <div class="grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
    <div class="space-y-1.5">
      <label for="era-src" class="block text-[11px] font-semibold text-slate-300">
        {isEn ? 'From decade' : 'Из десятилетия'}
      </label>
      <select
        id="era-src"
        bind:value={sourceIdx}
        class="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs font-mono text-slate-100 focus:border-indigo-400 focus:outline-none"
      >
        {#each decades as d, idx (d.decade)}
          <option value={idx}>{d.decade} (MAL μ={d.mal_mean.toFixed(2)}, n={d.n})</option>
        {/each}
      </select>
    </div>

    <div class="space-y-1.5">
      <label for="era-tgt" class="block text-[11px] font-semibold text-slate-300">
        {isEn ? 'To decade' : 'В десятилетие'}
      </label>
      <select
        id="era-tgt"
        bind:value={targetIdx}
        class="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs font-mono text-slate-100 focus:border-indigo-400 focus:outline-none"
      >
        {#each decades as d, idx (d.decade)}
          <option value={idx}>{d.decade} (MAL μ={d.mal_mean.toFixed(2)}, n={d.n})</option>
        {/each}
      </select>
    </div>

    <div class="space-y-1">
      <div class="flex items-center justify-between text-[11px]">
        <label for="era-score-slider" class="font-semibold text-slate-300">
          {isEn ? `Score in ${srcRow?.decade}` : `Оценка в ${srcRow?.decade}`}
        </label>
        <output for="era-score-slider" class="font-mono text-sm font-black text-indigo-300">
          {malInput.toFixed(2)}
        </output>
      </div>
      <input
        id="era-score-slider"
        type="range"
        min="5.5"
        max="9.5"
        step="0.05"
        bind:value={malInput}
        aria-valuetext={`${malInput.toFixed(2)} in ${srcRow?.decade}`}
        style={sliderProgressStyle}
        class="era-slider"
      />
    </div>
  </div>

  <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 font-mono">
    <div class="rounded-2xl border border-indigo-500/35 bg-slate-950/80 p-3.5 space-y-1">
      <div class="text-[10px] font-sans uppercase tracking-wider text-slate-400">
        {isEn ? `MAL equivalent (${tgtRow?.decade})` : `Эквивалент MAL (${tgtRow?.decade})`}
      </div>
      <output for="era-src era-tgt era-score-slider" class="block text-2xl font-black text-indigo-200">
        {equivalentMal.toFixed(2)}
      </output>
      <div class="text-[11px] text-slate-400">
        {malShift >= 0 ? '+' : ''}{malShift.toFixed(3)} {isEn ? 'mean shift' : 'сдвиг среднего'}
      </div>
    </div>

    <div class="rounded-2xl border border-emerald-500/35 bg-slate-950/80 p-3.5 space-y-1">
      <div class="text-[10px] font-sans uppercase tracking-wider text-slate-400">
        {isEn ? `Honest CQI lens (${tgtRow?.decade})` : `Линза Honest CQI (${tgtRow?.decade})`}
      </div>
      <output for="era-src era-tgt era-score-slider" class="block text-2xl font-black text-emerald-300">
        {equivalentCqi.toFixed(2)}
      </output>
      <div class="text-[11px] text-slate-400">
        {srcRow?.decade} CQI≈{Math.max(1, Math.min(10, malAtSrc)).toFixed(2)} · Δ={cqiShift >= 0 ? '+' : ''}{cqiShift.toFixed(3)}
      </div>
    </div>

    <div class="rounded-2xl border border-amber-500/35 bg-slate-950/80 p-3.5 space-y-1">
      <div class="text-[10px] font-sans uppercase tracking-wider text-slate-400">
        {isEn ? `Bangumi mean shift (${tgtRow?.decade})` : `Сдвиг Bangumi (${tgtRow?.decade})`}
      </div>
      <output for="era-src era-tgt era-score-slider" class="block text-2xl font-black text-amber-200">
        {equivalentBgm.toFixed(2)}
      </output>
      <div class="text-[11px] text-slate-400">
        {bgmShift >= 0 ? '+' : ''}{bgmShift.toFixed(3)} {isEn ? 'East drift' : 'сдвиг Востока'}
      </div>
    </div>
  </div>

  {#if eraPairs.length > 0}
    <div class="flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] font-mono text-slate-400 pt-1 border-t border-slate-800/80">
      <span class="font-sans text-slate-300 font-semibold">{isEn ? 'Era E−W ρ:' : 'Согласие Восток−Запад ρ:'}</span>
      {#each eraPairs as er (er.era)}
        <span>{er.era}: <strong class="text-slate-200">{er.spearman_east_west.toFixed(3)}</strong></span>
      {/each}
    </div>
  {/if}
</section>

<style>
  .era-translator {
    color-scheme: dark;
  }

  .era-slider {
    --slider-track-size: 0.45rem;
    --slider-thumb-size: 1.15rem;
    --slider-track-radius: 999px;
    --slider-thumb-radius: 50%;
    --slider-track-color: #334155;
    --slider-fill-color: #818cf8;
    --slider-thumb-color: #a5b4fc;
    --slider-direction: to right;
    --slider-progress: calc(
      progress(var(--control-value), var(--attr-min), var(--attr-max)) * 100%
    );

    accent-color: var(--slider-fill-color);
    appearance: none;
    inline-size: 100%;
    block-size: 2.25rem;
    margin: 0;
    padding: 0;
    border: 0;
    background: transparent;
    cursor: pointer;
  }

  @supports not (opacity: progress(1, 0, 100)) {
    .era-slider {
      --slider-progress: calc(
        (var(--control-value) - var(--attr-min)) /
        (var(--attr-max) - var(--attr-min)) * 100%
      );
    }
  }

  .era-slider::-webkit-slider-runnable-track {
    block-size: var(--slider-track-size);
    border: 0;
    border-radius: var(--slider-track-radius);
    background: linear-gradient(
      var(--slider-direction),
      var(--slider-fill-color) var(--slider-progress),
      var(--slider-track-color) var(--slider-progress)
    );
  }

  .era-slider::-webkit-slider-thumb {
    -webkit-appearance: none;
    appearance: none;
    inline-size: var(--slider-thumb-size);
    block-size: var(--slider-thumb-size);
    margin-block-start: calc(
      (var(--slider-track-size) - var(--slider-thumb-size)) / 2
    );
    border: 2px solid #0f172a;
    border-radius: var(--slider-thumb-radius);
    background: var(--slider-thumb-color);
  }

  .era-slider::-moz-range-track {
    block-size: var(--slider-track-size);
    border: 0;
    border-radius: var(--slider-track-radius);
    background: var(--slider-track-color);
  }

  .era-slider::-moz-range-progress {
    block-size: var(--slider-track-size);
    border-radius: var(--slider-track-radius);
    background: var(--slider-fill-color);
  }

  .era-slider::-moz-range-thumb {
    inline-size: var(--slider-thumb-size);
    block-size: var(--slider-thumb-size);
    border: 2px solid #0f172a;
    border-radius: var(--slider-thumb-radius);
    background: var(--slider-thumb-color);
  }

  .era-slider:focus-visible {
    outline: 2px solid var(--slider-fill-color);
    outline-offset: 4px;
    border-radius: 6px;
  }
</style>
