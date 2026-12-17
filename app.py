"""SkillBridge — AI-Powered Adaptive Career Intelligence & Skill Gap Analyzer."""

from __future__ import annotations

import html
import pandas as pd
import streamlit as st

from ai_advisor import (
    analyze_resume_ats_and_bullets,
    chat_with_career_mentor,
    extract_implicit_skills_with_gemini,
    extract_jd_requirements,
    generate_ai_study_plan,
    generate_skill_quiz,
    resolve_api_key,
)
from auth import (
    authenticate_user,
    get_user_record,
    register_user,
    save_user_analysis,
)
from data_loader import list_roles, load_data
from feature_pipeline import build_feature_matrix, encode_technology_features
from resume_parser import extract_resume_text, extract_skills_from_text
from roadmap import build_roadmap
from skill_matcher import analyze_skills, parse_student_skills
from ui_components import (
    STARTER_PROFILES,
    get_role_description,
    get_role_quick_suggestions,
    initials_for,
    inject_global_css,
    readiness_tier,
    render_html,
    render_kpi_card,
    render_readiness_gauge,
    render_skill_chips,
    roadmap_to_markdown,
)


st.set_page_config(
    page_title="SkillBridge | Adaptive Career Intelligence",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
#MainMenu {
    visibility: hidden;
}

footer {
    visibility: hidden;
}

