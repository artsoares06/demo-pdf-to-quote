# Upwork portfolio item

**Title** (max 70 chars)

AI agent: RFQ / spec PDF to quote spreadsheet, with cited sources

**Description** (~600 chars)

Python agent that reads a customer's RFQ or technical spec (PDF) and fills the quotation sheet in Excel. Each of the 22 fields comes with the source page and an exact quote, a confidence level, and unit conversion (gpm, ft, hp, °F). The code then checks every quote against the PDF itself and flags what to review or what is missing, so nothing is invented. Handles revision logs that override values. CLI + FastAPI (xlsx/JSON, ready for n8n), Docker, tests. Based on a real tool I built that cut quote prep from hours to minutes. Demo uses fictional data.

**Role:** Developer (solo)

**Skills to tag:** Python, Claude / Anthropic API, AI Agent Development, Data Extraction, PDF Conversion, FastAPI, Microsoft Excel, Docker, n8n

**Media:** `docs/sample-output.png` (+ GIF of the CLI/API run when recorded) and the GitHub link.
