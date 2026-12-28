from __future__ import annotations

from typing import Any, Dict, List

import streamlit as st

from app.clinical_presentation import CLINICAL_DISCLAIMER, render_clinical_disclaimer
from app.components.widgets import glass_card
from data.processing import load_reference_dataset
from models.tabular_predictor import predict_all
from utils.action_plan_engine import generate_action_plan
from utils.display_names import sanitize_user_text
from utils.health_ui_engine import (
    calculate_health_score,
    calculate_health_score_simple,
)
from utils.food_evaluator import evaluate_food


def _format_html_list(items: List[str]) -> str:
    if not items:
        return "<i class='soft-text'>No items</i>"
    lis = "".join([f"<li>{s}</li>" for s in items])
    return f"<ul style='margin:0.35rem 0 0 1.15rem; padding:0;'>{lis}</ul>"


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _extract_patient_value(patient: Dict[str, Any] | None, key: str, default: float) -> float:
    if not isinstance(patient, dict):
        return float(default)
    if key in patient:
        return _safe_float(patient.get(key), default)
    clinical = patient.get("clinical_inputs")
    if isinstance(clinical, dict):
        return _safe_float(clinical.get(key), default)
    return float(default)


def _food_why_explanation(food_name: str, nutrition: Dict[str, float], patient: Dict[str, Any] | None) -> str:
    bmi = _extract_patient_value(patient, "bmi", 22.0)
    stress = _extract_patient_value(patient, "stress_score", 5.0)
    sleep = _extract_patient_value(patient, "sleep_hours", 7.0)
    fat = _safe_float(nutrition.get("fat", 0.0))
    carbs = _safe_float(nutrition.get("carbs", 0.0))
    protein = _safe_float(nutrition.get("protein", 0.0))
    calories = _safe_float(nutrition.get("calories", 0.0))

    reasons: List[str] = []
    if fat >= 15:
        reasons.append("high fat can raise weight-related risk")
    if carbs >= 30 and stress >= 7:
        reasons.append("higher carbs during stress may worsen energy swings")
    if calories >= 300 and bmi >= 27:
        reasons.append("high calorie density can push BMI upward")
    if protein >= 12:
        reasons.append("good protein supports satiety and recovery")
    if sleep < 6 and calories >= 250:
        reasons.append("late heavy meals can affect sleep quality")

    if not reasons:
        reasons.append("macro profile is relatively neutral for your current profile")
    reason_text = "; ".join(reasons)
    return f"{food_name}: {reason_text}."


def _compute_meal_summary(items: List[Dict[str, Any]]) -> Dict[str, float]:
    summary = {"protein": 0.0, "carbs": 0.0, "fat": 0.0, "calories": 0.0}
    for item in items:
        nutrition = item.get("nutrition") or {}
        summary["protein"] += _safe_float(nutrition.get("protein", 0.0))
        summary["carbs"] += _safe_float(nutrition.get("carbs", 0.0))
        summary["fat"] += _safe_float(nutrition.get("fat", 0.0))
        summary["calories"] += _safe_float(nutrition.get("calories", 0.0))
    return summary


def _parse_manual_foods(raw_text: str) -> List[str]:
    return [p.strip().lower() for p in str(raw_text).split(",") if p and p.strip()]


def _risk_theme(risk_level: str) -> Dict[str, str]:
    level = str(risk_level).strip().lower()
    if level == "high":
        return {"label": "🔴 HIGH RISK", "bg": "#ffe9e9", "fg": "#9f1f1f"}
    if level in {"mild", "low"}:
        return {"label": "🟢 LOW RISK", "bg": "#e9f9ef", "fg": "#176b3d"}
    return {"label": "🟡 MODERATE RISK", "bg": "#fff7e6", "fg": "#8a6400"}


