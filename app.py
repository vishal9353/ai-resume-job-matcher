"""Streamlit frontend. Run with:  streamlit run app.py"""
import hashlib
import logging

import streamlit as st

from matcher import config, ui
from matcher.analyzer import analyze_resume, generate_interview, improve_resume
from matcher.extraction import ExtractionError, extract_resume_text
from matcher.jd_processor import JDError, process_job_description, validate_jd
from matcher.ollama_client import OllamaClient, OllamaError
from matcher.report import skills_frame, to_csv, to_docx, to_markdown

PAGES = ["Upload & Analyze", "Dashboard", "Resume Improvements", "Interview Prep", "Export Report"]

st.set_page_config(page_title="Resume Matcher", page_icon="🎯", layout="wide")
ui.setup()
state = st.session_state
for key, default in {"resume_input": "", "jd_input": "", "years_input": None, "file_hash": "",
                     "upload_round": 0, "result": None, "improvements": None, "interview": None}.items():
    state.setdefault(key, default)
# Keep widget values when the user switches pages.
for key in ("resume_input", "jd_input", "years_input"):
    state[key] = state[key]


def signature() -> str:
    raw = f"{state.resume_input.strip()}\0{state.jd_input.strip()}\0{state.years_input}"
    return hashlib.sha256(raw.encode()).hexdigest()


def run_safely(action, message: str) -> bool:
    try:
        with st.spinner(message):
            action()
        return True
    except (OllamaError, JDError, ValueError) as exc:
        st.error(str(exc))
    except Exception:
        logging.exception("Unexpected error")
        st.error("Something unexpected went wrong. Check the terminal for details.")
    return False


def page_upload() -> None:
    ui.hero("Match your resume to the job", "Everything runs on your computer with a local Ollama model.")
    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("1. Resume")
        upload = st.file_uploader(f"PDF or DOCX, up to {config.MAX_FILE_MB} MB", type=["pdf", "docx"],
                                  key=f"upload_{state.upload_round}")
        if upload is None:
            state.file_hash = ""
        else:
            data = upload.getvalue()
            digest = hashlib.sha256(data).hexdigest()
            if digest != state.file_hash:
                try:
                    state.resume_input = extract_resume_text(upload.name, data)
                    state.file_hash = digest
                except ExtractionError as exc:
                    state.resume_input, state.file_hash = "", ""
                    st.error(str(exc))
        st.text_area("Extracted text (review and fix before analysing)", key="resume_input", height=320)
        if len(state.resume_input) > config.MAX_RESUME_CHARS:
            st.warning(f"Only the first {config.MAX_RESUME_CHARS:,} characters will be analysed.")
    with right:
        st.subheader("2. Job description")
        st.text_area("Paste the full job description", key="jd_input", height=320)
        st.number_input("Your total years of work experience (optional, overrides the estimate)",
                        min_value=0.0, max_value=50.0, step=0.5, key="years_input")

    if st.button("Analyze match", type="primary", width="stretch"):
        def analyze():
            validate_jd(state.jd_input)
            if len(state.resume_input.strip()) < config.MIN_RESUME_CHARS:
                raise ValueError("Upload a resume (or paste its text) first.")
            client = OllamaClient()
            jd = process_job_description(state.jd_input, client)
            analysis = analyze_resume(state.resume_input, jd, client, state.years_input)
            state.result = {"jd": jd, "analysis": analysis, "signature": signature(),
                            "resume": state.resume_input}
            state.improvements = state.interview = None

        if run_safely(analyze, "Analysing with the local model. This can take a few minutes..."):
            st.success("Analysis complete. Open the Dashboard from the sidebar.")


def page_dashboard(jd: dict, analysis: dict) -> None:
    score, exp, skills = analysis["score"], analysis["experience"], analysis["skills"]
    ui.hero(jd["job_title"], f"{score['label']} · scores are estimates, not an ATS result")
    count = lambda status: sum(s["status"] == status for s in skills)
    years = lambda value: "n/a" if value is None else f"{value:g} yrs"
    ui.cards([("Overall match", f"{score['overall']}%", score["label"]),
              ("Matching skills", str(count("matched")), f"of {len(skills)} requested"),
              ("Missing skills", str(count("missing")), f"{count('partial')} partial"),
              ("Experience", years(exp["candidate_years"]), f"required: {years(exp['required_years'])}")])

    with st.expander("What the job asks for"):
        ui.plain("\n".join([
            f"Required skills: {', '.join(jd['required_skills']) or 'none listed'}",
            f"Preferred skills: {', '.join(jd['preferred_skills']) or 'none listed'}",
            f"Qualifications: {'; '.join(jd['qualifications']) or 'none listed'}",
            f"Experience: {jd['experience_summary'] or 'not stated'}",
            *[f"Duty: {duty}" for duty in jd["responsibilities"]]]))

    left, right = st.columns(2)
    with left:
        st.subheader("Match score")
        st.altair_chart(ui.score_donut(score["overall"]), width="stretch")
    with right:
        st.subheader("Skill coverage")
        st.altair_chart(ui.status_chart(skills), width="stretch")

    st.subheader("Skills")
    for column, status in zip(st.columns(3), ui.LABELS):
        with column:
            st.markdown(f"**{ui.LABELS[status]}**")
            ui.chips([s["name"] for s in skills if s["status"] == status], status)
    with st.expander("Evidence for every skill"):
        st.dataframe(skills_frame(analysis), hide_index=True, width="stretch")

    st.subheader("How the score is calculated")
    st.altair_chart(ui.breakdown_chart(score["breakdown"]), width="stretch")
    st.dataframe(score["breakdown"], hide_index=True, width="stretch", column_config={
        "category": "Category", "match_pct": "Match %", "weight": "Weight %", "points": "Points"})
    st.caption("Matching = full credit, partial = half, missing = zero.")

    st.subheader("Experience alignment")
    ui.plain(f"Relevance of your work to this role: {exp['relevance'].title()}\n{exp['explanation']}")
    if analysis["qualifications"]:
        st.subheader("Qualifications")
        icons = {"met": "✅", "partial": "🟡", "not_met": "❌"}
        for q in analysis["qualifications"]:
            ui.plain(f"{icons[q['status']]} {q['name']}")

    left, right = st.columns(2)
    for column, title, items in ((left, "Strengths", analysis["strengths"]),
                                 (right, "Recommendations", analysis["recommendations"])):
        with column:
            st.subheader(title)
            for item in items or ["None identified"]:
                ui.plain(f"• {item}")


