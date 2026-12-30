"""Generate 3 publication-ready 1200x675 dark-theme PNG charts for the v1.40 release post."""

from __future__ import annotations

import json
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = BASE_DIR / "docs" / "release_v140"


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    )
    for fp in candidates:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def _base_canvas(tag: str, title: str, subtitle: str, accent: tuple[int, int, int]) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (1200, 675), (9, 13, 22))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([28, 28, 1172, 647], radius=24, fill=(15, 23, 42), outline=(51, 65, 85), width=2)
    draw.rounded_rectangle([60, 28, 1140, 36], radius=4, fill=accent)
    draw.text((64, 62), tag, font=_font(20, True), fill=accent)
    t_size = 40
    t_font = _font(t_size, True)
    while t_size > 26 and draw.textlength(title, font=t_font) > 1072:
        t_size -= 2
        t_font = _font(t_size, True)
    draw.text((64, 98), title, font=t_font, fill=(248, 250, 252))
    draw.text((64, 152), subtitle, font=_font(22), fill=(148, 163, 184))
    draw.text((64, 608), "AnimeTop Honest CQI v1.61  •  artemchik103.github.io/animetop", font=_font(16), fill=(100, 116, 139))
    return img, draw


def build_mal_sort_bias_chart() -> None:
    anime = json.loads((BASE_DIR / "public" / "data" / "mal_sort_bias_report.json").read_text(encoding="utf-8"))
    reading = json.loads((BASE_DIR / "public" / "data" / "reading_mal_sort_bias_report.json").read_text(encoding="utf-8"))
    img, draw = _base_canvas(
        "MYANIMELIST REVIEW SORT BIAS AUDIT",
        "sort=suggested vs sort=newest Dispersion vs MAL",
        f"Anime (n={anime['n_paired_capped_titles']}) std {anime['std_reduction_pct']}%  •  Reading (n={reading['n_paired_capped_titles']}) std {reading['std_reduction_pct']}%",
        (56, 189, 248),
    )

    # Dumbbell plot for 6 spotlights (scale 4.0 .. 9.6)
    examples = [
        ("FLCL (Anime)", 5.70, 7.85, 8.04),
        ("Toradora! (Anime)", 5.80, 7.25, 8.03),
        ("Frieren (Anime)", 6.40, 7.45, 9.24),
        ("Berserk (Manga)", 6.15, 8.45, 9.46),
        ("Solo Leveling (Manhwa)", 4.35, 6.15, 8.54),
        ("Vinland Saga (Manga)", 7.30, 9.05, 9.09),
    ]
    x0, x1 = 360, 1110
    sx = lambda v: int(x0 + ((v - 4.0) / 5.7) * (x1 - x0))
    for tick in (4, 5, 6, 7, 8, 9):
        tx = sx(tick)
        draw.line([(tx, 215), (tx, 540)], fill=(30, 41, 59), width=1)
        draw.text((tx - 6, 548), str(tick), font=_font(16), fill=(100, 116, 139))

    for idx, (label, sug, new, mal) in enumerate(examples):
        y = 245 + idx * 50
        draw.text((64, y - 12), label, font=_font(22, True), fill=(226, 232, 240))
        draw.line([(sx(sug), y), (sx(new), y)], fill=(52, 211, 153), width=6)
        draw.ellipse([sx(sug) - 10, y - 10, sx(sug) + 10, y + 10], fill=(251, 113, 133))
        draw.ellipse([sx(new) - 10, y - 10, sx(new) + 10, y + 10], fill=(52, 211, 153))
        draw.rectangle([sx(mal) - 4, y - 14, sx(mal) + 4, y + 14], fill=(251, 191, 36))
        draw.text((sx(sug) - 46, y - 28), f"{sug:.2f}", font=_font(15), fill=(251, 113, 133))
        draw.text((sx(new) - 16, y + 14), f"{new:.2f}", font=_font(15), fill=(52, 211, 153))

    # Legend
    draw.ellipse([760, 608, 774, 622], fill=(251, 113, 133))
    draw.text((782, 605), "suggested", font=_font(16), fill=(203, 213, 225))
    draw.ellipse([885, 608, 899, 622], fill=(52, 211, 153))
    draw.text((907, 605), "newest", font=_font(16), fill=(203, 213, 225))
    draw.rectangle([995, 606, 1005, 624], fill=(251, 191, 36))
    draw.text((1014, 605), "MAL score", font=_font(16), fill=(203, 213, 225))

    img.save(OUT_DIR / "01_mal_sort_bias.png", optimize=True)


def build_arbitration_chart() -> None:
    arb = json.loads((BASE_DIR / "public" / "data" / "absa_arbitration_report.json").read_text(encoding="utf-8"))
    tb = arb["tie_break_vote"]
    vr = arb["validity_vs_rev_adj"]
    ve = arb["validity_vs_east_z"]
    img, draw = _base_canvas(
        "3-MODEL BLIND ARBITRATION  •  openai/gpt-oss-120b",
        f"Tie-Breaking {arb['anime_arbitrated']} Disputed Anime (|Qwen − Gemini| > 1.5)",
        f"Votes: Gemini {tb['closer_to_gemini']} vs Qwen {tb['closer_to_qwen']} ({tb['exact_tie']} ties)  •  Full catalog keeps balanced 50/50",
        (244, 63, 94),
    )

    # Top bar: vote split
    tot = max(1, tb["closer_to_gemini"] + tb["closer_to_qwen"] + tb["exact_tie"])
    bx, by, bw, bh = 64, 228, 1072, 62
    gw = int(bw * tb["closer_to_gemini"] / tot)
    qw = int(bw * tb["closer_to_qwen"] / tot)
    draw.rounded_rectangle([bx, by, bx + gw, by + bh], radius=12, fill=(16, 185, 129))
    draw.rounded_rectangle([bx + gw + 4, by, bx + gw + qw, by + bh], radius=12, fill=(245, 158, 11))
    draw.text((bx + 24, by + 16), f"Gemini closer: {tb['closer_to_gemini']} ({100*tb['closer_to_gemini']/tot:.1f}%)", font=_font(26, True), fill=(9, 13, 22))
    draw.text((bx + gw + 24, by + 16), f"Qwen closer: {tb['closer_to_qwen']} ({100*tb['closer_to_qwen']/tot:.1f}%)", font=_font(26, True), fill=(9, 13, 22))

    # Left panel: vs rev_adj
    draw.rounded_rectangle([64, 330, 582, 570], radius=18, fill=(9, 13, 22), outline=(51, 65, 85), width=2)
    draw.text((88, 352), f"Spearman ρ vs rev_adj (n={vr['n']})", font=_font(21, True), fill=(226, 232, 240))
    bars_l = [("Qwen", vr["rho_qwen"], (251, 113, 133)), ("Gemini", vr["rho_gemini"], (52, 211, 153)), ("Arbiter", vr["rho_arbiter"], (56, 189, 248)), ("2M Mean", vr["rho_2m_mean"], (129, 140, 248))]
    for i, (lbl, val, col) in enumerate(bars_l):
        y = 402 + i * 40
        draw.text((88, y), lbl, font=_font(18, True), fill=(203, 213, 225))
        zero_x = 260
        px = int(zero_x + val * 1100)
        draw.line([(zero_x, 396), (zero_x, 552)], fill=(71, 85, 105), width=2)
        draw.rounded_rectangle([min(zero_x, px), y + 2, max(zero_x, px), y + 24], radius=5, fill=col)
        draw.text((488, y), f"{val:+.4f}", font=_font(18, True), fill=col)

    # Right panel: vs east_z
    draw.rounded_rectangle([618, 330, 1136, 570], radius=18, fill=(9, 13, 22), outline=(51, 65, 85), width=2)
    draw.text((642, 352), f"Spearman ρ vs east_z (n={ve['n']})", font=_font(21, True), fill=(226, 232, 240))
    bars_r = [("2M Mean", ve["rho_2m_mean"], (52, 211, 153)), ("3M Median", ve["rho_3m_median"], (129, 140, 248)), ("Arbiter", ve["rho_arbiter"], (251, 191, 36))]
    for i, (lbl, val, col) in enumerate(bars_r):
        y = 412 + i * 50
        draw.text((642, y), lbl, font=_font(18, True), fill=(203, 213, 225))
        bar_w = max(8, int((val / 0.45) * 240))
        draw.rounded_rectangle([768, y + 2, 768 + bar_w, y + 26], radius=6, fill=col)
        draw.text((1026, y), f"{val:+.4f}", font=_font(18, True), fill=col)

    img.save(OUT_DIR / "02_absa_3m_arbitration.png", optimize=True)