def _impact_score(nutrition: Dict[str, float], patient: Dict[str, Any] | None) -> int:
    calories = _safe_float(nutrition.get("calories", 0.0))
    protein = _safe_float(nutrition.get("protein", 0.0))
    fat = _safe_float(nutrition.get("fat", 0.0))
    bmi = _extract_patient_value(patient, "bmi", 24.0)
    score = 100.0
    score -= min(35.0, max(0.0, calories - 450.0) * 0.06)
    score -= min(25.0, max(0.0, fat - 20.0) * 1.3)
    score += min(12.0, protein * 0.35)
    if bmi >= 30:
        score -= 10.0
    elif bmi >= 27:
        score -= 6.0
    return int(max(0.0, min(100.0, round(score))))


def _pcos_diabetes_health_line(patient: Dict[str, Any] | None) -> str:
    if not isinstance(patient, dict):
        return "Link to profile: run Risk Prediction to align meals with PMOS / diabetes signals."
    dr = patient.get("disease_risks") or {}
    pcos = float((dr.get("PCOS") or {}).get("risk_percent", 0) or 0)
    dia = float((dr.get("Diabetes") or {}).get("risk_percent", 0) or 0)
    parts: List[str] = []
    if pcos >= 55:
        parts.append("elevated PMOS-oriented signal — favor lower glycemic load and anti-inflammatory patterns")
    elif pcos >= 40:
        parts.append("moderate PMOS context — balance carbs with protein and fiber")
    if dia >= 55:
        parts.append("elevated diabetes-oriented signal — prioritize portion control and steady glucose curves")
    elif dia >= 40:
        parts.append("moderate glycemic concern — watch refined carbs and meal timing")
    if not parts:
        return "Metabolic signals are relatively calm in your personalized prediction — still follow clinician advice."
    return "Suitable emphasis for your profile: " + "; ".join(parts) + "."


def _split_insight_sections(text: str) -> Dict[str, str]:
    raw = str(text or "").strip()
    if not raw:
        return {"summary": "No summary available.", "risk": "No risk details available.", "advice": "No advice available."}
    chunks = [x.strip() for x in raw.split("\n\n") if x.strip()]
    summary = chunks[0] if len(chunks) > 0 else raw
    risk = next((c for c in chunks if c.lower().startswith("risk assessment:")), "Risk detail unavailable.")
    advice = next((c for c in chunks if c.lower().startswith("personalized advice:")), "Advice unavailable.")
    return {"summary": summary, "risk": risk, "advice": advice}


def _food_emoji(food_name: str) -> str:
    key = str(food_name).lower()
    if "pizza" in key:
        return "🍕"
    if "burger" in key:
        return "🍔"
    if "drink" in key or "coke" in key or "cola" in key:
        return "🥤"
    if "chips" in key:
        return "🍟"
    if "salad" in key:
        return "🥗"
    return "🍽️"


