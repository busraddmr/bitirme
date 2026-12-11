"""
TedarIQ – Aşama E: Sentetik stok (scripts/04_make_synthetic_inventory.py)

Yöntem coverage_bucket_v1 (deterministik): gerçek sipariş satırlarından tipik sipariş
miktarı (medyan) hesaplanır; ürün kimliği ve seed'in SHA-256 özeti ile üç stok kovasından
biri atanır; stok = round_half_up(tipik miktar × kapsama katsayısı).
"""
from __future__ import annotations

import hashlib
import json
import math
import sqlite3
import sys
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from tedariq.io_utils import finish_run, format_tr_number, load_yaml, start_run, write_latex_table  # noqa: E402

BUCKETS = {0: "zero", 1: "partial", 2: "sufficient"}
METHOD = "coverage_bucket_v1"


def round_half_up(x: float) -> int:
    """0,5 yukarı yuvarlanır (Python round() bankacı yuvarlaması yapar: round(0.5) == 0)."""
    return int(math.floor(x + 0.5))


def bucket_for(seed: int, product_id: str) -> str:
    return BUCKETS[int(hashlib.sha256(f"{seed}:{product_id}".encode("utf-8")).hexdigest(), 16) % 3]


def build_inventory(lines: pd.DataFrame, settings: dict[str, Any]) -> tuple[pd.DataFrame, dict[str, Any]]:
    """lines: product_id, domain, base_unit, po_line_id, quantity (yalnız gerçek satırlar)."""
    seed = int(settings["seed"])
    min_orders = int(settings["min_real_orders_for_inventory"])
    factors = settings["coverage_factors"]
    snap = settings["snapshot_date"]
    rows = []
    skipped: dict[str, int] = {}
    for (pid, dom, unit), g in lines.sort_values(["product_id", "po_line_id"]).groupby(
            ["product_id", "domain", "base_unit"], sort=True):
        n = len(g)
        if n < min_orders:
            skipped[dom] = skipped.get(dom, 0) + 1
            continue
        typical = float(g["quantity"].median())
        bucket = bucket_for(seed, pid)
        factor = float(factors[bucket])
        rows.append({
            "inventory_id": f"INV-{pid}-MAIN-{snap.replace('-', '')}",
            "product_id": pid,
            "location_id": "MAIN",
            "snapshot_date": snap,
            "unit": unit,
            "on_hand_qty": float(round_half_up(typical * factor)),
            "reserved_qty": 0.0,
            "reorder_point": None,
            "is_synthetic": 1,
            "generation_method": METHOD,
            "generation_seed": seed,
            "stock_scenario": bucket,
            "derived_from_json": json.dumps({
                "po_line_ids": g["po_line_id"].tolist()[:20],
                "n_orders": n,
                "typical_order_qty": typical,
                "coverage_factor": factor,
            }, ensure_ascii=False),
            "domain": dom,
            "typical_order_qty": typical,
        })
    inv = pd.DataFrame(rows)
    return inv, {"skipped_products_by_domain": skipped, "min_real_orders": min_orders}


