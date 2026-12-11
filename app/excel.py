"""Write the reviewed rows to a quote-input workbook."""

from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .pipeline import STATUS_MISSING, STATUS_OK, STATUS_REVIEW, Report

HEADERS = ["Field", "Value", "Unit", "Status", "Confidence", "Source page", "Source quote", "Source verified", "Notes / checks"]
WIDTHS = [22, 26, 8, 11, 12, 11, 60, 10, 60]

FILL = {
    STATUS_OK: PatternFill("solid", fgColor="D9F2E3"),
    STATUS_REVIEW: PatternFill("solid", fgColor="FFF2CC"),
    STATUS_MISSING: PatternFill("solid", fgColor="F8D7DA"),
}
HEAD_FILL = PatternFill("solid", fgColor="1F3B57")
THIN = Side(style="thin", color="C0C8D0")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")


def write_workbook(report: Report, out_path: str | Path) -> Path:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "Quote input"

    ws["A1"] = "Quote input sheet - auto-filled from customer document"
    ws["A1"].font = Font(bold=True, size=14)
    meta = [
        ("Source document", report.document.name),
        ("Pages", len(report.document.pages)),
        ("Extracted", report.created_at),
        ("Engine", f"{report.mode} / {report.model}"),
        ("Result", f"{report.count(STATUS_OK)} OK, {report.count(STATUS_REVIEW)} to review, {report.count(STATUS_MISSING)} missing"),
    ]
    for i, (k, v) in enumerate(meta, start=2):
        ws.cell(row=i, column=1, value=k).font = Font(bold=True)
        ws.cell(row=i, column=2, value=v).alignment = Alignment(horizontal="left")

    header_row = len(meta) + 3
    for col, (title, width) in enumerate(zip(HEADERS, WIDTHS), start=1):
        c = ws.cell(row=header_row, column=col, value=title)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = HEAD_FILL
        c.border = BORDER
        c.alignment = WRAP
        ws.column_dimensions[get_column_letter(col)].width = width

    for r, row in enumerate(report.rows, start=header_row + 1):
        res = row.result
        notes = "; ".join(x for x in [res.note, *row.checks] if x)
        values = [
            row.spec.label,
            res.value if res.value is not None else "",
            row.spec.unit if row.spec.unit not in ("", "date") else "",
            row.status,
            res.confidence,
            res.page if res.page is not None else "",
            res.quote or "",
            "yes" if row.verified else "no",
            notes,
        ]
        for col, v in enumerate(values, start=1):
            c = ws.cell(row=r, column=col, value=v)
            c.border = BORDER
            c.alignment = WRAP
        ws.cell(row=r, column=4).fill = FILL[row.status]
        ws.cell(row=r, column=4).font = Font(bold=True)

    ws.freeze_panes = ws.cell(row=header_row + 1, column=2)
    ws.auto_filter.ref = f"A{header_row}:{get_column_letter(len(HEADERS))}{header_row + len(report.rows)}"

    wn = wb.create_sheet("Warnings")
    wn["A1"] = "Document-level warnings"
    wn["A1"].font = Font(bold=True, size=12)
    wn.column_dimensions["A"].width = 120
    for i, w in enumerate(report.warnings or ["None"], start=2):
        wn.cell(row=i, column=1, value=w).alignment = WRAP

    wb.save(out_path)
    return out_path