def render_diet_plan() -> None:
    st.markdown(
        """
        <style>
            .stApp {
                background: linear-gradient(160deg, #f6f0ff 0%, #f9f6ff 45%, #f4efff 100%);
            }
            .block-container {
                max-width: 1100px;
                margin: 0 auto;
                padding-top: 1.25rem;
                padding-bottom: 2rem;
            }
            .section-space {
                margin-top: 1.1rem;
                margin-bottom: 0.45rem;
            }
            .white-card {
                background: #ffffff;
                border: 1px solid #eee9ff;
                border-radius: 16px;
                padding: 1rem 1.1rem;
                box-shadow: 0 10px 24px rgba(111, 80, 170, 0.08);
                animation: slideUp 0.6s ease both;
                transition: transform 0.2s ease, box-shadow 0.2s ease;
            }
            .white-card:hover {
                transform: scale(1.02);
                box-shadow: 0 14px 28px rgba(111, 80, 170, 0.12);
            }
            .metric-card {
                background: #ffffff;
                border: 1px solid #ece6ff;
                border-radius: 16px;
                padding: 1rem;
                text-align: left;
                min-height: 110px;
                animation: slideUp 0.6s ease both;
            }
            .metric-value {
                font-size: 1.7rem;
                font-weight: 800;
                color: #2b2242;
                line-height: 1.1;
            }
            .metric-label {
                font-size: 0.9rem;
                color: #7a6f98;
                margin-top: 0.35rem;
            }
            .verdict-card {
                border-radius: 18px;
                padding: 1.2rem 1.2rem;
                border: 1px solid #ebe4ff;
                background: #ffffff;
                box-shadow: 0 14px 34px rgba(111, 80, 170, 0.10);
            }
            .verdict-title {
                color: #665487;
                font-size: 0.95rem;
                letter-spacing: 0.02em;
                margin-bottom: 0.2rem;
            }
            .verdict-value {
                font-size: 2rem;
                font-weight: 900;
                line-height: 1.1;
            }
            .badge-row {
                margin-top: 0.55rem;
                margin-bottom: 0.8rem;
            }
            .food-badge {
                display: inline-block;
                margin: 0 0.35rem 0.35rem 0;
                padding: 0.28rem 0.72rem;
                border-radius: 999px;
                background: #f4efff;
                color: #564180;
                font-weight: 600;
                font-size: 0.86rem;
                border: 1px solid #e9ddff;
            }
            .meal-mini-title {
                font-size: 1.02rem;
                font-weight: 800;
                color: #2c2245;
                margin-bottom: 0.2rem;
            }
            .hero-risk {
                border-radius: 18px;
                padding: 1rem 1.1rem;
                margin: 0.45rem 0 0.75rem 0;
                animation: fadeIn 0.65s ease;
            }
            .hero-risk-title {
                font-size: 1.55rem;
                font-weight: 900;
                margin-bottom: 0.2rem;
                line-height: 1.1;
            }
            .hero-risk-sub {
                font-size: 0.95rem;
                opacity: 0.92;
                margin: 0;
            }
            .food-tag {
                display: inline-block;
                padding: 0.38rem 0.7rem;
                border-radius: 999px;
                background: #f3edff;
                border: 1px solid #e2d5ff;
                margin: 0 0.42rem 0.42rem 0;
                font-size: 0.88rem;
                font-weight: 600;
                color: #4f3b77;
            }
            .hero-alert {
                border-radius: 20px;
                padding: 1rem 1.2rem;
                margin-bottom: 0.9rem;
                background: linear-gradient(110deg, #ef4444, #7c3aed);
                color: #ffffff;
                box-shadow: 0 10px 26px rgba(124, 58, 237, 0.26);
                animation: pulseGlow 3s infinite ease-in-out;
            }
            .hero-alert-title {
                font-size: 1.4rem;
                font-weight: 900;
                margin-bottom: 0.18rem;
            }
            .hero-alert-sub {
                font-size: 0.95rem;
                margin: 0;
                opacity: 0.95;
            }
            @keyframes pulseGlow {
                0% { box-shadow: 0 10px 24px rgba(124, 58, 237, 0.20); }
                50% { box-shadow: 0 14px 34px rgba(239, 68, 68, 0.30); }
                100% { box-shadow: 0 10px 24px rgba(124, 58, 237, 0.20); }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("<div class='fade-in'><h1>🥗 Dietary analysis & action plan</h1></div>", unsafe_allow_html=True)
    st.caption("Personalized prediction meets nutrition — multi-modal health analysis for meal planning")
    st.info(CLINICAL_DISCLAIMER)
    render_clinical_disclaimer(expanded=False)
    st.warning("AI-assisted guidance only — not a prescription or medical nutrition therapy plan.")

    patient: Dict[str, Any] | None = st.session_state.get("active_patient")
    if patient is None:
        df = load_reference_dataset().head(1)
        _, details, _ = predict_all(df)
        if not details:
            st.error("Unable to generate diet plan: no patient details found.")
            return
        patient = details[0]
        st.info("Showing fallback sample. Run Patient Analysis to personalize this page.")

    disease_risks = patient.get("disease_risks") or {}
    pcos_risk = _safe_float((disease_risks.get("PCOS") or {}).get("risk_percent", 0.0))
    stress_score = _extract_patient_value(patient, "stress_score", 5.0)
    sleep_hours = _extract_patient_value(patient, "sleep_hours", 7.0)
    if pcos_risk > 80:
        st.markdown(
            """
            <div class="hero-alert">
                ⚠️ HIGH PMOS RISK<br>
                Immediate lifestyle & diet correction required
            </div>
            """,
            unsafe_allow_html=True,
        )
    elif stress_score > 8:
        st.markdown(
            """
            <div class="hero-alert">
                ⚠️ HIGH STRESS LEVEL<br>
                Stress regulation required
            </div>
            """,
            unsafe_allow_html=True,
        )
    elif sleep_hours < 5:
        st.markdown(
            """
            <div class="hero-alert">
                ⚠️ CRITICAL SLEEP DEFICIT<br>
                Sleep recovery needed urgently
            </div>
            """,
            unsafe_allow_html=True,
        )
    action_plan = patient.get("action_plan")
    if not isinstance(action_plan, dict):
        action_plan = generate_action_plan(patient, disease_risks)

    priority_focus = action_plan.get("priority_focus") or []
    diet_plan = action_plan.get("diet_plan") or []
    food_recommendations = action_plan.get("food_recommendations") or []
    nutrition_summary = action_plan.get("nutrition_summary") or {}
    lifestyle_plan = action_plan.get("lifestyle_plan") or []
    weekly_plan = action_plan.get("weekly_plan") or []
    risk_simulation = action_plan.get("risk_simulation") or []
    summary = action_plan.get("summary") or ""

    st.markdown("<div class='section-space'></div>", unsafe_allow_html=True)
    st.subheader("🎯 Priority Focus")
    if priority_focus:
        cols = st.columns(3, gap="large")
        for i, item in enumerate(priority_focus[:3]):
            with cols[i]:
                title = str(item.get("title", "Priority"))
                score = item.get("score")
                val = f"{float(score):.2f}" if score is not None else "—"
                glass_card(title, subtitle="Weighted priority score", value=val)
    else:
        st.write("No priority focus generated.")

    st.markdown("<div class='section-space'></div>", unsafe_allow_html=True)
    with st.container():
        st.subheader("🥗 Diet Plan")
        glass_card("Diet Plan", subtitle=_format_html_list([sanitize_user_text(x) for x in diet_plan]), value="Daily focus")

    st.markdown("<div class='section-space'></div>", unsafe_allow_html=True)
    st.subheader("🍽 Food Recommendations")
    if food_recommendations:
        for food in food_recommendations[:6]:
            food_name = food.get("food", "Food")
            protein = food.get("protein", "—")
            carbs = food.get("carbs", "—")
            calories = food.get("calories", "—")
            glass_card(
                str(food_name),
                subtitle=f"Protein: {protein} · Carbs: {carbs} · Calories: {calories}",
                value=str(food.get("serving", "—")),
            )
    else:
        st.write("No food recommendations generated.")

    st.markdown("<div class='section-space'></div>", unsafe_allow_html=True)
    st.subheader("📌 Nutrition Summary")
    glass_card(
        "Nutrition Summary",
        subtitle="Estimated totals from the meal structure above",
        value=f"{nutrition_summary.get('total_protein', '—')} protein",
    )
    if nutrition_summary.get("total_calories"):
        st.caption(f"Total calories target: {nutrition_summary.get('total_calories')}")

    st.markdown("<div class='section-space'></div>", unsafe_allow_html=True)
    st.subheader("🧠 Lifestyle Plan")
    glass_card("Lifestyle Plan", subtitle=_format_html_list([sanitize_user_text(x) for x in lifestyle_plan]), value="Habits")

    st.markdown("<div class='section-space'></div>", unsafe_allow_html=True)
    st.subheader("📅 Weekly Plan")
    if weekly_plan:
        for day in weekly_plan:
            day_name = day.get("day", "Day")
            focus = day.get("focus", "")
            actions = day.get("actions") or []
            meals = day.get("meals") or {}
            targets = day.get("targets") or {}
            st.markdown(
                f"<div class='glass-card'><b style='color:#6b5c90;'> {day_name} </b><div class='soft-text' style='margin-top:0.35rem;'>{focus}</div>"
                f"{_format_html_list([str(a) for a in actions]) if actions else ''}"
                f"<div class='soft-text' style='margin-top:0.4rem;'>🥗 Breakfast: {meals.get('breakfast', '—')}</div>"
                f"<div class='soft-text'>🍲 Lunch: {meals.get('lunch', '—')}</div>"
                f"<div class='soft-text'>🍛 Dinner: {meals.get('dinner', '—')}</div>"
                f"<div class='soft-text' style='margin-top:0.4rem;'>🎯 Targets: {targets.get('calories', '—')} · {targets.get('protein', '—')} protein</div>"
                f"</div>",
                unsafe_allow_html=True,
            )
    else:
        st.write("No weekly plan generated.")

    st.markdown("<div class='section-space'></div>", unsafe_allow_html=True)
    st.subheader("📉 Risk Simulation")
    if risk_simulation:
        glass_card("Risk Insights", subtitle=_format_html_list([sanitize_user_text(x) for x in risk_simulation]), value="What to watch")
    else:
        st.write("No risk simulation generated.")

    st.markdown("<div class='section-space'></div>", unsafe_allow_html=True)
    st.subheader("📝 Summary")
    if summary:
        st.markdown(
            "<div class='glass-card'>"
            f"<div class='kpi' style='margin-bottom:0.25rem;'>AI-generated summary</div>"
            f"<div class='soft-text'>{sanitize_user_text(summary)}</div>"
            "</div>",
            unsafe_allow_html=True,
        )
    else:
        st.write("No summary generated.")

    st.markdown("<div class='section-space'></div>", unsafe_allow_html=True)
    st.markdown("---")
    st.subheader("Dietary analysis")
    st.caption("Local nutrition facts + profile-aware recommendation (manual entry)")

    st.markdown("#### Manual food entry")
    manual_foods = st.text_input(
        "Enter foods (comma-separated), e.g. `rice, chicken, salad`",
        value="",
        key="manual_food_entry",
    )
    foods = _parse_manual_foods(manual_foods)
    if foods:
        meal_items: List[Dict[str, Any]] = []
        for food in foods[:10]:
            status, reason, nutrition = evaluate_food(food, patient)
            meal_items.append({"food": food, "status": status, "reason": reason, "nutrition": nutrition})
        summary_n = _compute_meal_summary(meal_items)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Calories (est.)", f"{summary_n.get('calories', 0.0):.0f}")
        m2.metric("Protein (g)", f"{summary_n.get('protein', 0.0):.1f}")
        m3.metric("Carbs (g)", f"{summary_n.get('carbs', 0.0):.1f}")
        m4.metric("Fat (g)", f"{summary_n.get('fat', 0.0):.1f}")
        statuses = [str(x.get("status", "Moderate")) for x in meal_items]
        if any(s == "Avoid" for s in statuses):
            rec_display = "Avoid"
        elif statuses and all(s == "Good" for s in statuses):
            rec_display = "Recommended"
        else:
            rec_display = "Moderate"
        st.markdown(
            f"<div class='white-card'><b>Recommendation:</b> {rec_display}</div>",
            unsafe_allow_html=True,
        )
        st.markdown(f"**Health linkage:** {_pcos_diabetes_health_line(patient)}")
        with st.expander("Item breakdown", expanded=True):
            for it in meal_items:
                n = it.get("nutrition") or {}
                st.markdown(
                    f"- **{it.get('food','')}** — `{it.get('status','')}` · "
                    f"{float(n.get('calories',0) or 0):.0f} kcal · "
                    f"P/C/F {float(n.get('protein',0) or 0):.1f}/"
                    f"{float(n.get('carbs',0) or 0):.1f}/"
                    f"{float(n.get('fat',0) or 0):.1f} g"
                )
                st.caption(str(it.get("reason", "")))

    st.markdown("<div class='section-space'></div>", unsafe_allow_html=True)


def render() -> None:
    render_diet_plan()

