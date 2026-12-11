"""Aşama C3 (v2) – California eyaleti satın alma siparişleri (2012–2015) temizleme.

Girdi : data/raw/ca_po_2012_2015.csv (yoksa config/sources.yaml'daki adresten indirilir, SHA-256 doğrulanır)
Çıktı : data/interim/ca_clean.parquet, data/interim/ca_catalog.parquet, data/interim/ca_clean_summary.json
Rapor : reports/03c_clean_california/

Kurallar (CA1–CA8):
  CA1 hassas sütunlar (tedarikçi nitelikleri, posta kodu, konum) okunurken atılır; yalnız sayıları raporlanır
  CA2 yalnız mal alımları (Acquisition Type: IT Goods / NON-IT Goods)
  CA3 UNSPSC segmenti 70 ve üzeri (hizmet segmentleri) ve hizmet ifadeli kalem adları dışlanır
  CA4 kalem adı normalizasyonu (ortak text_norm)
  CA5 miktar > 0 ve birim fiyat > 0 olmayan satırlar dışlanır (0 $ paket bileşenleri dahil)
  CA6 ürün içi IQR dışı fiyatlar silinmeden işaretlenir
  CA7 tamamen aynı satırlar sayılır, tutulur (aynı PO'da tekrar eden kalem gerçek olabilir)
  CA8 ürün kataloğu: name_norm + UNSPSC commodity (kaynakta birim sütunu yok; base_unit='unit')
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tedariq.io_utils import (  # noqa: E402
    compute_sha256, format_tr_number, load_yaml, utc_now_iso, write_latex_table,
)
from tedariq.text_norm import normalize_product_text, normalize_supplier_name  # noqa: E402

SERVICE_RE = re.compile(
    r"\bLABOU?R\b|\bSERVICES?\b|\bREPAIRS?\b|\bINSTALL(?:ATION)?\b|\bMAINTENANCE\b|\bRENTAL\b|\bLEASE\b|"
    r"\bINSPECTION\b|\bFREIGHT\b|\bSHIPPING\b|\bDELIVERY\s+CHARGE|\bTRAINING\b|\bCONSULT|\bSUBSCRIPTION|"
    r"\bWARRANTY\b|\bLICENSE\b|\bHOURLY\b|\bPER\s+HOUR\b|\bSUPPORT\b|\bRENEWAL\b",
    re.IGNORECASE,
)
KEEP_COLS = [
    "Creation Date", "Purchase Date", "Fiscal Year", "Purchase Order Number", "Acquisition Type",
    "Acquisition Method", "Department Name", "Supplier Code", "Supplier Name", "Item Name", "Item Description",
    "Quantity", "Unit Price", "Total Price", "Normalized UNSPSC", "Commodity Title", "Class Title",
    "Family Title", "Segment", "Segment Title",
]


def log_rule(log: list, rid: str, desc: str, before: int, after: int, affected: int | None = None, note: str = "") -> None:
    log.append({"rule_id": rid, "description": desc, "rows_before": before, "rows_after": after,
                "affected": before - after if affected is None else affected, "note": note})


def parse_money(s: pd.Series) -> pd.Series:
    s = s.astype("string").str.strip()
    neg = s.str.startswith("(") & s.str.endswith(")")
    out = pd.to_numeric(s.str.replace(r"[\$,()\s]", "", regex=True), errors="coerce")
    return out.where(~neg.fillna(False), -out)


def ensure_raw(src: dict[str, Any]) -> Path:
    path = ROOT / src["target_file"]
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with requests.get(src["urls"][0], stream=True, timeout=120) as r:
            r.raise_for_status()
            with open(path, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
    sha = compute_sha256(path)
    if sha != src["expected_sha256"]:
        raise SystemExit(f"SHA-256 uyuşmuyor: {sha}")
    return path


def flag_iqr(df: pd.DataFrame, key: list[str], min_obs: int = 4) -> pd.Series:
    g = df.groupby(key)["unit_price"]
    n = g.transform("size")
    qs = g.quantile([0.25, 0.75]).unstack()
    idx = pd.MultiIndex.from_frame(df[key])
    q1 = pd.Series(qs[0.25].reindex(idx).to_numpy(), index=df.index)
    q3 = pd.Series(qs[0.75].reindex(idx).to_numpy(), index=df.index)
    iqr = q3 - q1
    return (n >= min_obs) & ((df["unit_price"] < q1 - 1.5 * iqr) | (df["unit_price"] > q3 + 1.5 * iqr))


def clean_ca(raw: pd.DataFrame, abbrev: dict[str, str]) -> tuple[pd.DataFrame, pd.DataFrame, list, dict]:
    log: list = []
    summary: dict[str, Any] = {"rows_in": int(len(raw))}
    m = raw.copy()
    m["_row"] = np.arange(len(m))

    goods = m["Acquisition Type"].isin(["IT Goods", "NON-IT Goods"])
    summary["ca2_by_type"] = {k: int(v) for k, v in m["Acquisition Type"].value_counts().items()}
    before = len(m); m = m[goods].copy()
    log_rule(log, "CA2", "Yalnız mal alımları (IT Goods, NON-IT Goods) tutuldu; hizmet ve telekom alımları dışlandı", before, len(m))

    seg = pd.to_numeric(m["Normalized UNSPSC"].astype("string").str.slice(0, 2), errors="coerce")
    service_seg = seg >= 70
    no_code = m["Normalized UNSPSC"].isna()
    svc_text = m["Item Name"].fillna("").str.contains(SERVICE_RE)
    drop = service_seg | no_code | svc_text
    summary["ca3"] = {"service_segment": int(service_seg.sum()), "no_unspsc": int(no_code.sum()),
                      "service_text": int((svc_text & ~service_seg & ~no_code).sum())}
    before = len(m); m = m[~drop].copy()
    log_rule(log, "CA3", "UNSPSC hizmet segmentleri (70+), UNSPSC kodu boş ve hizmet ifadeli kalemler dışlandı", before, len(m),
             note=json.dumps(summary["ca3"], ensure_ascii=False))

    uniq = m["Item Name"].fillna("").unique()
    nmap = {u: normalize_product_text(str(u).upper(), abbrev_map=abbrev) for u in uniq}
    m["name_norm"] = m["Item Name"].fillna("").map(nmap)
    empty = m["name_norm"].str.len() < 2
    before = len(m); m = m[~empty].copy()
    log_rule(log, "CA4", "Kalem adları normalize edildi; boş/anlamsız adlar dışlandı", before, len(m),
             note=f"benzersiz_ham={len(uniq)}, benzersiz_normalize={m['name_norm'].nunique()}")

    m["quantity"] = pd.to_numeric(m["Quantity"].astype("string").str.replace(",", "", regex=False), errors="coerce")
    m["unit_price"] = parse_money(m["Unit Price"])
    m["line_value"] = parse_money(m["Total Price"])
    bad_q = m["quantity"].isna() | (m["quantity"] <= 0)
    bad_p = m["unit_price"].isna() | (m["unit_price"] <= 0)
    no_sup = m["Supplier Code"].isna() | m["Supplier Name"].isna()
    summary["ca5"] = {"bad_quantity": int(bad_q.sum()), "zero_or_bad_price": int((bad_p & ~bad_q).sum()),
                      "no_supplier": int((no_sup & ~bad_q & ~bad_p).sum())}
    before = len(m); m = m[~(bad_q | bad_p | no_sup)].copy()
    log_rule(log, "CA5", "Miktarı 0/boş, birim fiyatı 0/boş veya tedarikçisi boş satırlar dışlandı", before, len(m),
             note=json.dumps(summary["ca5"], ensure_ascii=False))

    m["unspsc"] = m["Normalized UNSPSC"].astype("string").str.replace(r"\.0$", "", regex=True)
    m["base_unit"] = "unit"
    m["price_outlier_iqr"] = flag_iqr(m, ["name_norm", "unspsc"])
    summary["ca6_iqr_flagged"] = int(m["price_outlier_iqr"].sum())
    log_rule(log, "CA6", "Ürün içi IQR dışı birim fiyatlar silinmeden işaretlendi", len(m), len(m),
             affected=summary["ca6_iqr_flagged"])

    content = ["Purchase Order Number", "Item Name", "Quantity", "Unit Price", "Supplier Code"]
    ident = m.duplicated(subset=content, keep="first")
    summary["ca7_identical_lines"] = int(ident.sum())
    log_rule(log, "CA7", "Aynı PO içinde tamamen aynı kalemler sayıldı, tutuldu", len(m), len(m), affected=summary["ca7_identical_lines"])

    m["order_date"] = pd.to_datetime(m["Creation Date"], format="%m/%d/%Y", errors="coerce")
    m["purchase_date"] = pd.to_datetime(m["Purchase Date"], format="%m/%d/%Y", errors="coerce")
    smap = {v: normalize_supplier_name(v) for v in m["Supplier Name"].dropna().unique()}
    m["supplier_name_norm"] = m["Supplier Name"].map(smap)
    m = m.sort_values("_row")
    m["po_seq"] = m.groupby("Purchase Order Number").cumcount() + 1
    m["source_record_id"] = "CAG-L-" + m["Purchase Order Number"].astype(str) + "-" + m["po_seq"].astype(str)
    assert m["source_record_id"].is_unique

    cat = (m.groupby(["name_norm", "unspsc"])
           .agg(n_lines=("source_record_id", "size"), n_suppliers=("Supplier Code", "nunique"),
                median_unit_price=("unit_price", "median"), example_name_raw=("Item Name", "first"),
                segment=("Segment Title", "first"), commodity=("Commodity Title", "first"))
           .reset_index())
    cat.insert(0, "product_key", [f"CAG-P-{i:06d}" for i in range(1, len(cat) + 1)])
    sp = cat["n_suppliers"]
    summary["ca8"] = {
        "products": int(len(cat)), "suppliers": int(m["Supplier Code"].nunique()),
        "products_with_2plus_suppliers": int((sp >= 2).sum()), "products_with_3plus_suppliers": int((sp >= 3).sum()),
        "lines_on_multi_supplier_products": int(cat.loc[sp >= 2, "n_lines"].sum()),
    }
    log_rule(log, "CA8", "Ürün kataloğu oluşturuldu (aynı name_norm + UNSPSC tek ürün)", len(m), len(m), affected=len(cat),
             note=json.dumps(summary["ca8"], ensure_ascii=False))

    clean = m.rename(columns={"Purchase Order Number": "po_number", "Supplier Code": "supplier_code",
                              "Supplier Name": "supplier_name_raw", "Item Name": "name_raw",
                              "Item Description": "item_description", "Department Name": "department",
                              "Acquisition Method": "acquisition_method", "Fiscal Year": "fiscal_year",
                              "Segment Title": "segment_title", "Family Title": "family_title",
                              "Class Title": "class_title", "Commodity Title": "commodity_title"})[
        ["source_record_id", "po_number", "po_seq", "order_date", "purchase_date", "fiscal_year", "department",
         "acquisition_method", "supplier_code", "supplier_name_raw", "supplier_name_norm", "name_raw",
         "item_description", "name_norm", "unspsc", "segment_title", "family_title", "class_title",
         "commodity_title", "quantity", "base_unit", "unit_price", "line_value", "price_outlier_iqr"]
    ].reset_index(drop=True)
    summary["rows_out"] = int(len(clean))
    return clean, cat, log, summary


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    settings = load_yaml(ROOT / "config" / "settings.yaml")
    src = load_yaml(ROOT / "config" / "sources.yaml")["sources"]["ca_po"]
    path = ensure_raw(src)
    interim = ROOT / settings["paths"]["interim_dir"]
    rep = ROOT / settings["paths"]["reports_dir"] / "03c_clean_california"
    rep.mkdir(parents=True, exist_ok=True)

    header = pd.read_csv(path, nrows=0).columns.tolist()
    dropped = [c for c in header if c not in KEEP_COLS]
    raw = pd.read_csv(path, usecols=KEEP_COLS, dtype=str, low_memory=False)
    abbrev = settings.get("abbreviations") or {}
    clean, cat, log, summary = clean_ca(raw, abbrev)
    summary["ca1_dropped_columns"] = len(dropped)
    log.insert(0, {"rule_id": "CA1", "description": "Tedarikçi nitelik, posta kodu ve konum sütunları okunurken atıldı",
                   "rows_before": len(raw), "rows_after": len(raw), "affected": len(dropped), "note": "sütun sayısı"})
    clean.to_parquet(interim / "ca_clean.parquet", index=False)
    cat.to_parquet(interim / "ca_catalog.parquet", index=False)
    summary["generated_at_utc"] = utc_now_iso()
    summary["input_sha256"] = compute_sha256(path)
    (interim / "ca_clean_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    df_log = pd.DataFrame(log)
    df_log.to_csv(rep / "cleaning_log.csv", index=False, encoding="utf-8")
    write_latex_table(
        df_log[["rule_id", "description", "rows_before", "rows_after", "affected"]].rename(columns={
            "rule_id": "Kural", "description": "Açıklama", "rows_before": "Önce", "rows_after": "Sonra", "affected": "Etkilenen"}),
        rep / "tab_cleaning_ca.tex", caption="California satın alma verisi temizleme kuralları ve satır sayıları (CA1–CA8).",
        label="tab:cleaning_ca", align="llrrr",
        footnote="CA1 satırında atılan sütun sayısı, CA6 ve CA7'de işaretlenen satır, CA8'de ürün sayısı verilmiştir.")

    seg = (clean.groupby("segment_title").agg(lines=("source_record_id", "size"), suppliers=("supplier_code", "nunique"),
                                              products=("name_norm", "nunique")).sort_values("lines", ascending=False))
    multi = cat[cat["n_suppliers"] >= 2].groupby("segment").size()
    seg["multi"] = multi.reindex(seg.index).fillna(0).astype(int)
    seg.to_csv(rep / "segments.csv", encoding="utf-8")
    top = seg.head(15).reset_index()
    top["segment_title"] = top["segment_title"].str.slice(0, 50)
    write_latex_table(
        top.rename(columns={"segment_title": "UNSPSC segmenti", "lines": "Kalem", "products": "Ürün",
                            "suppliers": "Tedarikçi", "multi": "En az 2 tedarikçili ürün"}),
        rep / "tab_ca_segments.tex", caption="California mal alımlarında en çok kalem içeren 15 UNSPSC segmenti.",
        label="tab:ca_segments", align="lrrrr")

    c8 = summary["ca8"]
    para = (
        f"Üçüncü veri kaynağı olarak California eyaletinin 2012–2015 mali yıllarına ait {format_tr_number(summary['rows_in'])} "
        f"satırlık satın alma siparişi verisi kullanılmıştır. Tedarikçinin sahiplik niteliklerini ve konumunu taşıyan sütunlar "
        f"okunurken atılmış, yalnız mal alımları tutulmuş, UNSPSC hizmet segmentleri ve hizmet ifadeli kalemler dışlanmıştır. "
        f"Miktarı veya birim fiyatı geçersiz satırlar çıkarıldıktan sonra kalan {format_tr_number(summary['rows_out'])} kalem, "
        f"{format_tr_number(c8['suppliers'])} tedarikçiye ait {format_tr_number(c8['products'])} ürünlük bir katalog oluşturmuştur; "
        f"bu ürünlerin {format_tr_number(c8['products_with_2plus_suppliers'])} tanesinin en az iki tedarikçisi bulunmaktadır. "
        f"Kaynakta ölçü birimi ve teslim tarihi bulunmadığından fiyat karşılaştırması aynı ad ve UNSPSC koduna sahip kalemlerle "
        f"sınırlı tutulmuş, teslim ölçütleri eksik ölçüt olarak ele alınmıştır.\n")
    (rep / "paragraph.tex").write_text(para, encoding="utf-8")
    (rep / "notes.md").write_text(
        "# Aşama C3 – California (v2)\n\n- Komut: `.\\.venv\\Scripts\\python.exe scripts/02c_clean_california.py`\n"
        f"- Özet: ```{json.dumps(summary, ensure_ascii=False)}```\n"
        "- Sınırlılık: birim sütunu yok (base_unit='unit'); gerçek kişi tedarikçiler ayırt edilemiyor, kişi adı raporlanmaz.\n",
        encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
