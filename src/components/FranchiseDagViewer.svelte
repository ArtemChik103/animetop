<script>
  import { handleImageError } from '../utils/imageFallback.js';
  import { formatMembers } from '../utils/formatters.js';

  let { animeList = [], selectedAnime = null, lang = 'ru', onClose = null, onSelectAnime = null } = $props();
  const isEn = $derived(lang === 'en');

  function getNodeBadge(member, idx) {
    const nt = (member.sequel_info?.node_type || '').toLowerCase();
    const fmt = (member.format_type || member.category || '').toLowerCase();
    if (nt === 'movie' || fmt.includes('movie')) return isEn ? 'Movie' : 'Фильм';
    if (nt === 'spin_off') return isEn ? 'Spin-off' : 'Спин-офф';
    if (nt === 'special' || fmt.includes('special')) return isEn ? 'Special' : 'Спешл';
    if (member.sequel_info?.season_num) return `S${member.sequel_info.season_num}`;
    return isEn ? `Pt.${idx + 1}` : `Ч.${idx + 1}`;
  }

  // Find all franchise sequels or titles with sequel_info
  let franchises = $derived.by(() => {
    const rootMap = new Map();
    animeList.forEach(a => {
      const root = a.sequel_info?.root_title || a.en;
      if (!rootMap.has(root)) {
        rootMap.set(root, []);
      }
      rootMap.get(root).push(a);
    });

    const list = [];
    rootMap.forEach((members, rootTitle) => {
      // Sort members by depth / season_num
      members.sort((x, y) => (x.sequel_info?.depth || 0) - (y.sequel_info?.depth || 0));
      list.push({
        rootTitle,
        count: members.length,
        hasSequels: members.length > 1 || members.some(m => m.sequel_info?.is_sequel),
        members,
      });
    });

    return list.sort((a, b) => b.count - a.count);
  });

  let activeRootTitle = $state('');

  $effect(() => {
    if (selectedAnime?.sequel_info?.root_title) {
      activeRootTitle = selectedAnime.sequel_info.root_title;
    } else if (franchises.length > 0 && !franchises.some(f => f.rootTitle === activeRootTitle)) {
      activeRootTitle = franchises[0].rootTitle;
    }
  });

  function handleKeydown(e) {
    if (e.key === 'Escape') {
      onClose?.();
    }
  }

  let activeFranchise = $derived.by(() => {
    return franchises.find(f => f.rootTitle === activeRootTitle) || franchises[0];
  });

  let watchOrderMode = $state('release'); // 'release' | 'chronological' | 'canon_no_filler' | 'fast_track'

  let watchOrderPlan = $derived.by(() => {
    if (!activeFranchise || !activeFranchise.members) return null;
    const members = [...activeFranchise.members];

    let sorted = [];
    let explanation = '';

    if (watchOrderMode === 'chronological') {
      sorted = members.sort((a, b) => {
        const isPreA = a.sequel_info?.node_type === 'prequel';
        const isPreB = b.sequel_info?.node_type === 'prequel';
        if (isPreA && !isPreB) return -1;
        if (!isPreA && isPreB) return 1;
        return (a.sequel_info?.depth || 0) - (b.sequel_info?.depth || 0);
      });
      explanation = isEn
        ? 'In-universe chronology: follow events along the story timeline.'
        : 'Хронология вселенной: последовательный просмотр по таймлайну событий мира.';
    } else if (watchOrderMode === 'canon_no_filler') {
      sorted = members.filter(m => m.sequel_info?.node_type !== 'spin_off' && !m.is_filler);
      if (sorted.length === 0) sorted = members;
      sorted.sort((a, b) => (a.sequel_info?.depth || 0) - (b.sequel_info?.depth || 0));
      explanation = isEn
        ? 'Canon path: skips side spin-offs and filler specials.'
        : 'Каноничный путь: исключены побочные спин-оффы и филлерные спецвыпуски.';
    } else if (watchOrderMode === 'fast_track') {
      sorted = members.filter(m => (m.sequel_info?.depth || 0) <= 2 && m.sequel_info?.node_type !== 'spin_off');
      if (sorted.length === 0) sorted = members;
      sorted.sort((a, b) => (a.sequel_info?.depth || 0) - (b.sequel_info?.depth || 0));
      explanation = isEn
        ? 'Newcomer fast-track: core franchise entries only.'
        : 'Экспресс-вход для новичков: фундаментальные ключевые части франшизы.';
    } else {
      // release
      sorted = members.sort((a, b) => (a.sequel_info?.depth || 0) - (b.sequel_info?.depth || 0));
      explanation = isEn
        ? 'Release order: preserves intended director pacing and twists.'
        : 'Порядок премьер: сохраняет режиссерскую интригу и запланированные твисты.';
    }

    const totalEps = sorted.reduce((acc, m) => acc + (m.episodes_total || m.episodes_aired || 12), 0);
    const totalAvailEps = members.reduce((acc, m) => acc + (m.episodes_total || m.episodes_aired || 12), 0);
    const fillerSkipped = Math.max(0, totalAvailEps - totalEps);
    const totalHours = Number((totalEps * 24 / 60).toFixed(1));

    return {
      sorted,
      explanation,
      totalEps,
      totalHours,
      fillerSkipped,
      startingPoint: sorted[0]?.en || activeFranchise.rootTitle,
    };
  });
