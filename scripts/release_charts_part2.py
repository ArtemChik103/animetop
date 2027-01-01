"""Charts 12-20 extracted from generate_release_charts.py (v1.73.0 refactor)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from release_charts_common import BASE_DIR, OUT_DIR, _base_canvas, _font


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


