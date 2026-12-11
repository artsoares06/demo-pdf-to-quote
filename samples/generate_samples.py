"""Generate the fictional RFQ / technical specification PDFs used by the demo.

Every company, person, project and number in these documents is invented.
Run:  python samples/generate_samples.py
"""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

OUT_DIR = Path(__file__).parent / "specs"

styles = getSampleStyleSheet()
H1 = styles["Heading1"]
H2 = styles["Heading2"]
BODY = ParagraphStyle("body", parent=styles["BodyText"], fontSize=10, leading=14)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8, leading=10, textColor=colors.grey)


def _table(rows: list[list[str]], widths: list[float]) -> Table:
    t = Table(rows, colWidths=widths)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3b57")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#9aa7b4")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f4f7")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return t


def _footer(text: str):
    def draw(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.grey)
        canvas.drawString(20 * mm, 10 * mm, text)
        canvas.drawRightString(190 * mm, 10 * mm, f"Page {doc.page}")
        canvas.restoreState()

    return draw


def _build(name: str, story: list, footer: str) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / name
    doc = SimpleDocTemplate(
        str(path),
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=name,
        author="Fictional sample - demo-pdf-to-quote",
        # Fixed dates keep the PDFs byte-identical between runs (mock fixtures key on SHA-256).
        invariant=1,
    )
    doc.build(story, onFirstPage=_footer(footer), onLaterPages=_footer(footer))
    return path


# --------------------------------------------------------------------------------------
# 1) Clean datasheet: every value in a table, metric units.
# --------------------------------------------------------------------------------------
def riverbend() -> Path:
    s = [
        Paragraph("Riverbend Municipal Water Authority", H1),
        Paragraph("Request for Quotation RBW-RFQ-2026-014", H2),
        Paragraph(
            "Project: Riverbend North Intake - Raw Water Transfer Upgrade. "
            "The Authority invites quotations for the supply of horizontal pumps as specified below. "
            "Quotations are due by 15 January 2027.",
            BODY,
        ),
        Spacer(1, 6 * mm),
        Paragraph("1. Scope of supply", H2),
        Paragraph(
            "Quantity: 2 (two) pump units, one duty and one standby, each complete with motor, "
            "baseplate and coupling guard.",
            BODY,
        ),
        Spacer(1, 4 * mm),
        Paragraph("2. Process data sheet", H2),
        _table(
            [
                ["Item", "Parameter", "Value"],
                ["2.1", "Pumped fluid", "Raw river water, low solids"],
                ["2.2", "Rated flow", "180 m3/h"],
                ["2.3", "Rated differential head", "42 m"],
                ["2.4", "Fluid temperature (min / max)", "5 / 25 °C"],
                ["2.5", "Specific gravity", "1.00"],
                ["2.6", "NPSH available", "9.5 m"],
            ],
            [15 * mm, 70 * mm, 85 * mm],
        ),
        PageBreak(),
        Paragraph("3. Mechanical data sheet", H2),
        _table(
            [
                ["Item", "Parameter", "Value"],
                ["3.1", "Pump type", "Horizontal axially split case, double suction"],
                ["3.2", "Casing material", "Ductile iron EN-GJS-400-15"],
                ["3.3", "Impeller material", "Bronze CC491K"],
                ["3.4", "Shaft sealing", "Single cartridge mechanical seal"],
                ["3.5", "Motor rated power", "37 kW"],
                ["3.6", "Power supply", "400 V / 3 ph / 50 Hz"],
                ["3.7", "Motor enclosure", "IP55, TEFC"],
                ["3.8", "Hazardous area classification", "Non-hazardous (safe area)"],
            ],
            [15 * mm, 70 * mm, 85 * mm],
        ),
        Spacer(1, 6 * mm),
        Paragraph("4. Commercial and quality requirements", H2),
        _table(
            [
                ["Item", "Requirement", "Value"],
                ["4.1", "Performance test", "Non-witnessed, ISO 9906 grade 2B"],
                ["4.2", "Delivery time", "16 weeks after order"],
                ["4.3", "Warranty", "24 months from commissioning"],
            ],
            [15 * mm, 70 * mm, 85 * mm],
        ),
        Spacer(1, 8 * mm),
        Paragraph("This document is a fictional sample created for a software demo.", SMALL),
    ]
    return _build("01_riverbend_raw_water_rfq.pdf", s, "RBW-RFQ-2026-014 - Riverbend Municipal Water Authority")


