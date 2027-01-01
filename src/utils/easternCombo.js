/**
 * Pure helper classifying an anime title's observed Eastern platform combination
 * and flagging verified parent-merged Bangumi entries (never duplicated).
 */

export const VERIFIED_MERGED_BANGUMI_IDS = new Set(['11741', '10863', '37095', '50360']);

/**
 * @param {any} item
 * @returns {{ combo: string, hasBangumi: boolean, isVerifiedMerged: boolean, isWestOnly: boolean }}
 */
export function getEasternCombo(item) {
  const mid = String(item?.mal_id ?? item?.id ?? '');
  const raw = item?.cultural?.observed_platforms ?? item?.observed_platforms ?? [];
  const obs = Array.isArray(raw) ? raw : String(raw || '').split('|').filter(Boolean);
  const parts = [];
  if (obs.includes('bangumi')) parts.push('BGM');
  if (obs.includes('filmarks')) parts.push('FM');
  if (obs.includes('anidb')) parts.push('ADB');
  const combo = parts.length > 0 ? parts.join('+') : 'WEST_ONLY';
  return {
    combo,
    hasBangumi: obs.includes('bangumi'),
    isVerifiedMerged: VERIFIED_MERGED_BANGUMI_IDS.has(mid),
    isWestOnly: parts.length === 0,
  };
}
