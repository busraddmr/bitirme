"""Aşama J (v2) – Talep anlama ve katalog eşleştirme değerlendirmesi.

1) Bilgi çıkarma (rule_tr_v1): alan düzeyinde doğruluk (ürün, miktar, birim, tarih, eksik alan, bayrak).
2) Eşleştirme: BM25, karakter n-gram ve hibrit yöntem; Top-1, Recall@5, MRR.
   Hibrit ağırlıklar ve 'katalogda yok' eşiği YALNIZ dev bölümünde seçilir, sonuç test bölümünde raporlanır.
   İki koşul: (a) altın ürün metniyle (eşleştirmenin üst sınırı), (b) çıkarıcının bulduğu metinle (gerçek zincir).
3) Karar doğruluğu: matched / not_in_catalog / ambiguous_variant durumları beklenen sonuçla karşılaştırılır.
Çıktı: config/matching_tuned.yaml, reports/10_eval_nlp/
"""
from __future__ import annotations

import itertools
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tedariq.io_utils import format_tr_number, load_yaml, write_latex_table  # noqa: E402
from tedariq.nlp.extract import EXTRACTOR_VERSION, extract  # noqa: E402
from tedariq.nlp.match import METHOD_VERSION, CatalogIndex  # noqa: E402

TEST_DOMAINS = ("br_office", "usaid_health")