# --------------------------------------------------------------------------------------
# 2) Narrative letter: values spread through prose, US units, some values missing.
# --------------------------------------------------------------------------------------
def halvorsen() -> Path:
    s = [
        Paragraph("Halvorsen Aggregates Ltd.", H1),
        Paragraph("Enquiry HA-ENQ-0457 - Pit 3 dewatering pump", H2),
        Paragraph("Attention: Sales Engineering", BODY),
        Spacer(1, 4 * mm),
        Paragraph(
            "We are expanding the lower bench at our Stonebridge Quarry (Pit 3) and need a new "
            "dewatering pump to move sump water to the settling ponds. The water carries fine "
            "sand and rock dust, and our lab puts the specific gravity of the mixture at 1.15.",
            BODY,
        ),
        Spacer(1, 3 * mm),
        Paragraph(
            "Based on the pond elevation and the 600 m discharge line, our consultant sized the duty "
            "point at 880 US gpm against a total dynamic head of 230 ft. Water temperature stays "
            "around 60 °F all year since the sump is fed by groundwater.",
            BODY,
        ),
        Spacer(1, 3 * mm),
        Paragraph(
            "Because of the abrasive solids we want a horizontal end suction slurry pump. Our "
            "maintenance team has had good results with high-chrome white iron wet ends, so please "
            "offer high-chrome for both the casing and the impeller.",
            BODY,
        ),
        PageBreak(),
        Paragraph("Drive and electrical", H2),
        Paragraph(
            "Site power is 460 V, 3 phase, 60 Hz. We expect a motor of about 75 hp, TEFC, and the "
            "supplier should confirm the final rating once the pump curve is selected.",
            BODY,
        ),
        Spacer(1, 3 * mm),
        Paragraph(
            "Shaft sealing: our crew prefers a packed gland with clean water flush, because it is "
            "easy to maintain in the pit.",
            BODY,
        ),
        Spacer(1, 3 * mm),
        Paragraph("Quantity and spares", H2),
        Paragraph(
            "We need 1 (one) complete pump unit plus one spare rotating assembly, quoted as a "
            "separate line item.",
            BODY,
        ),
        PageBreak(),
        Paragraph("Commercial", H2),
        Paragraph(
            "The pump must be on site no later than week 22 of 2027. Please state your lead time "
            "and the warranty period; we normally require at least 12 months from start-up.",
            BODY,
        ),
        Spacer(1, 3 * mm),
        Paragraph(
            "Kindly send your quotation by February 5, 2027 to the purchasing office.",
            BODY,
        ),
        Spacer(1, 6 * mm),
        Paragraph("Regards,<br/>M. Okafor<br/>Maintenance Superintendent", BODY),
        Spacer(1, 8 * mm),
        Paragraph("This document is a fictional sample created for a software demo.", SMALL),
    ]
    return _build("02_halvorsen_quarry_dewatering_enquiry.pdf", s, "HA-ENQ-0457 - Halvorsen Aggregates Ltd.")


# --------------------------------------------------------------------------------------
# 3) Spec with a revision log that overrides earlier values.
# --------------------------------------------------------------------------------------
def kestrel() -> Path:
    s = [
        Paragraph("Kestrel Specialty Chemicals", H1),
        Paragraph("Technical Specification KSC-SPEC-P-210 Rev B", H2),
        Paragraph("Caustic soda transfer pumps - Unit 2 tank farm", BODY),
        Spacer(1, 4 * mm),
        Paragraph("1. General", H2),
        Paragraph(
            "This specification covers 3 (three) identical end suction process pumps to ISO 5199 for "
            "transferring caustic soda from the storage tanks to the dosing skid. "
            "Bids shall reach Kestrel Procurement no later than 2027-01-08.",
            BODY,
        ),
        Spacer(1, 3 * mm),
        Paragraph("2. Operating conditions (Rev A values)", H2),
        _table(
            [
                ["Parameter", "Value"],
                ["Fluid", "Sodium hydroxide solution 30%"],
                ["Rated flow", "45 m3/h"],
                ["Differential head", "35 m"],
                ["Pumping temperature", "50 °C"],
                ["Specific gravity at pumping temperature", "1.33"],
                ["NPSH available", "4.2 m"],
            ],
            [85 * mm, 85 * mm],
        ),
        Spacer(1, 3 * mm),
        Paragraph("3. Construction", H2),
        Paragraph(
            "Wetted parts shall be stainless steel 1.4408 (CF8M) for the casing and impeller. "
            "Shaft sealing shall be a double mechanical seal with API Plan 53A barrier system.",
            BODY,
        ),
        PageBreak(),
        Paragraph("4. Electrical", H2),
        Paragraph(
            "Motors: 15 kW, 400 V, 3 phase, 50 Hz, IP66. Area classification at the tank farm is "
            "to be confirmed by the HSE department (see revision log).",
            BODY,
        ),
        Spacer(1, 3 * mm),
        Paragraph("5. Inspection and testing", H2),
        Paragraph(
            "Each pump shall pass a hydrostatic test and a witnessed performance test at the "
            "manufacturer's works. Kestrel shall be notified 10 working days in advance.",
            BODY,
        ),
        Spacer(1, 3 * mm),
        Paragraph("6. Commercial", H2),
        Paragraph(
            "Required delivery: 12 weeks ex works from purchase order. "
            "Warranty: 18 months from delivery.",
            BODY,
        ),
        PageBreak(),
        Paragraph("Revision log", H2),
        _table(
            [
                ["Rev", "Date", "Change"],
                ["A", "2026-10-02", "First issue for enquiry."],
                [
                    "B",
                    "2026-11-20",
                    Paragraph(
                        "Rated flow increased from 45 m3/h to 60 m3/h (new dosing skid). "
                        "Area classification confirmed as Zone 1, gas group IIB, T3; motors shall be "
                        "Ex db IIB T3.",
                        BODY,
                    ),
                ],
            ],
            [15 * mm, 30 * mm, 125 * mm],
        ),
        Spacer(1, 8 * mm),
        Paragraph("This document is a fictional sample created for a software demo.", SMALL),
    ]
    return _build("03_kestrel_caustic_transfer_spec_revB.pdf", s, "KSC-SPEC-P-210 Rev B - Kestrel Specialty Chemicals")


def main() -> None:
    for fn in (riverbend, halvorsen, kestrel):
        print("wrote", fn())


if __name__ == "__main__":
    main()
