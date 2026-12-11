"""
TedarIQ – Aşama B: USAID SCMS Veri Temizleme (scripts/01_clean_usaid.py)
Kurallar U1–U9 + teslim durum doğrulaması + reports/02_clean_usaid/ çıktıları.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from tedariq.io_utils import (
    compute_sha256,
    format_tr_number,
    load_yaml,
    log_rule,
    utc_now_iso,
    write_latex_table,
)
from tedariq.text_norm import normalize_product_text, normalize_supplier_name

_DATE_FORMATS = ("%d-%b-%y", "%m/%d/%Y", "%Y-%m-%d", "%d-%b-%Y")


def parse_usaid_date(val: Any) -> Optional[str]:
    """USAID tarih değerini ISO YYYY-MM-DD biçimine çevirir; metinsel/boş ise None döner."""
    if val is None:
        return None
    s = str(val).strip()
    if not s or s.lower() in {"nan", "none", "date not captured", "n/a - from rdc", "pre-pq process"}:
        return None
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    parsed = pd.to_datetime(s, errors="coerce")
    if pd.isna(parsed):
        return None
    return parsed.strftime("%Y-%m-%d")


def clean_usaid_dataframe(
    df_raw: pd.DataFrame,
    *,
    col_cfg: dict[str, Any],
    abbrev_map: Optional[dict[str, str]] = None,
) -> tuple[pd.DataFrame, list[dict[str, Any]], dict[str, Any]]:
    """U1–U9 kurallarını DataFrame üzerinde uygular; temiz DataFrame, günlük ve özet döner."""
    log: list[dict[str, Any]] = []
    # Büyük/küçük harf duyarsız sütun erişimi
    col_lookup = {c.strip().lower(): c for c in df_raw.columns}
    cmap = col_cfg["columns"]
    rdc_name = col_cfg["rules"]["distribution_center_vendor"]

    def get_col(key: str) -> pd.Series:
        target = cmap[key].strip().lower()
        return df_raw[col_lookup[target]]

    work = pd.DataFrame(
        {
            "source_record_id": get_col("source_record_id").astype(str).str.strip(),
            "po_number": get_col("po_number").astype(str).str.strip().replace({"": None}),
            "raw_order_date": get_col("order_date"),
            "raw_scheduled_date": get_col("scheduled_delivery_date"),
            "raw_actual_date": get_col("actual_delivery_date"),
            "supplier_name_raw": get_col("supplier_name_raw").astype(str).str.strip(),
            "fulfill_via_raw": get_col("fulfill_via").astype(str).str.strip(),
            "shipment_mode": get_col("shipment_mode").astype(str).str.strip().replace({"": None}),
            "country": get_col("country").astype(str).str.strip().replace({"": None}),
            "category": get_col("category").astype(str).str.strip().replace({"": None}),
            "subcategory": get_col("subcategory").astype(str).str.strip().replace({"": None}),
            "brand": get_col("brand").astype(str).str.strip().replace({"": None}),
            "item_description": get_col("item_description").astype(str).str.strip(),
            "molecule_test_type": get_col("molecule_test_type").astype(str).str.strip().replace({"": None}),
            "dosage": get_col("dosage").astype(str).str.strip().replace({"": None}),
            "dosage_form": get_col("dosage_form").astype(str).str.strip().replace({"": None}),
            "pack_size": pd.to_numeric(get_col("pack_size"), errors="coerce"),
            "quantity": pd.to_numeric(get_col("quantity"), errors="coerce"),
            "line_value": pd.to_numeric(get_col("line_value"), errors="coerce"),
            "pack_price": pd.to_numeric(get_col("unit_price"), errors="coerce"),
        }
    )

    # U1 & U2: Tarih dönüşümleri ve NULL sayımları
    n0 = len(work)
    text_values: dict[str, dict[str, int]] = {}
    for _col in ("raw_order_date", "raw_scheduled_date", "raw_actual_date"):
        _s = work[_col].astype(str).str.strip()
        _txt = _s[(_s != "") & ~_s.str.match(r"^\d")]
        text_values[_col.replace("raw_", "")] = {k: int(v) for k, v in _txt.value_counts().items()}
    work["order_date"] = work["raw_order_date"].map(parse_usaid_date)
    work["scheduled_delivery_date"] = work["raw_scheduled_date"].map(parse_usaid_date)
    work["actual_delivery_date"] = work["raw_actual_date"].map(parse_usaid_date)
    null_counts = {
        "order_date": int(work["order_date"].isna().sum()),
        "scheduled_delivery_date": int(work["scheduled_delivery_date"].isna().sum()),
        "actual_delivery_date": int(work["actual_delivery_date"].isna().sum()),
    }
    log_rule(
        log,
        "U1/U2",
        "Tarih alanları ISO YYYY-MM-DD biçimine dönüştürüldü; metinsel değerler NULL yapıldı",
        n0,
        len(work),
        affected=sum(null_counts.values()),
        note=f"order_date NULL={null_counts['order_date']}, scheduled NULL={null_counts['scheduled_delivery_date']}, actual NULL={null_counts['actual_delivery_date']}",
    )

    # U3: scheduled < order_date veya actual < order_date olan satırlarda order_date NULL
    has_order = work["order_date"].notna()
    bad_sched = has_order & work["scheduled_delivery_date"].notna() & (
        work["scheduled_delivery_date"] < work["order_date"]
    )
    bad_actual = has_order & work["actual_delivery_date"].notna() & (
        work["actual_delivery_date"] < work["order_date"]
    )
    u3_mask = bad_sched | bad_actual
    u3_count = int(u3_mask.sum())
    work.loc[u3_mask, "order_date"] = None
    log_rule(
        log,
        "U3",
        "scheduled < order_date veya actual < order_date satırlarında order_date NULL yapıldı (satır korundu)",
        len(work),
        len(work),
        affected=u3_count,
        note=f"scheduled<order={int(bad_sched.sum())}, actual<order={int(bad_actual.sum())}",
    )

    # U4: Birim tutarlılığı (pack, Pack Price)
    work["unit"] = col_cfg["columns"]["unit_constant"]
    work["unit_price"] = work["pack_price"]
    log_rule(
        log,
        "U4",
        "Birim tutarlılığı sağlandı: unit='pack', unit_price=Pack Price, pack_size=Unit of Measure (Per Pack)",
        len(work),
        len(work),
        affected=len(work),
    )

    # U5: quantity <= 0 dışla; Pack Price == 0 -> unit_price NULL
    before_u5 = len(work)
    valid_qty = work["quantity"].notna() & (work["quantity"] > 0)
    dropped_qty = int((~valid_qty).sum())
    work = work.loc[valid_qty].copy()

    zero_price_mask = work["unit_price"].notna() & (work["unit_price"] <= 0)
    zero_price_count = int(zero_price_mask.sum())
    work.loc[zero_price_mask, "unit_price"] = None
    log_rule(
        log,
        "U5",
        "quantity <= 0 satırları dışlandı; Pack Price == 0 satırları korunup unit_price NULL yapıldı",
        before_u5,
        len(work),
        affected=dropped_qty + zero_price_count,
        note=f"dışlanan_miktar={dropped_qty}, sıfır_fiyat_NULL={zero_price_count}",
    )

    # U6: Weight/Freight/Insurance kapsam dışı bırakıldı
    dropped_cols = [c for c in col_cfg["rules"]["excluded_textual_columns"] if c in col_lookup]
    log_rule(
        log,
        "U6",
        "Metinsel ağırlık, navlun ve sigorta sütunları kapsam dışı bırakıldı",
        len(work),
        len(work),
        affected=len(dropped_cols),
        note=", ".join(dropped_cols),
    )

    # U7: Ürün anahtarı (Item Description normalize + Dosage Form + pack_size)
    work["product_name_norm"] = work["item_description"].map(
        lambda x: normalize_product_text(x, abbrev_map=abbrev_map)
    )
    work["attributes_json"] = work.apply(
        lambda r: json.dumps(
            {
                "dosage": r["dosage"],
                "dosage_form": r["dosage_form"],
                "molecule_test_type": r["molecule_test_type"],
            },
            ensure_ascii=False,
        ),
        axis=1,
    )
    n_products = int(work.groupby(["product_name_norm", "dosage_form", "pack_size"], dropna=False).ngroups)
    log_rule(
        log,
        "U7",
        "Ürün anahtarı (normalize Item Description + Dosage Form + pack_size) ve attributes_json oluşturuldu",
        len(work),
        len(work),
        affected=n_products,
        note=f"benzersiz_ürün={n_products}",
    )

    # U8: Tedarikçi normalizasyonu + SCMS from RDC ayrımı + Fulfill Via
    work["supplier_name_norm"] = work["supplier_name_raw"].map(normalize_supplier_name)
    is_rdc = work["supplier_name_raw"] == rdc_name
    work["supplier_type"] = "vendor"
    work.loc[is_rdc, "supplier_type"] = "distribution_center"
    work["include_in_ranking"] = 1
    work.loc[is_rdc, "include_in_ranking"] = 0
    work["exclusion_reason"] = None
    work.loc[is_rdc, "exclusion_reason"] = "distribution_center"
    work["fulfill_via"] = (
        work["fulfill_via_raw"]
        .map({"Direct Drop": "direct_drop", "From RDC": "from_rdc"})
        .where(lambda s: s.notna(), None)
    )
    n_suppliers = int(work["supplier_name_norm"].nunique())
    log_rule(
        log,
        "U8",
        "Tedarikçi adları normalize edildi; 'SCMS from RDC' distribution_center / include_in_ranking=0 olarak işaretlendi",
        len(work),
        len(work),
        affected=int(is_rdc.sum()),
        note=f"benzersiz_tedarikçi={n_suppliers}, RDC_satır={int(is_rdc.sum())}",
    )

    # U9: Tam yinelenen satırlar dışlanır
    before_u9 = len(work)
    exact_dupes = int(df_raw.duplicated().sum())
    non_id_cols = [c for c in df_raw.columns if c.strip().lower() != "id"]
    non_id_dupes = int(df_raw.duplicated(subset=non_id_cols).sum())
    work = work.drop_duplicates().copy()
    log_rule(
        log,
        "U9",
        "Tam yinelenen satırlar dışlandı",
        before_u9,
        len(work),
        affected=before_u9 - len(work),
        note=f"tam_yineleme={exact_dupes}, id_hariç_özdeş={non_id_dupes} (korundu)",
    )

    # Türetilmiş teslim alanları (Raporlama doğrulaması için)
    sched_dt = pd.to_datetime(work["scheduled_delivery_date"], errors="coerce")
    actual_dt = pd.to_datetime(work["actual_delivery_date"], errors="coerce")
    order_dt = pd.to_datetime(work["order_date"], errors="coerce")

    work["lead_time_days"] = (actual_dt - order_dt).dt.days
    work["delivery_delta_days"] = (actual_dt - sched_dt).dt.days
    work["delivery_status"] = None
    has_deliv = sched_dt.notna() & actual_dt.notna()
    work.loc[has_deliv & (actual_dt < sched_dt), "delivery_status"] = "early"
    work.loc[has_deliv & (actual_dt == sched_dt), "delivery_status"] = "on_time"
    work.loc[has_deliv & (actual_dt > sched_dt), "delivery_status"] = "late"

    keep_clean_cols = [
        "source_record_id",
        "po_number",
        "order_date",
        "scheduled_delivery_date",
        "actual_delivery_date",
        "supplier_name_raw",
        "supplier_name_norm",
        "supplier_type",
        "include_in_ranking",
        "exclusion_reason",
        "fulfill_via",
        "shipment_mode",
        "country",
        "category",
        "subcategory",
        "brand",
        "item_description",
        "product_name_norm",
        "dosage",
        "dosage_form",
        "pack_size",
        "attributes_json",
        "quantity",
        "unit",
        "unit_price",
        "line_value",
        "lead_time_days",
        "delivery_delta_days",
        "delivery_status",
    ]
    clean_df = work[keep_clean_cols].reset_index(drop=True)

    summary = {
        "rows_in": int(len(df_raw)),
        "rows_out": int(len(clean_df)),
        "unique_products": n_products,
        "unique_suppliers": n_suppliers,
        "rdc_rows": int(is_rdc.sum()),
        "u1_null_counts": null_counts,
        "u1_text_values": text_values,
        "u5_quantity_dropped": dropped_qty,
        "u3_order_date_nulled": u3_count,
        "u5_zero_price_nulled": zero_price_count,
        "u9_exact_dupes_dropped": exact_dupes,
        "u9_non_id_identical_rows": non_id_dupes,
    }
    return clean_df, log, summary


def _delivery_breakdown(df: pd.DataFrame) -> dict[str, Any]:
    valid = df[df["delivery_status"].notna()]
    n = len(valid)
    counts = valid["delivery_status"].value_counts().to_dict()
    early = int(counts.get("early", 0))
    on_time = int(counts.get("on_time", 0))
    late = int(counts.get("late", 0))
    return {
        "n": n,
        "early": early,
        "on_time": on_time,
        "late": late,
        "early_pct": round(early / n * 100, 2) if n else 0.0,
        "on_time_pct": round(on_time / n * 100, 2) if n else 0.0,
        "late_pct": round(late / n * 100, 2) if n else 0.0,
    }


def main() -> int:
    settings = load_yaml(ROOT / "config" / "settings.yaml")
    col_cfg = load_yaml(ROOT / "config" / "column_map.yaml")["usaid_health"]
    raw_dir = ROOT / settings["paths"]["raw_dir"]
    interim_dir = ROOT / settings["paths"]["interim_dir"]
    reports_dir = ROOT / settings["paths"]["reports_dir"] / "02_clean_usaid"
    interim_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    usaid_path = raw_dir / "usaid.csv"
    df_raw = pd.read_csv(usaid_path, dtype=str, keep_default_na=False, low_memory=False)
    clean_df, log, summary = clean_usaid_dataframe(
        df_raw,
        col_cfg=col_cfg,
        abbrev_map=settings.get("abbreviations"),
    )

    # Parquet çıktısı
    out_parquet = interim_dir / "usaid_clean.parquet"
    clean_df.to_parquet(out_parquet, index=False)

    null_counts = summary["u1_null_counts"]
    u3_count = summary["u3_order_date_nulled"]
    zero_price_count = summary["u5_zero_price_nulled"]
    dropped_qty = summary["u5_quantity_dropped"]
    exact_dupes = summary["u9_exact_dupes_dropped"]
    non_id_dupes = summary["u9_non_id_identical_rows"]
    order_txt = summary["u1_text_values"]["order_date"]

    # Teslim durumu dağılımı: Tüm satırlar vs RDC hariç
    all_deliv = _delivery_breakdown(clean_df)
    excl_rdc_deliv = _delivery_breakdown(clean_df[clean_df["include_in_ranking"] == 1])
    only_rdc_deliv = _delivery_breakdown(clean_df[clean_df["include_in_ranking"] == 0])

    summary["generated_at_utc"] = utc_now_iso()
    summary["input_sha256"] = compute_sha256(usaid_path)
    summary["delivery_all"] = all_deliv
    summary["delivery_excl_rdc"] = excl_rdc_deliv
    summary["delivery_only_rdc"] = only_rdc_deliv

    interim_ref = {"early_pct": 27.3, "on_time_pct": 61.3, "late_pct": 11.5}
    max_diff = max(abs(round(all_deliv[k], 1) - v) for k, v in interim_ref.items())
    summary["interim_report_max_diff_pp"] = round(max_diff, 2)
    if max_diff < 0.05:
        cmp_sentence = "ara rapordaki \\%27,3 / \\%61,3 / \\%11,5 dağılımıyla tek ondalık düzeyinde aynıdır"
    else:
        cmp_sentence = (f"ara rapordaki \\%27,3 / \\%61,3 / \\%11,5 dağılımından en çok "
                        f"{format_tr_number(max_diff, 1)} yüzde puan ayrılmaktadır")

    lt = clean_df["lead_time_days"].dropna()
    summary["lead_time_stats"] = {
        "n_valid": int(len(lt)),
        "mean_days": round(float(lt.mean()), 2) if len(lt) else None,
        "median_days": round(float(lt.median()), 2) if len(lt) else None,
        "min_days": int(lt.min()) if len(lt) else None,
        "max_days": int(lt.max()) if len(lt) else None,
    }
    (interim_dir / "usaid_clean_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # 1) cleaning_log.csv ve tab_cleaning_usaid.tex
    df_log = pd.DataFrame(log)
    df_log.to_csv(reports_dir / "cleaning_log.csv", index=False, encoding="utf-8")

    df_log_tex = df_log[["rule_id", "description", "rows_before", "rows_after", "affected"]].rename(
        columns={
            "rule_id": "Kural",
            "description": "Açıklama",
            "rows_before": "Önce",
            "rows_after": "Sonra",
            "affected": "Etkilenen",
        }
    )
    write_latex_table(
        df_log_tex,
        reports_dir / "tab_cleaning_usaid.tex",
        caption="USAID SCMS veri seti temizleme kuralları ve satır sayıları (U1–U9).",
        label="tab:cleaning_usaid",
        align="llrrr",
        footnote=(f"U1 satırında etkilenen sayı üç tarih sütunundaki toplam NULL dönüşümüdür "
                  f"(order_date: {format_tr_number(null_counts['order_date'])}); U5 sıfır fiyatlı "
                  f"{format_tr_number(zero_price_count)} satırda yalnız unit_price NULL yapılmıştır."),
    )

    # 2) tab_delivery_status.tex
    deliv_rows = [
        {
            "Teslim Durumu": "Erken (early)",
            "Tüm Satırlar (n)": all_deliv["early"],
            "Tüm Satırlar (%)": all_deliv["early_pct"],
            "RDC Hariç (n)": excl_rdc_deliv["early"],
            "RDC Hariç (%)": excl_rdc_deliv["early_pct"],
        },
        {
            "Teslim Durumu": "Tam Gün (on_time)",
            "Tüm Satırlar (n)": all_deliv["on_time"],
            "Tüm Satırlar (%)": all_deliv["on_time_pct"],
            "RDC Hariç (n)": excl_rdc_deliv["on_time"],
            "RDC Hariç (%)": excl_rdc_deliv["on_time_pct"],
        },
        {
            "Teslim Durumu": "Geç (late)",
            "Tüm Satırlar (n)": all_deliv["late"],
            "Tüm Satırlar (%)": all_deliv["late_pct"],
            "RDC Hariç (n)": excl_rdc_deliv["late"],
            "RDC Hariç (%)": excl_rdc_deliv["late_pct"],
        },
        {
            "Teslim Durumu": "Toplam",
            "Tüm Satırlar (n)": all_deliv["n"],
            "Tüm Satırlar (%)": 100.0,
            "RDC Hariç (n)": excl_rdc_deliv["n"],
            "RDC Hariç (%)": 100.0,
        },
    ]
    write_latex_table(
        pd.DataFrame(deliv_rows),
        reports_dir / "tab_delivery_status.tex",
        caption="USAID SCMS teslim durumu dağılımı (tüm satırlar ve SCMS from RDC hariç).",
        label="tab:delivery_status_usaid",
        col_decimals={"Tüm Satırlar (%)": 1, "RDC Hariç (%)": 1},
        align="lrrrr",
        footnote=(f"Oranlar planlanan ve gerçekleşen teslim tarihi bulunan satırlar üzerinden hesaplanmıştır; "
                  f"yeniden hesaplanan dağılım {cmp_sentence.replace(chr(92), '')}."),
    )

    # 3) fig_lead_time_hist.png (300 dpi, Türkçe etiketler)
    fig, ax = plt.subplots(figsize=(7.5, 4.5), dpi=300)
    ax.hist(lt, bins=40, color="#2B6CB0", edgecolor="white", alpha=0.9)
    ax.axvline(lt.median(), color="#C53030", linestyle="--", linewidth=1.5,
               label=f"Medyan: {format_tr_number(float(lt.median()), 1)} gün")
    ax.axvline(lt.mean(), color="#2F855A", linestyle=":", linewidth=1.5,
               label=f"Ortalama: {format_tr_number(float(lt.mean()), 1)} gün")
    ax.set_title("USAID SCMS Sipariş–Teslim Süresi Dağılımı", fontsize=11)
    ax.set_xlabel("Teslim Süresi (Gün)", fontsize=10)
    ax.set_ylabel("Sipariş Kalemi Sayısı", fontsize=10)
    ax.legend(frameon=True, fontsize=9)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(reports_dir / "fig_lead_time_hist.png", dpi=300)
    plt.close(fig)

    # 4) paragraph.tex (f-string ile gerçek değerler, edilgen Türkçe, "seçildi" yok)
    p_tex = (
        f"USAID SCMS veri setine U1–U9 temizleme kuralları uygulanmış ve başlangıçtaki "
        f"{format_tr_number(summary['rows_in'])} sipariş kalemi {format_tr_number(summary['rows_out'])} geçerli satır, "
        f"{format_tr_number(summary['unique_products'])} benzersiz ürün ve {format_tr_number(summary['unique_suppliers'])} benzersiz tedarikçi "
        f"yapısına dönüştürülmüştür. Tarih ayrıştırma adımında (U1) \\texttt{{po sent to vendor date}} alanındaki "
        f"{format_tr_number(null_counts['order_date'])} metinsel/eksik değer ("
        + ", ".join(f"{format_tr_number(v)} \\texttt{{{k}}}" for k, v in order_txt.items())
        + f") "
        f"ve teslim tarihinin sipariş tarihinden önce göründüğü (U3) {format_tr_number(u3_count)} kayıtta sipariş tarihi \\texttt{{NULL}} yapılmıştır; "
        f"ayrıca sıfır paket fiyatlı {format_tr_number(zero_price_count)} satır korunarak birim fiyatı \\texttt{{NULL}} bırakılmıştır (U5). "
        f"Teslim durumu tüm {format_tr_number(all_deliv['n'])} satır üzerinden yeniden hesaplandığında "
        f"\\%{format_tr_number(all_deliv['early_pct'], 1)} erken, \\%{format_tr_number(all_deliv['on_time_pct'], 1)} tam gün ve "
        f"\\%{format_tr_number(all_deliv['late_pct'], 1)} geç oranları elde edilmiştir; bu dağılım {cmp_sentence}. "
        f"Buna karşılık dağıtım merkezi niteliğindeki \\texttt{{SCMS from RDC}} kayıtları ({format_tr_number(summary['rdc_rows'])} satır) "
        f"üretici sıralamasından ayrıldığında (U8) kalan {format_tr_number(excl_rdc_deliv['n'])} doğrudan tedarikçi kaydında "
        f"tam gün teslim oranı \\%{format_tr_number(excl_rdc_deliv['on_time_pct'], 1)}'e yükselmekte, geç teslim oranı ise "
        f"\\%{format_tr_number(excl_rdc_deliv['late_pct'], 1)}'e düşmektedir; geçerli sipariş–teslim süresi hesaplanan "
        f"{format_tr_number(summary['lead_time_stats']['n_valid'])} satırda medyan süre "
        f"{format_tr_number(summary['lead_time_stats']['median_days'], 1)} gün olarak ölçülmüştür.\n"
    )
    (reports_dir / "paragraph.tex").write_text(p_tex, encoding="utf-8")

    notes = f"""# Aşama B – USAID Temizleme Notları

