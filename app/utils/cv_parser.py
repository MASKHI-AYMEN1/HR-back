"""
CV text extraction and section classification utilities.
Supports PDF (via PyMuPDF) and DOCX (via python-docx).
"""

import os
import re
from typing import Optional

# ─── Section keyword map ──────────────────────────────────────────────────────
SECTION_KEYWORDS: dict[str, list[str]] = {
    "profile": [
        "profil", "profile", "résumé", "resume", "summary", "about me",
        "présentation", "presentation", "objectif", "objective", "à propos",
        "about", "career objective",
    ],
    "skills": [
        "compétences", "competences", "skills", "aptitudes", "technical skills",
        "hard skills", "soft skills", "technologies", "outils", "tools",
        "compétences techniques", "compétences clés", "key skills",
    ],
    "projects": [
        "projets", "projects", "réalisations", "realisations", "portfolio",
        "travaux", "works", "personal projects", "academic projects",
    ],
    "education": [
        "formation", "formations", "education", "études", "etudes",
        "diplômes", "diplomes", "academic background", "academic",
        "scolarité", "scolarite", "studies", "qualifications",
    ],
    "experiences": [
        "expériences", "experiences", "expérience professionnelle",
        "professional experience", "work experience", "emploi", "emplois",
        "carrière", "carriere", "career", "work history", "employment",
        "expérience", "experience",
    ],
    "certifications": [
        "certifications", "certification", "certificats", "certificates",
        "licences", "licenses", "awards", "prix", "distinctions",
        "accréditations", "accreditations",
    ],
    "languages": [
        "langues", "languages", "langue", "language",
        "compétences linguistiques", "linguistic skills",
    ],
}

# Pre-build a flat lookup: cleaned keyword → section name
_KEYWORD_LOOKUP: dict[str, str] = {}
for _section, _kws in SECTION_KEYWORDS.items():
    for _kw in _kws:
        _KEYWORD_LOOKUP[_kw.lower()] = _section


def _detect_section(line: str) -> Optional[str]:
    """Return the section name if *line* is a recognisable section header."""
    cleaned = line.strip().rstrip(":").lower()
    # Exact match
    if cleaned in _KEYWORD_LOOKUP:
        return _KEYWORD_LOOKUP[cleaned]
    # Starts-with match (e.g. "Expériences professionnelles")
    for kw, section in _KEYWORD_LOOKUP.items():
        if cleaned.startswith(kw) and (len(cleaned) == len(kw) or not cleaned[len(kw)].isalpha()):
            return section
    return None


def classify_cv_sections(text: str) -> dict[str, str]:
    """
    Split raw CV text into labelled sections.
    Returns a dict with keys: profile, skills, projects, education,
    experiences, certifications, languages.
    """
    buckets: dict[str, list[str]] = {k: [] for k in SECTION_KEYWORDS}
    current: Optional[str] = None

    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        detected = _detect_section(stripped)
        if detected:
            current = detected
            continue
        if current:
            buckets[current].append(stripped)

    return {k: "\n".join(v).strip() for k, v in buckets.items()}


# ─── Text extractors ──────────────────────────────────────────────────────────

def extract_text_from_pdf(filepath: str) -> str:
    """
    Extract text from a PDF file using PyMuPDF.
    
    Args:
        filepath: Path to the PDF file
        
    Returns:
        Extracted text content
        
    Raises:
        ImportError: If PyMuPDF is not installed
        FileNotFoundError: If the file doesn't exist
        Exception: For other PDF reading errors
    """
    try:
        import fitz  # PyMuPDF
    except ImportError as e:
        raise ImportError(
            "PyMuPDF (fitz) is required for PDF processing. "
            "Install it with: pip install pymupdf"
        ) from e
    
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"PDF file not found: {filepath}")
    
    try:
        doc = fitz.open(filepath)
        text = "\n".join(page.get_text() for page in doc)
        doc.close()
        return text
    except Exception as e:
        raise Exception(f"Error reading PDF file {filepath}: {str(e)}") from e


def extract_text_from_docx(filepath: str) -> str:
    """
    Extract text from a DOCX file.
    
    Args:
        filepath: Path to the DOCX file
        
    Returns:
        Extracted text content
        
    Raises:
        ImportError: If python-docx is not installed
        FileNotFoundError: If the file doesn't exist
        Exception: For other DOCX reading errors
    """
    try:
        from docx import Document
    except ImportError as e:
        raise ImportError(
            "python-docx is required for DOCX processing. "
            "Install it with: pip install python-docx"
        ) from e
    
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"DOCX file not found: {filepath}")
    
    try:
        doc = Document(filepath)
        return "\n".join(para.text for para in doc.paragraphs)
    except Exception as e:
        raise Exception(f"Error reading DOCX file {filepath}: {str(e)}") from e


def extract_text_from_file(filepath: str) -> str:
    """
    Auto-detect format by extension and extract plain text.
    
    Args:
        filepath: Path to the file
        
    Returns:
        Extracted text content
        
    Raises:
        ValueError: If file format is not supported
        Various exceptions from extract_text_from_pdf or extract_text_from_docx
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File not found: {filepath}")
    
    ext = os.path.splitext(filepath)[1].lower()
    if ext == ".pdf":
        return extract_text_from_pdf(filepath)
    elif ext in (".docx", ".doc"):
        return extract_text_from_docx(filepath)
    else:
        raise ValueError(f"Unsupported file format: {ext}. Supported formats: .pdf, .docx, .doc")


def parse_cv(filepath: str) -> dict[str, str]:
    """
    Extract text and classify sections in one call.
    
    Args:
        filepath: Path to the CV file
        
    Returns:
        Dictionary with classified CV sections
        
    Raises:
        Various exceptions from extract_text_from_file
    """
    text = extract_text_from_file(filepath)
    if not text or not text.strip():
        raise ValueError(f"No text content could be extracted from file: {filepath}")
    return classify_cv_sections(text)
