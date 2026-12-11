"""
TedarIQ – Aşama D: SQLite yükleme (scripts/03_load_db.py)

data/processed/tedariq.db sıfırdan oluşturulur; sql/schema.sql çalıştırılır;
usaid_clean.parquet ve br_office_clean.parquet products / suppliers / purchase_history
tablolarına deterministik kimliklerle yüklenir. Rapor: reports/04_database/.
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from tedariq.io_utils import (  # noqa: E402
    compute_sha256,
    finish_run,
    format_tr_number,
    load_yaml,
    start_run,
    write_latex_table,
)


def _none(v: Any) -> Any:
    if v is None:
        return None
    if isinstance(v, float) and np.isnan(v):
        return None
    if v is pd.NA or (not isinstance(v, (str, bytes)) and pd.isna(v)):
        return None
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return float(v)
    return v


def _rows(df: pd.DataFrame) -> list[tuple]:
    return [tuple(_none(v) for v in r) for r in df.itertuples(index=False, name=None)]


def build_usaid(u: pd.DataFrame, run_id: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    # Ürünler: normalize ad + dozaj formu + paket boyutu (U7); kimlik sırası name_norm'a göre
    pkey = ["product_name_norm", "dosage_form", "pack_size"]
    prod = (
        u.sort_values("source_record_id", key=lambda s: s.astype(int))
        .groupby(pkey, dropna=False, sort=True)
        .agg(name_raw=("item_description", "first"), category=("category", "first"),
             subcategory=("subcategory", "first"), brand=("brand", "first"),
             attributes_json=("attributes_json", "first"))
        .reset_index()
    )
    prod["product_id"] = [f"USA-P{i:05d}" for i in range(1, len(prod) + 1)]
    products = pd.DataFrame({
        "product_id": prod["product_id"], "domain": "usaid_health", "source": "usaid",
        "source_product_key": prod["name_raw"], "name_raw": prod["name_raw"],
        "name_norm": prod["product_name_norm"], "category": prod["category"],
        "subcategory": prod["subcategory"], "brand": prod["brand"], "base_unit": "pack",
        "pack_size": prod["pack_size"], "attributes_json": prod["attributes_json"],
        "is_synthetic": 0, "created_run_id": run_id,
    })

    sup = (
        u.groupby("supplier_name_norm", sort=True)
        .agg(name_raw=("supplier_name_raw", "first"), supplier_type=("supplier_type", "first"),
             include_in_ranking=("include_in_ranking", "first"), exclusion_reason=("exclusion_reason", "first"))
        .reset_index()
    )
    sup["supplier_id"] = [f"USA-S{i:04d}" for i in range(1, len(sup) + 1)]
    suppliers = pd.DataFrame({
        "supplier_id": sup["supplier_id"], "domain": "usaid_health", "source": "usaid",
        "source_supplier_key": sup["name_raw"], "name_raw": sup["name_raw"], "name_norm": sup["supplier_name_norm"],
        "supplier_type": sup["supplier_type"], "include_in_ranking": sup["include_in_ranking"].astype(int),
        "exclusion_reason": sup["exclusion_reason"], "is_synthetic": 0, "created_run_id": run_id,
    })

    x = u.merge(prod[pkey + ["product_id"]], on=pkey, how="left").merge(
        sup[["supplier_name_norm", "supplier_id"]], on="supplier_name_norm", how="left")
    ph = pd.DataFrame({
        "po_line_id": "USA-L-" + x["source_record_id"].astype(str), "domain": "usaid_health", "source": "usaid",
        "source_record_id": x["source_record_id"].astype(str), "po_number": x["po_number"],
        "product_id": x["product_id"], "supplier_id": x["supplier_id"], "order_date": x["order_date"],
        "scheduled_delivery_date": x["scheduled_delivery_date"], "actual_delivery_date": x["actual_delivery_date"],
        "quantity": x["quantity"], "unit": "pack", "unit_price": x["unit_price"], "line_value": x["line_value"],
        "currency": "USD", "fulfill_via": x["fulfill_via"], "shipment_mode": x["shipment_mode"],
        "country": x["country"], "is_synthetic": 0, "created_run_id": run_id,
    })
    ph = ph.sort_values("source_record_id", key=lambda s: s.astype(int)).reset_index(drop=True)
    return products, suppliers, ph


def build_br(b: pd.DataFrame, run_id: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, int]:
    n_not_catalog = int((~b["in_catalog"]).sum())
    b = b[b["in_catalog"]].copy()
    pkey = ["name_norm", "base_unit"]
    b["category"] = np.where(b["office_match_source"].str.startswith("printer:")
                             | b["office_match_source"].isin(["kw:toner", "kw:cartridge"]),
                             "printer_supplies", "office_supplies")
    prod = (
        b.sort_values("source_record_id")
        .groupby(pkey, sort=True)
        .agg(name_raw=("name_raw", "first"), category=("category", "first"),
             subcategory=("commodity_description", lambda s: s.dropna().iloc[0] if s.notna().any() else None))
        .reset_index()
    )
    prod["product_id"] = [f"BRO-P{i:05d}" for i in range(1, len(prod) + 1)]
    products = pd.DataFrame({
        "product_id": prod["product_id"], "domain": "br_office", "source": "baton_rouge",
        "source_product_key": prod["name_raw"], "name_raw": prod["name_raw"], "name_norm": prod["name_norm"],
        "category": prod["category"], "subcategory": prod["subcategory"], "brand": None,
        "base_unit": prod["base_unit"], "pack_size": None, "attributes_json": None,
        "is_synthetic": 0, "created_run_id": run_id,
    })
    sup = b.groupby("supplier_name_norm", sort=True).agg(name_raw=("supplier_name_raw", "first")).reset_index()
    sup["supplier_id"] = [f"BRO-S{i:04d}" for i in range(1, len(sup) + 1)]
    suppliers = pd.DataFrame({
        "supplier_id": sup["supplier_id"], "domain": "br_office", "source": "baton_rouge",
        "source_supplier_key": sup["name_raw"], "name_raw": sup["name_raw"], "name_norm": sup["supplier_name_norm"],
        "supplier_type": "vendor", "include_in_ranking": 1, "exclusion_reason": None,
        "is_synthetic": 0, "created_run_id": run_id,
    })
    x = b.merge(prod[pkey + ["product_id"]], on=pkey, how="left").merge(
        sup[["supplier_name_norm", "supplier_id"]], on="supplier_name_norm", how="left")
    line_value = x["line_value"].where(x["line_value"] >= 0, None)
    ph = pd.DataFrame({
        "po_line_id": x["source_record_id"], "domain": "br_office", "source": "baton_rouge",
        "source_record_id": x["po_number"].astype(str) + "-" + x["item_number"].astype(str),
        "po_number": x["po_number"].astype(str), "product_id": x["product_id"], "supplier_id": x["supplier_id"],
        "order_date": x["order_date"], "scheduled_delivery_date": None, "actual_delivery_date": None,
        "quantity": x["quantity"], "unit": x["base_unit"], "unit_price": x["unit_price"], "line_value": line_value,
        "currency": "USD", "fulfill_via": None, "shipment_mode": None, "country": None,
        "is_synthetic": 0, "created_run_id": run_id,
    }).sort_values("po_line_id").reset_index(drop=True)
    return products, suppliers, ph, n_not_catalog


def build_br_general(b: pd.DataFrame, run_id: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, int]:
    """v2: BR ofis dışı mal alımları (br_general). Kategori = NIGP 3 haneli grup açıklaması."""
    n_not_catalog = int((~b["in_catalog"]).sum())
    b = b[b["in_catalog"]].copy()
    pkey = ["name_norm", "base_unit"]
    grp_desc = (b.groupby("nigp_group")["commodity_description"]
                .agg(lambda x: x.dropna().mode().iat[0] if x.notna().any() else None))
    b["category"] = b["nigp_group"].map(grp_desc)
    prod = (b.sort_values("source_record_id").groupby(pkey, sort=True)
            .agg(name_raw=("name_raw", "first"), category=("category", "first"),
                 subcategory=("commodity_description", lambda s: s.dropna().iloc[0] if s.notna().any() else None),
                 nigp=("nigp_group", "first"))
            .reset_index())
    prod["product_id"] = [f"BRG-P{i:06d}" for i in range(1, len(prod) + 1)]
    products = pd.DataFrame({
        "product_id": prod["product_id"], "domain": "br_general", "source": "baton_rouge",
        "source_product_key": prod["name_raw"], "name_raw": prod["name_raw"], "name_norm": prod["name_norm"],
        "category": prod["category"], "subcategory": prod["subcategory"], "brand": None,
        "base_unit": prod["base_unit"], "pack_size": None,
        "attributes_json": prod["nigp"].map(lambda g: json.dumps({"nigp3": g.replace("nigp:", "")})),
        "is_synthetic": 0, "created_run_id": run_id,
    })
    sup = b.groupby("supplier_name_norm", sort=True).agg(name_raw=("supplier_name_raw", "first")).reset_index()
    sup["supplier_id"] = [f"BRG-S{i:04d}" for i in range(1, len(sup) + 1)]
    suppliers = pd.DataFrame({
        "supplier_id": sup["supplier_id"], "domain": "br_general", "source": "baton_rouge",
        "source_supplier_key": sup["name_raw"], "name_raw": sup["name_raw"], "name_norm": sup["supplier_name_norm"],
        "supplier_type": "vendor", "include_in_ranking": 1, "exclusion_reason": None,
        "is_synthetic": 0, "created_run_id": run_id,
    })
    x = b.merge(prod[pkey + ["product_id"]], on=pkey, how="left").merge(
        sup[["supplier_name_norm", "supplier_id"]], on="supplier_name_norm", how="left")
    ph = pd.DataFrame({
        "po_line_id": x["source_record_id"], "domain": "br_general", "source": "baton_rouge",
        "source_record_id": x["po_number"].astype(str) + "-" + x["item_number"].astype(str),
        "po_number": x["po_number"].astype(str), "product_id": x["product_id"], "supplier_id": x["supplier_id"],
        "order_date": x["order_date"], "scheduled_delivery_date": None, "actual_delivery_date": None,
        "quantity": x["quantity"], "unit": x["base_unit"], "unit_price": x["unit_price"],
        "line_value": x["line_value"].where(x["line_value"] >= 0, None),
        "currency": "USD", "fulfill_via": None, "shipment_mode": None, "country": None,
        "is_synthetic": 0, "created_run_id": run_id,
    }).sort_values("po_line_id").reset_index(drop=True)
    return products, suppliers, ph, n_not_catalog


def build_ca(c: pd.DataFrame, run_id: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """v2: California mal alımları (ca_general). Ürün = name_norm + UNSPSC; tedarikçi = Supplier Code."""
    pkey = ["name_norm", "unspsc"]
    prod = (c.sort_values("source_record_id").groupby(pkey, sort=True)
            .agg(name_raw=("name_raw", "first"), category=("segment_title", "first"),
                 subcategory=("commodity_title", "first"), family=("family_title", "first"))
            .reset_index())
    prod["product_id"] = [f"CAG-P{i:06d}" for i in range(1, len(prod) + 1)]
    products = pd.DataFrame({
        "product_id": prod["product_id"], "domain": "ca_general", "source": "california",
        "source_product_key": prod["unspsc"] + "|" + prod["name_raw"], "name_raw": prod["name_raw"],
        "name_norm": prod["name_norm"], "category": prod["category"], "subcategory": prod["subcategory"],
        "brand": None, "base_unit": "unit", "pack_size": None,
        "attributes_json": [json.dumps({"unspsc": None if pd.isna(u) else str(u), "family": None if pd.isna(f) else f}, ensure_ascii=False) for u, f in zip(prod["unspsc"], prod["family"])],
        "is_synthetic": 0, "created_run_id": run_id,
    })
    # Aynı normalize ada sahip farklı tedarikçi kodları tek tedarikçi sayılır (BR ile aynı kural)
    sup = c.groupby("supplier_name_norm", sort=True).agg(name_raw=("supplier_name_raw", "first"),
                                                          supplier_code=("supplier_code", "first")).reset_index()
    sup = sup.rename(columns={"supplier_name_norm": "name_norm"})
    sup["supplier_id"] = [f"CAG-S{i:05d}" for i in range(1, len(sup) + 1)]
    suppliers = pd.DataFrame({
        "supplier_id": sup["supplier_id"], "domain": "ca_general", "source": "california",
        "source_supplier_key": sup["supplier_code"], "name_raw": sup["name_raw"], "name_norm": sup["name_norm"],
        "supplier_type": "vendor", "include_in_ranking": 1, "exclusion_reason": None,
        "is_synthetic": 0, "created_run_id": run_id,
    })
    x = c.merge(prod[pkey + ["product_id"]], on=pkey, how="left").merge(
        sup[["name_norm", "supplier_id"]].rename(columns={"name_norm": "supplier_name_norm"}), on="supplier_name_norm", how="left")
    ph = pd.DataFrame({
        "po_line_id": x["source_record_id"], "domain": "ca_general", "source": "california",
        "source_record_id": x["po_number"].astype(str) + "-" + x["po_seq"].astype(str),
        "po_number": x["po_number"].astype(str), "product_id": x["product_id"], "supplier_id": x["supplier_id"],
        "order_date": x["order_date"].dt.strftime("%Y-%m-%d").where(x["order_date"].notna(), None),
        "scheduled_delivery_date": None, "actual_delivery_date": None,
        "quantity": x["quantity"], "unit": "unit", "unit_price": x["unit_price"],
        "line_value": x["line_value"].where(x["line_value"] >= 0, None),
        "currency": "USD", "fulfill_via": None, "shipment_mode": None, "country": None,
        "is_synthetic": 0, "created_run_id": run_id,
    }).sort_values("po_line_id").reset_index(drop=True)
    return products, suppliers, ph


def insert(conn: sqlite3.Connection, table: str, df: pd.DataFrame) -> None:
    cols = list(df.columns)
    conn.executemany(
        f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})", _rows(df))


SCHEMA_TABLES = [
    ("products", "Ürün kataloğu; talep eşleştirmenin hedefi", "FG3", "USAID, Baton Rouge"),
    ("suppliers", "Tedarikçiler; dağıtım merkezi sıralama dışı", "FG5", "USAID, Baton Rouge"),
    ("purchase_history", "Geçmiş sipariş kalemleri; fiyat, teslim süresi ve teslim durumu kanıtı", "FG5, FOG1", "USAID, Baton Rouge"),
    ("inventory", "Stok anlık görüntüsü", "FG4", "Sentetik (gerçek siparişlerden türetilmiş)"),
    ("requests", "Serbest metin satın alma talepleri", "FG1–FG2", "Sentetik test seti"),
    ("request_items", "Talep kalemi başına altın etiketler", "FG1–FG4 değerlendirmesi", "Sentetik test seti"),
    ("etl_runs", "Veri hazırlama adımlarının çalıştırma kaydı", "FOG2", "Betikler"),
]

ER_MMD = """erDiagram
    products ||--o{ purchase_history : "product_id"
    suppliers ||--o{ purchase_history : "supplier_id"
    products ||--o{ inventory : "product_id"
    requests ||--|{ request_items : "request_id"
    products |o--o{ request_items : "gold_product_id"
    etl_runs ||--o{ products : "created_run_id"
    etl_runs ||--o{ suppliers : "created_run_id"
    etl_runs ||--o{ purchase_history : "created_run_id"
    etl_runs ||--o{ inventory : "created_run_id"
    products {
        TEXT product_id PK
        TEXT domain
        TEXT name_norm
        TEXT base_unit
        REAL pack_size
        INTEGER is_synthetic
    }
    suppliers {
        TEXT supplier_id PK
        TEXT domain
        TEXT name_norm
        TEXT supplier_type
        INTEGER include_in_ranking
    }
    purchase_history {
        TEXT po_line_id PK
        TEXT product_id FK
        TEXT supplier_id FK
        TEXT order_date
        TEXT scheduled_delivery_date
        TEXT actual_delivery_date
        REAL quantity
        REAL unit_price
    }
    inventory {
        TEXT inventory_id PK
        TEXT product_id FK
        REAL on_hand_qty
        REAL reserved_qty
        TEXT generation_method
    }
    requests {
        TEXT request_id PK
        TEXT domain
        TEXT raw_text
        TEXT scenario_type
        TEXT split
    }
    request_items {
        TEXT request_id PK
        INTEGER item_no PK
        TEXT gold_product_id FK
        REAL gold_quantity
        TEXT gold_expected_outcome
    }
    etl_runs {
        TEXT run_id PK
        TEXT step
        TEXT git_commit
        TEXT input_sha256
    }
"""

ER_TEX = r"""% TedarIQ veri şeması – basit kutu-ok çizimi (TikZ; \usetikzlibrary{positioning} gerekir)
\begin{figure}[htbp]
\centering
\begin{tikzpicture}[
  tbl/.style={draw, rounded corners=2pt, align=left, font=\footnotesize, inner sep=4pt, minimum width=3.4cm},
  rel/.style={-latex, thick}]
\node[tbl] (prod) {\textbf{products}\\ product\_id (PK)\\ domain, name\_norm\\ base\_unit, pack\_size};
\node[tbl, right=2.2cm of prod] (ph) {\textbf{purchase\_history}\\ po\_line\_id (PK)\\ product\_id (FK)\\ supplier\_id (FK)\\ tarihler, miktar, fiyat};
\node[tbl, right=2.2cm of ph] (sup) {\textbf{suppliers}\\ supplier\_id (PK)\\ supplier\_type\\ include\_in\_ranking};
\node[tbl, below=1.4cm of prod] (inv) {\textbf{inventory}\\ inventory\_id (PK)\\ product\_id (FK)\\ on\_hand\_qty (sentetik)};
\node[tbl, below=1.4cm of ph] (ri) {\textbf{request\_items}\\ (request\_id, item\_no) (PK)\\ gold\_product\_id (FK)\\ altın etiketler};
\node[tbl, below=1.4cm of sup] (req) {\textbf{requests}\\ request\_id (PK)\\ raw\_text, scenario\_type};
\node[tbl, above=1.0cm of ph] (etl) {\textbf{etl\_runs}\\ run\_id (PK), step, git\_commit};
\draw[rel] (ph) -- node[above, font=\scriptsize]{product\_id} (prod);
\draw[rel] (ph) -- node[above, font=\scriptsize]{supplier\_id} (sup);
\draw[rel] (inv) -- node[left, font=\scriptsize]{product\_id} (prod);
\draw[rel] (ri) -- node[above, font=\scriptsize]{request\_id} (req);
\draw[rel] (ri) -- node[above, sloped, font=\scriptsize]{gold\_product\_id} (prod);
\draw[rel, dashed] (prod) |- node[pos=0.75, above, font=\scriptsize]{created\_run\_id} (etl);
\draw[rel, dashed] (sup) |- (etl);
\end{tikzpicture}
\caption{TedarIQ ortak veri şeması: beş ana tablo, talep kalemleri ve ETL çalıştırma kaydı.}
\label{fig:er_diagram}
\end{figure}
"""


def main() -> int:
    settings = load_yaml(ROOT / "config" / "settings.yaml")
    interim = ROOT / settings["paths"]["interim_dir"]
    db_path = ROOT / settings["paths"]["db_path"]
    reports = ROOT / settings["paths"]["reports_dir"] / "04_database"
    reports.mkdir(parents=True, exist_ok=True)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript((ROOT / settings["paths"]["schema_sql"]).read_text(encoding="utf-8"))

    u_path, b_path = interim / "usaid_clean.parquet", interim / "br_office_clean.parquet"
    u, b = pd.read_parquet(u_path), pd.read_parquet(b_path)
    run_id = start_run(conn, "load", "scripts/03_load_db.py",
                       params={"inputs": {"usaid_clean": compute_sha256(u_path), "br_office_clean": compute_sha256(b_path)}},
                       random_seed=settings["seed"], input_file="data/interim/usaid_clean.parquet;data/interim/br_office_clean.parquet",
                       rows_in=len(u) + len(b))

    up, us, uph = build_usaid(u, run_id)
    bp, bs, bph, br_not_catalog = build_br(b, run_id)
    tables = [("products", up), ("products", bp), ("suppliers", us), ("suppliers", bs),
              ("purchase_history", uph), ("purchase_history", bph)]
    v2_rows, v2_params = 0, {}
    # v2 alanları: ara dosya varsa yüklenir (yoksa v1 davranışı aynen korunur)
    g_path, c_path = interim / "br_general_clean.parquet", interim / "ca_clean.parquet"
    if g_path.exists():
        gp, gs, gph, g_not = build_br_general(pd.read_parquet(g_path), run_id)
        tables += [("products", gp), ("suppliers", gs), ("purchase_history", gph)]
        v2_rows += len(gph); v2_params["br_general_lines_not_in_catalog"] = g_not
        v2_params["br_general_clean"] = compute_sha256(g_path)
    if c_path.exists():
        cp, cs, cph = build_ca(pd.read_parquet(c_path), run_id)
        tables += [("products", cp), ("suppliers", cs), ("purchase_history", cph)]
        v2_rows += len(cph); v2_params["ca_clean"] = compute_sha256(c_path)
    with conn:
        for tbl, df in tables:
            insert(conn, tbl, df)
    finish_run(conn, run_id, rows_out=len(uph) + len(bph) + v2_rows,
               params={"br_lines_not_in_catalog": br_not_catalog, **v2_params})

    integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
    fk_errors = conn.execute("PRAGMA foreign_key_check").fetchall()
    prov = pd.read_sql_query("SELECT * FROM v_data_provenance ORDER BY tbl, domain, is_synthetic", conn)
    counts = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t, *_ in SCHEMA_TABLES}
    conn.close()

    summary = {
        "db_path": str(db_path.relative_to(ROOT)).replace("\\", "/"),
        "integrity_check": integrity, "foreign_key_errors": len(fk_errors),
        "table_counts": counts, "br_lines_not_in_catalog": br_not_catalog,
        "provenance": prov.to_dict(orient="records"),
    }
    (interim / "load_db_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    # tab_row_counts.tex: tablo × domain × gerçek/sentetik
    piv = prov.assign(kind=np.where(prov["is_synthetic"] == 1, "Sentetik", "Gerçek"))
    piv = piv.pivot_table(index=["tbl", "domain"], columns="kind", values="n", aggfunc="sum", fill_value=0).reset_index()
    for k in ("Gerçek", "Sentetik"):
        if k not in piv.columns:
            piv[k] = 0
    piv = piv.rename(columns={"tbl": "Tablo", "domain": "Alan"})[["Tablo", "Alan", "Gerçek", "Sentetik"]]
    write_latex_table(piv, reports / "tab_row_counts.tex",
                      caption="Veritabanı tablolarında alan ve veri türüne göre satır sayıları (Aşama D sonrası).",
                      label="tab:row_counts", align="llrr",
                      footnote="Stok (inventory) ve test talepleri sonraki aşamalarda sentetik olarak eklenir; bu tablo yükleme anındaki durumu gösterir.")
    write_latex_table(pd.DataFrame(SCHEMA_TABLES, columns=["Tablo", "Amaç", "İlgili gereksinim", "Kaynak"]),
                      reports / "tab_schema_tables.tex", caption="Veri şemasındaki tablolar ve karşıladıkları gereksinimler.",
                      label="tab:schema_tables", align="llll")
    (reports / "er_diagram.mmd").write_text(ER_MMD, encoding="utf-8")
    (reports / "er_diagram.tex").write_text(ER_TEX, encoding="utf-8")

    def cnt(tbl: str, dom: str) -> int:
        r = prov[(prov["tbl"] == tbl) & (prov["domain"] == dom)]["n"]
        return int(r.sum())

    para = (
        f"Temizlenmiş veriler, ortak şemaya sahip tek bir SQLite veritabanına yüklenmiştir. İki kurumun kayıtları birleştirilmemiş, "
        f"her kayıt kendi alanında (\\texttt{{usaid\\_health}} veya \\texttt{{br\\_office}}) tutulmuştur. USAID alanında "
        f"{format_tr_number(cnt('products', 'usaid_health'))} ürün, {format_tr_number(cnt('suppliers', 'usaid_health'))} tedarikçi ve "
        f"{format_tr_number(cnt('purchase_history', 'usaid_health'))} sipariş kalemi; Baton Rouge alanında "
        f"{format_tr_number(cnt('products', 'br_office'))} ürün, {format_tr_number(cnt('suppliers', 'br_office'))} tedarikçi ve "
        f"{format_tr_number(cnt('purchase_history', 'br_office'))} sipariş kalemi bulunmaktadır. Birimi kanonik biçime eşlenemeyen "
        f"{format_tr_number(br_not_catalog)} Baton Rouge kalemi kataloğa ve sipariş geçmişine alınmamıştır. "
        f"Kimlikler sıralı ve deterministik biçimde atanmış, her sipariş kalemi kaynak kayıt kimliğini taşıyacak şekilde saklanmıştır; "
        f"böylece sistemin önerileri ilgili ham kayda kadar izlenebilmektedir. Yükleme sonrasında bütünlük denetimi "
        f"(\\texttt{{integrity\\_check}}) \\texttt{{{integrity}}} sonucunu vermiş, yabancı anahtar denetiminde "
        f"{format_tr_number(len(fk_errors))} ihlal bulunmuştur.\n"
    )
    (reports / "paragraph.tex").write_text(para, encoding="utf-8")
    (reports / "notes.md").write_text(
        "# Aşama D – Veritabanı yükleme notları\n\n"
        "- Komut: `.\\.venv\\Scripts\\python.exe scripts/03_load_db.py`\n"
        f"- Veritabanı: `{summary['db_path']}` (git'e girmez)\n"
        f"- integrity_check: {integrity}; foreign_key_check ihlali: {len(fk_errors)}\n"
        f"- Tablo satırları: {json.dumps(counts, ensure_ascii=False)}\n"
        f"- Kataloğa alınmayan BR kalemi (birim NULL/unknown): {br_not_catalog}\n"
        "- `er_diagram.tex` TikZ ile yazıldı; ana belgede `\\usepackage{tikz}` ve `\\usetikzlibrary{positioning}` gerekir.\n",
        encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if integrity == "ok" and not fk_errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
