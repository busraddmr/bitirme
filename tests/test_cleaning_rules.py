"""Temizleme kuralları için küçük sentetik veriyle birim testleri: U1, U3, U4, U8 (USAID) ve B1, B4 (Baton Rouge)."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from tedariq.io_utils import load_yaml  # noqa: E402
from tedariq.text_norm import normalize_product_text  # noqa: E402


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / file)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


USAID = _load("usaid_rules", "01_clean_usaid.py")
BR = _load("br_rules", "02_clean_baton_rouge.py")
SETTINGS = load_yaml(ROOT / "config" / "settings.yaml")
CMAP = load_yaml(ROOT / "config" / "column_map.yaml")


def _usaid_row(**kw) -> dict:
    base = {"id": "1", "po / so #": "PO-1", "po sent to vendor date": "2-Jun-06", "scheduled delivery date": "10-Jun-06",
            "delivered to client date": "10-Jun-06", "vendor": "Acme", "fulfill via": "Direct Drop", "shipment mode": "Air",
            "country": "Kenya", "product group": "ARV", "sub classification": "Adult", "brand": "Generic",
            "item description": "Drug X 100mg", "molecule/test type": "X", "dosage": "100mg", "dosage form": "Tablet",
            "unit of measure (per pack)": "60", "line item quantity": "10", "line item value": "100", "pack price": "10",
            "unit price": "0.17"}
    base.update(kw)
    return base


def test_u1_text_dates_become_null() -> None:
    assert USAID.parse_usaid_date("2-Jun-06") == "2006-06-02"
    for v in ("Date Not Captured", "N/A - From RDC", "Pre-PQ Process", ""):
        assert USAID.parse_usaid_date(v) is None


def test_u3_u4_u8() -> None:
    df = pd.DataFrame([
        _usaid_row(),
        _usaid_row(id="2", **{"po sent to vendor date": "20-Jun-06"}),                       # U3
        _usaid_row(id="3", vendor="SCMS from RDC", **{"fulfill via": "From RDC"}),            # U8
    ])
    clean, _, s = USAID.clean_usaid_dataframe(df, col_cfg=CMAP["usaid_health"])
    r = clean.set_index("source_record_id")
    assert pd.isna(r.loc["2", "order_date"]) and s["u3_order_date_nulled"] == 1
    assert r.loc["1", "unit"] == "pack" and r.loc["1", "unit_price"] == 10.0 and r.loc["1", "pack_size"] == 60  # U4
    assert r.loc["3", "supplier_type"] == "distribution_center" and r.loc["3", "include_in_ranking"] == 0
    assert r.loc["3", "fulfill_via"] == "from_rdc" and r.loc["1", "fulfill_via"] == "direct_drop"


def _br_raw() -> pd.DataFrame:
    def h(doc, vendor, cls, ic):
        return {"RECORD TYPE": "H", "DOCUMENT NUMBER": doc, "INPUT DATE": "10/01/2026", "VENDOR NAME 1": vendor,
                "CLASS": cls, "INDEPENDENT CONTRACTOR": ic, "ITEM NUMBER": "0", "ITEM DESCRIPTION": None,
                "DOCUMENT DESCRIPTION": "d", "ITEM QUANTITY ORDERED": None, "ITEM UNIT OF MEASURE": None,
                "ITEM UNIT COST": None, "ITEM TOTAL COST": None, "COMMODITY CODE": None, "COMMODITY DESCRIPTION": None}

    def d(doc, item, desc, code="61500"):
        return {"RECORD TYPE": "D", "DOCUMENT NUMBER": doc, "INPUT DATE": "10/01/2026", "VENDOR NAME 1": None,
                "CLASS": None, "INDEPENDENT CONTRACTOR": None, "ITEM NUMBER": item, "ITEM DESCRIPTION": desc,
                "DOCUMENT DESCRIPTION": "d", "ITEM QUANTITY ORDERED": "2", "ITEM UNIT OF MEASURE": "EA",
                "ITEM UNIT COST": "$3.00", "ITEM TOTAL COST": "$6.00", "COMMODITY CODE": code,
                "COMMODITY DESCRIPTION": "OFFICE SUPPLIES"}

    return pd.DataFrame([
        h("1", "ACME CORP", "CORP", "N"), d("1", "1", "COPY PAPER 8.5 X 11 WHT"),
        h("2", "PERSON A", "SOLE", "N"), d("2", "1", "BLUE PENS"),
        h("3", "PERSON B", None, "Y"), d("3", "1", "BINDER CLIPS"),
        h("4", "BETA LLC", None, "N"), d("4", "1", "STAPLER"),
    ])


def test_b1_fog4_exclusions() -> None:
    clean, _, _, s = BR.clean_br_dataframe(_br_raw(), col_cfg=CMAP["br_office"], abbrev_map=SETTINGS["abbreviations"])
    assert s["b1_sole_rows"] == 1 and s["b1_indiv_rows"] == 1
    assert set(clean["supplier_name_raw"]) == {"ACME CORP", "BETA LLC"}
    assert "PERSON A" not in clean.to_csv() and "PERSON B" not in clean.to_csv()


def test_b4_description_normalization() -> None:
    prepared = BR.prepare_description("ITEM:  Copy Paper 8.5 x 11 WHT &amp;amp; More (A1)Supplier Part No: 9")
    norm = normalize_product_text(prepared, abbrev_map=SETTINGS["abbreviations"])
    assert "letter size" in norm and "white" in norm and "supplier" not in norm and "amp" not in norm
    clean, _, _, _ = BR.clean_br_dataframe(_br_raw(), col_cfg=CMAP["br_office"], abbrev_map=SETTINGS["abbreviations"])
    row = clean[clean["supplier_name_raw"] == "ACME CORP"].iloc[0]
    assert row["name_raw"] == "COPY PAPER 8.5 X 11 WHT"          # ham metin korunur
    assert row["name_norm"] == "copy paper letter size white"
