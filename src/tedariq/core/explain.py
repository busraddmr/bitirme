"""
Açıklama üretimi (FOG1) – sabit cümle kalıpları, dil modeli yok.

Her cümle, dayandığı veritabanı kayıtlarına (RecordRef) bağlanır; dayanaksız cümle üretilmez.
Girdi olarak yalnız önceki adımların sözleşme nesnelerini alır; veritabanına dokunmaz.
"""
from __future__ import annotations

from typing import Optional

from tedariq.schemas import (ApprovalAssessment, ExplanationItem, MatchResult, NeedAnalysisResult, RecordRef,
                             SupplierRankingResult)

RULE_VERSION = "explain_tr_v1"
MAX_REFS_PER_SENTENCE = 5      # okunabilirlik için; sayılar her zaman tam kayıt sayısıyla yazılır

CRITERION_TR = {"price": "fiyat", "lead_time": "teslim süresi", "on_time_rate": "zamanında teslim"}
TRIGGER_TR = {
    "amount_over_limit": "tahmini tutar onay limitini aşıyor",
    "low_supplier_history": "önerilen tedarikçinin teslim kaydı az",
    "single_supplier": "karşılaştırılabilir tek tedarikçi var",
    "synthetic_stock_used": "stok verisi sentetik (bilgi amaçlı)",
    "policy_not_configured": "kurum onay politikası (limitler) tanımlanmamış",
}


def _num(x: Optional[float], nd: int = 2) -> str:
    if x is None:
        return "yok"
    if float(x).is_integer():
        return f"{int(x)}"
    return f"{x:.{nd}f}".replace(".", ",")


def explain_match(m: MatchResult) -> list[ExplanationItem]:
    if m.status != "matched" or m.selected_product_id is None:
        return []
    top = m.candidates[0]
    second = m.candidates[1].score if len(m.candidates) > 1 else None
    gap = f"; ikinci adayın puanı {_num(second, 3)}" if second is not None else ""
    return [ExplanationItem(
        text=(f"Talep '{m.query_text}' katalogdaki '{top.product_name}' ürünüyle eşleşti "
              f"(benzerlik {_num(top.score, 3)}, eşik {_num(m.threshold, 2)}{gap})."),
        refs=[RecordRef(table="products", record_id=m.selected_product_id, field="name_norm", value=top.product_name)])]


def explain_need(n: NeedAnalysisResult) -> list[ExplanationItem]:
    src = "sentetik stok kaydına" if n.inventory_is_synthetic else "stok kaydına"
    return [ExplanationItem(
        text=(f"Net ihtiyaç = talep {_num(n.requested_qty)} − kullanılabilir stok {_num(n.available_qty)} "
              f"= {_num(n.net_need)} {n.unit} ({src} göre)."),
        refs=[n.inventory_ref], uses_synthetic_data=n.inventory_is_synthetic)]


def explain_ranking(r: SupplierRankingResult) -> list[ExplanationItem]:
    if not r.ranked:
        return []
    out: list[ExplanationItem] = []
    w = r.weights.model_dump()
    used = {k: v for k, v in w.items() if v > 0}
    first = r.ranked[0]
    missing = sorted(set(first.missing_criteria))
    measure = "Wilson alt sınırı" if r.on_time_measure == "wilson_lb" else "ham oran"
    wtxt = ", ".join(f"{CRITERION_TR[k]} %{_num(v * 100, 0)}" for k, v in used.items())
    m = first.metrics
    parts = [f"ortalama birim fiyat {_num(m.mean_unit_price)}"]
    if m.mean_lead_time_days is not None:
        parts.append(f"ortalama teslim süresi {_num(m.mean_lead_time_days, 1)} gün")
    if m.n_delivery_records:
        lb = f", Wilson alt sınırı {_num(m.on_time_rate_wilson_lb, 3)}" if m.on_time_rate_wilson_lb is not None else ""
        parts.append(f"zamanında teslim {m.n_not_late}/{m.n_delivery_records}{lb}")
    out.append(ExplanationItem(
        text=(f"1. sıradaki tedarikçi {first.supplier_id}: toplam puan {_num(first.total_score, 3)} "
              f"({'; '.join(parts)}; {m.n_orders} geçmiş sipariş kalemi). Ağırlıklar: {wtxt}; "
              f"zamanında teslim ölçüsü: {measure}."),
        refs=m.evidence[:MAX_REFS_PER_SENTENCE]))
    if missing:
        out.append(ExplanationItem(
            text=("Bu veri kaynağında şu ölçütler yok ve sıralamaya katılmadı: "
                  + ", ".join(CRITERION_TR[c] for c in missing)
                  + ". Sıralama yalnız mevcut ölçütlere dayanıyor; ağırlıklar bunlara yeniden ölçeklendi."),
            refs=m.evidence[:1]))
    if len(r.ranked) == 1:
        out.append(ExplanationItem(
            text="Bu ürün için sıralanabilir tek tedarikçi var; puan bir karşılaştırma sonucu değildir.",
            refs=m.evidence[:1]))
    else:
        second = r.ranked[1]
        out.append(ExplanationItem(
            text=(f"2. sıradaki {second.supplier_id} toplam puanı {_num(second.total_score, 3)} "
                  f"(fark {_num(first.total_score - second.total_score, 3)})."),
            refs=second.metrics.evidence[:MAX_REFS_PER_SENTENCE]))
    return out


def explain_approval(a: ApprovalAssessment, ranking: SupplierRankingResult) -> list[ExplanationItem]:
    ref = ranking.ranked[0].metrics.evidence[:1]
    if not a.triggers:
        return [ExplanationItem(text="Onay seviyesi: standart (yönetici onayı tetikleyicisi yok).", refs=ref)]
    reasons = "; ".join(TRIGGER_TR[t] for t in a.triggers)
    tier = "yönetici onayı gerekli" if a.tier == "manager_required" else "standart"
    amount = f" Tahmini tutar {_num(a.estimated_amount)} {a.currency}." if a.estimated_amount is not None else ""
    return [ExplanationItem(text=f"Onay seviyesi: {tier} ({reasons}).{amount}", refs=ref,
                            uses_synthetic_data="synthetic_stock_used" in a.triggers)]


def explain_recommendation(match: MatchResult, need: NeedAnalysisResult, ranking: SupplierRankingResult,
                           approval: ApprovalAssessment) -> list[ExplanationItem]:
    return (explain_match(match) + explain_need(need) + explain_ranking(ranking)
            + explain_approval(approval, ranking))