def build_cross_corpus_chart() -> None:
    cc = json.loads((BASE_DIR / "public" / "data" / "reading_absa_cross_corpus_calibration.json").read_text(encoding="utf-8"))
    v = cc["validity_vs_cqi_delta"]
    img, draw = _base_canvas(
        "CROSS-CORPUS CALIBRATION  •  READING → ANIME",
        f"Raw LLM Penalizes Anime by {cc['global_raw_offset_anime_minus_source']:+.3f} vs Real CQI Δ {cc['global_mean_cqi_adaptation_delta']:+.3f}",
        f"Within-corpus z-alignment doubles correlation with true Adaptation Δ (n={cc['n_paired_titles']} pairs, {cc['n_axis_observations']} axis obs)",
        (245, 158, 11),
    )

    # Left: Per-axis raw offset
    draw.rounded_rectangle([64, 228, 608, 560], radius=18, fill=(9, 13, 22), outline=(51, 65, 85), width=2)
    draw.text((88, 250), "Paired Offset (Anime − Source raw)", font=_font(21, True), fill=(226, 232, 240))
    axes = list(cc["per_axis"].items())
    for i, (k, d) in enumerate(axes):
        y = 308 + i * 58
        lbl = k.replace("_vs_", " → ").replace("_", " ").title()
        val = float(d["paired_mean_anime_minus_source"])
        draw.text((88, y), lbl, font=_font(18, True), fill=(203, 213, 225))
        bw = int(min(1.8, abs(val)) / 1.8 * 210)
        draw.rounded_rectangle([320, y + 2, 320 + bw, y + 26], radius=6, fill=(251, 113, 133))
        draw.text((536, y), f"{val:+.2f}", font=_font(18, True), fill=(251, 113, 133))

    # Right: Validity jump rho raw -> z
    draw.rounded_rectangle([640, 228, 1136, 560], radius=18, fill=(9, 13, 22), outline=(51, 65, 85), width=2)
    draw.text((666, 250), "Correlation with CQI Adaptation Δ", font=_font(21, True), fill=(226, 232, 240))
    r_raw = float(v["rho_raw_axis_delta"])
    r_z = float(v["rho_within_corpus_z_delta"])
    for idx, (lbl, val, col) in enumerate([("Raw Axis Δ", r_raw, (148, 163, 184)), ("Z-aligned Δ", r_z, (52, 211, 153))]):
        bx = 735 + idx * 195
        bh = int((val / 0.40) * 195)
        draw.rounded_rectangle([bx, 495 - bh, bx + 115, 495], radius=10, fill=col)
        draw.text((bx + 12, 456 - bh), f"ρ={val:.3f}", font=_font(22, True), fill=col)
        draw.text((bx - 2, 510), lbl, font=_font(18, True), fill=(226, 232, 240))

    img.save(OUT_DIR / "03_reading_vs_anime_z.png", optimize=True)


def build_dispute_odds_chart() -> None:
    dr = json.loads((BASE_DIR / "public" / "data" / "absa_dispute_rates.json").read_text(encoding="utf-8"))
    img, draw = _base_canvas(
        "LLM DISPUTE ODDS RATIOS  •  FISHER EXACT TEST",
        f"Which Genres & Decades Split Qwen vs Gemini? (Base {dr['baseline_rate_pct']}%)",
        f"Normalized odds ratio (95% CI, Haldane-Anscombe) across {dr['paired_titles']} blind-paired anime",
        (168, 85, 247),
    )

    picked = list(dr["by_genre"][:5]) + [r for r in dr["by_genre"] if r["bucket"] in ("Comedy", "Mahou Shoujo")] + [r for r in dr["by_decade"] if r["bucket"] in ("2020s", "2010s")]
    x_min, x_max = 0.2, 3.2
    x0, x1 = 360, 1110
    sx = lambda v: int(x0 + ((max(x_min, min(x_max, v)) - x_min) / (x_max - x_min)) * (x1 - x0))
    for tick in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0):
        tx = sx(tick)
        draw.line([(tx, 212), (tx, 548)], fill=(148, 163, 184) if tick == 1.0 else (30, 41, 59), width=2 if tick == 1.0 else 1)
        draw.text((tx - 12, 556), f"{tick:.1f}x", font=_font(15), fill=(148, 163, 184) if tick == 1.0 else (100, 116, 139))

    for i, r in enumerate(picked[:9]):
        y = 232 + i * 36
        sig = float(r["p_value"]) < 0.05
        col = (251, 113, 133) if (sig and r["odds_ratio"] > 1) else (52, 211, 153) if r["odds_ratio"] < 0.85 else (148, 163, 184)
        lbl = f"{r['bucket']} ({r['rate_pct']}%)" + (" *" if sig else "")
        draw.text((64, y - 11), lbl, font=_font(19, sig), fill=(248, 250, 252) if sig else (203, 213, 225))
        draw.line([(sx(r["ci95_low"]), y), (sx(r["ci95_high"]), y)], fill=col, width=4)
        draw.ellipse([sx(r["odds_ratio"]) - 7, y - 7, sx(r["odds_ratio"]) + 7, y + 7], fill=col)
        draw.text((sx(r["ci95_high"]) + 10, y - 10), f"OR {r['odds_ratio']:.2f}", font=_font(15, sig), fill=col)

    draw.text((820, 608), "* p < 0.05 (Fisher exact)  •  1.0x = base rate", font=_font(15), fill=(148, 163, 184))
    img.save(OUT_DIR / "04_dispute_odds_ratios.png", optimize=True)


def build_oof_routing_chart() -> None:
    oof = json.loads((BASE_DIR / "public" / "data" / "absa_arbitration_routing_oof.json").read_text(encoding="utf-8"))
    sp_rev = next(s for s in oof["splits"] if s["cutoff_year"] == 2010 and s["target"] == "rev_adj")
    ce = oof["cross_target_hybrid_on_east_z"]
    img, draw = _base_canvas(
        "5-FOLD OOF REGIME ROUTING  •  BIAS-VARIANCE AUDIT",
        f"Routing 2M/3M Helps Prose (+{sp_rev['oof_vs_2m']['delta_rho']:.4f}) But Hurts East ({ce['delta_rho']:+.4f})",
        f"Pre-2010 → 2M mean, 2010+ → 3M median (n={oof['n_arbitrated_total']} disputed)  •  Decision: {oof['decision']}",
        (16, 185, 129),
    )
    cards = [
        (
            "Prose Sentiment (rev_adj, 5-fold OOF)",
            f"n={sp_rev['n']}",
            [("2M Mean", sp_rev["rho_2m_mean"], (148, 163, 184)), ("3M Median", sp_rev["rho_3m_median"], (129, 140, 248)), ("OOF Routed", sp_rev["rho_oof_routed"], (52, 211, 153))],
            f"Δ vs 2M: {sp_rev['oof_vs_2m']['delta_rho']:+.4f} [{sp_rev['oof_vs_2m']['ci95_low']:+.3f}, {sp_rev['oof_vs_2m']['ci95_high']:+.3f}]  P={sp_rev['oof_vs_2m']['p_greater_than_zero']:.3f}",
            (52, 211, 153),
            64,
        ),
        (
            "Eastern Consensus (east_z, Cross-Target)",
            f"n={ce['n']}",
            [("2M Mean", ce["rho_baseline"], (52, 211, 153)), ("3M Median", ce["rho_3m_all"], (129, 140, 248)), ("Hybrid Policy", ce["rho_candidate"], (251, 113, 133))],
            f"Δ vs 2M: {ce['delta_rho']:+.4f} [{ce['ci95_low']:+.3f}, {ce['ci95_high']:+.3f}]  (trade-off!)",
            (251, 113, 133),
            618,
        ),
    ]
    for title, n_lbl, bars, footer, fcol, ox in cards:
        draw.rounded_rectangle([ox, 224, ox + 518, 560], radius=18, fill=(9, 13, 22), outline=(51, 65, 85), width=2)
        draw.text((ox + 24, 248), f"{title} ({n_lbl})", font=_font(18, True), fill=(226, 232, 240))
        for i, (lbl, val, col) in enumerate(bars):
            y = 308 + i * 56
            draw.text((ox + 24, y), lbl, font=_font(18, True), fill=(203, 213, 225))
            bw = max(8, int((max(0.0, float(val)) / 0.45) * 235))
            draw.rounded_rectangle([ox + 170, y + 2, ox + 170 + bw, y + 28], radius=6, fill=col)
            draw.text((ox + 418, y + 1), f"{val:+.3f}", font=_font(18, True), fill=col)
        draw.text((ox + 24, 512), footer, font=_font(15, True), fill=fcol)
    img.save(OUT_DIR / "05_oof_routing_tradeoff.png", optimize=True)


def build_decade_inflation_chart() -> None:
    rep = json.loads((BASE_DIR / "public" / "data" / "decade_inflation_report.json").read_text(encoding="utf-8"))
    rows = rep["rows"]
    img, draw = _base_canvas(
        "CROSS-ERA SCORE AUDIT  •  1960–2026",
        f"Decade Score Trends Across {rep['total_titles']:,} Anime (Observed Platforms)",
        f"MAL spread: {rep['mal_spread_decades']:.3f}  •  Honest CQI spread: {rep['cqi_spread_decades']:.3f}  •  Zero synthetic backfill",
        (251, 191, 36),
    )
    x0, x1, y0, y1 = 110, 1110, 225, 515
    vmin, vmax = 5.9, 8.3
    sy = lambda v: int(y1 - ((max(vmin, min(vmax, v)) - vmin) / (vmax - vmin)) * (y1 - y0))
    sx = lambda i: int(x0 + (i / max(1, len(rows) - 1)) * (x1 - x0))
    for tick in (6.0, 6.5, 7.0, 7.5, 8.0):
        ty = sy(tick)
        draw.line([(x0, ty), (x1, ty)], fill=(30, 41, 59), width=1)
        draw.text((58, ty - 9), f"{tick:.1f}", font=_font(15), fill=(100, 116, 139))
    for i, r in enumerate(rows):
        tx = sx(i)
        draw.line([(tx, y0), (tx, y1)], fill=(20, 30, 48), width=1)
        draw.text((tx - 24, y1 + 12), r["decade"], font=_font(16, True), fill=(203, 213, 225))
        draw.text((tx - 22, y1 + 34), f"n={r['n']}", font=_font(13), fill=(100, 116, 139))
    series = [
        ("mal_mean", "MAL", (251, 191, 36)),
        ("anilist_mean", "AniList", (56, 189, 248)),
        ("bangumi_mean", "Bangumi", (244, 63, 94)),
        ("cqi_mean", "Honest CQI", (52, 211, 153)),
    ]
    for key, _lbl, col in series:
        pts = [(sx(i), sy(float(r[key]))) for i, r in enumerate(rows) if r.get(key) is not None]
        if len(pts) >= 2:
            draw.line(pts, fill=col, width=4 if key == "cqi_mean" else 3)
        for px, py in pts:
            draw.ellipse([px - 5, py - 5, px + 5, py + 5], fill=col)
    lx = 690
    for _k, lbl, col in series:
        draw.rectangle([lx, 608, lx + 16, 622], fill=col)
        draw.text((lx + 22, 605), lbl, font=_font(15, True), fill=col)
        lx += 118
    img.save(OUT_DIR / "06_decade_inflation.png", optimize=True)


