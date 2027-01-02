/**
 * Pure filtering and sorting engine extracted from GlobalCatalogView.svelte (v1.22.0).
 */

import { isMvOrPromoShort } from './moodFilter.js';
import { hasCustomWeights, computeCustomPresetScore } from './customPreset.js';

/**
 * @param {any[]} allItems
 * @param {{
 *   query?: string,
 *   preset?: string,
 *   selectedGenre?: string,
 *   selectedStudio?: string,
 *   selectedOrigin?: string,
 *   confFilter?: string,
 *   yearMin?: number,
 *   yearMax?: number,
 *   gemsOnly?: boolean,
 *   standaloneOnly?: boolean,
 *   hideMvShorts?: boolean,
 *   selectedTags?: string[],
 *   sortBy?: string,
 *   watchedOnlyUnseen?: boolean,
 *   watchedSet?: Set<string>,
 *   sharedPickIds?: Set<string> | null,
 *   customWeights?: { wRev: number, wCur: number, wSeq: number } | null,
 *   includeRevAdj?: boolean,
 *   v2ShadowMode?: boolean,
 * }} opts
 */
export function filterAndSortGlobalCatalog(allItems, opts = {}) {
  const {
    query = '',
    preset = 'curator',
    selectedGenre = 'all',
    selectedStudio = 'all',
    selectedOrigin = 'all',
    confFilter = 'all',
    yearMin = 1970,
    yearMax = 2026,
    gemsOnly = false,
    standaloneOnly = false,
    hideMvShorts = false,
    selectedTags = [],
    sortBy = 'cqi',
    watchedOnlyUnseen = false,
    watchedSet = new Set(),
    sharedPickIds = null,
    customWeights = null,
    includeRevAdj = true,
    v2ShadowMode = false,
  } = opts;

  const q = query.trim().toLowerCase();
  const applyCw = hasCustomWeights(customWeights);
  const out = [];

  for (const it of allItems || []) {
    const mid = String(it.mal_id || it.id);
    if (sharedPickIds && !sharedPickIds.has(mid)) continue;
    if (watchedOnlyUnseen && watchedSet.has(mid)) continue;
    if (hideMvShorts && isMvOrPromoShort(it)) continue;
    const yr = Number(it.year || 0);
    if (yr > 0 && (yr < yearMin || yr > yearMax)) continue;
    if (selectedGenre !== 'all' && !(it.genres || []).includes(selectedGenre)) continue;
    if (selectedStudio !== 'all' && String(it.studio || '') !== selectedStudio) continue;
    if (confFilter === 'high' && String(it.confidence_tier || '') !== 'high') continue;
    if (confFilter === 'no_low' && String(it.confidence_tier || '') === 'low') continue;
    if (selectedOrigin === 'anime' && (it.is_donghua || it.country === 'CN')) continue;
    if (selectedOrigin === 'donghua' && !(it.is_donghua || it.country === 'CN')) continue;
    if (gemsOnly && !it.is_hidden_gem) continue;
    if (standaloneOnly && it.is_sequel) continue;
    if (selectedTags.length > 0) {
      const itSet = new Set([...(it.tropes || []), ...(it.tags_top || [])]);
      if (!selectedTags.every((t) => itSet.has(t))) continue;
    }
    if (q) {
      const blob = `${it.en || ''} ${it.ru || ''} ${it.jp || ''} ${it.studio || ''} ${(it.genres || []).join(' ')} ${(it.tags_top || []).join(' ')}`.toLowerCase();
      if (!blob.includes(q)) continue;
    }
    const ps = preset !== 'curator' ? it.preset_scores?.[preset] : null;
    if (!ps && !(applyCw && customWeights) && includeRevAdj && !v2ShadowMode) {
      out.push(it);
      continue;
    }
    let _cqiRank = Number(ps?.cqi_rank ?? it.cqi_rank ?? it.cqi ?? 0);
    let _delta = Number(ps?.delta ?? it.delta ?? 0);
    if (applyCw && customWeights) {
      const sc = computeCustomPresetScore(ps ? { ...it, ...ps } : it, customWeights, preset);
      _cqiRank = sc.cqi_rank;
      _delta = sc.delta;
    }
    if (!includeRevAdj) {
      const ra = Number(it.rev_adj ?? 0);
      if (Number.isFinite(ra) && ra !== 0) {
        _cqiRank = Math.max(1, Math.min(10, Number((_cqiRank - ra).toFixed(3))));
        _delta = Number((_cqiRank - Number(it.mal_score ?? 0)).toFixed(3));
      }
    } else if (v2ShadowMode) {
      const age = yr > 0 ? Math.max(0, 2027 - yr) : 10;
      const ra = Number(it.rev_adj ?? 0);
      if (age < 6 && Number.isFinite(ra) && ra !== 0) {
        _cqiRank = Math.max(1, Math.min(10, Number((_cqiRank - 0.5 * ra).toFixed(3))));
        _delta = Number((_cqiRank - Number(it.mal_score ?? 0)).toFixed(3));
      }
    }
    out.push({
      ...it,
      _cqiRank,
      _delta,
    });
  }

  /** @param {any} x */
  const cqiOf = (x) => Number(x._cqiRank ?? x.cqi_rank ?? x.cqi ?? 0);
  /** @param {any} x */
  const deltaOf = (x) => Number(x._delta ?? x.delta ?? 0);

  out.sort((a, b) => {
    if (sortBy === 'mal') return Number(b.mal_score ?? 0) - Number(a.mal_score ?? 0);
    if (sortBy === 'delta') return deltaOf(b) - deltaOf(a);
    if (sortBy === 'year') return Number(b.year ?? 0) - Number(a.year ?? 0);
    if (sortBy === 'rev') return Number(b.rev_adj ?? -9) - Number(a.rev_adj ?? -9);
    if (sortBy === 'genre_z') return Number(b.genre_z ?? -9) - Number(a.genre_z ?? -9);
    return cqiOf(b) - cqiOf(a);
  });
  return out;
}
