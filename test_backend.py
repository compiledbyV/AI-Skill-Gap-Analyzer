from data_loader import load_data
from skill_matcher import analyze_skills
from roadmap import build_roadmap


def main():
    data = load_data()

    assert len(data["cs_roles"]) == 14
    assert len(data["occupations"]) == 14
    assert len(data["essential_skills"]) == 140
    assert len(data["knowledge"]) == 462
    assert len(data["transferable_skills"]) == 350
    assert len(data["software_skills"]) == 3884

    # These are real skill/technology names present in the supplied O*NET files.
    results = analyze_skills(
        data,
        "15-1252.00",
        "Critical Thinking, Reading Comprehension, Active Learning, "
        "Computers and Electronics, Mathematics, Programming, "
        "Complex Problem Solving, Python, JavaScript"
    )

    assert results["occupation_title"] == "Software Developers"
    assert results["overall_skill_match_score"] > 0
    assert 0 <= results["overall_skill_match_score"] <= 100
    assert results["technology"]["matched_priority"] >= 1

    roadmap = build_roadmap(results)
    assert isinstance(roadmap, list)

    print("Backend smoke test passed.")
    print("Career:", results["occupation_title"])
    print("Overall skill coverage:", results["overall_skill_match_score"], "%")
    print("Category scores:", {k: v["score"] for k, v in results["category_results"].items()})
    print("Priority technologies matched:", results["technology"]["matched_priority"])
    print("Roadmap items:", len(roadmap))


if __name__ == "__main__":
    main()