header {
    visibility: hidden;
}
</style>
""", unsafe_allow_html=True)

PAGES = [
    "🏠 Dashboard",
    "🎯 Skill Gap Analyzer",
    "💬 Career Chatbot",
    "🧭 Career Explorer",
    "📘 About & Guide",
]


@st.cache_data(show_spinner="Loading O*NET career intelligence data...")
def get_data():
    return load_data()


@st.cache_data(show_spinner=False)
def cached_analyze_skills(data, occupation_code: str, skills: tuple[str, ...]):
    """Cache repeated role/skill comparisons used by the Ripple Simulator."""
    return analyze_skills(data, occupation_code, list(skills))


@st.cache_data(show_spinner=False)
def cached_feature_pipeline(data, occupation_code: str):
    """Build feature tables once per dataset and occupation."""
    return (
        build_feature_matrix(data, occupation_code),
        encode_technology_features(data, occupation_code),
    )


def _init_session_state() -> None:
    defaults = {
        "auth_user": None,
        "nav_page": "🏠 Dashboard",
        "selected_role_code": "15-1252.00",
        "skill_input_text": "",
        "analysis_results": None,
        "last_resume_key": None,
        "resume_extracted_skills": [],
        "resume_text_preview": "",
        "gemini_api_key": "",
        "ai_study_plan": "",
        "ai_quiz": [],
        "ai_ats_report": "",
        "jd_analysis": None,
        "chat_history": [],
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _login_success(user: dict) -> None:
    st.session_state["auth_user"] = user
    st.session_state["selected_role_code"] = user.get("target_role_code", "15-1252.00")
    st.session_state["nav_page"] = "🏠 Dashboard"
    st.session_state["analysis_results"] = None


def _logout() -> None:
    st.session_state["auth_user"] = None
    st.session_state["analysis_results"] = None
    st.session_state["skill_input_text"] = ""
    st.session_state["last_resume_key"] = None
    st.session_state["resume_extracted_skills"] = []
    st.session_state["resume_text_preview"] = ""
    st.session_state["chat_history"] = []
    st.session_state["nav_page"] = "🏠 Dashboard"


def _set_target_and_open_analyzer(role_code: str, prefill_skills: str | None = None) -> None:
    st.session_state["selected_role_code"] = role_code
    if prefill_skills is not None:
        st.session_state["skill_input_text"] = prefill_skills
    st.session_state["nav_page"] = "🎯 Skill Gap Analyzer"


def _apply_starter_profile(skills: list[str]) -> None:
    st.session_state["skill_input_text"] = ", ".join(skills)


def _append_skill_chip(skill: str) -> None:
    current = st.session_state.get("skill_input_text", "").strip()
    existing_norm = {s.lower() for s in parse_student_skills(current)}
    if skill.lower() in existing_norm:
        return
    st.session_state["skill_input_text"] = f"{current}, {skill}" if current else skill


def _merge_skills_into_input(new_skills: list[str]) -> None:
    current = st.session_state.get("skill_input_text", "").strip()
    existing_norm = {s.lower() for s in parse_student_skills(current)}
    additions = [s for s in new_skills if s.lower() not in existing_norm]
    if not additions:
        return
    joined = ", ".join(additions)
    st.session_state["skill_input_text"] = f"{current}, {joined}" if current else joined


def render_login_page(data: dict[str, pd.DataFrame], roles: pd.DataFrame) -> None:
    """Render animated Sign In / Create Account portal matching the reference style."""
    inject_global_css(hide_sidebar=True)

    role_count = len(roles)
    req_count = sum(len(data[k]) for k in ("essential_skills", "knowledge", "transferable_skills"))
    tech_count = len(data["software_skills"])

    render_html(
        f"""
        <div class="hero-headline-wrap">
          <div class="top-pill">🎯 SKILLBRIDGE · ADAPTIVE CAREER INTELLIGENCE</div>
          <div class="main-display-title">
            Analyze Career <span class="inline-badge-heart">💗</span> Skills in Real-Time,
            Offering Actionable Insights <span class="inline-badge-orb">🔮</span> and Roadmaps
          </div>
          <div style="font-size:0.98rem;color:#555270;max-width:650px;margin:0 auto;line-height:1.5;">
            Upload your resume or enter your stack to benchmark against
            <span class="pink-stat-pill">+{req_count:,} O*NET Benchmarks</span>
            across {role_count} CS career tracks.
          </div>
        </div>
        """
    )

    left_col, right_col = st.columns([1.12, 1.0], gap="large")

    with left_col:
        render_html(
            f"""
            <div class="auth-stage">
              <div class="auth-gold-layer"></div>
              <div class="auth-showcase">
                <div class="orbit-ring"></div>
                <div class="orb-one"></div>
                <div class="auth-content">
                  <div class="auth-title">From Resume to Roadmap in 3 Smart Steps</div>
                  <div class="auth-lead">
                    Compare your real competencies against {tech_count:,} Hot &amp; In-Demand technologies and industry standards.
                  </div>
                  <div class="step-grid">
                    <div class="step-shell s1">
                      <div class="step-caption">Upload Resume or Pick Skills</div>
                      <div class="step-box orange">
                        <div class="step-icon">📄</div>
                        <div class="step-tag">PDF &amp; DOCX Ready</div>
                        <div class="step-num">01 →</div>
                      </div>
                    </div>
                    <div class="step-shell s2">
                      <div class="step-caption">Connect, Score &amp; Benchmark</div>
                      <div class="step-box pink">
                        <div class="step-icon">💗</div>
                        <div class="step-tag">Real-Time Match</div>
                        <div class="step-num">02 →</div>
                      </div>
                    </div>
                    <div class="step-shell s3">
                      <div class="step-caption">Prioritized Study Roadmap</div>
                      <div class="step-box violet">
                        <div class="step-icon">🗺️</div>
                        <div class="step-tag">Phase 1 → Phase 3</div>
                        <div class="step-num">03 →</div>
                      </div>
                    </div>
                  </div>
                  <div class="multi-bar">
                    <span style="width:44%;background:#7C3AED;"></span>
                    <span style="width:32%;background:#FF4D94;"></span>
                    <span style="width:24%;background:#FACC15;"></span>
                  </div>
                  <div class="demo-box">
                    <strong>Quick Demo Credentials</strong><br/>
                    Username / Email: <code>student</code> or <code>student@skillbridge.ai</code><br/>
                    Password: <code>Skill@2026</code> &nbsp;|&nbsp; Alt: <code>demo</code> / <code>demo123</code>
                  </div>
                </div>
              </div>
            </div>
            """
        )

    with right_col:
        with st.container(border=True):
            st.markdown("### Sign In to Your Account")
            st.caption("Enter your student credentials or register a new profile.")

            sign_in_tab, sign_up_tab = st.tabs(["🔐 Sign In", "✨ Create Account"])

            with sign_in_tab:
                with st.form("login_form"):
                    identifier = st.text_input(
                        "Username or Email",
                        placeholder="student@skillbridge.ai",
                    )
                    password = st.text_input(
                        "Password",
                        type="password",
                        placeholder="Enter your password",
                    )
                    submit_login = st.form_submit_button(
                        "Sign In to Dashboard →", type="primary", use_container_width=True
                    )

                if submit_login:
                    ok, payload = authenticate_user(identifier, password)
                    if ok:
                        _login_success(payload)
                        st.rerun()
                    else:
                        st.error(payload)

                st.caption("Want to preview immediately?")
                if st.button("🚀 Instant Demo Student Login", use_container_width=True):
                    ok, payload = authenticate_user("student", "Skill@2026")
                    if ok:
                        _login_success(payload)
                        st.rerun()

            with sign_up_tab:
                role_map = {
                    f"{row.occupation_title} ({row.occupation_code})": row.occupation_code
                    for row in roles.itertuples(index=False)
                }
                with st.form("signup_form"):
                    full_name = st.text_input("Full Name", placeholder="e.g., Vedhaanth C")
                    c1, c2 = st.columns(2)
                    with c1:
                        new_username = st.text_input("Username", placeholder="vedhaanth_c")
                    with c2:
                        new_email = st.text_input("Email", placeholder="you@college.edu")
                    c3, c4 = st.columns(2)
                    with c3:
                        track = st.text_input("Branch / Year", placeholder="B.Tech CSE · 3rd Year")
                    with c4:
                        target_label = st.selectbox("Target Career", list(role_map.keys()))
                    p1, p2 = st.columns(2)
                    with p1:
                        new_password = st.text_input("Password", type="password", placeholder="Min 6 characters")
                    with p2:
                        confirm_password = st.text_input("Confirm Password", type="password", placeholder="Repeat password")
                    submit_signup = st.form_submit_button(
                        "Create Account & Continue →", type="primary", use_container_width=True
                    )

                if submit_signup:
                    ok, payload = register_user(
                        full_name=full_name,
                        username=new_username,
                        email=new_email,
                        password=new_password,
                        confirm_password=confirm_password,
                        track=track,
                        target_role_code=role_map[target_label],
                    )
                    if ok:
                        _login_success(payload)
                        st.rerun()
                    else:
                        st.error(payload)


def render_sidebar(user: dict, roles: pd.DataFrame) -> str:
    """Render user profile card, navigation menu, and Sign Out button."""
    role_lookup = dict(zip(roles["occupation_code"].astype(str), roles["occupation_title"].astype(str)))
    target_title = role_lookup.get(user.get("target_role_code", ""), "Software Developers")
    initials = initials_for(user.get("full_name", "Student"))

    with st.sidebar:
        render_html(
            f"""
            <div class="sb-profile-card">
              <div class="sb-avatar">{html.escape(initials)}</div>
              <div class="sb-name">{html.escape(user.get("full_name", "Student"))}</div>
              <div class="sb-sub">@{html.escape(user.get("username", "user"))} · {html.escape(user.get("track", "CS Student"))}</div>
              <div class="sb-role-pill">🎯 {html.escape(target_title)}</div>
            </div>
            """
        )

        selected_page = st.radio(
            "Navigation",
            PAGES,
            key="nav_page",
            label_visibility="collapsed",
        )

        st.markdown("---")
        with st.expander("🤖 Gemini AI Key", expanded=False):
            active_key = resolve_api_key(st.session_state.get("gemini_api_key", ""))
            if active_key:
                st.caption("✅ Gemini API key configured")
            st.text_input(
                "Override API Key (optional)",
                type="password",
                key="gemini_api_key",
                placeholder="AIza... or AQ...",
            )

        history = user.get("history", [])
        st.caption(f"Saved assessments: **{len(history)}**")
        st.caption("Dataset: **O*NET 31.0 · 14 CS Roles**")

        if st.button("🚪 Sign Out", use_container_width=True, on_click=_logout):
            st.rerun()

    return selected_page


def render_dashboard_page(user: dict, data: dict[str, pd.DataFrame], roles: pd.DataFrame) -> None:
    """Personalized welcome dashboard."""
    role_lookup = dict(zip(roles["occupation_code"].astype(str), roles["occupation_title"].astype(str)))
    target_code = user.get("target_role_code", "15-1252.00")
    target_title = role_lookup.get(target_code, "Software Developers")
    history = user.get("history", [])
    latest = history[0] if history else None

    first_name = user.get("full_name", "Student").split()[0]
    render_html(
        f"""
        <div class="hero-banner">
          <div class="hero-eyebrow">Welcome back · {html.escape(user.get("track", "CS Learner"))}</div>
          <div class="hero-title">Hello, {html.escape(first_name)}! Ready to level up for {html.escape(target_title)}?</div>
          <div class="hero-sub">Upload your resume or test skill combinations to turn missing O*NET competencies into an actionable roadmap.</div>
        </div>
        """
    )

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(
            render_kpi_card("Target Role", target_title[:22] + ("…" if len(target_title) > 22 else ""), f"Code {target_code}"),
            unsafe_allow_html=True,
        )
    with k2:
        score_str = f"{latest['overall_score']:.1f}%" if latest else "—"
        tier_str = readiness_tier(latest["overall_score"])[0] if latest else "Run first check"
        st.markdown(render_kpi_card("Latest Readiness", score_str, tier_str), unsafe_allow_html=True)
    with k3:
        tech_str = f"{latest['tech_score']:.1f}%" if latest else "—"
        st.markdown(render_kpi_card("Tech Stack Match", tech_str, "Hot & In-Demand tools"), unsafe_allow_html=True)
    with k4:
        st.markdown(
            render_kpi_card("Assessments Saved", str(len(history)), f"{len(roles)} CS careers indexed"),
            unsafe_allow_html=True,
        )

    st.markdown("### ⚡ Quick Launch")
    c_left, c_right = st.columns([1.25, 1.0], gap="large")

    with c_left:
        st.markdown("#### Popular CS Career Tracks")
        featured_codes = ["15-1252.00", "15-2051.00", "15-1212.00", "15-1254.00"]
        f_cols = st.columns(2)
        for idx, code in enumerate(featured_codes):
            title = role_lookup.get(code, code)
            desc = get_role_description(data, code)
            short_desc = desc[:105].rsplit(" ", 1)[0] + "…"
            with f_cols[idx % 2]:
                render_html(
                    f"""
                    <div class="soft-card" style="min-height:142px;">
                      <div style="font-weight:700;color:#111026;font-size:0.96rem;">{html.escape(title)}</div>
                      <div style="font-size:0.8rem;color:#4B5563;margin:6px 0 0 0;line-height:1.45;">{html.escape(short_desc)}</div>
                    </div>
                    """
                )
                st.button(
                    f"Analyze {title.split()[0]} →",
                    key=f"dash_go_{code}",
                    use_container_width=True,
                    on_click=_set_target_and_open_analyzer,
                    args=(code,),
                )

    with c_right:
        st.markdown("#### Recent Assessment History")
        if history:
            for idx, entry in enumerate(history[:4]):
                tier_label, tier_color = readiness_tier(entry["overall_score"])
                render_html(
                    f"""
                    <div class="soft-card" style="padding:13px 16px;">
                      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
                        <strong style="font-size:0.92rem;color:#111026;">{html.escape(entry["occupation_title"])}</strong>
                        <span class="badge" style="background:{tier_color}1A;color:{tier_color};">{entry["overall_score"]:.1f}% · {html.escape(tier_label)}</span>
                      </div>
                      <div style="font-size:0.78rem;color:#4B5563;margin-top:4px;">
                        {entry["skills_count"]} skills · Tech coverage {entry["tech_score"]:.1f}% · {html.escape(entry["timestamp"])}
                      </div>
                    </div>
                    """
                )
                if idx == 0 and entry.get("skills"):
                    st.button(
                        "↻ Re-open Latest Skills in Analyzer",
                        key="reload_latest_btn",
                        use_container_width=True,
                        on_click=_set_target_and_open_analyzer,
                        args=(entry["occupation_code"], ", ".join(entry["skills"])),
                    )
        else:
            render_html(
                """
                <div class="soft-card">
                  <div style="font-weight:700;color:#111026;">No assessments yet</div>
                  <p style="font-size:0.86rem;color:#4B5563;margin:6px 0 0 0;">
                    Jump into the Skill Gap Analyzer, upload your PDF/DOCX resume or pick a starter profile, and generate your personalized roadmap.
                  </p>
                </div>
                """
            )
            st.button(
                "🎯 Start My First Skill Assessment",
                type="primary",
                use_container_width=True,
                on_click=_set_target_and_open_analyzer,
                args=(target_code,),
            )


def _render_category_detail(section: dict, category_name: str) -> None:
    st.metric(f"{category_name} coverage", f"{section['score']:.1f}%")
    st.progress(min(max(section["score"] / 100.0, 0.0), 1.0))
    st.caption(f"{len(section['matched'])} matched · {len(section['missing'])} missing requirements")

    left, right = st.columns(2, gap="medium")
    with left:
        st.markdown("#### ✅ Matched Requirements")
        if section["matched"]:
            render_skill_chips(
                [f"{m['skill']} ({m['importance']:.1f})" for m in section["matched"]],
                variant="matched",
            )
        else:
            st.info("No exact matches found in this category yet.")

    with right:
        st.markdown("#### 📌 Missing / To Develop")
        if section["missing"]:
            missing_df = pd.DataFrame(section["missing"])
            cols = ["skill", "importance"]
            cols += [col for col in ("related_to", "similarity") if col in missing_df.columns]
            st.dataframe(
                missing_df[cols].rename(
                    columns={
                        "skill": "Requirement",
                        "importance": "Importance (/5)",
                        "related_to": "Similar to your input",
                        "similarity": "Similarity",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.success("All listed requirements matched!")


def render_analyzer_page(user: dict, data: dict[str, pd.DataFrame], roles: pd.DataFrame) -> None:
    """Interactive Skill Gap Analyzer with PDF/DOCX Resume Upload, quick presets, and results."""
    render_html(
        """
        <div class="hero-banner">
          <div class="hero-eyebrow">Interactive Gap Diagnostics</div>
          <div class="hero-title">Analyze Your Career Skill Gap</div>
          <div class="hero-sub">Upload your PDF/DOCX resume or build your skill stack manually, then compare against O*NET occupational requirements.</div>
        </div>
        """
    )

    codes = roles["occupation_code"].astype(str).tolist()
    titles = roles["occupation_title"].astype(str).tolist()
    label_by_code = {c: f"{t} ({c})" for c, t in zip(codes, titles)}
    code_by_label = {v: k for k, v in label_by_code.items()}

    default_code = st.session_state.get("selected_role_code", codes[0])
    if default_code not in label_by_code:
        default_code = codes[0]

    selected_label = st.selectbox(
        "1️⃣ Target Career Occupation",
        list(label_by_code.values()),
        index=codes.index(default_code),
    )
    selected_code = code_by_label[selected_label]
    st.session_state["selected_role_code"] = selected_code

    role_desc = get_role_description(data, selected_code)
    with st.expander("📄 View O*NET Role Description", expanded=False):
        st.write(role_desc)

    # ---------- Resume Upload (PDF / DOCX) ----------
    with st.container(border=True):
        st.markdown("#### 📄 Upload Resume (Optional · PDF or DOCX)")
        st.caption("Automatically extract O*NET skills and technologies from your resume and merge them into your profile below.")
        uploaded_file = st.file_uploader(
            "Choose your resume file",
            type=["pdf", "docx"],
            label_visibility="collapsed",
        )
        if uploaded_file is not None:
            file_key = f"{uploaded_file.name}:{uploaded_file.size}"
            if st.session_state.get("last_resume_key") != file_key:
                raw_bytes = uploaded_file.getvalue()
                extracted_text, err_msg = extract_resume_text(uploaded_file.name, raw_bytes)
                st.session_state["last_resume_key"] = file_key
                st.session_state["resume_text_preview"] = extracted_text
                if err_msg:
                    st.session_state["resume_extracted_skills"] = []
                    st.warning(err_msg)
                else:
                    detected = extract_skills_from_text(extracted_text, data)
                    st.session_state["resume_extracted_skills"] = detected
                    if detected:
                        _merge_skills_into_input(detected)
                    else:
                        st.info("Text was extracted, but no standard O*NET skill keywords were recognized. You can type additional skills below.")

        extracted_skills = st.session_state.get("resume_extracted_skills", [])
        if extracted_skills:
            st.success(f"Detected {len(extracted_skills)} skills from your resume and added them below:")
            render_skill_chips(extracted_skills[:24], variant="matched")
        if st.session_state.get("resume_text_preview"):
            with st.expander("🔍 Preview Extracted Resume Text"):
                st.text(st.session_state["resume_text_preview"][:2500])
            if st.button("✨ Extract Implicit Skills with Gemini AI", key="gemini_resume_btn"):
                api_key = resolve_api_key(st.session_state.get("gemini_api_key", ""))
                try:
                    with st.spinner("Gemini is analyzing your resume projects & experience..."):
                        ai_skills = extract_implicit_skills_with_gemini(
                            st.session_state["resume_text_preview"],
                            selected_label.split(" (")[0],
                            api_key,
                        )
                    if ai_skills:
                        _merge_skills_into_input(ai_skills)
                        st.success(f"Gemini added {len(ai_skills)} skills to your profile below!")
                        st.rerun()
                except Exception as exc:
                    st.error(f"Gemini extraction failed: {exc}")

    st.markdown("#### 2️⃣ Build or Refine Your Skill Profile")
    st.caption("Load a quick starter template or click any suggested skill/technology below to add it:")

    starter_cols = st.columns(len(STARTER_PROFILES))
    for col, (label, preset_skills) in zip(starter_cols, STARTER_PROFILES.items()):
        with col:
            st.button(
                label,
                key=f"starter_{label}",
                use_container_width=True,
                on_click=_apply_starter_profile,
                args=(preset_skills,),
            )

    suggestions = get_role_quick_suggestions(data, selected_code, limit=8)
    if suggestions:
        st.caption(f"Quick-add top benchmarks for **{selected_label.split(' (')[0]}**:")
        chip_cols = st.columns(4)
        for idx, item in enumerate(suggestions):
            with chip_cols[idx % 4]:
                st.button(
                    f"+ {item}",
                    key=f"chip_{selected_code}_{idx}",
                    use_container_width=True,
                    on_click=_append_skill_chip,
                    args=(item,),
                )

    raw_skills = st.text_area(
        "Your current skills & tools (comma, semicolon, or newline separated)",
        key="skill_input_text",
        placeholder="Python, SQL, JavaScript, Machine Learning, Critical Thinking, Complex Problem Solving",
        height=130,
    )

    parsed_preview = parse_student_skills(raw_skills)
    if parsed_preview:
        st.caption(f"Recognized inputs ({len(parsed_preview)} normalized tokens):")
        render_skill_chips(parsed_preview[:24])

    c_run, c_clear = st.columns([3, 1])
    with c_run:
        run_clicked = st.button("✨ Analyze My Skill Gap", type="primary", use_container_width=True)
    with c_clear:
        if st.button("Clear", use_container_width=True):
            st.session_state["analysis_results"] = None
            st.rerun()

    if run_clicked:
        if not raw_skills.strip():
            st.warning("Please upload a resume or enter at least one skill before running the analysis.")
        else:
            with st.spinner("Comparing your skill profile with O*NET benchmarks..."):
                results = analyze_skills(data, selected_code, raw_skills)
                st.session_state["analysis_results"] = results
                save_user_analysis(user["username"], results)
                refreshed = get_user_record(user["username"])
                if refreshed:
                    st.session_state["auth_user"] = refreshed

    results = st.session_state.get("analysis_results")
    if not results:
        st.info("Select a role, upload a resume or add skills above, and click **Analyze My Skill Gap** to view your personalized report.")
        return

    roadmap = build_roadmap(results)

    st.divider()
    g_col, m_col = st.columns([1.4, 1.6], gap="medium")
    with g_col:
        render_readiness_gauge(
            results["overall_skill_match_score"],
            results["occupation_title"],
            f"O*NET {results['occupation_code']} · Weighted coverage across Essential, Knowledge & Transferable skills",
        )
    with m_col:
        r1, r2, r3 = st.columns(3)
        with r1:
            st.markdown(
                render_kpi_card("Skills Entered", str(len(results["student_skills"])), "Normalized inputs"),
                unsafe_allow_html=True,
            )
        with r2:
            tech = results["technology"]
            st.markdown(
                render_kpi_card(
                    "Priority Tech",
                    f"{tech['matched_priority']}/{tech['priority_total']}",
                    f"{tech['coverage_score']:.1f}% matched",
                ),
                unsafe_allow_html=True,
            )
        with r3:
            st.markdown(
                render_kpi_card("Roadmap Items", str(len(roadmap)), "Prioritized gaps"),
                unsafe_allow_html=True,
            )

    overview_tab, ess_tab, road_tab, sim_tab, feat_tab, jd_ats_tab, ai_tab = st.tabs([
        "📊 Overview",
        "🧩 Essential Skills",
        "🗺️ Roadmap",
        "🔮 Ripple Simulator",
        "📐 Feature Pipeline",
        "📋 JD & ATS",
        "🤖 AI Coach & Quiz",
    ])

    with overview_tab:
        st.markdown("#### Category Readiness Breakdown")
        for cat_name, section in results["category_results"].items():
            c_name, c_bar, c_pct = st.columns([1.4, 3.0, 0.7])
            c_name.markdown(f"**{cat_name}**")
            c_bar.progress(min(max(section["score"] / 100.0, 0.0), 1.0))
            c_pct.markdown(f"**{section['score']:.1f}%**")

        chart_df = pd.DataFrame([
            {"Category": name, "Coverage (%)": section["score"]}
            for name, section in results["category_results"].items()
        ]).set_index("Category")
        st.bar_chart(chart_df, y="Coverage (%)", use_container_width=True)
        st.caption("Note: Similar-phrase suggestions shown inside category tabs help guide exploration and are not counted as exact matches.")

    with ess_tab:
        _render_category_detail(results["category_results"]["Essential skills"], "Essential skills")

    with road_tab:
        if not roadmap:
            st.success("No missing requirements identified by the current matching rules!")
        else:
            roadmap_df = pd.DataFrame(roadmap)
            dl1, dl2 = st.columns(2)
            with dl1:
                st.download_button(
                    "⬇️ Download Roadmap (CSV)",
                    data=roadmap_df.to_csv(index=False).encode("utf-8"),
                    file_name=f"skillbridge_roadmap_{results['occupation_code']}.csv",
                    mime="text/csv",
                    use_container_width=True,
                )
            with dl2:
                st.download_button(
                    "📝 Download Study Plan (Markdown)",
                    data=roadmap_to_markdown(results, roadmap).encode("utf-8"),
                    file_name=f"skillbridge_study_plan_{results['occupation_code']}.md",
                    mime="text/markdown",
                    use_container_width=True,
                )

            badge_cls = {"High": ("high", "badge-high"), "Medium": ("med", "badge-med"), "Foundation": ("low", "badge-low")}
            for phase in roadmap_df["phase"].drop_duplicates():
                st.markdown(f"#### {phase}")
                phase_rows = roadmap_df[roadmap_df["phase"] == phase]
                for row in phase_rows.itertuples(index=False):
                    card_cls, b_cls = badge_cls.get(row.priority, ("low", "badge-info"))
                    render_html(
                        f"""
                        <div class="phase-card {card_cls}">
                          <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;">
                            <strong style="font-size:0.95rem;color:#111026;">{html.escape(str(row.skill))}</strong>
                            <div>
                              <span class="badge badge-info">{html.escape(str(row.category))}</span>
                              <span class="badge {b_cls}">{html.escape(str(row.priority))}</span>
                            </div>
                          </div>
                          <div style="font-size:0.82rem;color:#4B5563;margin-top:4px;">{html.escape(str(row.reason))}</div>
                        </div>
                        """
                    )

    with sim_tab:
        st.markdown("#### 🔮 Skill Ripple (What-If) Simulator")
        st.caption("Select missing skills or technologies below to simulate how learning them boosts your readiness and unlocks adjacent CS careers.")

        candidate_gaps: list[str] = []
        seen_gap: set[str] = set()
        for cat in ("Essential skills", "Knowledge", "Transferable skills"):
            for item in results["category_results"][cat]["missing"][:4]:
                if item["skill"].lower() not in seen_gap:
                    candidate_gaps.append(item["skill"])
                    seen_gap.add(item["skill"].lower())
        for tech_item in results["technology"]["recommended_missing"][:6]:
            if tech_item["skill"].lower() not in seen_gap:
                candidate_gaps.append(tech_item["skill"])
                seen_gap.add(tech_item["skill"].lower())

        simulated_picks = st.multiselect(
            "Choose skills/technologies to simulate learning:",
            options=candidate_gaps,
            default=[],
            key="ripple_sim_picks",
        )

        if simulated_picks:
            sim_pool = list(results["student_skills"]) + simulated_picks
            sim_res = cached_analyze_skills(
                data, results["occupation_code"], tuple(sorted(sim_pool))
            )

            base_score = results["overall_skill_match_score"]
            new_score = sim_res["overall_skill_match_score"]
            base_tech = results["technology"]["coverage_score"]
            new_tech = sim_res["technology"]["coverage_score"]

            s1, s2, s3 = st.columns(3)
            s1.metric("Simulated Overall Readiness", f"{new_score:.1f}%", f"+{new_score - base_score:.1f}%")
            s2.metric("Simulated Tech Coverage", f"{new_tech:.1f}%", f"+{new_tech - base_tech:.1f}%")
            s3.metric("Skills Simulated", f"+{len(simulated_picks)}", "Added to profile")

            st.markdown("#### 🔓 Adjacent CS Careers Impact")
            career_rows = []
            for role_row in roles.itertuples(index=False):
                before_r = cached_analyze_skills(
                    data, role_row.occupation_code, tuple(sorted(results["student_skills"]))
                )
                after_r = cached_analyze_skills(
                    data, role_row.occupation_code, tuple(sorted(sim_pool))
                )
                gain = round(after_r["overall_skill_match_score"] - before_r["overall_skill_match_score"], 1)
                career_rows.append({
                    "Career": role_row.occupation_title,
                    "Current (%)": before_r["overall_skill_match_score"],
                    "Simulated (%)": after_r["overall_skill_match_score"],
                    "Boost (%)": gain,
                })
            career_df = pd.DataFrame(career_rows).sort_values("Simulated (%)", ascending=False)
            st.dataframe(career_df, use_container_width=True, hide_index=True)
        else:
            st.info("Select one or more skills above to see the ripple effect across all 14 CS roles.")

    with feat_tab:
        st.markdown("#### 📐 Feature Transformation & Feature Scaling Pipeline")
        st.caption(
            "Transforms O*NET categorical & frequency attributes (`OneHotEncoder`, `np.log1p` rarity, binary tech flags) "
            "and scales numeric features (`MinMaxScaler [0–1]`, `StandardScaler` z-score) into a unified Priority Index."
        )
        feat_df, tech_feat_df = cached_feature_pipeline(data, results["occupation_code"])
        if not feat_df.empty:
            f1, f2, f3 = st.columns(3)
            f1.metric("Encoded Features", str(len(feat_df)), "Skills & Knowledge rows")
            f2.metric("Top Priority Index", f"{feat_df['priority_index'].max():.1f}/100", "MinMax + Log-Rarity")
            f3.metric("Encoded Tech Tools", str(len(tech_feat_df)), "Binary Y/N -> 1/0 + MinMax")

            display_cols = [
                "element_name", "category", "importance",
                "importance_minmax", "importance_zscore",
                "role_frequency", "log_rarity", "priority_index",
            ]
            st.dataframe(
                feat_df[display_cols].rename(columns={
                    "element_name": "Skill / Knowledge",
                    "category": "Category",
                    "importance": "Raw Importance (1–5)",
                    "importance_minmax": "MinMax [0–1]",
                    "importance_zscore": "Z-Score",
                    "role_frequency": "Roles Count",
                    "log_rarity": "Log Rarity (log1p)",
                    "priority_index": "Priority Index (/100)",
                }),
                use_container_width=True,
                hide_index=True,
            )
            if not tech_feat_df.empty:
                st.markdown("##### Binary-Encoded & Scaled Technology Demand (Top 15)")
                st.dataframe(tech_feat_df.head(15), use_container_width=True, hide_index=True)

    with jd_ats_tab:
        api_key = resolve_api_key(st.session_state.get("gemini_api_key", ""))
        jd_col, ats_col = st.columns(2, gap="large")

        with jd_col:
            st.markdown("#### 📋 AI Job Description (JD) Matcher")
            st.caption("Paste any live job posting (LinkedIn / Naukri / Indeed) to compare its requirements against your skills.")
            jd_text = st.text_area(
                "Paste Job Description",
                height=170,
                placeholder="Paste job responsibilities, required skills, and preferred tools here...",
                key="jd_paste_box",
            )
            if st.button("🔍 Match Against Job Description", type="primary", use_container_width=True):
                if not jd_text.strip():
                    st.warning("Please paste a job description first.")
                else:
                    try:
                        with st.spinner("Gemini is extracting requirements from the JD..."):
                            st.session_state["jd_analysis"] = extract_jd_requirements(jd_text, api_key)
                    except Exception as exc:
                        st.error(f"JD extraction failed: {exc}")

            jd_res = st.session_state.get("jd_analysis")
            if jd_res:
                if jd_res.get("role_summary"):
                    st.info(jd_res["role_summary"])
                user_norm = set(results["student_skills"])
                from skill_matcher import normalize_skill
                req = jd_res.get("required_skills", [])
                matched_jd = [s for s in req if normalize_skill(s) in user_norm]
                missing_jd = [s for s in req if normalize_skill(s) not in user_norm]
                pct = (len(matched_jd) / len(req) * 100) if req else 0.0
                st.metric("JD Requirement Match", f"{pct:.1f}%", f"{len(matched_jd)}/{len(req)} matched")
                if matched_jd:
                    st.markdown("**✅ Matched JD Skills**")
                    render_skill_chips(matched_jd, variant="matched")
                if missing_jd:
                    st.markdown("**📌 Missing from JD**")
                    render_skill_chips(missing_jd, variant="hot")

        with ats_col:
            st.markdown("#### 📝 AI Resume Bullet Rewriter & ATS Check")
            st.caption("Compares your resume against target O*NET gaps and suggests quantified bullet points.")
            resume_src = st.session_state.get("resume_text_preview", "")
            if not resume_src:
                resume_src = st.text_area(
                    "Paste resume summary or bullet points (or upload PDF/DOCX above)",
                    height=170,
                    placeholder="Developed a web app using Python and SQL...",
                    key="ats_fallback_text",
                )
            if st.button("✨ Run ATS Check & Rewrite Bullets", type="primary", use_container_width=True):
                if not resume_src.strip():
                    st.warning("Upload a PDF/DOCX resume above or paste your resume text here first.")
                else:
                    try:
                        with st.spinner("Gemini is reviewing ATS keywords & rewriting bullets..."):
                            st.session_state["ai_ats_report"] = analyze_resume_ats_and_bullets(
                                resume_src, results, api_key
                            )
                    except Exception as exc:
                        st.error(f"ATS review failed: {exc}")

            if st.session_state.get("ai_ats_report"):
                st.markdown(st.session_state["ai_ats_report"])

    with ai_tab:
        api_key = resolve_api_key(st.session_state.get("gemini_api_key", ""))
        st.markdown("#### 🤖 Gemini Career Coach & Adaptive Skill Quiz")
        st.caption("Uses your O*NET gap results with `gemini-3.5-flash-lite` to generate a personalized study plan and proficiency check.")

        c_plan, c_quiz = st.columns(2)
        with c_plan:
            if st.button("📅 Generate 4-Week Study Plan & Projects", type="primary", use_container_width=True):
                try:
                    with st.spinner("Gemini is building your personalized 4-week roadmap..."):
                        st.session_state["ai_study_plan"] = generate_ai_study_plan(results, roadmap, api_key)
                except Exception as exc:
                    st.error(f"Could not generate study plan: {exc}")

        with c_quiz:
            if st.button("📝 Generate 4-Question Skill Quiz", use_container_width=True):
                try:
                    with st.spinner("Gemini is preparing your adaptive skill quiz..."):
                        st.session_state["ai_quiz"] = generate_skill_quiz(
                            results["occupation_title"],
                            results["student_skills"],
                            api_key,
                        )
                except Exception as exc:
                    st.error(f"Could not generate quiz: {exc}")

        if st.session_state.get("ai_study_plan"):
            st.markdown("---")
            st.markdown(st.session_state["ai_study_plan"])

        quiz_items = st.session_state.get("ai_quiz") or []
        if quiz_items:
            st.markdown("---")
            st.markdown("#### 🧠 Proficiency Verification Quiz")
            with st.form("ai_skill_quiz_form"):
                user_choices = []
                for idx, q in enumerate(quiz_items):
                    options = q.get("options", [])
                    picked = st.radio(
                        f"Q{idx + 1}. {q.get('question', '')}",
                        options,
                        key=f"quiz_q_{idx}",
                    )
                    user_choices.append(picked)
                check_quiz = st.form_submit_button("✅ Check My Answers", type="primary")

            if check_quiz:
                correct_count = 0
                for idx, q in enumerate(quiz_items):
                    options = q.get("options", [])
                    ans_idx = int(q.get("answer_index", 0))
                    correct_opt = options[ans_idx] if 0 <= ans_idx < len(options) else ""
                    if user_choices[idx] == correct_opt:
                        correct_count += 1
                        st.success(f"Q{idx + 1}: Correct! {q.get('explanation', '')}")
                    else:
                        st.error(f"Q{idx + 1}: Correct answer is **{correct_opt}**. {q.get('explanation', '')}")
                st.info(f"Quiz Score: **{correct_count} / {len(quiz_items)}**")


def render_chatbot_page(user: dict, data: dict[str, pd.DataFrame], roles: pd.DataFrame) -> None:
    """Domain-specific CS Career & Skill-Gap Chatbot grounded in O*NET data."""
    render_html(
        """
        <div class="hero-banner">
          <div class="hero-eyebrow">Domain-Specific AI Assistant</div>
          <div class="hero-title">SkillBridge Career Mentor</div>
          <div class="hero-sub">Ask about your target CS role, missing O*NET skills, project ideas, resume phrasing, or technical interview prep.</div>
        </div>
        """
    )

    role_lookup = dict(zip(roles["occupation_code"].astype(str), roles["occupation_title"].astype(str)))
    results = st.session_state.get("analysis_results")
    if results:
        missing_skills = [
            m["skill"]
            for cat in ("Essential skills", "Knowledge", "Transferable skills")
            for m in results["category_results"][cat]["missing"][:4]
        ]
        missing_tech = [t["skill"] for t in results["technology"]["recommended_missing"][:8]]
        context = {
            "occupation_code": results["occupation_code"],
            "occupation_title": results["occupation_title"],
            "overall_score": f"{results['overall_skill_match_score']:.1f}%",
            "student_skills": results["student_skills"],
            "missing_skills": missing_skills,
            "missing_tech": missing_tech,
        }
        st.caption(f"Context active: **{results['occupation_title']}** ({results['overall_skill_match_score']:.1f}% readiness)")
    else:
        code = st.session_state.get("selected_role_code", user.get("target_role_code", "15-1252.00"))
        context = {
            "occupation_code": code,
            "occupation_title": role_lookup.get(code, "Software Developers"),
            "overall_score": "Not analyzed yet",
            "student_skills": parse_student_skills(st.session_state.get("skill_input_text", "")),
            "missing_skills": [],
            "missing_tech": [],
        }
        st.caption(f"Context active: **{context['occupation_title']}** *(run Skill Gap Analyzer for personalized gap context)*")

    q_cols = st.columns(3)
    quick_prompts = [
        "What top 3 skills should I learn first?",
        "Suggest a portfolio project for my gaps",
        "Ask me 2 interview questions for this role",
    ]
    picked_quick = None
    for col, qp in zip(q_cols, quick_prompts):
        if col.button(qp, use_container_width=True):
            picked_quick = qp

    for msg in st.session_state["chat_history"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_prompt = st.chat_input("Ask SkillBridge Mentor about CS careers, skills, or interviews...")
    active_prompt = picked_quick or user_prompt

    if active_prompt:
        st.session_state["chat_history"].append({"role": "user", "content": active_prompt})
        with st.chat_message("user"):
            st.markdown(active_prompt)

        api_key = resolve_api_key(st.session_state.get("gemini_api_key", ""))
        with st.chat_message("assistant"):
            try:
                with st.spinner("Thinking..."):
                    reply = chat_with_career_mentor(st.session_state["chat_history"], context, api_key)
                st.markdown(reply)
                st.session_state["chat_history"].append({"role": "assistant", "content": reply})
            except Exception as exc:
                st.error(f"Chatbot error: {exc}")

    if st.session_state["chat_history"]:
        if st.button("Clear Chat"):
            st.session_state["chat_history"] = []
            st.rerun()


def render_explorer_page(data: dict[str, pd.DataFrame], roles: pd.DataFrame) -> None:
    """Browse all 14 O*NET CS occupations, requirements, and hot technologies."""
    render_html(
        """
        <div class="hero-banner">
          <div class="hero-eyebrow">O*NET Occupation Directory</div>
          <div class="hero-title">Explore 14 Computer Science Careers</div>
          <div class="hero-sub">Inspect official occupational descriptions, top essential skills, knowledge domains, and hot technologies before running your gap check.</div>
        </div>
        """
    )

    codes = roles["occupation_code"].astype(str).tolist()
    titles = roles["occupation_title"].astype(str).tolist()
    labels = [f"{t} ({c})" for c, t in zip(codes, titles)]
    choice = st.selectbox("Select a career to inspect", labels)
    code = codes[labels.index(choice)]
    title = titles[labels.index(choice)]

    render_html(
        f"""
        <div class="soft-card">
          <div style="font-size:1.15rem;font-weight:700;color:#111026;">{html.escape(title)}</div>
          <div style="font-size:0.8rem;color:#5B21B6;font-weight:600;margin-bottom:8px;">O*NET Code: {html.escape(code)}</div>
          <div style="font-size:0.92rem;color:#374151;line-height:1.55;">{html.escape(get_role_description(data, code))}</div>
        </div>
        """
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("#### Top Essential Skills")
        es = data["essential_skills"]
        top_es = es[es["occupation_code"].astype(str) == code].sort_values("data_value", ascending=False).head(8)
        st.dataframe(top_es[["element_name", "data_value"]].rename(columns={"element_name": "Skill", "data_value": "Importance"}), use_container_width=True, hide_index=True)

    with c2:
        st.markdown("#### Top Knowledge Areas")
        kn = data["knowledge"]
        top_kn = kn[kn["occupation_code"].astype(str) == code].sort_values("data_value", ascending=False).head(8)
        st.dataframe(top_kn[["element_name", "data_value"]].rename(columns={"element_name": "Knowledge", "data_value": "Importance"}), use_container_width=True, hide_index=True)

    with c3:
        st.markdown("#### Hot & In-Demand Tech")
        sw = data["software_skills"]
        sw_role = sw[sw["occupation_code"].astype(str) == code].copy()
        hot = sw_role[(sw_role["hot_technology"] == "Y") | (sw_role["in_demand"] == "Y")]["software_example"].drop_duplicates().head(16).tolist()
        render_skill_chips(hot, variant="hot")

    st.button(
        f"🎯 Target {title} in Analyzer →",
        type="primary",
        on_click=_set_target_and_open_analyzer,
        args=(code,),
    )


def render_about_page() -> None:
    """Explain methodology, datasets, and planned adaptive intelligence modules."""
    render_html(
        """
        <div class="hero-banner">
          <div class="hero-eyebrow">Methodology & Project Roadmap</div>
          <div class="hero-title">About SkillBridge</div>
          <div class="hero-sub">Transparent skill-gap benchmarking powered by O*NET occupational standards.</div>
        </div>
        """
    )

    c1, c2 = st.columns(2, gap="large")
    with c1:
        render_html(
            """
            <div class="soft-card">
              <h4>How Scoring Works</h4>
              <ul>
                <li><strong>Resume Extraction:</strong> Supports PDF &amp; DOCX upload to detect O*NET skills and technical keywords automatically.</li>
                <li><strong>Three Rated Categories:</strong> Essential Skills, Knowledge, and Transferable Skills are weighted by O*NET Importance (1–5) and averaged equally.</li>
                <li><strong>Software / Technology Radar:</strong> Tracked separately using Hot Technology and In-Demand flags.</li>
                <li><strong>Normalized Matching:</strong> Handles common aliases (e.g., <code>py → python</code>, <code>js → javascript</code>, <code>sql</code>).</li>
              </ul>
            </div>
            """
        )
    with c2:
        render_html(
            """
            <div class="soft-card">
              <h4>Current Scope & Next Milestones</h4>
              <ul>
                <li><strong>Current Version:</strong> Student Login/Signup, Resume PDF/DOCX Skill Extractor, Career Explorer, Interactive Skill Presets, Gap Analysis, and Exportable Roadmaps.</li>
                <li><strong>Planned Upgrades:</strong> Adaptive MCQ proficiency verification, Knowledge Graph prerequisite simulation, and curated course links.</li>
              </ul>
            </div>
            """
        )


def main() -> None:
    _init_session_state()

    try:
        data = get_data()
        roles = list_roles(data)
    except Exception as exc:
        st.error("The project data could not be loaded. Check that all required CSV files exist in `data/`.")
        st.exception(exc)
        st.stop()

    user = st.session_state.get("auth_user")
    if not user:
        render_login_page(data, roles)
        return

    inject_global_css(hide_sidebar=False)
    active_page = render_sidebar(user, roles)

    if active_page == "🏠 Dashboard":
        render_dashboard_page(user, data, roles)
    elif active_page == "🎯 Skill Gap Analyzer":
        render_analyzer_page(user, data, roles)
    elif active_page == "💬 Career Chatbot":
        render_chatbot_page(user, data, roles)
    elif active_page == "🧭 Career Explorer":
        render_explorer_page(data, roles)
    else:
        render_about_page()


if __name__ == "__main__":
    main()
