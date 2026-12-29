<script>
  import { handleImageError } from '../utils/imageFallback.js';

  let { animeList = [], lang = 'ru', onClose = null, onApplyRanking = null } = $props();
  const isEn = $derived(lang === 'en');

  // 4D Taste vector: [slow_burn, sakuga, trope_fatigue, catharsis]
  let userBelief = $state([0.0, 0.0, 0.0, 0.0]);
  let currentStep = $state(0);
  let isCompleted = $state(false);

  // 3 Dynamic informative comparison pairs reactive to active animeList
  function pickDistinct(predicate, usedIds, fallbackIdx) {
    const found = animeList.find(a => !usedIds.has(a.id) && predicate(a));
    if (found) {
      usedIds.add(found.id);
      return found;
    }
    const fb = animeList.find((a, idx) => idx >= fallbackIdx && !usedIds.has(a.id)) || animeList[fallbackIdx] || animeList[0];
    if (fb) usedIds.add(fb.id);
    return fb;
  }

  let quizPairs = $derived.by(() => {
    const used = new Set();
    const dramaTitle = pickDistinct(a => (a.genres || []).some(g => ['Drama', 'Psychological', 'Thriller'].includes(g)), used, 0);
    const cozyTitle = pickDistinct(a => (a.genres || []).some(g => ['Slice of Life', 'Comedy', 'Iyashikei'].includes(g)), used, 1);
    const sakugaTitle = pickDistinct(a => (a.aspects?.animation || 0) >= (a.aspects?.plot || 0) && (a.genres || []).includes('Action'), used, 2);
    const mysteryTitle = pickDistinct(a => (a.genres || []).some(g => ['Mystery', 'Sci-Fi', 'Suspense'].includes(g)) || (a.aspects?.plot || 0) > (a.aspects?.animation || 0), used, 3);
    const gemTitle = pickDistinct(a => Boolean(a.is_hidden_gem), used, 4);
    const canonTitle = pickDistinct(a => (a.genres || []).includes('Fantasy') && !a.is_hidden_gem, used, 5);

    return [
      {
        question: isEn ? 'Which storytelling tone fits you best?' : 'Какой формат драмы и повествования вам ближе?',
        titleA: dramaTitle,
        titleB: cozyTitle,
        traitA: isEn ? 'Heavy psychological drama & catharsis' : 'Тяжелая психологическая драма и катарсис',
        traitB: isEn ? 'Cozy atmosphere, humor, and calm' : 'Уютная атмосфера, юмор и покой',
        impactA: [0.3, 0.0, 0.2, 0.8],
        impactB: [-0.2, -0.1, 0.4, -0.6],
      },
      {
        question: isEn ? 'What matters most in a standout release?' : 'Что для вас на первом месте в сезонном блокбастере?',
        titleA: sakugaTitle,
        titleB: mysteryTitle,
        traitA: isEn ? 'Spectacular animation, climaxes & action' : 'Зрелищная анимация, кульминации и экшен',
        traitB: isEn ? 'Layered mystery writing & plot twists' : 'Многослойный детективный сценарий и твисты',
        impactA: [-0.3, 0.8, -0.2, 0.2],
        impactB: [0.7, -0.2, 0.5, 0.4],
      },
      {
        question: isEn ? 'How do you feel about familiar genre tropes?' : 'Ваше отношение к жанровым тропам и клише?',
        titleA: gemTitle,
        titleB: canonTitle,
        traitA: isEn ? 'Unique auteur work breaking templates' : 'Уникальный авторский артхаус вне шаблонных рамок',
        traitB: isEn ? 'Well-crafted classic genre formula' : 'Качественно реализованный проверенный канон жанра',
        impactA: [0.4, 0.1, 0.9, 0.3],
        impactB: [-0.1, 0.4, -0.7, 0.0],
      },
    ];
  });

  function handleKeydown(e) {
    if (e.key === 'Escape') {
      onClose?.();
    }
  }

  function handleChoice(chosenImpact) {
    // Bayesian update
    for (let i = 0; i < 4; i++) {
      userBelief[i] += chosenImpact[i] * 0.75;
    }
    if (currentStep < quizPairs.length - 1) {
      currentStep += 1;
    } else {
      isCompleted = true;
    }
  }

  function applyPersonalizedRanking() {
    // Compute personal match score for each title and re-rank
    const personalizedList = animeList.map(item => {
      const feat = item.taste_features || [0, 0, 0, 0];
      let linear = 0.0;
      for (let i = 0; i < 4; i++) {
        linear += userBelief[i] * feat[i];
      }
      const matchProb = 1.0 / (1.0 + Math.exp(-1.5 * linear));
      const matchPct = Math.round(matchProb * 100);
      const personalCqi = Number((0.60 * item.cqi + 0.40 * (5.0 + 5.0 * matchProb)).toFixed(3));
      return {
        ...item,
        personal_match_pct: matchPct,
        personal_cqi: personalCqi,
      };
    });

    // Sort descending by personal CQI
    personalizedList.sort((a, b) => b.personal_cqi - a.personal_cqi);
    onApplyRanking?.(personalizedList);
    onClose?.();
  }
