import re
from typing import Iterable
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


ALIASES = {
    "js": "javascript",
    "javascript es6": "javascript",
    "nodejs": "node.js",
    "node js": "node.js",
    "reactjs": "react",
    "react js": "react",
    "ml": "machine learning",
    "ai": "artificial intelligence",
    "nlp": "natural language processing",
    "cpp": "c++",
    "c plus plus": "c++",
    "c sharp": "c#",
    "py": "python",
    "postgres": "postgresql",
    "postgres sql": "postgresql",
    "excel": "microsoft excel",
    "jira": "atlassian jira",
    "aws": "amazon web services aws software",
    "sql": "structured query language sql",
}


def _basic_normalize(value: str) -> str:
    value = str(value).strip().lower()
    value = value.replace("&", " and ")
    value = re.sub(r"\s+", " ", value)
    # Keep programming-language symbols such as C++, C# and Node.js.
    value = re.sub(r"[^a-z0-9+#. ]", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def normalize_skill(value: str) -> str:
    """Normalize spacing/case and common abbreviations without fuzzy guessing."""
    key = _basic_normalize(value)
    return ALIASES.get(key, key)


def parse_student_skills(raw_skills: str | Iterable[str]) -> list[str]:
    """Accept newline, comma, or semicolon-separated manual skill input."""
    if isinstance(raw_skills, str):
        parts = re.split(r"[,;\n]+", raw_skills)
    else:
        parts = list(raw_skills)
    cleaned = []
    seen = set()
    for item in parts:
        item = str(item).strip().strip("-•")
        if not item:
            continue
        normalized = normalize_skill(item)
        if normalized and normalized not in seen:
            cleaned.append(normalized)
            seen.add(normalized)
    return cleaned


def _records_for_category(df: pd.DataFrame, category: str) -> list[dict]:
    records = []
    for _, row in df.iterrows():
        records.append({
            "skill": str(row["element_name"]),
            "importance": float(row["data_value"]),
            "element_id": str(row["element_id"]),
            "category": category,
            "hot_technology": False,
            "in_demand": False,
        })
    return records


def _related_suggestions(missing: list[dict], entered: list[str], threshold: float = 0.42) -> list[dict]:
    """Suggest similar text only; suggestions are NOT counted as matched skills."""
    if not missing or not entered:
        return missing
    candidate_names = [item["skill"] for item in missing]
    corpus = candidate_names + entered
    try:
        vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), min_df=1)
        matrix = vectorizer.fit_transform(corpus)
        similarities = cosine_similarity(matrix[:len(candidate_names)], matrix[len(candidate_names):])
        updated = []
        for index, item in enumerate(missing):
            best_index = similarities[index].argmax()
            best_score = float(similarities[index, best_index])
            result = dict(item)
            if best_score >= threshold:
                result["related_to"] = entered[best_index]
                result["similarity"] = round(best_score, 3)
            updated.append(result)
        return updated
    except ValueError:
        return missing


def analyze_skills(data: dict[str, pd.DataFrame], occupation_code: str, raw_student_skills: str | Iterable[str]) -> dict:
    """Compare entered skills with O*NET requirements for one selected occupation.

    The three skill categories are scored separately and then averaged equally.
    Software examples are reported in a separate technology coverage section.
    """
    entered = parse_student_skills(raw_student_skills)
    entered_set = set(entered)

    role = data["cs_roles"]
    selected = role[role["occupation_code"].astype(str) == str(occupation_code)]
    if selected.empty:
        raise ValueError("Please select a valid career from the career list.")
    role_title = str(selected.iloc[0]["occupation_title"])

    category_frames = {
        "Essential skills": data["essential_skills"],
        "Knowledge": data["knowledge"],
        "Transferable skills": data["transferable_skills"],
    }
    category_results = {}
    category_scores = []

    for category, frame in category_frames.items():
        role_df = frame[frame["occupation_code"].astype(str) == str(occupation_code)]
        requirements = _records_for_category(role_df, category)
        matched, missing = [], []
        for item in requirements:
            target_key = normalize_skill(item["skill"])
            if target_key in entered_set:
                matched.append(item)
            else:
                missing.append(item)
        total_weight = sum(max(item["importance"], 0.01) for item in requirements)
        matched_weight = sum(max(item["importance"], 0.01) for item in matched)
        score = (matched_weight / total_weight * 100) if total_weight else 0.0
        category_scores.append(score)
        missing = _related_suggestions(missing, entered)
        matched = sorted(matched, key=lambda x: x["importance"], reverse=True)
        missing = sorted(missing, key=lambda x: x["importance"], reverse=True)
        category_results[category] = {
            "score": round(score, 1),
            "total": len(requirements),
            "matched": matched,
            "missing": missing,
        }

    overall_score = sum(category_scores) / len(category_scores) if category_scores else 0.0

    software_df = data["software_skills"]
    software_df = software_df[software_df["occupation_code"].astype(str) == str(occupation_code)].copy()
    software_records = []
    if not software_df.empty:
        for name, group in software_df.groupby("software_example", dropna=True):
            name = str(name)
            software_records.append({
                "skill": name,
                "category": "Software / technology",
                "hot_technology": bool((group["hot_technology"].astype(str).str.upper() == "Y").any()),
                "in_demand": bool((group["in_demand"].astype(str).str.upper() == "Y").any()),
            })

    technology_matched, technology_missing = [], []
    for item in software_records:
        if normalize_skill(item["skill"]) in entered_set:
            technology_matched.append(item)
        else:
            technology_missing.append(item)

    priority_pool = [item for item in software_records if item["hot_technology"] or item["in_demand"]]
    if not priority_pool:
        priority_pool = software_records
    priority_names = {item["skill"] for item in priority_pool}
    matched_priority = [item for item in technology_matched if item["skill"] in priority_names]
    technology_score = (len(matched_priority) / len(priority_pool) * 100) if priority_pool else 0.0
    technology_missing_priority = [item for item in technology_missing if item["skill"] in priority_names]
    technology_missing_priority.sort(
        key=lambda x: (x["in_demand"], x["hot_technology"], x["skill"].lower()),
        reverse=True
    )
    technology_matched.sort(key=lambda x: x["skill"].lower())

    return {
        "occupation_code": str(occupation_code),
        "occupation_title": role_title,
        "student_skills": entered,
        "overall_skill_match_score": round(overall_score, 1),
        "category_results": category_results,
        "technology": {
            "coverage_score": round(technology_score, 1),
            "priority_total": len(priority_pool),
            "matched_priority": len(matched_priority),
            "matched": technology_matched,
            "recommended_missing": technology_missing_priority[:30],
            "all_missing_count": len(technology_missing),
        },
    }
