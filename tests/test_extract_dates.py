"""Göreli teslim tarihi ifadeleri (nlp/extract.py). Referans: 11.12.2026 Cuma 10:00."""
from __future__ import annotations

import sys
from datetime import date, datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tedariq.nlp.extract import extract  # noqa: E402

REF = datetime(2026, 12, 11, 10)   # Cuma


@pytest.mark.parametrize("text, due, product", [
    ("5 paket kalem cumaya kadar", date(2026, 12, 18), "kalem"),
    ("20 kutu A4 fotokopi kağıdı lazım, cuma gününe kadar", date(2026, 12, 18), "A4 fotokopi kağıdı"),
    ("3 top kağıt cuma günü teslim", date(2026, 12, 18), "kağıt"),
    ("3 top kağıt salı gününe kadar", date(2026, 12, 15), "kağıt"),
])
def test_weekday_expressions(text, due, product):
    (it,) = extract(text, REF)
    assert it.due_date == due
    assert it.product_text == product          # tarih ifadesi ürün adına karışmamalı
    assert "due_date" not in it.missing_fields
