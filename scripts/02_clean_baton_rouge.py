"""
TedarIQ – Aşama C: Baton Rouge ofis malzemesi / yazıcı sarfı alt kümesi
(scripts/02_clean_baton_rouge.py)

Kurallar B1–B7; girdi data/interim/br_raw.parquet (hassas sütunlar Aşama A'da düşürüldü).
Çıktılar: data/interim/br_office_clean.parquet, data/interim/br_catalog.parquet,
reports/03_clean_br/.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path
from typing import Any, Optional

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from tedariq.io_utils import (  # noqa: E402
    compute_sha256,
    format_tr_number,
    load_yaml,
    log_rule,
    utc_now_iso,
    write_latex_table,
)
from tedariq.text_norm import normalize_product_text, normalize_supplier_name  # noqa: E402

# Kâğıt boyutu kalıpları kısaltma sözlüğünden önce uygulanır
# (sayı-birim ayrıştırması "8.5X11" belirtecini böldüğü için sözlükte yakalanamaz).
_SIZE_PATTERNS = [
    (re.compile(r"\b8(?:\.5|\s*-?\s*1/2)\s*[X×]\s*11\b"), " LETTER SIZE "),
    (re.compile(r"\b8(?:\.5|\s*-?\s*1/2)\s*[X×]\s*14\b"), " LEGAL SIZE "),
    (re.compile(r"\b11\s*[X×]\s*17\b"), " TABLOID SIZE "),
]
_ITEM_PREFIX_RE = re.compile(r"^\s*ITEM\s*:\s*", re.IGNORECASE)
_SUPPLIER_PART_RE = re.compile(r"SUPPLIER\s+PART\s+NO.*$", re.IGNORECASE)


def parse_money(series: pd.Series) -> pd.Series:
    """'$1,234.56' biçimini float'a çevirir; parantezli değerler negatif kabul edilir."""
    s = series.astype("string").str.strip()
    neg = s.str.startswith("(") & s.str.endswith(")")
    s = s.str.replace(r"[\$,()\s]", "", regex=True)
    out = pd.to_numeric(s, errors="coerce")
    return out.where(~neg.fillna(False), -out)


def parse_br_date(series: pd.Series) -> pd.Series:
    dt = pd.to_datetime(series, format="%m/%d/%Y", errors="coerce")
    return dt.dt.strftime("%Y-%m-%d").where(dt.notna(), None)


def prepare_description(text: Any) -> str:
    """Baton Rouge'a özgü ön temizlik: HTML varlıkları, 'ITEM:' öneki, tedarikçi parça no. kuyruğu, kâğıt boyutu."""
    if text is None or (isinstance(text, float) and np.isnan(text)):
        return ""
    s = str(text)
    for _ in range(3):  # '&amp;amp;' gibi çift kodlamalar
        s = html.unescape(s)
    s = _ITEM_PREFIX_RE.sub("", s)
    s = _SUPPLIER_PART_RE.sub("", s)
    s = s.upper()
    for pat, rep in _SIZE_PATTERNS:
        s = pat.sub(rep, s)
    return s


def classify_office(
    desc_upper: pd.Series,
    commodity_code: pd.Series,
    cfg: dict[str, Any],
) -> tuple[pd.Series, pd.Series]:
    """Her satır için (ofis_mi, eşleşme_kaynağı) döner. Kaynak: 'code:615', 'printer:203', 'kw:paper'."""
    prefix = commodity_code.astype("string").str.strip().str[:3]
    has_code = prefix.notna() & (prefix != "")
    source = pd.Series(pd.NA, index=desc_upper.index, dtype="object")

    primary = has_code & prefix.isin(cfg["primary_commodity_prefixes"])
    source[primary] = "code:" + prefix[primary]

    printer_re = re.compile(cfg["printer_supply_regex"], re.IGNORECASE)
    printer = (
        has_code
        & prefix.isin(cfg["printer_supply_prefixes"])
        & desc_upper.str.contains(printer_re, na=False)
    )
    source[printer & source.isna()] = "printer:" + prefix[printer & source.isna()]

    neg_re = re.compile(cfg["negative_regex"], re.IGNORECASE)
    no_code = ~has_code
    negative = desc_upper.str.contains(neg_re, na=False)
    for kw, pat in cfg["keyword_patterns"].items():
        hit = no_code & source.isna() & ~negative & desc_upper.str.contains(re.compile(pat, re.IGNORECASE), na=False)
        source[hit] = f"kw:{kw}"
    return source.notna(), source


