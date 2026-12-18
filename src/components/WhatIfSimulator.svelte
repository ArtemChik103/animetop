<script>
  import { handleImageError } from '../utils/imageFallback.js';

  let { animeList = [], onSelectAnime = null } = $props();

  let selectedId = $state(null);

  $effect(() => {
    if (animeList.length > 0 && !animeList.some(a => String(a.id) === String(selectedId))) {
      selectedId = animeList[0].id;
    }
  });

  let selectedAnime = $derived(
    animeList.find(a => String(a.id) === String(selectedId)) || animeList[0] || {}
  );

  // Counterfactual parameter states
  let dropRate = $state(9.0);
  let hasBrigade = $state(false);
  let hasStaffTurnover = $state(false);
  let isSequel = $state(false);
  let hasFinaleCrash = $state(false);

  // Creative Swap Profiles
  const DIRECTOR_OPTIONS = [
    { id: 'original', name: 'Исходный режиссер' },
    { id: 'Satoshi Kon', name: 'Сатоси Кон (Психологический сюрреализм +0.32)', bonus: 0.32 },
    { id: 'Shinichiro Watanabe', name: 'Синъитиро Ватанабэ (Джаз, стиль +0.38)', bonus: 0.38 },
    { id: 'Masaaki Yuasa', name: 'Масааки Юаса (Авангардная сакуга +0.30)', bonus: 0.30 },
    { id: 'Tetsuro Araki', name: 'Тэцуро Араки (Экшен, темп +0.28)', bonus: 0.28 },
    { id: 'Akiyuki Shinbo', name: 'Акиюки Симбо (Shaft-стиль +0.26)', bonus: 0.26 },
    { id: 'Naoko Yamada', name: 'Наоко Ямада (Эмоциональная глубина +0.40)', bonus: 0.40 },
  ];

  const STUDIO_OPTIONS = [
    { id: 'original', name: 'Исходная студия' },
    { id: 'Kyoto Animation', name: 'Kyoto Animation (Эталонная сакуга, без кранча +0.36)', bonus: 0.36 },
    { id: 'Ufotable', name: 'Ufotable (3D-композитинг, VFX +0.38)', bonus: 0.38 },
    { id: 'MAPPA', name: 'MAPPA (Кинематографичность, риск кранча +0.22)', bonus: 0.22 },
    { id: 'Bones', name: 'Bones (Боевая анимация +0.30)', bonus: 0.30 },
    { id: 'Wit Studio', name: 'Wit Studio (Живописные фоны +0.28)', bonus: 0.28 },
  ];

  const COMPOSER_OPTIONS = [
    { id: 'original', name: 'Исходный композитор' },
    { id: 'Hiroyuki Sawano', name: 'Хироюки Савано (Эпический хор +0.18)', bonus: 0.18 },
    { id: 'Yoko Kanno', name: 'Йоко Канно (Мультижанровый шедевр +0.22)', bonus: 0.22 },
    { id: 'Yuki Kajiura', name: 'Юки Кадзиура (Мистическое темное фэнтези +0.17)', bonus: 0.17 },
    { id: 'Kensuke Ushio', name: 'Кэнсукэ Усио (Электронный эмбиент и драйв +0.20)', bonus: 0.20 },
  ];

  let selectedDirector = $state('original');
  let selectedStudio = $state('original');
  let selectedComposer = $state('original');

  // Sync initial values when anime changes
  $effect(() => {
    if (selectedAnime && selectedAnime.id) {
      dropRate = selectedAnime.retention?.drop_rate ?? 9.0;
      hasBrigade = Boolean(selectedAnime.bimodality?.review_bombing || (selectedAnime.brigade_restoration > 0));
      hasStaffTurnover = Boolean(selectedAnime.staff_turnover?.risk_level === 'RED' || selectedAnime.staff_turnover?.risk_level === 'AMBER');
      isSequel = Boolean(selectedAnime.sequel_info?.is_sequel);
      hasFinaleCrash = Boolean(selectedAnime.episodic?.has_crash_penalty);
      selectedDirector = 'original';
      selectedStudio = 'original';
      selectedComposer = 'original';
    }
  });

  let originalCqi = $derived(selectedAnime.cqi || 7.50);

  // Pure counterfactual delta computation: guarantees 0.00 delta at baseline
  let simulatedCqi = $derived.by(() => {
    if (!selectedAnime || selectedAnime.cqi === undefined) return 7.50;

    const baseCqi = selectedAnime.cqi;
    let delta = 0.0;

    // 1. Drop rate variation from baseline
    const origDrop = selectedAnime.retention?.drop_rate ?? 10.0;
    const origPen = Math.max(0.0, (origDrop / 100.0) - 0.10) * 1.25;
    const newPen = Math.max(0.0, (dropRate / 100.0) - 0.10) * 1.25;
    delta += (origPen - newPen);

    // 2. Fandom brigade review-bombing filter
    const origBrigade = Boolean(selectedAnime.bimodality?.review_bombing || (selectedAnime.brigade_restoration > 0));
    if (hasBrigade && !origBrigade) {
      delta += 0.28;
    } else if (!hasBrigade && origBrigade) {
      delta -= (selectedAnime.brigade_restoration || 0.28);
    }

    // 3. Staff turnover
    const origTurnover = Boolean(selectedAnime.staff_turnover?.risk_level === 'RED' || selectedAnime.staff_turnover?.risk_level === 'AMBER');
    if (hasStaffTurnover && !origTurnover) {
      delta -= 0.25;
    } else if (!hasStaffTurnover && origTurnover) {
      delta += (selectedAnime.staff_turnover?.predicted_quality_drop || 0.25);
    }

    // 4. Sequel discount
    const origSequel = Boolean(selectedAnime.sequel_info?.is_sequel);
    const seqDiscount = selectedAnime.sequel_info?.discount || 0.16;
    if (!isSequel && origSequel) {
      delta += seqDiscount;
    } else if (isSequel && !origSequel) {
      delta -= seqDiscount;
    }

    // 5. Finale crash
    const origCrash = Boolean(selectedAnime.episodic?.has_crash_penalty);
    const crashPen = selectedAnime.episodic?.crash_penalty || 0.35;
    if (hasFinaleCrash && !origCrash) {
      delta -= crashPen;
    } else if (!hasFinaleCrash && origCrash) {
      delta += crashPen;
    }

    // 6. Director swap
    if (selectedDirector !== 'original') {
      const dir = DIRECTOR_OPTIONS.find(d => d.id === selectedDirector);
      if (dir) delta += dir.bonus;
    }

    // 7. Studio swap
    if (selectedStudio !== 'original') {
      const st = STUDIO_OPTIONS.find(s => s.id === selectedStudio);
      if (st) delta += st.bonus;
    }

    // 8. Composer swap
    if (selectedComposer !== 'original') {
      const cp = COMPOSER_OPTIONS.find(c => c.id === selectedComposer);
      if (cp) delta += cp.bonus;
    }

    const simScore = Math.max(1.0, Math.min(10.0, baseCqi + delta));
    return Number(simScore.toFixed(3));
  });

  let cqiDelta = $derived(Number((simulatedCqi - originalCqi).toFixed(3)));

  // Simulated rank in dataset
  let simulatedRank = $derived.by(() => {
    const scores = animeList.map(a => (String(a.id) === String(selectedAnime?.id) ? simulatedCqi : (a.cqi || 7.0)));
    scores.sort((a, b) => b - a);
    return scores.indexOf(simulatedCqi) + 1;
  });

  let originalRank = $derived(selectedAnime?.rank || 1);
  let rankDiff = $derived(originalRank - simulatedRank); // Positive = improved rank

  let simulatedAspects = $derived.by(() => {
    const aspects = { ...(selectedAnime?.aspects || { plot: 8.0, animation: 8.0, sound: 8.0, characters: 8.0, pacing: 8.0 }) };
    if (selectedDirector !== 'original') {
      if (selectedDirector === 'Satoshi Kon') { aspects.plot += 0.55; aspects.animation += 0.35; aspects.characters += 0.45; }
      else if (selectedDirector === 'Shinichiro Watanabe') { aspects.sound += 0.85; aspects.animation += 0.45; aspects.pacing += 0.30; }
      else if (selectedDirector === 'Masaaki Yuasa') { aspects.animation += 0.70; aspects.characters += 0.40; }
      else if (selectedDirector === 'Tetsuro Araki') { aspects.animation += 0.60; aspects.pacing += 0.50; }
      else if (selectedDirector === 'Akiyuki Shinbo') { aspects.animation += 0.55; aspects.characters += 0.45; }
      else if (selectedDirector === 'Naoko Yamada') { aspects.characters += 0.75; aspects.animation += 0.70; aspects.sound += 0.45; }
    }
    if (selectedStudio !== 'original') {
      if (selectedStudio === 'Kyoto Animation') { aspects.animation += 0.75; aspects.characters += 0.50; }
      else if (selectedStudio === 'Ufotable') { aspects.animation += 0.85; aspects.sound += 0.50; }
      else if (selectedStudio === 'MAPPA') { aspects.animation += 0.55; aspects.pacing += 0.35; }
      else if (selectedStudio === 'Bones') { aspects.animation += 0.65; aspects.characters += 0.35; }
      else if (selectedStudio === 'Wit Studio') { aspects.animation += 0.60; aspects.sound += 0.35; }
    }
    if (selectedComposer !== 'original') {
      if (selectedComposer === 'Hiroyuki Sawano') aspects.sound += 0.80;
      else if (selectedComposer === 'Yoko Kanno') aspects.sound += 0.90;
      else if (selectedComposer === 'Yuki Kajiura') aspects.sound += 0.80;
      else if (selectedComposer === 'Kensuke Ushio') aspects.sound += 0.85;
    }
    for (const k of Object.keys(aspects)) {
      aspects[k] = Math.min(10.0, Number(aspects[k].toFixed(2)));
    }
    return aspects;
  });
