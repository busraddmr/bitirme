"""
TedarIQ – Aşama H: Elle hesaplanmış birim test senaryoları (scripts/07_make_unit_fixtures.py)

Modül kodu yazılmaz; yalnız senaryolar ve beklenen sonuçlar tests/fixtures/*.yaml dosyalarına
yazılır. Her vakada hesap satırı açıkça yer alır. Rapor: reports/08_unit_scenarios/.
Onay limitleri ÖRNEK PARAMETREDİR, kurum politikası değildir.
"""
from __future__ import annotations

import math
import string
import sys
from pathlib import Path
from typing import Any, Optional

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from tedariq.io_utils import format_tr_number, load_yaml, write_latex_table  # noqa: E402

FIX = ROOT / "tests" / "fixtures"
EXAMPLE_NOTE = "Limitler örnek değerdir, kurum politikası değildir."


def fmt(x: float) -> str:
    """Hesap satırlarında kısa sayı yazımı."""
    if x is None:
        return "—"
    return f"{x:.0f}" if float(x).is_integer() else f"{x:.4f}".rstrip("0").rstrip(".")


# ---------------------------------------------------------------- ihtiyaç
def need_cases() -> list[dict[str, Any]]:
    raw = [
        ("N01", "Stok sıfır", 100, "box", 0, 0, "box"),
        ("N02", "Stok talepten az (ara rapor örneği)", 100, "box", 40, 0, "box"),
        ("N03", "Stok talebe eşit", 100, "box", 100, 0, "box"),
        ("N04", "Stok talepten fazla", 100, "box", 150, 0, "box"),
        ("N05", "Rezerve stok var", 100, "box", 80, 30, "box"),
        ("N06", "Ondalıklı miktar", 2.5, "ream", 1.0, 0, "ream"),
        ("N07", "Tüm stok rezerve", 10, "each", 25, 25, "each"),
        ("N08", "Büyük miktar (USAID)", 4700, "pack", 2350, 0, "pack"),
        ("N09", "Bir birim eksik", 12, "each", 11, 0, "each"),
    ]
    cases = []
    for cid, desc, req, unit, on_hand, reserved, inv_unit in raw:
        avail = on_hand - reserved
        net = max(0.0, req - avail)
        cases.append({
            "id": cid, "description": desc, "requested_qty": req, "unit": unit,
            "inventory": {"on_hand_qty": on_hand, "reserved_qty": reserved, "unit": inv_unit},
            "expected_available_qty": avail, "expected_net_need": net,
            "expected_status": "purchase_required" if net > 0 else "no_purchase_needed",
            "calculation": f"available = {fmt(on_hand)} − {fmt(reserved)} = {fmt(avail)}; "
                           f"net_need = max(0, {fmt(req)} − {fmt(avail)}) = {fmt(net)}",
        })
    cases.append({
        "id": "N10", "description": "Birim uyuşmazlığı (talep kutu, stok adet)", "requested_qty": 10, "unit": "box",
        "inventory": {"on_hand_qty": 50, "reserved_qty": 0, "unit": "each"},
        "expected_error": "unit_mismatch",
        "calculation": "Birimler farklı (box ≠ each); dönüşüm katsayısı tanımlı değil → hesap yapılmaz, hata beklenir",
    })
    cases.append({
        "id": "N11", "description": "Stok kaydı yok", "requested_qty": 5, "unit": "each", "inventory": None,
        "expected_status": "no_stock_record",
        "calculation": "Ürünün stok kaydı yok → net ihtiyaç hesaplanmaz; durum no_stock_record "
                       "(FG5'teki insufficient_data ile aynı şey değildir)",
    })
    return cases


# ---------------------------------------------------------------- sıralama
CRITERIA = ("price", "lead_time", "on_time_rate")
LOWER_BETTER = {"price": True, "lead_time": True, "on_time_rate": False}


