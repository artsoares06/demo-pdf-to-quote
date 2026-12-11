"""Check that every cited quote really exists on the cited page.

The model is asked to copy evidence verbatim. We never trust that blindly:
if the quote is not on the page, the row is flagged for review.
"""

from __future__ import annotations

import re
import unicodedata

_TRANSLATE = str.maketrans(
    {
        "‘": "'", "’": "'", "“": '"', "”": '"',
        "–": "-", "—": "-", " ": " ", "³": "3", "²": "2",
    }
)


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(_TRANSLATE).lower()
    return re.sub(r"\s+", " ", text).strip()


def quote_on_page(quote: str | None, page: int | None, pages: list[str]) -> bool:
    if not quote or page is None or not 1 <= page <= len(pages):
        return False
    return normalize(quote) in normalize(pages[page - 1])


def find_quote_page(quote: str | None, pages: list[str]) -> int | None:
    """Page where the quote actually is (used to correct a wrong page number)."""
    if not quote:
        return None
    q = normalize(quote)
    for i, text in enumerate(pages, start=1):
        if q in normalize(text):
            return i
    return None