</script>

<svelte:window onkeydown={handleKeydown} />

<div class="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-6 bg-slate-950/85 backdrop-blur-md overflow-y-auto">
  <button
    type="button"
    class="fixed inset-0 w-full h-full cursor-default -z-10 bg-transparent border-0"
    onclick={() => onClose?.()}
    aria-label={isEn ? 'Close taste quiz' : 'Закрыть квиз вкуса'}
  ></button>
 <div
    role="dialog"
    aria-modal="true"
    class="relative w-full max-w-2xl overflow-hidden rounded-3xl border border-indigo-700/60 bg-slate-900 shadow-2xl text-slate-100 flex flex-col p-6 sm:p-8"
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

    {#if !isCompleted}
      <!-- Active Question -->
      {@const curPair = quizPairs[currentStep]}
      <div class="space-y-5">
        <div class="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-3 pr-12">
          <span class="rounded bg-indigo-500/20 text-indigo-400 font-mono text-xs font-bold px-2 py-0.5 border border-indigo-500/30">
            {isEn ? 'TASTE QUIZ' : 'КВИЗ ВКУСОВ'}
          </span>
          <span class="text-xs font-mono text-slate-400 whitespace-nowrap">{isEn ? `Question ${currentStep + 1} of 3` : `Вопрос ${currentStep + 1} из 3`}</span>
        </div>

 <h3 class="text-xl font-black text-white leading-tight">
          {curPair.question}
 </h3>

 <!-- Option Cards -->
 <div class="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
 <!-- Card A -->
 <button
            onclick={() => handleChoice(curPair.impactA)}
            class="flex flex-col items-center p-4 rounded-2xl border border-slate-800 bg-slate-950/70 hover:border-indigo-500 hover:bg-indigo-950/20 text-center transition group cursor-pointer shadow-lg"
          >
            {#if curPair.titleA?.image || curPair.titleA?.poster}
 <img src={curPair.titleA.poster || curPair.titleA.image} alt={curPair.titleA.en} class="h-32 w-24 object-cover rounded-xl border border-slate-700 mb-3 shadow bg-slate-900" referrerpolicy="no-referrer" onerror={(e) => handleImageError(e, curPair.titleA.en, curPair.titleA.primary_genre, curPair.titleA.studio)} />
            {/if}
 <div class="text-sm font-bold text-white group-hover:text-indigo-400 transition">{curPair.titleA?.en || (isEn ? 'Option A' : 'Вариант А')}</div>
 <div class="text-xs text-indigo-300 font-medium mt-1">{curPair.traitA}</div>
 </button>

 <!-- Card B -->
 <button
            onclick={() => handleChoice(curPair.impactB)}
            class="flex flex-col items-center p-4 rounded-2xl border border-slate-800 bg-slate-950/70 hover:border-indigo-500 hover:bg-indigo-950/20 text-center transition group cursor-pointer shadow-lg"
          >
            {#if curPair.titleB?.image || curPair.titleB?.poster}
 <img src={curPair.titleB.poster || curPair.titleB.image} alt={curPair.titleB.en} class="h-32 w-24 object-cover rounded-xl border border-slate-700 mb-3 shadow bg-slate-900" referrerpolicy="no-referrer" onerror={(e) => handleImageError(e, curPair.titleB.en, curPair.titleB.primary_genre, curPair.titleB.studio)} />
            {/if}
 <div class="text-sm font-bold text-white group-hover:text-indigo-400 transition">{curPair.titleB?.en || (isEn ? 'Option B' : 'Вариант Б')}</div>
 <div class="text-xs text-indigo-300 font-medium mt-1">{curPair.traitB}</div>
 </button>
 </div>
 </div>
    {:else}
      <!-- Completed Screen -->
      <div class="text-center space-y-5 py-4">
        <div class="h-14 w-14 mx-auto rounded-full bg-emerald-500/20 border border-emerald-500/40 flex items-center justify-center text-emerald-300">
          <svg class="w-7 h-7" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M5 13l4 4L19 7" />
          </svg>
        </div>
        <h3 class="text-2xl font-black text-white">
          {isEn ? 'Your taste profile is ready!' : 'Ваш профиль вкуса откалиброван!'}
        </h3>
        <p class="text-xs text-slate-300 max-w-md mx-auto leading-relaxed">
          {isEn
            ? 'We calibrated your preferences across slow-burn pacing, animation, trope sensitivity, and drama.'
            : 'Алгоритм определил ваши приоритеты по терпению к экспозиции, сакуге, штампам и драме.'}
        </p>

        <!-- Summary Pills -->
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-xs font-mono max-w-md mx-auto">
          <div class="bg-slate-950 px-3 py-2.5 rounded-xl border border-slate-800 whitespace-nowrap">
            {isEn ? 'Pacing:' : 'Терпение:'} <strong class="text-indigo-400">{userBelief[0] > 0 ? (isEn ? 'Slow burn' : '+Высокое') : (isEn ? 'Fast' : 'Динамичное')}</strong>
          </div>
          <div class="bg-slate-950 px-3 py-2.5 rounded-xl border border-slate-800 whitespace-nowrap">
            {isEn ? 'Animation:' : 'Сакуга:'} <strong class="text-purple-400">{userBelief[1] > 0 ? (isEn ? 'Priority' : '+Приоритет') : (isEn ? 'Standard' : 'Базовый')}</strong>
          </div>
          <div class="bg-slate-950 px-3 py-2.5 rounded-xl border border-slate-800 whitespace-nowrap">
            {isEn ? 'Tropes:' : 'Штампы:'} <strong class="text-emerald-400">{userBelief[2] > 0 ? (isEn ? 'Auteur' : 'Авторский') : (isEn ? 'Canon' : 'Канон')}</strong>
          </div>
          <div class="bg-slate-950 px-3 py-2.5 rounded-xl border border-slate-800 whitespace-nowrap">
            {isEn ? 'Emotion:' : 'Катарсис:'} <strong class="text-rose-400">{userBelief[3] > 0 ? (isEn ? 'Drama' : '+Драма') : (isEn ? 'Light' : 'Лёгкость')}</strong>
          </div>
        </div>

 <button
          onclick={applyPersonalizedRanking}
          class="rounded-xl bg-indigo-600 hover:bg-indigo-500 px-6 py-3 text-sm font-bold text-white shadow-lg shadow-indigo-600/40 transition cursor-pointer"
        >
          {isEn ? 'Apply personalized ranking →' : 'Применить персональный рейтинг сезона →'}
 </button>
 </div>
    {/if}
 </div>
</div>