</script>

<div class="rounded-2xl border border-indigo-900/50 bg-slate-900/90 p-6 shadow-2xl backdrop-blur-md">
 <div class="mb-6 flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-5">
 <div>
 <div class="flex items-center gap-2.5">
 <div class="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-500/20 text-indigo-400 border border-indigo-500/30">
 <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z" /></svg>
 </div>
 <h2 class="text-xl font-bold text-white tracking-tight">Контрфактуальный симулятор («What-If» режим)</h2>
 </div>
 <p class="text-xs text-slate-400 mt-1">
        Проверяйте сценарии изменения дроп-рейта, смены режиссера, ревью-бомбинга и провала финала.
 </p>
 </div>

 <!-- Title Selector -->
 <div class="w-full sm:w-72">
 <label for="title-select" class="block text-[11px] font-semibold text-slate-400 uppercase tracking-wider mb-1.5">Выберите тайтл для аудита</label>
 <select
        id="title-select"
        bind:value={selectedId}
        class="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs font-medium text-slate-200 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
      >
        {#each animeList as item}
 <option value={item.id}>#{item.rank} {item.en || item.title}</option>
        {/each}
 </select>
 </div>
 </div>

 <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
 <!-- Sliders and Toggles -->
 <div class="lg:col-span-7 space-y-5">
 <!-- Drop rate slider -->
 <div class="rounded-xl border border-slate-800 bg-slate-950/60 p-4">
 <div class="flex items-center justify-between mb-2">
 <label for="drop-rate-slider" class="text-xs font-semibold text-slate-200">
            Дроп-рейт аудитории (Drop-off rate):
 </label>
 <span class="font-mono text-xs font-bold text-indigo-400 bg-indigo-950/60 border border-indigo-800/60 px-2 py-0.5 rounded">
            {dropRate}%
 </span>
 </div>
 <input
          id="drop-rate-slider"
          type="range"
          min="0"
          max="40"
          step="0.5"
          bind:value={dropRate}
          class="w-full h-2 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-indigo-500"
        />
 <div class="flex justify-between text-[10px] text-slate-500 mt-1 font-mono">
 <span>0% (идеал)</span>
 <span>10% (порог без штрафа)</span>
 <span>40% (массовый дроп)</span>
 </div>
 </div>

 <!-- Toggles Grid -->
 <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
 <!-- Fandom war brigade toggle -->
 <label class="flex items-start gap-3 rounded-xl border border-slate-800 bg-slate-950/60 p-3.5 cursor-pointer hover:border-slate-700 transition">
 <input type="checkbox" bind:checked={hasBrigade} class="mt-0.5 rounded border-slate-700 bg-slate-900 text-indigo-500 focus:ring-indigo-500 focus:ring-offset-0" />
 <div>
 <div class="text-xs font-semibold text-slate-200">Фандомная атака (Ревью-бомбинг)</div>
 <div class="text-[11px] text-slate-400 mt-0.5">Фильтрация ревью-бомбинга через Signed Graph (+0.28)</div>
 </div>
 </label>

 <!-- Staff turnover collapse toggle -->
 <label class="flex items-start gap-3 rounded-xl border border-slate-800 bg-slate-950/60 p-3.5 cursor-pointer hover:border-slate-700 transition">
 <input type="checkbox" bind:checked={hasStaffTurnover} class="mt-0.5 rounded border-slate-700 bg-slate-900 text-rose-500 focus:ring-rose-500 focus:ring-offset-0" />
 <div>
 <div class="text-xs font-semibold text-slate-200">Смена ведущего режиссера</div>
 <div class="text-[11px] text-slate-400 mt-0.5">Штраф за срыв преемственности состава (-0.25)</div>
 </div>
 </label>

 <!-- Sequel bias deflation toggle -->
 <label class="flex items-start gap-3 rounded-xl border border-slate-800 bg-slate-950/60 p-3.5 cursor-pointer hover:border-slate-700 transition">
 <input type="checkbox" bind:checked={isSequel} class="mt-0.5 rounded border-slate-700 bg-slate-900 text-indigo-500 focus:ring-indigo-500 focus:ring-offset-0" />
 <div>
 <div class="text-xs font-semibold text-slate-200">Франшизный сиквел (Sequel Bias)</div>
 <div class="text-[11px] text-slate-400 mt-0.5">Применить дефляцию эффекта выжившего</div>
 </div>
 </label>

 <!-- Finale crash toggle -->
 <label class="flex items-start gap-3 rounded-xl border border-slate-800 bg-slate-950/60 p-3.5 cursor-pointer hover:border-slate-700 transition">
 <input type="checkbox" bind:checked={hasFinaleCrash} class="mt-0.5 rounded border-slate-700 bg-slate-900 text-rose-500 focus:ring-rose-500 focus:ring-offset-0" />
 <div>
 <div class="text-xs font-semibold text-slate-200">Провал финала (PELT Crash)</div>
 <div class="text-[11px] text-slate-400 mt-0.5">Резкое падение качества в кульминации (-0.35)</div>
 </div>
 </label>
 </div>

 <!-- What-If Director & Studio Swap Section -->
 <div class="rounded-xl border border-indigo-900/60 bg-slate-950/70 p-4 space-y-3">
 <div class="flex items-center gap-2">
 <span class="rounded bg-indigo-500/20 text-indigo-300 font-mono text-[10px] font-bold px-2 py-0.5 border border-indigo-500/30">
            CREATIVE TALENT SWAP
 </span>
 <span class="text-xs font-bold text-white">Замена режиссера или студии</span>
 </div>

 <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
 <!-- Director Swap -->
 <div>
 <label for="swap-director" class="block text-[11px] font-semibold text-slate-400 mb-1">Режиссер:</label>
 <select
              id="swap-director"
              bind:value={selectedDirector}
              class="w-full rounded-lg border border-slate-700 bg-slate-900 px-2 py-1.5 text-xs text-slate-200 focus:border-indigo-500 focus:outline-none"
            >
              {#each DIRECTOR_OPTIONS as opt}
 <option value={opt.id}>{opt.name}</option>
              {/each}
 </select>
 </div>

 <!-- Studio Swap -->
 <div>
 <label for="swap-studio" class="block text-[11px] font-semibold text-slate-400 mb-1">Студия:</label>
 <select
              id="swap-studio"
              bind:value={selectedStudio}
              class="w-full rounded-lg border border-slate-700 bg-slate-900 px-2 py-1.5 text-xs text-slate-200 focus:border-indigo-500 focus:outline-none"
            >
              {#each STUDIO_OPTIONS as opt}
 <option value={opt.id}>{opt.name}</option>
              {/each}
 </select>
 </div>

 <!-- Composer Swap -->
 <div>
 <label for="swap-composer" class="block text-[11px] font-semibold text-slate-400 mb-1">Композитор:</label>
 <select
              id="swap-composer"
              bind:value={selectedComposer}
              class="w-full rounded-lg border border-slate-700 bg-slate-900 px-2 py-1.5 text-xs text-slate-200 focus:border-indigo-500 focus:outline-none"
            >
              {#each COMPOSER_OPTIONS as opt}
 <option value={opt.id}>{opt.name}</option>
              {/each}
 </select>
 </div>
 </div>

 <!-- Active Swap Badge -->
        {#if selectedDirector !== 'original' || selectedStudio !== 'original' || selectedComposer !== 'original'}
 <div class="text-[11px] text-indigo-300 bg-indigo-950/40 p-2.5 rounded-lg border border-indigo-800/40 flex items-center justify-between">
 <span>Симулированные аспекты: Сюжет {simulatedAspects.plot} • Анимация {simulatedAspects.animation} • Звук {simulatedAspects.sound} • Персонажи {simulatedAspects.characters}</span>
 </div>
        {/if}
 </div>

 <!-- Action reset -->
 <div class="flex justify-end gap-3 pt-2">
 <button
          onclick={() => {
            if (selectedAnime && selectedAnime.id) {
              dropRate = selectedAnime.retention?.drop_rate ?? 9.0;
              hasBrigade = Boolean(selectedAnime.bimodality?.review_bombing || (selectedAnime.brigade_restoration > 0));
              hasStaffTurnover = Boolean(selectedAnime.staff_turnover?.risk_level === 'RED' || selectedAnime.staff_turnover?.risk_level === 'AMBER');
              isSequel = Boolean(selectedAnime.sequel_info?.is_sequel);
              hasFinaleCrash = Boolean(selectedAnime.episodic?.has_crash_penalty);
              selectedDirector = 'original';
              selectedStudio = 'original';
              selectedComposer = 'original';
            }
          }}
          class="rounded-lg border border-slate-700 bg-slate-800/80 px-3 py-1.5 text-xs text-slate-300 hover:bg-slate-700 transition"
        >
          Сбросить к исходным
 </button>
 </div>
 </div>

 <!-- Live Simulation Result Cards -->
 <div class="lg:col-span-5 flex flex-col justify-between rounded-xl border border-slate-800 bg-slate-950/90 p-5">
 <div>
 <div class="flex items-center gap-3 mb-4">
          {#if selectedAnime.image || selectedAnime.poster}
 <img src={selectedAnime.poster || selectedAnime.image} alt={selectedAnime.en} class="w-14 h-20 rounded-md object-cover border border-slate-700 bg-slate-900" referrerpolicy="no-referrer" onerror={(e) => handleImageError(e, selectedAnime.en, selectedAnime.primary_genre, selectedAnime.studio)} />
          {/if}
 <div>
 <div class="text-xs text-indigo-400 font-semibold">{selectedAnime.studio} • {selectedAnime.category || 'TV'}</div>
 <h4 class="text-sm font-bold text-white line-clamp-2">{selectedAnime.en}</h4>
 <div class="text-xs text-slate-400 mt-0.5">MAL: {selectedAnime.mal_score}</div>
 </div>
 </div>

 <!-- Score Comparison Grid -->
 <div class="grid grid-cols-2 gap-3 my-4">
 <div class="rounded-lg border border-slate-800 bg-slate-900/60 p-3 text-center">
 <div class="text-[11px] text-slate-400 font-medium">Исходный CQI</div>
 <div class="text-2xl font-black text-slate-200 mt-1">{originalCqi.toFixed(3)}</div>
 <div class="text-[11px] text-slate-400 mt-0.5">Ранг #{originalRank}</div>
 </div>

 <div class="rounded-lg border border-indigo-700/60 bg-indigo-950/40 p-3 text-center">
 <div class="text-[11px] text-indigo-300 font-medium">Симулированный CQI</div>
 <div class="text-2xl font-black text-indigo-400 mt-1">{simulatedCqi.toFixed(3)}</div>
 <div class="text-[11px] font-semibold text-indigo-300 mt-0.5">Ранг #{simulatedRank}</div>
 </div>
 </div>

 <!-- Difference summary banner -->
 <div class="rounded-lg p-3 text-center border {cqiDelta > 0 ? 'bg-emerald-950/40 border-emerald-800/60 text-emerald-300' : cqiDelta < 0 ? 'bg-rose-950/40 border-rose-800/60 text-rose-300' : 'bg-slate-900 border-slate-800 text-slate-400'}">
 <div class="text-sm font-bold flex items-center justify-center gap-2">
 <span>Изменение оценки: {cqiDelta >= 0 ? '+' : ''}{cqiDelta.toFixed(3)}</span>
 <span>•</span>
 <span>Позиция: {rankDiff > 0 ? `+${rankDiff} (вверх)` : rankDiff < 0 ? `${rankDiff} (вниз)` : 'без изменений'}</span>
 </div>
 </div>
 </div>

 <div class="mt-4 pt-3 border-t border-slate-800/80 text-[11px] text-slate-400 flex items-center justify-between">
 <span>Математическое ядро: Honest CQI</span>
 <button
          onclick={() => onSelectAnime && onSelectAnime(selectedAnime)}
          class="text-indigo-400 hover:text-indigo-300 font-medium underline"
        >
          Открыть карточку тайтла →
 </button>
 </div>
 </div>
 </div>
</div>
