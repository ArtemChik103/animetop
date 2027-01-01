/**
 * Pure helper mapping a title's MAL score from its release decade into a target era
 * using observed AnimeTop decade means (`public/data/decade_inflation_report.json`).
 */

import decadeReport from '../../public/data/decade_inflation_report.json' with { type: 'json' };

/**
 * @param {number} malScore
 * @param {number} year
 * @param {'1990s'|'2020s'} [targetDecade]
 * @returns {{ sourceDecade: string, targetDecade: string, equivalentMal: number, shift: number } | null}
 */
export function computeEraEquivalent(malScore, year, targetDecade) {
  const score = Number(malScore);
  const yr = Number(year);
  if (!Number.isFinite(score) || score <= 0 || !Number.isFinite(yr) || yr < 1960) return null;

  const decNum = Math.min(2020, Math.max(1960, Math.floor(yr / 10) * 10));
  const srcDec = `${decNum}s`;
  const tgtDec = targetDecade || (decNum >= 2010 ? '1990s' : '2020s');
  if (srcDec === tgtDec) return null;

  const rows = Array.isArray(decadeReport?.rows) ? decadeReport.rows : [];
  const src = rows.find((r) => r.decade === srcDec);
  const tgt = rows.find((r) => r.decade === tgtDec);
  if (!src || !tgt) return null;

  const shift = Number(tgt.mal_mean) - Number(src.mal_mean);
  const equivalentMal = Math.max(1.0, Math.min(10.0, Number((score + shift).toFixed(2))));
  return {
    sourceDecade: srcDec,
    targetDecade: tgtDec,
    equivalentMal,
    shift: Number(shift.toFixed(2)),
  };
}