def main() -> int:
    settings = load_yaml(ROOT / "config" / "settings.yaml")
    db_path = ROOT / settings["paths"]["db_path"]
    reports = ROOT / settings["paths"]["reports_dir"] / "05_synthetic_inventory"
    reports.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    lines = pd.read_sql_query(
        """SELECT ph.product_id, ph.domain, p.base_unit, ph.po_line_id, ph.quantity
           FROM purchase_history ph JOIN products p USING (product_id)
           WHERE ph.is_synthetic = 0""", conn)
    run_id = start_run(conn, "synthetic_inventory", "scripts/04_make_synthetic_inventory.py",
                       params={"method": METHOD, "coverage_factors": settings["coverage_factors"],
                               "min_real_orders_for_inventory": settings["min_real_orders_for_inventory"],
                               "snapshot_date": settings["snapshot_date"]},
                       random_seed=settings["seed"], rows_in=len(lines))
    inv, info = build_inventory(lines, settings)
    cols = ["inventory_id", "product_id", "location_id", "snapshot_date", "unit", "on_hand_qty", "reserved_qty",
            "reorder_point", "is_synthetic", "generation_method", "generation_seed", "stock_scenario", "derived_from_json"]
    with conn:
        conn.execute("DELETE FROM inventory WHERE generation_method = ?", (METHOD,))
        conn.executemany(
            f"INSERT INTO inventory ({', '.join(cols)}, created_run_id) VALUES ({', '.join('?' * (len(cols) + 1))})",
            [tuple(None if (isinstance(v, float) and math.isnan(v)) else v for v in r) + (run_id,)
             for r in inv[cols].itertuples(index=False, name=None)])
    finish_run(conn, run_id, rows_out=len(inv), params={**info, "method": METHOD})
    conn.close()

    # Determinizm kontrolü için çalıştırma kimliği içermeyen döküm (FOG2)
    out_csv = ROOT / settings["paths"]["processed_dir"] / "inventory_synthetic.csv"
    inv[cols].to_csv(out_csv, index=False, encoding="utf-8", lineterminator="\n")

    # tab_stock_scenarios.tex
    tab = inv.pivot_table(index="domain", columns="stock_scenario", values="product_id", aggfunc="count", fill_value=0)
    tab = tab.reindex(columns=["zero", "partial", "sufficient"], fill_value=0)
    tab["Toplam"] = tab.sum(axis=1)
    tab["Stoksuz ürün (az sipariş)"] = [info["skipped_products_by_domain"].get(d, 0) for d in tab.index]
    tab = tab.reset_index().rename(columns={"domain": "Alan", "zero": "Sıfır", "partial": "Kısmi", "sufficient": "Yeterli"})
    write_latex_table(tab, reports / "tab_stock_scenarios.tex",
                      caption="Sentetik stok kayıtlarının alan ve stok senaryosuna göre dağılımı.",
                      label="tab:stock_scenarios", align="lrrrrr",
                      footnote=(f"Stok değerleri sentetiktir; gerçek sipariş büyüklüğüne göre ölçeklenmiştir. "
                                f"Gerçek sipariş sayısı {info['min_real_orders']}'ten az olan ürünlere stok kaydı üretilmemiştir."))

    # fig_on_hand_vs_typical.png
    fig, ax = plt.subplots(figsize=(7.0, 4.5), dpi=300)
    colors = {"zero": "#C53030", "partial": "#DD6B20", "sufficient": "#2F855A"}
    labels = {"zero": "Sıfır (×0)", "partial": "Kısmi (×0,5)", "sufficient": "Yeterli (×1,5)"}
    for b in ("zero", "partial", "sufficient"):
        s = inv[inv["stock_scenario"] == b]
        ax.scatter(s["typical_order_qty"], s["on_hand_qty"], s=10, alpha=0.6, color=colors[b], label=labels[b])
    ax.set_xscale("symlog")
    ax.set_yscale("symlog")
    ax.set_xlabel("Tipik sipariş miktarı (medyan, log ölçek)")
    ax.set_ylabel("Sentetik eldeki stok (log ölçek)")
    ax.set_title("Sentetik stok ile tipik sipariş miktarının ilişkisi")
    ax.legend(title="Stok senaryosu", fontsize=8)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(reports / "fig_on_hand_vs_typical.png", dpi=300)
    plt.close(fig)

    f = settings["coverage_factors"]
    method_md = f"""# Sentetik stok yöntemi (`{METHOD}`)

Açık veri setlerinde stok bilgisi bulunmadığından stok kayıtları **sentetiktir**. Stok seviyeleri gerçek değildir; gerçek sipariş büyüklüğüne göre ölçeklenmiştir.

## Formül
1. Her ürün için gerçek sipariş satırlarından `typical_order_qty = medyan(quantity)`.
2. Gerçek sipariş sayısı `{info['min_real_orders']}`'ten az olan ürünlere stok kaydı üretilmez.
3. Kova: `int(sha256(f"{{seed}}:{{product_id}}"), 16) mod 3` → 0 = zero, 1 = partial, 2 = sufficient (seed = {settings['seed']}).
4. `on_hand_qty = floor(typical_order_qty × katsayı + 0,5)`; katsayılar zero = {f['zero']}, partial = {f['partial']}, sufficient = {f['sufficient']}. Python `round()` kullanılmaz (`round(0.5) = 0`).
5. `reserved_qty = 0`, `snapshot_date = {settings['snapshot_date']}`, `location_id = MAIN`.

## Gerekçe
Üç kova, ihtiyaç analizinin üç durumunu (stok yok, stok yetersiz, stok yeterli) test verisinde dengeli biçimde temsil etmek içindir. Kova ataması özet fonksiyonuyla yapıldığından aynı seed ile her çalıştırmada aynı sonuç elde edilir.

## Sınırlılık
- Stok seviyeleri gerçek bir depoyu yansıtmaz; yalnız test senaryosu üretir.
- Az siparişli ürünlerin stok kaydı yoktur; bu ürünlerde ihtiyaç analizi `no_stock_record` durumuna düşer.
"""
    (reports / "method.md").write_text(method_md, encoding="utf-8")

    by_dom = inv.groupby("domain").size().to_dict()
    para = (
        "Açık veri setlerinde stok bilgisi bulunmadığından stok kayıtları, gerçek sipariş geçmişinden türetilen sentetik veri olarak "
        "üretilmiştir. Her ürün için gerçek sipariş satırlarındaki miktarların medyanı tipik sipariş miktarı ($q$) olarak alınmış, "
        "ürün kimliği ve sabit tohum değerinin SHA-256 özeti ile ürün sıfır, kısmi veya yeterli stok kovalarından birine atanmıştır. "
        "Eldeki stok miktarı\n"
        "\\begin{equation}\n"
        "  s = \\left\\lfloor q \\cdot k_b + 0{,}5 \\right\\rfloor, \\qquad "
        f"k_{{\\text{{sıfır}}}} = {format_tr_number(float(f['zero']), 1)},\\; "
        f"k_{{\\text{{kısmi}}}} = {format_tr_number(float(f['partial']), 1)},\\; "
        f"k_{{\\text{{yeterli}}}} = {format_tr_number(float(f['sufficient']), 1)}\n"
        "\\end{equation}\n"
        f"bağıntısıyla hesaplanmıştır. Gerçek sipariş sayısı {info['min_real_orders']}'ten az olan ürünlere stok kaydı üretilmemiştir. "
        f"Sonuçta USAID alanında {format_tr_number(by_dom.get('usaid_health', 0))}, Baton Rouge alanında "
        f"{format_tr_number(by_dom.get('br_office', 0))} ürün için stok kaydı oluşmuştur. Yöntem deterministik olduğundan aynı tohum "
        "değeriyle yapılan her çalıştırma aynı stok tablosunu üretmektedir. Bu stok seviyeleri gerçek değildir; yalnız ihtiyaç "
        "analizinin farklı durumlarını sınamak amacıyla gerçek sipariş büyüklüğüne göre ölçeklenmiştir.\n"
    )
    (reports / "paragraph.tex").write_text(para, encoding="utf-8")
    (reports / "notes.md").write_text(
        "# Aşama E – Sentetik stok notları\n\n"
        "- Komut: `.\\.venv\\Scripts\\python.exe scripts/04_make_synthetic_inventory.py`\n"
        f"- Stok kaydı: {len(inv)} ({json.dumps(by_dom, ensure_ascii=False)})\n"
        f"- Kova dağılımı: {json.dumps(inv['stock_scenario'].value_counts().to_dict(), ensure_ascii=False)}\n"
        f"- Az siparişli olduğu için stoksuz ürün: {json.dumps(info['skipped_products_by_domain'], ensure_ascii=False)}\n"
        "- Determinizm dökümü: `data/processed/inventory_synthetic.csv`\n", encoding="utf-8")
    print(json.dumps({"rows": len(inv), "by_domain": by_dom, **info,
                      "buckets": inv["stock_scenario"].value_counts().to_dict()}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