def map_unit(series: pd.Series, unit_map: dict[str, str]) -> pd.Series:
    s = series.astype("string").str.strip().str.upper()
    mapped = s.map({k.upper(): v for k, v in unit_map.items()})
    out = mapped.astype("object")
    out[s.isna() | (s == "")] = None
    out[(s.notna()) & (s != "") & mapped.isna()] = "unknown"
    return out


def flag_iqr_outliers(df: pd.DataFrame, min_obs: int = 4) -> pd.Series:
    """Aynı ürün (name_norm + base_unit) içinde IQR dışı birim fiyatları işaretler; silmez."""
    flag = pd.Series(False, index=df.index)
    valid = df["unit_price"].notna() & df["base_unit"].notna()
    grp = df[valid].groupby(["name_norm", "base_unit"])["unit_price"]
    counts = grp.transform("size")
    sub = df.loc[valid, ["name_norm", "base_unit"]]
    qs = grp.quantile([0.25, 0.75]).unstack()
    idx = pd.MultiIndex.from_frame(sub)
    q1 = pd.Series(qs[0.25].reindex(idx).to_numpy(), index=sub.index)
    q3 = pd.Series(qs[0.75].reindex(idx).to_numpy(), index=sub.index)
    iqr = q3 - q1
    price = df.loc[valid, "unit_price"]
    out = (counts >= min_obs) & ((price < q1 - 1.5 * iqr) | (price > q3 + 1.5 * iqr))
    flag[out.index] = out
    return flag


