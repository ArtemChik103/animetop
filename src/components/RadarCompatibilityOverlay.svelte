<script>
  let { anime = null, lang = 'en', onClose = null } = $props();
  const isEn = $derived(lang === 'en');

  // User interactive taste priorities (1 to 10 scale)
  let userPlot = $state(9.0);
  let userAnimation = $state(8.5);
  let userSound = $state(8.0);
  let userCharacters = $state(9.0);
  let userPacing = $state(8.0);

  function extractAspectVal(asp, key, baseFallback) {
    const raw = asp?.[key];
    if (raw === null || raw === undefined) return { score: baseFallback, missing: true };
    const val = typeof raw === 'object' ? raw?.score : raw;
    if (val === null || val === undefined || Number.isNaN(Number(val))) {
      return { score: baseFallback, missing: true };
    }
    return { score: Number(val), missing: false };
  }

  let aspectsMeta = $derived.by(() => {
    const asp = anime?.aspects || {};
    const base = Number(anime?.cqi || 8.0);
    return {
      plot: extractAspectVal(asp, 'plot', base),
      animation: extractAspectVal(asp, 'animation', base),
      sound: extractAspectVal(asp, 'sound', base),
      characters: extractAspectVal(asp, 'characters', base),
      pacing: extractAspectVal(asp, 'pacing', base),
    };
  });

  let aspects = $derived({
    plot: aspectsMeta.plot.score,
    animation: aspectsMeta.animation.score,
    sound: aspectsMeta.sound.score,
    characters: aspectsMeta.characters.score,
    pacing: aspectsMeta.pacing.score,
  });

  // Calculate compatibility Match Score: Cosine similarity between user weights and title aspects
  let matchScore = $derived.by(() => {
    const u = [userPlot, userAnimation, userSound, userCharacters, userPacing];
    const a = [aspects.plot, aspects.animation, aspects.sound, aspects.characters, aspects.pacing];

    let dot = 0.0;
    let normU = 0.0;
    let normA = 0.0;
    for (let i = 0; i < 5; i++) {
      dot += u[i] * a[i];
      normU += u[i] ** 2;
      normA += a[i] ** 2;
    }
    const cos = dot / (Math.sqrt(normU) * Math.sqrt(normA) + 1e-6);
    // Scale cosine (typically 0.85..0.99) to human friendly 70..100%
    const score = Math.max(50.0, Math.min(100.0, (cos - 0.70) / 0.30 * 100.0));
    return Math.round(score);
  });

  // Radar geometry
  const size = 300;
  const center = size / 2;
  const radius = center - 40;
  const angles = [
    -Math.PI / 2,                  // Plot (top)
    -Math.PI / 2 + (2 * Math.PI) / 5,  // Animation (top-right)
    -Math.PI / 2 + (4 * Math.PI) / 5,  // Sound (bottom-right)
    -Math.PI / 2 + (6 * Math.PI) / 5,  // Characters (bottom-left)
    -Math.PI / 2 + (8 * Math.PI) / 5,  // Pacing (top-left)
  ];

  function getPoint(angle, val) {
    const r = (val / 10.0) * radius;
    return `${(center + r * Math.cos(angle)).toFixed(1)},${(center + r * Math.sin(angle)).toFixed(1)}`;
  }

  let animePolygon = $derived.by(() => {
    const vals = [aspects.plot, aspects.animation, aspects.sound, aspects.characters, aspects.pacing];
    return vals.map((v, i) => getPoint(angles[i], v)).join(' ');
  });

  let userPolygon = $derived.by(() => {
    const vals = [userPlot, userAnimation, userSound, userCharacters, userPacing];
    return vals.map((v, i) => getPoint(angles[i], v)).join(' ');
  });

  function handleKeydown(e) {
    if (e.key === 'Escape') {
      onClose?.();
    }
  }
</script>

<svelte:window onkeydown={handleKeydown} />

