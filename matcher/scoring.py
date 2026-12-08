"""Explainable match score, computed in Python. The LLM never chooses the number."""

CREDIT = {"matched": 1.0, "partial": 0.5, "missing": 0.0}
QUAL_CREDIT = {"met": 1.0, "partial": 0.5, "not_met": 0.0}
RELEVANCE = {"strong": 1.0, "moderate": 0.65, "weak": 0.3, "none": 0.0}
WEIGHTS = {"Required skills": 60, "Preferred skills": 10, "Experience": 20, "Qualifications": 10}


def _average(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def experience_ratio(required: float | None, actual: float | None, relevance: str) -> float:
    fit = RELEVANCE.get(relevance, 0.0)
    if required and actual is not None:
        return 0.5 * min(1.0, actual / required) + 0.5 * fit
    return fit


def compute_score(skills: list[dict], qualifications: list[dict], experience: dict) -> dict:
    """Weighted score. Categories the job description does not mention are left out and re-weighted."""
    ratios = {
        "Required skills": _average([CREDIT[s["status"]] for s in skills if s["importance"] == "required"]),
        "Preferred skills": _average([CREDIT[s["status"]] for s in skills if s["importance"] == "preferred"]),
        "Experience": experience_ratio(experience["required_years"], experience["candidate_years"],
                                       experience["relevance"]),
        "Qualifications": _average([QUAL_CREDIT[q["status"]] for q in qualifications]),
    }
    used = {k: v for k, v in ratios.items() if v is not None}
    total = sum(WEIGHTS[k] for k in used)
    breakdown = [{"category": k, "match_pct": round(v * 100), "weight": round(WEIGHTS[k] * 100 / total, 1),
                  "points": round(v * WEIGHTS[k] * 100 / total, 1)} for k, v in used.items()]
    overall = round(sum(v * WEIGHTS[k] for k, v in used.items()) * 100 / total)
    label = "Strong match" if overall >= 75 else "Moderate match" if overall >= 50 else "Low match"
    return {"overall": overall, "label": label, "breakdown": breakdown}