- Çalıştırılan komut: `.\\.venv\\Scripts\\python.exe scripts/01_clean_usaid.py`
- Çıktı Parquet: `data/interim/usaid_clean.parquet` ({format_tr_number(summary['rows_out'])} satır)
- Ürün sayısı: {summary['unique_products']} | Tedarikçi sayısı: {summary['unique_suppliers']} (`SCMS from RDC`: {summary['rdc_rows']} satır, `include_in_ranking=0`)
- U1 NULL dönüşümleri: `order_date={null_counts['order_date']}`, `scheduled_delivery_date={null_counts['scheduled_delivery_date']}`, `actual_delivery_date={null_counts['actual_delivery_date']}`
- U3 `order_date` NULL yapılan (tarih sırası tutarsız) satır sayısı: {u3_count}
- U5 `quantity <= 0` dışlanan: {dropped_qty}; `pack_price == 0` için `unit_price=NULL`: {zero_price_count}
- U9 tam yinelenen satır: {exact_dupes} (`id` sütunu hariç özdeş {non_id_dupes} satır korunmuştur)
- Teslim dağılımı (tüm satırlar, n={all_deliv['n']}): erken %{all_deliv['early_pct']:.2f}, tam gün %{all_deliv['on_time_pct']:.2f}, geç %{all_deliv['late_pct']:.2f} (ara rapordan en büyük fark {summary['interim_report_max_diff_pp']} yüzde puan).
- Teslim dağılımı (RDC hariç, n={excl_rdc_deliv['n']}): erken %{excl_rdc_deliv['early_pct']:.2f}, tam gün %{excl_rdc_deliv['on_time_pct']:.2f}, geç %{excl_rdc_deliv['late_pct']:.2f}.
"""
    (reports_dir / "notes.md").write_text(notes, encoding="utf-8")

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