def clean_br_dataframe(
    raw: pd.DataFrame,
    *,
    col_cfg: dict[str, Any],
    abbrev_map: Optional[dict[str, str]] = None,
    scope: str = "office",
) -> tuple[pd.DataFrame, pd.DataFrame, list[dict[str, Any]], dict[str, Any]]:
    log: list[dict[str, Any]] = []
    c = col_cfg["columns"]
    fog = col_cfg["fog4_exclusions"]
    summary: dict[str, Any] = {"rows_in": int(len(raw))}

    is_h = raw[c["record_type"]] == "H"
    H = raw[is_h]
    D = raw[raw[c["record_type"]] == "D"]
    summary["h_rows"] = int(len(H))
    summary["d_rows"] = int(len(D))

    # B2: D kalemleri H başlığıyla birleştirilir (tarih, tedarikçi, sınıf başlıktan)
    head_cols = {
        c["po_number"]: "po_number",
        c["order_date"]: "order_date_raw",
        c["supplier_name_raw"]: "supplier_name_raw",
        c["vendor_class"]: "vendor_class",
        c["independent_contractor"]: "independent_contractor",
    }
    Hh = H[list(head_cols)].rename(columns=head_cols)
    Dd = D[[c["po_number"], c["item_number"], c["item_description"], c["document_description"],
            c["quantity"], c["unit"], c["unit_price"], c["line_value"],
            c["commodity_code"], c["commodity_description"]]].rename(columns={
        c["po_number"]: "po_number",
        c["item_number"]: "item_number",
        c["item_description"]: "name_raw",
        c["document_description"]: "document_description",
        c["quantity"]: "quantity_raw",
        c["unit"]: "unit_raw",
        c["unit_price"]: "unit_price_raw",
        c["line_value"]: "line_value_raw",
        c["commodity_code"]: "commodity_code",
        c["commodity_description"]: "commodity_description",
    })
    m = Dd.merge(Hh, on="po_number", how="left", indicator=True)
    unmatched = int((m["_merge"] != "both").sum())
    m = m[m["_merge"] == "both"].drop(columns="_merge")
    log_rule(log, "B2", "Kalem (D) satırları aynı PO numaralı başlık (H) satırıyla birleştirildi; eşleşmeyenler dışlandı",
             len(Dd), len(m), affected=unmatched)
    summary["b2_unmatched"] = unmatched

    # B1: FOG4 – tek kişilik işletme ve gerçek kişi olabilecek yükleniciler
    sole = m["vendor_class"] == fog["class_equals"]
    indiv = m["vendor_class"].isna() & (m["independent_contractor"] == fog["independent_contractor_when_class_empty"])
    before = len(m)
    summary["b1_sole_rows"] = int(sole.sum())
    summary["b1_sole_suppliers"] = int(m.loc[sole, "supplier_name_raw"].nunique())
    summary["b1_indiv_rows"] = int(indiv.sum())
    summary["b1_indiv_suppliers"] = int(m.loc[indiv, "supplier_name_raw"].nunique())
    m = m[~(sole | indiv)].copy()
    log_rule(log, "B1", "Tek kişilik işletme kayıtları ve sınıfı boş bağımsız yüklenici kayıtları dışlandı (FOG4)",
             before, len(m),
             note=f"SOLE={summary['b1_sole_rows']}, sınıfı boş bağımsız yüklenici={summary['b1_indiv_rows']} (yalnız kalem satırları)")

    # B3: Kapsam filtresi. office: ofis malzemesi / yazıcı sarfı; general: ofis dışı mal alımları (NIGP < 900)
    uniq_desc = m["name_raw"].dropna().unique()
    prep_map = {d: prepare_description(d) for d in uniq_desc}
    m["desc_prepared"] = m["name_raw"].map(prep_map).fillna("")
    is_office, source = classify_office(m["desc_prepared"], m["commodity_code"], col_cfg["office_filter"])
    before = len(m)
    if scope == "office":
        m["office_match_source"] = source
        keep_mask = is_office
        rule_text = "Ofis malzemesi / yazıcı sarfı filtresi (emtia kodu; kod boşsa anahtar kelime) uygulandı"
    elif scope == "general":
        gcfg = col_cfg["general_filter"]
        prefix = m["commodity_code"].astype("string").str.strip().str[:3]
        num = pd.to_numeric(prefix, errors="coerce")
        goods = num.notna() & (num <= gcfg["goods_max_prefix"]) & ~prefix.isin(gcfg["exclude_prefixes"])
        service_re = re.compile(gcfg["service_regex"], re.IGNORECASE)
        service_like = m["desc_prepared"].str.contains(service_re, na=False)
        no_supplier = m["supplier_name_raw"].isna()
        keep_mask = goods & ~is_office & ~service_like & ~no_supplier
        summary["b3_general_excluded"] = {
            "no_supplier_name": int((goods & ~is_office & ~service_like & no_supplier).sum()),
            "office_lines": int(is_office.sum()),
            "no_or_service_code": int((~goods & ~is_office).sum()),
            "service_like_text": int((goods & ~is_office & service_like).sum()),
        }
        m["office_match_source"] = "nigp:" + prefix.fillna("")
        source = m.loc[keep_mask, "office_match_source"]
        rule_text = "Ofis dışı mal alımı filtresi: NIGP emtia kodu 900 altı (hizmet kodları hariç), ofis kalemleri, hizmet ifadeli açıklamalar ve tedarikçisi boş satırlar dışlandı"
    else:
        raise ValueError(f"bilinmeyen kapsam: {scope}")
    summary["b3_match_source_counts"] = {k: int(v) for k, v in source.value_counts().items()}
    m = m[keep_mask].copy()
    log_rule(log, "B3", rule_text, before, len(m))

    # B4: Açıklama normalizasyonu (ham metin name_raw'da korunur)
    norm_map = {d: normalize_product_text(d, abbrev_map=abbrev_map) for d in m["desc_prepared"].unique()}
    m["name_norm"] = m["desc_prepared"].map(norm_map)
    empty_name = m["name_norm"] == ""
    before = len(m)
    m = m[~empty_name].copy()
    log_rule(log, "B4", "Açıklamalar normalize edildi (HTML varlıkları, kâğıt boyutu, kısaltma sözlüğü, sayı-birim ayrımı); boş açıklama dışlandı",
             before, len(m), affected=int(m["name_norm"].ne(m["name_raw"].str.lower()).sum()) + int(empty_name.sum()),
             note=f"boş_açıklama={int(empty_name.sum())}, benzersiz_ham={m['name_raw'].nunique()}, benzersiz_normalize={m['name_norm'].nunique()}")

    # B5: Birim eşleme
    m["base_unit"] = map_unit(m["unit_raw"], col_cfg["unit_map"])
    n_null_unit = int(m["base_unit"].isna().sum())
    n_unknown = int((m["base_unit"] == "unknown").sum())
    summary["b5_unit_null"] = n_null_unit
    summary["b5_unit_unknown"] = n_unknown
    summary["b5_unknown_unit_values"] = {
        str(k): int(v) for k, v in m.loc[m["base_unit"] == "unknown", "unit_raw"].str.upper().value_counts().head(15).items()
    }
    log_rule(log, "B5", "Birimler kanonik birime eşlendi; eşlenemeyen 'unknown', boş birim NULL (satır korunur, katalog dışı)",
             len(m), len(m), affected=n_null_unit + n_unknown,
             note=f"NULL={n_null_unit}, unknown={n_unknown}")

    # B6: Miktar ve fiyat geçerliliği; IQR aykırıları yalnız işaretlenir
    m["quantity"] = pd.to_numeric(m["quantity_raw"].astype("string").str.replace(",", "", regex=False), errors="coerce")
    m["unit_price"] = parse_money(m["unit_price_raw"])
    m["line_value"] = parse_money(m["line_value_raw"])
    bad = m["quantity"].isna() | (m["quantity"] <= 0) | (m["unit_price"] < 0)
    before = len(m)
    summary["b6_bad_qty"] = int((m["quantity"].isna() | (m["quantity"] <= 0)).sum())
    summary["b6_neg_price"] = int((m["unit_price"] < 0).sum())
    m = m[~bad].copy()
    catalogable = m["base_unit"].notna() & (m["base_unit"] != "unknown")
    m["price_outlier_iqr"] = False
    m.loc[catalogable, "price_outlier_iqr"] = flag_iqr_outliers(m[catalogable])
    summary["b6_iqr_flagged"] = int(m["price_outlier_iqr"].sum())
    log_rule(log, "B6", "quantity <= 0 veya unit_price < 0 dışlandı; ürün içi IQR dışı fiyatlar silinmeden işaretlendi",
             before, len(m), note=f"geçersiz_miktar={summary['b6_bad_qty']}, negatif_fiyat={summary['b6_neg_price']}, IQR_işaretli={summary['b6_iqr_flagged']}")

    # Ortak alanlar
    m["order_date"] = parse_br_date(m["order_date_raw"])
    sup_map = {v: normalize_supplier_name(v) for v in m["supplier_name_raw"].dropna().unique()}
    m["supplier_name_norm"] = m["supplier_name_raw"].map(sup_map)
    id_prefix = "BRO" if scope == "office" else "BRG"
    m["source_record_id"] = f"{id_prefix}-L-" + m["po_number"].astype(str) + "-" + m["item_number"].astype(str)

    # B8: Aynı PO + kalem numarasıyla birden çok kez gelen kalemler (kaynak kimliği tekil olmalı)
    dup = m["source_record_id"].duplicated(keep="first")
    content_cols = ["source_record_id", "name_raw", "quantity", "unit_price", "line_value", "supplier_name_raw"]
    identical = m.duplicated(subset=content_cols, keep="first")
    before = len(m)
    summary["b8_duplicate_lines"] = int(dup.sum())
    summary["b8_conflicting_duplicates"] = int((dup & ~identical).sum())
    m = m[~dup].copy()
    log_rule(log, "B8", "Aynı PO ve kalem numarasıyla yinelenen kalemlerden ilki tutuldu",
             before, len(m), note=f"içerik_aynı={int((dup & identical).sum())}, içerik_farklı={summary['b8_conflicting_duplicates']}")
    m["in_catalog"] = catalogable.loc[m.index]

    # B7: Ürün kataloğu (name_norm + base_unit)
    cat_src = m[m["in_catalog"]]
    catalog = (
        cat_src.groupby(["name_norm", "base_unit"])
        .agg(
            n_lines=("source_record_id", "size"),
            n_suppliers=("supplier_name_norm", "nunique"),
            median_unit_price=("unit_price", "median"),
            example_name_raw=("name_raw", "first"),
            match_source=("office_match_source", lambda x: x.mode().iat[0]),
        )
        .reset_index()
    )
    catalog.insert(0, "product_key", [f"{id_prefix}-P-{i:06d}" for i in range(1, len(catalog) + 1)])
    sup_per_prod = catalog["n_suppliers"]
    prod_per_sup = cat_src.groupby("supplier_name_norm")["name_norm"].nunique()
    summary["b7"] = {
        "catalog_lines": int(len(cat_src)),
        "products": int(len(catalog)),
        "suppliers": int(cat_src["supplier_name_norm"].nunique()),
        "products_with_2plus_suppliers": int((sup_per_prod >= 2).sum()),
        "products_single_supplier": int((sup_per_prod == 1).sum()),
        "suppliers_per_product_median": float(sup_per_prod.median()) if len(catalog) else None,
        "suppliers_per_product_max": int(sup_per_prod.max()) if len(catalog) else None,
        "products_per_supplier_median": float(prod_per_sup.median()) if len(prod_per_sup) else None,
        "products_per_supplier_max": int(prod_per_sup.max()) if len(prod_per_sup) else None,
    }
    log_rule(log, "B7", "Ürün kataloğu oluşturuldu (aynı name_norm + base_unit tek ürün)",
             len(m), len(m), affected=len(catalog),
             note=f"katalog_satırı={len(cat_src)}, ürün={len(catalog)}, ≥2 tedarikçili ürün={summary['b7']['products_with_2plus_suppliers']}")

    keep = ["source_record_id", "po_number", "item_number", "order_date", "supplier_name_raw", "supplier_name_norm",
            "name_raw", "name_norm", "commodity_code", "commodity_description", "office_match_source",
            "quantity", "unit_raw", "base_unit", "unit_price", "line_value", "price_outlier_iqr", "in_catalog"]
    clean = m[keep].reset_index(drop=True)
    summary["rows_out"] = int(len(clean))
    summary["suppliers_out"] = int(clean["supplier_name_norm"].nunique())
    return clean, catalog, log, summary


