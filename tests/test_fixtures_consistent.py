"""Aşama H fixture'larının kendi içinde tutarlılığı (üreten koddan bağımsız yeniden hesap)
ve veri sözleşmesiyle uyumu. Modüllere karşı testler Bitirme II için iskelet olarak atlanır."""
from __future__ import annotations

import math
import string
import sys
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from tedariq.schemas import (  # noqa: E402
    ApprovalAssessment,
    NeedAnalysisResult,
    RecordRef,
    RFQDraft,
    SupplierWeights,
    wilson_lower_bound,
)

FIX = ROOT / "tests" / "fixtures"


def load(name: str):
    return yaml.safe_load((FIX / name).read_text(encoding="utf-8"))


# ------------------------------------------------------------------ ihtiyaç
@pytest.mark.parametrize("case", load("need_cases.yaml"), ids=lambda c: c["id"])
def test_need_case_arithmetic(case) -> None:
    inv = case["inventory"]
    if "expected_net_need" not in case:
        assert case.get("expected_status") == "no_stock_record" or case.get("expected_error") == "unit_mismatch"
        if case.get("expected_error") == "unit_mismatch":
            assert inv["unit"] != case["unit"]
        else:
            assert inv is None
        return
    avail = inv["on_hand_qty"] - inv["reserved_qty"]
    assert avail == case["expected_available_qty"]
    assert case["expected_net_need"] == max(0.0, case["requested_qty"] - avail)
    r = NeedAnalysisResult(
        request_id="REQ-0001", item_no=1, rule_version="need_v1", product_id="P", unit=case["unit"],
        requested_qty=case["requested_qty"], available_qty=avail,
        inventory_ref=RecordRef(table="inventory", record_id="INV-P"), inventory_is_synthetic=True,
        net_need=case["expected_net_need"])
    assert r.purchase_required == (case["expected_status"] == "purchase_required")


def test_need_contract_rejects_wrong_net_need() -> None:
    with pytest.raises(ValidationError):
        NeedAnalysisResult(request_id="REQ-0001", item_no=1, rule_version="need_v1", product_id="P", unit="box",
                           requested_qty=100, available_qty=40, inventory_ref=RecordRef(table="inventory", record_id="I"),
                           inventory_is_synthetic=True, net_need=50)


# ------------------------------------------------------------------ sıralama
CRIT = ("price", "lead_time", "on_time_rate")


@pytest.mark.parametrize("case", load("ranking_cases.yaml"), ids=lambda c: c["id"])
def test_ranking_case_arithmetic(case) -> None:
    w = case["weights"]
    if "expected_error" in case:
        with pytest.raises(ValidationError):
            SupplierWeights(**w)
        return
    SupplierWeights(**w)
    cand = [s for s in case["suppliers"] if s.get("include_in_ranking", True)]
    excluded = {e["supplier_id"] for e in case["expected_excluded"]}
    assert excluded == {s["id"] for s in case["suppliers"] if not s.get("include_in_ranking", True)}
    missing = [c for c in CRIT if all(s.get(c) is None for s in cand)]
    assert missing == case["expected_missing_criteria"]
    active = [c for c in CRIT if c not in missing and w[c] > 0]
    ws = sum(w[c] for c in active)
    totals = {}
    for s in cand:
        tot = 0.0
        for c in active:
            vals = [x[c] for x in cand]
            lo, hi = min(vals), max(vals)
            if hi == lo:
                sc = 1.0
            elif c == "on_time_rate":
                sc = (s[c] - lo) / (hi - lo)
            else:
                sc = (hi - s[c]) / (hi - lo)
            assert abs(sc - case["expected_scores"][s["id"]][c]) < 1e-4
            tot += w[c] / ws * sc
        totals[s["id"]] = tot
        assert abs(tot - case["expected_totals"][s["id"]]) < 1e-3
    price = {s["id"]: s["price"] for s in cand}
    order = sorted(totals, key=lambda k: (-round(totals[k], 4), price[k], k))
    assert order == case["expected_order"]


def test_ranking_h5_case_cheap_but_late_loses() -> None:
    case = next(c for c in load("ranking_cases.yaml") if c["id"] == "R03")
    cheapest = min(case["suppliers"], key=lambda s: s["price"])["id"]
    assert case["expected_order"][0] != cheapest