def build_studio_adaptation_chart() -> None:
    rep = json.loads((BASE_DIR / "public" / "data" / "studio_adaptation_index.json").read_text(encoding="utf-8"))
    studios = rep.get("studios_franchise_dedup") or rep["studios"]
    top = studios[:6]
    bot = studios[-6:][::-1]
    img, draw = _base_canvas(
        "SOURCE -> ANIME ADAPTATION AUDIT (FRANCHISE-DEDUP)",
        f"Studio Adaptation Index ({rep.get('franchise_dedup_pairs', rep['total_paired_works'])} Unique Franchises)",
        f"EB uplift vs global baseline (mean Δ={rep['global_mean_delta_cqi']:+.3f}, k=3.0) • 1 entry/franchise",
        (192, 132, 252),
    )
    panels = [
        ("Top Elevating Studios (EB ↑)", top, (52, 211, 153), 64),
        ("Below-Baseline Studios (EB ↓)", bot, (251, 113, 133), 618),
    ]
    for title, rows, col, ox in panels:
        draw.rounded_rectangle([ox, 218, ox + 518, 566], radius=18, fill=(9, 13, 22), outline=(51, 65, 85), width=2)
        draw.text((ox + 24, 240), title, font=_font(20, True), fill=col)
        for i, st in enumerate(rows):
            y = 290 + i * 44
            nm = f"{st['name']} (n={st['n']})"
            draw.text((ox + 24, y), nm[:26], font=_font(16, True), fill=(226, 232, 240))
            val = float(st["eb_uplift_vs_avg"])
            bw = max(6, int(min(1.0, abs(val) / 0.28) * 140))
            bx = ox + 300
            draw.rounded_rectangle([bx, y + 3, bx + bw, y + 21], radius=5, fill=col)
            draw.text((bx + bw + 8, y), f"{val:+.3f}", font=_font(15, True), fill=col)
    img.save(OUT_DIR / "07_studio_adaptation_index.png", optimize=True)


