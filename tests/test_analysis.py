from datetime import date

import pytest

from fake_llm import FakeClient
from matcher.analyzer import analyze_resume, generate_interview, improve_resume
from matcher.experience import estimate_years
from matcher.jd_processor import JDError, process_job_description, required_years, validate_jd
from matcher.scoring import compute_score
from matcher.textmatch import mentions


def test_term_matching():
    assert not mentions("JavaScript developer", "Java")
    assert not mentions("C++ code", "C")
    assert not mentions("ready to go", "Go")
    assert mentions("Used Amazon Web Services.", "AWS")


def test_experience_ignores_education(resume):
    assert estimate_years(resume, today=date(2025, 5, 15)) == 2.0
    assert estimate_years("No dates here") is None


def test_overlapping_roles_counted_once():
    text = "Experience\nJan 2022 - Dec 2022\nJun 2022 - Dec 2022"
    assert estimate_years(text) == 1.0


def test_required_years(jd_text):
    assert required_years(jd_text) == 2
    assert required_years("2-4 years of experience") == 2
    assert required_years("We were founded 10 years ago.") is None


def test_invented_jd_skill_dropped(analysed):
    jd, _ = analysed
    assert "Salesforce" not in jd["required_skills"]


def test_short_jd_rejected():
    with pytest.raises(JDError):
        validate_jd("devops")


def test_false_match_overruled(analysed):
    _, analysis = analysed
    status = {s["name"]: s["status"] for s in analysis["skills"]}
    assert status["Terraform"] == "missing"          # model claimed it; resume does not have it
    assert status["AWS"] == "matched"
    assert status["Monitoring tools"] == "partial"   # related evidence only
    assert "Terraform" in analysis["keywords"]["do_not_add"]


def test_score_is_explainable(analysed):
    score = analysed[1]["score"]
    assert 0 <= score["overall"] <= 100
    assert abs(sum(b["points"] for b in score["breakdown"]) - score["overall"]) <= 1


def test_score_extremes():
    exp = {"required_years": None, "candidate_years": None, "relevance": "strong"}
    skill = {"status": "matched", "importance": "required"}
    assert compute_score([skill], [], exp)["overall"] == 100


def test_dishonest_rewrites_hidden(resume, analysed):
    jd, analysis = analysed
    out = improve_resume(resume, jd, analysis, FakeClient())
    assert len(out["bullets"]) == 1 and len(out["rejected"]) == 2
    assert "Only if you really have" in out["suggestions"][1]


def test_ten_questions_and_no_false_claims(resume, analysed):
    jd, analysis = analysed
    questions = generate_interview(resume, jd, analysis, FakeClient())
    assert len(questions) == 10
    assert len({q["question"] for q in questions}) == 10
    docker = next(q for q in questions if q["topic"] == "Docker")
    assert docker["replaced"] and "daily" not in docker["answer"]


def test_garbage_model_output_does_not_crash(resume, jd_text, analysed):
    class Junk:
        def generate_json(self, *a, **k):
            return {"skills": "nope", "qualifications": [1, None], "experience_relevance": 7,
                    "strengths": {}, "recommendations": None, "bullets": [5], "suggestions": 3,
                    "questions": "x"}

    jd, _ = analysed
    analysis = analyze_resume(resume, jd, Junk())
    assert analysis["experience"]["relevance"] == "weak"
    assert improve_resume(resume, jd, analysis, Junk())["bullets"] == []
    assert len(generate_interview(resume, jd, analysis, Junk())) == 10