def main_office() -> int:
    settings = load_yaml(ROOT / "config" / "settings.yaml")
    col_cfg = load_yaml(ROOT / "config" / "column_map.yaml")["br_office"]
    interim_dir = ROOT / settings["paths"]["interim_dir"]
    reports_dir = ROOT / settings["paths"]["reports_dir"] / "03_clean_br"
    reports_dir.mkdir(parents=True, exist_ok=True)

    raw_path = interim_dir / "br_raw.parquet"
    raw = pd.read_parquet(raw_path)
    abbrev = settings.get("abbreviations") or {}
    clean, catalog, log, summary = clean_br_dataframe(raw, col_cfg=col_cfg, abbrev_map=abbrev)

    clean.to_parquet(interim_dir / "br_office_clean.parquet", index=False)
    catalog.to_parquet(interim_dir / "br_catalog.parquet", index=False)
    summary["generated_at_utc"] = utc_now_iso()
    summary["input_sha256"] = compute_sha256(raw_path)
    (interim_dir / "br_office_clean_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    # cleaning_log.csv + tab_cleaning_br.tex
    df_log = pd.DataFrame(log)
    df_log.to_csv(reports_dir / "cleaning_log.csv", index=False, encoding="utf-8")
    write_latex_table(
        df_log[["rule_id", "description", "rows_before", "rows_after", "affected"]].rename(columns={
            "rule_id": "Kural", "description": "Açıklama", "rows_before": "Önce", "rows_after": "Sonra", "affected": "Etkilenen"}),
        reports_dir / "tab_cleaning_br.tex",
        caption="Baton Rouge ofis malzemesi alt kümesi temizleme kuralları ve satır sayıları (B1–B8).",
        label="tab:cleaning_br",
        align="llrrr",
        footnote="Satır sayıları kalem (D) satırlarıdır. B4 ve B5'te etkilenen sayı değiştirilen veya işaretlenen satırları gösterir; B7 satırında ürün sayısı verilmiştir; B8 tekilleştirme katalog oluşturulmadan önce uygulanmıştır.",
    )

    # tab_office_keywords.tex (eşleşme kaynağı | satır)
    src_counts = summary["b3_match_source_counts"]
    def _label(k: str) -> tuple[str, str]:
        kind, val = k.split(":", 1)
        return {"code": "Emtia kodu öneki", "printer": "Yazıcı sarfı (kod + toner/kartuş)", "kw": "Anahtar kelime (kod boş)"}[kind], val
    rows = [{"Kaynak": _label(k)[0], "Kod / kelime": _label(k)[1], "Satır": v} for k, v in src_counts.items()]
    kw_df = pd.DataFrame(rows).sort_values(["Kaynak", "Satır"], ascending=[True, False])
    kw_df.to_csv(reports_dir / "office_match_sources.csv", index=False, encoding="utf-8")
    write_latex_table(
        kw_df, reports_dir / "tab_office_keywords.tex",
        caption="Baton Rouge ofis malzemesi filtresinde eşleşme kaynağına göre kalem sayıları.",
        label="tab:office_keywords", align="llr",
        footnote="Bir satır yalnız bir kaynağa sayılır; öncelik sırası emtia kodu, yazıcı sarfı, anahtar kelimedir.",
    )

    # ONAY NOKTASI 2 için örnekler (rapora girmez, notlara)
    samples = (
        clean.sample(frac=1.0, random_state=settings["seed"])
        .groupby("office_match_source")
        .head(10)
        .sort_values("office_match_source")
        [["office_match_source", "name_raw", "commodity_description"]]
    )
    samples.to_csv(reports_dir / "office_match_samples.csv", index=False, encoding="utf-8")

    # abbrev_dictionary.csv
    pd.DataFrame(
        [{"kisaltma": k, "acilim": v} for k, v in abbrev.items()]
        + [{"kisaltma": "8.5X11 / 8 1/2 X 11", "acilim": "letter size"},
           {"kisaltma": "8.5X14 / 8 1/2 X 14", "acilim": "legal size"},
           {"kisaltma": "11X17", "acilim": "tabloid size"}]
    ).to_csv(reports_dir / "abbrev_dictionary.csv", index=False, encoding="utf-8")

    # tab_br_catalog_summary.tex
    b7 = summary["b7"]
    cat_rows = [
        {"Gösterge": "Ofis alt kümesindeki kalem satırı", "Değer": summary["rows_out"]},
        {"Gösterge": "Kataloğa giren kalem satırı (birimi eşlenen)", "Değer": b7["catalog_lines"]},
        {"Gösterge": "Benzersiz ürün (name_norm + base_unit)", "Değer": b7["products"]},
        {"Gösterge": "Tedarikçi", "Değer": b7["suppliers"]},
        {"Gösterge": "En az iki tedarikçisi olan ürün", "Değer": b7["products_with_2plus_suppliers"]},
        {"Gösterge": "Tek tedarikçili ürün", "Değer": b7["products_single_supplier"]},
        {"Gösterge": "Ürün başına tedarikçi (medyan / en çok)", "Değer": f"{format_tr_number(b7['suppliers_per_product_median'], 1)} / {format_tr_number(b7['suppliers_per_product_max'])}"},
        {"Gösterge": "Tedarikçi başına ürün (medyan / en çok)", "Değer": f"{format_tr_number(b7['products_per_supplier_median'], 1)} / {format_tr_number(b7['products_per_supplier_max'])}"},
        {"Gösterge": "IQR dışı işaretlenen fiyat (silinmedi)", "Değer": summary["b6_iqr_flagged"]},
    ]
    write_latex_table(
        pd.DataFrame(cat_rows), reports_dir / "tab_br_catalog_summary.tex",
        caption="Baton Rouge ofis malzemesi ürün kataloğu özeti.", label="tab:br_catalog_summary", align="lr",
    )

    n_code = sum(v for k, v in src_counts.items() if k.startswith("code:"))
    n_printer = sum(v for k, v in src_counts.items() if k.startswith("printer:"))
    n_kw = sum(v for k, v in src_counts.items() if k.startswith("kw:"))
    para = (
        f"Baton Rouge satın alma verisinde {format_tr_number(summary['d_rows'])} kalem satırı, aynı sipariş numaralı başlık satırlarıyla "
        f"birleştirilmiş; sipariş tarihi ve tedarikçi başlıktan, ürün, miktar ve fiyat kalemden alınmıştır. "
        f"Kişisel veri koruması gereği cinsiyet ve etnik kökeni doğrudan ya da dolaylı taşıyan sütunlar veri okunurken atılmış, "
        f"tek kişilik işletmelere ve gerçek kişi olabilecek yüklenicilere ait "
        f"{format_tr_number(summary['b1_sole_rows'] + summary['b1_indiv_rows'])} kalem satırı analiz dışında bırakılmıştır; "
        f"bu kayıtların yalnız sayısı raporlanmıştır. "
        f"Ofis malzemesi ve yazıcı sarfı kalemleri öncelikle emtia koduna göre belirlenmiş "
        f"({format_tr_number(n_code)} satır), yazıcı aksesuar kodlarında yalnız toner ve kartuş kalemleri alınmış "
        f"({format_tr_number(n_printer)} satır), emtia kodu boş olan satırlarda ise anahtar kelime eşleşmesine başvurulmuştur "
        f"({format_tr_number(n_kw)} satır). "
        f"Açıklamalar kısaltma sözlüğü ve kâğıt boyutu kalıplarıyla normalize edildikten sonra elde edilen "
        f"{format_tr_number(summary['rows_out'])} kalemden birimi eşlenebilen {format_tr_number(b7['catalog_lines'])} satır, "
        f"{format_tr_number(b7['products'])} ürünlük bir katalog oluşturmuştur; bu ürünlerin "
        f"{format_tr_number(b7['products_with_2plus_suppliers'])} tanesinin en az iki tedarikçisi bulunmaktadır. "
        f"Veri setinde teslim tarihi bulunmadığından bu alanda teslim ölçütleri eksik ölçüt olarak ele alınmaktadır.\n"
    )
    (reports_dir / "paragraph.tex").write_text(para, encoding="utf-8")

    notes = f"""# Aşama C – Baton Rouge ofis alt kümesi notları

- Komut: `.\\.venv\\Scripts\\python.exe scripts/02_clean_baton_rouge.py`
- Girdi: `data/interim/br_raw.parquet` ({format_tr_number(summary['rows_in'])} satır; H {format_tr_number(summary['h_rows'])} / D {format_tr_number(summary['d_rows'])})
- B2 eşleşmeyen kalem: {summary['b2_unmatched']}
- B1 FOG4 (kalem satırı): SOLE {summary['b1_sole_rows']} ({summary['b1_sole_suppliers']} tedarikçi); sınıfı boş bağımsız yüklenici {summary['b1_indiv_rows']} ({summary['b1_indiv_suppliers']} tedarikçi). Profil sayıları (8.175 / 2.792) H+D satırlarını kapsar; buradakiler yalnız D satırlarıdır.
- B3 eşleşme kaynakları: {json.dumps(src_counts, ensure_ascii=False)}
- B5 birim: NULL {summary['b5_unit_null']}, unknown {summary['b5_unit_unknown']}; en sık eşlenemeyen birimler: {json.dumps(summary['b5_unknown_unit_values'], ensure_ascii=False)}
- B6: geçersiz miktar {summary['b6_bad_qty']}, negatif fiyat {summary['b6_neg_price']}, IQR işaretli {summary['b6_iqr_flagged']}
- B7: {json.dumps(b7, ensure_ascii=False)}
- Çıktı: `data/interim/br_office_clean.parquet` ({summary['rows_out']} satır), `data/interim/br_catalog.parquet` ({b7['products']} ürün)
- ONAY NOKTASI 2 örnekleri: `reports/03_clean_br/office_match_samples.csv`
"""
    (reports_dir / "notes.md").write_text(notes, encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


def main_general() -> int:
    """v2: ofis dışı mal alımları (br_general). Ofis çıktılarına dokunmaz."""
    settings = load_yaml(ROOT / "config" / "settings.yaml")
    col_cfg = load_yaml(ROOT / "config" / "column_map.yaml")["br_office"]
    interim_dir = ROOT / settings["paths"]["interim_dir"]
    reports_dir = ROOT / settings["paths"]["reports_dir"] / "03b_clean_br_general"
    reports_dir.mkdir(parents=True, exist_ok=True)
    raw_path = interim_dir / "br_raw.parquet"
    raw = pd.read_parquet(raw_path)
    abbrev = settings.get("abbreviations") or {}
    clean, catalog, log, summary = clean_br_dataframe(raw, col_cfg=col_cfg, abbrev_map=abbrev, scope="general")
    clean = clean.rename(columns={"office_match_source": "nigp_group"})
    catalog = catalog.rename(columns={"match_source": "nigp_group"})
    clean.to_parquet(interim_dir / "br_general_clean.parquet", index=False)
    catalog.to_parquet(interim_dir / "br_general_catalog.parquet", index=False)
    summary["generated_at_utc"] = utc_now_iso()
    summary["input_sha256"] = compute_sha256(raw_path)
    (interim_dir / "br_general_clean_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    df_log = pd.DataFrame(log)
    df_log.to_csv(reports_dir / "cleaning_log.csv", index=False, encoding="utf-8")
    write_latex_table(
        df_log[["rule_id", "description", "rows_before", "rows_after", "affected"]].rename(columns={
            "rule_id": "Kural", "description": "Açıklama", "rows_before": "Önce", "rows_after": "Sonra", "affected": "Etkilenen"}),
        reports_dir / "tab_cleaning_br_general.tex",
        caption="Baton Rouge ofis dışı mal alımları temizleme kuralları ve satır sayıları.",
        label="tab:cleaning_br_general", align="llrrr",
        footnote="Kurallar ofis alt kümesiyle aynıdır; yalnız B3 kapsam filtresi farklıdır.",
    )
    # NIGP grubu bazında özet
    cat_src = clean[clean["in_catalog"]]
    desc = cat_src.groupby("nigp_group")["commodity_description"].agg(lambda x: x.dropna().mode().iat[0] if x.notna().any() else "")
    grp = cat_src.groupby("nigp_group").agg(lines=("source_record_id", "size"), suppliers=("supplier_name_norm", "nunique"),
                                            products=("name_norm", "nunique"))
    multi = catalog[catalog["n_suppliers"] >= 2].groupby("nigp_group").size()
    grp["multi"] = multi.reindex(grp.index).fillna(0).astype(int)
    grp["desc"] = desc
    grp = grp.sort_values("lines", ascending=False)
    grp.to_csv(reports_dir / "nigp_groups.csv", encoding="utf-8")
    top = grp.head(15).reset_index()
    top["nigp_group"] = top["nigp_group"].str.replace("nigp:", "", regex=False)
    top["desc"] = top["desc"].str.slice(0, 45)
    write_latex_table(
        top[["nigp_group", "desc", "lines", "products", "suppliers", "multi"]].rename(columns={
            "nigp_group": "NIGP", "desc": "Emtia açıklaması", "lines": "Kalem", "products": "Ürün",
            "suppliers": "Tedarikçi", "multi": "En az 2 tedarikçili ürün"}),
        reports_dir / "tab_br_general_groups.tex",
        caption="Baton Rouge ofis dışı mal alımlarında en çok kalem içeren 15 emtia grubu.",
        label="tab:br_general_groups", align="llrrrr",
    )
    b7 = summary["b7"]
    ex = summary["b3_general_excluded"]
    para = (
        f"Ofis malzemesi alt kümesinde ürünlerin çok azının birden fazla tedarikçisi bulunduğundan, Baton Rouge verisinin "
        f"ofis dışı mal alımları ayrı bir alan olarak ele alınmıştır. Aynı birleştirme, kişisel veri ve normalizasyon kuralları "
        f"uygulanmış; NIGP emtia kodu 900 ve üzerinde olan hizmet kalemleri ile hizmet ifadesi taşıyan açıklamalar "
        f"({format_tr_number(ex['no_or_service_code'] + ex['service_like_text'])} satır) dışlanmıştır. "
        f"Elde edilen {format_tr_number(summary['rows_out'])} kalemden birimi eşlenebilen {format_tr_number(b7['catalog_lines'])} satır, "
        f"{format_tr_number(b7['suppliers'])} tedarikçiye ait {format_tr_number(b7['products'])} ürünlük bir katalog oluşturmuş; "
        f"bu ürünlerin {format_tr_number(b7['products_with_2plus_suppliers'])} tanesinin en az iki tedarikçisi bulunmaktadır.\n"
    )
    (reports_dir / "paragraph.tex").write_text(para, encoding="utf-8")
    notes = f"""# Aşama C2 – Baton Rouge ofis dışı mal alımları (v2)

- Komut: `.\\.venv\\Scripts\\python.exe scripts/02_clean_baton_rouge.py --scope general`
- B3 dışlananlar: {json.dumps(ex, ensure_ascii=False)}
- B5 birim: NULL {summary['b5_unit_null']}, unknown {summary['b5_unit_unknown']}; en sık eşlenemeyen: {json.dumps(summary['b5_unknown_unit_values'], ensure_ascii=False)}
- B6: IQR işaretli {summary['b6_iqr_flagged']}; B8 yinelenen {summary['b8_duplicate_lines']}
- B7: {json.dumps(b7, ensure_ascii=False)}
- Grup tablosu: `nigp_groups.csv`
"""
    (reports_dir / "notes.md").write_text(notes, encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("rows_out", "b3_general_excluded", "b5_unit_unknown", "b7")}, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--scope", choices=["office", "general", "all"], default="all")
    args = ap.parse_args()
    rc = 0
    if args.scope in ("office", "all"):
        rc |= main_office()
    if args.scope in ("general", "all"):
        rc |= main_general()
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