def page_improvements(jd: dict, analysis: dict, resume: str) -> None:
    ui.hero("Resume improvements", "Better wording for what you have really done. Nothing invented.")
    left, right = st.columns(2)
    with left:
        st.markdown("**Keywords to highlight** (already supported by your resume)")
        ui.chips(analysis["keywords"]["use"], "matched")
    with right:
        st.markdown("**Gaps: do not add unless true**")
        ui.chips(analysis["keywords"]["do_not_add"], "missing")

    if st.button("Generate suggestions", type="primary"):
        run_safely(lambda: state.update(improvements=improve_resume(resume, jd, analysis, OllamaClient())),
                   "Writing suggestions...")
    data = state.improvements
    if not data:
        return
    st.subheader("Suggestions")
    for item in data["suggestions"] or ["No suggestions returned."]:
        ui.plain(f"• {item}")
    st.subheader("Bullet point rewrites")
    for bullet in data["bullets"]:
        with st.container(border=True):
            before, after = st.columns(2)
            with before:
                st.caption("Before")
                ui.plain(bullet["original"])
            with after:
                st.caption("After")
                ui.plain(bullet["improved"])
            ui.plain(f"Why: {bullet['reason']}")
    if not data["bullets"]:
        st.info("No rewrite passed the accuracy checks. Click Generate suggestions again.")
    if data["rejected"]:
        st.caption(f"{len(data['rejected'])} rewrite(s) hidden: " + "; ".join(sorted(set(data["rejected"]))))
    st.warning("Check every rewrite yourself. Automated checks cannot catch every exaggeration.")


def page_interview(jd: dict, analysis: dict, resume: str) -> None:
    ui.hero("Interview preparation", "10 questions for this job, answered from your own experience.")
    if st.button("Generate 10 questions", type="primary"):
        run_safely(lambda: state.update(interview=generate_interview(resume, jd, analysis, OllamaClient())),
                   "Preparing questions...")
    for number, item in enumerate(state.interview or [], 1):
        topic = f" · {item['topic']}" if item["topic"] else ""
        with st.expander(f"Question {number}{topic}", expanded=number == 1):
            ui.plain(item["question"])
            st.caption("Suggested answer" + (" (template: fill in your own facts)" if item["replaced"] else ""))
            ui.plain(item["answer"])


def page_export(jd: dict, analysis: dict) -> None:
    ui.hero("Export report", "Download your analysis. Generate suggestions and questions first to include them.")
    ui.cards([("Analysis", "Ready", "score and skills"),
              ("Suggestions", "Ready" if state.improvements else "Not yet", "Resume Improvements page"),
              ("Interview", "Ready" if state.interview else "Not yet", "Interview Prep page")])
    args = (jd, analysis, state.improvements, state.interview)
    one, two, three = st.columns(3)
    one.download_button("Word report (.docx)", to_docx(*args), "match_report.docx", width="stretch", type="primary")
    two.download_button("Markdown (.md)", to_markdown(*args), "match_report.md", width="stretch")
    three.download_button("Skills table (.csv)", to_csv(analysis), "skills.csv", width="stretch")


with st.sidebar:
    st.title("🎯 Resume Matcher")
    page = st.radio("Navigation", PAGES, label_visibility="collapsed")
    st.divider()
    online, message = OllamaClient().status()
    (st.success if online else st.error)(message)
    st.caption("Your resume is processed locally and is not saved to disk.")
    if st.button("Clear all data", width="stretch"):
        next_round = state.upload_round + 1  # a new key empties the file uploader
        st.session_state.clear()
        st.session_state.upload_round = next_round
        st.rerun()

if page == PAGES[0]:
    page_upload()
elif not state.result:
    ui.hero(page, "No analysis yet.")
    st.info("Go to Upload & Analyze and run an analysis first.")
else:
    result = state.result
    if result["signature"] != signature():
        st.warning("The inputs changed since this analysis. Run Analyze match again to update it.")
    if page == PAGES[1]:
        page_dashboard(result["jd"], result["analysis"])
    elif page == PAGES[2]:
        page_improvements(result["jd"], result["analysis"], result["resume"])
    elif page == PAGES[3]:
        page_interview(result["jd"], result["analysis"], result["resume"])
    else:
        page_export(result["jd"], result["analysis"])
