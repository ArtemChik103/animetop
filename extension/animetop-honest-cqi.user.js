// ==UserScript==
// @name         AnimeTop — Honest CQI Overlay
// @namespace    https://artemchik103.github.io/animetop/
// @version      1.1.0
// @description  Shows Honest CQI scores, Δ vs MAL, global rank, inline badges, and hover tooltips on MyAnimeList, Shikimori (all mirrors), and AniList.
// @author       AnimeTop
// @match        https://myanimelist.net/*
// @match        https://shikimori.one/*
// @match        https://shikimori.me/*
// @match        https://shikimori.io/*
// @match        https://shikimori.org/*
// @match        https://shiki.one/*
// @match        https://anilist.co/*
// @grant        GM_xmlhttpRequest
// @grant        GM_getValue
// @grant        GM_setValue
// @connect      artemchik103.github.io
// ==/UserScript==

(function () {
  'use strict';

  const API_BASE = 'https://artemchik103.github.io/animetop/api/v1';
  const SITE_BASE = 'https://artemchik103.github.io/animetop';
  const PAGE_HOST_ID = 'animetop-honest-cqi-tm-host';
  const TOOLTIP_HOST_ID = 'animetop-honest-cqi-tm-tooltip';
  const BADGE_ATTR = 'data-cqi-tm-badged';
  const CACHE_TTL_MS = 12 * 60 * 60 * 1000;
  const SCHEMA_VERSION = 2;

  let lastUrl = '';
  let cachedLookup = null;
  let cachedAlLookup = null;
  let hoverTimer = null;
  let tooltipShadow = null;
  let tooltipHost = null;
  let activeAnchor = null;

  function gmFetchJson(url) {
    return new Promise((resolve, reject) => {
      GM_xmlhttpRequest({
        method: 'GET',
        url,
        onload: (res) => {
          if (res.status >= 200 && res.status < 300) {
            try {
              resolve(JSON.parse(res.responseText));
            } catch (e) {
              reject(e);
            }
          } else {
            reject(new Error(`HTTP ${res.status}`));
          }
        },
        onerror: () => reject(new Error('Network error')),
      });
    });
  }

  async function getLookupData() {
    const schema = GM_getValue('cqiSchema', 0);
    const updatedAt = GM_getValue('cqiUpdatedAt', 0);
    const lookup = GM_getValue('cqiLookup', null);
    const alLookup = GM_getValue('cqiAlLookup', null);
    const hasValidAl = alLookup && Object.keys(alLookup).length > 50;
    if (schema === SCHEMA_VERSION && lookup && hasValidAl && Date.now() - updatedAt < CACHE_TTL_MS) {
      return { lookup, alLookup };
    }
    const [freshLookup, freshAl] = await Promise.all([
      gmFetchJson(`${API_BASE}/lookup.json`),
      gmFetchJson(`${API_BASE}/anilist-lookup.json`).catch(() => ({})),
    ]);
    GM_setValue('cqiLookup', freshLookup);
    GM_setValue('cqiAlLookup', freshAl);
    GM_setValue('cqiUpdatedAt', Date.now());
    GM_setValue('cqiSchema', SCHEMA_VERSION);
    return { lookup: freshLookup, alLookup: freshAl };
  }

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

  const CARD_CSS = `
    .card { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: rgba(9,13,22,0.96); color: #f1f5f9; border: 1px solid #334155; border-left: 3px solid #6366f1; border-radius: 14px; padding: 11px 13px; min-width: 212px; max-width: 280px; box-shadow: 0 18px 40px rgba(0,0,0,0.48); line-height: 1.3; }
    .top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px; }
    .brand { font-size: 10px; font-weight: 800; letter-spacing: 0.06em; color: #818cf8; text-transform: uppercase; }
    .title { font-size: 12px; font-weight: 700; color: #f8fafc; margin-bottom: 4px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .close { background: transparent; border: none; color: #64748b; font-size: 16px; cursor: pointer; line-height: 1; padding: 0 2px; }
    .close:hover { color: #f8fafc; }
    .row { display: flex; align-items: baseline; gap: 9px; font-variant-numeric: tabular-nums; }
    .score { font-size: 23px; font-weight: 900; color: #34d399; }
    .delta { font-size: 12px; font-weight: 700; }
    .meta { font-size: 11px; color: #94a3b8; margin-top: 2px; }
    .pills { display: flex; gap: 5px; margin-top: 6px; flex-wrap: wrap; }
    .pill { font-size: 9px; font-weight: 800; padding: 2px 6px; border-radius: 6px; }
    .gem { background: rgba(16,185,129,0.2); color: #6ee7b7; border: 1px solid rgba(16,185,129,0.4); }
    .cn { background: rgba(244,63,94,0.2); color: #fda4af; border: 1px solid rgba(244,63,94,0.4); }
    .link { display: inline-block; margin-top: 7px; font-size: 11px; font-weight: 700; color: #a5b4fc; text-decoration: none; }
    .link:hover { color: #e0e7ff; text-decoration: underline; }
  `;

  function buildCardHtml(malId, entry, compact = false) {
    const delta = Number(entry.d ?? 0);
    const deltaSign = delta >= 0 ? '+' : '';
    const badges = Array.isArray(entry.b) ? entry.b : [];
    const badgesHtml = badges
      .map((b) => `<span class="pill ${b === 'GEM' ? 'gem' : 'cn'}">${b === 'GEM' ? 'HIDDEN GEM' : 'DONGHUA'}</span>`)
      .join('');
    const titleHtml = compact && entry.en ? `<div class="title">${String(entry.en).replace(/[<>&"]/g, '')}</div>` : '';
    return `
      <div class="top"><span class="brand">Honest CQI</span>${compact ? '' : '<button class="close" type="button" aria-label="Close">×</button>'}</div>
      ${titleHtml}
      <div class="row"><span class="score">${Number(entry.cqi ?? 0).toFixed(2)}</span><span class="delta" style="color:${delta >= 0 ? '#34d399' : '#fb7185'}">${deltaSign}${delta.toFixed(2)} vs MAL</span></div>
      <div class="meta">MAL ${Number(entry.m ?? 0).toFixed(2)}${entry.r ? ` • Archive #${entry.r}` : ''}</div>
      ${badgesHtml ? `<div class="pills">${badgesHtml}</div>` : ''}
      ${compact ? '' : `<a class="link" href="${SITE_BASE}/anime/${encodeURIComponent(malId)}/" target="_blank" rel="noopener noreferrer">Open full audit →</a>`}
    `;
  }

  function removePageCard() {
    const prev = document.getElementById(PAGE_HOST_ID);
    if (prev) prev.remove();
  }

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
        if (!cachedLookup) return;
        const a = e.target?.closest?.('a[href]');
        if (!a || a === activeAnchor) return;
        const resolved = resolveEntry(parseAnimeIdFromUrl(a.href));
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
    document.addEventListener('mousemove', (e) => {
      if (tooltipHost && tooltipHost.style.display === 'block') positionTooltip(e.clientX, e.clientY);
    }, { passive: true });
    document.addEventListener('mouseout', (e) => {
      if (activeAnchor && (!e.relatedTarget || !activeAnchor.contains(e.relatedTarget))) hideTooltip();
    }, { passive: true });
  }

  function annotateVisibleLinks() {
    if (!cachedLookup) return;
    const anchors = Array.from(document.querySelectorAll(`a[href]:not([${BADGE_ATTR}])`));
    const BATCH = 30;
    let i = 0;
    function step() {
      const slice = anchors.slice(i, i + BATCH);
      for (const a of slice) {
        a.setAttribute(BADGE_ATTR, '1');
        if (a.closest(`#${PAGE_HOST_ID}`) || a.querySelector('img')) continue;
        const txt = (a.textContent || '').trim();
        if (txt.length < 2 || txt.length > 140) continue;
        const parsed = parseAnimeIdFromUrl(a.href);
        if (!parsed) continue;
        try {
          const p = new URL(a.href, location.origin).pathname;
          if (/\/(reviews|characters|stats|episodes|videos|pics|clubs|forum|recommendations|social|staff|watch|news)/i.test(p)) continue;
        } catch { continue; }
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
          delta >= 0.05
            ? 'background:rgba(16,185,129,0.18);color:#10b981;border:1px solid rgba(16,185,129,0.38)'
            : delta <= -0.05
              ? 'background:rgba(244,63,94,0.16);color:#f43f5e;border:1px solid rgba(244,63,94,0.35)'
              : 'background:rgba(99,102,241,0.18);color:#818cf8;border:1px solid rgba(99,102,241,0.35)',
        ].join(';');
        a.appendChild(chip);
      }
      i += BATCH;
      if (i < anchors.length) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  async function inspect(force = false) {
    if (!force && location.href === lastUrl) return;
    lastUrl = location.href;
    hideTooltip();
    if (!cachedLookup) {
      try {
        const d = await getLookupData();
        cachedLookup = d.lookup;
        cachedAlLookup = d.alLookup;
      } catch {
        return;
      }
    }
    const resolved = resolveEntry(parseAnimeIdFromUrl(location.href));
    if (resolved) {
      renderPageCard(resolved.malId, resolved.entry);
    } else {
      removePageCard();
    }
    annotateVisibleLinks();
  }

  setupHoverListener();
  inspect(true);

  let timer = null;
  new MutationObserver(() => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      if (location.href !== lastUrl) inspect(false);
      else annotateVisibleLinks();
    }, 300);
  }).observe(document.documentElement, { childList: true, subtree: true });

  window.addEventListener('popstate', () => inspect(false));
  window.addEventListener('hashchange', () => inspect(false));
})();
