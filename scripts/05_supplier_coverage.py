"""
TedarIQ – Aşama F: Tedarikçi kapsamı (scripts/05_supplier_coverage.py)

Sıralama kodlanmaz; yalnız FG5'in (tedarikçi sıralaması) veriyle ne ölçüde
desteklendiği ölçülür. Rapor: reports/06_supplier_coverage/.
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from tedariq.io_utils import format_tr_number, load_yaml, write_latex_table  # noqa: E402

DOMAIN_TR = {"usaid_health": "USAID (sağlık)", "br_office": "Baton Rouge (ofis)",
             "br_general": "Baton Rouge (ofis dışı mal)", "ca_general": "California (mal)"}


def bin_count(n: int) -> str:
    return "4+" if n >= 4 else str(n)


def main() -> int:
    settings = load_yaml(ROOT / "config" / "settings.yaml")
    reports = ROOT / settings["paths"]["reports_dir"] / "06_supplier_coverage"
    reports.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(ROOT / settings["paths"]["db_path"])
    perf = pd.read_sql_query(
        "SELECT domain, product_id, supplier_id, include_in_ranking, n_orders, n_delivery_records "
        "FROM v_supplier_product_perf", conn)
    prods = pd.read_sql_query("SELECT domain, product_id FROM products", conn)
    sup_rec = pd.read_sql_query(
        """SELECT s.domain, s.supplier_id, s.include_in_ranking,
                  COUNT(ph.po_line_id) AS n_lines,
                  SUM(CASE WHEN ph.delivery_status IS NOT NULL THEN 1 ELSE 0 END) AS n_delivery_records
           FROM suppliers s LEFT JOIN purchase_history ph USING (supplier_id)
           GROUP BY s.domain, s.supplier_id""", conn)
    conn.close()

    rank = perf[perf["include_in_ranking"] == 1]
    per_prod = rank.groupby(["domain", "product_id"]).size().rename("n_rankable").reset_index()
    per_prod = prods.merge(per_prod, on=["domain", "product_id"], how="left").fillna({"n_rankable": 0})
    per_prod["n_rankable"] = per_prod["n_rankable"].astype(int)
    per_prod["bin"] = per_prod["n_rankable"].map(lambda n: "0" if n == 0 else bin_count(n))

    # tab_suppliers_per_product
    t1 = per_prod.pivot_table(index="domain", columns="bin", values="product_id", aggfunc="count", fill_value=0)
    t1 = t1.reindex(columns=["0", "1", "2", "3", "4+"], fill_value=0)
    t1["Toplam ürün"] = t1.sum(axis=1)
    t1["En az 2 (\\%)"] = (t1[["2", "3", "4+"]].sum(axis=1) / t1["Toplam ürün"] * 100).round(1)
    t1 = t1.reset_index().rename(columns={"domain": "Alan", "0": "0*"})
    t1["Alan"] = t1["Alan"].map(DOMAIN_TR)
    t1_out = t1.rename(columns={"En az 2 (\\%)": "En az 2 (%)"})
    write_latex_table(t1_out, reports / "tab_suppliers_per_product.tex",
                      caption="Ürün başına sıralanabilir tedarikçi sayısının dağılımı.",
                      label="tab:suppliers_per_product", align="lrrrrrrr", col_decimals={"En az 2 (%)": 1},
                      footnote="Sıralanabilir tedarikçi: include_in_ranking = 1. *0: ürünü yalnız dağıtım merkezi sağlamıştır.")

    # ≥2 tedarikçili ürünlerde teslim kaydı olan tedarikçi oranı
    multi = per_prod[per_prod["n_rankable"] >= 2][["domain", "product_id"]]
    mp = rank.merge(multi, on=["domain", "product_id"])
    cov_rows = []
    summary: dict[str, dict] = {}
    for dom in ("usaid_health", "br_office"):
        pairs = mp[mp["domain"] == dom]
        sr = sup_rec[(sup_rec["domain"] == dom) & (sup_rec["include_in_ranking"] == 1)]
        n_pairs = len(pairs)
        with_deliv = int((pairs["n_delivery_records"] > 0).sum())
        recs = sr["n_delivery_records"]
        d = {
            "products": int((per_prod["domain"] == dom).sum()),
            "products_2plus": int(len(multi[multi["domain"] == dom])),
            "pairs_in_2plus": n_pairs,
            "pairs_with_delivery": with_deliv,
            "pairs_with_delivery_pct": round(with_deliv / n_pairs * 100, 1) if n_pairs else None,
            "rankable_suppliers": int(len(sr)),
            "suppliers_lt5_delivery": int((recs < 5).sum()),
            "suppliers_5_29_delivery": int(((recs >= 5) & (recs < 30)).sum()),
            "suppliers_ge30_delivery": int((recs >= 30).sum()),
            "suppliers_zero_delivery": int((recs == 0).sum()),
            "median_delivery_records": float(recs.median()) if len(recs) else None,
        }
        summary[dom] = d
        cov_rows.append({
            "Alan": DOMAIN_TR[dom],
            "En az 2 tedarikçili ürün": d["products_2plus"],
            "Ürün–tedarikçi çifti": n_pairs,
            "Teslim kaydı olan çift (%)": d["pairs_with_delivery_pct"] if d["pairs_with_delivery_pct"] is not None else "—",
            "Tedarikçi: 0 kayıt": d["suppliers_zero_delivery"],
            "1–4": d["suppliers_lt5_delivery"] - d["suppliers_zero_delivery"],
            "5–29": d["suppliers_5_29_delivery"],
            "30+": d["suppliers_ge30_delivery"],
        })
    write_latex_table(pd.DataFrame(cov_rows), reports / "tab_delivery_record_coverage.tex",
                      caption="Çok tedarikçili ürünlerde teslim kaydı kapsamı ve tedarikçi başına teslim kaydı sayısı.",
                      label="tab:delivery_record_coverage", align="lrrrrrrr",
                      col_decimals={"Teslim kaydı olan çift (%)": 1},
                      footnote="Tedarikçi başına teslim kaydı sütunları sıralanabilir tedarikçilerin tüm ürünlerdeki teslim kayıtlarını sayar.")

    u, b = summary["usaid_health"], summary["br_office"]
    para = (
        "Ara raporda tedarikçi sıralaması için en önemli veri riski, ürünlerin çoğunun tek bir tedarikçiden alınmış olması "
        "olarak belirtilmişti. Veritabanı üzerindeki ölçüm bu riskin iki alanda farklı düzeyde gerçekleştiğini göstermektedir. "
        f"USAID alanındaki {format_tr_number(u['products'])} ürünün {format_tr_number(u['products_2plus'])} tanesinde "
        f"(\\%{format_tr_number(u['products_2plus'] / u['products'] * 100, 1)}) en az iki sıralanabilir tedarikçi bulunmakta ve "
        f"bu ürünlerdeki ürün–tedarikçi çiftlerinde teslim kaydı bulunma oranı \\%{format_tr_number(u['pairs_with_delivery_pct'], 1)} düzeyindedir. "
        f"Baton Rouge alanında ise {format_tr_number(b['products'])} ürünün yalnız {format_tr_number(b['products_2plus'])} tanesinin "
        f"(\\%{format_tr_number(b['products_2plus'] / b['products'] * 100, 1)}) birden çok tedarikçisi vardır ve bu alanda teslim kaydı "
        "bulunmamaktadır. Bu nedenle tedarikçi sıralaması USAID alanında değerlendirilecek, Baton Rouge alanı talep metninin "
        "anlaşılması ve katalog eşleştirmesi için kullanılacaktır. Küçük örneklem sorunu da ölçülmüştür: USAID'deki "
        f"{format_tr_number(u['rankable_suppliers'])} sıralanabilir tedarikçinin {format_tr_number(u['suppliers_lt5_delivery'])} "
        "tanesinin beşten az teslim kaydı vardır; bu tedarikçilerde zamanında teslim oranı ham oran yerine Wilson alt sınırıyla "
        "değerlendirilecektir.\n"
    )
    (reports / "paragraph.tex").write_text(para, encoding="utf-8")
    (reports / "notes.md").write_text(
        "# Aşama F – Tedarikçi kapsamı notları\n\n"
        "- Komut: `.\\.venv\\Scripts\\python.exe scripts/05_supplier_coverage.py`\n"
        f"- Özet: {json.dumps(summary, ensure_ascii=False)}\n"
        f"- Ürün başına sıralanabilir tedarikçi dağılımı: {t1_out.to_dict(orient='records')}\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
