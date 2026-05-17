"""
Text extraction utilities for PDF, DOCX, and TXT files.
"""
import os


def get_file_extension(filename: str) -> str:
    return os.path.splitext(filename)[-1].lstrip(".").lower()


def extract_text(file_path: str, file_type: str) -> str:
    """Dispatch to the right extractor based on file type."""
    extractors = {
        "pdf":  _extract_pdf,
        "docx": _extract_docx,
        "txt":  _extract_txt,
    }
    fn = extractors.get(file_type)
    if not fn:
        raise ValueError(f"Unsupported file type: {file_type}")
    return fn(file_path)


def _extract_pdf(path: str) -> str:
    from pypdf import PdfReader
    reader = PdfReader(path)
    return "\n".join(
        page.extract_text() or "" for page in reader.pages
    )


def _extract_docx(path: str) -> str:
    from docx import Document
    doc = Document(path)
    return "\n".join(p.text for p in doc.paragraphs)


def _extract_txt(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()