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
}

document.addEventListener('DOMContentLoaded', async () => {
  await renderStatus();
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