def build_rating_decay_chart() -> None:
    rep = json.loads((BASE_DIR / "public" / "data" / "rating_decay_report.json").read_text(encoding="utf-8"))
    m = rep["oot_metrics"]
    decs = list(rep["decade_drift"])
    p20 = rep.get("post_2020_mixed_sort_diagnostic") or {}
    img, draw = _base_canvas(
        "DE-CONFOUNDED OOT FORECAST  •  FIXED +2..4Y HORIZON (2006–2019)",
        f"Rating Aging & Mean Reversion (N={rep['total_eligible_titles']}, OOT={rep['oot_test_size']})",
        f"RMSE {m['ridge_rmse']} vs 0={m['zero_baseline_rmse']} (ρ={m['ridge_spearman_rho']}, centered ρ={m.get('centered_spearman_rho', 0):.3f}, meta-only ρ={m.get('no_mean_rev_rho', 0):.3f})",
        (251, 191, 36),
    )
    all_bars = decs + ([{"decade": "2020s*", "n": p20["n"], "mean_drift": p20["mean_drift_raw"], "confounded": True}] if p20.get("n") else [])
    x0, x1, y0, y1 = 110, 1110, 230, 495
    zero_y = int(0.5 * (y0 + y1))
    draw.line([(x0, zero_y), (x1, zero_y)], fill=(100, 116, 139), width=2)
    step = (x1 - x0) / max(1, len(all_bars))
    for i, d in enumerate(all_bars):
        cx = int(x0 + step * i + step * 0.5)
        bw = int(step * 0.55)
        val = float(d["mean_drift"])
        is_conf = bool(d.get("confounded"))
        col = (148, 163, 184) if is_conf else ((52, 211, 153) if val >= 0 else (251, 113, 133))
        h = max(4, int(min(1.0, abs(val) / 0.85) * 110))
        top_y = zero_y - h if val >= 0 else zero_y
        if is_conf:
            draw.rounded_rectangle([cx - bw // 2, top_y, cx + bw // 2, top_y + h], radius=6, outline=(251, 191, 36), width=3)
        else:
            draw.rounded_rectangle([cx - bw // 2, top_y, cx + bw // 2, top_y + h], radius=6, fill=col)
        ly = top_y - 24 if val >= 0 else top_y + h + 6
        draw.text((cx - 24, ly), f"{val:+.2f}", font=_font(15, True), fill=(251, 191, 36) if is_conf else col)
        draw.text((cx - 28, y1 + 12), d["decade"], font=_font(16, True), fill=(251, 191, 36) if is_conf else (203, 213, 225))
        draw.text((cx - 22, y1 + 34), f"n={d['n']}", font=_font(13), fill=(100, 116, 139))
    if p20.get("n"):
        draw.text((64, 566), "*2020s excluded from fit: full_aggregated_reviews mixes early sort=suggested (~5.2–6.0) with 2026 sort=newest (~7.3–8.5).", font=_font(15), fill=(251, 191, 36))
    img.save(OUT_DIR / "08_recency_decay_forecast.png", optimize=True)


def build_bangumi_within_title_chart() -> None:
    audit_path = BASE_DIR / "public" / "data" / "reading_bangumi_absa_audit.json"
    wt_path = BASE_DIR / "public" / "data" / "reading_bangumi_within_title_audit.json"
    if not audit_path.exists() or not wt_path.exists():
        return
    aud = json.loads(audit_path.read_text(encoding="utf-8"))
    wt = json.loads(wt_path.read_text(encoding="utf-8"))
    naive = float(aud["mean_aspect_score"]["raw_shift_bgm_minus_base"])
    within = float(wt["within_title_shift_bgm_minus_mal_al"])
    ci_lo, ci_hi = float(wt["ci95_shift"][0]), float(wt["ci95_shift"][1])
    comp_bias = naive - within
    comp_pct = (comp_bias / naive * 100.0) if abs(naive) > 1e-6 else 0.0
    img, draw = _base_canvas(
        "BANGUMI ZH DOMAIN SHIFT DECOMPOSITION",
        f"Naive {naive:+.3f} vs True Within-Title {within:+.3f} (n={wt['n_pairs']})",
        f"95% CI [{ci_lo:+.3f}, {ci_hi:+.3f}]  •  {comp_pct:.1f}% catalog composition bias  •  OOF MAE {wt['oof_mae']['raw']:.3f} → {wt['oof_mae']['mean_shift']:.3f}",
        (251, 191, 36),
    )

    # Left panel: Decomposition bars (naive vs composition vs true ZH harshness)
    draw.text((64, 212), "Shift Decomposition (BGM − MAL/AL)", font=_font(20, True), fill=(226, 232, 240))
    lx_zero = 560
    scale_px = 210.0  # per 1.0 point
    decomp = [
        ("Naive cross-set", naive, (148, 163, 184)),
        ("Catalog comp. bias", comp_bias, (56, 189, 248)),
        ("True within-title", within, (251, 191, 36)),
    ]
    draw.line([(lx_zero, 250), (lx_zero, 430)], fill=(100, 116, 139), width=2)
    for idx, (lbl, val, col) in enumerate(decomp):
        y = 262 + idx * 58
        bw = max(6, int(abs(val) * scale_px))
        draw.text((64, y + 6), lbl, font=_font(18), fill=(226, 232, 240))
        draw.rounded_rectangle([lx_zero - bw, y, lx_zero, y + 34], radius=6, fill=col)
        if lbl == "True within-title":
            c_lo_x = lx_zero - int(abs(ci_lo) * scale_px)
            c_hi_x = lx_zero - int(abs(ci_hi) * scale_px)
            draw.line([(c_lo_x, y + 17), (c_hi_x, y + 17)], fill=(255, 255, 255), width=3)
            draw.line([(c_lo_x, y + 9), (c_lo_x, y + 25)], fill=(255, 255, 255), width=3)
            draw.line([(c_hi_x, y + 9), (c_hi_x, y + 25)], fill=(255, 255, 255), width=3)
            draw.text((min(lx_zero - bw, c_lo_x) - 72, y + 6), f"{val:+.3f}", font=_font(17, True), fill=col)
        else:
            draw.text((lx_zero - bw - 72, y + 6), f"{val:+.3f}", font=_font(17, True), fill=col)

    # Bottom left: 5-fold OOF MAE comparison
    draw.text((64, 462), "5-Fold OOF Calibration MAE (lower is better)", font=_font(18, True), fill=(226, 232, 240))
    mae_rows = [
        ("Raw", float(wt["oof_mae"]["raw"]), (251, 113, 133)),
        ("Mean Shift", float(wt["oof_mae"]["mean_shift"]), (52, 211, 153)),
        ("Affine", float(wt["oof_mae"]["affine"]), (56, 189, 248)),
    ]
    for i, (ml, mv, mc) in enumerate(mae_rows):
        bx = 64 + i * 175
        draw.rounded_rectangle([bx, 498, bx + 158, 566], radius=10, fill=(30, 41, 59), outline=mc, width=2)
        draw.text((bx + 14, 506), ml, font=_font(15), fill=(148, 163, 184))
        draw.text((bx + 14, 530), f"{mv:.3f}", font=_font(24, True), fill=mc)

    # Right panel: By-category within-title shifts
    per_cat_n = next(iter((wt.get("by_category_shift") or {}).values()), {}).get("n", 8)
    draw.text((648, 212), f"Within-Title Shift by Format (n={per_cat_n} each)", font=_font(20, True), fill=(226, 232, 240))
    cats = wt.get("by_category_shift") or {}
    rx_zero = 1090
    draw.line([(rx_zero, 250), (rx_zero, 540)], fill=(100, 116, 139), width=2)
    ordered = ["light_novel", "manhua", "manga", "web_novel", "manhwa"]
    for i, ck in enumerate(ordered):
        ent = cats.get(ck)
        if not ent:
            continue
        val = float(ent["mean_shift"])
        y = 264 + i * 54
        bw = max(6, int(abs(val) * 280))
        col = (251, 113, 133) if val <= -0.65 else ((251, 191, 36) if val <= -0.4 else (52, 211, 153))
        draw.text((648, y + 6), ck.replace("_", " ").title(), font=_font(18), fill=(226, 232, 240))
        draw.rounded_rectangle([rx_zero - bw, y, rx_zero, y + 32], radius=6, fill=col)
        draw.text((rx_zero - bw - 74, y + 5), f"{val:+.3f}", font=_font(17, True), fill=col)
    kw = wt.get("kruskal_wallis_by_category") or {}
    kw_txt = f"  •  KW H={kw['h_statistic']:.2f}, p={kw['p_value']:.3f}" if kw.get("p_value") is not None else ""
    draw.text((64, 580), f"External ρ vs BGM = {aud['external_validity']['spearman_vs_bgm_score']:.3f}  •  ρ(Q,G) = {aud['inter_model_2m']['spearman_rho']:.3f}{kw_txt}  •  All-pool: raw vs shifted", font=_font(14), fill=(148, 163, 184))
    img.save(OUT_DIR / "09_bangumi_within_title_shift.png", optimize=True)


def build_bangumi_plus271_impact_chart() -> None:
    imp_path = BASE_DIR / "public" / "data" / "reading_bangumi_impact_report.json"
    if not imp_path.exists():
        return
    imp = json.loads(imp_path.read_text(encoding="utf-8"))
    cb = imp.get("confidence_before") or {}
    ca = imp.get("confidence_after") or {}
    img, draw = _base_canvas(
        "READING EDITION  •  PAIRED BANGUMI IMPACT AUDIT",
        f"+{imp['newly_scored_count']} Real Bangumi Scores ({imp['with_bangumi_before']} → {imp['with_bangumi_after']} / {imp['total_titles']})",
        f"Global rank ρ = {imp['global_rank_spearman']}  •  High conf {cb.get('high', 0)} → {ca.get('high', 0)}  •  Low conf {cb.get('low', 0)} → {ca.get('low', 0)}",
        (52, 211, 153),
    )

    # Left panel: Confidence tiers before vs after
    draw.text((64, 212), "Confidence Tier Shift (1,024 titles)", font=_font(20, True), fill=(226, 232, 240))
    tiers = [
        ("High", int(cb.get("high", 0)), int(ca.get("high", 0)), (52, 211, 153)),
        ("Medium", int(cb.get("medium", 0)), int(ca.get("medium", 0)), (56, 189, 248)),
        ("Low", int(cb.get("low", 0)), int(ca.get("low", 0)), (251, 113, 133)),
    ]
    bar_x0 = 175
    max_bar = 310
    for idx, (lbl, b_val, a_val, col) in enumerate(tiers):
        y = 264 + idx * 88
        draw.text((64, y + 12), lbl, font=_font(19, True), fill=(226, 232, 240))
        bw_b = max(6, int((b_val / 800.0) * max_bar))
        bw_a = max(6, int((a_val / 800.0) * max_bar))
        draw.rounded_rectangle([bar_x0, y, bar_x0 + bw_b, y + 24], radius=5, fill=(71, 85, 105))
        draw.text((bar_x0 + bw_b + 10, y + 2), f"{b_val} before", font=_font(15), fill=(148, 163, 184))
        draw.rounded_rectangle([bar_x0, y + 30, bar_x0 + bw_a, y + 54], radius=5, fill=col)
        diff = a_val - b_val
        draw.text((bar_x0 + bw_a + 10, y + 32), f"{a_val} ({diff:+d})", font=_font(16, True), fill=col)

    # Right panel: Mean rank gain by format (diverging around zero)
    draw.text((612, 212), "Mean Rank Shift on Newly Scored Titles", font=_font(20, True), fill=(226, 232, 240))
    cats = imp.get("by_category") or {}
    ordered = sorted(cats.items(), key=lambda kv: float(kv[1].get("mean_rank_gain") or 0.0))
    zero_x = 1025
    draw.line([(zero_x, 252), (zero_x, 540)], fill=(100, 116, 139), width=2)
    scale_r = 1.9  # px per rank position
    for i, (ck, ent) in enumerate(ordered):
        gain = float(ent.get("mean_rank_gain") or 0.0)
        n_add = int(ent.get("n_added") or 0)
        y = 266 + i * 54
        bw = max(6, int(abs(gain) * scale_r))
        col = (52, 211, 153) if gain >= 0 else (251, 113, 133)
        draw.text((612, y + 6), f"{ck.replace('_', ' ').title()} (n={n_add})", font=_font(17), fill=(226, 232, 240))
        if gain >= 0:
            draw.rounded_rectangle([zero_x, y, zero_x + bw, y + 32], radius=6, fill=col)
            draw.text((zero_x + bw + 8, y + 6), f"{gain:+.1f}", font=_font(16, True), fill=col)
        else:
            draw.rounded_rectangle([zero_x - bw, y, zero_x, y + 32], radius=6, fill=col)
            draw.text((zero_x - bw - 60, y + 6), f"{gain:+.1f}", font=_font(16, True), fill=col)

    draw.text((64, 566), "Bangumi scores calibrate Western optimism: Manhwa −1.289 (BGM−ref) & Light Novels −1.192 drop hardest; Manga & Web Novels rise.", font=_font(15), fill=(148, 163, 184))
    img.save(OUT_DIR / "10_bangumi_plus271_impact.png", optimize=True)


def build_studio_genre_specialization_chart() -> None:
    rep_path = BASE_DIR / "public" / "data" / "studio_genre_specialization.json"
    if not rep_path.exists():
        return
    rep = json.loads(rep_path.read_text(encoding="utf-8"))
    # Select 10 well-known top studios with strong contrast (high mean CQI, >=14 titles)
    studios = [s for s in rep["studios"] if s.get("total_titles", 0) >= 14 and s.get("signature_genre") and s.get("weakest_genre")][:10]
    img, draw = _base_canvas(
        "EMPIRICAL BAYES STUDIO × GENRE SPECIALIZATION (k=4.0)",
        f"Signature vs Weakest Genres Across {rep['studios_count']} Studios ({rep['pairs_count']} Pairs)",
        "Within-studio EB residual vs genre baseline • positive = studio punches above its own average",
        (56, 189, 248),
    )

    x_min, x_max = -0.32, 0.34
    x0, x1 = 360, 1110
    sx = lambda v: int(x0 + ((max(x_min, min(x_max, v)) - x_min) / (x_max - x_min)) * (x1 - x0))
    for tick in (-0.3, -0.2, -0.1, 0.0, 0.1, 0.2, 0.3):
        tx = sx(tick)
        draw.line([(tx, 206), (tx, 542)], fill=(148, 163, 184) if tick == 0.0 else (30, 41, 59), width=2 if tick == 0.0 else 1)
        draw.text((tx - 18, 548), f"{tick:+.1f}", font=_font(14), fill=(148, 163, 184) if tick == 0.0 else (100, 116, 139))

    for i, st in enumerate(studios):
        y = 224 + i * 32
        sig = st["signature_genre"]
        wk = st["weakest_genre"]
        sv = float(sig["eb_specialization"])
        wv = float(wk["eb_specialization"])
        label = f"{st['studio'][:22]} (n={st['total_titles']})"
        draw.text((64, y - 9), label, font=_font(16, True), fill=(226, 232, 240))
        # Connecting dumbbell line
        draw.line([(sx(wv), y), (sx(sv), y)], fill=(71, 85, 105), width=3)
        # Weakest dot (left, rose)
        draw.ellipse([sx(wv) - 7, y - 7, sx(wv) + 7, y + 7], fill=(251, 113, 133))
        draw.text((sx(wv) - 10 - draw.textlength(wk["genre"][:12], font=_font(12)), y - 8), wk["genre"][:12], font=_font(12), fill=(253, 164, 175))
        # Signature dot (right, emerald)
        draw.ellipse([sx(sv) - 7, y - 7, sx(sv) + 7, y + 7], fill=(52, 211, 153))
        draw.text((sx(sv) + 12, y - 8), f"{sig['genre'][:12]} {sv:+.2f}", font=_font(12, True), fill=(110, 231, 183))

    draw.ellipse([785, 608, 797, 620], fill=(251, 113, 133))
    draw.text((805, 605), "Weakest genre", font=_font(15), fill=(253, 164, 175))
    draw.ellipse([935, 608, 947, 620], fill=(52, 211, 153))
    draw.text((955, 605), "Signature genre", font=_font(15), fill=(110, 231, 183))
    draw.text((64, 574), "Reading Edition contrasts opposite decade trend: Bangumi −1.160 (1990s→2020s) vs Anime +0.321; see Insights page.", font=_font(14), fill=(148, 163, 184))
    img.save(OUT_DIR / "11_studio_genre_specialization.png", optimize=True)


def build_most_divisive_chart() -> None:
    rep_path = BASE_DIR / "public" / "data" / "most_divisive_report.json"
    inf_path = BASE_DIR / "public" / "data" / "reading_vs_anime_inflation_report.json"
    if not rep_path.exists():
        return
    rep = json.loads(rep_path.read_text(encoding="utf-8"))
    inf = json.loads(inf_path.read_text(encoding="utf-8")) if inf_path.exists() else {}
    img, draw = _base_canvas(
        "CULTURAL POLARIZATION & ABSA SPLIT  •  1960–2026",
        f"Most Divisive Notable Anime (n={rep['notable_count']:,} ≥25k Members)",
        "Composite index combining |East − West z-gap| and blind Qwen ↔ Gemini 5D ABSA disagreement",
        (244, 63, 94),
    )

    # Left panel: Scatter E-W vs ABSA MAE
    draw.rounded_rectangle([64, 212, 650, 562], radius=18, fill=(9, 13, 22), outline=(51, 65, 85), width=2)
    draw.text((86, 228), "East − West z-gap vs ABSA MAE (Top 60 Polarized)", font=_font(16, True), fill=(226, 232, 240))
    px0, px1, py0, py1 = 104, 622, 268, 520
    ew_min, ew_max = -2.0, 2.0
    mae_min, mae_max = 0.0, 7.8
    px = lambda v: int(px0 + ((max(ew_min, min(ew_max, v)) - ew_min) / (ew_max - ew_min)) * (px1 - px0))
    py = lambda v: int(py1 - ((max(mae_min, min(mae_max, v)) - mae_min) / (mae_max - mae_min)) * (py1 - py0))
    # Axes
    draw.line([(px(0.0), py0), (px(0.0), py1)], fill=(71, 85, 105), width=2)
    draw.line([(px0, py1), (px1, py1)], fill=(71, 85, 105), width=2)
    for t in (-1.5, 0.0, 1.5):
        draw.text((px(t) - 14, py1 + 6), f"{t:+.1f}", font=_font(12), fill=(100, 116, 139))
    for t in (0, 2, 4, 6):
        draw.text((px0 - 24, py(t) - 7), str(t), font=_font(12), fill=(100, 116, 139))
    draw.text((px0 + 6, py1 + 22), "← West favored", font=_font(12), fill=(253, 164, 175))
    draw.text((px1 - 92, py1 + 22), "East favored →", font=_font(12), fill=(110, 231, 183))

    pts = rep.get("spotlight_scatter") or []
    for pt in pts:
        if pt.get("ew") is None or pt.get("mae") is None:
            continue
        ew = float(pt["ew"])
        mae = float(pt["mae"])
        col = (52, 211, 153) if ew > 0.3 else ((251, 113, 133) if ew < -0.3 else (251, 191, 36))
        cx, cy = px(ew), py(mae)
        draw.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=col)

    # Annotate 3 extremes with crisp marker rings & non-overlapping labels
    top_ov = (rep.get("most_divisive_overall") or [])[:1]
    east_top = (rep.get("east_cult_classics") or [])[:1]
    west_top = (rep.get("west_favored_outliers") or [])[:1]
    if top_ov and top_ov[0].get("absa_mae") is not None:
        x = top_ov[0]
        cx, cy = px(float(x["east_minus_west"])), py(float(x["absa_mae"]))
        draw.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], outline=(255, 255, 255), width=2)
        draw.text((cx + 12, cy - 9), "No Game, No Life", font=_font(12, True), fill=(110, 231, 183))
    if east_top and east_top[0].get("absa_mae") is not None:
        x = east_top[0]
        cx, cy = px(float(x["east_minus_west"])), py(float(x["absa_mae"]))
        draw.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], outline=(255, 255, 255), width=2)
        draw.line([(cx, cy - 8), (cx - 18, 378)], fill=(148, 163, 184), width=1)
        draw.text((cx - 88, 358), "FMAB 4-Koma", font=_font(12, True), fill=(110, 231, 183))
    if west_top and west_top[0].get("absa_mae") is not None:
        x = west_top[0]
        cx, cy = px(float(x["east_minus_west"])), py(float(x["absa_mae"]))
        draw.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], outline=(255, 255, 255), width=2)
        draw.text((cx + 14, cy - 8), "Gintama FINAL", font=_font(12, True), fill=(253, 164, 175))

    def _fit_title(text: str, max_px: float, fnt: ImageFont.FreeTypeFont | ImageFont.ImageFont) -> str:
        if draw.textlength(text, font=fnt) <= max_px:
            return text
        words = text.split()
        out = ""
        for w in words:
            cand = f"{out} {w}".strip()
            if draw.textlength(cand + "…", font=fnt) <= max_px:
                out = cand
            else:
                break
        if not out:
            out = text[:20]
        return out.rstrip(":-,") + "…"

    # Right panel: Top 4 East Cult & Top 4 West Favored bars
    bar_fnt = _font(13)
    draw.rounded_rectangle([672, 212, 1136, 562], radius=18, fill=(9, 13, 22), outline=(51, 65, 85), width=2)
    draw.text((696, 228), "Extreme Cultural Gaps (East − West z)", font=_font(16, True), fill=(226, 232, 240))
    draw.text((696, 260), "East Cult Classics (+)", font=_font(13, True), fill=(52, 211, 153))
    for i, r in enumerate((rep.get("east_cult_classics") or [])[:4]):
        y = 286 + i * 31
        nm = _fit_title(str(r["en"]), 240.0, bar_fnt)
        val = float(r["east_minus_west"])
        bw = max(6, int((val / 2.0) * 110))
        draw.text((696, y), nm, font=bar_fnt, fill=(226, 232, 240))
        draw.rounded_rectangle([948, y + 2, 948 + bw, y + 18], radius=4, fill=(52, 211, 153))
        draw.text((948 + bw + 6, y), f"{val:+.2f}", font=_font(12, True), fill=(110, 231, 183))

    draw.text((696, 418), "West Favored Outliers (−)", font=_font(13, True), fill=(251, 113, 133))
    for i, r in enumerate((rep.get("west_favored_outliers") or [])[:4]):
        y = 444 + i * 28
        nm = _fit_title(str(r["en"]), 240.0, bar_fnt)
        val = float(r["east_minus_west"])
        bw = max(6, int((abs(val) / 2.0) * 110))
        draw.text((696, y), nm, font=bar_fnt, fill=(226, 232, 240))
        draw.rounded_rectangle([948, y + 2, 948 + bw, y + 18], radius=4, fill=(251, 113, 133))
        draw.text((948 + bw + 6, y), f"{val:+.2f}", font=_font(12, True), fill=(253, 164, 175))

    comp = inf.get("comparable_1990s_to_2020s") or {}
    al_c = comp.get("anilist") or {}
    bg_c = comp.get("bangumi") or {}
    if al_c and bg_c:
        note = (
            f"1990s→2020s Inflation vs Deflation: Anime AL {al_c['anime_1990s_to_2020s']:+.2f} / BGM {bg_c['anime_1990s_to_2020s']:+.2f}  "
            f"vs Reading AL {al_c['reading_1990s_to_2020s']:+.2f} / BGM {bg_c['reading_1990s_to_2020s']:+.2f}"
        )
        draw.text((64, 576), note, font=_font(14), fill=(148, 163, 184))
    img.save(OUT_DIR / "12_most_divisive_1960_2026.png", optimize=True)


