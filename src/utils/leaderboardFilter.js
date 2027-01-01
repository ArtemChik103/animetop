/**
 * Pure filtering, preset ranking (incl. East-blind EB-Shrink experimental lens),
 * and franchise deduplication helpers extracted from App.svelte.
 */

import { rebuildShapWaterfall } from './formatters.js';
import { isMvOrPromoShort } from './moodFilter.js';
import { hasCustomWeights, computeCustomPresetScore } from './customPreset.js';

/**
 * East-blind 2D Empirical Bayes shrinkage weight for rev_adj:
 *   log_members_factor * (n_eff / (n_eff + k))
 * Matches winning candidate eb_2d_log_neff (k=16.0, Δρ=+0.0054 vs flat, P=0.9975)
 * in scripts/run_shrinkage_audit.py.
 * @param {any} item
 * @param {number} [k]
 */
export function computeEbLogMembersWeight(item, k = 16.0) {
  const m = Math.max(1000, Number(item?.sequel_info?.members_root || item?.members || 0));
  const mFac = Math.max(0, Math.min(1, (Math.log10(m) - 4.0) / 1.6));
  const tlCount = Array.isArray(item?.rating_timeline)
    ? item.rating_timeline.reduce((/** @type {number} */ acc, /** @type {any} */ pt) => acc + Number(pt?.count || 0), 0)
    : 0;
  const nRaw = Number(item?.n_revs || tlCount || 0);
  const nEff = nRaw > 0 ? nRaw : (item?.why_loved ? 12.0 : 1.5);
  return mFac * (nEff / (nEff + k));
}

/**
 * Ranks items by the active preset (curator, curator_eb, critics, reviews_first, hall_of_fame),
 * optional custom What-If slider weights, and optional rev_adj toggle.
 * @param {Array<any>} animeList
 * @param {string} activePreset
 * @param {{ wRev: number, wCur: number, wSeq: number } | null} customWeights
 * @param {boolean} isPersonalized
 * @param {number} [ebK]
 * @param {boolean} [includeRevAdj]
 */
export function computePresetRankedList(animeList, activePreset, customWeights, isPersonalized, ebK = 16.0, includeRevAdj = true) {
  const applyCw = hasCustomWeights(customWeights);
  if (isPersonalized || (activePreset === 'curator' && !applyCw && includeRevAdj)) {
    return animeList;
  }
  const basePreset = activePreset === 'curator_eb' || activePreset === 'safe_lcb' ? 'curator' : activePreset;
  const isEb = activePreset === 'curator_eb';
  const isLcb = activePreset === 'safe_lcb';
  const MONDRIAN_90_HW = { high: 0.4344, medium: 0.5218, low: 0.4558 };

  const mapped = animeList.map((item) => {
    const ps = basePreset !== 'curator' ? item.preset_scores?.[basePreset] : null;
    let next = ps
      ? {
          ...item,
          cqi: ps.cqi ?? ps.cqi_rank,
          cqi_rank: ps.cqi_rank,
          delta: ps.delta,
          ci_95: ps.ci_95 ?? item.ci_95,
          calibrated_base: ps.calibrated_base ?? item.calibrated_base,
          rev_adj: ps.rev_adj ?? item.rev_adj,
          ret_adj: ps.ret_adj ?? item.ret_adj,
          passion_adj: ps.passion_adj ?? item.passion_adj,
          peak_adj: ps.peak_adj ?? item.peak_adj,
          niche_adj: ps.niche_adj ?? item.niche_adj,
          curatorial_adj: ps.curatorial_adj ?? item.curatorial_adj,
          curatorial_compression: ps.curatorial_compression ?? item.curatorial_compression,
          cooling_drift: ps.cooling_drift ?? item.cooling_drift,
          sigma_age: ps.sigma_age ?? item.sigma_age,
          se_total: ps.se_total ?? item.se_total,
          sequel_info: item.sequel_info ? { ...item.sequel_info, discount: ps.b_seq ?? item.sequel_info.discount } : item.sequel_info,
          cultural: item.cultural
            ? { ...item.cultural, west_share: ps.west_share ?? item.cultural.west_share, east_share: ps.east_share ?? item.cultural.east_share }
            : item.cultural,
          shap: rebuildShapWaterfall(item, ps),
        }
      : { ...item };

    if (isEb) {
      const revAdj = Number(next.rev_adj ?? 0);
      const wEb = computeEbLogMembersWeight(next, ebK);
      const shift = (wEb - 1.0) * revAdj;
      const baseCqi = Number(next.cqi ?? 7.5);
      const baseRank = Number(next.cqi_rank ?? baseCqi);
      const newCqi = Math.max(1.0, Math.min(10.0, baseCqi + shift));
      const newRank = Math.max(1.0, Math.min(10.0, baseRank + shift));
      next.cqi = Number(newCqi.toFixed(3));
      next.cqi_rank = Number(newRank.toFixed(3));
      next.delta = Number((newCqi - Number(next.mal_score ?? 7.5)).toFixed(3));
      next.eb_weight = Number(wEb.toFixed(3));
    }

    if (isLcb) {
      const ctRaw = String(next.confidence_tier || 'medium').toLowerCase();
      const ct = ctRaw === 'high' || ctRaw === 'low' ? ctRaw : 'medium';
      const hw90 = MONDRIAN_90_HW[ct];
      const baseRank = Number(next.cqi_rank ?? next.cqi ?? 7.5);
      next.lcb_hw90 = hw90;
      next.lcb_90 = Number(Math.max(1.0, baseRank - hw90).toFixed(3));
    }

    if (applyCw && customWeights) {
      const sc = computeCustomPresetScore(next, customWeights, basePreset);
      next.cqi = sc.cqi;
      next.cqi_rank = sc.cqi_rank;
      next.delta = sc.delta;
    }

    if (!includeRevAdj) {
      const ra = Number(next.rev_adj ?? 0);
      if (Number.isFinite(ra) && ra !== 0) {
        next.cqi = Math.max(1.0, Math.min(10.0, Number((Number(next.cqi ?? 7.5) - ra).toFixed(3))));
        next.cqi_rank = Math.max(1.0, Math.min(10.0, Number((Number(next.cqi_rank ?? next.cqi) - ra).toFixed(3))));
        next.delta = Number((next.cqi_rank - Number(next.mal_score ?? 7.5)).toFixed(3));
      }
    }
    return next;
  });

  mapped.sort((a, b) => {
    if (isLcb) {
      const la = a.lcb_90 ?? 0;
      const lb = b.lcb_90 ?? 0;
      if (lb !== la) return lb - la;
    }
    const ra = a.cqi_rank ?? a.cqi ?? 0;
    const rb = b.cqi_rank ?? b.cqi ?? 0;
    if (rb !== ra) return rb - ra;
    const ca = a.cqi ?? 0;
    const cb = b.cqi ?? 0;
    if (cb !== ca) return cb - ca;
    return (b.mal_score ?? 0) - (a.mal_score ?? 0);
  });
  return mapped.map((it, idx) => ({ ...it, rank: idx + 1, is_curated_top20: idx < 20 }));
}

