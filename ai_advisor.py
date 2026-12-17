"""Gemini API integration for resume skill inference, AI study plans, and adaptive MCQs."""

from __future__ import annotations

import json
import os
import re
import time

DEFAULT_MODEL = "gemini-3.5-flash-lite"
FALLBACK_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
]


def resolve_api_key(session_key: str = "") -> str:
    """Resolve Gemini API key from session state, Streamlit secrets, or environment."""
    if session_key and session_key.strip():
        return session_key.strip()
    try:
        import streamlit as st

        secret_val = st.secrets.get("GEMINI_API_KEY", "")
        if secret_val:
            return str(secret_val).strip()
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY", "").strip()


def _get_client(api_key: str):
    if not api_key:
        raise ValueError("Gemini API key is missing. Add it in the sidebar or `.streamlit/secrets.toml`.")
    try:
        from google import genai
    except ImportError as exc:
        raise ImportError("`google-genai` is not installed. Run: python -m pip install google-genai") from exc
    return genai.Client(api_key=api_key)


def _generate_with_fallback(client, prompt: str) -> str:
    """Call Gemini with automatic retry & model fallback on transient 503/404 errors."""
    last_exc: Exception | None = None
    for model_name in FALLBACK_MODELS:
        for attempt in range(2):
            try:
                response = client.models.generate_content(model=model_name, contents=prompt)
                return (response.text or "").strip()
            except Exception as exc:
                last_exc = exc
                err_str = str(exc)
                if "503" in err_str or "UNAVAILABLE" in err_str or "429" in err_str:
                    if attempt == 0:
                        time.sleep(0.6)
                        continue
                    break  # try next fallback model
                if "404" in err_str or "NOT_FOUND" in err_str:
                    break  # try next fallback model
                raise
    raise RuntimeError(
        f"Gemini servers are temporarily busy (503). Please wait a few seconds and try again. Details: {last_exc}"
    )


def extract_implicit_skills_with_gemini(resume_text: str, target_role: str, api_key: str) -> list[str]:
    """Use Gemini to extract both explicit and implied skills from resume text."""
    client = _get_client(api_key)
    prompt = (
        f"You are an expert technical career analyst. Target role: {target_role}.\n"
        "Extract all technical skills, programming languages, tools, frameworks, and workplace/soft skills "
        "explicitly mentioned or clearly implied by projects in the resume below.\n"
        "Return ONLY a JSON array of short skill strings (max 25 items), with no markdown or extra text.\n\n"
        f"Resume:\n{resume_text[:6000]}"
    )
    raw = _generate_with_fallback(client, prompt)
    match = re.search(r"\[.*\]", raw, re.DOTALL)
    if match:
        items = json.loads(match.group(0))
        if isinstance(items, list):
            return [str(x).strip() for x in items if str(x).strip()]
    return [part.strip() for part in raw.split(",") if part.strip()]


def generate_ai_study_plan(results: dict, roadmap_items: list[dict], api_key: str) -> str:
    """Generate a personalized 4-week study plan and 2 multi-skill project ideas."""
    client = _get_client(api_key)
    top_gaps = [f"{item['skill']} ({item['priority']} · {item['category']})" for item in roadmap_items[:12]]
    prompt = (
        f"You are an AI Career Coach. A student is targeting '{results['occupation_title']}' "
        f"(current overall readiness: {results['overall_skill_match_score']:.1f}%, "
        f"tech coverage: {results['technology']['coverage_score']:.1f}%).\n"
        f"Top prioritized skill gaps: {', '.join(top_gaps)}.\n\n"
        "Create:\n"
        "1. A practical **4-Week Study Plan** (Week 1 to Week 4) with clear weekly goals.\n"
        "2. **2 Portfolio Mini-Projects** that combine multiple missing skills above.\n"
        "Keep it concise, actionable, and formatted in clean Markdown."
    )
    return _generate_with_fallback(client, prompt)


def _offline_fallback_quiz(occupation_title: str) -> list[dict]:
    """Instant backup quiz if Gemini servers are temporarily unavailable (503)."""
    return [
        {
            "question": f"For {occupation_title}, which practice best improves code maintainability in team projects?",
            "options": [
                "Modular functions with unit tests and clear docstrings",
                "Putting all logic into a single global script",
                "Hardcoding credentials directly in source files",
                "Skipping version control until final deployment",
            ],
            "answer_index": 0,
            "explanation": "Modular code with tests and documentation makes debugging and collaboration reliable.",
        },
        {
            "question": "Which data structure provides O(1) average-time lookup by key?",
            "options": ["Linked List", "Hash Table / Dictionary", "Binary Search Tree", "Stack"],
            "answer_index": 1,
            "explanation": "Hash tables map keys to buckets for constant-time average lookups.",
        },
        {
            "question": "In SQL, which clause filters grouped aggregate results (e.g., COUNT(*) > 5)?",
            "options": ["WHERE", "ORDER BY", "HAVING", "DISTINCT"],
            "answer_index": 2,
            "explanation": "HAVING filters groups after GROUP BY, whereas WHERE filters individual rows.",
        },
        {
            "question": "Why is feature scaling (e.g., MinMaxScaler) important before distance-based ML?",
            "options": [
                "It removes all missing values automatically",
                "It prevents large-magnitude features from dominating distance calculations",
                "It converts text directly into SQL tables",
                "It doubles the number of training rows",
            ],
            "answer_index": 1,
            "explanation": "Scaling puts features on a comparable range so no single feature dominates.",
        },
    ]


