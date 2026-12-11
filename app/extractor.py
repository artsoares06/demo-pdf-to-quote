"""Extractors: the real one (Claude API) and a mock one (recorded answers, no API key)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Protocol

from .pdf_text import PdfDocument
from .schema import FIELDS, QuoteExtraction

DEFAULT_MODEL = os.getenv("QUOTE_AGENT_MODEL", "claude-opus-5-5")
DEFAULT_EFFORT = os.getenv("QUOTE_AGENT_EFFORT", "medium")
FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures" / "mock"

SYSTEM_PROMPT = """You are a sales-engineering assistant at a centrifugal pump manufacturer.
You read a customer's RFQ or technical specification and fill in the inputs of our quotation sheet.

Rules:
- Use only what the document says. If a field is not stated, set value, page and quote to null,
  confidence to "low", and say "Not stated in the document" in the note. Never invent values.
- For every value, give the 1-based page number (from the [PAGE n] markers) and a short quote
  copied character-for-character from that page. Keep quotes under 200 characters, on one topic.
- Convert to the target unit given for the field and say so in the note
  (e.g. "Converted from 880 US gpm"). Round sensibly (1 decimal for flow/head/kW).
  A converted value is "medium" confidence, not "high".
- If a later revision, addendum or change log supersedes a value, use the latest value, quote the
  revision text, and mention the superseded value in the note and in warnings.
- If the document gives an approximate or "to be confirmed" value, use it with "medium" confidence
  and explain in the note.
- Put spare parts, options and anything unusual a sales engineer must not miss in notes or warnings."""


def _field_guide() -> str:
    lines = [f"- {f.key}: {f.label}" + (f" [target unit: {f.unit}]" if f.unit else "") + f". {f.hint}" for f in FIELDS]
    return "Fields to fill:\n" + "\n".join(lines)


class Extractor(Protocol):
    mode: str
    model: str

    def extract(self, doc: PdfDocument) -> QuoteExtraction: ...


class ClaudeExtractor:
    """Calls the Claude API with a strict JSON schema (structured outputs)."""

    mode = "claude"

    def __init__(self, model: str = DEFAULT_MODEL, effort: str = DEFAULT_EFFORT, client=None):
        import anthropic  # imported lazily so mock mode needs no SDK configuration

        self.model = model
        self.effort = effort
        self.client = client or anthropic.Anthropic()

    def extract(self, doc: PdfDocument) -> QuoteExtraction:
        response = self.client.beta.messages.parse(
            model=self.model,
            max_tokens=16000,
            system=SYSTEM_PROMPT,
            thinking={"type": "adaptive"},
            output_config={"effort": self.effort},
            output_format=QuoteExtraction,
            # If a safety classifier declines, the API retries on a fallback model in the same call.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            messages=[
                {
                    "role": "user",
                    "content": (
                        f"Document: {doc.name}\n\n<document>\n{doc.as_prompt()}\n</document>\n\n{_field_guide()}"
                    ),
                }
            ],
        )
        if response.stop_reason == "refusal":
            raise RuntimeError(f"Claude declined to process {doc.name}.")
        if response.stop_reason == "max_tokens":
            raise RuntimeError(f"Output was cut off for {doc.name}; raise max_tokens.")
        if response.parsed_output is None:
            raise RuntimeError(f"No structured output returned for {doc.name}.")
        return response.parsed_output


class MockExtractor:
    """Returns a recorded answer for the bundled sample PDFs (matched by SHA-256).

    Lets anyone run the full pipeline (PDF parsing, grounding check, Excel output)
    without an API key.
    """

    mode = "mock"
    model = "sample answers, no API call"

    def __init__(self, fixtures_dir: Path = FIXTURES_DIR):
        self.by_hash: dict[str, dict] = {}
        for path in sorted(fixtures_dir.glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            self.by_hash[data["sha256"]] = data["extraction"]

    def extract(self, doc: PdfDocument) -> QuoteExtraction:
        try:
            raw = self.by_hash[doc.sha256]
        except KeyError:
            raise LookupError(
                f"Mock mode only knows the bundled sample PDFs; {doc.name} is not one of them. "
                "Set ANTHROPIC_API_KEY to process your own documents."
            ) from None
        return QuoteExtraction.model_validate(raw)


def make_extractor(mode: str = "auto") -> Extractor:
    """mode: 'claude', 'mock' or 'auto' (Claude when ANTHROPIC_API_KEY is set, else mock)."""
    mode = (mode or "auto").lower()
    if mode == "auto":
        mode = "claude" if os.getenv("ANTHROPIC_API_KEY") else "mock"
    if mode == "claude":
        return ClaudeExtractor()
    if mode == "mock":
        return MockExtractor()
    raise ValueError(f"Unknown mode: {mode!r} (use claude, mock or auto)")