def build_reading_vs_anime_trends_chart() -> None:
    rep_path = BASE_DIR / "public" / "data" / "reading_vs_anime_inflation_report.json"
    if not rep_path.exists():
        return
    rep = json.loads(rep_path.read_text(encoding="utf-8"))
    comp = rep["comparable_1990s_to_2020s"]
    img, draw = _base_canvas(
        "OPPOSITE-SIGN CROSS-ERA TREND  •  1990s → 2020s",
        "Anime Scores Inflate While Reading Scores Deflate",
        f"Bangumi: Anime {comp['bangumi']['anime_1990s_to_2020s']:+.3f} vs Reading {comp['bangumi']['reading_1990s_to_2020s']:+.3f}  •  AniList: {comp['anilist']['anime_1990s_to_2020s']:+.3f} vs {comp['anilist']['reading_1990s_to_2020s']:+.3f}",
        (34, 211, 238),
    )
    eras = ["1990s", "2000s", "2010s", "2020s"]
    a_map = {r["decade"]: r for r in rep["anime_rows"]}
    r_map = {r["decade"]: r for r in rep["reading_rows"]}
    x0, x1, y0, y1 = 100, 790, 224, 520
    vmin, vmax = 6.3, 8.6
    sx = lambda i: int(x0 + (i / (len(eras) - 1)) * (x1 - x0))
    sy = lambda v: int(y1 - ((max(vmin, min(vmax, v)) - vmin) / (vmax - vmin)) * (y1 - y0))

    draw.rounded_rectangle([64, 208, 825, 566], radius=18, fill=(9, 13, 22), outline=(51, 65, 85), width=2)
    for tick in (6.5, 7.0, 7.5, 8.0, 8.5):
        ty = sy(tick)
        draw.line([(x0, ty), (x1, ty)], fill=(30, 41, 59), width=1)
        draw.text((x0 - 38, ty - 8), f"{tick:.1f}", font=_font(13), fill=(100, 116, 139))
    for i, era in enumerate(eras):
        tx = sx(i)
        draw.line([(tx, y0), (tx, y1)], fill=(20, 30, 48), width=1)
        draw.text((tx - 24, y1 + 12), era, font=_font(15, True), fill=(203, 213, 225))

    def _draw_series(src_map: dict, key: str, col: tuple[int, int, int], dashed: bool) -> None:
        pts = [(sx(i), sy(float(src_map[e][key]))) for i, e in enumerate(eras) if e in src_map and src_map[e].get(key) is not None]
        for j in range(len(pts) - 1):
            p1, p2 = pts[j], pts[j + 1]
            if dashed:
                steps = 12
                for st in range(0, steps, 2):
                    t1, t2 = st / steps, min(1.0, (st + 1.2) / steps)
                    q1 = (int(p1[0] + (p2[0] - p1[0]) * t1), int(p1[1] + (p2[1] - p1[1]) * t1))
                    q2 = (int(p1[0] + (p2[0] - p1[0]) * t2), int(p1[1] + (p2[1] - p1[1]) * t2))
                    draw.line([q1, q2], fill=col, width=4)
            else:
                draw.line([p1, p2], fill=col, width=4)
        for px, py in pts:
            if dashed:
                draw.ellipse([px - 6, py - 6, px + 6, py + 6], fill=(9, 13, 22), outline=col, width=3)
            else:
                draw.ellipse([px - 6, py - 6, px + 6, py + 6], fill=col)

    _draw_series(a_map, "anilist_mean", (34, 211, 238), False)
    _draw_series(r_map, "anilist_mean", (34, 211, 238), True)
    _draw_series(a_map, "bangumi_mean", (251, 113, 133), False)
    _draw_series(r_map, "bangumi_mean", (251, 113, 133), True)

    # Right summary card
    draw.rounded_rectangle([848, 208, 1136, 566], radius=18, fill=(9, 13, 22), outline=(51, 65, 85), width=2)
    draw.text((870, 230), "1990s → 2020s Δ", font=_font(20, True), fill=(248, 250, 252))
    rows_card = [
        ("AniList Anime", comp["anilist"]["anime_1990s_to_2020s"], (34, 211, 238)),
        ("AniList Reading", comp["anilist"]["reading_1990s_to_2020s"], (125, 211, 252)),
        ("Bangumi Anime", comp["bangumi"]["anime_1990s_to_2020s"], (251, 113, 133)),
        ("Bangumi Reading", comp["bangumi"]["reading_1990s_to_2020s"], (253, 164, 175)),
        ("CQI Anime", comp["cqi"]["anime_1990s_to_2020s"], (52, 211, 153)),
        ("CQI Reading", comp["cqi"]["reading_1990s_to_2020s"], (110, 231, 183)),
    ]
    for i, (lbl, val, col) in enumerate(rows_card):
        y = 282 + i * 44
        draw.text((870, y), lbl, font=_font(15), fill=(203, 213, 225))
        draw.text((1038, y), f"{float(val):+.3f}", font=_font(16, True), fill=col)

    draw.text((64, 578), "Solid = Anime (n=3,835)  •  Dashed / hollow dots = Reading Edition (n=1,016 dated)  •  Observed scores only", font=_font(14), fill=(148, 163, 184))
    img.save(OUT_DIR / "13_reading_vs_anime_trends.png", optimize=True)


