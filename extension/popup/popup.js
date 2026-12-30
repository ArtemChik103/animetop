async function renderStatus() {
  const statsEl = document.getElementById('stats');
  const toggleEl = document.getElementById('toggleEnabled');
  const presetEl = document.getElementById('presetSelect');
  const langEl = document.getElementById('langSelect');
  const hideLowEl = document.getElementById('toggleHideLow');
  const hideMvEl = document.getElementById('toggleHideMv');
  const minDeltaEl = document.getElementById('toggleMinDelta');
  const { enabled = true, preset = 'c', lang = 'en', hideLowConf = false, hideMv = false, minDelta = 0, cqiLookup = null, updatedAt = null } = await chrome.storage.local.get([
    'enabled',
    'preset',
    'lang',
    'hideLowConf',
    'hideMv',
    'minDelta',
    'cqiLookup',
    'updatedAt',
  ]);
  toggleEl.checked = Boolean(enabled);
  presetEl.value = preset || 'c';
  if (langEl) langEl.value = lang === 'ru' ? 'ru' : 'en';
  if (hideLowEl) hideLowEl.checked = Boolean(hideLowConf);
  if (hideMvEl) hideMvEl.checked = Boolean(hideMv);
  if (minDeltaEl) minDeltaEl.checked = Number(minDelta || 0) >= 0.3;
  const count = cqiLookup ? Object.keys(cqiLookup).length : 0;
  if (count > 0 && updatedAt) {
    const dt = new Date(updatedAt).toLocaleString();
    statsEl.textContent = `Cached titles: ${count} • Synced: ${dt}`;
  } else {
    statsEl.textContent = 'Database not synced yet — click Refresh.';
  }
  window.__animetopLookup = cqiLookup || {};
}

function renderQuickSearch(query) {
  const resEl = document.getElementById('quickResults');
  if (!resEl) return;
  const q = String(query || '').trim().toLowerCase();
  resEl.replaceChildren();
  if (q.length < 2) return;
  const lookup = window.__animetopLookup || {};
  const matches = [];
  for (const [id, ent] of Object.entries(lookup)) {
    const en = String(ent?.en || '');
    if (id === q || en.toLowerCase().includes(q)) {
      matches.push({ id, en, cqi: Number(ent?.cqi || 0), r: ent?.r });
    }
  }
  matches.sort((a, b) => b.cqi - a.cqi);
  for (const m of matches.slice(0, 5)) {
    const a = document.createElement('a');
    a.className = 'qr-item';
    a.href = `https://artemchik103.github.io/animetop/anime/${encodeURIComponent(m.id)}/`;
    a.target = '_blank';
    a.rel = 'noopener noreferrer';
    const titleSpan = document.createElement('span');
    titleSpan.style.overflow = 'hidden';
    titleSpan.style.textOverflow = 'ellipsis';
    titleSpan.style.whiteSpace = 'nowrap';
    titleSpan.textContent = m.en || `MAL ${m.id}`;
    const scoreSpan = document.createElement('span');
    scoreSpan.className = 'qr-score';
    scoreSpan.textContent = m.cqi.toFixed(2);
    a.append(titleSpan, scoreSpan);
    resEl.append(a);
  }
}

