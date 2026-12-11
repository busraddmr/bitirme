from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from tedariq.io_utils import format_tr_number, load_yaml, write_latex_table
from tedariq.schemas import SCHEMA_VERSION


def test_schema_version_and_ddl_accepts_download_step() -> None:
    assert SCHEMA_VERSION == "0.2"
    ddl = (ROOT / "sql" / "schema.sql").read_text(encoding="utf-8")
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(ddl)
    conn.execute(
        """
        INSERT INTO etl_runs (run_id, step, script_name, started_at)
        VALUES ('r1', 'download', 'scripts/00_download.py', '2026-12-11T00:00:00Z')
        """
    )
    row = conn.execute("SELECT step FROM etl_runs WHERE run_id='r1'").fetchone()
    assert row == ("download",)
    conn.close()


def test_format_tr_number_and_latex_table(tmp_path: Path) -> None:
    assert format_tr_number(343519) == "343.519"
    assert format_tr_number(27.3, decimals=1) == "27,3"
    df = pd.DataFrame([{"Ölçüt": "Satır", "Değer": 10324}])
    tex_path = write_latex_table(df, tmp_path / "t.tex", "Başlık", "tab:test")
    content = tex_path.read_text(encoding="utf-8")
    assert r"\toprule" in content
    assert "10.324" in content


def test_fog4_columns_json_excludes_sensitive_names() -> None:
    sources = load_yaml(ROOT / "config" / "sources.yaml")["sources"]
    interim_dir = ROOT / "data" / "interim"
    for key in ("br_current", "br_legacy"):
        col_json = interim_dir / f"{key}_columns.json"
        if not col_json.exists():
            continue
        data = json.loads(col_json.read_text(encoding="utf-8"))
        kept_names = {c["name"].strip().upper() for c in data.get("columns", [])}
        sensitive = {c.strip().upper() for c in sources[key]["sensitive_columns"]}
        assert kept_names.isdisjoint(sensitive)
        assert data["dropped_sensitive_count"] >= len(sensitive) or data["dropped_sensitive_count"] > 0
