"""SQLite şeması: boş veritabanına DDL yükleme ve kısıt denetimleri."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DDL = (ROOT / "sql" / "schema.sql").read_text(encoding="utf-8")


@pytest.fixture()
def conn() -> sqlite3.Connection:
    c = sqlite3.connect(":memory:")
    c.execute("PRAGMA foreign_keys = ON")
    c.executescript(DDL)
    yield c
    c.close()


def _product(c: sqlite3.Connection, pid: str = "USA-P00001") -> None:
    c.execute("INSERT INTO products (product_id, domain, source, name_raw, name_norm, base_unit) "
              "VALUES (?, 'usaid_health', 'usaid', 'x', 'x', 'pack')", (pid,))


def test_ddl_loads_into_empty_db(conn) -> None:
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view')")}
    assert {"products", "suppliers", "purchase_history", "inventory", "requests", "request_items", "etl_runs",
            "v_supplier_product_perf", "v_current_inventory", "v_data_provenance"} <= tables
    assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"


def test_distribution_center_cannot_be_ranked(conn) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO suppliers (supplier_id, domain, source, name_raw, name_norm, supplier_type, "
                     "include_in_ranking, exclusion_reason) VALUES ('USA-S0001','usaid_health','usaid','SCMS from RDC',"
                     "'scms from rdc','distribution_center',1,'distribution_center')")
    conn.execute("INSERT INTO suppliers (supplier_id, domain, source, name_raw, name_norm, supplier_type, "
                 "include_in_ranking, exclusion_reason) VALUES ('USA-S0001','usaid_health','usaid','SCMS from RDC',"
                 "'scms from rdc','distribution_center',0,'distribution_center')")


def test_synthetic_inventory_requires_generation_method(conn) -> None:
    _product(conn)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO inventory (inventory_id, product_id, snapshot_date, unit, on_hand_qty, is_synthetic) "
                     "VALUES ('INV-1','USA-P00001','2026-12-01','pack',10,1)")
    conn.execute("INSERT INTO inventory (inventory_id, product_id, snapshot_date, unit, on_hand_qty, reserved_qty, "
                 "is_synthetic, generation_method) VALUES ('INV-1','USA-P00001','2026-12-01','pack',10,4,1,'coverage_bucket_v1')")
    assert conn.execute("SELECT available_qty FROM inventory").fetchone()[0] == 6


def test_generated_delivery_fields(conn) -> None:
    _product(conn)
    conn.execute("INSERT INTO suppliers (supplier_id, domain, source, name_raw, name_norm) "
                 "VALUES ('USA-S0002','usaid_health','usaid','v','v')")
    rows = [("L1", "2026-01-01", "2026-01-10", "2026-01-08"), ("L2", "2026-01-01", "2026-01-10", "2026-01-10"),
            ("L3", "2026-01-01", "2026-01-10", "2026-01-15"), ("L4", None, "2026-01-10", None)]
    for lid, o, s, a in rows:
        conn.execute("INSERT INTO purchase_history (po_line_id, domain, source, source_record_id, product_id, supplier_id, "
                     "order_date, scheduled_delivery_date, actual_delivery_date, quantity, unit) "
                     "VALUES (?, 'usaid_health','usaid', ?, 'USA-P00001','USA-S0002', ?, ?, ?, 1, 'pack')", (lid, lid, o, s, a))
    got = dict(conn.execute("SELECT po_line_id, delivery_status FROM purchase_history").fetchall())
    assert got == {"L1": "early", "L2": "on_time", "L3": "late", "L4": None}
    lt = dict(conn.execute("SELECT po_line_id, lead_time_days FROM purchase_history").fetchall())
    assert lt["L3"] == 14 and lt["L4"] is None
    perf = conn.execute("SELECT n_delivery_records, n_not_late, on_time_rate FROM v_supplier_product_perf").fetchone()
    assert perf[0] == 3 and perf[1] == 2 and abs(perf[2] - 2 / 3) < 1e-9


def test_request_item_rules(conn) -> None:
    conn.execute("INSERT INTO requests (request_id, domain, raw_text, received_at, scenario_type) "
                 "VALUES ('REQ-0001','br_office','x','2026-12-02T09:00','missing_field')")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO request_items (request_id, item_no, gold_expected_outcome) "
                     "VALUES ('REQ-0001', 1, 'missing_info')")
    conn.execute("INSERT INTO request_items (request_id, item_no, gold_missing_fields, gold_expected_outcome) "
                 "VALUES ('REQ-0001', 1, '[\"quantity\"]', 'missing_info')")