def rank(suppliers: list[dict[str, Any]], weights: dict[str, float]) -> dict[str, Any]:
    total_w = sum(weights.values())
    if abs(total_w - 1.0) > 1e-6:
        return {"expected_error": "weights_must_sum_to_one", "calculation": f"Σ ağırlık = {fmt(total_w)} ≠ 1"}
    excluded = [{"supplier_id": s["id"], "reason": s["exclusion_reason"]} for s in suppliers if not s.get("include_in_ranking", True)]
    cand = [s for s in suppliers if s.get("include_in_ranking", True)]
    missing = [c for c in CRITERIA if all(s.get(c) is None for s in cand)]
    active = [c for c in CRITERIA if c not in missing and weights[c] > 0]
    w_sum = sum(weights[c] for c in active)
    eff = {c: weights[c] / w_sum for c in active}
    lines = []
    if missing:
        lines.append("Eksik ölçüt: " + ", ".join(missing) + "; kalan ağırlıklar oransal ölçeklendi: "
                     + ", ".join(f"{c} = {fmt(weights[c])}/{fmt(w_sum)} = {fmt(round(eff[c], 4))}" for c in active))
    scores: dict[str, dict[str, float]] = {s["id"]: {} for s in cand}
    for c in active:
        vals = [s[c] for s in cand]
        lo, hi = min(vals), max(vals)
        for s in cand:
            if hi == lo:
                sc = 1.0
            elif LOWER_BETTER[c]:
                sc = (hi - s[c]) / (hi - lo)
            else:
                sc = (s[c] - lo) / (hi - lo)
            scores[s["id"]][c] = round(sc, 4)
        lines.append(f"{c}: min = {fmt(lo)}, max = {fmt(hi)} → "
                     + ", ".join(f"{s['id']} = {fmt(scores[s['id']][c])}" for s in cand))
    totals = {sid: round(sum(eff[c] * scores[sid][c] for c in active), 4) for sid in scores}
    for sid in scores:
        lines.append(f"toplam({sid}) = " + " + ".join(f"{fmt(round(eff[c], 4))}×{fmt(scores[sid][c])}" for c in active)
                     + f" = {fmt(totals[sid])}")
    price = {s["id"]: (s["price"] if s.get("price") is not None else math.inf) for s in cand}
    order = sorted(scores, key=lambda sid: (-totals[sid], price[sid], sid))
    return {
        "expected_scores": scores, "expected_totals": totals, "expected_order": order,
        "expected_missing_criteria": missing, "expected_excluded": excluded,
        "effective_weights": {c: round(eff[c], 4) for c in active}, "calculation": lines,
    }


