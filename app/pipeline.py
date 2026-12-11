"""PDF -> extraction -> grounding check -> reviewed rows."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .extractor import Extractor
from .grounding import find_quote_page, quote_on_page
from .pdf_text import PdfDocument, load_pdf
from .schema import FIELDS, FieldResult, FieldSpec

STATUS_OK = "OK"
STATUS_REVIEW = "REVIEW"
STATUS_MISSING = "MISSING"


@dataclass
class Row:
    spec: FieldSpec
    result: FieldResult
    verified: bool
    status: str
    checks: list[str] = field(default_factory=list)


@dataclass
class Report:
    document: PdfDocument
    rows: list[Row]
    warnings: list[str]
    mode: str
    model: str
    created_at: str

    def count(self, status: str) -> int:
        return sum(1 for r in self.rows if r.status == status)


def review(spec: FieldSpec, result: FieldResult, doc: PdfDocument) -> Row:
    checks: list[str] = []
    if result.value is None:
        return Row(spec, result, verified=False, status=STATUS_MISSING, checks=[] if result.note else ["Not found in document"])

    verified = quote_on_page(result.quote, result.page, doc.pages)
    page_corrected = False
    if not verified:
        actual = find_quote_page(result.quote, doc.pages)
        if actual is not None:
            checks.append(f"Quote found on page {actual}, not page {result.page}; page corrected")
            result = result.model_copy(update={"page": actual})
            verified = page_corrected = True
        else:
            checks.append("Quote NOT found in the document - check this value by hand")

    status = STATUS_OK if verified and not page_corrected and result.confidence == "high" else STATUS_REVIEW
    return Row(spec, result, verified, status, checks)


def run(pdf_path: str | Path, extractor: Extractor, name: str | None = None) -> Report:
    doc = load_pdf(pdf_path, name=name)
    extraction = extractor.extract(doc)
    rows = [review(spec, getattr(extraction, spec.key), doc) for spec in FIELDS]
    return Report(
        document=doc,
        rows=rows,
        warnings=list(extraction.warnings),
        mode=extractor.mode,
        model=extractor.model,
        created_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    )
