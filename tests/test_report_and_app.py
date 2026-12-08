import io
from pathlib import Path

from docx import Document
from streamlit.testing.v1 import AppTest

from matcher.report import to_csv, to_docx, to_markdown

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_reports(analysed):
    jd, analysis = analysed
    assert "Overall match" in to_markdown(jd, analysis)
    assert Document(io.BytesIO(to_docx(jd, analysis))).paragraphs
    analysis["skills"][0]["evidence"] = "=HYPERLINK(1)"
    assert "'=HYPERLINK" in to_csv(analysis).decode("utf-8-sig")


def test_app_pages_render(analysed, resume, jd_text):
    jd, analysis = analysed
    app = AppTest.from_file(APP, default_timeout=30).run()
    assert not app.exception
    app.session_state["result"] = {"jd": jd, "analysis": analysis, "signature": "", "resume": resume}
    for page in app.sidebar.radio[0].options[1:]:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception, page


def test_app_validates_input():
    app = AppTest.from_file(APP, default_timeout=30).run()
    next(b for b in app.button if b.label == "Analyze match").click().run()
    assert any("job description" in e.value for e in app.error)


def test_clear_all_data():
    app = AppTest.from_file(APP, default_timeout=30).run()
    app.text_area(key="jd_input").set_value("something").run()
    next(b for b in app.sidebar.button if b.label == "Clear all data").click().run()
    assert not app.exception and app.text_area(key="jd_input").value == ""
