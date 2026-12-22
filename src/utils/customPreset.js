/**
 * Persistent "My Preset" custom What-If weight helper backed by localStorage.
 */

export const CUSTOM_PRESET_KEY = 'animetop_custom_preset_v1';

/**
 * @param {{ wRev?: number, wCur?: number, wSeq?: number } | null | undefined} cw
 * @returns {boolean}
 */
export function hasCustomWeights(cw) {
  if (!cw) return false;
  return (
    Math.abs((cw.wRev ?? 1) - 1) > 0.01 ||
    Math.abs((cw.wCur ?? 1) - 1) > 0.01 ||
    Math.abs((cw.wSeq ?? 1) - 1) > 0.01
  );
}

/**
 * @returns {{ wRev: number, wCur: number, wSeq: number } | null}
 */
export function loadCustomWeights() {
  if (typeof localStorage === 'undefined') return null;
  try {
    const raw = localStorage.getItem(CUSTOM_PRESET_KEY);
    if (!raw) return null;
    const obj = JSON.parse(raw);
    const parsed = {
      wRev: Math.max(0, Math.min(2.5, Number(obj?.wRev ?? 1))),
      wCur: Math.max(0, Math.min(1.5, Number(obj?.wCur ?? 1))),
      wSeq: Math.max(0, Math.min(1.5, Number(obj?.wSeq ?? 1))),
    };
    return hasCustomWeights(parsed) ? parsed : null;
  } catch {
    return null;
  }
}

/**
 * @param {{ wRev: number, wCur: number, wSeq: number } | null} weights
 */
export function saveCustomWeights(weights) {
  if (typeof localStorage === 'undefined') return;
  try {
    if (!hasCustomWeights(weights)) {
      localStorage.removeItem(CUSTOM_PRESET_KEY);
      return;
    }
    localStorage.setItem(CUSTOM_PRESET_KEY, JSON.stringify(weights));
  } catch {
    // ignore quota errors
  }
}

export function clearCustomWeights() {
  if (typeof localStorage === 'undefined') return;
  try {
    localStorage.removeItem(CUSTOM_PRESET_KEY);
  } catch {
    // ignore
  }
}

/**
 * Applies custom weight multipliers consistently to a catalog or collection item.
 * @param {any} item
 * @param {{ wRev: number, wCur: number, wSeq: number } | null} cw
 * @param {string} [activePreset]
 * @returns {{ cqi: number, cqi_rank: number, delta: number }}
 */
export function computeCustomPresetScore(item, cw, activePreset = 'curator') {
  const baseCqi = Number(item?.cqi ?? 7.5);
  const baseRank = Number(item?.cqi_rank ?? baseCqi);
  if (!hasCustomWeights(cw) || !cw) {
    return {
      cqi: Number(baseCqi.toFixed(3)),
      cqi_rank: Number(baseRank.toFixed(3)),
      delta: Number((baseCqi - Number(item?.mal_score ?? 7.5)).toFixed(3)),
    };
  }
  const revAdj = Number(item?.rev_adj ?? 0);
  const curAdj = Number(
    item?.curatorial_adj ??
      Number(item?.passion_adj ?? 0) + Number(item?.peak_adj ?? 0) + Number(item?.niche_adj ?? 0)
  );
  const bSeq = Number(item?.sequel_info?.discount ?? 0);
  const capC = activePreset === 'hall_of_fame' ? 0.0 : activePreset === 'curator' ? 0.36 : 0.42;
  const effCur =
    capC <= 0
      ? 0.0
      : Math.abs(cw.wCur - 1.0) < 1e-6
        ? curAdj
        : capC * Math.tanh((curAdj * cw.wCur) / capC);
  const shift = revAdj * (cw.wRev - 1.0) + (effCur - curAdj) + bSeq * (1.0 - cw.wSeq);
  const newCqi = Math.max(1.0, Math.min(10.0, baseCqi + shift));
  const newRank = Math.max(1.0, Math.min(10.0, baseRank + shift));
  return {
    cqi: Number(newCqi.toFixed(3)),
    cqi_rank: Number(newRank.toFixed(3)),
    delta: Number((newCqi - Number(item?.mal_score ?? 7.5)).toFixed(3)),
  };
}
