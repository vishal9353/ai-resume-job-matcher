import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]


@pytest.fixture
def resume():
    return (ROOT / "sample_data" / "sample_resume.txt").read_text(encoding="utf-8")


@pytest.fixture
def jd_text():
    return (ROOT / "sample_data" / "sample_job_description.txt").read_text(encoding="utf-8")


@pytest.fixture
def analysed(resume, jd_text):
    from fake_llm import FakeClient
    from matcher.analyzer import analyze_resume
    from matcher.jd_processor import process_job_description

    jd = process_job_description(jd_text, FakeClient())
    return jd, analyze_resume(resume, jd, FakeClient())