def load_requests() -> list[dict]:
    return [json.loads(l) for l in (ROOT / "data/processed/test_requests.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]


def build_indexes(conn: sqlite3.Connection, abbrev: dict) -> dict[str, CatalogIndex]:
    prods = pd.read_sql_query("SELECT product_id, domain, name_norm, base_unit FROM products ORDER BY product_id", conn)
    return {d: CatalogIndex(g.product_id.tolist(), g.name_norm.tolist(), abbrev, units=g.base_unit.tolist(),
                            already_normalized=True) for d, g in prods.groupby("domain") if d in TEST_DOMAINS}


def eval_extraction(reqs: list[dict]) -> tuple[pd.DataFrame, list[dict]]:
    rows, errors = [], []
    for r in reqs:
        got = extract(r["raw_text"], datetime.fromisoformat(r["received_at"]))
        gold = r["items"]
        rows.append({"split": r["split"], "field": "kalem_sayısı", "ok": len(got) == len(gold)})
        for g, it in zip(got, gold):
            chk = {
                "ürün": (g.product_text or None) == (it["gold_product_text"] or None),
                "miktar": g.quantity == it["gold_quantity"],
                "birim": g.unit == it["gold_unit"],
                "teslim_tarihi": (str(g.due_date) if g.due_date else None) == it["gold_due_date"],
                "eksik_alanlar": sorted(g.missing_fields) == sorted(m for m in it["gold_missing_fields"] if m != "variant"),
                "risk_bayrakları": sorted(g.risk_flags) == sorted(it["gold_risk_flags"]),
            }
            for k, v in chk.items():
                rows.append({"split": r["split"], "field": k, "ok": v})
                if not v:
                    errors.append({"request_id": r["request_id"], "item_no": it["item_no"], "field": k})
    return pd.DataFrame(rows), errors


def rank_of(cands, gold):
    ids = [c.product_id for c in cands]
    return ids.index(gold) + 1 if gold in ids else None


def match_items(reqs, idx, method, use_extracted, weights=None):
    out = []
    for r in reqs:
        ex = extract(r["raw_text"], datetime.fromisoformat(r["received_at"])) if use_extracted else None
        for j, it in enumerate(r["items"]):
            q = (ex[j].product_text if ex and j < len(ex) else None) if use_extracted else it["gold_product_text"]
            unit = (ex[j].unit if ex and j < len(ex) else None) if use_extracted else it["gold_unit"]
            if not q:
                continue
            ix = idx[r["domain"]]
            if weights is not None:
                ix.weights = weights
            c = ix.search(q, method, 10, unit=unit)
            out.append({"request_id": r["request_id"], "item_no": it["item_no"], "split": r["split"], "domain": r["domain"],
                        "outcome": it["gold_expected_outcome"], "variant": "variant" in it["gold_missing_fields"],
                        "gold": it["gold_product_id"], "query": q, "unit": unit,
                        "rank": rank_of(c, it["gold_product_id"]) if it["gold_product_id"] else None,
                        "top": c[0].score if c else 0.0})
    return pd.DataFrame(out)


def ir_metrics(d: pd.DataFrame) -> dict:
    g = d[d["gold"].notna() & ~d["variant"]]
    if g.empty:
        return {"n": 0, "top1": np.nan, "r5": np.nan, "mrr": np.nan}
    return {"n": len(g), "top1": float((g["rank"] == 1).mean()), "r5": float((g["rank"] <= 5).mean()),
            "mrr": float((1 / g["rank"]).fillna(0).mean())}


def tuning_set(conn, reqs, settings, n_per_domain: int = 300) -> list[dict]:
    """Ayar kümesi: test setinde geçmeyen katalog ürünlerinden, talep üreticisinin kısa ad kuralıyla
    (katalogda tekil kalacak biçimde) üretilmiş sorgular. Test ürünleriyle kesişmez."""
    import importlib.util
    import random
    spec = importlib.util.spec_from_file_location("req_mod_eval", ROOT / "scripts/06_make_test_requests.py")
    mod = importlib.util.module_from_spec(spec); sys.modules["req_mod_eval"] = mod; spec.loader.exec_module(mod)
    gen = mod.Generator(conn, settings)
    used = {it["gold_product_id"] for r in reqs for it in r["items"] if it["gold_product_id"]}
    rng = random.Random(int(settings["seed"]) + 7)
    out = []
    for dom in TEST_DOMAINS:
        p = gen.prod[(gen.prod["domain"] == dom) & ~gen.prod["product_id"].isin(used)]
        order = list(range(len(p))); rng.shuffle(order)
        k = 0
        for i in order:
            row = p.iloc[i]
            t = gen.unique_text(row)
            if t is None or len(t.split()) < 2:
                continue
            out.append({"domain": dom, "gold": row["product_id"], "query": t, "unit": row["base_unit"]})
            k += 1
            if k >= n_per_domain:
                break
    return out


def tune(reqs, idx, conn, settings):
    ts = tuning_set(conn, reqs, settings)
    comps = [(q, idx[q["domain"]].components(q["query"], q["unit"])) for q in ts]
    best = None
    for a in range(0, 11):
        for b in range(0, 11 - a):
            w = (a / 10, b / 10, (10 - a - b) / 10)
            rr = []
            for q, cp in comps:
                c = idx[q["domain"]].score_components(cp, w, 10)
                r = rank_of(c, q["gold"])
                rr.append(0.0 if r is None else 1.0 / r)
            key = (round(float(np.mean(rr)), 6), w[0])
            if best is None or key > best[0]:
                best = (key, w)
    w = best[1]
    for ix in idx.values():
        ix.weights = w
    # Katalog dışı eşiği: dev bölümünde (katalog dışı örnek yalnız orada var)
    dev = [r for r in reqs if r["split"] == "dev"]
    d = match_items(dev, idx, "hybrid", False, w)
    pos = d[d["outcome"] != "not_in_catalog"]["top"].to_numpy()
    neg = d[d["outcome"] == "not_in_catalog"]["top"].to_numpy()
    grid = np.round(np.arange(0.20, 0.95, 0.01), 2)
    acc = [((pos >= t).sum() + (neg < t).sum()) / max(1, len(pos) + len(neg)) for t in grid]
    bmax = max(acc)
    ok = [t for t, a in zip(grid, acc) if a == bmax]
    thr = float(np.round((min(ok) + max(ok)) / 2, 2))      # en iyi aralığın ortası: iki sınıfa eşit pay
    return w, thr, {"tuning_queries": len(ts), "tuning_mrr": best[0][0],
                    "dev_threshold_range": [float(min(ok)), float(max(ok))], "dev_threshold_acc": float(bmax),
                    "dev_pos_min": float(pos.min()) if len(pos) else None, "dev_neg_max": float(neg.max()) if len(neg) else None}


def decision_eval(reqs, idx, thr):
    rows = []
    for r in reqs:
        ex = extract(r["raw_text"], datetime.fromisoformat(r["received_at"]))
        for j, it in enumerate(r["items"]):
            q = ex[j].product_text if j < len(ex) else None
            if not q:
                continue
            o = idx[r["domain"]].decide(q, thr, unit=ex[j].unit)
            exp = ("not_in_catalog" if it["gold_expected_outcome"] == "not_in_catalog"
                   else "ambiguous_variant" if "variant" in it["gold_missing_fields"] else "matched")
            correct = o.status == exp and (exp != "matched" or o.selected_product_id == it["gold_product_id"])
            rows.append({"split": r["split"], "expected": exp, "got": o.status, "correct": correct,
                         "request_id": r["request_id"], "item_no": it["item_no"]})
    return pd.DataFrame(rows)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    settings = load_yaml(ROOT / "config/settings.yaml")
    rep = ROOT / settings["paths"]["reports_dir"] / "10_eval_nlp"
    rep.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(ROOT / settings["paths"]["db_path"])
    reqs = load_requests()
    idx = build_indexes(conn, settings.get("abbreviations") or {})

    # 1) bilgi çıkarma
    ext, ext_err = eval_extraction(reqs)
    tab = ext.groupby(["field", "split"])["ok"].agg(["sum", "count"]).reset_index()
    tab["acc"] = tab["sum"] / tab["count"]
    piv = tab.pivot(index="field", columns="split", values="acc").reindex(
        ["kalem_sayısı", "ürün", "miktar", "birim", "teslim_tarihi", "eksik_alanlar", "risk_bayrakları"])
    alln = ext.groupby("field")["ok"].mean().reindex(piv.index)
    piv["tümü"] = alln
    piv_out = piv.reset_index().rename(columns={"field": "Alan", "dev": "Dev", "test": "Test", "tümü": "Tümü"})
    for c in ("Dev", "Test", "Tümü"):
        piv_out[c] = piv_out[c].map(lambda v: format_tr_number(100 * v, 1))
    write_latex_table(piv_out, rep / "tab_extraction.tex",
                      caption="Kural tabanlı bilgi çıkarıcının alan düzeyinde doğruluğu (yüzde).", label="tab:eval_extraction",
                      align="lrrr", footnote="Test talepleri şablonla üretilmiş taslak metinlerdir; insan yazımı metinlerde değerler düşebilir.")

    # 2) eşleştirme
    w, thr, tinfo = tune(reqs, idx, conn, settings)
    rows = []
    for method in ("bm25", "char", "hybrid"):
        for use_ex in (False, True):
            d = match_items(reqs, idx, method, use_ex, w if method == "hybrid" else None)
            for split in ("dev", "test"):
                m = ir_metrics(d[d["split"] == split])
                rows.append({"method": method, "query": "çıkarılan" if use_ex else "altın", "split": split, **m})
    mt = pd.DataFrame(rows)
    mt.to_csv(rep / "matching_metrics.csv", index=False, encoding="utf-8")
    show = mt[mt["split"] == "test"].copy()
    show["Yöntem"] = show["method"].map({"bm25": "BM25", "char": "Karakter n-gram", "hybrid": "Hibrit"})
    show_out = show.rename(columns={"query": "Sorgu", "n": "Kalem"})[["Yöntem", "Sorgu", "Kalem"]].copy()
    for src, dst in (("top1", "Top-1"), ("r5", "Recall@5"), ("mrr", "MRR")):
        show_out[dst] = show[src].map(lambda v: format_tr_number(v, 3))
    write_latex_table(show_out, rep / "tab_matching.tex",
                      caption="Katalog eşleştirme yöntemlerinin test bölümündeki başarımı.", label="tab:eval_matching",
                      align="llrrrr",
                      footnote=f"Hibrit ağırlıklar (karakter, token kümesi, kapsama) = {w} katalogdan üretilen ve test ürünlerini içermeyen ayar sorgularında, katalog dışı eşiği = {thr} dev bölümünde seçilmiştir. "
                               "Altın sorgu: etiketteki ürün metni; çıkarılan sorgu: bilgi çıkarıcının bulduğu metin.")

    dec = decision_eval(reqs, idx, thr)
    dtab = dec.groupby(["split", "expected"])["correct"].agg(["sum", "count"]).reset_index()
    dtab.to_csv(rep / "decision_by_status.csv", index=False, encoding="utf-8")
    d_out = dtab.rename(columns={"split": "Bölüm", "expected": "Beklenen durum", "sum": "Doğru", "count": "Kalem"})
    write_latex_table(d_out, rep / "tab_match_decisions.tex",
                      caption="Eşleştirme kararının (eşleşti / katalogda yok / varyant belirsiz) beklenen sonuçla uyumu.",
                      label="tab:eval_match_decisions", align="llrr")

    tuned = {"generated_by": "scripts/08_eval_nlp.py", "method_version": METHOD_VERSION, "extractor_version": EXTRACTOR_VERSION,
             "hybrid_weights": {"char": w[0], "token_set": w[1], "coverage": w[2]}, "threshold": thr,
             "delta_variant": 0.08, "unit_bonus": CatalogIndex.UNIT_BONUS, "tuning": tinfo}
    (ROOT / "config/matching_tuned.yaml").write_text(yaml.safe_dump(tuned, allow_unicode=True, sort_keys=False), encoding="utf-8")

    t = mt[(mt["split"] == "test") & (mt["query"] == "çıkarılan")].set_index("method")
    ttot = dec[dec["split"] == "test"]
    para = (
        f"Talep anlama adımında kural tabanlı Türkçe bilgi çıkarıcı, {len(reqs)} talepteki {sum(len(r['items']) for r in reqs)} kalem üzerinde "
        f"ürün, miktar, birim ve teslim tarihi alanlarını sırasıyla %{format_tr_number(100 * alln['ürün'], 1)}, "
        f"%{format_tr_number(100 * alln['miktar'], 1)}, %{format_tr_number(100 * alln['birim'], 1)} ve "
        f"%{format_tr_number(100 * alln['teslim_tarihi'], 1)} doğrulukla çıkarmıştır. Test metinleri şablonla üretildiğinden "
        "bu değerler üst sınır olarak yorumlanmalı, insan yazımı metinlerle yeniden ölçülmelidir. "
        f"Katalog eşleştirmede çıkarılan metinle yapılan sorgularda test bölümünde ilk sıradaki doğru ürün oranı BM25 için "
        f"{format_tr_number(t.loc['bm25', 'top1'], 3)}, karakter n-gram benzerliği için {format_tr_number(t.loc['char', 'top1'], 3)}, "
        f"hibrit yöntem için {format_tr_number(t.loc['hybrid', 'top1'], 3)} olmuştur. Hibrit yöntemin ağırlıkları test ürünlerini içermeyen, "
        f"katalogdan üretilmiş {format_tr_number(tinfo['tuning_queries'])} ayar sorgusunda, katalog dışı eşiği "
        f"({format_tr_number(thr, 2)}) geliştirme bölümünde seçilmiştir. Eşik ve varyant kuralıyla verilen eşleşti, katalogda yok ve "
        f"varyant belirsiz kararları test bölümündeki {len(ttot)} kalemin {int(ttot['correct'].sum())} tanesinde beklenen sonuçla örtüşmüştür.\n")
    (rep / "paragraph.tex").write_text(para, encoding="utf-8")
    (rep / "notes.md").write_text(
        "# Aşama J – Talep anlama ve eşleştirme değerlendirmesi (v2)\n\n"
        "- Komut: `.\\.venv\\Scripts\\python.exe scripts/08_eval_nlp.py`\n"
        f"- Ayarlanan parametreler: `config/matching_tuned.yaml` → {json.dumps(tuned['hybrid_weights'])}, eşik {thr}\n"
        f"- Eşik ayarı: {json.dumps(tinfo)}\n"
        f"- Çıkarma hataları: {json.dumps(ext_err, ensure_ascii=False)}\n"
        f"- Yanlış eşleştirme kararları: {json.dumps(dec[~dec['correct']].to_dict('records'), ensure_ascii=False)}\n"
        "- Sınırlılık: test metinleri şablonla üretilmiş taslaklardır (text_status=draft).\n", encoding="utf-8")
    print(mt.to_string()); print(dtab.to_string()); print(json.dumps(tuned, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