<div class="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-6 bg-slate-950/85 backdrop-blur-md overflow-y-auto">
  <button
    type="button"
    class="fixed inset-0 w-full h-full cursor-default -z-10 bg-transparent border-0"
    onclick={() => onClose?.()}
    aria-label={isEn ? 'Close compatibility radar' : 'Закрыть радар совместимости'}
  ></button>
 <div
    role="dialog"
    aria-modal="true"
    class="relative w-full max-w-4xl max-h-[90vh] overflow-y-auto rounded-3xl border border-indigo-700/60 bg-slate-900 shadow-2xl text-slate-100 flex flex-col p-6 sm:p-8"
  >
 <!-- Close Button -->
 <button
      type="button"
      onclick={onClose}
      aria-label={isEn ? 'Close' : 'Закрыть'}
      class="absolute top-5 right-5 z-10 flex h-9 w-9 items-center justify-center rounded-full bg-slate-800 text-slate-400 hover:bg-slate-700 hover:text-white transition"
    >
 <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" /></svg>
 </button>

 <!-- Header -->
 <div class="border-b border-slate-800 pb-4 mb-6">
 <div class="flex items-center gap-2">
 <span class="rounded bg-indigo-500/20 text-indigo-400 font-mono text-xs font-bold px-2 py-0.5 border border-indigo-500/30">
          5D RADAR
 </span>
 <span class="text-xs text-slate-400">{isEn ? 'Personal taste calibration' : 'Индивидуальная калибровка совпадения'}</span>
 </div>
 <h2 class="text-2xl font-black text-white mt-1">
        {isEn ? `Taste Match: ${anime?.en || 'Selected Title'}` : `Совместимость вкуса: ${anime?.en || 'Выбранный тайтл'}`}
 </h2>
 <p class="text-xs text-slate-400 mt-1">
        {isEn
          ? 'Compare your preference profile (purple) against the title’s 5-axis aspect profile (green).'
          : 'Сравните ваш профиль вкуса (синий) с 5-осевым профилем тайтла (зеленый).'}
 </p>
 </div>

 <div class="grid grid-cols-1 md:grid-cols-2 gap-8 items-center">
 <!-- Radar SVG Chart -->
 <div class="flex flex-col items-center justify-center bg-slate-950 p-4 sm:p-6 rounded-2xl border border-slate-800 relative overflow-hidden">
 <svg viewBox="-40 -12 380 324" class="w-full max-w-[330px] h-auto">
 <!-- Background Concentric Circles -->
          {#each [2, 4, 6, 8, 10] as level}
 <polygon
              points={angles.map(a => getPoint(a, level)).join(' ')}
              fill="none"
              stroke="#1e293b"
              stroke-width="1"
            />
          {/each}

 <!-- Spoke Lines -->
          {#each angles as a}
 <line
              x1={center}
              y1={center}
              x2={(center + radius * Math.cos(a)).toFixed(1)}
              y2={(center + radius * Math.sin(a)).toFixed(1)}
              stroke="#334155"
              stroke-width="1"
            />
          {/each}

 <!-- Anime Profile Polygon (Emerald Fill) -->
 <polygon
            points={animePolygon}
            fill="#10b981"
            fill-opacity="0.25"
            stroke="#10b981"
            stroke-width="2.5"
          />

 <!-- User Preference Polygon (Indigo/Purple Stroke) -->
 <polygon
            points={userPolygon}
            fill="#6366f1"
            fill-opacity="0.30"
            stroke="#818cf8"
            stroke-width="2.5"
            stroke-dasharray="4 2"
          />

 <!-- Axis Labels -->
 <text x={center} y={center - radius - 12} fill="#94a3b8" font-size="11" font-weight="bold" text-anchor="middle">{isEn ? 'Plot' : 'Сюжет'}</text>
 <text x={center + radius + 15} y={center - 35} fill="#94a3b8" font-size="11" font-weight="bold" text-anchor="start">{isEn ? 'Animation' : 'Анимация'}</text>
 <text x={center + radius - 20} y={center + radius + 15} fill="#94a3b8" font-size="11" font-weight="bold" text-anchor="start">{isEn ? 'Sound' : 'Звук'}</text>
 <text x={center - radius + 20} y={center + radius + 15} fill="#94a3b8" font-size="11" font-weight="bold" text-anchor="end">{isEn ? 'Characters' : 'Персонажи'}</text>
 <text x={center - radius - 15} y={center - 35} fill="#94a3b8" font-size="11" font-weight="bold" text-anchor="end">{isEn ? 'Pacing' : 'Темп'}</text>
 </svg>

 <!-- Dynamic Match Badge -->
 <div class="mt-4 flex items-center gap-3">
 <div class="rounded-xl bg-indigo-950/80 border border-indigo-700 px-4 py-2 text-center">
 <div class="text-[10px] uppercase font-bold text-indigo-300">{isEn ? 'Match Score' : 'Индекс совпадения'}</div>
 <div class="text-2xl font-black text-indigo-400 font-mono mt-0.5">{matchScore}%</div>
 </div>
 <div class="text-xs text-slate-300 leading-tight">
            {#if matchScore >= 90}
 <strong class="text-emerald-400">{isEn ? 'Ideal pick' : 'Идеальный выбор'}</strong><br>{isEn ? 'Closely aligns with your priorities.' : 'Тайтл безупречно попадает в ваши приоритеты!'}
            {:else if matchScore >= 80}
 <strong class="text-indigo-300">{isEn ? 'Strong match' : 'Высокая совместимость'}</strong><br>{isEn ? 'Great balance across your key axes.' : 'Отличный баланс ключевых для вас качеств.'}
            {:else}
 <strong class="text-amber-400">{isEn ? 'Distinct profile' : 'Специфический баланс'}</strong><br>{isEn ? 'May surprise you in less expected areas.' : 'Тайтл может удивить в непривычных аспектах.'}
            {/if}
 </div>
 </div>
 </div>

 <!-- User Priority Sliders -->
 <div class="space-y-4 bg-slate-950/60 p-5 rounded-2xl border border-slate-800">
 <h3 class="text-sm font-bold text-white uppercase tracking-wider mb-2">{isEn ? 'Tune your priorities:' : 'Настройте свои приоритеты:'}</h3>

 <div class="space-y-3">
 <div>
 <div class="flex justify-between text-xs font-semibold mb-1">
 <span class="text-slate-300">{isEn ? 'Plot & writing' : 'Сюжет и сценарий'}</span>
 <span class="font-mono text-indigo-400 font-bold">{userPlot.toFixed(1)}</span>
 </div>
 <input type="range" min="5" max="10" step="0.5" bind:value={userPlot} class="w-full accent-indigo-500 cursor-pointer" />
 </div>

 <div>
 <div class="flex justify-between text-xs font-semibold mb-1">
 <span class="text-slate-300">{isEn ? 'Animation & sakuga' : 'Анимация и сакуга'}</span>
 <span class="font-mono text-indigo-400 font-bold">{userAnimation.toFixed(1)}</span>
 </div>
 <input type="range" min="5" max="10" step="0.5" bind:value={userAnimation} class="w-full accent-indigo-500 cursor-pointer" />
 </div>

 <div>
 <div class="flex justify-between text-xs font-semibold mb-1">
 <span class="text-slate-300">{isEn ? 'Sound design & OST' : 'Звуковой дизайн и OST'}</span>
 <span class="font-mono text-indigo-400 font-bold">{userSound.toFixed(1)}</span>
 </div>
 <input type="range" min="5" max="10" step="0.5" bind:value={userSound} class="w-full accent-indigo-500 cursor-pointer" />
 </div>

 <div>
 <div class="flex justify-between text-xs font-semibold mb-1">
 <span class="text-slate-300">{isEn ? 'Character depth' : 'Глубина персонажей'}</span>
 <span class="font-mono text-indigo-400 font-bold">{userCharacters.toFixed(1)}</span>
 </div>
 <input type="range" min="5" max="10" step="0.5" bind:value={userCharacters} class="w-full accent-indigo-500 cursor-pointer" />
 </div>

 <div>
 <div class="flex justify-between text-xs font-semibold mb-1">
 <span class="text-slate-300">{isEn ? 'Rhythm & pacing' : 'Ритм и темп (Пейсинг)'}</span>
 <span class="font-mono text-indigo-400 font-bold">{userPacing.toFixed(1)}</span>
 </div>
 <input type="range" min="5" max="10" step="0.5" bind:value={userPacing} class="w-full accent-indigo-500 cursor-pointer" />
 </div>
 </div>
 </div>
 </div>
 </div>
</div>
