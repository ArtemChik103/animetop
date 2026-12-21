(() => {
  const SITE_BASE = 'https://artemchik103.github.io/animetop';
  const HOST_ID = 'animetop-honest-cqi-overlay-host';
  let lastUrl = '';

  function parsePageId(urlStr) {
    try {
      const u = new URL(urlStr);
      const host = u.hostname;
      if (host.includes('myanimelist.net')) {
        const m = u.pathname.match(/^\/anime\/(\d+)/);
        return m ? { source: 'mal', id: m[1] } : null;
      }
      if (host.includes('shikimori.')) {
        const m = u.pathname.match(/^\/animes\/[a-z]?(\d+)/i);
        return m ? { source: 'shikimori', id: m[1] } : null;
      }
      if (host.includes('anilist.co')) {
        const m = u.pathname.match(/^\/anime\/(\d+)/);
        return m ? { source: 'anilist', id: m[1] } : null;
      }
      return null;
    } catch {
      return null;
    }
  }

  function removeExisting() {
    const prev = document.getElementById(HOST_ID);
    if (prev) prev.remove();
  }

  function renderBadge(malId, entry) {
    removeExisting();
    const host = document.createElement('div');
    host.id = HOST_ID;
    host.style.cssText = 'position:fixed;bottom:18px;right:18px;z-index:2147483640;';
    const shadow = host.attachShadow({ mode: 'open' });

    const delta = Number(entry.d ?? 0);
    const deltaSign = delta >= 0 ? '+' : '';
    const deltaColor = delta >= 0 ? '#34d399' : '#fb7185';
    const badges = Array.isArray(entry.b) ? entry.b : [];
    const badgesHtml = badges
      .map((b) => `<span class="pill ${b === 'GEM' ? 'gem' : 'cn'}">${b === 'GEM' ? 'HIDDEN GEM' : 'DONGHUA'}</span>`)
      .join('');

    const style = document.createElement('style');
    style.textContent = `
      .card {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        background: rgba(9, 13, 22, 0.96);
        color: #f1f5f9;
        border: 1px solid #334155;
        border-left: 3px solid #6366f1;
        border-radius: 14px;
        padding: 12px 14px;
        min-width: 224px;
        box-shadow: 0 18px 40px rgba(0,0,0,0.45);
        backdrop-filter: blur(8px);
      }
      .top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 10px;
        margin-bottom: 6px;
      }
      .brand {
        font-size: 10px;
        font-weight: 800;
        letter-spacing: 0.06em;
        color: #818cf8;
        text-transform: uppercase;
      }
      .close {
        background: transparent;
        border: none;
        color: #64748b;
        font-size: 16px;
        line-height: 1;
        cursor: pointer;
        padding: 0 2px;
      }
      .close:hover { color: #f8fafc; }
      .row {
        display: flex;
        align-items: baseline;
        gap: 10px;
        font-variant-numeric: tabular-nums;
      }
      .score {
        font-size: 24px;
        font-weight: 900;
        color: #34d399;
      }
      .delta {
        font-size: 12px;
        font-weight: 700;
        color: ${deltaColor};
      }
      .meta {
        font-size: 11px;
        color: #94a3b8;
        margin-top: 3px;
      }
      .pills {
        display: flex;
        gap: 5px;
        margin-top: 7px;
        flex-wrap: wrap;
      }
      .pill {
        font-size: 9px;
        font-weight: 800;
        padding: 2px 6px;
        border-radius: 6px;
        letter-spacing: 0.04em;
      }
      .gem { background: rgba(16,185,129,0.2); color: #6ee7b7; border: 1px solid rgba(16,185,129,0.4); }
      .cn { background: rgba(244,63,94,0.2); color: #fda4af; border: 1px solid rgba(244,63,94,0.4); }
      .link {
        display: inline-block;
        margin-top: 8px;
        font-size: 11px;
        font-weight: 700;
        color: #a5b4fc;
        text-decoration: none;
      }
      .link:hover { color: #e0e7ff; text-decoration: underline; }
    `;

    const card = document.createElement('div');
    card.className = 'card';
    card.innerHTML = `
      <div class="top">
        <span class="brand">Honest CQI</span>
        <button class="close" type="button" aria-label="Close">×</button>
      </div>
      <div class="row">
        <span class="score">${Number(entry.cqi ?? 0).toFixed(2)}</span>
        <span class="delta">${deltaSign}${delta.toFixed(2)} vs MAL</span>
      </div>
      <div class="meta">MAL ${Number(entry.m ?? 0).toFixed(2)}${entry.r ? ` • Archive #${entry.r}` : ''}</div>
      ${badgesHtml ? `<div class="pills">${badgesHtml}</div>` : ''}
      <a class="link" href="${SITE_BASE}/anime/${encodeURIComponent(malId)}/" target="_blank" rel="noopener noreferrer">Open full audit →</a>
    `;

    card.querySelector('.close')?.addEventListener('click', () => host.remove());
    shadow.appendChild(style);
    shadow.appendChild(card);
    document.body.appendChild(host);
  }

  async function inspectCurrentPage() {
    const url = location.href;
    if (url === lastUrl) return;
    lastUrl = url;
    const parsed = parsePageId(url);
    if (!parsed) {
      removeExisting();
      return;
    }
    try {
      const resp = await chrome.runtime.sendMessage({ type: 'GET_CQI_DATA' });
      if (!resp?.ok || !resp.enabled) {
        removeExisting();
        return;
      }
      const lookup = resp.lookup || {};
      const alLookup = resp.alLookup || {};
      const malId = parsed.source === 'anilist' ? (alLookup[parsed.id] || parsed.id) : parsed.id;
      const entry = lookup[malId];
      if (!entry) {
        removeExisting();
        return;
      }
      await new Promise((resolve) => requestAnimationFrame(resolve));
      renderBadge(malId, entry);
    } catch {
      removeExisting();
    }
  }

  inspectCurrentPage();
  // Support AniList SPA navigation cleanly
  let timer = null;
  const obs = new MutationObserver(() => {
    if (location.href === lastUrl) return;
    if (timer) clearTimeout(timer);
    timer = setTimeout(inspectCurrentPage, 250);
  });
  obs.observe(document.documentElement, { childList: true, subtree: true });
})();