def generate_skill_quiz(occupation_title: str, skills: list[str], api_key: str) -> list[dict]:
    """Generate 4 multiple-choice questions to verify proficiency in the student's skills."""
    client = _get_client(api_key)
    focus = ", ".join(skills[:8]) if skills else occupation_title
    prompt = (
        f"Create 4 concise multiple-choice questions to test a student's practical knowledge for "
        f"'{occupation_title}', focusing on: {focus}.\n"
        "Return ONLY a valid JSON array of objects, each with keys:\n"
        '- "question": string\n'
        '- "options": array of 4 strings\n'
        '- "answer_index": integer (0 to 3)\n'
        '- "explanation": short 1-sentence explanation\n'
        "No markdown fences, just raw JSON."
    )
    try:
        raw = _generate_with_fallback(client, prompt)
        match = re.search(r"\[.*\]", raw, re.DOTALL)
        if not match:
            return _offline_fallback_quiz(occupation_title)
        quiz = json.loads(match.group(0))
        if not isinstance(quiz, list) or not quiz:
            return _offline_fallback_quiz(occupation_title)
        return quiz
    except RuntimeError:
        return _offline_fallback_quiz(occupation_title)


def analyze_resume_ats_and_bullets(resume_text: str, results: dict, api_key: str) -> str:
    """Compare uploaded resume text against target O*NET gaps and rewrite bullets for ATS."""
    client = _get_client(api_key)
    missing_ess = [m["skill"] for m in results["category_results"]["Essential skills"]["missing"][:6]]
    missing_tech = [t["skill"] for t in results["technology"]["recommended_missing"][:8]]
    prompt = (
        f"You are an expert ATS Resume Reviewer for '{results['occupation_title']}'.\n"
        f"Current O*NET skill coverage: {results['overall_skill_match_score']:.1f}%.\n"
        f"Top missing O*NET skills: {', '.join(missing_ess)}.\n"
        f"Top missing hot technologies: {', '.join(missing_tech)}.\n\n"
        "Analyze the resume text below and return clean Markdown with:\n"
        "1. **ATS Keyword Gaps**: 6–8 high-impact keywords to add naturally.\n"
        "2. **3 Rewritten Quantified Bullet Points**: Take weak/generic lines from the resume "
        "(or typical student project lines if sparse) and rewrite them using the Action + Metric + Impact formula.\n"
        "3. **Quick Formatting / Clarity Tips**: 2–3 concise tips.\n\n"
        f"Resume Text:\n{resume_text[:5500]}"
    )
    return _generate_with_fallback(client, prompt)


def extract_jd_requirements(jd_text: str, api_key: str) -> dict:
    """Extract required and nice-to-have skills from a pasted Job Description."""
    client = _get_client(api_key)
    prompt = (
        "Extract the skills and technologies from this job description.\n"
        "Return ONLY valid JSON with keys:\n"
        '- "role_summary": short 1-sentence summary of the role\n'
        '- "required_skills": array of up to 18 concise skill/tool strings\n'
        '- "nice_to_have": array of up to 8 concise bonus skill strings\n'
        "No markdown fences, just raw JSON.\n\n"
        f"Job Description:\n{jd_text[:6000]}"
    )
    raw = _generate_with_fallback(client, prompt)
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        raise ValueError("Gemini did not return valid JSON for the job description.")
    parsed = json.loads(match.group(0))
    if not isinstance(parsed, dict):
        raise ValueError("Unexpected JD response format.")
    return {
        "role_summary": str(parsed.get("role_summary", "")).strip(),
        "required_skills": [str(s).strip() for s in parsed.get("required_skills", []) if str(s).strip()],
        "nice_to_have": [str(s).strip() for s in parsed.get("nice_to_have", []) if str(s).strip()],
    }


def chat_with_career_mentor(messages: list[dict], context: dict, api_key: str) -> str:
    """Domain-specific CS career chatbot grounded in the user's O*NET role and skill gaps."""
    client = _get_client(api_key)
    system_context = (
        "You are SkillBridge Mentor, a domain-specific Computer Science Career & Skill-Gap Advisor.\n"
        "Stay strictly focused on CS careers, O*NET skill gaps, learning roadmaps, portfolio projects, "
        "resumes, and technical interview preparation. Politely decline unrelated off-topic requests.\n\n"
        f"Student Profile Context:\n"
        f"- Target Career: {context.get('occupation_title', 'Software Developers')} ({context.get('occupation_code', '')})\n"
        f"- Overall Readiness: {context.get('overall_score', 'Not yet analyzed')}\n"
        f"- Current Skills: {', '.join(context.get('student_skills', [])[:20]) or 'None entered yet'}\n"
        f"- Top Missing O*NET Skills: {', '.join(context.get('missing_skills', [])[:10]) or 'N/A'}\n"
        f"- Top Missing Hot Tech: {', '.join(context.get('missing_tech', [])[:10]) or 'N/A'}\n"
    )
    history_lines = [
        f"{'Student' if m['role'] == 'user' else 'Mentor'}: {m['content']}"
        for m in messages[-8:]
    ]
    prompt = system_context + "\nConversation:\n" + "\n".join(history_lines) + "\nMentor:"
    return _generate_with_fallback(client, prompt)
