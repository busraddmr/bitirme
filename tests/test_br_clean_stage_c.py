from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from tedariq.io_utils import load_yaml


def _mod():
    spec = importlib.util.spec_from_file_location("clean_br_mod", ROOT / "scripts" / "02_clean_baton_rouge.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_parse_money_and_description() -> None:
    m = _mod()
    out = m.parse_money(pd.Series(["$28,896.34", "$0.00", "($5.00)", None]))
    assert out.iloc[0] == 28896.34 and out.iloc[1] == 0.0 and out.iloc[2] == -5.0 and pd.isna(out.iloc[3])
    d = m.prepare_description("ITEM:  TRU RED 8.5 x 11 Copy Paper &amp;amp; More (123)Supplier Part No: 99")
    assert d.startswith("TRU RED") and "LETTER SIZE" in d and "SUPPLIER" not in d and "&" in d


def test_classify_office_rules() -> None:
    m = _mod()
    cfg = load_yaml(ROOT / "config" / "column_map.yaml")["br_office"]["office_filter"]
    desc = pd.Series([
        "ANY TEXT",                              # 615 -> code
        "HP 05A BLACK TONER CARTRIDGE",           # 207 + toner -> printer
        "USB CABLE",                              # 207 without toner -> out
        "COPIER LEASE",                           # 600 -> out
        "STAPLES PAPER TOWEL ROLL",               # no code, negative -> out
        "STAPLES GEL PENS BLUE",                  # no code, pen -> kw
        "STAPLES HAND SANITIZER",                 # no code, brand only -> out
    ])
    code = pd.Series(["61500", "20755", "20700", "60000", None, None, None])
    ok, src = m.classify_office(desc, code, cfg)
    assert ok.tolist() == [True, True, False, False, False, True, False]
    assert src.iloc[0] == "code:615" and src.iloc[1] == "printer:207" and src.iloc[5] == "kw:pen"


def test_unit_mapping() -> None:
    m = _mod()
    umap = load_yaml(ROOT / "config" / "column_map.yaml")["br_office"]["unit_map"]
    out = m.map_unit(pd.Series(["EA", "dz", "RM", "HOUR", None]), umap)
    assert out.tolist() == ["each", "dozen", "ream", "unknown", None]
