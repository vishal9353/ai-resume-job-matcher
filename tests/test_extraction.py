import io
import zipfile

import pymupdf
import pytest
from docx import Document

from matcher import config
from matcher.extraction import ExtractionError, extract_resume_text


def make_docx(text):
    doc = Document()
    for line in text.splitlines():
        doc.add_paragraph(line)
    doc.add_table(rows=1, cols=1).cell(0, 0).text = "Table skill: Ansible"
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def make_pdf(text, pages=1, **save):
    doc = pymupdf.open()
    for _ in range(pages):
        doc.new_page().insert_text((50, 50), text, fontsize=9)
    return doc.tobytes(**save)


def test_docx_including_tables(resume):
    text = extract_resume_text("cv.docx", make_docx(resume))
    assert "Jira" in text and "Table skill: Ansible" in text


def test_pdf(resume):
    assert "Jira" in extract_resume_text("CV.PDF", make_pdf(resume))


@pytest.mark.parametrize("name,data", [
    ("cv.exe", b"MZ"), ("cv.txt", b"hello"), ("cv", b"x"), ("cv.pdf", b""),
    ("cv.pdf", b"MZ not a pdf"), ("cv.docx", b"not a zip"), ("cv.pdf", b"%PDF-1.7 broken"),
])
def test_bad_files_rejected(name, data):
    with pytest.raises(ExtractionError):
        extract_resume_text(name, data)


def test_zip_that_is_not_word():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("a.txt", "x")
    with pytest.raises(ExtractionError, match="not a Word"):
        extract_resume_text("cv.docx", buffer.getvalue())


def test_size_limit():
    with pytest.raises(ExtractionError, match="larger"):
        extract_resume_text("cv.pdf", b"%PDF-" + b"0" * (config.MAX_FILE_MB * 1024 * 1024))


def test_page_limit_password_and_image_only(resume):
    with pytest.raises(ExtractionError, match="pages"):
        extract_resume_text("cv.pdf", make_pdf(resume, pages=config.MAX_PDF_PAGES + 1))
    locked = make_pdf(resume, encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="x", owner_pw="y")
    with pytest.raises(ExtractionError, match="password"):
        extract_resume_text("cv.pdf", locked)
    with pytest.raises(ExtractionError, match="Scanned"):
        extract_resume_text("cv.pdf", make_pdf(""))
