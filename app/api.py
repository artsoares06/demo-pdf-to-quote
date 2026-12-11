"""HTTP API: upload a PDF, get the filled quote sheet back.

    uvicorn app.api:app --host 0.0.0.0 --port 8000
    curl -F "file=@samples/specs/01_riverbend_raw_water_rfq.pdf" localhost:8000/extract -o quote.xlsx
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from .excel import write_workbook
from .extractor import make_extractor
from .pipeline import run

MAX_BYTES = 20 * 1024 * 1024

app = FastAPI(title="PDF to quote sheet", version="1.0.0")
extractor = make_extractor(os.getenv("EXTRACTOR_MODE", "auto"))


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "engine": extractor.mode, "model": extractor.model}


def _summary(report) -> dict:
    return {
        "document": report.document.name,
        "engine": report.mode,
        "warnings": report.warnings,
        "fields": [
            {
                "field": r.spec.key,
                "value": r.result.value,
                "unit": r.spec.unit,
                "status": r.status,
                "confidence": r.result.confidence,
                "page": r.result.page,
                "quote": r.result.quote,
                "verified": r.verified,
                "note": r.result.note,
                "checks": r.checks,
            }
            for r in report.rows
        ],
    }


async def _process(file: UploadFile):
    data = await file.read()
    if not data.startswith(b"%PDF"):
        raise HTTPException(415, "Upload a PDF file.")
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "PDF too large (20 MB max).")
    tmp = Path(tempfile.mkdtemp())
    pdf = tmp / "upload.pdf"
    pdf.write_bytes(data)
    name = Path(file.filename or "upload.pdf").name
    try:
        report = run(pdf, extractor, name=name)
    except LookupError as exc:  # mock mode, unknown file
        raise HTTPException(422, str(exc)) from exc
    except ValueError as exc:  # no text layer
        raise HTTPException(422, str(exc)) from exc
    return report, tmp, name


@app.post("/extract")
async def extract(file: UploadFile = File(...)) -> FileResponse:
    """Returns the .xlsx quote sheet."""
    report, tmp, name = await _process(file)
    out = write_workbook(report, tmp / f"{Path(name).stem}_quote.xlsx")
    return FileResponse(
        out,
        filename=out.name,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@app.post("/extract.json")
async def extract_json(file: UploadFile = File(...)) -> dict:
    """Same extraction, as JSON (handy for n8n / other automations)."""
    report, _, _ = await _process(file)
    return _summary(report)
