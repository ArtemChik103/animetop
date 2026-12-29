<script>
  import { cleanBadgeText } from '../utils/formatters.js';

  let { animeList = [], lang = 'ru', onSelectAnime = null } = $props();
  const isEn = $derived(lang === 'en');

  let activeCluster = $state('all');
  let hoveredNode = $state(null);
  let show3dDepth = $state(true);

  const clusters = $derived([
    { id: 'all', name: isEn ? 'All clusters' : 'Все кластеры', color: '#cbd5e1' },
    { id: 'auteur_classics', name: isEn ? 'Auteur hits' : 'Авторские хиты', color: '#8b5cf6' },
    { id: 'hype_blockbusters', name: isEn ? 'Mainstream hits' : 'Мейнстрим-блокбастеры', color: '#f97316' },
    { id: 'hidden_gems', name: isEn ? 'Hidden gems' : 'Нишевые самородки', color: '#10b981' },
    { id: 'polarized_battleground', name: isEn ? 'Polarized' : 'Поляризованные тайтлы', color: '#ef4444' },
    { id: 'evergreen_comfort', name: isEn ? 'Evergreen' : 'Стабильная классика', color: '#06b6d4' }
  ]);

  let bounds = $derived.by(() => {
    if (!animeList.length) return { xMin: -80, xMax: 80, yMin: -80, yMax: 80 };
    let xMin = Infinity;
    let xMax = -Infinity;
    let yMin = Infinity;
    let yMax = -Infinity;
    for (const a of animeList) {
      const tx = Number(a.topology?.x ?? 0);
      const ty = Number(a.topology?.y ?? 0);
      if (tx < xMin) xMin = tx;
      if (tx > xMax) xMax = tx;
      if (ty < yMin) yMin = ty;
      if (ty > yMax) yMax = ty;
    }
    const padX = Math.max(8, (xMax - xMin) * 0.12);
    const padY = Math.max(8, (yMax - yMin) * 0.12);
    return {
      xMin: xMin - padX,
      xMax: xMax + padX,
      yMin: yMin - padY,
      yMax: yMax + padY,
    };
  });

  const CLUSTER_LABELS_EN = {
    auteur_classics: 'Auteur Masterpieces',
    hype_blockbusters: 'Mainstream Blockbusters',
    hidden_gems: 'Hidden Gems',
    polarized_battleground: 'Polarized Titles',
    evergreen_comfort: 'Evergreen Classics',
  };

  function clusterLabel(cid, fallback) {
    if (isEn) return CLUSTER_LABELS_EN[cid] || 'Evergreen Classics';
    return cleanBadgeText(fallback || 'Классика');
  }

  let nodes = $derived.by(() => {
    const { xMin, xMax, yMin, yMax } = bounds;
    const xSpan = Math.max(1, xMax - xMin);
    const ySpan = Math.max(1, yMax - yMin);

    return animeList.map(a => {
      const topo = a.topology || { x: 0, y: 0, z: 0, cluster_id: 'evergreen_comfort' };
      const cx = ((Number(topo.x ?? 0) - xMin) / xSpan) * 650 + 75;
      const cy = ((Number(topo.y ?? 0) - yMin) / ySpan) * 460 + 70;
      const zScale = show3dDepth ? (0.78 + ((Number(topo.z ?? 0) + 80) / 160) * 0.45) : 1.0;
      const baseRadius = 6 + Math.max(0, ((a.cqi || 7.5) - 7.0) * 3.8);
      const r = baseRadius * zScale;

      return {
        item: a,
        id: a.id,
        rank: a.rank,
        en: a.en,
        title: a.title,
        studio: a.studio,
        primary_genre: a.primary_genre,
        cqi: a.cqi,
        mal_score: a.mal_score,
        cx,
        cy,
        r,
        z: topo.z,
        cluster_id: topo.cluster_id || 'evergreen_comfort',
        cluster_name: clusterLabel(topo.cluster_id || 'evergreen_comfort', topo.cluster_name),
        cluster_color: topo.cluster_color || '#06b6d4'
      };
    });
  });

  let filteredNodes = $derived(
    activeCluster === 'all' ? nodes : nodes.filter(n => n.cluster_id === activeCluster)
  );
</script>