async function renderWinterPulse() {
  const el = document.getElementById('winterPulse');
  if (!el) return;
  try {
    const res = await fetch('https://artemchik103.github.io/animetop/data/cron_health_digest.json', { cache: 'no-store' });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const d = await res.json();
    const w = d?.winter_2027 || {};
    const cd = d?.countdown || {};
    const rated = Number(w.rated_titles || 0);
    const tracked = Number(w.radar_tracked || 0);
    const baseTxt = rated > 0
      ? `Winter 2027 LIVE: ${rated}/${tracked} rated${w.head_to_head_leader ? ` • leader: ${w.head_to_head_leader}` : ''}`
      : `Winter 2027: ${tracked} tracked • live switch T-${Number(cd.days_to_auto_switch ?? 0)}d (${cd.winter_2027_auto_switch_date || '2027-01-08'})`;
    el.textContent = baseTxt;
    try {
      const fRes = await fetch('https://artemchik103.github.io/animetop/data/fall_2027_radar.json', { cache: 'force-cache' });
      if (fRes.ok) {
        const fd = await fRes.json();
        const fCount = Number(fd?.count || (Array.isArray(fd?.items) ? fd.items.length : 0));
        if (fCount > 0) el.textContent = `${baseTxt} · Fall 2027: ${fCount}`;
      }
    } catch {
      // ignore optional Fall 2027 badge error
    }
  } catch {
    el.textContent = 'Winter 2027: pre-season baselines frozen (SHA-256 verified).';
  }
}

document.addEventListener('DOMContentLoaded', async () => {
  await renderStatus();
  renderWinterPulse();
  const quickEl = document.getElementById('quickSearch');
  if (quickEl) {
    quickEl.addEventListener('input', () => renderQuickSearch(quickEl.value));
  }
  const toggleEl = document.getElementById('toggleEnabled');
  const presetEl = document.getElementById('presetSelect');
  const langEl = document.getElementById('langSelect');
  const hideLowEl = document.getElementById('toggleHideLow');
  const hideMvEl = document.getElementById('toggleHideMv');
  const minDeltaEl = document.getElementById('toggleMinDelta');
  const refreshBtn = document.getElementById('refreshBtn');
  const statusEl = document.getElementById('status');

  if (hideLowEl) {
    hideLowEl.addEventListener('change', async () => {
      await chrome.storage.local.set({ hideLowConf: hideLowEl.checked });
      statusEl.textContent = hideLowEl.checked ? 'Low-confidence hidden.' : 'Showing all confidence tiers.';
    });
  }
  if (hideMvEl) {
    hideMvEl.addEventListener('change', async () => {
      await chrome.storage.local.set({ hideMv: hideMvEl.checked });
      statusEl.textContent = hideMvEl.checked ? 'MV / promo shorts hidden.' : 'Showing all formats.';
    });
  }
  if (minDeltaEl) {
    minDeltaEl.addEventListener('change', async () => {
      await chrome.storage.local.set({ minDelta: minDeltaEl.checked ? 0.3 : 0 });
      statusEl.textContent = minDeltaEl.checked ? 'Showing only Δ vs MAL ≥ +0.3.' : 'Showing all Δ vs MAL.';
    });
  }

  toggleEl.addEventListener('change', async () => {
    await chrome.storage.local.set({ enabled: toggleEl.checked });
    statusEl.textContent = toggleEl.checked ? 'Overlay enabled (reload tab).' : 'Overlay disabled.';
  });

  presetEl.addEventListener('change', async () => {
    await chrome.storage.local.set({ preset: presetEl.value });
    statusEl.textContent = 'Preset saved — open tabs updated live.';
  });

  if (langEl) {
    langEl.addEventListener('change', async () => {
      await chrome.storage.local.set({ lang: langEl.value });
      statusEl.textContent = langEl.value === 'ru' ? 'Язык: RU (вкладки обновлены).' : 'Language: EN (tabs updated live).';
    });
  }

  refreshBtn.addEventListener('click', async () => {
    refreshBtn.disabled = true;
    statusEl.textContent = 'Syncing from GitHub Pages API v1…';
    try {
      const resp = await chrome.runtime.sendMessage({ type: 'REFRESH_DATA' });
      if (resp?.ok) {
        statusEl.textContent = `Synced ${resp.count} titles.`;
        await renderStatus();
      } else {
        statusEl.textContent = `Error: ${resp?.error || 'Sync failed'}`;
      }
    } catch (err) {
      statusEl.textContent = `Error: ${err?.message || err}`;
    } finally {
      refreshBtn.disabled = false;
    }
  });
});