def test_ranking_price_only_equals_cheapest_baseline() -> None:
    case = next(c for c in load("ranking_cases.yaml") if c["id"] == "R02")
    assert case["expected_order"][0] == min(case["suppliers"], key=lambda s: s["price"])["id"]


# ------------------------------------------------------------------ Wilson
@pytest.mark.parametrize("case", [c for c in load("wilson_cases.yaml") if "n_delivery_records" in c], ids=lambda c: c["id"])
def test_wilson_case(case) -> None:
    lb = wilson_lower_bound(case["n_not_late"], case["n_delivery_records"], case["z"])
    if case["expected_wilson_lb"] is None:
        assert lb is None
    else:
        assert round(lb, 3) == case["expected_wilson_lb"]


def test_wilson_reorders_small_sample_supplier() -> None:
    case = next(c for c in load("wilson_cases.yaml") if c["id"] == "W06")
    s = case["suppliers"]
    raw = sorted(s, key=lambda x: -x["n_not_late"] / x["n_delivery_records"])
    lb = sorted(s, key=lambda x: -wilson_lower_bound(x["n_not_late"], x["n_delivery_records"], 1.96))
    assert [x["id"] for x in raw] == case["expected_order_by_raw_rate"]
    assert [x["id"] for x in lb] == case["expected_order_by_wilson_lb"]


# ------------------------------------------------------------------ onay
@pytest.mark.parametrize("case", load("approval_cases.yaml"), ids=lambda c: c["id"])
def test_approval_case(case) -> None:
    amount = round(case["net_need"] * case["first_supplier_mean_unit_price"], 2)
    assert amount == case["expected_amount"]
    p = case["policy"]
    if p["amount_limit"] is not None:
        assert ("amount_over_limit" in case["expected_triggers"]) == (amount > p["amount_limit"])
    if p["amount_limit"] is None or p["min_delivery_records"] is None:
        assert "policy_not_configured" in case["expected_triggers"]
    assert ("synthetic_stock_used" in case["expected_triggers"]) == case["synthetic_stock_used"]
    assert "örnek" in case["note"]
    ApprovalAssessment(rule_version="approval_v1", estimated_amount=amount, triggers=case["expected_triggers"],
                       tier=case["expected_tier"])


def test_approval_only_synthetic_flag_is_standard() -> None:
    case = next(c for c in load("approval_cases.yaml") if c["id"] == "P06")
    assert case["expected_triggers"] == ["synthetic_stock_used"] and case["expected_tier"] == "standard"


# ------------------------------------------------------------------ RFQ
def test_rfq_cases() -> None:
    cases = {c["id"]: c for c in load("rfq_cases.yaml")}
    tpl = (ROOT / "templates" / "rfq_tr_v1.txt").read_text(encoding="utf-8")
    q1 = cases["Q01"]
    text = string.Template(tpl).substitute(q1["input"])
    assert text.startswith("Konu: " + q1["expected"]["subject"])
    assert q1["expected"]["body"].strip() in text
    i = q1["input"]
    RFQDraft(request_id=i["request_id"], item_no=1, template_version="rfq_tr_v1", supplier_id=i["rfq_supplier_id"],
             product_id=i["product_id"], quantity=i["net_need"], unit="box", subject=q1["expected"]["subject"],
             body=q1["expected"]["body"],
             refs=[RecordRef(table="products", record_id=i["product_id"]),
                   RecordRef(table="suppliers", record_id=i["rfq_supplier_id"])])
    with pytest.raises(ValidationError):
        RFQDraft(request_id="REQ-0001", item_no=1, template_version="rfq_tr_v1", supplier_id="S", product_id="P",
                 quantity=1, unit="box", subject="x", body="y", sent=True,
                 refs=[RecordRef(table="products", record_id="P"), RecordRef(table="suppliers", record_id="S")])
    assert cases["Q02"]["expected"]["rfq"] is None and cases["Q02"]["input"]["decision"] == "rejected"
    q3 = cases["Q03"]["input"]
    assert q3["rfq_supplier_id"] != q3["selected_supplier_id"] and cases["Q03"]["expected_error"] == "supplier_not_selected"


# ------------------------------------------------------------------ modüller (İP7)
from tedariq.core import approval as APR, need as NEED, ranking as RNK, rfq as RFQ  # noqa: E402


