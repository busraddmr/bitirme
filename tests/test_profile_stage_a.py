from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from tedariq.io_utils import load_yaml


def test_br_parquet_exists_and_fog4_compliant() -> None:
    parquet_path = ROOT / "data" / "interim" / "br_raw.parquet"
    assert parquet_path.exists(), "br_raw.parquet oluşturulmuş olmalı"

    sources = load_yaml(ROOT / "config" / "sources.yaml")["sources"]
    sensitive = {c.strip().upper() for c in sources["br_current"]["sensitive_columns"]}
    df = pd.read_parquet(parquet_path)
    cols_upper = {c.strip().upper() for c in df.columns}
    assert cols_upper.isdisjoint(sensitive)

    settings = load_yaml(ROOT / "config" / "settings.yaml")
    cutoff = pd.Timestamp(settings["br_snapshot_cutoff"])
    dates = pd.to_datetime(df["INPUT DATE"], errors="coerce")
    assert (dates <= cutoff).all()


def test_profile_reports_exist_and_no_forbidden_word() -> None:
    rep = ROOT / "reports" / "01_profile"
    expected_files = [
        "usaid_columns.csv",
        "br_columns.csv",
        "tab_usaid_profile.tex",
        "tab_br_profile.tex",
        "data_card_usaid.md",
        "data_card_br.md",
        "paragraph.tex",
        "notes.md",
    ]
    for fn in expected_files:
        assert (rep / fn).exists(), f"Eksik rapor dosyası: {fn}"

    para = (rep / "paragraph.tex").read_text(encoding="utf-8").lower()
    assert "seçildi" not in para

    sources = load_yaml(ROOT / "config" / "sources.yaml")["sources"]
    sensitive = {c.strip().upper() for c in sources["br_current"]["sensitive_columns"]}
    br_cols_csv = pd.read_csv(rep / "br_columns.csv")
    assert {c.strip().upper() for c in br_cols_csv["column_name"]}.isdisjoint(sensitive)
