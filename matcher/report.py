"""Build downloadable reports (Markdown, Word, CSV)."""
import io
import re
from datetime import date

import pandas as pd
from docx import Document

NOTE = ("This score is an estimate from a local AI model plus text checks. It is not an ATS result. "
        "Review every suggestion and never claim experience you do not have.")


def _years(value) -> str:
    return "not determined" if value is None else f"{value:g} years"


def build_sections(analysis: dict, improvements: dict | None, interview: list | None) -> list:
    """[(heading, [lines])] shared by every report format."""
    score, exp = analysis["score"], analysis["experience"]
    sections = [
        ("Overall match", [f"{score['overall']}/100 ({score['label']})"] + [
            f"{b['category']}: {b['match_pct']}% match x {b['weight']}% weight = {b['points']} points"
            for b in score["breakdown"]]),
    ]
    for status, title in (("matched", "Matching skills"), ("partial", "Partially matching skills"),
                          ("missing", "Missing skills")):
        sections.append((title, [
            f"{s['name']} ({s['importance']})" + (f' - evidence: "{s["evidence"]}"' if s["evidence"] else "")
            for s in analysis["skills"] if s["status"] == status] or ["None"]))
    sections += [
        ("Experience alignment", [f"Required: {_years(exp['required_years'])}",
                                  f"Yours: {_years(exp['candidate_years'])}",
                                  f"Relevance: {exp['relevance']}", exp["explanation"] or "-"]),
        ("Qualifications", [f"{q['name']}: {q['status'].replace('_', ' ')}" for q in analysis["qualifications"]]
         or ["None requested"]),
        ("Strengths", analysis["strengths"] or ["None identified"]),
        ("Recommendations", analysis["recommendations"] or ["None"]),
        ("Keywords you can use", analysis["keywords"]["use"] or ["None"]),
        ("Gaps - do not add unless true", analysis["keywords"]["do_not_add"] or ["None"]),
    ]
    if improvements:
        sections.append(("Resume suggestions", improvements["suggestions"] or ["None"]))
        sections.append(("Bullet point rewrites", [
            f"Before: {b['original']} / After: {b['improved']}" for b in improvements["bullets"]] or ["None"]))
    if interview:
        sections.append(("Interview preparation", [
            f"Q{i}. {q['question']} Suggested answer: {q['answer']}" for i, q in enumerate(interview, 1)]))
    return sections


def _escape_md(text: str) -> str:
    """Stop resume or model text from becoming links, images or HTML in a Markdown viewer."""
    return re.sub(r"([\\`*_\[\]<>#|!])", r"\\\1", " ".join(str(text).split()))


def to_markdown(jd, analysis, improvements=None, interview=None) -> str:
    out = [f"# Resume match report: {_escape_md(jd['job_title'])}", f"Date: {date.today():%d %b %Y}", "", NOTE]
    for heading, lines in build_sections(analysis, improvements, interview):
        out += ["", f"## {heading}"] + [f"- {_escape_md(line)}" for line in lines]
    return "\n".join(out) + "\n"


def _xml_safe(text: str) -> str:
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff￾￿]", "", str(text))


def to_docx(jd, analysis, improvements=None, interview=None) -> bytes:
    doc = Document()
    doc.add_heading(_xml_safe(f"Resume match report: {jd['job_title']}"), 0)
    doc.add_paragraph(f"Date: {date.today():%d %b %Y}")
    doc.add_paragraph(NOTE)
    for heading, lines in build_sections(analysis, improvements, interview):
        doc.add_heading(heading, 1)
        for line in lines:
            doc.add_paragraph(_xml_safe(line), style="List Bullet")
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def skills_frame(analysis: dict) -> pd.DataFrame:
    columns = ["name", "importance", "status", "evidence", "note"]
    return pd.DataFrame(analysis["skills"], columns=columns).rename(columns=str.title)


def to_csv(analysis: dict) -> bytes:
    frame = skills_frame(analysis)
    # Neutralise spreadsheet formula injection.
    for column in frame.columns:
        frame[column] = frame[column].map(lambda v: f"'{v}" if str(v).startswith(("=", "+", "-", "@")) else v)
    return frame.to_csv(index=False).encode("utf-8-sig")
