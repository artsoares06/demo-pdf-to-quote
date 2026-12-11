"""PDF -> per-page text."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

import pdfplumber


@dataclass(frozen=True)
class PdfDocument:
    name: str
    sha256: str
    pages: list[str]  # index 0 = page 1

    def as_prompt(self) -> str:
        """Text with explicit page markers so the model can cite pages."""
        return "\n\n".join(f"[PAGE {i}]\n{text}" for i, text in enumerate(self.pages, start=1))


def load_pdf(path: str | Path, name: str | None = None) -> PdfDocument:
    path = Path(path)
    data = path.read_bytes()
    with pdfplumber.open(path) as pdf:
        pages = [(page.extract_text() or "").strip() for page in pdf.pages]
    if not any(pages):
        raise ValueError(
            f"{path.name}: no text layer found. Scanned PDFs need OCR first (see README, 'Limitations')."
        )
    return PdfDocument(name=name or path.name, sha256=hashlib.sha256(data).hexdigest(), pages=pages)