def ranking_cases() -> list[dict[str, Any]]:
    base = [
        {"id": "A", "price": 10.0, "lead_time": 30.0, "on_time_rate": 0.90},
        {"id": "B", "price": 12.0, "lead_time": 20.0, "on_time_rate": 0.95},
        {"id": "C", "price": 15.0, "lead_time": 25.0, "on_time_rate": 0.80},
    ]
    third = round(1 / 3, 7)
    defs = [
        ("R01", "Eşit ağırlık", base, {"price": third, "lead_time": third, "on_time_rate": round(1 - 2 * third, 7)}),
        ("R02", "Yalnız fiyat (en ucuz tedarikçi taban çizgisi)", base, {"price": 1.0, "lead_time": 0.0, "on_time_rate": 0.0}),
        ("R03", "Ucuz ama geç teslim eden tedarikçi geriye düşer (H5)",
         [{"id": "A", "price": 10.0, "lead_time": 40.0, "on_time_rate": 0.60},
          {"id": "B", "price": 11.0, "lead_time": 30.0, "on_time_rate": 0.95}],
         {"price": 0.4, "lead_time": 0.3, "on_time_rate": 0.3}),
        ("R04", "Eşitlik bozma: toplam eşit → düşük fiyat",
         [{"id": "B", "price": 20.0, "lead_time": 20.0, "on_time_rate": 0.9},
          {"id": "A", "price": 10.0, "lead_time": 40.0, "on_time_rate": 0.9}],
         {"price": 0.5, "lead_time": 0.5, "on_time_rate": 0.0}),
        ("R05", "Teslim ölçütleri tüm adaylarda eksik (Baton Rouge)",
         [{"id": "A", "price": 4.5, "lead_time": None, "on_time_rate": None},
          {"id": "B", "price": 3.0, "lead_time": None, "on_time_rate": None},
          {"id": "C", "price": 6.0, "lead_time": None, "on_time_rate": None}],
         {"price": 0.5, "lead_time": 0.2, "on_time_rate": 0.3}),
        ("R06", "Dağıtım merkezi sıralamaya alınmaz",
         base[:2] + [{"id": "DC", "price": 8.0, "lead_time": 15.0, "on_time_rate": 0.99,
                      "include_in_ranking": False, "exclusion_reason": "distribution_center"}],
         {"price": 0.4, "lead_time": 0.3, "on_time_rate": 0.3}),
        ("R07", "Ağırlık toplamı 1 değil → hata", base, {"price": 0.5, "lead_time": 0.3, "on_time_rate": 0.3}),
        ("R08", "Dört tedarikçi, fiyat ağırlıklı",
         [{"id": "A", "price": 2.0, "lead_time": 60.0, "on_time_rate": 0.70},
          {"id": "B", "price": 2.5, "lead_time": 45.0, "on_time_rate": 0.85},
          {"id": "C", "price": 3.0, "lead_time": 30.0, "on_time_rate": 0.95},
          {"id": "D", "price": 2.2, "lead_time": 50.0, "on_time_rate": 0.90}],
         {"price": 0.5, "lead_time": 0.2, "on_time_rate": 0.3}),
    ]
    rule = ("min-max: küçük iyi (max−x)/(max−min), büyük iyi (x−min)/(max−min), max = min ise 1; "
            "toplam = Σ ağırlık × skor; eşitlikte düşük fiyat, sonra supplier_id")
    out = []
    for cid, desc, sups, w in defs:
        out.append({"id": cid, "description": desc, "rule": rule, "weights": w, "suppliers": sups, **rank(sups, w)})
    return out


# ---------------------------------------------------------------- Wilson
def wilson(k: int, n: int, z: float = 1.96) -> Optional[float]:
    if n <= 0:
        return None
    p = k / n
    den = 1 + z * z / n
    cen = p + z * z / (2 * n)
    mar = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return round(max(0.0, (cen - mar) / den), 3)


def wilson_cases() -> list[dict[str, Any]]:
    out = []
    for cid, k, n in [("W01", 2, 2), ("W02", 95, 100), ("W03", 0, 5), ("W04", 0, 0), ("W05", 9, 10)]:
        lb = wilson(k, n)
        if n:
            calc = (f"p = {k}/{n} = {fmt(round(k / n, 4))}; z = 1,96; "
                    f"LB = (p + z²/2n − z√(p(1−p)/n + z²/4n²)) / (1 + z²/n) = {lb}")
        else:
            calc = "n = 0 → oran tanımsız, alt sınır None"
        out.append({"id": cid, "n_not_late": k, "n_delivery_records": n, "z": 1.96,
                    "expected_raw_rate": round(k / n, 3) if n else None, "expected_wilson_lb": lb, "calculation": calc})
    out.append({
        "id": "W06", "description": "Az kayıtlı tedarikçi ham oranla öne geçer, Wilson alt sınırıyla geriye düşer",
        "suppliers": [{"id": "X", "n_not_late": 2, "n_delivery_records": 2},
                      {"id": "Y", "n_not_late": 95, "n_delivery_records": 100}],
        "expected_order_by_raw_rate": ["X", "Y"], "expected_order_by_wilson_lb": ["Y", "X"],
        "calculation": f"ham: X = 1,000 > Y = 0,950; Wilson: X = {wilson(2, 2)} < Y = {wilson(95, 100)}",
    })
    return out


