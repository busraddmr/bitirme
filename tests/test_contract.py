"""Veri sözleşmesi (Pydantic) uçtan uca: ara rapor örneği (100 kutu talep, 40 stok → 60),
iki kalemli kısmi öneri, yönetici onayı ve otomatik sipariş yasağı."""
from __future__ import annotations

import sys
from datetime import date, datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from tedariq.schemas import (  # noqa: E402
    ApprovalAssessment,
    ExplanationItem,
    ExtractedItem,
    HumanDecision,
    ItemDecision,
    ItemRecommendation,
    MatchCandidate,
    MatchResult,
    NeedAnalysisResult,
    Recommendation,
    RecordRef,
    RFQDraft,
    SupplierMetrics,
    SupplierRankingResult,
    SupplierScore,
    SupplierWeights,
    check_decision_against,
)

RID = "REQ-0001"


def _item_ok(item_no: int = 1, tier: str = "standard", triggers: list[str] | None = None) -> ItemRecommendation:
    ex = ExtractedItem(item_no=item_no, product_text="A4 fotokopi kâğıdı", quantity=100, unit="box",
                       due_date=date(2026, 12, 18))
    match = MatchResult(request_id=RID, item_no=item_no, produced_by="lexical_baseline", method_version="v0",
                        query_text="a4 fotokopi kağıdı", threshold=0.5, status="matched",
                        candidates=[MatchCandidate(product_id="BRO-P00001", product_name="copy paper letter", score=0.82)],
                        selected_product_id="BRO-P00001")
    need = NeedAnalysisResult(request_id=RID, item_no=item_no, rule_version="need_v1", product_id="BRO-P00001",
                              unit="box", requested_qty=100, available_qty=40,
                              inventory_ref=RecordRef(table="inventory", record_id="INV-BRO-P00001-MAIN-20261201",
                                                      field="available_qty", value=40),
                              inventory_is_synthetic=True, net_need=60)
    m1 = SupplierMetrics(supplier_id="BRO-S0001", n_orders=12, mean_unit_price=2.5, n_delivery_records=0,
                         evidence=[RecordRef(table="purchase_history", record_id="BRO-L-1-1")])
    m2 = SupplierMetrics(supplier_id="BRO-S0002", n_orders=4, mean_unit_price=3.0, n_delivery_records=0,
                         evidence=[RecordRef(table="purchase_history", record_id="BRO-L-2-1")])
    ranking = SupplierRankingResult(
        request_id=RID, item_no=item_no, rule_version="rank_v1", product_id="BRO-P00001",
        weights=SupplierWeights(price=0.5, lead_time=0.2, on_time_rate=0.3),
        ranked=[SupplierScore(rank=1, supplier_id="BRO-S0001", total_score=1.0, component_scores={"price": 1.0},
                              missing_criteria=["lead_time", "on_time_rate"], metrics=m1),
                SupplierScore(rank=2, supplier_id="BRO-S0002", total_score=0.0, component_scores={"price": 0.0},
                              missing_criteria=["lead_time", "on_time_rate"], metrics=m2)],
        baseline_cheapest_supplier_id="BRO-S0001")
    approval = ApprovalAssessment(rule_version="approval_v1", estimated_amount=150.0,
                                  triggers=triggers if triggers is not None else ["synthetic_stock_used"], tier=tier)
    expl = [ExplanationItem(text="Stokta 40 kutu var; 100 kutu talep için net ihtiyaç 60 kutudur.",
                            refs=[need.inventory_ref], uses_synthetic_data=True)]
    return ItemRecommendation(item_no=item_no, status="recommendation", message="Öneri hazır", extraction=ex,
                              match=match, need=need, ranking=ranking, approval=approval,
                              risk_flags=["synthetic_stock_used", "missing_delivery_criteria"], explanation=expl)


def _item_missing(item_no: int) -> ItemRecommendation:
    ex = ExtractedItem(item_no=item_no, product_text="toner", quantity=None, unit="cartridge",
                       due_date=date(2026, 12, 18), missing_fields=["quantity"])
    return ItemRecommendation(item_no=item_no, status="missing_info", message="Miktar belirtilmemiş", extraction=ex)


def test_interim_report_example_end_to_end() -> None:
    rec = Recommendation(request_id=RID, items=[_item_ok()], created_at=datetime(2026, 12, 11, 10, 0))
    assert rec.items[0].need.net_need == 60
    assert rec.overall_status == "all_recommended"
    assert rec.approval_tier == "standard"
    assert rec.auto_order is False and rec.requires_human_approval is True
    assert ("inventory", "INV-BRO-P00001-MAIN-20261201") in {r.key() for r in rec.all_refs}


def test_two_items_one_missing_is_partial() -> None:
    rec = Recommendation(request_id=RID, items=[_item_ok(1), _item_missing(2)], created_at=datetime(2026, 12, 11))
    assert rec.overall_status == "partial"


def test_manager_required_item_rejected_for_buyer() -> None:
    rec = Recommendation(request_id=RID, items=[_item_ok(tier="manager_required", triggers=["amount_over_limit"])],
                         created_at=datetime(2026, 12, 11))
    rfq = RFQDraft(request_id=RID, item_no=1, template_version="rfq_tr_v1", supplier_id="BRO-S0001",
                   product_id="BRO-P00001", quantity=60, unit="box", subject="Teklif Talebi", body="...",
                   refs=[RecordRef(table="products", record_id="BRO-P00001"),
                         RecordRef(table="suppliers", record_id="BRO-S0001")])
    dec = HumanDecision(request_id=RID, reviewer="RC", reviewer_role="buyer", decided_at=datetime(2026, 12, 11, 11),
                        items=[ItemDecision(item_no=1, decision="accepted", chosen_supplier_id="BRO-S0001", rfq_draft=rfq)])
    with pytest.raises(ValueError, match="yönetici"):
        check_decision_against(rec, dec)
    ok = dec.model_copy(update={"reviewer_role": "manager"})
    check_decision_against(rec, ok)


def test_auto_order_and_sent_rfq_are_rejected() -> None:
    with pytest.raises(ValidationError):
        Recommendation(request_id=RID, items=[_item_ok()], created_at=datetime(2026, 12, 11), auto_order=True)
    with pytest.raises(ValidationError):
        RFQDraft(request_id=RID, item_no=1, template_version="rfq_tr_v1", supplier_id="S", product_id="P",
                 quantity=1, unit="box", subject="x", body="y", sent=True,
                 refs=[RecordRef(table="products", record_id="P"), RecordRef(table="suppliers", record_id="S")])
    with pytest.raises(ValidationError):
        HumanDecision(request_id=RID, reviewer="RC", reviewer_role="buyer", decided_at=datetime(2026, 12, 11),
                      items=[ItemDecision(item_no=1, decision="rejected")], order_created=True)
