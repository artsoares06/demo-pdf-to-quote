"""Command line: python -m app.cli samples/specs/*.pdf --out output/"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .excel import write_workbook
from .extractor import make_extractor
from .pipeline import STATUS_MISSING, STATUS_OK, STATUS_REVIEW, run


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Fill a pump quote sheet from RFQ / spec PDFs.")
    p.add_argument("pdfs", nargs="+", type=Path, help="PDF files to process")
    p.add_argument("--out", type=Path, default=Path("output"), help="output folder for .xlsx files")
    p.add_argument("--mode", default="auto", choices=["auto", "claude", "mock"], help="auto = claude if ANTHROPIC_API_KEY is set")
    args = p.parse_args(argv)

    extractor = make_extractor(args.mode)
    print(f"Engine: {extractor.mode} ({extractor.model})")
    failures = 0
    for pdf in args.pdfs:
        try:
            report = run(pdf, extractor)
        except Exception as exc:  # keep going with the other files
            failures += 1
            print(f"  FAIL {pdf.name}: {exc}", file=sys.stderr)
            continue
        out = write_workbook(report, args.out / f"{pdf.stem}_quote.xlsx")
        print(
            f"  {pdf.name}: {report.count(STATUS_OK)} OK, {report.count(STATUS_REVIEW)} review, "
            f"{report.count(STATUS_MISSING)} missing -> {out}"
        )
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
