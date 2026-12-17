"""Extract text and O*NET / technical skills from uploaded PDF and DOCX resumes."""

from __future__ import annotations

import io
import re
import xml.etree.ElementTree as ET
import zipfile
import zlib

import pandas as pd

from skill_matcher import ALIASES, normalize_skill

COMMON_TECH_TERMS = [
    "Python", "Java", "C++", "C#", "JavaScript", "TypeScript", "HTML", "CSS",
    "React", "Angular", "Vue", "Node.js", "Django", "Flask", "FastAPI",
    "Spring Boot", "SQL", "PostgreSQL", "MySQL", "MongoDB", "Redis",
    "Docker", "Kubernetes", "Git", "Linux", "AWS", "Azure", "GCP",
    "TensorFlow", "PyTorch", "Scikit-learn", "Pandas", "NumPy",
    "Machine Learning", "Deep Learning", "Natural Language Processing",
    "Data Analysis", "Data Visualization", "Power BI", "Tableau",
    "REST API", "GraphQL", "CI/CD", "Terraform", "Ansible",
    "Communication", "Teamwork", "Leadership", "Problem Solving",
    "Critical Thinking", "Project Management", "Time Management",
]


def _extract_docx_text(raw_bytes: bytes) -> str:
    """Extract text from a .docx file using python-docx if available, else built-in zipfile."""
    try:
        import docx  # type: ignore

        doc = docx.Document(io.BytesIO(raw_bytes))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                parts.extend(cell.text.strip() for cell in row.cells if cell.text.strip())
        return "\n".join(parts)
    except ImportError:
        pass

    with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
        xml_bytes = zf.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    paragraphs: list[str] = []
    for elem in root.iter():
        if elem.tag.endswith("}p"):
            texts = [t.text for t in elem.iter() if t.tag.endswith("}t") and t.text]
            if texts:
                paragraphs.append("".join(texts))
    return "\n".join(paragraphs)


def _decode_pdf_literal(raw: str) -> str:
    """Unescape basic PDF literal string escapes."""
    raw = raw.replace(r"\(", "(").replace(r"\)", ")").replace(r"\\", "\\")
    raw = raw.replace(r"\n", "\n").replace(r"\r", " ").replace(r"\t", " ")
    return raw


def _extract_pdf_fallback(raw_bytes: bytes) -> str:
    """Pure-Python fallback for uncompressed or FlateDecode text-stream PDFs."""
    chunks: list[str] = []
    stream_pattern = re.compile(rb"stream\r?\n(.*?)\r?\nendstream", re.DOTALL)
    for match in stream_pattern.finditer(raw_bytes):
        stream_data = match.group(1)
        for candidate in (stream_data,):
            decompressed = None
            try:
                decompressed = zlib.decompress(candidate)
            except zlib.error:
                decompressed = candidate
            text_stream = decompressed.decode("latin-1", errors="ignore")
            for lit in re.findall(r"\(([^()]*)\)\s*Tj", text_stream):
                chunks.append(_decode_pdf_literal(lit))
            for arr in re.findall(r"\[(.*?)\]\s*TJ", text_stream, re.DOTALL):
                parts = re.findall(r"\(([^()]*)\)", arr)
                if parts:
                    chunks.append(_decode_pdf_literal("".join(parts)))
    return " ".join(chunks)


def _extract_pdf_text(raw_bytes: bytes) -> tuple[str, str | None]:
    """Extract text from a PDF using pypdf/pdfplumber/pymupdf if available, else fallback."""
    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(io.BytesIO(raw_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages), None
    except ImportError:
        pass

    try:
        import pdfplumber  # type: ignore

        with pdfplumber.open(io.BytesIO(raw_bytes)) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages), None
    except ImportError:
        pass

    try:
        import fitz  # type: ignore

        with fitz.open(stream=raw_bytes, filetype="pdf") as doc:
            return "\n".join(page.get_text() for page in doc), None
    except ImportError:
        pass

    fallback_text = _extract_pdf_fallback(raw_bytes)
    if fallback_text.strip():
        return fallback_text, None
    return "", (
        "Could not extract text from this PDF without `pypdf`. "
        "Run `python -m pip install pypdf` in VS Code or upload a `.docx` resume."
    )


def extract_resume_text(filename: str, raw_bytes: bytes) -> tuple[str, str | None]:
    """Return (extracted_text, warning_or_error_message) for PDF or DOCX bytes."""
    lower = filename.lower()
    if lower.endswith(".docx"):
        try:
            text = _extract_docx_text(raw_bytes)
            if not text.strip():
                return "", "The uploaded DOCX file appears to have no readable text."
            return text, None
        except Exception as exc:
            return "", f"Could not read DOCX file: {exc}"

    if lower.endswith(".pdf"):
        text, note = _extract_pdf_text(raw_bytes)
        if not text.strip():
            return "", note or "The uploaded PDF appears to be scanned/image-only or empty."
        return text, note

    return "", "Unsupported file type. Please upload a `.pdf` or `.docx` file."


def _build_skill_vocabulary(data: dict[str, pd.DataFrame]) -> dict[str, str]:
    """Map lowercase search phrase -> canonical skill label from O*NET data + aliases."""
    vocab: dict[str, str] = {}
    for key in ("essential_skills", "knowledge", "transferable_skills"):
        for item in data[key]["element_name"].dropna().astype(str).unique():
            vocab.setdefault(item.lower(), item)

    for item in data["software_skills"]["software_example"].dropna().astype(str).unique():
        # Strip trailing generic 'software' for better matching while keeping original label
        cleaned = re.sub(r"\s+software$", "", item, flags=re.IGNORECASE).strip()
        if len(cleaned) >= 2:
            vocab.setdefault(cleaned.lower(), item)
        vocab.setdefault(item.lower(), item)

    for term in COMMON_TECH_TERMS:
        vocab.setdefault(term.lower(), term)

    for alias_key, target in ALIASES.items():
        if len(alias_key) >= 2:
            vocab.setdefault(alias_key.lower(), target)

    return vocab


def extract_skills_from_text(resume_text: str, data: dict[str, pd.DataFrame]) -> list[str]:
    """Find O*NET and technical skills mentioned in extracted resume text."""
    if not resume_text.strip():
        return []

    lowered = re.sub(r"\s+", " ", resume_text.lower())
    vocab = _build_skill_vocabulary(data)

    found: list[str] = []
    seen_normalized: set[str] = set()

    # Match longer phrases first to preserve multi-word skill names.
    for phrase in sorted(vocab.keys(), key=len, reverse=True):
        if len(phrase) <= 1:
            continue
        escaped = re.escape(phrase)
        pattern = rf"(?<![a-z0-9+#]){escaped}(?![a-z0-9+#])"
        if re.search(pattern, lowered):
            canonical = vocab[phrase]
            norm = normalize_skill(canonical)
            if norm and norm not in seen_normalized:
                seen_normalized.add(norm)
                found.append(canonical)

    return found
