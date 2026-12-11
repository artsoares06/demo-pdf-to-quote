import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app import api
from app.cli import main as cli_main
from app.extractor import ClaudeExtractor, MockExtractor
from app.grounding import normalize, quote_on_page
from app.pdf_text import load_pdf
from app.pipeline import STATUS_MISSING, STATUS_OK, STATUS_REVIEW, review, run
from app.schema import FIELDS, FieldResult

ROOT = Path(__file__).resolve().parent.parent
SPECS = ROOT / "samples" / "specs"
RIVERBEND = SPECS / "01_riverbend_raw_water_rfq.pdf"
HALVORSEN = SPECS / "02_halvorsen_quarry_dewatering_enquiry.pdf"
KESTREL = SPECS / "03_kestrel_caustic_transfer_spec_revB.pdf"


# ---------- grounding ----------------------------------------------------------------

def test_normalize_handles_whitespace_case_and_typography():
    assert normalize("Rated\n  FLOW – 180") == "rated flow - 180"


def test_quote_must_be_on_the_cited_page():
    pages = ["Rated flow 180 m3/h", "Motor rated power 37 kW"]
    assert quote_on_page("rated flow 180", 1, pages)
    assert not quote_on_page("rated flow 180", 2, pages)
    assert not quote_on_page("rated flow 999", 1, pages)
    assert not quote_on_page(None, 1, pages)
    assert not quote_on_page("rated flow 180", 7, pages)


# ---------- review rules ---------------------------------------------------------------

def _doc():
    return load_pdf(RIVERBEND)


def test_hallucinated_quote_is_flagged_for_review():
    spec = FIELDS[6]  # flow_rate
    res = FieldResult(value="250", page=1, quote="Rated flow 250 m3/h", confidence="high", note=None)
    row = review(spec, res, _doc())
    assert row.status == STATUS_REVIEW
    assert not row.verified
    assert any("NOT found" in c for c in row.checks)


def test_wrong_page_is_corrected_and_flagged():
    spec = FIELDS[15]  # motor_power, really on page 2
    res = FieldResult(value="37", page=1, quote="Motor rated power 37 kW", confidence="high", note=None)
    row = review(spec, res, _doc())
    assert row.verified and row.result.page == 2
    assert row.status == STATUS_REVIEW


def test_missing_value():
    res = FieldResult(value=None, page=None, quote=None, confidence="low", note="Not stated")
    assert review(FIELDS[0], res, _doc()).status == STATUS_MISSING


# ---------- end to end, mock mode ------------------------------------------------------

@pytest.mark.parametrize(
    "pdf, ok, rev, missing",
    [(RIVERBEND, 22, 0, 0), (HALVORSEN, 11, 8, 3), (KESTREL, 21, 1, 0)],
)
def test_samples_end_to_end(pdf, ok, rev, missing):
    report = run(pdf, MockExtractor())
    assert (report.count(STATUS_OK), report.count(STATUS_REVIEW), report.count(STATUS_MISSING)) == (ok, rev, missing)
    # every value that was found must be backed by a quote that really is in the PDF
    assert all(r.verified for r in report.rows if r.result.value is not None)


def test_revision_overrides_earlier_value():
    report = run(KESTREL, MockExtractor())
    flow = next(r for r in report.rows if r.spec.key == "flow_rate")
    assert flow.result.value == "60" and flow.result.page == 3


def test_cli_writes_workbook(tmp_path):
    assert cli_main([str(HALVORSEN), "--out", str(tmp_path), "--mode", "mock"]) == 0
    wb = load_workbook(tmp_path / "02_halvorsen_quarry_dewatering_enquiry_quote.xlsx")
    ws = wb["Quote input"]
    rows = {ws.cell(r, 1).value: [c.value for c in ws[r]] for r in range(9, 9 + len(FIELDS))}
    assert rows["Rated flow"][1] == "199.9"
    assert rows["Rated flow"][3] == STATUS_REVIEW
    assert rows["NPSH available"][3] == STATUS_MISSING
    assert "Warnings" in wb.sheetnames


def test_mock_rejects_unknown_pdf(tmp_path):
    other = tmp_path / "other.pdf"
    other.write_bytes(RIVERBEND.read_bytes() + b"\n%changed")
    with pytest.raises(LookupError):
        run(other, MockExtractor())


# ---------- HTTP API -------------------------------------------------------------------

def test_api_returns_xlsx_and_json(monkeypatch):
    monkeypatch.setattr(api, "extractor", MockExtractor())
    client = TestClient(api.app)
    assert client.get("/health").json()["engine"] == "mock"

    with KESTREL.open("rb") as f:
        r = client.post("/extract", files={"file": (KESTREL.name, f, "application/pdf")})
    assert r.status_code == 200 and r.content[:2] == b"PK"  # xlsx is a zip

    with KESTREL.open("rb") as f:
        r = client.post("/extract.json", files={"file": (KESTREL.name, f, "application/pdf")})
    body = r.json()
    assert body["document"] == KESTREL.name
    assert {x["field"] for x in body["fields"]} == {f.key for f in FIELDS}

    r = client.post("/extract", files={"file": ("x.pdf", b"not a pdf", "application/pdf")})
    assert r.status_code == 415


# ---------- real Claude code path, against a fake HTTP server --------------------------

def test_claude_extractor_request_and_parsing():
    """Runs ClaudeExtractor without network: checks the request we send and that the
    structured JSON answer is parsed. (It does not test the model's quality.)"""
    import anthropic
    import httpx2

    answer = json.loads((ROOT / "fixtures/mock/01_riverbend_raw_water_rfq.json").read_text())["extraction"]
    seen = {}

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen["url"] = str(request.url)
        seen["beta"] = request.headers.get("anthropic-beta", "")
        seen["body"] = json.loads(request.content)
        return httpx2.Response(
            200,
            json={
                "id": "msg_test",
                "type": "message",
                "role": "assistant",
                "model": "claude-opus-5-5",
                "content": [{"type": "text", "text": json.dumps(answer)}],
                "stop_reason": "end_turn",
                "stop_sequence": None,
                "usage": {"input_tokens": 1, "output_tokens": 1},
            },
        )

    client = anthropic.Anthropic(api_key="test", http_client=httpx2.Client(transport=httpx2.MockTransport(handler)))
    report = run(RIVERBEND, ClaudeExtractor(client=client))

    body = seen["body"]
    assert seen["url"].split("?")[0].endswith("/v1/messages")
    assert "server-side-fallback-2026-07-01" in seen["beta"]
    assert body["model"] == "claude-opus-5-5"
    assert body["thinking"] == {"type": "adaptive"}
    assert body["output_config"]["effort"] == "medium"
    assert body["output_config"]["format"]["type"] == "json_schema"
    assert "[PAGE 2]" in body["messages"][0]["content"]
    assert report.count(STATUS_OK) == 22
