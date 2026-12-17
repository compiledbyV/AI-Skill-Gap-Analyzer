def build_roadmap(results: dict, max_items: int = 30) -> list[dict]:
    """Create a transparent learning order from O*NET importance and technology flags."""
    items = []

    # First prioritize gaps in the three O*NET-rated skill categories.
    for category, section in results["category_results"].items():
        for skill in section["missing"]:
            importance = float(skill["importance"])
            if importance >= 4.0:
                priority = "High"
                phase = "Phase 1 – Start here"
            elif importance >= 3.0:
                priority = "Medium"
                phase = "Phase 2 – Build next"
            else:
                priority = "Foundation"
                phase = "Phase 3 – Strengthen"
            items.append({
                "phase": phase,
                "skill": skill["skill"],
                "category": category,
                "priority": priority,
                "importance": importance,
                "reason": f"O*NET importance score: {importance:.2f}/5",
            })

    # Software technologies are kept distinct from rated skills.
    for tech in results["technology"]["recommended_missing"]:
        if tech["in_demand"]:
            priority, phase, reason = "High", "Phase 1 – Technology focus", "Marked in-demand in this O*NET record"
        elif tech["hot_technology"]:
            priority, phase, reason = "Medium", "Phase 2 – Technology focus", "Marked as hot technology in this O*NET record"
        else:
            priority, phase, reason = "Foundation", "Phase 3 – Explore", "Listed as a workplace technology example"
        items.append({
            "phase": phase,
            "skill": tech["skill"],
            "category": "Software / technology",
            "priority": priority,
            "importance": None,
            "reason": reason,
        })

    priority_order = {"High": 0, "Medium": 1, "Foundation": 2}
    items.sort(key=lambda x: (
        priority_order.get(x["priority"], 3),
        -(x["importance"] if x["importance"] is not None else 0),
        x["skill"].lower()
    ))
    return items[:max_items]