# ---------------------------------------------------------------- onay
def approval(net: float, price: float, policy: dict[str, Any], records: int, n_rankable: int, synthetic: bool) -> dict[str, Any]:
    amount = round(net * price, 2)
    trig = []
    calc = [f"tutar = {fmt(net)} × {fmt(price)} = {fmt(amount)}"]
    if policy["amount_limit"] is None or policy["min_delivery_records"] is None:
        trig.append("policy_not_configured")
        calc.append("limitlerden en az biri tanımsız → policy_not_configured")
    if policy["amount_limit"] is not None and amount > policy["amount_limit"]:
        trig.append("amount_over_limit")
    if policy["amount_limit"] is not None:
        calc.append(f"{fmt(amount)} {'>' if amount > policy['amount_limit'] else '≤'} {fmt(policy['amount_limit'])}")
    if policy["min_delivery_records"] is not None and records < policy["min_delivery_records"]:
        trig.append("low_supplier_history")
        calc.append(f"teslim kaydı {records} < {policy['min_delivery_records']}")
    if n_rankable == 1:
        trig.append("single_supplier")
        calc.append("sıralanabilir tek tedarikçi")
    if synthetic:
        trig.append("synthetic_stock_used")
        calc.append("sentetik stok kullanıldı (bilgi bayrağı, yönetici onayı gerektirmez)")
    tier = "manager_required" if set(trig) - {"synthetic_stock_used"} else "standard"
    return {"expected_amount": amount, "expected_triggers": trig, "expected_tier": tier, "calculation": calc}


def approval_cases() -> list[dict[str, Any]]:
    pol = {"amount_limit": 500.0, "currency": "USD", "min_delivery_records": 5, "wilson_z": 1.96}
    defs = [
        ("P01", "Limit altı, gerçek stok", 60, 2.5, pol, 20, 3, False),
        ("P02", "Limit üstü", 300, 2.5, pol, 20, 3, False),
        ("P03", "Limite tam eşit (aşmaz)", 200, 2.5, pol, 20, 3, False),
        ("P04", "Teslim kaydı az tedarikçi", 60, 2.5, pol, 2, 3, False),
        ("P05", "Tutar limiti tanımsız", 60, 2.5, {**pol, "amount_limit": None}, 20, 3, False),
        ("P06", "Yalnız sentetik stok bayrağı", 60, 2.5, pol, 20, 3, True),
        ("P07", "Tek sıralanabilir tedarikçi", 60, 2.5, pol, 20, 1, False),
        ("P08", "Varsayılan config (iki limit de null)", 60, 2.5,
         {**pol, "amount_limit": None, "min_delivery_records": None}, 20, 3, True),
    ]
    out = []
    for cid, desc, net, price, p, rec, nr, syn in defs:
        out.append({"id": cid, "description": desc, "note": EXAMPLE_NOTE, "policy": p, "net_need": net,
                    "first_supplier_mean_unit_price": price, "first_supplier_delivery_records": rec,
                    "n_rankable_suppliers": nr, "synthetic_stock_used": syn,
                    **approval(net, price, p, rec, nr, syn)})
    return out


# ---------------------------------------------------------------- RFQ
def render_rfq(tpl: str, ctx: dict[str, Any]) -> tuple[str, str]:
    text = string.Template(tpl).substitute(ctx)
    subject_line, body = text.split("\n", 1)
    return subject_line.removeprefix("Konu: ").strip(), body.lstrip("\n")


def rfq_cases() -> list[dict[str, Any]]:
    tpl = (ROOT / "templates" / "rfq_tr_v1.txt").read_text(encoding="utf-8")
    ctx = {"request_id": "REQ-0001", "supplier_name": "Örnek Kırtasiye A.Ş.", "product_name": "A4 fotokopi kâğıdı 80 g",
           "quantity": "60", "unit": "kutu", "due_date": "2026-12-18",
           "refs": "products:BRO-P00001, suppliers:BRO-S0001, inventory:INV-BRO-P00001-MAIN-20261201, purchase_history:BRO-L-20000001-1"}
    subject, body = render_rfq(tpl, ctx)
    return [
        {"id": "Q01", "description": "Kabul edilen kalem için RFQ taslağı", "template_version": "rfq_tr_v1",
         "input": {**ctx, "decision": "accepted", "selected_supplier_id": "BRO-S0001", "rfq_supplier_id": "BRO-S0001",
                   "product_id": "BRO-P00001", "net_need": 60},
         "expected": {"subject": subject, "body": body, "sent": False, "status": "draft"}},
        {"id": "Q02", "description": "Reddedilen kalemde RFQ üretilmez", "template_version": "rfq_tr_v1",
         "input": {**ctx, "decision": "rejected", "selected_supplier_id": "BRO-S0001", "rfq_supplier_id": "BRO-S0001",
                   "product_id": "BRO-P00001", "net_need": 60},
         "expected": {"rfq": None}},
        {"id": "Q03", "description": "Seçilmeyen tedarikçiye RFQ reddedilir", "template_version": "rfq_tr_v1",
         "input": {**ctx, "decision": "accepted", "selected_supplier_id": "BRO-S0001", "rfq_supplier_id": "BRO-S0002",
                   "product_id": "BRO-P00001", "net_need": 60},
         "expected_error": "supplier_not_selected"},
    ]


