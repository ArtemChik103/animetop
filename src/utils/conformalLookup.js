/**
 * Pure helper exposing 5-fold OOF Mondrian split-conformal half-widths
 * (from public/data/conformal_calibration_report.json) by confidence tier.
 * Complements tight vote-sampling parametric ci_95 with real West-vs-East spread.
 */

const FALLBACK_HALFWIDTH_90 = { high: 0.4344, medium: 0.5218, low: 0.4558 };
const FALLBACK_HALFWIDTH_95 = { high: 0.5178, medium: 0.6545, low: 0.6327 };

/**
 * Returns { lo90, hi90, hw90, lo95, hi95, hw95, tier } for an anime score.
 * @param {number | null | undefined} score
 * @param {string | null | undefined} confTier
 * @param {any} [report]
 */
export function getMondrianConformalBand(score, confTier = 'medium', report = null) {
  const mu = Number(score);
  if (!Number.isFinite(mu) || mu <= 0) return null;
  const rawTier = String(confTier || 'medium').toLowerCase();
  const tier = rawTier === 'high' || rawTier === 'low' ? rawTier : 'medium';
  const tiers = report?.mondrian_by_confidence?.tiers;
  const hw90 = Number(tiers?.[tier]?.q90_halfwidth ?? report?.overall?.mean_conf90_halfwidth ?? FALLBACK_HALFWIDTH_90[tier]);
  const hw95 = Number(tiers?.[tier]?.q95_halfwidth ?? report?.overall?.mean_conf95_halfwidth ?? FALLBACK_HALFWIDTH_95[tier]);
  return {
    tier,
    hw90,
    hw95,
    lo90: Math.max(1.0, mu - hw90),
    hi90: Math.min(10.0, mu + hw90),
    lo95: Math.max(1.0, mu - hw95),
    hi95: Math.min(10.0, mu + hw95),
  };
}