def build_length_format_chart() -> None:
    rep_path = BASE_DIR / "public" / "data" / "length_format_report.json"
    if not rep_path.exists():
        return
    rep = json.loads(rep_path.read_text(encoding="utf-8"))
    svs = rep["standalone_vs_sequel"]
    tv_dec = rep["tv_episodes_by_decade"]
    img, draw = _base_canvas(
        "LENGTH, FORMAT & SEQUEL BIAS AUDIT  •  1960–2026",
        f"TV Series Shrank 4.5× in 6 Decades & Sequels Swing Δ by {svs['sequel']['delta_mean'] - svs['standalone']['delta_mean']:+.3f}",
        f"Mean TV episodes: 1960s {tv_dec[0]['mean_episodes']:.1f} → 2020s {tv_dec[-1]['mean_episodes']:.1f}  •  Standalone n={svs['standalone']['n']} vs Sequel n={svs['sequel']['n']}",
        (251, 191, 36),
    )

    # Left panel: TV mean episodes by decade
    draw.rounded_rectangle([64, 212, 608, 560], radius=18, fill=(9, 13, 22), outline=(51, 65, 85), width=2)
    draw.text((88, 232), "Mean TV Episodes per Season / Series", font=_font(18, True), fill=(226, 232, 240))
    max_ep = 70.0
    step = 468 / max(1, len(tv_dec))
    for i, d in enumerate(tv_dec):
        cx = int(96 + step * i + step * 0.5)
        bw = int(step * 0.58)
        ep = float(d["mean_episodes"])
        bh = max(8, int((ep / max_ep) * 215))
        draw.rounded_rectangle([cx - bw // 2, 492 - bh, cx + bw // 2, 492], radius=6, fill=(251, 191, 36))
        draw.text((cx - 18, 492 - bh - 24), f"{ep:.1f}", font=_font(14, True), fill=(253, 224, 71))
        draw.text((cx - 22, 502), d["decade"], font=_font(13, True), fill=(203, 213, 225))
        draw.text((cx - 18, 522), f"n={d['n']}", font=_font(12), fill=(100, 116, 139))

    # Right panel: Standalone vs Sequel (CQI vs MAL)
    draw.rounded_rectangle([636, 212, 1136, 560], radius=18, fill=(9, 13, 22), outline=(51, 65, 85), width=2)
    draw.text((660, 232), "Honest CQI vs Raw MAL: Standalone vs Sequel", font=_font(18, True), fill=(226, 232, 240))
    x0, x1 = 680, 1085
    smin, smax = 7.0, 8.2
    sx = lambda v: int(x0 + ((max(smin, min(smax, v)) - smin) / (smax - smin)) * (x1 - x0))
    for tk in (7.0, 7.4, 7.8, 8.2):
        tx = sx(tk)
        draw.line([(tx, 290), (tx, 492)], fill=(30, 41, 59), width=1)
        draw.text((tx - 12, 498), f"{tk:.1f}", font=_font(13), fill=(100, 116, 139))
    groups = [
        (f"Standalone (n={svs['standalone']['n']})", svs["standalone"], 340, (52, 211, 153)),
        (f"Sequel (n={svs['sequel']['n']})", svs["sequel"], 430, (251, 113, 133)),
    ]
    for lbl, g, y, col in groups:
        draw.text((660, y - 50), f"{lbl}  •  Δ = {g['delta_mean']:+.3f}  •  Ret {g['retention_mean']:.1f}%", font=_font(15, True), fill=col)
        cqi_v, mal_v = float(g["cqi_mean"]), float(g["mal_mean"])
        draw.line([(sx(mal_v), y), (sx(cqi_v), y)], fill=col, width=6)
        draw.ellipse([sx(mal_v) - 9, y - 9, sx(mal_v) + 9, y + 9], fill=(148, 163, 184))
        draw.ellipse([sx(cqi_v) - 9, y - 9, sx(cqi_v) + 9, y + 9], fill=col)
        draw.text((sx(mal_v) - 22, y + 14), f"MAL {mal_v:.2f}", font=_font(12), fill=(203, 213, 225))
        draw.text((sx(cqi_v) - 22, y + 14 if abs(sx(cqi_v) - sx(mal_v)) > 85 else y - 28), f"CQI {cqi_v:.2f}", font=_font(12, True), fill=col)

    draw.text((64, 576), "1-ep & 2–6 ep OVAs get the biggest CQI lift (+0.483 / +0.460) and East preference (+0.789 / +0.760).", font=_font(14), fill=(148, 163, 184))
    img.save(OUT_DIR / "14_length_and_format_effect.png", optimize=True)


def build_franchise_sequel_decay_chart() -> None:
    rep_path = BASE_DIR / "public" / "data" / "franchise_sequel_decay_report.json"
    if not rep_path.exists():
        return
    rep = json.loads(rep_path.read_text(encoding="utf-8"))
    steps = rep.get("by_step") or []
    ov = rep.get("overall_paired") or {}
    img, draw = _base_canvas(
        "WITHIN-FRANCHISE PAIRED SEQUEL AUDIT  •  1960–2026",
        f"Within Same IP: MAL Rises {ov.get('mean_d_mal', 0):+.3f} While CQI Drops {ov.get('mean_d_cqi', 0):+.3f}",
        f"{rep['franchises_count']} franchises, {rep['paired_sequels_count']} paired sequels vs own S1 root  •  Ex-funnel discount: {ov.get('mean_d_cqi_ex_discount', 0):+.3f}",
        (168, 85, 247),
    )

    # Left panel: Step bars (dMAL vs dCQI ex-discount vs dCQI raw)
    draw.rounded_rectangle([64, 212, 706, 560], radius=18, fill=(9, 13, 22), outline=(51, 65, 85), width=2)
    draw.text((88, 232), "Mean Paired Change vs Own Root (S1)", font=_font(18, True), fill=(226, 232, 240))
    zy = 382
    vmin, vmax = -0.34, 0.16
    sy = lambda v: int(zy - (max(vmin, min(vmax, v)) / 0.34) * 120) if v < 0 else int(zy - (max(vmin, min(vmax, v)) / 0.34) * 120)
    draw.line([(96, zy), (674, zy)], fill=(148, 163, 184), width=2)
    for tk in (-0.30, -0.20, -0.10, 0.0, 0.10):
        ty = sy(tk)
        if tk != 0.0:
            draw.line([(96, ty), (674, ty)], fill=(30, 41, 59), width=1)
        draw.text((70, ty - 7), f"{tk:+.1f}", font=_font(11), fill=(100, 116, 139))

    step_w = 520 / max(1, len(steps))
    for i, s in enumerate(steps):
        gx = int(128 + step_w * i + step_w * 0.5)
        bw = 36
        vals = [
            (float(s["mean_d_mal"]), (52, 211, 153), -44),
            (float(s["mean_d_cqi_ex_discount"]), (56, 189, 248), 0),
            (float(s["mean_d_cqi"]), (251, 113, 133), 44),
        ]
        for val, col, dx in vals:
            bx0, bx1 = gx + dx - bw // 2, gx + dx + bw // 2
            y1, y2 = min(zy, sy(val)), max(zy, sy(val))
            draw.rounded_rectangle([bx0, y1, bx1, max(y1 + 4, y2)], radius=4, fill=col)
            ty = y1 - 18 if val >= 0 else y2 + 4
            draw.text((bx0 - 4, ty), f"{val:+.2f}", font=_font(11, True), fill=col)
        draw.text((gx - 42, 514), f"{s['step']}", font=_font(13, True), fill=(226, 232, 240))
        draw.text((gx - 38, 534), f"n={s['n_pairs']} • {round(s['median_mem_ratio']*100)}%", font=_font(11), fill=(148, 163, 184))

    # Legend inside left panel top right
    lx = 382
    for lbl, col in [("ΔMAL", (52, 211, 153)), ("ΔCQI ex-disc", (56, 189, 248)), ("ΔCQI raw", (251, 113, 133))]:
        draw.rectangle([lx, 266, lx + 12, 278], fill=col)
        draw.text((lx + 16, 264), lbl, font=_font(12), fill=(203, 213, 225))
        lx += 108 if "ex" in lbl else 68

    # Right panel: beat-root % and funnel survival swing
    draw.rounded_rectangle([728, 212, 1136, 560], radius=18, fill=(9, 13, 22), outline=(51, 65, 85), width=2)
    draw.text((752, 232), "Share Beating Own Root (S1)", font=_font(17, True), fill=(226, 232, 240))
    for i, s in enumerate(steps):
        y = 282 + i * 80
        draw.text((752, y), f"{s['step']}  (survive {round(s['median_mem_ratio']*100)}%)", font=_font(13, True), fill=(203, 213, 225))
        bm = float(s["pct_beat_root_mal"])
        bc = float(s["pct_beat_root_cqi"])
        draw.rounded_rectangle([752, y + 22, 752 + int(bm * 2.8), y + 38], radius=4, fill=(52, 211, 153))
        draw.text((752 + int(bm * 2.8) + 8, y + 21), f"MAL {bm:.1f}%", font=_font(12, True), fill=(110, 231, 183))
        draw.rounded_rectangle([752, y + 44, 752 + int(bc * 2.8), y + 60], radius=4, fill=(251, 113, 133))
        draw.text((752 + int(bc * 2.8) + 8, y + 43), f"CQI {bc:.1f}%", font=_font(12, True), fill=(253, 164, 175))

    draw.text((64, 576), "Explicit funnel attrition discount explains −0.075 of −0.207; remaining −0.132 comes from cross-platform & review signals.", font=_font(14), fill=(148, 163, 184))
    img.save(OUT_DIR / "15_franchise_sequel_decay.png", optimize=True)


def build_absa_impact_chart() -> None:
    rep_path = BASE_DIR / "public" / "data" / "absa_impact_report.json"
    if not rep_path.exists():
        return
    rep = json.loads(rep_path.read_text(encoding="utf-8"))
    by_id = {t["id"]: t for t in (rep.get("targets") or [])}
    t_ew = by_id.get("east_minus_west")
    t_dm = by_id.get("delta_vs_mal")
    if not t_ew or not t_dm:
        return
    img, draw = _base_canvas(
        "5D ABSA ASPECT IMPACT DECOMPOSITION  •  RIDGE + BOOTSTRAP",
        "Animation Drives Western Lift & MAL Bonus Over East/CQI",
        f"Standardized β (95% bootstrap CI, B=400)  •  E−W CV-R²={t_ew['cv5_r2']:.3f} (n={t_ew['n']})  •  CQI−MAL CV-R²={t_dm['cv5_r2']:.3f} (n={t_dm['n']})",
        (34, 211, 238),
    )

    def _draw_forest(x_box: int, title: str, target: dict, sub: str) -> None:
        draw.rounded_rectangle([x_box, 212, x_box + 520, 560], radius=18, fill=(9, 13, 22), outline=(51, 65, 85), width=2)
        draw.text((x_box + 22, 230), title, font=_font(17, True), fill=(226, 232, 240))
        draw.text((x_box + 22, 255), sub, font=_font(12), fill=(148, 163, 184))
        bmin, bmax = -0.22, 0.12
        px0, px1 = x_box + 135, x_box + 478
        sx = lambda v: int(px0 + ((max(bmin, min(bmax, v)) - bmin) / (bmax - bmin)) * (px1 - px0))
        zx = sx(0.0)
        draw.line([(zx, 290), (zx, 512)], fill=(148, 163, 184), width=2)
        for tk in (-0.2, -0.1, 0.0, 0.1):
            tx = sx(tk)
            draw.line([(tx, 290), (tx, 512)], fill=(30, 41, 59), width=1)
            draw.text((tx - 14, 518), f"{tk:+.1f}", font=_font(11), fill=(100, 116, 139))
        for i, row in enumerate(target["aspects"]):
            y = 314 + i * 40
            b = float(row["beta_std"])
            lo, hi = float(row["ci95"][0]), float(row["ci95"][1])
            sig = bool(row["significant_95"])
            col = ((52, 211, 153) if b > 0 else (251, 113, 133)) if sig else (148, 163, 184)
            draw.text((x_box + 22, y - 9), row["aspect"].title(), font=_font(14, True), fill=(226, 232, 240))
            draw.line([(sx(lo), y), (sx(hi), y)], fill=col, width=4)
            draw.ellipse([sx(b) - 7, y - 7, sx(b) + 7, y + 7], fill=col)
            lbl_x = sx(hi) + 8 if b >= 0 else sx(lo) - 58
            if lbl_x < px0 - 6:
                lbl_x = sx(hi) + 8
            draw.text((lbl_x, y - 8), f"{b:+.3f}{'*' if sig else ''}", font=_font(11, True), fill=col)

    _draw_forest(64, "East − West Z-Gap", t_ew, "← West higher   •   East higher →")
    _draw_forest(616, "Honest CQI − MAL", t_dm, "← MAL rewards more   •   CQI rewards more →")
    draw.text((64, 576), "* 95% bootstrap CI excludes 0  •  Notable E−W (≥25k, n=953): Animation −0.122*, Pacing +0.047* (East leans pacing).", font=_font(14), fill=(148, 163, 184))
    img.save(OUT_DIR / "16_absa_impact_decomposition.png", optimize=True)


def build_lopo_ablation_chart() -> None:
    rep_path = BASE_DIR / "public" / "data" / "lopo_ablation_report.json"
    if not rep_path.exists():
        return
    rep = json.loads(rep_path.read_text(encoding="utf-8"))
    anime_rows = sorted(rep.get("anime_lopo_5of5_subset") or [], key=lambda r: -float(r["top50_churn_pct"] or 0))
    read_rows = sorted(rep.get("reading_lopo_3plus_subset") or [], key=lambda r: -float(r["top50_churn_pct"] or 0))
    if not anime_rows or not read_rows:
        return
    img, draw = _base_canvas(
        "LEAVE-ONE-PLATFORM-OUT ABLATION  •  OBSERVED Z-SCORES",
        "Filmarks Leads Anime Uniqueness; Bangumi Leads Reading",
        f"Top-50 churn % & Spearman ρ when dropping each platform  •  Anime 5/5 n={rep['anime_5of5_subset_n']}  •  Reading 3+ n={rep['reading_3plus_subset_n']}",
        (56, 189, 248),
    )

    def _draw_panel(x_box: int, title: str, rows: list, accent: tuple[int, int, int], max_c: float) -> None:
        plat_names = {"mal": "MAL", "anilist": "AniList", "bangumi": "Bangumi", "anidb": "AniDB", "filmarks": "Filmarks", "shikimori": "Shikimori", "mangadex": "MangaDex"}
        draw.rounded_rectangle([x_box, 212, x_box + 520, 560], radius=18, fill=(9, 13, 22), outline=(51, 65, 85), width=2)
        draw.text((x_box + 22, 232), title, font=_font(17, True), fill=(226, 232, 240))
        draw.text((x_box + 22, 256), "Top-50 Churn (%) when removed (higher = more unique signal)", font=_font(12), fill=(148, 163, 184))
        for i, r in enumerate(rows):
            y = 304 + i * 48
            dp = str(r["dropped_platform"]).lower()
            lbl = f"-{plat_names.get(dp, dp.title())}"
            churn = float(r.get("top50_churn_pct") or 0)
            rho = float(r.get("spearman_rho") or 0)
            bar_w = int(max(4, (churn / max_c) * 265))
            draw.text((x_box + 22, y + 3), lbl, font=_font(14, True), fill=(226, 232, 240))
            draw.rounded_rectangle([x_box + 128, y, x_box + 128 + 265, y + 26], radius=6, fill=(30, 41, 59))
            draw.rounded_rectangle([x_box + 128, y, x_box + 128 + bar_w, y + 26], radius=6, fill=accent if i == 0 else (99, 102, 241))
            draw.text((x_box + 404, y + 3), f"{churn:.0f}%  ρ={rho:.3f}", font=_font(12, True), fill=(241, 245, 249))

    _draw_panel(64, "Anime 5/5 Platforms (West/East balanced)", anime_rows, (34, 211, 238), 28.0)
    _draw_panel(616, "Reading Edition 3+ Platforms (equal-weight)", read_rows, (251, 191, 36), 28.0)
    draw.text((64, 576), "Zero synthetic imputation: every removal recomputes consensus strictly from remaining observed platforms.", font=_font(14), fill=(148, 163, 184))
    img.save(OUT_DIR / "17_lopo_ablation.png", optimize=True)


def build_era_calibration_stability_chart() -> None:
    rep_path = BASE_DIR / "public" / "data" / "era_calibration_stability_report.json"
    if not rep_path.exists():
        return
    rep = json.loads(rep_path.read_text(encoding="utf-8"))
    eras = rep.get("eras") or []
    if len(eras) < 4:
        return
    img, draw = _base_canvas(
        "ERA CALIBRATION STABILITY  •  BOOTSTRAP 95% CI",
        "Strictly Monotonic Old-Era Relief Across 67 Years",
        f"Mean (Honest CQI − MAL) with 95% bootstrap CI  •  n={rep['total_titles']} unique anime (1960–2026)",
        (52, 211, 153),
    )
    draw.rounded_rectangle([64, 212, 1136, 560], radius=18, fill=(9, 13, 22), outline=(51, 65, 85), width=2)
    px0, px1 = 220, 1080
    vmin, vmax = -0.25, 0.62
    sx = lambda v: int(px0 + ((max(vmin, min(vmax, v)) - vmin) / (vmax - vmin)) * (px1 - px0))
    zx = sx(0.0)
    draw.line([(zx, 260), (zx, 505)], fill=(148, 163, 184), width=2)
    for tk in (-0.2, 0.0, 0.2, 0.4, 0.6):
        tx = sx(tk)
        draw.line([(tx, 260), (tx, 505)], fill=(30, 41, 59), width=1)
        draw.text((tx - 16, 514), f"{tk:+.1f}", font=_font(12), fill=(100, 116, 139))
    labels = {
        "pre_2001": "Pre-2001",
        "2001_2009": "2001–2009",
        "2010_2019": "2010–2019",
        "2020_2026": "2020–2026",
    }
    for i, e in enumerate(eras):
        y = 296 + i * 56
        m = float(e["delta_cqi_minus_mal_mean"])
        lo, hi = float(e["delta_ci95"][0]), float(e["delta_ci95"][1])
        col = (52, 211, 153) if m >= 0 else (251, 113, 133)
        draw.text((90, y - 14), labels.get(e["era"], e["era"]), font=_font(15, True), fill=(248, 250, 252))
        draw.text((90, y + 6), f"n={e['n_titles']} • ρ={e['spearman_east_west']}", font=_font(11), fill=(148, 163, 184))
        draw.line([(sx(lo), y), (sx(hi), y)], fill=col, width=5)
        draw.ellipse([sx(m) - 8, y - 8, sx(m) + 8, y + 8], fill=col)
        tx = sx(hi) + 14
        draw.text((tx, y - 9), f"{m:+.3f} [{lo:+.2f}, {hi:+.2f}]", font=_font(12, True), fill=col)
    draw.text((64, 576), "East–West agreement stays high in classics (ρ=0.79) and cools in recent seasons (ρ=0.56) where hype diverges most.", font=_font(14), fill=(148, 163, 184))
    img.save(OUT_DIR / "18_era_calibration_stability.png", optimize=True)


def build_rating_decay_oot_2022_2023_chart() -> None:
    rep_path = BASE_DIR / "public" / "data" / "rating_decay_oot_2022_2023.json"
    if not rep_path.exists():
        return
    rep = json.loads(rep_path.read_text(encoding="utf-8"))
    cohorts = rep.get("cohorts") or {}
    rows = [
        ("2016–19 Clean OOT", cohorts.get("clean_2016_2019") or {}, (52, 211, 153)),
        ("2020–21 Mixed Sort", cohorts.get("post_2020_2021") or {}, (251, 191, 36)),
        ("2022–23 Matured 2026", cohorts.get("new_2022_2023") or {}, (56, 189, 248)),
        ("2020–23 All Post-2020", cohorts.get("all_2020_2023") or {}, (168, 85, 247)),
    ]
    rows = [r for r in rows if r[1].get("n", 0) > 0]
    if not rows:
        return
    c22 = cohorts.get("new_2022_2023") or {}
    img, draw = _base_canvas(
        "OUT-OF-TIME RATING DECAY EXTENSION  •  2022–2023 COHORTS",
        f"Raw Jump vs Secular-Centered Drift (+2..4y, 2022–23 n={c22.get('n', 0)})",
        f"Frozen 2006–2019 Ridge weights evaluated strictly OOT  •  2022–23 centered ρ={c22.get('spearman_rho_centered', 0):.3f}",
        (56, 189, 248),
    )
    draw.rounded_rectangle([64, 212, 1136, 560], radius=18, fill=(9, 13, 22), outline=(51, 65, 85), width=2)
    draw.text((88, 232), "Mean +2..4y Drift: Raw (sort-shifted) vs Secular Year-Centered", font=_font(17, True), fill=(226, 232, 240))
    px0, px1 = 290, 960
    vmin, vmax = -0.6, 1.4
    sx = lambda v: int(px0 + ((max(vmin, min(vmax, v)) - vmin) / (vmax - vmin)) * (px1 - px0))
    zx = sx(0.0)
    draw.line([(zx, 275), (zx, 505)], fill=(148, 163, 184), width=2)
    for tk in (-0.4, 0.0, 0.4, 0.8, 1.2):
        tx = sx(tk)
        draw.line([(tx, 275), (tx, 505)], fill=(30, 41, 59), width=1)
        draw.text((tx - 16, 514), f"{tk:+.1f}", font=_font(12), fill=(100, 116, 139))
    for i, (lbl, c, col) in enumerate(rows):
        y = 308 + i * 54
        raw_m = float(c.get("mean_drift_raw") or 0)
        cen_m = float(c.get("mean_drift_centered") or 0)
        cen_ci = c.get("drift_centered_ci95") or [cen_m, cen_m]
        draw.text((88, y - 13), lbl, font=_font(14, True), fill=(248, 250, 252))
        draw.text((88, y + 6), f"n={c['n']} • cent ρ={c.get('spearman_rho_centered', 0):.3f}", font=_font(11), fill=(148, 163, 184))
        # Raw dot (hollow rose) vs Centered CI (solid accent)
        draw.line([(sx(cen_ci[0]), y + 7), (sx(cen_ci[1]), y + 7)], fill=col, width=5)
        draw.ellipse([sx(cen_m) - 7, y, sx(cen_m) + 7, y + 14], fill=col)
        draw.ellipse([sx(raw_m) - 7, y - 14, sx(raw_m) + 7, y], fill=(9, 13, 22), outline=(251, 113, 133), width=3)
        draw.text((978, y - 12), f"raw {raw_m:+.3f}  |  ctr {cen_m:+.3f}", font=_font(12, True), fill=col)
    draw.text((64, 576), "Hollow rose = raw drift (MAL sort=newest shift)  •  Solid bar = year-centered drift with 95% bootstrap CI", font=_font(14), fill=(148, 163, 184))
    img.save(OUT_DIR / "19_rating_decay_2022_2023_oot.png", optimize=True)


def build_reading_format_calibration_chart() -> None:
    rep_path = BASE_DIR / "public" / "data" / "reading_format_calibration_report.json"
    if not rep_path.exists():
        return
    rep = json.loads(rep_path.read_text(encoding="utf-8"))
    fmts = rep.get("formats") or []
    if len(fmts) < 5:
        return
    ov_ab = rep.get("overall_al_minus_bgm") or {}
    ov_ad = rep.get("overall_adaptation_delta") or {}
    ov_ab_m = ov_ab.get("mean") if ov_ab.get("mean") is not None else 0.0
    ov_ad_m = ov_ad.get("mean") if ov_ad.get("mean") is not None else 0.0
    img, draw = _base_canvas(
        "READING EDITION FORMAT CALIBRATION  •  JP / KR / CN",
        f"AniList − Bangumi Gap: {ov_ab_m:+.3f} Overall Across 5 Formats",
        f"n={rep['total_titles']} Reading titles • 2,000× bootstrap 95% CI • Adaptation Δ={ov_ad_m:+.3f} (n={ov_ad.get('n', 0)})",
        (251, 191, 36),
    )
    fmt_lbls = {
        "manga": "Manga (JP)",
        "light_novel": "Light Novel (JP)",
        "manhwa": "Manhwa (KR)",
        "manhua": "Manhua (CN)",
        "web_novel": "Web Novel",
    }

    def _forest(x_box: int, title: str, field: str, vmin: float, vmax: float, accent: tuple[int, int, int]) -> None:
        draw.rounded_rectangle([x_box, 212, x_box + 520, 560], radius=18, fill=(9, 13, 22), outline=(51, 65, 85), width=2)
        draw.text((x_box + 22, 232), title, font=_font(16, True), fill=(226, 232, 240))
        px0, px1 = x_box + 146, x_box + 404
        sx = lambda v: int(px0 + ((max(vmin, min(vmax, v)) - vmin) / (vmax - vmin)) * (px1 - px0))
        zx = sx(0.0)
        draw.line([(zx, 272), (zx, 510)], fill=(148, 163, 184), width=2)
        step = round((vmax - vmin) / 4, 1)
        for j in range(5):
            tk = vmin + j * step
            tx = sx(tk)
            draw.line([(tx, 272), (tx, 510)], fill=(30, 41, 59), width=1)
            draw.text((tx - 16, 518), f"{tk:+.1f}", font=_font(11), fill=(100, 116, 139))
        for i, f_row in enumerate(fmts):
            y = 304 + i * 44
            st = f_row.get(field) or {}
            m = st.get("mean")
            ci = st.get("ci95")
            draw.text((x_box + 20, y - 9), fmt_lbls.get(f_row["format"], f_row["format"]), font=_font(13, True), fill=(248, 250, 252))
            if m is None or not ci:
                draw.text((x_box + 418, y - 8), "n=0", font=_font(11), fill=(100, 116, 139))
                continue
            draw.line([(sx(ci[0]), y), (sx(ci[1]), y)], fill=accent, width=5)
            draw.ellipse([sx(m) - 7, y - 7, sx(m) + 7, y + 7], fill=accent)
            draw.text((x_box + 418, y - 8), f"{m:+.2f} ({st['n']})", font=_font(11, True), fill=accent)

    _forest(64, "AniList − Bangumi Score Gap", "al_minus_bgm", -0.2, 1.8, (251, 191, 36))
    _forest(616, "Adaptation Δ (Anime − Source CQI)", "adaptation_delta", -0.8, 0.4, (52, 211, 153))
    draw.text((64, 576), "Manhwa (KR) shows the sharpest AniList inflation vs Bangumi; observed cross-platform pairs only.", font=_font(14), fill=(148, 163, 184))
    img.save(OUT_DIR / "20_reading_format_calibration.png", optimize=True)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    build_mal_sort_bias_chart()
    build_arbitration_chart()
    build_cross_corpus_chart()
    build_dispute_odds_chart()
    build_oof_routing_chart()
    build_decade_inflation_chart()
    build_studio_adaptation_chart()
    build_rating_decay_chart()
    build_bangumi_within_title_chart()
    build_bangumi_plus271_impact_chart()
    build_studio_genre_specialization_chart()
    build_most_divisive_chart()
    build_reading_vs_anime_trends_chart()
    build_length_format_chart()
    build_franchise_sequel_decay_chart()
    build_absa_impact_chart()
    build_lopo_ablation_chart()
    build_era_calibration_stability_chart()
    build_rating_decay_oot_2022_2023_chart()
    build_reading_format_calibration_chart()
    print(f"[OK] Generated 20 release PNG charts in {OUT_DIR}")


if __name__ == "__main__":
    main()
