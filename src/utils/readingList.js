/**
 * Local-only Reading Edition tracker stored in localStorage (`animetop_reading_list_v1`).
 * Never leaves the user's browser; supports export/import alongside Anime DNA backups.
 */

const STORAGE_KEY = 'animetop_reading_list_v1';

/**
 * @returns {{ entries: Record<string, { status: string, title?: string, category?: string, updatedAt: string }>, updatedAt: string | null }}
 */
export function loadReadingList() {
  if (typeof localStorage === 'undefined') return { entries: {}, updatedAt: null };
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return { entries: {}, updatedAt: null };
    const parsed = JSON.parse(raw);
    if (parsed && typeof parsed === 'object' && parsed.entries && typeof parsed.entries === 'object') {
      return { entries: parsed.entries, updatedAt: parsed.updatedAt || null };
    }
  } catch {
    // ignore corrupt localStorage
  }
  return { entries: {}, updatedAt: null };
}

/**
 * @param {{ entries: Record<string, any>, updatedAt?: string | null }} list
 */
export function saveReadingList(list) {
  if (typeof localStorage === 'undefined') return;
  try {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({ entries: list.entries || {}, updatedAt: new Date().toISOString() })
    );
  } catch {
    // ignore quota errors
  }
}

/**
 * @param {string | number} id
 * @param {string} status - 'Reading' | 'Completed' | 'Plan to Read' | '' (remove)
 * @param {{ title?: string, category?: string }} [meta]
 */
export function setReadingStatus(id, status, meta = {}) {
  const cur = loadReadingList();
  const key = String(id);
  const nextEntries = { ...cur.entries };
  if (!status) {
    delete nextEntries[key];
  } else {
    nextEntries[key] = {
      status,
      title: meta.title || nextEntries[key]?.title || '',
      category: meta.category || nextEntries[key]?.category || '',
      updatedAt: new Date().toISOString(),
    };
  }
  const next = { entries: nextEntries, updatedAt: new Date().toISOString() };
  saveReadingList(next);
  return next;
}

/**
 * @param {string | number} id
 * @returns {string}
 */
export function getReadingStatus(id) {
  const cur = loadReadingList();
  return cur.entries[String(id)]?.status || '';
}
