"""
Komut satırı: bir talebi uçtan uca çalıştırır ve öneriyi gerekçeleriyle yazdırır.

    python -m tedariq "20 kutu A4 fotokopi kâğıdı lazım, cuma gününe kadar"
    python -m tedariq "500 kutu HIV test kiti, ay sonuna kadar" --domain usaid_health
    python -m tedariq "..." --json            # sözleşme nesnesini JSON olarak verir
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime
from typing import Optional

from tedariq.pipeline import TedarIQ, make_request
from tedariq.schemas import ItemRecommendation, PipelineStatus, Recommendation

STATUS_TR = {
    PipelineStatus.recommendation: "ÖNERİ",
    PipelineStatus.missing_info: "EKSİK BİLGİ",
    PipelineStatus.not_in_catalog: "KATALOGDA YOK",
    PipelineStatus.needs_clarification: "AÇIKLAMA GEREKLİ",
    PipelineStatus.no_purchase_needed: "SATIN ALMA GEREKMİYOR",
    PipelineStatus.insufficient_data: "VERİ YETERSİZ",
}


def _fmt(x: Optional[float]) -> str:
    return "-" if x is None else (f"{x:g}" if abs(x) >= 0.01 else f"{x:.4f}")


def render_item(it: ItemRecommendation) -> str:
    ex = it.extraction
    lines = [f"\n── Kalem {it.item_no}: {STATUS_TR[it.status]} ──", f"  {it.message}",
             f"  Çıkarılan: ürün={ex.product_text!r} miktar={_fmt(ex.quantity)} birim={ex.unit} "
             f"teslim={ex.due_date or '-'}"]
    if it.match and it.match.candidates:
        lines.append("  Katalog adayları:")
        for c in it.match.candidates[:3]:
            mark = "→" if c.product_id == it.match.selected_product_id else " "
            lines.append(f"   {mark} {c.score:.3f}  {c.product_name[:70]}")
    if it.need:
        lines.append(f"  Stok: kullanılabilir {_fmt(it.need.available_qty)} {it.need.unit}, net ihtiyaç "
                     f"{_fmt(it.need.net_need)}{' (sentetik stok)' if it.need.inventory_is_synthetic else ''}")
    if it.ranking:
        lines.append("  Tedarikçi sıralaması:")
        for s in it.ranking.ranked[:5]:
            comp = ", ".join(f"{k}={v:.2f}" for k, v in s.component_scores.items())
            lines.append(f"   #{s.rank} {s.supplier_id[:45]:45s} puan={s.total_score:.3f} ({comp})")
    if it.approval:
        lines.append(f"  Onay: {it.approval.tier} {it.approval.triggers}")
    if it.risk_flags:
        lines.append(f"  Bayraklar: {[f.value for f in it.risk_flags]}")
    if it.explanation:
        lines.append("  Gerekçe:")
        for e in it.explanation:
            refs = ", ".join(f"{r.table}:{r.record_id}" for r in e.refs[:3])
            lines.append(f"   • {e.text}\n     [dayanak: {refs}{' …' if len(e.refs) > 3 else ''}]")
    return "\n".join(lines)


def render(rec: Recommendation) -> str:
    head = (f"TedarIQ önerisi {rec.request_id} – genel durum: {rec.overall_status}; "
            f"onay seviyesi: {rec.approval_tier or '-'}; sistem sipariş vermez (insan onayı gerekli).")
    return head + "".join(render_item(i) for i in rec.items)


def main(argv: Optional[list[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="tedariq", description="Serbest metin satın alma talebinden gerekçeli öneri.")
    ap.add_argument("text", help="talep metni")
    ap.add_argument("--domain", default="br_office", choices=["br_office", "usaid_health"],
                    help="katalog alanı (varsayılan: br_office)")
    ap.add_argument("--date", help="talebin alındığı an, ör. 2026-12-11T10:00 (göreli tarihler buna göre çözülür)")
    ap.add_argument("--json", action="store_true", help="sözleşme nesnesini JSON olarak yazdır")
    a = ap.parse_args(argv)
    when = datetime.fromisoformat(a.date) if a.date else None
    app = TedarIQ.open()
    try:
        rec = app.run(make_request(a.text, a.domain, received_at=when))
    finally:
        app.repo.close()
    print(rec.model_dump_json(indent=2) if a.json else render(rec))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
