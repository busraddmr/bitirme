from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from tedariq.io_utils import load_yaml


def _load_clean_usaid_module():
    spec = importlib.util.spec_from_file_location(
        "clean_usaid_mod", ROOT / "scripts" / "01_clean_usaid.py"
    )
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def test_usaid_cleaning_rules_u1_u3_u4_u5_u8() -> None:
    mod = _load_clean_usaid_module()
    col_cfg = load_yaml(ROOT / "config" / "column_map.yaml")["usaid_health"]
    df = pd.DataFrame(
        [
            {
                "id": "1",
                "po / so #": "PO-1",
                "po sent to vendor date": "2-Jun-06",
                "scheduled delivery date": "10-Jun-06",
                "delivered to client date": "9-Jun-06",
                "vendor": "Acme Pharma",
                "fulfill via": "Direct Drop",
                "shipment mode": "Air",
                "country": "Kenya",
                "product group": "ARV",
                "sub classification": "Adult",
                "brand": "Generic",
                "item description": "Nevirapine 200mg",
                "molecule/test type": "Nevirapine",
                "dosage": "200mg",
                "dosage form": "Tablet",
                "unit of measure (per pack)": "60",
                "line item quantity": "10",
                "line item value": "100.0",
                "pack price": "10.0",
                "unit price": "0.17",
            },
            {
                # U1 text date, U5 pack_price==0, U8 SCMS from RDC
                "id": "2",
                "po / so #": "PO-2",
                "po sent to vendor date": "N/A - From RDC",
                "scheduled delivery date": "10-Jun-06",
                "delivered to client date": "12-Jun-06",
                "vendor": "SCMS from RDC",
                "fulfill via": "From RDC",
                "shipment mode": "Truck",
                "country": "Nigeria",
                "product group": "ARV",
                "sub classification": "Adult",
                "brand": "Generic",
                "item description": "Nevirapine 200mg",
                "molecule/test type": "Nevirapine",
                "dosage": "200mg",
                "dosage form": "Tablet",
                "unit of measure (per pack)": "60",
                "line item quantity": "5",
                "line item value": "0.0",
                "pack price": "0.0",
                "unit price": "0.0",
            },
            {
                # U3 scheduled < order_date -> order_date None
                "id": "3",
                "po / so #": "PO-3",
                "po sent to vendor date": "15-Jun-06",
                "scheduled delivery date": "10-Jun-06",
                "delivered to client date": "12-Jun-06",
                "vendor": "Beta Labs",
                "fulfill via": "Direct Drop",
                "shipment mode": "Air",
                "country": "Ghana",
                "product group": "HRDT",
                "sub classification": "HIV test",
                "brand": "Test",
                "item description": "HIV Test Kit",
                "molecule/test type": "HIV",
                "dosage": "",
                "dosage form": "Test kit",
                "unit of measure (per pack)": "30",
                "line item quantity": "2",
                "line item value": "50.0",
                "pack price": "25.0",
                "unit price": "0.83",
            },
            {
                # U5 quantity <= 0 dropped
                "id": "4",
                "po / so #": "PO-4",
                "po sent to vendor date": "1-Jun-06",
                "scheduled delivery date": "10-Jun-06",
                "delivered to client date": "10-Jun-06",
                "vendor": "Beta Labs",
                "fulfill via": "Direct Drop",
                "shipment mode": "Air",
                "country": "Ghana",
                "product group": "HRDT",
                "sub classification": "HIV test",
                "brand": "Test",
                "item description": "HIV Test Kit",
                "molecule/test type": "HIV",
                "dosage": "",
                "dosage form": "Test kit",
                "unit of measure (per pack)": "30",
                "line item quantity": "0",
                "line item value": "0.0",
                "pack price": "25.0",
                "unit price": "0.83",
            },
        ]
    )
    clean_df, _, summary = mod.clean_usaid_dataframe(df, col_cfg=col_cfg)
    assert len(clean_df) == 3
    assert summary["u3_order_date_nulled"] == 1
    assert summary["u5_zero_price_nulled"] == 1

    r1 = clean_df.loc[clean_df["source_record_id"] == "1"].iloc[0]
    assert r1["order_date"] == "2006-06-02"
    assert r1["unit"] == "pack"
    assert r1["unit_price"] == 10.0
    assert r1["delivery_status"] == "early"

    r2 = clean_df.loc[clean_df["source_record_id"] == "2"].iloc[0]
    assert pd.isna(r2["order_date"])
    assert pd.isna(r2["unit_price"])
    assert r2["supplier_type"] == "distribution_center"
    assert r2["include_in_ranking"] == 0
    assert r2["delivery_status"] == "late"

    r3 = clean_df.loc[clean_df["source_record_id"] == "3"].iloc[0]
    assert pd.isna(r3["order_date"])


def test_usaid_clean_outputs_exist() -> None:
    assert (ROOT / "data" / "interim" / "usaid_clean.parquet").exists()
    rep = ROOT / "reports" / "02_clean_usaid"
    for fn in (
        "cleaning_log.csv",
        "tab_cleaning_usaid.tex",
        "tab_delivery_status.tex",
        "fig_lead_time_hist.png",
        "paragraph.tex",
        "notes.md",
    ):
        assert (rep / fn).exists(), f"Eksik çıktı: {fn}"
    assert "seçildi" not in (rep / "paragraph.tex").read_text(encoding="utf-8").lower()
