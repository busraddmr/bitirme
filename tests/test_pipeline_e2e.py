"""
Uçtan uca akış testi: etiketli test taleplerinin hepsi pipeline'dan geçirilir ve
durum, seçilen ürün ve net ihtiyaç altın etiketlerle karşılaştırılır.
Ayrıca öneri üreten her kalemin açıklamasının dayanaklı olduğu denetlenir (FOG1).

Not: test metinleri şu an şablonla üretilmiş taslaklardır (text_status=draft); bu test
akışın tutarlılığını sınar, gerçek kullanıcı metinlerindeki başarıyı değil.
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tedariq.pipeline import PipelineConfig, TedarIQ, make_request  # noqa: E402
from tedariq.schemas import LabeledRequest, PipelineStatus, RequestInput  # noqa: E402

DB = ROOT / "data" / "processed" / "tedariq.db"
REQS = ROOT / "data" / "processed" / "test_requests.jsonl"
pytestmark = pytest.mark.skipif(not (DB.exists() and REQS.exists()), reason="veritabanı/test seti yok (run_all.py)")


@pytest.fixture(scope="module")
def app():
    a = TedarIQ.open(ROOT)
    yield a
    a.repo.close()


@pytest.fixture(scope="module")
def results(app):
    out = []
    for line in REQS.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        lr = LabeledRequest.model_validate_json(line)
        rec = app.run(RequestInput(request_id=lr.request_id, domain=lr.domain, raw_text=lr.raw_text,
                                   received_at=lr.received_at))
        out.append((lr, rec))
    return out


def test_item_counts_match(results):
    assert all(len(rec.items) == len(lr.items) for lr, rec in results)


def test_status_product_and_net_need_match_gold(results):
    bad = []
    for lr, rec in results:
        for g, it in zip(lr.items, rec.items):
            if it.status.value != g.gold_expected_outcome:
                bad.append((lr.request_id, g.item_no, "status", g.gold_expected_outcome, it.status.value))
            if g.gold_product_id and it.match and it.match.selected_product_id not in (None, g.gold_product_id):
                bad.append((lr.request_id, g.item_no, "product", g.gold_product_id, it.match.selected_product_id))
            if g.gold_net_need is not None and it.need is not None and abs(it.need.net_need - g.gold_net_need) > 1e-9:
                bad.append((lr.request_id, g.item_no, "net_need", g.gold_net_need, it.need.net_need))
    assert not bad, bad


def test_every_recommendation_is_explained_with_refs(results):
    n = 0
    for _, rec in results:
        for it in rec.items:
            if it.status == PipelineStatus.recommendation:
                n += 1
                assert it.explanation and all(e.refs for e in it.explanation)
                assert any(e.uses_synthetic_data for e in it.explanation) == it.need.inventory_is_synthetic
    assert n > 0


def test_ranking_uses_wilson_lower_bound_where_delivery_data_exists(results):
    seen = False
    for _, rec in results:
        for it in rec.items:
            if it.ranking:
                assert it.ranking.on_time_measure == "wilson_lb"
                for s in it.ranking.ranked:
                    m = s.metrics
                    if m.n_delivery_records:
                        seen = True
                        assert m.on_time_rate_wilson_lb is not None and m.on_time_rate_wilson_lb <= m.on_time_rate
    assert seen, "teslim verili (USAID) en az bir öneri beklenirdi"


def test_system_never_orders(results):
    assert all(rec.requires_human_approval and not rec.auto_order for _, rec in results)


def test_run_is_deterministic(app):
    req = make_request("2 kutu zımba teli, cuma gününe kadar", received_at=datetime(2026, 12, 11, 10))
    assert app.run(req).model_dump_json() == app.run(req).model_dump_json()


def test_config_weights_sum_to_one():
    cfg = PipelineConfig.from_files(ROOT)
    assert abs(sum(cfg.ranking_weights.values()) - 1.0) < 1e-9
