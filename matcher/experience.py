"""Estimate total work experience from resume dates, in Python (small LLMs are bad at date maths)."""
import re
from datetime import date

MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
_MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
_POINT = rf"(?:{_MONTH}[\s,'’-]*\d{{4}}|\d{{1,2}}/\d{{4}}|(?:19|20)\d{{2}})"
RANGE = re.compile(rf"({_POINT})\s*(?:-|–|—|to|till|until)\s*({_POINT}|present|current|now|till date|date)",
                   re.IGNORECASE)
WORK_HEADING = re.compile(r"^(work |professional )?(experience|employment( history)?|work history)\s*:?$", re.I)
OTHER_HEADING = re.compile(r"^(education|academics?|academic background|projects?|certifications?|skills|"
                           r"technical skills|achievements|awards|languages|summary|profile)\s*:?$", re.I)
EDUCATION = re.compile(r"\b(university|college|school|b\.?e|b\.?tech|bachelor|master|degree|cgpa|vtu|puc|sslc)\b", re.I)


def _to_month(token: str, today: date) -> int | None:
    token = token.lower()
    if token in ("present", "current", "now", "till date", "date"):
        return today.year * 12 + today.month - 1
    year = re.search(r"(19|20)\d{2}", token)
    if not year:
        return None
    if token[:3] in MONTHS:
        month = MONTHS[token[:3]]
    elif "/" in token:
        month = int(token.split("/")[0])
    else:
        month = 1
    return int(year.group()) * 12 + month - 1 if 1 <= month <= 12 else None


def _work_lines(resume: str) -> list[str]:
    lines = [line.strip() for line in resume.splitlines()]
    section, inside = [], False
    for line in lines:
        if WORK_HEADING.match(line):
            inside = True
        elif OTHER_HEADING.match(line):
            inside = False
        elif inside:
            section.append(line)
    if any(RANGE.search(line) for line in section):
        return section
    # No usable section: take dated lines that are not about education.
    return [line for i, line in enumerate(lines)
            if not EDUCATION.search(" ".join(lines[max(0, i - 1): i + 1]))]


def estimate_years(resume: str, today: date | None = None) -> float | None:
    """Years of work, with overlapping roles counted once. None when it cannot be determined."""
    today = today or date.today()
    spans = []
    for line in _work_lines(resume):
        for start, end in RANGE.findall(line):
            a, b = _to_month(start, today), _to_month(end, today)
            if a is not None and b is not None and a <= b:
                spans.append((a, b + 1))
    if spans:
        spans.sort()
        total, (low, high) = 0, spans[0]
        for a, b in spans[1:]:
            if a > high:
                total, low, high = total + high - low, a, b
            else:
                high = max(high, b)
        return round((total + high - low) / 12, 1)
    stated = re.search(r"(\d{1,2}(?:\.\d)?)\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:\w+\s+){0,3}experience", resume, re.I)
    return float(stated.group(1)) if stated else None
