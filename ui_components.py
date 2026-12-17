"""Reusable UI styling, animations, SVG gauges, and dataset helpers for SkillBridge."""

from __future__ import annotations

import html
import pandas as pd
import streamlit as st

STARTER_PROFILES: dict[str, list[str]] = {
    "💻 CS Core Starter": [
        "Python", "C++", "Java", "Structured Query Language SQL",
        "Programming", "Critical Thinking", "Complex Problem Solving",
        "Active Learning", "Reading Comprehension", "Computers and Electronics",
    ],
    "🧠 Data & AI Starter": [
        "Python", "Machine Learning", "Structured Query Language SQL",
        "Mathematics", "Statistics", "Pandas", "Critical Thinking",
        "Complex Problem Solving", "Data visualization", "Active Learning",
    ],
    "🌐 Full-Stack Web Starter": [
        "JavaScript", "HTML", "CSS", "React", "Node.js",
        "Structured Query Language SQL", "Git", "Programming",
        "Systems Analysis", "Active Listening",
    ],
    "🛡️ Cyber & Cloud Starter": [
        "Linux", "Python", "Amazon Web Services AWS software",
        "Network security", "Critical Thinking", "Systems Evaluation",
        "Complex Problem Solving", "Computers and Electronics",
    ],
}


def render_html(markup: str) -> None:
    """Render HTML cleanly in Streamlit without triggering Markdown 4-space code blocks."""
    cleaned = "\n".join(line.lstrip() for line in markup.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


def inject_global_css(hide_sidebar: bool = False) -> None:
    """Inject crisp Outfit/Inter typography, Violet/Pink/Orange/Gold palette, and frame animations."""
    sidebar_rule = (
        '[data-testid="stSidebar"], [data-testid="collapsedControl"], [data-testid="stSidebarCollapsedControl"] { display: none !important; }'
        if hide_sidebar
        else ""
    )
    top_pad = "2.2rem" if hide_sidebar else "3.6rem"
    render_html(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700;800&family=Inter:wght@400;500;600;700&display=swap');

        /* ---------- Keyframe Animations (inspired by reference frames) ---------- */
        @keyframes fadeSlideUp {{
            from {{ opacity: 0; transform: translateY(16px); }}
            to   {{ opacity: 1; transform: translateY(0); }}
        }}
        @keyframes floatSlow {{
            0%, 100% {{ transform: translateY(0px) rotate(0deg); }}
            50%      {{ transform: translateY(-8px) rotate(2deg); }}
        }}
        @keyframes floatInline {{
            0%, 100% {{ transform: translateY(0px) scale(1); }}
            50%      {{ transform: translateY(-4px) scale(1.08); }}
        }}
        @keyframes spinOrbit {{
            from {{ transform: rotate(0deg); }}
            to   {{ transform: rotate(360deg); }}
        }}
        @keyframes barGrow {{
            from {{ width: 0%; }}
        }}
        @keyframes drawGauge {{
            from {{ stroke-dashoffset: 276.5; }}
        }}

        /* ---------- Crisp Typography & Zero-Clip Layout ---------- */
        html, body, .stApp {{
            font-family: 'Outfit', 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif !important;
            background: #FFFFFF !important;
            color: #111026 !important;
            -webkit-font-smoothing: antialiased;
            -moz-osx-font-smoothing: grayscale;
            text-rendering: optimizeLegibility;
        }}
        [data-testid="stHeader"] {{
            background: rgba(255, 255, 255, 0.72) !important;
            backdrop-filter: blur(8px);
        }}
        /* Hide Deploy button & toolbar clutter cleanly */
        [data-testid="stAppDeployButton"],
        .stAppDeployButton,
        [data-testid="stToolbarActions"],
        #MainMenu {{
            display: none !important;
            visibility: hidden !important;
        }}
        .block-container {{
            padding-top: {top_pad} !important;
            padding-bottom: 3rem !important;
            max-width: 1220px !important;
        }}
        {sidebar_rule}

        /* High-contrast widget labels, inputs, tabs */
        .stMarkdown p, .stMarkdown li,
        [data-testid="stWidgetLabel"] p,
        [data-testid="stCaptionContainer"] p,
        [data-baseweb="tab"] {{
            font-family: 'Outfit', 'Inter', 'Segoe UI', sans-serif !important;
            color: #18162C !important;
            line-height: 1.5;
        }}
        [data-testid="stCaptionContainer"] p {{
            color: #555270 !important;
        }}
        input, textarea {{
            font-family: 'Inter', 'Segoe UI', sans-serif !important;
            color: #111026 !important;
            background-color: #FFFFFF !important;
        }}
        [data-baseweb="input"] > div,
        [data-baseweb="textarea"] > div,
        [data-baseweb="select"] > div {{
            background-color: #FFFFFF !important;
            border: 1.5px solid #E2DCF8 !important;
            border-radius: 14px !important;
        }}
        [data-baseweb="input"] > div:focus-within,
        [data-baseweb="textarea"] > div:focus-within {{
            border-color: #5B21B6 !important;
            box-shadow: 0 0 0 3px rgba(91, 33, 182, 0.14) !important;
        }}

        /* Bordered Auth & Form Containers */
        [data-testid="stVerticalBlockBorderWrapper"] {{
            background: #FFFFFF !important;
            border: 1.5px solid #EAE6FF !important;
            border-radius: 24px !important;
            padding: 24px 26px !important;
            box-shadow: 0 18px 42px rgba(76, 29, 149, 0.08) !important;
            animation: fadeSlideUp 0.45s ease-out;
        }}

        /* ---------- Sidebar ---------- */
        [data-testid="stSidebar"] {{
            background: #FAF8FF !important;
            border-right: 1px solid #EAE6FF !important;
        }}
        .sb-profile-card {{
            background: linear-gradient(135deg, #4C1D95 0%, #6D28D9 65%, #7C3AED 100%);
            color: #FFFFFF !important;
            border-radius: 20px;
            padding: 16px;
            margin-bottom: 14px;
            border-top: 4px solid #FACC15;
            box-shadow: 0 12px 24px rgba(76, 29, 149, 0.22);
        }}
        .sb-avatar {{
            width: 44px;
            height: 44px;
            border-radius: 12px;
            background: rgba(250, 204, 21, 0.22);
            border: 1.5px solid #FACC15;
            color: #FEF08A !important;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-weight: 800;
            font-size: 1rem;
            margin-bottom: 10px;
        }}
        .sb-name {{
            font-weight: 700;
            font-size: 1.02rem;
            line-height: 1.3;
            color: #FFFFFF !important;
        }}
        .sb-sub {{
            font-size: 0.8rem;
            color: #EDE9FE !important;
            margin-top: 3px;
            line-height: 1.35;
        }}
        .sb-role-pill {{
            display: inline-block;
            margin-top: 10px;
            padding: 4px 10px;
            border-radius: 999px;
            background: rgba(255, 255, 255, 0.16);
            color: #FFFFFF !important;
            font-size: 0.74rem;
            font-weight: 600;
        }}

        /* ---------- Reference Headline & Inline Animated Badges ---------- */
        .hero-headline-wrap {{
            text-align: center;
            padding: 4px 0 18px 0;
            animation: fadeSlideUp 0.4s ease-out;
        }}
        .top-pill {{
            display: inline-block;
            background: #F5F3FF;
            color: #5B21B6 !important;
            border: 1.5px solid #DDD6FE;
            border-radius: 999px;
            padding: 6px 16px;
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.04em;
            margin-bottom: 14px;
        }}
        .main-display-title {{
            font-family: 'Outfit', 'Segoe UI', sans-serif !important;
            font-size: 2.35rem;
            font-weight: 600;
            color: #111026 !important;
            line-height: 1.24;
            max-width: 780px;
            margin: 0 auto 10px auto;
        }}
        .inline-badge-heart {{
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 34px;
            height: 34px;
            border-radius: 10px;
            background: linear-gradient(135deg, #FF6B2C, #FF4D94);
            color: #FFFFFF;
            font-size: 1rem;
            vertical-align: middle;
            margin: 0 4px;
            box-shadow: 0 6px 14px rgba(255, 77, 148, 0.32);
            animation: floatInline 3s ease-in-out infinite;
        }}
        .inline-badge-orb {{
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 34px;
            height: 34px;
            border-radius: 50%;
            background: radial-gradient(circle at 30% 30%, #FDE047, #FF4D94 52%, #5B21B6 100%);
            color: #FFFFFF;
            font-size: 0.95rem;
            vertical-align: middle;
            margin: 0 4px;
            box-shadow: 0 6px 14px rgba(91, 33, 182, 0.28);
            animation: floatInline 3.6s ease-in-out infinite reverse;
        }}
        .pink-stat-pill {{
            display: inline-block;
            background: #FF4D94;
            color: #FFFFFF !important;
            font-weight: 700;
            font-size: 0.85rem;
            padding: 3px 12px;
            border-radius: 999px;
            box-shadow: 0 6px 14px rgba(255, 77, 148, 0.28);
        }}

        /* ---------- 3-Step Stepped Cards (Orange 01, Pink 02, Violet 03) ---------- */
        .step-grid {{
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 14px;
            margin: 18px 0 18px 0;
            align-items: end;
        }}
        .step-shell {{
            background: #FFFFFF;
            border: 1.5px solid #EFEAFE;
            border-radius: 20px;
            padding: 12px;
            box-shadow: 0 10px 24px rgba(17, 16, 38, 0.06);
            transition: transform 0.25s ease, box-shadow 0.25s ease;
            animation: fadeSlideUp 0.55s ease-out both;
        }}
        .step-shell.s1 {{ animation-delay: 0.08s; }}
        .step-shell.s2 {{ animation-delay: 0.20s; transform: translateY(-10px); }}
        .step-shell.s3 {{ animation-delay: 0.32s; }}
        .step-shell:hover {{
            transform: translateY(-6px);
            box-shadow: 0 16px 32px rgba(91, 33, 182, 0.14);
        }}
        .step-shell.s2:hover {{
            transform: translateY(-16px);
        }}
        .step-caption {{
            font-size: 0.78rem;
            font-weight: 600;
            color: #18162C !important;
            line-height: 1.3;
            min-height: 32px;
            margin-bottom: 10px;
        }}
        .step-box {{
            border-radius: 14px;
            padding: 12px 14px;
            color: #FFFFFF !important;
            position: relative;
            overflow: hidden;
        }}
        .step-box.orange {{ background: linear-gradient(135deg, #FF6B2C 0%, #FF844B 100%); }}
        .step-box.pink   {{ background: linear-gradient(135deg, #FF4D94 0%, #FF70AC 100%); }}
        .step-box.violet {{ background: linear-gradient(135deg, #5B21B6 0%, #7C3AED 100%); }}
        .step-tag {{
            font-size: 0.68rem;
            font-weight: 600;
            color: rgba(255,255,255,0.92) !important;
            margin-bottom: 14px;
        }}
        .step-num {{
            font-size: 2rem;
            font-weight: 700;
            line-height: 1;
            color: #FFFFFF !important;
        }}
        .step-icon {{
            position: absolute;
            top: 8px;
            right: 10px;
            font-size: 1.35rem;
            animation: floatSlow 4.5s ease-in-out infinite;
        }}

        /* ---------- Auth Violet Showcase ---------- */
        .auth-stage {{
            position: relative;
            padding-top: 10px;
            animation: fadeSlideUp 0.5s ease-out;
        }}
        .auth-gold-layer {{
            position: absolute;
            top: 2px;
            left: 12px;
            right: 12px;
            height: 44px;
            background: linear-gradient(90deg, #FACC15 0%, #FF6B2C 55%, #FF4D94 100%);
            border-radius: 26px;
            transform: rotate(-1deg);
            z-index: 0;
        }}
        .auth-showcase {{
            position: relative;
            z-index: 1;
            background: linear-gradient(145deg, #2E1065 0%, #4C1D95 48%, #5B21B6 100%);
            color: #FFFFFF !important;
            border-radius: 24px;
            padding: 28px 28px;
            box-shadow: 0 22px 46px rgba(76, 29, 149, 0.24);
            overflow: hidden;
        }}
        .auth-content {{ position: relative; z-index: 2; }}
        .orb-one {{
            position: absolute;
            width: 170px; height: 170px; border-radius: 50%;
            top: -45px; right: -35px;
            background: radial-gradient(circle at 30% 30%, #FDE047 0%, #FF4D94 55%, rgba(91,33,182,0) 75%);
            opacity: 0.48;
            pointer-events: none; z-index: 0;
            animation: floatSlow 6s ease-in-out infinite;
        }}
        .orbit-ring {{
            position: absolute;
            width: 240px; height: 240px; border-radius: 50%;
            border: 1.5px dashed rgba(253, 224, 71, 0.38);
            top: -70px; right: -65px;
            pointer-events: none; z-index: 0;
            animation: spinOrbit 26s linear infinite;
        }}
        .auth-title {{
            color: #FFFFFF !important;
            font-size: 1.85rem !important;
            font-weight: 700 !important;
            line-height: 1.24 !important;
            margin: 0 0 10px 0 !important;
        }}
        .auth-lead {{
            color: #F3E8FF !important;
            font-size: 0.94rem !important;
            line-height: 1.55 !important;
            margin: 0 0 12px 0 !important;
        }}
        .multi-bar {{
            display: flex;
            gap: 6px;
            height: 7px;
            margin: 14px 0 16px 0;
        }}
        .multi-bar span {{
            border-radius: 999px;
            animation: barGrow 0.9s ease-out;
        }}
        .demo-box {{
            margin-top: 12px;
            background: rgba(17, 16, 38, 0.48);
            border: 1px dashed rgba(250, 204, 21, 0.7);
            border-radius: 14px;
            padding: 13px 15px;
            font-size: 0.84rem;
            line-height: 1.65;
            color: #FFFFFF !important;
        }}
        .demo-box code {{
            background: rgba(250, 204, 21, 0.22);
            color: #FEF08A !important;
            padding: 2px 7px;
            border-radius: 6px;
            font-weight: 700;
        }}

        /* ---------- Hero Banner & Cards ---------- */
        .hero-banner {{
            position: relative;
            background: linear-gradient(125deg, #3B0764 0%, #5B21B6 55%, #6D28D9 100%);
            color: #FFFFFF !important;
            border-radius: 22px;
            padding: 26px 30px;
            margin-bottom: 20px;
            border-bottom: 4px solid #FACC15;
            box-shadow: 0 16px 34px rgba(76, 29, 149, 0.18);
            overflow: hidden;
            animation: fadeSlideUp 0.45s ease-out;
        }}
        .hero-eyebrow {{
            font-size: 0.75rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: #FDE047 !important;
            margin-bottom: 6px;
        }}
        .hero-title {{
            color: #FFFFFF !important;
            font-size: 1.75rem !important;
            font-weight: 700 !important;
            line-height: 1.25 !important;
            margin: 0 0 8px 0 !important;
        }}
        .hero-sub {{
            color: #F3E8FF !important;
            margin: 0;
            font-size: 0.95rem;
            line-height: 1.5;
        }}

        .kpi-card {{
            background: #FFFFFF;
            border: 1.5px solid #EAE6FF;
            border-radius: 16px;
            padding: 16px 18px;
            box-shadow: 0 6px 18px rgba(76, 29, 149, 0.05);
            height: 100%;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
            animation: fadeSlideUp 0.45s ease-out;
        }}
        .kpi-card:hover {{
            transform: translateY(-3px);
            box-shadow: 0 10px 24px rgba(91, 33, 182, 0.11);
        }}
        .kpi-label {{
            font-size: 0.75rem;
            font-weight: 700;
            color: #6B7280;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }}
        .kpi-value {{
            font-size: 1.55rem;
            font-weight: 800;
            color: #111026;
            margin: 6px 0 3px 0;
            line-height: 1.2;
        }}
        .kpi-sub {{
            font-size: 0.8rem;
            color: #5B21B6;
            font-weight: 600;
        }}

        .soft-card {{
            background: #FFFFFF;
            border: 1.5px solid #EAE6FF;
            border-radius: 16px;
            padding: 18px 20px;
            box-shadow: 0 6px 18px rgba(76, 29, 149, 0.05);
            margin-bottom: 14px;
            animation: fadeSlideUp 0.45s ease-out;
        }}
        .soft-card h4 {{ color: #111026 !important; margin: 0 0 8px 0 !important; }}
        .soft-card li {{ color: #374151 !important; margin-bottom: 6px; }}

        /* ---------- Skill Chips & Badges ---------- */
        .chip-row {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 8px 0 6px 0; }}
        .skill-chip {{
            display: inline-flex; align-items: center;
            padding: 5px 12px; border-radius: 999px;
            font-size: 0.8rem; font-weight: 600;
            background: #F3E8FF; color: #4C1D95; border: 1px solid #DDD6FE;
        }}
        .skill-chip.matched {{ background: #ECFDF5; color: #065F46; border-color: #A7F3D0; }}
        .skill-chip.hot {{ background: #FFF1F2; color: #9F1239; border-color: #FECDD3; }}

        .phase-card {{
            background: #FFFFFF;
            border: 1.5px solid #EAE6FF;
            border-left: 5px solid #5B21B6;
            border-radius: 14px;
            padding: 14px 16px;
            margin-bottom: 10px;
            transition: transform 0.18s ease;
        }}
        .phase-card:hover {{ transform: translateX(3px); }}
        .phase-card.high {{ border-left-color: #FF4D94; }}
        .phase-card.med {{ border-left-color: #FF6B2C; }}
        .phase-card.low {{ border-left-color: #10B981; }}

        .badge {{
            display: inline-block; padding: 3px 10px;
            border-radius: 999px; font-size: 0.72rem; font-weight: 700;
        }}
        .badge-high {{ background: #FCE7F3; color: #9D174D; }}
        .badge-med {{ background: #FFEDD5; color: #9A3412; }}
        .badge-low {{ background: #D1FAE5; color: #065F46; }}
        .badge-info {{ background: #EDE9FE; color: #4C1D95; }}

        /* ---------- Buttons ---------- */
        div.stButton > button[kind="primary"],
        div[data-testid="stFormSubmitButton"] > button[kind="primary"] {{
            background: linear-gradient(135deg, #5B21B6 0%, #7C3AED 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
            border-radius: 12px !important;
            font-weight: 700 !important;
            min-height: 2.85rem !important;
            box-shadow: 0 8px 20px rgba(91, 33, 182, 0.25) !important;
            transition: transform 0.16s ease, box-shadow 0.16s ease !important;
        }}
        div.stButton > button[kind="primary"]:hover,
        div[data-testid="stFormSubmitButton"] > button[kind="primary"]:hover {{
            transform: translateY(-1px);
            background: linear-gradient(135deg, #4C1D95 0%, #6D28D9 100%) !important;
        }}
        div.stButton > button {{
            border-radius: 12px !important;
            font-weight: 600 !important;
            color: #18162C !important;
            background: #FFFFFF !important;
            border: 1.5px solid #DDD6FE !important;
        }}
        div.stButton > button:hover {{
            border-color: #6D28D9 !important;
            color: #4C1D95 !important;
        }}
        div[data-testid="stMetric"] {{
            background: #FFFFFF;
            border: 1.5px solid #EAE6FF;
            border-radius: 14px;
            padding: 14px 16px;
        }}
        </style>
        """
    )


def initials_for(name: str) -> str:
    parts = [p for p in name.strip().split() if p]
    if not parts:
        return "SB"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def readiness_tier(score: float) -> tuple[str, str]:
    """Return (label, color_hex) for a readiness score."""
    if score >= 75:
        return "Career Ready", "#10B981"
    if score >= 50:
        return "Strong Contender", "#5B21B6"
    if score >= 25:
        return "Building Momentum", "#FF6B2C"
    return "Foundation Builder", "#FF4D94"


def render_kpi_card(label: str, value: str, sub: str) -> str:
    return (
        f'<div class="kpi-card">'
        f'<div class="kpi-label">{html.escape(label)}</div>'
        f'<div class="kpi-value">{html.escape(value)}</div>'
        f'<div class="kpi-sub">{html.escape(sub)}</div>'
        f'</div>'
    )


def render_skill_chips(skills: list[str], variant: str = "") -> None:
    if not skills:
        return
    cls = f"skill-chip {variant}".strip()
    chips = "".join(f'<span class="{cls}">{html.escape(s)}</span>' for s in skills)
    st.markdown(f'<div class="chip-row">{chips}</div>', unsafe_allow_html=True)


def render_readiness_gauge(score: float, title: str, subtitle: str) -> None:
    """Render an animated SVG donut readiness gauge card."""
    tier, color = readiness_tier(score)
    clamped = max(0.0, min(100.0, float(score)))
    radius = 44
    circumference = 2 * 3.14159 * radius
    offset = circumference * (1 - clamped / 100.0)
    render_html(
        f"""
        <div class="soft-card" style="display:flex;align-items:center;gap:22px;">
          <svg width="112" height="112" viewBox="0 0 112 112" style="flex-shrink:0;">
            <circle cx="56" cy="56" r="{radius}" fill="none" stroke="#EDE9FE" stroke-width="10"/>
            <circle cx="56" cy="56" r="{radius}" fill="none" stroke="{color}" stroke-width="10"
                    stroke-linecap="round"
                    stroke-dasharray="{circumference:.1f}"
                    stroke-dashoffset="{offset:.1f}"
                    style="animation: drawGauge 0.9s ease-out;"
                    transform="rotate(-90 56 56)"/>
            <text x="56" y="61" text-anchor="middle" font-size="20" font-weight="800" fill="#111026">{clamped:.0f}%</text>
          </svg>
          <div>
            <span class="badge" style="background:{color}1A;color:{color};margin-bottom:6px;">{html.escape(tier)}</span>
            <div style="font-size:1.15rem;font-weight:700;color:#111026;line-height:1.3;">{html.escape(title)}</div>
            <div style="font-size:0.86rem;color:#555270;margin-top:4px;line-height:1.45;">{html.escape(subtitle)}</div>
          </div>
        </div>
        """
    )


def get_role_description(data: dict[str, pd.DataFrame], occupation_code: str) -> str:
    occ = data["occupations"]
    row = occ[occ["occupation_code"].astype(str) == str(occupation_code)]
    if row.empty:
        return "Occupation details from O*NET."
    return str(row.iloc[0]["description"])


def get_role_quick_suggestions(data: dict[str, pd.DataFrame], occupation_code: str, limit: int = 8) -> list[str]:
    """Return top essential skills and hot/in-demand technologies for one-click adding."""
    suggestions: list[str] = []
    seen: set[str] = set()

    sw = data["software_skills"]
    sw_role = sw[sw["occupation_code"].astype(str) == str(occupation_code)].copy()
    if not sw_role.empty:
        sw_role["score"] = (
            (sw_role["in_demand"].astype(str).str.upper() == "Y").astype(int) * 2
            + (sw_role["hot_technology"].astype(str).str.upper() == "Y").astype(int)
        )
        sw_role = sw_role.sort_values(["score", "software_example"], ascending=[False, True])
        for item in sw_role["software_example"].dropna().astype(str).unique():
            if item.lower() not in seen:
                suggestions.append(item)
                seen.add(item.lower())
            if len(suggestions) >= limit // 2 + 1:
                break

    es = data["essential_skills"]
    es_role = es[es["occupation_code"].astype(str) == str(occupation_code)].sort_values(
        "data_value", ascending=False
    )
    for item in es_role["element_name"].dropna().astype(str):
        if item.lower() not in seen:
            suggestions.append(item)
            seen.add(item.lower())
        if len(suggestions) >= limit:
            break
    return suggestions


def roadmap_to_markdown(results: dict, roadmap_items: list[dict]) -> str:
    """Format the generated roadmap into a clean downloadable Markdown study plan."""
    lines = [
        f"# SkillBridge Learning Roadmap — {results['occupation_title']}",
        f"- **O*NET Code:** {results['occupation_code']}",
        f"- **Overall Skill Coverage:** {results['overall_skill_match_score']:.1f}%",
        f"- **Priority Tech Coverage:** {results['technology']['coverage_score']:.1f}%",
        "",
        "## Prioritized Action Plan",
    ]
    current_phase = None
    for item in roadmap_items:
        if item["phase"] != current_phase:
            current_phase = item["phase"]
            lines.append(f"\n### {current_phase}")
        lines.append(
            f"- [ ] **{item['skill']}** (`{item['priority']}` · {item['category']}) — {item['reason']}"
        )
    return "\n".join(lines)
