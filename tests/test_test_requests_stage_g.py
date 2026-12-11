from __future__ import annotations

import importlib.util
import sys
import json
import sqlite3
from collections import Counter
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JSONL = ROOT / "data" / "processed" / "test_requests.jsonl"
DB = ROOT / "data" / "processed" / "tedariq.db"


def _mod():
    spec = importlib.util.spec_from_file_location("req_mod", ROOT / "scripts" / "06_make_test_requests.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["req_mod"] = mod
    spec.loader.exec_module(mod)
    return mod


def test_helpers() -> None:
    m = _mod()
    assert m.number_to_tr(50) == "elli"
    assert m.number_to_tr(125) == "yüz yirmi beş"
    assert m.number_to_tr(2000) == "iki bin"
    # 2026-12-05 cumartesi -> haftaya cuma = 2026-12-11
    assert m.next_week_weekday(date(2026, 12, 5), 4) == date(2026, 12, 11)
    assert m.nice_quantity(47.0, at_least=0) == 45
    assert m.nice_quantity(3.0, at_least=3) > 3


def test_requests_match_plan_and_contract() -> None:
    m = _mod()
    from tedariq.schemas import LabeledRequest

    reqs = [LabeledRequest.model_validate_json(line) for line in JSONL.read_text(encoding="utf-8").splitlines()]
    assert len(reqs) >= 67
    cnt = Counter((r.scenario_type, r.domain.value) for r in reqs)
    for scenario, (br, us) in m.PLAN.items():
        assert cnt[(scenario, "br_office")] == br
        assert cnt[(scenario, "usaid_health")] == us
    assert all(r.text_status == "draft" and r.is_synthetic for r in reqs)
    assert any(len(r.items) > 1 and any(i.gold_expected_outcome != "recommendation" for i in r.items)
               for r in reqs if r.scenario_type == "multi_item")


def test_gold_net_need_matches_inventory() -> None:
    conn = sqlite3.connect(DB)
    rows = conn.execute(
        """SELECT ri.gold_quantity, ri.gold_net_need, i.available_qty, ri.gold_expected_outcome
           FROM request_items ri JOIN v_current_inventory i ON i.product_id = ri.gold_product_id
           WHERE ri.gold_expected_outcome IN ('recommendation', 'no_purchase_needed')""").fetchall()
    conn.close()
    assert rows
    for q, net, avail, outcome in rows:
        assert net == max(0.0, q - avail)
        assert (net == 0) == (outcome == "no_purchase_needed")


def test_past_due_dates_are_before_received() -> None:
    for line in JSONL.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        for it in r["items"]:
            if "due_date_in_past" in it["gold_risk_flags"]:
                assert date.fromisoformat(it["gold_due_date"]) < datetime.fromisoformat(r["received_at"]).date()
