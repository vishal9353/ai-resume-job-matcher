"""Resume text extraction from PDF and DOCX. Files are only parsed in memory, never executed or saved."""
import io
import zipfile

import pymupdf
from docx import Document
from docx.oxml.ns import qn

from . import config


class ExtractionError(ValueError):
    """A problem with the uploaded file, with a message that is safe to show the user."""


def validate_file(filename: str, data: bytes) -> str:
    """Check extension, size and real file signature. Returns 'pdf' or 'docx'."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ("pdf", "docx"):
        raise ExtractionError("Only PDF and DOCX files are supported.")
    if not data:
        raise ExtractionError("The file is empty.")
    if len(data) > config.MAX_FILE_MB * 1024 * 1024:
        raise ExtractionError(f"The file is larger than {config.MAX_FILE_MB} MB.")
    if ext == "pdf":
        if b"%PDF-" not in data[:1024]:
            raise ExtractionError("This file is named .pdf but is not a real PDF.")
        return ext
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if "word/document.xml" not in archive.namelist():
                raise ExtractionError("This file is named .docx but is not a Word document.")
            if sum(i.file_size for i in archive.infolist()) > config.MAX_DOCX_UNZIPPED_MB * 1024 * 1024:
                raise ExtractionError("The DOCX expands to an unsafe size.")
    except zipfile.BadZipFile as exc:
        raise ExtractionError("This file is named .docx but is not a Word document.") from exc
    return ext


def _extract_pdf(data: bytes) -> str:
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        if doc.needs_pass:
            raise ExtractionError("The PDF is password protected. Upload an unlocked copy.")
        if doc.page_count > config.MAX_PDF_PAGES:
            raise ExtractionError(f"The PDF has more than {config.MAX_PDF_PAGES} pages.")
        return "\n".join(page.get_text("text") for page in doc)


def _paragraph_text(paragraph) -> str:
    parts = []
    for node in paragraph.iter(qn("w:t"), qn("w:tab"), qn("w:br")):
        owner = node.getparent()
        while owner is not None and owner.tag != qn("w:p"):
            owner = owner.getparent()
        if owner is not paragraph:  # text-box paragraphs are visited on their own
            continue
        parts.append((node.text or "") if node.tag == qn("w:t") else " ")
    return "".join(parts)


def _extract_docx(data: bytes) -> str:
    """Read body, tables, text boxes, headers and footers (resume templates use all of them)."""
    doc = Document(io.BytesIO(data))
    roots = [s.header._element for s in doc.sections if not s.header.is_linked_to_previous]
    roots.append(doc.element.body)
    roots += [s.footer._element for s in doc.sections if not s.footer.is_linked_to_previous]
    fallback = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"
    lines = []
    for root in roots:
        for paragraph in root.iter(qn("w:p")):
            if any(a.tag == fallback for a in paragraph.iterancestors()):
                continue  # duplicate copy of a text box
            lines.append(_paragraph_text(paragraph))
    return "\n".join(lines)


def clean_text(text: str) -> str:
    text = text.replace("\x00", "").replace(" ", " ").replace("ﬁ", "fi").replace("ﬂ", "fl")
    out: list[str] = []
    for line in (" ".join(raw.split()) for raw in text.splitlines()):
        if line or (out and out[-1]):
            out.append(line)
    return "\n".join(out).strip()


def extract_resume_text(filename: str, data: bytes) -> str:
    kind = validate_file(filename, data)
    try:
        text = _extract_pdf(data) if kind == "pdf" else _extract_docx(data)
    except ExtractionError:
        raise
    except Exception as exc:  # parser libraries raise many different types for corrupt files
        raise ExtractionError(f"Could not read the {kind.upper()} file. It may be corrupted.") from exc
    text = clean_text(text)
    if len(text) < config.MIN_RESUME_CHARS:
        raise ExtractionError("Very little text was found. Scanned or image-only resumes are not supported.")
    return text
