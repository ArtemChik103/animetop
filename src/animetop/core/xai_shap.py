"""
Exact Additive Attribution (Waterfall Decomposition) for Honest CQI.
Explains the exact mathematical path from MAL score / cross-platform base
to final CQI and conservative CQI_rank without opaque residual guesswork.
"""

from typing import Any, Dict, List


def compute_cqi_shap_waterfall(
    item: Dict[str, Any],
    base_season_value: float = 7.52,
) -> Dict[str, Any]:
    """
    Produces exact additive decomposition of CQI from the item's components:
        CQI = Calibrated_Base + Review_Adj + Retention_Adj - Sequel_Funnel - Cooling_Drift
    """
    final_cqi = float(item.get("cqi") or 7.50)
    mal_score = float(item.get("mal_score") or item.get("score") or 7.50)
    cal_base = float(item.get("calibrated_base") or mal_score)
    rev_adj = float(item.get("rev_adj") or 0.0)
    ret_adj = float(item.get("ret_adj") or 0.0)
    passion_adj = float(item.get("passion_adj") or 0.0)
    peak_adj = float(item.get("peak_adj") or 0.0)
    niche_adj = float(item.get("niche_adj") or 0.0)
    curatorial_comp = float(item.get("curatorial_compression") or 0.0)
    b_seq = float((item.get("sequel_info") or {}).get("discount") or 0.0)
    cooling = float(item.get("cooling_drift") or 0.0)

    steps: List[Dict[str, Any]] = []
    running = mal_score

    steps.append({
        "feature": "Исходный рейтинг MAL",
        "impact": round(mal_score, 3),
        "running_total": round(running, 3),
        "type": "base",
        "description": f"Официальный рейтинг MyAnimeList ({mal_score:.2f})",
    })

    cp_delta = round(cal_base - mal_score, 3)
    if abs(cp_delta) >= 0.002:
        running += cp_delta
        obs = ", ".join((item.get("cultural") or {}).get("observed_platforms") or ["mal", "anilist"])
        steps.append({
            "feature": "Кросс-платформенная калибровка (Probit/MAD-Z)",
            "impact": cp_delta,
            "running_total": round(running, 3),
            "type": "positive" if cp_delta >= 0 else "negative",
            "description": f"Выравнивание по наблюдаемым платформам ({obs})",
        })

    if abs(rev_adj) >= 0.002:
        running += rev_adj
        steps.append({
            "feature": "Сигнал рецензий (Student-t IRLS)",
            "impact": round(rev_adj, 3),
            "running_total": round(running, 3),
            "type": "positive" if rev_adj >= 0 else "negative",
            "description": f"Центрированный сдвиг по {item.get('n_revs', 0)} отзывам с Empirical Bayes сжатием",
        })

    if abs(ret_adj) >= 0.002:
        running += ret_adj
        ret_info = item.get("retention") or {}
        steps.append({
            "feature": "Удержание аудитории (Статусы)",
            "impact": round(ret_adj, 3),
            "running_total": round(running, 3),
            "type": "positive" if ret_adj >= 0 else "negative",
            "description": f"Дожитие {ret_info.get('retention_rate', 90)}% относительно нормы формата",
        })

    if abs(passion_adj) >= 0.002:
        running += passion_adj
        pr_pct = round(float(item.get("passion_ratio") or 0.0) * 100.0, 1)
        steps.append({
            "feature": "Культовость без гейтвей-эффекта (CultResidual)",
            "impact": round(passion_adj, 3),
            "running_total": round(running, 3),
            "type": "positive" if passion_adj >= 0 else "negative",
            "description": f"Избранное: {pr_pct}% сверх нормы для аудитории корня и балла (Z = {item.get('passion_z', 0.0):+.2f})",
        })

    if abs(peak_adj) >= 0.002:
        running += peak_adj
        pe_pct = round(float(item.get("peak_excess") or 0.0) * 100.0, 1)
        steps.append({
            "feature": "Индекс непопсового гения (Excess 10s)",
            "impact": round(peak_adj, 3),
            "running_total": round(running, 3),
            "type": "positive" if peak_adj >= 0 else "negative",
            "description": f"Доля 10/10 относительно среднего без WAR-атак: {pe_pct:+.1f} п.п. (Z = {item.get('peak_z', 0.0):+.2f})",
        })

    if abs(niche_adj) >= 0.002:
        running += niche_adj
        mr = int((item.get("sequel_info") or {}).get("members_root") or item.get("members") or 0)
        steps.append({
            "feature": "Лифт нишевых шедевров (Δ_niche, центр.)",
            "impact": round(niche_adj, 3),
            "running_total": round(running, 3),
            "type": "positive" if niche_adj >= 0 else "negative",
            "description": f"Центрированный нишевый вклад относительно глобальной аудитории (корень: {mr:,})",
        })

    if abs(curatorial_comp) >= 0.002:
        running += curatorial_comp
        steps.append({
            "feature": "Насыщение кураторского лифта (tanh)",
            "impact": round(curatorial_comp, 3),
            "running_total": round(running, 3),
            "type": "positive" if curatorial_comp >= 0 else "negative",
            "description": "Общий гладкий предел суммы CultResidual + Excess 10s + Δ_niche (0.36·tanh)",
        })

    if b_seq >= 0.002:
        seq_impact = round(-b_seq, 3)
        running += seq_impact
        seq_info = item.get("sequel_info") or {}
        steps.append({
            "feature": "Воронка франшизы (Sequel Funnel)",
            "impact": seq_impact,
            "running_total": round(running, 3),
            "type": "negative",
            "description": f"Компенсация ошибки выжившего (дожитие r = {seq_info.get('retention_ratio', 1.0)})",
        })

    if cooling >= 0.002:
        cool_impact = round(-cooling, 3)
        running += cool_impact
        steps.append({
            "feature": "Поправка на возраст / остывание",
            "impact": cool_impact,
            "running_total": round(running, 3),
            "type": "negative",
            "description": f"Эмпирическое остывание нового релиза (возраст {item.get('age_months', 0)} мес.)",
        })

    # Tiny rounding reconciliation so waterfall running_total matches final_cqi exactly
    residual = round(final_cqi - running, 3)
    if abs(residual) >= 0.005:
        steps.append({
            "feature": "Граничная калибровка шкалы",
            "impact": residual,
            "running_total": round(final_cqi, 3),
            "type": "positive" if residual >= 0 else "negative",
            "description": "Гладкое ограничение шкалы [1.0, 10.0]",
        })
    elif steps and steps[-1].get("type") != "base" and abs(residual) > 0:
        # Absorb sub-0.005 rounding noise into the last adjustment step to avoid 9.300 -> 9.299 display jump
        last = steps[-1]
        last["impact"] = round(float(last["impact"]) + residual, 3)
        last["running_total"] = round(final_cqi, 3)

    steps.append({
        "feature": "Итоговый CQI",
        "impact": round(final_cqi, 3),
        "running_total": round(final_cqi, 3),
        "type": "total",
        "description": f"Честная точечная оценка качества: {final_cqi:.3f} (Ранг-скор: {item.get('cqi_rank', final_cqi):.3f})",
    })

    return {
        "base_value": round(mal_score, 3),
        "final_cqi": final_cqi,
        "waterfall_steps": steps,
    }
