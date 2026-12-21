(() => {
  const SITE_BASE = 'https://artemchik103.github.io/animetop';
  const PAGE_HOST_ID = 'animetop-honest-cqi-overlay-host';
  const TOOLTIP_HOST_ID = 'animetop-honest-cqi-tooltip-host';
  const BADGE_ATTR = 'data-cqi-badged';

  let lastUrl = '';
  let cachedLookup = null;
  let cachedAlLookup = null;
  let isEnabled = true;
  let hoverTimer = null;
  let tooltipShadow = null;
  let tooltipHost = null;
  let activeAnchor = null;

  function detectSite(host) {
    const h = (host || '').toLowerCase();
    if (h.includes('myanimelist.net')) return 'mal';
    if (h.includes('shikimori.') || h === 'shiki.one' || h.endsWith('.shiki.one')) return 'shikimori';
    if (h.includes('anilist.co')) return 'anilist';
    return null;
  }

  function parseAnimeIdFromUrl(urlStr) {
    try {
      const u = new URL(urlStr, location.origin);
      const site = detectSite(u.hostname);
      if (!site) return null;
      if (site === 'mal') {
        const m = u.pathname.match(/^\/anime\/(\d+)(?:\/|$)/);
        return m ? { source: 'mal', id: m[1] } : null;
      }
      if (site === 'shikimori') {
        // Matches /animes/820-..., /animes/z820-..., /animes/y52991-...
        const m = u.pathname.match(/^\/animes\/[a-z]?(\d+)(?:[-/]|$)/i);
        return m ? { source: 'shikimori', id: m[1] } : null;
      }
      if (site === 'anilist') {
        const m = u.pathname.match(/^\/anime\/(\d+)(?:\/|$)/);
        return m ? { source: 'anilist', id: m[1] } : null;
      }
      return null;
    } catch {
      return null;
    }
  }

  function resolveEntry(parsed) {
    if (!parsed || !cachedLookup) return null;
    const malId =
      parsed.source === 'anilist'
        ? (cachedAlLookup && cachedAlLookup[parsed.id]) || parsed.id
        : parsed.id;
    const entry = cachedLookup[malId];
    return entry ? { malId, entry } : null;
  }

  function removePageCard() {
    const prev = document.getElementById(PAGE_HOST_ID);
    if (prev) prev.remove();
  }

  function buildCardHtml(malId, entry, compact = false) {
    const delta = Number(entry.d ?? 0);
    const deltaSign = delta >= 0 ? '+' : '';
    const badges = Array.isArray(entry.b) ? entry.b : [];
    const badgesHtml = badges
      .map((b) => `<span class="pill ${b === 'GEM' ? 'gem' : 'cn'}">${b === 'GEM' ? 'HIDDEN GEM' : 'DONGHUA'}</span>`)
      .join('');
    const titleHtml = compact && entry.en ? `<div class="title">${String(entry.en).replace(/[<>&"]/g, '')}</div>` : '';
    return `
      <div class="top">
        <span class="brand">Honest CQI</span>
        ${compact ? '' : '<button class="close" type="button" aria-label="Close">×</button>'}
      </div>
      ${titleHtml}
      <div class="row">
        <span class="score">${Number(entry.cqi ?? 0).toFixed(2)}</span>
        <span class="delta" style="color:${delta >= 0 ? '#34d399' : '#fb7185'}">${deltaSign}${delta.toFixed(2)} vs MAL</span>
      </div>
      <div class="meta">MAL ${Number(entry.m ?? 0).toFixed(2)}${entry.r ? ` • Archive #${entry.r}` : ''}</div>
      ${badgesHtml ? `<div class="pills">${badgesHtml}</div>` : ''}
      ${compact ? '' : `<a class="link" href="${SITE_BASE}/anime/${encodeURIComponent(malId)}/" target="_blank" rel="noopener noreferrer">Open full audit →</a>`}
    `;
  }

  const CARD_CSS = `
    .card {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: rgba(9, 13, 22, 0.96);
      color: #f1f5f9;
      border: 1px solid #334155;
      border-left: 3px solid #6366f1;
      border-radius: 14px;
      padding: 11px 13px;
      min-width: 212px;
      max-width: 280px;
      box-shadow: 0 18px 40px rgba(0,0,0,0.48);
      backdrop-filter: blur(8px);
      line-height: 1.3;
    }
    .top { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 4px; }
    .brand { font-size: 10px; font-weight: 800; letter-spacing: 0.06em; color: #818cf8; text-transform: uppercase; }
    .title { font-size: 12px; font-weight: 700; color: #f8fafc; margin-bottom: 4px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .close { background: transparent; border: none; color: #64748b; font-size: 16px; line-height: 1; cursor: pointer; padding: 0 2px; }
    .close:hover { color: #f8fafc; }
    .row { display: flex; align-items: baseline; gap: 9px; font-variant-numeric: tabular-nums; }
    .score { font-size: 23px; font-weight: 900; color: #34d399; }
    .delta { font-size: 12px; font-weight: 700; }
    .meta { font-size: 11px; color: #94a3b8; margin-top: 2px; }
    .pills { display: flex; gap: 5px; margin-top: 6px; flex-wrap: wrap; }
    .pill { font-size: 9px; font-weight: 800; padding: 2px 6px; border-radius: 6px; letter-spacing: 0.04em; }
    .gem { background: rgba(16,185,129,0.2); color: #6ee7b7; border: 1px solid rgba(16,185,129,0.4); }
    .cn { background: rgba(244,63,94,0.2); color: #fda4af; border: 1px solid rgba(244,63,94,0.4); }
    .link { display: inline-block; margin-top: 7px; font-size: 11px; font-weight: 700; color: #a5b4fc; text-decoration: none; }
    .link:hover { color: #e0e7ff; text-decoration: underline; }
  `;

  function renderPageCard(malId, entry) {
    removePageCard();
    const host = document.createElement('div');
    host.id = PAGE_HOST_ID;
    host.style.cssText = 'position:fixed;bottom:18px;right:18px;z-index:2147483640;';
    const shadow = host.attachShadow({ mode: 'open' });
    const style = document.createElement('style');
    style.textContent = CARD_CSS;
    const card = document.createElement('div');
    card.className = 'card';
    card.innerHTML = buildCardHtml(malId, entry, false);
    card.querySelector('.close')?.addEventListener('click', () => host.remove());
    shadow.appendChild(style);
    shadow.appendChild(card);
    document.body.appendChild(host);
  }

  function ensureTooltip() {
    if (tooltipHost && document.body.contains(tooltipHost)) return;
    tooltipHost = document.createElement('div');
    tooltipHost.id = TOOLTIP_HOST_ID;
    tooltipHost.style.cssText = 'position:fixed;z-index:2147483645;pointer-events:none;display:none;';
    tooltipShadow = tooltipHost.attachShadow({ mode: 'open' });
    const style = document.createElement('style');
    style.textContent = CARD_CSS;
    const card = document.createElement('div');
    card.className = 'card';
    tooltipShadow.appendChild(style);
    tooltipShadow.appendChild(card);
    document.body.appendChild(tooltipHost);
  }

  function hideTooltip() {
    clearTimeout(hoverTimer);
    activeAnchor = null;
    if (tooltipHost) tooltipHost.style.display = 'none';
  }

  function positionTooltip(clientX, clientY) {
    if (!tooltipHost) return;
    const pad = 16;
    const maxW = 285;
    const maxH = 140;
    const left = Math.min(window.innerWidth - maxW - pad, Math.max(pad, clientX + pad));
    const top = clientY + maxH + pad > window.innerHeight ? Math.max(pad, clientY - maxH - pad) : clientY + pad;
    tooltipHost.style.left = `${left}px`;
    tooltipHost.style.top = `${top}px`;
  }

  function setupHoverListener() {
    document.addEventListener(
      'mouseover',
      (e) => {
        if (!isEnabled || !cachedLookup) return;
        const a = e.target?.closest?.('a[href]');
        if (!a || a === activeAnchor) return;
        const parsed = parseAnimeIdFromUrl(a.href);
        const resolved = resolveEntry(parsed);
        if (!resolved) return;
        activeAnchor = a;
        const cx = e.clientX;
        const cy = e.clientY;
        clearTimeout(hoverTimer);
        hoverTimer = setTimeout(() => {
          ensureTooltip();
          const card = tooltipShadow.querySelector('.card');
          if (!card) return;
          card.innerHTML = buildCardHtml(resolved.malId, resolved.entry, true);
          positionTooltip(cx, cy);
          tooltipHost.style.display = 'block';
        }, 120);
      },
      { passive: true }
    );

    document.addEventListener(
      'mousemove',
      (e) => {
        if (tooltipHost && tooltipHost.style.display === 'block') {
          positionTooltip(e.clientX, e.clientY);
        }
      },
      { passive: true }
    );

    document.addEventListener(
      'mouseout',
      (e) => {
        if (!activeAnchor) return;
        const related = e.relatedTarget;
        if (!related || !activeAnchor.contains(related)) {
          hideTooltip();
        }
      },
      { passive: true }
    );
  }

  async function annotateVisibleLinks() {
    if (!isEnabled || !cachedLookup) return;
    const anchors = Array.from(document.querySelectorAll(`a[href]:not([${BADGE_ATTR}])`));
    const BATCH = 30;
    for (let i = 0; i < anchors.length; i += BATCH) {
      await new Promise((resolve) =>
        requestAnimationFrame(() => {
          const slice = anchors.slice(i, i + BATCH);
          for (const a of slice) {
            a.setAttribute(BADGE_ATTR, '1');
            // Skip image-only, nav tabs, and empty/huge links
            if (a.closest(`#${PAGE_HOST_ID}`) || a.querySelector('img')) continue;
            const txt = (a.textContent || '').trim();
            if (txt.length < 2 || txt.length > 140) continue;
            const parsed = parseAnimeIdFromUrl(a.href);
            // Only match clean title links (skip /reviews, /characters, /stats, /episodes subpages)
            if (!parsed) continue;
            try {
              const p = new URL(a.href, location.origin).pathname;
              if (/\/(reviews|characters|stats|episodes|videos|pics|clubs|forum|recommendations|social|staff|watch|news)/i.test(p)) {
                continue;
              }
            } catch {
              continue;
            }
            const resolved = resolveEntry(parsed);
            if (!resolved) continue;
            const cqi = Number(resolved.entry.cqi ?? 0).toFixed(2);
            const delta = Number(resolved.entry.d ?? 0);
            const chip = document.createElement('span');
            chip.textContent = `CQI ${cqi}`;
            chip.title = `Honest CQI ${cqi} (${delta >= 0 ? '+' : ''}${delta.toFixed(2)} vs MAL)${resolved.entry.r ? ` • #${resolved.entry.r}` : ''}`;
            chip.style.cssText = [
              'display:inline-block',
              'margin-left:5px',
              'padding:1px 5px',
              'border-radius:5px',
              'font-size:10px',
              'font-weight:800',
              'line-height:1.3',
              'vertical-align:middle',
              'font-variant-numeric:tabular-nums',
              'letter-spacing:0.01em',
              delta >= 0.05
                ? 'background:rgba(16,185,129,0.18);color:#10b981;border:1px solid rgba(16,185,129,0.38)'
                : delta <= -0.05
                  ? 'background:rgba(244,63,94,0.16);color:#f43f5e;border:1px solid rgba(244,63,94,0.35)'
                  : 'background:rgba(99,102,241,0.18);color:#818cf8;border:1px solid rgba(99,102,241,0.35)',
            ].join(';');
            a.appendChild(chip);
          }
          resolve();
        })
      );
    }
  }

  async function loadData() {
    try {
      const resp = await chrome.runtime.sendMessage({ type: 'GET_CQI_DATA' });
      if (!resp?.ok || !resp.enabled) {
        isEnabled = false;
        removePageCard();
        hideTooltip();
        return false;
      }
      isEnabled = true;
      cachedLookup = resp.lookup || {};
      cachedAlLookup = resp.alLookup || {};
      return true;
    } catch {
      return false;
    }
  }

  async function inspectCurrentPage(force = false) {
    const url = location.href;
    if (!force && url === lastUrl) return;
    lastUrl = url;
    hideTooltip();
    if (!cachedLookup) {
      const ok = await loadData();
      if (!ok) return;
    }
    const parsed = parseAnimeIdFromUrl(url);
    const resolved = resolveEntry(parsed);
    if (resolved) {
      await new Promise((resolve) => requestAnimationFrame(resolve));
      renderPageCard(resolved.malId, resolved.entry);
    } else {
      removePageCard();
    }
    annotateVisibleLinks();
  }

  setupHoverListener();
  inspectCurrentPage(true);

  let mutTimer = null;
  const obs = new MutationObserver(() => {
    if (mutTimer) clearTimeout(mutTimer);
    mutTimer = setTimeout(() => {
      if (location.href !== lastUrl) {
        inspectCurrentPage(false);
      } else {
        annotateVisibleLinks();
      }
    }, 300);
  });
  obs.observe(document.documentElement, { childList: true, subtree: true });

  window.addEventListener('popstate', () => inspectCurrentPage(false));
  window.addEventListener('hashchange', () => inspectCurrentPage(false));
})();
