# PDF to Quote Sheet - AI agent for RFQ / technical spec extraction

Turns a customer's RFQ or technical specification (PDF) into a filled-in quotation input sheet (Excel), with **the source page and an exact quote for every value**, a confidence level, and a clear list of what is missing.

Built for industrial sales-engineering teams, where someone normally spends hours reading a spec and copying numbers into a costing sheet. Here that becomes a minute of review.

![Sample output](docs/sample-output.png)

<!-- TODO: replace with a short screen recording: docs/demo.gif -->

> All documents, companies and numbers in this repo are fictional and were generated for the demo (`samples/generate_samples.py`).

## What it does

- Reads text PDFs page by page and sends them to Claude with a strict JSON schema (structured outputs), so the answer always has the same 22 fields.
- **Cites its sources.** Every value comes with the page number and a verbatim excerpt.
- **Doesn't trust itself.** Each excerpt is checked against the actual page text. If the quote isn't there, the row is flagged `REVIEW` ("check this value by hand"); if it's on another page, the page is corrected and flagged.
- **Converts units** (US gpm to m3/h, ft to m, hp to kW, °F to °C) and says so in the notes.
- **Handles revisions.** When a change log overrides an earlier value (e.g. Rev B raises the flow), the latest value wins and the old one is mentioned.
- **Never invents.** Fields the document doesn't state are left empty and marked `MISSING`, so the salesperson knows what to ask the customer.
- Output: a color-coded `.xlsx` (OK / REVIEW / MISSING) plus a Warnings sheet, via a CLI or an HTTP API (xlsx or JSON, easy to call from n8n, Power Automate or Zapier).

| Sample (fictional) | What it shows | Result |
|---|---|---|
| `01_riverbend_raw_water_rfq.pdf` | Clean data-sheet tables | 22 OK |
| `02_halvorsen_quarry_dewatering_enquiry.pdf` | Free-text letter, US units, missing data | 11 OK, 8 review, 3 missing |
| `03_kestrel_caustic_transfer_spec_revB.pdf` | Revision log overriding the table | 21 OK, 1 review |

## Architecture

```
PDF ──► pdfplumber (text per page, [PAGE n] markers)
          │
          ▼
     Claude API  (structured output: value, unit, page, quote, confidence, note per field)
          │
          ▼
     Grounding check  (is the quote really on that page?)  ──►  OK / REVIEW / MISSING
          │
          ▼
     openpyxl  ──►  quote_input.xlsx   |   FastAPI  ──►  /extract (xlsx), /extract.json
```

Plain Python, no agent framework: `app/schema.py` (field catalog + schema), `app/extractor.py` (Claude and mock), `app/grounding.py`, `app/pipeline.py`, `app/excel.py`, `app/cli.py`, `app/api.py`.

To adapt it to another domain (electrical equipment, HVAC, construction bids...), edit the field list in `app/schema.py` and the system prompt in `app/extractor.py`.

## Run it

### 1. Mock mode (no API key)

Mock mode returns saved answers for the three bundled sample PDFs, so you can try the whole pipeline (PDF parsing, grounding check, Excel output, API) without an account. It does not call Claude and only knows those three files.

```bash
pip install -r requirements-dev.txt
python -m app.cli samples/specs/*.pdf --out output --mode mock
```

### 2. Real mode (Claude API)

```bash
export ANTHROPIC_API_KEY=sk-ant-...
python -m app.cli path/to/your_rfq.pdf --out output
```

Defaults: model `claude-opus-5-5`, adaptive thinking, effort `medium`. Override with `QUOTE_AGENT_MODEL` / `QUOTE_AGENT_EFFORT`. A refusal fallback is enabled, so a declined request is retried on a fallback model inside the same call.

### 3. HTTP API with Docker

```bash
cp .env.example .env        # add your key, or leave it empty for mock mode
docker compose up -d --build
curl localhost:8000/health
curl -F "file=@samples/specs/01_riverbend_raw_water_rfq.pdf" localhost:8000/extract -o quote.xlsx
curl -F "file=@samples/specs/02_halvorsen_quarry_dewatering_enquiry.pdf" localhost:8000/extract.json
```

Interactive docs at `http://localhost:8000/docs`.

### Tests

```bash
pytest
```

13 tests: grounding rules (made-up quote, wrong page, missing value), end-to-end runs on the three samples, the CLI and the HTTP API, and the real Claude code path against a fake HTTP server (checks the request we send and the parsing of the answer, with no network).

## Limitations

- Text PDFs only. Scanned PDFs need OCR first (or send the PDF itself to Claude as a document block; not done here, to keep the grounding check exact).
- The value is only as good as the document: the tool flags what to check, a person still approves the quote.
- The mock answers were written by hand as the expected result for each sample; real-mode output can differ in wording.

## License

MIT
