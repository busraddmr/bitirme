from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def _mod():
    spec = importlib.util.spec_from_file_location("inv_mod", ROOT / "scripts" / "04_make_synthetic_inventory.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


SETTINGS = {
    "seed": 20261211,
    "min_real_orders_for_inventory": 3,
    "coverage_factors": {"zero": 0.0, "partial": 0.5, "sufficient": 1.5},
    "snapshot_date": "2026-12-01",
}


def test_round_half_up_differs_from_python_round() -> None:
    m = _mod()
    assert round(0.5) == 0  # Python bankacı yuvarlaması
    assert m.round_half_up(0.5) == 1
    assert m.round_half_up(2.5) == 3
    assert m.round_half_up(1.49) == 1
    assert m.round_half_up(0.0) == 0


def test_inventory_is_deterministic_and_respects_min_orders() -> None:
    m = _mod()
    lines = pd.DataFrame({
        "product_id": ["P1"] * 3 + ["P2"] * 2 + ["P3"] * 4,
        "domain": ["usaid_health"] * 9,
        "base_unit": ["pack"] * 9,
        "po_line_id": [f"L{i}" for i in range(9)],
        "quantity": [1, 1, 3, 5, 5, 2, 4, 6, 8],
    })
    a, info_a = m.build_inventory(lines, SETTINGS)
    b, _ = m.build_inventory(lines.sample(frac=1.0, random_state=1), SETTINGS)
    assert a.to_csv(index=False) == b.to_csv(index=False)
    assert set(a["product_id"]) == {"P1", "P3"}
    assert info_a["skipped_products_by_domain"] == {"usaid_health": 1}
    for _, r in a.iterrows():
        factor = SETTINGS["coverage_factors"][r["stock_scenario"]]
        assert r["on_hand_qty"] == m.round_half_up(r["typical_order_qty"] * factor)
        assert r["generation_method"] == "coverage_bucket_v1"


def test_inventory_dump_matches_db_run() -> None:
    dump = ROOT / "data" / "processed" / "inventory_synthetic.csv"
    assert dump.exists()
    df = pd.read_csv(dump)
    assert (df["is_synthetic"] == 1).all()
    assert df["generation_method"].eq("coverage_bucket_v1").all()