<div class="rounded-2xl border border-slate-800 bg-slate-900/90 p-5 sm:p-6 shadow-2xl backdrop-blur-md">
  <div class="mb-5 flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-4">
    <div>
      <div class="flex items-center gap-2.5">
        <div class="flex h-8 w-8 items-center justify-center rounded-lg bg-purple-500/20 text-purple-400 border border-purple-500/30">
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 20l-5.447-2.724A1 1 0 013 16.382V5.618a1 1 0 011.447-.894L9 7m0 13l6-3m-6 3V7m6 10l4.553 2.276A1 1 0 0021 18.382V7.618a1 1 0 00-.553-.894L15 4m0 13V4m0 0L9 7" /></svg>
        </div>
        <h2 class="text-lg sm:text-xl font-bold text-white tracking-tight">{isEn ? '2D/3D Topological Season Map (Latent Space)' : '2D/3D Топологическая карта сезона (Латентное пространство)'}</h2>
      </div>
      <p class="text-xs text-slate-400 mt-1">
        {isEn ? 'MDS / UMAP projection across aspects, retention, CRI, dispersion, and drift.' : 'Проекция MDS / UMAP по аспектам, удержанию, CRI, сигме и дрейфу. Автоматическое масштабирование осей.'}
      </p>
    </div>

    <!-- 3D Depth Toggle -->
    <div class="flex items-center gap-3">
      <button
        type="button"
        onclick={() => show3dDepth = !show3dDepth}
        class="flex items-center gap-2 rounded-lg border px-3 py-1.5 text-xs font-medium transition cursor-pointer {show3dDepth ? 'border-purple-500 bg-purple-500/20 text-purple-300' : 'border-slate-700 bg-slate-800 text-slate-400'}"
      >
        <span>{isEn ? '3D depth (Z-axis)' : '3D глубина (Z-ось)'}</span>
        <span class="inline-block h-2 w-2 rounded-full {show3dDepth ? 'bg-purple-400' : 'bg-slate-500'}"></span>
      </button>
    </div>
  </div>

  <!-- Cluster Filter Pills -->
  <div class="mb-4 flex flex-wrap gap-2">
    {#each clusters as c}
      <button
        type="button"
        onclick={() => activeCluster = c.id}
        class="flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold transition cursor-pointer {activeCluster === c.id ? 'border-white/30 bg-slate-800 text-white shadow' : 'border-slate-800/80 bg-slate-950/40 text-slate-400 hover:text-slate-200'}"
      >
        <span class="inline-block h-2.5 w-2.5 rounded-full" style="background-color: {c.color}"></span>
        <span>{c.name}</span>
      </button>
    {/each}
  </div>

  <!-- Interactive SVG Canvas -->
  <div class="relative w-full rounded-xl border border-slate-800 bg-[#070b12] overflow-hidden">
    <svg class="w-full h-[460px] sm:h-[520px]" viewBox="0 0 800 600" preserveAspectRatio="xMidYMid meet">
      <defs>
        <radialGradient id="map-glow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stop-color="#4f46e5" stop-opacity="0.08" />
          <stop offset="100%" stop-color="#070b12" stop-opacity="0" />
        </radialGradient>
      </defs>

      <!-- Ambient Glow -->
      <rect width="800" height="600" fill="url(#map-glow)" />

      <!-- Coordinate Grid -->
      <g stroke="#1e293b" stroke-width="0.75" stroke-dasharray="3 3">
        <line x1="60" y1="300" x2="740" y2="300" />
        <line x1="400" y1="55" x2="400" y2="545" />
        <circle cx="400" cy="300" r="170" fill="none" stroke="#1e293b" stroke-width="0.75" />
      </g>

      <!-- Quadrant Labels -->
      <text x="735" y="292" text-anchor="end" fill="#64748b" font-size="10" font-family="monospace">{isEn ? 'Masterpieces →' : 'Шедевры →'}</text>
      <text x="408" y="68" fill="#64748b" font-size="10" font-family="monospace">{isEn ? '↑ Hype backlash' : '↑ Хлыст хайпа'}</text>
      <text x="65" y="292" fill="#64748b" font-size="10" font-family="monospace">{isEn ? '← Polarized' : '← Поляризация'}</text>
      <text x="408" y="542" fill="#64748b" font-size="10" font-family="monospace">{isEn ? '↓ Niche / Gems' : '↓ Ниша / Самородки'}</text>

      <!-- Nodes -->
      {#each filteredNodes as node (node.id)}
        <g
          role="button"
          tabindex="0"
          aria-label={node.en}
          class="cursor-pointer transition duration-200"
          onmouseenter={() => hoveredNode = node}
          onmouseleave={() => hoveredNode = null}
          onclick={() => onSelectAnime && onSelectAnime(node.item)}
          onkeydown={(e) => (e.key === 'Enter' || e.key === ' ') && (e.preventDefault(), onSelectAnime && onSelectAnime(node.item))}
        >
          {#if hoveredNode?.id === node.id}
            <circle
              cx={node.cx}
              cy={node.cy}
              r={node.r + 7}
              fill="none"
              stroke={node.cluster_color}
              stroke-width="2"
              class="opacity-80"
            />
          {/if}

          <circle
            cx={node.cx}
            cy={node.cy}
            r={node.r}
            fill={node.cluster_color}
            fill-opacity={hoveredNode?.id === node.id ? "1.0" : "0.78"}
            stroke="#ffffff"
            stroke-width={hoveredNode?.id === node.id ? "2.5" : "1"}
          />

          <text
            x={node.cx}
            y={node.cy + 3.5}
            text-anchor="middle"
            fill="#ffffff"
            font-size={node.r > 13 ? "9.5" : "8"}
            font-weight="bold"
            font-family="monospace"
            pointer-events="none"
          >
            #{node.rank}
          </text>
        </g>
      {/each}
    </svg>

    <!-- Hover Info Card (clamped horizontally inside canvas) -->
    {#if hoveredNode}
      {@const clampedLeft = Math.min(78, Math.max(22, (hoveredNode.cx / 800) * 100))}
      {@const topPct = (hoveredNode.cy / 600) * 100}
      <div
        class="absolute z-20 pointer-events-none rounded-xl border border-slate-700 bg-slate-950/95 p-3.5 shadow-2xl backdrop-blur-md w-64 text-left transition-all"
        style="left: {clampedLeft.toFixed(1)}%; top: {topPct.toFixed(1)}%; transform: translate(-50%, {hoveredNode.cy > 320 ? '-112%' : '14%'});"
      >
        <div class="flex items-center gap-2 mb-1.5">
          <span class="inline-block h-2 w-2 rounded-full shrink-0" style="background-color: {hoveredNode.cluster_color}"></span>
          <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400 truncate">{hoveredNode.cluster_name}</span>
        </div>
        <div class="text-xs font-bold text-white line-clamp-1">
          #{hoveredNode.rank} {hoveredNode.en || hoveredNode.title}
        </div>
        <div class="text-[11px] text-slate-400 mt-0.5 truncate">
          {hoveredNode.studio} • {hoveredNode.primary_genre || 'Anime'}
        </div>
        <div class="mt-2.5 grid grid-cols-2 gap-2 border-t border-slate-800/80 pt-2 text-[11px]">
          <div>
            <span class="text-slate-500">CQI:</span>
            <span class="font-bold text-indigo-400 ml-1 font-mono">{hoveredNode.cqi?.toFixed(3)}</span>
          </div>
          <div>
            <span class="text-slate-500">MAL:</span>
            <span class="font-bold text-slate-300 ml-1 font-mono">{hoveredNode.mal_score}</span>
          </div>
        </div>
        <div class="mt-1 text-[10px] text-indigo-300/80 italic">{isEn ? 'Click to open title details' : 'Нажмите для открытия аудита тайтла'}</div>
      </div>
    {/if}
  </div>

  <!-- Legend -->
  <div class="mt-4 grid grid-cols-2 sm:grid-cols-5 gap-3 text-[11px] text-slate-400 border-t border-slate-800/80 pt-3">
    <div class="flex items-center gap-2">
      <span class="h-2.5 w-2.5 rounded-full bg-purple-500 shrink-0"></span>
      <span>{isEn ? 'Auteur hits (CQI > 8.65)' : 'Авторские шедевры (CQI > 8.65)'}</span>
    </div>
    <div class="flex items-center gap-2">
      <span class="h-2.5 w-2.5 rounded-full bg-orange-500 shrink-0"></span>
      <span>{isEn ? 'Mainstream blockbusters' : 'Мейнстрим-блокбастеры (Hype)'}</span>
    </div>
    <div class="flex items-center gap-2">
      <span class="h-2.5 w-2.5 rounded-full bg-emerald-500 shrink-0"></span>
      <span>{isEn ? 'Hidden gems (Approval > 90%)' : 'Нишевые самородки (Approval > 90%)'}</span>
    </div>
    <div class="flex items-center gap-2">
      <span class="h-2.5 w-2.5 rounded-full bg-rose-500 shrink-0"></span>
      <span>{isEn ? 'Polarized (Sigma > 1.6)' : 'Поляризация / Войны (Sigma > 1.6)'}</span>
    </div>
    <div class="flex items-center gap-2">
      <span class="h-2.5 w-2.5 rounded-full bg-cyan-500 shrink-0"></span>
      <span>{isEn ? 'Evergreen classics' : 'Стабильная классика (Evergreen)'}</span>
    </div>
  </div>
</div>