def dump(name: str, data: Any) -> None:
    (FIX / name).write_text(
        f"# Aşama H – elle hesaplanmış vakalar ({name}). scripts/07_make_unit_fixtures.py ile üretildi.\n"
        + yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=200), encoding="utf-8")


def main() -> int:
    settings = load_yaml(ROOT / "config" / "settings.yaml")
    reports = ROOT / settings["paths"]["reports_dir"] / "08_unit_scenarios"
    reports.mkdir(parents=True, exist_ok=True)
    FIX.mkdir(parents=True, exist_ok=True)
    need, ranking, appr, wil, rfq = need_cases(), ranking_cases(), approval_cases(), wilson_cases(), rfq_cases()
    dump("need_cases.yaml", need)
    dump("ranking_cases.yaml", ranking)
    dump("approval_cases.yaml", appr)
    dump("wilson_cases.yaml", wil)
    dump("rfq_cases.yaml", rfq)

    write_latex_table(pd.DataFrame([{
        "Vaka": c["id"], "Durum": c["description"], "Talep": format_tr_number(c["requested_qty"]),
        "Stok / rezerve": (f"{format_tr_number(c['inventory']['on_hand_qty'])} / {format_tr_number(c['inventory']['reserved_qty'])}"
                           if c["inventory"] else "—"),
        "Beklenen": (format_tr_number(c["expected_net_need"]) if "expected_net_need" in c
                     else c.get("expected_status") or c.get("expected_error")),
    } for c in need]), reports / "tab_need_cases.tex", caption="İhtiyaç analizi birim test vakaları ve beklenen net ihtiyaç.",
        label="tab:need_cases", align="llrrl", footnote="Net ihtiyaç = max(0, talep − (eldeki − rezerve)).")

    rows = []
    for c in ranking:
        if c["id"] not in ("R01", "R03", "R05", "R06"):
            continue
        for sid, sc in c["expected_scores"].items():
            rows.append({"Vaka": c["id"], "Tedarikçi": sid,
                         "Fiyat": format_tr_number(sc.get("price"), 3) if "price" in sc else "—",
                         "Süre": format_tr_number(sc.get("lead_time"), 3) if "lead_time" in sc else "—",
                         "Zamanında": format_tr_number(sc.get("on_time_rate"), 3) if "on_time_rate" in sc else "—",
                         "Toplam": format_tr_number(c["expected_totals"][sid], 3),
                         "Sıra": c["expected_order"].index(sid) + 1})
    write_latex_table(pd.DataFrame(rows), reports / "tab_ranking_cases.tex",
                      caption="Tedarikçi sıralaması örnek vakaları: normalize ölçüt skorları ve ağırlıklı toplam.",
                      label="tab:ranking_cases", align="llrrrrr",
                      footnote="R01 eşit ağırlık; R03 ucuz ama geç teslim eden tedarikçi; R05 teslim ölçütleri eksik (ağırlık yeniden ölçeklenir); R06 dağıtım merkezi sıralama dışı.")

    write_latex_table(pd.DataFrame([{
        "Vaka": c["id"], "Durum": c["description"], "Tutar": format_tr_number(c["expected_amount"], 2),
        "Tetikleyiciler": ", ".join(c["expected_triggers"]) or "—",
        "Seviye": "yönetici" if c["expected_tier"] == "manager_required" else "standart"} for c in appr]),
        reports / "tab_approval_cases.tex", caption="Onay seviyesi birim test vakaları.", label="tab:approval_cases",
        align="llrll", footnote="Tutar = net ihtiyaç × birinci sıradaki tedarikçinin ortalama birim fiyatı. " + EXAMPLE_NOTE)

    write_latex_table(pd.DataFrame([{
        "Vaka": c["id"], "Zamanında / kayıt": f"{c['n_not_late']} / {c['n_delivery_records']}",
        "Ham oran": format_tr_number(c["expected_raw_rate"], 3) if c["expected_raw_rate"] is not None else "—",
        "Wilson alt sınırı": format_tr_number(c["expected_wilson_lb"], 3) if c["expected_wilson_lb"] is not None else "—"}
        for c in wil if "n_delivery_records" in c]),
        reports / "tab_wilson_cases.tex", caption="Zamanında teslim oranı için Wilson alt sınırı vakaları (z = 1,96).",
        label="tab:wilson_cases", align="lrrr",
        footnote=f"W06: ham orana göre 2/2 kayıtlı tedarikçi öndedir; Wilson alt sınırına göre 95/100 kayıtlı tedarikçi öne geçer.")

    q = rfq[0]["expected"]
    (reports / "rfq_example.tex").write_text(
        "% RFQ taslağı örneği (rfq_tr_v1 şablonu, Q01 vakası)\n\\begin{verbatim}\n"
        f"Konu: {q['subject']}\n\n{q['body'].rstrip()}\n\\end{{verbatim}}\n", encoding="utf-8")

    para = (
        "Karar adımlarının kodu Bitirme II'de yazılacağından, bu aşamada her adım için elle hesaplanmış birim test vakaları "
        f"hazırlanmıştır: ihtiyaç analizi için {len(need)}, tedarikçi sıralaması için {len(ranking)}, onay seviyesi için "
        f"{len(appr)}, Wilson alt sınırı için {len(wil)} ve teklif isteme taslağı için {len(rfq)} vaka. Her vakada girdi değerleri, "
        "ara hesaplar ve beklenen sonuç açıkça yazılmıştır; örneğin 100 kutu talep ve 40 kutu stok için net ihtiyaç "
        "$\\max(0, 100-40) = 60$ olarak verilmiştir. Sıralama vakaları ucuz ama geç teslim eden tedarikçinin geriye düştüğü durumu, "
        "teslim ölçütlerinin eksik olduğu Baton Rouge durumunu ve dağıtım merkezinin sıralama dışında kalmasını kapsamaktadır. "
        "Onay vakalarındaki tutar limitleri örnek parametredir; kurum politikası değildir ve limit tanımlanmadığında sistem "
        "güvenli tarafta kalarak yönetici onayı istemektedir. Vakaların kendi içindeki aritmetik tutarlılığı ve veri sözleşmesiyle "
        "uyumu otomatik testlerle denetlenmekte; modüllere karşı çalışacak testler iskelet olarak bırakılmıştır. Bu vakalar "
        "ihtiyaç analizi, tedarikçi karşılaştırması ve teklif taslağı gereksinimlerinin (FG4–FG6) ve aynı girdiyle aynı sonucun "
        "üretilmesi ilkesinin (FOG2) doğrulanma planını oluşturmaktadır.\n"
    )
    (reports / "paragraph.tex").write_text(para, encoding="utf-8")
    (reports / "notes.md").write_text(
        "# Aşama H – Birim test senaryoları notları\n\n"
        "- Komut: `.\\.venv\\Scripts\\python.exe scripts/07_make_unit_fixtures.py`\n"
        "- Fixture'lar: `tests/fixtures/{need,ranking,approval,wilson,rfq}_cases.yaml`\n"
        f"- Vaka sayıları: ihtiyaç {len(need)}, sıralama {len(ranking)}, onay {len(appr)}, Wilson {len(wil)}, RFQ {len(rfq)}\n"
        f"- {EXAMPLE_NOTE}\n", encoding="utf-8")
    print({"need": len(need), "ranking": len(ranking), "approval": len(appr), "wilson": len(wil), "rfq": len(rfq)})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
