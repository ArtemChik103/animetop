async function renderStatus() {
  const statsEl = document.getElementById('stats');
  const toggleEl = document.getElementById('toggleEnabled');
  const { enabled = true, cqiLookup = null, updatedAt = null } = await chrome.storage.local.get([
    'enabled',
    'cqiLookup',
    'updatedAt',
  ]);
  toggleEl.checked = Boolean(enabled);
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
  const refreshBtn = document.getElementById('refreshBtn');
  const statusEl = document.getElementById('status');

  toggleEl.addEventListener('change', async () => {
    await chrome.storage.local.set({ enabled: toggleEl.checked });
    statusEl.textContent = toggleEl.checked ? 'Overlay enabled (reload tab).' : 'Overlay disabled.';
  });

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