/**
 * Filters a leaderboard slice (local collection or global catalog) consistently.
 * @param {object} opts
 * @param {Array<any>} opts.sourceList
 * @param {boolean} opts.isGlobal
 * @param {boolean} opts.isSeasonalGroup
 * @param {Map<any, string>} opts.searchIndex
 * @param {Record<string, any>} opts.wlEntries
 * @param {string} opts.searchQuery
 * @param {string} opts.selectedGenre
 * @param {string} opts.selectedStudio
 * @param {string} opts.selectedOrigin
 * @param {string} opts.selectedTier
 * @param {string} opts.selectedConf
 * @param {boolean} opts.onePerFranchise
 * @param {boolean} opts.newOnly
 * @param {boolean} opts.hideMvShorts
 * @param {boolean} opts.hideWatched
 */
export function filterLeaderboardItems(opts) {
  const q = opts.searchQuery.toLowerCase().trim();
  const filtered = opts.sourceList.filter((item) => {
    if (opts.hideWatched) {
      const w = opts.wlEntries[String(item.mal_id ?? item.id)];
      if (w && w.status !== 'Plan to Watch') return false;
    }
    if (opts.hideMvShorts && isMvOrPromoShort(item)) return false;
    if (opts.newOnly && !opts.isGlobal && opts.isSeasonalGroup) {
      const isLongRunning =
        item.format_type === 'long_running' ||
        (item.airing_status === 'currently_airing' && Number(item.age_months ?? 0) >= 12);
      if (isLongRunning) return false;
    }
    if (q) {
      const blob = opts.isGlobal
        ? `${item.en || ''} ${item.ru || ''} ${item.jp || ''} ${item.studio || ''} ${(item.genres || []).join(' ')}`.toLowerCase()
        : opts.searchIndex.get(item.id) || '';
      if (!blob.includes(q)) return false;
    }
    if (opts.selectedGenre !== 'all') {
      const genres = item.genres || [item.primary_genre];
      if (!genres.includes(opts.selectedGenre)) return false;
    }
    if (opts.selectedStudio !== 'all' && item.studio !== opts.selectedStudio) return false;
    if (opts.selectedOrigin === 'anime' && (item.is_donghua || item.country === 'CN')) return false;
    if (opts.selectedOrigin === 'donghua' && !(item.is_donghua || item.country === 'CN')) return false;
    if (opts.selectedConf === 'high' && String(item.confidence_tier || '') !== 'high') return false;
    if (opts.selectedConf === 'no_low' && String(item.confidence_tier || '') === 'low') return false;
    if (opts.selectedTier === 'top10' && item.rank > 10) return false;
    if (opts.selectedTier === 'curated' && item.rank > 20) return false;
    if (!opts.isGlobal && opts.selectedTier === 'gems' && !item.is_hidden_gem) return false;
    if (!opts.isGlobal && opts.selectedTier === 'dpp' && !item.is_dpp_diverse_pick) return false;
    if (!opts.isGlobal && opts.selectedTier === 'wars' && !item.is_review_bombed && (item.cross_sigma || 0) < 1.6) return false;
    return true;
  });

  if (!opts.onePerFranchise) return filtered;
  const seenFranchises = new Set();
  const seenRootPrefixes = new Set();
  /** @param {string} title */
  const rootPrefix = (title) => {
    const base = String(title || '')
      .toLowerCase()
      .split(/\s*[:\-–—(]|(?:\s+(?:the\s+movie|movie|season|part|ova|special|final)\b)/)[0]
      .replace(/[^a-z0-9]/g, '');
    return base.length >= 6 ? base : '';
  };
  return filtered.filter((item) => {
    const fKey = item.sequel_info?.franchise_id || item.sequel_info?.root_title || String(item.id);
    const pKey = rootPrefix(item.sequel_info?.root_title || item.en || '');
    if (seenFranchises.has(fKey)) return false;
    if (pKey && seenRootPrefixes.has(pKey)) return false;
    seenFranchises.add(fKey);
    if (pKey) seenRootPrefixes.add(pKey);
    return true;
  });
}