@pytest.mark.parametrize("case", load("need_cases.yaml"), ids=lambda c: c["id"])
def test_need_module_against_fixtures(case) -> None:
    if case.get("expected_error") == "unit_mismatch":
        with pytest.raises(NEED.UnitMismatch):
            NEED.compute_need(case["requested_qty"], case["unit"], case["inventory"])
        return
    out = NEED.compute_need(case["requested_qty"], case["unit"], case["inventory"])
    assert out.status == case["expected_status"]
    if "expected_net_need" in case:
        assert out.available_qty == pytest.approx(case["expected_available_qty"])
        assert out.net_need == pytest.approx(case["expected_net_need"])


@pytest.mark.parametrize("case", load("ranking_cases.yaml"), ids=lambda c: c["id"])
def test_ranking_module_against_fixtures(case) -> None:
    cands = [RNK.Candidate(id=s["id"], price=s.get("price"), lead_time=s.get("lead_time"),
                           on_time_rate=s.get("on_time_rate"), include_in_ranking=s.get("include_in_ranking", True),
                           exclusion_reason=s.get("exclusion_reason")) for s in case["suppliers"]]
    if case.get("expected_error") == "weights_must_sum_to_one":
        with pytest.raises(RNK.WeightsError):
            RNK.rank_weighted_sum(cands, case["weights"])
        return
    out = RNK.rank_weighted_sum(cands, case["weights"])
    assert [r.id for r in out.ranked] == case["expected_order"]
    for r in out.ranked:
        assert r.total == pytest.approx(case["expected_totals"][r.id], abs=1e-3)
        for crit, v in case["expected_scores"][r.id].items():
            assert r.scores[crit] == pytest.approx(v, abs=1e-3)
        assert set(r.scores) == set(case["expected_scores"][r.id])
    assert out.missing_criteria == case["expected_missing_criteria"]
    assert out.excluded == case["expected_excluded"]
    for crit, w in case["effective_weights"].items():
        assert out.effective_weights[crit] == pytest.approx(w, abs=1e-3)


@pytest.mark.parametrize("case", load("approval_cases.yaml"), ids=lambda c: c["id"])
def test_approval_module_against_fixtures(case) -> None:
    out = APR.assess(case["policy"], case["net_need"], case["first_supplier_mean_unit_price"],
                     case["first_supplier_delivery_records"], case["n_rankable_suppliers"], case["synthetic_stock_used"])
    assert out.amount == pytest.approx(case["expected_amount"])
    assert sorted(out.triggers) == sorted(case["expected_triggers"])
    assert out.tier == case["expected_tier"]


@pytest.mark.parametrize("case", load("rfq_cases.yaml"), ids=lambda c: c["id"])
def test_rfq_module_against_fixtures(case) -> None:
    inp = dict(case["input"])
    args = dict(request_id=inp["request_id"], supplier_name=inp["supplier_name"], product_name=inp["product_name"],
                quantity=inp["quantity"], unit=inp["unit"], due_date=inp["due_date"], refs=inp["refs"],
                decision=inp["decision"], selected_supplier_id=inp["selected_supplier_id"],
                rfq_supplier_id=inp["rfq_supplier_id"])
    if case.get("expected_error") == "supplier_not_selected":
        with pytest.raises(RFQ.SupplierNotSelected):
            RFQ.render(**args)
        return
    out = RFQ.render(**args)
    if case["expected"].get("rfq", "x") is None:
        assert out is None
        return
    assert out["subject"] == case["expected"]["subject"]
    assert out["body"] == case["expected"]["body"]


def test_topsis_and_sensitivity_smoke() -> None:
    cands = [RNK.Candidate("A", 10, 30, 0.9), RNK.Candidate("B", 12, 20, 0.95), RNK.Candidate("C", 15, 25, 0.8)]
    t = RNK.rank_topsis(cands, {"price": 1 / 3, "lead_time": 1 / 3, "on_time_rate": 1 / 3})
    assert [i for i, _ in t][0] == "B" and all(0 <= v <= 1 for _, v in t)
    sens = RNK.sensitivity(cands, step=0.1)
    assert sens["n_weight_sets"] == 66 and abs(sum(sens["first_place_share"].values()) - 1) < 1e-9