</script>

<svelte:window onkeydown={handleKeydown} />

<div class="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-6 bg-slate-950/85 backdrop-blur-md overflow-y-auto">
  <button
    type="button"
    class="fixed inset-0 w-full h-full cursor-default -z-10 bg-transparent border-0"
    onclick={() => onClose?.()}
    aria-label={isEn ? 'Close franchise graph' : 'Закрыть граф франшиз'}
  ></button>
 <div
    role="dialog"
    aria-modal="true"
    class="relative w-full max-w-5xl max-h-[90vh] overflow-y-auto rounded-3xl border border-indigo-700/60 bg-slate-900 shadow-2xl text-slate-100 flex flex-col p-6 sm:p-8"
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
 <div class="border-b border-slate-800 pb-5 mb-6">
 <div class="flex items-center gap-2">
 <span class="rounded bg-indigo-500/20 text-indigo-400 font-mono text-xs font-bold px-2 py-0.5 border border-indigo-500/30">
          FRANCHISE GRAPH
 </span>
 <span class="text-xs text-slate-400">{isEn ? 'Sequel survivorship-bias deflation' : 'Дефляция эффекта выжившего у сиквелов'}</span>
 </div>
 <h2 class="text-2xl font-black text-white mt-1">{isEn ? 'Franchise Watch Order & Funnel' : 'Интерактивный граф франшиз сезона'}</h2>
 <p class="text-xs text-slate-400 mt-1">
        {isEn
          ? 'Accounts for sequel depth, root audience retention, and staff continuity.'
          : 'Учитывает глубину сиквела, удержание исходной аудитории и преемственность авторов.'}
 </p>

 <!-- Franchise Selector Tabs -->
 <div class="flex flex-wrap gap-2 mt-4">
        {#each franchises.slice(0, 8) as f}
 <button
            onclick={() => activeRootTitle = f.rootTitle}
            class="rounded-xl px-3 py-1.5 text-xs font-semibold transition border {activeRootTitle === f.rootTitle ? 'bg-indigo-600 text-white border-indigo-500 shadow-lg shadow-indigo-600/30' : 'bg-slate-950 text-slate-400 border-slate-800 hover:text-slate-200'}"
          >
            {f.rootTitle.length > 25 ? f.rootTitle.slice(0, 25) + '...' : f.rootTitle}
 <span class="ml-1 text-[10px] opacity-75 font-mono">({f.count} {isEn ? 'pt.' : 'ч.'})</span>
 </button>
        {/each}
 </div>

 <!-- Watch Order Optimizer Mode Bar -->
      {#if watchOrderPlan}
 <div class="mt-4 rounded-2xl bg-slate-950/90 p-4 border border-indigo-900/40 space-y-3">
 <div class="flex flex-wrap items-center justify-between gap-3">
 <span class="text-xs font-bold text-slate-300">
              {isEn ? 'Watch order:' : 'Порядок просмотра:'}
 </span>
 <div class="flex flex-wrap gap-1.5">
 <button
                onclick={() => watchOrderMode = 'release'}
                class="rounded-lg px-2.5 py-1 text-[11px] font-semibold transition border {watchOrderMode === 'release' ? 'bg-indigo-600 text-white border-indigo-500 shadow' : 'bg-slate-900 text-slate-400 border-slate-800 hover:text-slate-200'}"
              >
                {isEn ? 'Release order' : 'По дате выхода'}
 </button>
 <button
                onclick={() => watchOrderMode = 'chronological'}
                class="rounded-lg px-2.5 py-1 text-[11px] font-semibold transition border {watchOrderMode === 'chronological' ? 'bg-indigo-600 text-white border-indigo-500 shadow' : 'bg-slate-900 text-slate-400 border-slate-800 hover:text-slate-200'}"
              >
                {isEn ? 'Chronological' : 'Хронология мира'}
 </button>
 <button
                onclick={() => watchOrderMode = 'canon_no_filler'}
                class="rounded-lg px-2.5 py-1 text-[11px] font-semibold transition border {watchOrderMode === 'canon_no_filler' ? 'bg-indigo-600 text-white border-indigo-500 shadow' : 'bg-slate-900 text-slate-400 border-slate-800 hover:text-slate-200'}"
              >
                {isEn ? 'Canon (no filler)' : 'Канон без филлеров'}
 </button>
 <button
                onclick={() => watchOrderMode = 'fast_track'}
                class="rounded-lg px-2.5 py-1 text-[11px] font-semibold transition border {watchOrderMode === 'fast_track' ? 'bg-indigo-600 text-white border-indigo-500 shadow' : 'bg-slate-900 text-slate-400 border-slate-800 hover:text-slate-200'}"
              >
                {isEn ? 'Fast track' : 'Экспресс для новичков'}
 </button>
 </div>
 </div>

 <div class="flex flex-wrap items-center justify-between gap-2 text-xs border-t border-slate-800/80 pt-2.5">
 <span class="text-slate-300">{watchOrderPlan.explanation}</span>
 <div class="flex items-center gap-3 font-mono text-[11px] text-slate-400">
 <span>{isEn ? 'Episodes:' : 'Серий:'} <strong class="text-white">{watchOrderPlan.totalEps}</strong></span>
 <span>{isEn ? 'Runtime:' : 'Время:'} <strong class="text-indigo-400">{watchOrderPlan.totalHours} {isEn ? 'hr' : 'ч.'}</strong></span>
              {#if watchOrderPlan.fillerSkipped > 0}
 <span class="text-emerald-400 font-semibold">{isEn ? `Skipped: ${watchOrderPlan.fillerSkipped} ep.` : `Сэкономлено: ${watchOrderPlan.fillerSkipped} филлеров`}</span>
              {/if}
 </div>
 </div>
 </div>
      {/if}
 </div>

 <!-- Active Franchise Tree -->
    {#if activeFranchise}
 <div class="space-y-6">
 <div class="rounded-2xl bg-slate-950/80 p-5 border border-slate-800">
 <div class="text-xs font-bold text-slate-400 uppercase tracking-wider mb-4 flex items-center justify-between">
 <span>{isEn ? 'Root franchise:' : 'Корневая франшиза:'} <strong class="text-white">{activeFranchise.rootTitle}</strong></span>
 <span class="font-mono text-indigo-400 text-xs">{isEn ? 'Nodes:' : 'Всего узлов:'} {activeFranchise.members.length}</span>
 </div>

 <!-- Flowchart Nodes Sequence -->
 <div class="flex flex-col gap-4">
            {#each activeFranchise.members as member, idx}
 <div class="relative flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 p-4 rounded-xl border {member.sequel_info?.is_sequel ? 'border-indigo-800/60 bg-indigo-950/20' : 'border-slate-800 bg-slate-900/80'} transition hover:border-indigo-500">
                    <!-- Node Left Info -->
                    <div class="flex items-center gap-3.5">
                      <div class="flex h-9 min-w-[2.5rem] px-1.5 shrink-0 items-center justify-center rounded-xl bg-slate-800 font-mono text-[11px] font-bold text-indigo-300 border border-slate-700">
                        {getNodeBadge(member, idx)}
                      </div>
                      <img
                        src={member.poster || member.image}
                        alt={member.en}
                        class="h-14 w-11 rounded-lg object-cover border border-slate-700 shrink-0 bg-slate-900"
                        referrerpolicy="no-referrer"
                        onerror={(e) => handleImageError(e, member.en, member.primary_genre, member.studio)}
                      />
                      <div>
                        <div class="flex flex-wrap items-center gap-2">
                          <button type="button" class="text-left text-sm font-bold text-white hover:text-indigo-400 cursor-pointer transition bg-transparent border-0 p-0" onclick={() => onSelectAnime?.(member)}>
                            {member.en}
                          </button>
                          <span class="rounded bg-slate-800 text-[10px] font-mono font-bold px-2 py-0.5 text-slate-300">
                            {isEn ? `Rank #${member.rank}` : `Ранг #${member.rank}`}
                          </span>
                        </div>
                        <div class="text-xs text-slate-400 mt-0.5 flex flex-wrap items-center gap-2">
                          <span>{isEn ? 'Studio:' : 'Студия:'} <strong class="text-slate-300">{member.studio}</strong></span>
                          {#if member.members_str || member.members || member.popularity}
                            <span>•</span>
                            <span>{isEn ? 'Audience:' : 'Аудитория:'} <strong class="text-slate-300 font-mono">{member.members_str || formatMembers(member.members || member.popularity)}</strong></span>
                          {/if}
                        </div>
                      </div>
                    </div>

 <!-- Node Deflation & DAG Metrics -->
 <div class="flex flex-wrap items-center gap-3 sm:text-right">
 <div class="rounded-lg bg-slate-900 p-2 border border-slate-800 text-center sm:text-right">
 <div class="text-[10px] uppercase font-bold text-slate-400">{isEn ? 'Depth' : 'Глубина'}</div>
 <div class="font-mono text-xs font-bold text-slate-300">
                      {isEn ? `Level ${member.sequel_info?.depth ?? idx}` : `Уровень ${member.sequel_info?.depth ?? idx}`}
 </div>
 </div>

 <div class="rounded-lg bg-slate-900 p-2 border border-slate-800 text-center sm:text-right">
 <div class="text-[10px] uppercase font-bold text-slate-400">{isEn ? 'Penalty' : 'Поправка'}</div>
 <div class="font-mono text-xs font-bold {member.sequel_info?.discount > 0 ? 'text-rose-400' : 'text-emerald-400'}">
                      {member.sequel_info?.discount > 0 ? `-${member.sequel_info.discount.toFixed(2)}` : '0.00'}
 </div>
 </div>

 <div class="rounded-lg bg-indigo-950/80 p-2 border border-indigo-700/60 text-center sm:text-right">
 <div class="text-[10px] uppercase font-bold text-indigo-300">{isEn ? 'Final CQI' : 'Итоговый CQI'}</div>
 <div class="font-mono text-sm font-black text-indigo-400">
                      {member.cqi?.toFixed(3)}
 </div>
 </div>

 <button
                    onclick={() => onSelectAnime?.(member)}
                    class="rounded-lg bg-indigo-600/80 px-3 py-2 text-xs font-bold text-white hover:bg-indigo-600 transition cursor-pointer"
                  >
                    {isEn ? 'Details →' : 'Анализ →'}
 </button>
 </div>
 </div>

 <!-- Connecting Line between nodes -->
              {#if idx < activeFranchise.members.length - 1}
 <div class="flex items-center justify-center -my-2">
 <div class="h-6 w-0.5 bg-gradient-to-b from-indigo-500 to-purple-500"></div>
 </div>
              {/if}
            {/each}
 </div>
 </div>

 <!-- DAG Formula Explainer Box -->
 <div class="rounded-2xl bg-indigo-950/30 p-5 border border-indigo-700/50 text-xs text-slate-300 space-y-2">
 <div class="font-bold text-indigo-300 text-sm">
            {isEn ? 'Sequel deflation formula:' : 'Математическая формула дефляции сиквелов:'}
 </div>
 <div class="font-mono text-xs text-indigo-200 bg-slate-950/70 p-3 rounded-xl border border-indigo-800/40">
            B_seq = alpha_eff * ln(1 + d) * (1 - Retention_root) * rho_staff
 </div>
 <p class="text-slate-400 leading-relaxed text-[11px]">
            {isEn
              ? 'Later seasons tend to score higher because casual viewers drop earlier entries. The model adjusts for survivorship bias while respecting staff continuity.'
              : 'Поздние сезоны (например, Re:Zero или Bleach) получают высокие оценки, так как случайные зрители уходят на ранних частях. Модель дефлирует эффект выжившего с учетом преемственности авторов.'}
 </p>
 </div>
 </div>
    {/if}
 </div>
</div>
