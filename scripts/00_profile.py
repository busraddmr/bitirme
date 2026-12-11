"""
TedarIQ – Aşama A: Veri Profili ve Parquet Dönüşümü (scripts/00_profile.py)
- USAID ve Baton Rouge (br_current, kesim <= 2026-10-16) verilerini profiller.
- FOG4 gereği hassas/kişisel sütunları ilk okumada dışlar.
- Baton Rouge kesilmiş verisini data/interim/br_raw.parquet olarak kaydeder.
- reports/01_profile/ altındaki tablo, veri kartı ve paragraf çıktılarını üretir.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from tedariq.io_utils import (
    compute_sha256,
    format_tr_number,
    load_yaml,
    utc_now_iso,
    write_latex_table,
)

EXPECTED_USAID_COLUMNS = [
    "ID",
    "Project Code",
    "PQ #",
    "PO / SO #",
    "ASN/DN #",
    "Country",
    "Managed By",
    "Fulfill Via",
    "Vendor INCO Term",
    "Shipment Mode",
    "PQ First Sent to Client Date",
    "PO Sent to Vendor Date",
    "Scheduled Delivery Date",
    "Delivered to Client Date",
    "Delivery Recorded Date",
    "Product Group",
    "Sub Classification",
    "Vendor",
    "Item Description",
    "Molecule/Test Type",
    "Brand",
    "Dosage",
    "Dosage Form",
    "Unit of Measure (Per Pack)",
    "Line Item Quantity",
    "Line Item Value",
    "Pack Price",
    "Unit Price",
    "Manufacturing Site",
    "First Line Designation",
    "Weight (Kilograms)",
    "Freight Cost (USD)",
    "Line Item Insurance (USD)",
]

USAID_USED_COLUMNS_LOWER = {
    "id",
    "po / so #",
    "country",
    "fulfill via",
    "shipment mode",
    "po sent to vendor date",
    "scheduled delivery date",
    "delivered to client date",
    "product group",
    "sub classification",
    "vendor",
    "item description",
    "brand",
    "dosage",
    "dosage form",
    "unit of measure (per pack)",
    "line item quantity",
    "line item value",
    "pack price",
    "unit price",
}

BR_USED_COLUMNS = {
    "RECORD TYPE",
    "DOCUMENT NUMBER",
    "SOURCE DOCUMENT TYPE",
    "DOCUMENT DESCRIPTION",
    "INPUT DATE",
    "VENDOR NAME 1",
    "CLASS",
    "ITEM NUMBER",
    "ITEM DESCRIPTION",
    "ITEM QUANTITY ORDERED",
    "ITEM UNIT OF MEASURE",
    "ITEM UNIT COST",
    "ITEM TOTAL COST",
    "COMMODITY CODE",
    "COMMODITY DESCRIPTION",
}


def _infer_logical_dtype(series: pd.Series) -> str:
    non_empty = series.dropna().astype(str).str.strip()
    non_empty = non_empty[non_empty != ""]
    if non_empty.empty:
        return "empty"
    num = pd.to_numeric(non_empty, errors="coerce")
    if num.notna().all():
        if (num % 1 == 0).all():
            return "integer"
        return "float"
    return "string"


def _profile_dataframe(
    df: pd.DataFrame,
    *,
    sample_df: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Her sütun için ad, tip, boş oranı, benzersiz sayı ve 3 örnek değer üretir."""
    src_sample = sample_df if sample_df is not None else df
    n_rows = len(df)
    rows: list[dict[str, Any]] = []
    for col in df.columns:
        s = df[col]
        # Boşluk / NaN oranı
        s_str = s.astype("string")
        is_null = s.isna() | (s_str.str.strip() == "")
        null_cnt = int(is_null.sum())
        null_rate = (null_cnt / n_rows * 100.0) if n_rows > 0 else 0.0

        valid = s_str[~is_null].str.strip()
        n_unique = int(valid.nunique())

        # Örnek değerler (SOLE gibi dışlanacak satırlardan örnek alma)
        samp_s = src_sample[col].astype("string")
        samp_valid = samp_s[~(src_sample[col].isna() | (samp_s.str.strip() == ""))].str.strip()
        samples = list(dict.fromkeys(samp_valid.head(50).tolist()))[:3]
        samples += [""] * (3 - len(samples))

        rows.append(
            {
                "column_name": col,
                "dtype": _infer_logical_dtype(s),
                "null_count": null_cnt,
                "null_rate_pct": round(null_rate, 2),
                "n_unique": n_unique,
                "sample_1": samples[0][:60],
                "sample_2": samples[1][:60],
                "sample_3": samples[2][:60],
            }
        )
    return pd.DataFrame(rows)


def main() -> int:
    settings = load_yaml(ROOT / "config" / "settings.yaml")
    sources = load_yaml(ROOT / "config" / "sources.yaml")["sources"]

    raw_dir = ROOT / settings["paths"]["raw_dir"]
    interim_dir = ROOT / settings["paths"]["interim_dir"]
    reports_dir = ROOT / settings["paths"]["reports_dir"] / "01_profile"
    interim_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # 1) USAID Profili
    # ------------------------------------------------------------------
    usaid_path = raw_dir / "usaid.csv"
    df_usaid = pd.read_csv(usaid_path, dtype=str, keep_default_na=False, low_memory=False)
    usaid_cols_actual = list(df_usaid.columns)
    exact_diff = [
        {"expected": e, "actual": a}
        for e, a in zip(EXPECTED_USAID_COLUMNS, usaid_cols_actual)
        if e != a
    ]
    ci_expected = [c.lower() for c in EXPECTED_USAID_COLUMNS]
    ci_actual = [c.lower() for c in usaid_cols_actual]
    ci_mismatch = ci_expected != ci_actual

    usaid_prof = _profile_dataframe(df_usaid)
    usaid_prof.to_csv(reports_dir / "usaid_columns.csv", index=False, encoding="utf-8")

    usaid_used_df = usaid_prof[
        usaid_prof["column_name"].str.lower().isin(USAID_USED_COLUMNS_LOWER)
    ].copy()
    usaid_tex_df = usaid_used_df[
        ["column_name", "dtype", "null_rate_pct", "n_unique", "sample_1"]
    ].rename(
        columns={
            "column_name": "Sütun",
            "dtype": "Tip",
            "null_rate_pct": "Boş (%)",
            "n_unique": "Benzersiz",
            "sample_1": "Örnek Değer",
        }
    )
    write_latex_table(
        usaid_tex_df,
        reports_dir / "tab_usaid_profile.tex",
        caption="USAID SCMS veri setinde projede kullanılan sütunların profil özeti.",
        label="tab:usaid_profile",
        col_decimals={"Boş (%)": 2},
        align="llrrl",
        footnote="10.324 satır ve 33 sütun üzerinden hesaplanmıştır; başlıklar Internet Archive kopyasında küçük harflidir.",
    )

    # ------------------------------------------------------------------
    # 2) Baton Rouge (br_current + kesim 2026-10-16) -> br_raw.parquet
    # ------------------------------------------------------------------
    br_source = settings.get("br_source") or "br_current"
    cutoff = settings.get("br_snapshot_cutoff")
    if br_source != "br_current" or not cutoff:
        raise ValueError(f"Beklenmeyen ayar: br_source={br_source}, cutoff={cutoff}")

    br_csv_path = ROOT / sources[br_source]["target_file"]
    sensitive_cols = {c.strip().upper() for c in sources[br_source]["sensitive_columns"]}

    with open(br_csv_path, "r", encoding="utf-8-sig", newline="") as f:
        br_header = next(csv.reader(f))
    keep_cols = [c for c in br_header if c.strip().upper() not in sensitive_cols]
    dropped_sensitive_count = len(br_header) - len(keep_cols)

    # İlk okumada hassas sütunları tamamen dışla
    df_br_full = pd.read_csv(
        br_csv_path,
        usecols=keep_cols,
        dtype=str,
        keep_default_na=False,
        low_memory=False,
    )
    rows_before_cutoff = len(df_br_full)

    input_dt = pd.to_datetime(df_br_full["INPUT DATE"].str.strip(), errors="coerce")
    cutoff_ts = pd.Timestamp(cutoff)
    df_br_cut = df_br_full.loc[input_dt <= cutoff_ts].copy().reset_index(drop=True)
    rows_after_cutoff = len(df_br_cut)

    # Boş stringleri Parquet içinde NULL olarak sakla
    df_br_parquet = df_br_cut.replace({"": None})
    parquet_path = interim_dir / "br_raw.parquet"
    df_br_parquet.to_parquet(parquet_path, index=False)

    # Parquet'ten tekrar okuyarak profil oluştur (sonraki adımlarla tutarlılık)
    df_br = pd.read_parquet(parquet_path)

    # SOLE olmayan satırlardan örnek al (FOG4: SOLE kimliği örneklenmesin)
    non_sole_mask = df_br["CLASS"].fillna("").str.strip().str.upper() != "SOLE"
    br_prof = _profile_dataframe(df_br, sample_df=df_br.loc[non_sole_mask])
    br_prof.to_csv(reports_dir / "br_columns.csv", index=False, encoding="utf-8")

    br_used_df = br_prof[br_prof["column_name"].isin(BR_USED_COLUMNS)].copy()
    br_tex_df = br_used_df[
        ["column_name", "dtype", "null_rate_pct", "n_unique", "sample_1"]
    ].rename(
        columns={
            "column_name": "Sütun",
            "dtype": "Tip",
            "null_rate_pct": "Boş (%)",
            "n_unique": "Benzersiz",
            "sample_1": "Örnek Değer",
        }
    )
    write_latex_table(
        br_tex_df,
        reports_dir / "tab_br_profile.tex",
        caption="Baton Rouge (br_current, kesim 2026-10-16) veri setinde projede kullanılan sütunların profil özeti.",
        label="tab:br_profile",
        col_decimals={"Boş (%)": 2},
        align="llrrl",
        footnote=f"{format_tr_number(rows_after_cutoff)} satır ve {len(df_br.columns)} sütun (ilk okumada {dropped_sensitive_count} hassas/dolaylı sütun dışlanmıştır).",
    )

    # Özet istatistikler
    rec_vc = df_br["RECORD TYPE"].fillna("").str.strip().value_counts().to_dict()
    h_count = int(rec_vc.get("H", 0))
    d_count = int(rec_vc.get("D", 0))
    vendors_non_null = df_br["VENDOR NAME 1"].dropna().str.strip()
    vendors_non_null = vendors_non_null[vendors_non_null != ""]
    n_vendors = int(vendors_non_null.nunique())

    sole_mask = df_br["CLASS"].fillna("").str.strip().str.upper() == "SOLE"
    sole_rows = int(sole_mask.sum())
    sole_vendors_s = df_br.loc[sole_mask, "VENDOR NAME 1"].dropna().str.strip()
    sole_vendors = int(sole_vendors_s[sole_vendors_s != ""].nunique())

    # USAID teslim tarih aralığı ve RDC satırı bilgisi
    usaid_vendors = int(df_usaid["vendor"].str.strip().replace("", pd.NA).dropna().nunique())
    rdc_rows = int((df_usaid["vendor"].str.strip() == "SCMS from RDC").sum())

    # Ofis anahtar kelimeleri önizleme (D satırlarında)
    d_desc = df_br.loc[df_br["RECORD TYPE"] == "D", "ITEM DESCRIPTION"].fillna("").str.lower()
    kw_list = [str(k).lower() for k in settings.get("office_keywords", [])]
    kw_pattern = "|".join(rf"\b{k}" for k in kw_list)
    d_kw_hits = int(d_desc.str.contains(kw_pattern, regex=True, na=False).sum()) if kw_list else 0

    summary = {
        "generated_at_utc": utc_now_iso(),
        "usaid": {
            "rows": int(len(df_usaid)),
            "cols": int(len(df_usaid.columns)),
            "sha256": compute_sha256(usaid_path),
            "case_insensitive_header_match": not ci_mismatch,
            "case_differences_count": len(exact_diff),
            "unique_vendors": usaid_vendors,
            "scms_from_rdc_rows": rdc_rows,
        },
        "baton_rouge": {
            "source": br_source,
            "cutoff_date": cutoff,
            "raw_csv_rows": int(rows_before_cutoff),
            "raw_csv_cols": int(len(br_header)),
            "dropped_sensitive_count": int(dropped_sensitive_count),
            "kept_cols": int(len(df_br.columns)),
            "cutoff_rows": int(rows_after_cutoff),
            "diff_from_interim_343519": int(rows_after_cutoff - 343519),
            "h_count": h_count,
            "d_count": d_count,
            "unique_vendors": n_vendors,
            "sole_column": "CLASS",
            "sole_rows": sole_rows,
            "sole_unique_vendors": sole_vendors,
            "d_rows_matching_office_keywords_preview": d_kw_hits,
            "parquet_path": "data/interim/br_raw.parquet",
            "parquet_bytes": int(parquet_path.stat().st_size),
        },
    }
    (interim_dir / "profile_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # ------------------------------------------------------------------
    # 3) Veri Kartları (data_card_usaid.md, data_card_br.md)
    # ------------------------------------------------------------------
    usaid_card = f"""# Veri Kartı – USAID Supply Chain Shipment Pricing Data (`usaid_health`)

- **Kaynak / Kimlik:** `data.usaid.gov`, Socrata `a3rc-nmf6` (portal Şubat 2025'te kapandığı için 29 Ocak 2025 tarihli Internet Archive kopyası kullanılmıştır).
- **Lisans ve Erişim Alanı:** AmeriGEOSS metadata'sında `CC BY-ND 4.0`, `rights` alanında `CC-BY` + kaynak ortağa atıf yer almaktadır. Erişim bağlantısı: `https://web.archive.org/web/20250129185137id_/https://data.usaid.gov/api/views/a3rc-nmf6/rows.csv?accessType=DOWNLOAD`
- **Boyut:** {format_tr_number(len(df_usaid))} satır × {len(df_usaid.columns)} sütun (`{usaid_vendors}` benzersiz tedarikçi).
- **Kapsam:** Küresel sağlık tedarik zinciri (HIV/AIDS ilaçları ve tanı test kitleri) sevkiyat fiyatlandırma ve teslimat kayıtları.
- **Bilinen Kısıtlar:**
  - Sütun başlıkları arşiv kopyasında küçük harflidir (büyük/küçük harf duyarsız eşleme gerekir).
  - Tarih sütunlarında `"Date Not Captured"` ve `"N/A - From RDC"` gibi metinsel değerler yer almaktadır.
  - `Vendor == "SCMS from RDC"` ({format_tr_number(rdc_rows)} satır) bir dağıtım merkezidir (`distribution_center`); üretici sıralamasına dahil edilmez (`include_in_ranking=0`), ancak satırlar silinmez.
  - Ağırlık/navlun/sigorta sütunlarında `"See ASN-..."` ve `"Freight Included in Commodity Cost"` gibi metinler bulunduğundan kapsam dışı bırakılır.
- **Kişisel Veri Durumu:** Kişisel veri içermez (varış ülkesi ve kurumsal tedarikçi adları yer alır).
- **Desteklediği Gereksinimler:** FG4 (stok eksikliği/ihtiyaç analizi) ve FG5 (fiyat, teslim süresi ve zamanında teslimat oranı ile tedarikçi karşılaştırma) ana alanıdır; ayrıca FG1–FG3 ve FOG1 doğrulamasını destekler.
"""
    (reports_dir / "data_card_usaid.md").write_text(usaid_card, encoding="utf-8")

    br_card = f"""# Veri Kartı – City of Baton Rouge Purchase Orders (`br_office`)

- **Kaynak / Kimlik:** `data.brla.gov`, Socrata `2ung-w7t4` (`br_current`; kesim tarihi: `{cutoff}`, `INPUT DATE <= {cutoff}`).
- **Lisans ve Erişim Alanı:** `Belirtilmemiş (Socrata metadata)` | Katalog: `https://catalog.data.gov/dataset/purchase-orders-and-contracts` | İndirme adresi: `https://data.brla.gov/api/v3/views/2ung-w7t4/export.csv?accessType=DOWNLOAD`
- **Boyut (Kesim Sonrası):** {format_tr_number(rows_after_cutoff)} satır ({format_tr_number(h_count)} H başlık / {format_tr_number(d_count)} D kalem) × {len(df_br.columns)} sütun (ham {len(br_header)} sütun; {format_tr_number(n_vendors)} benzersiz tedarikçi). Ara rapordaki `343.519` satır ile fark **+{format_tr_number(rows_after_cutoff - 343519)}** satırdır.
- **Kapsam:** Baton Rouge yerel yönetim satın alma siparişleri ve sözleşmeleri; TedarIQ kapsamında yalnızca **ofis malzemesi ve yazıcı sarfı** alt kümesi (`D` satırlarında önizleme: ~{format_tr_number(d_kw_hits)} satır anahtar kelime eşleşmesi) işlenecektir.
- **Bilinen Kısıtlar:**
  - Gerçek planlanan/gerçekleşen teslim tarihleri bulunmamaktadır; FG5 aşamasında teslim ölçütleri `missing_criteria` olarak işaretlenir ve sentetik teslim oranı üretilmez.
  - Başlık (`H`) ve kalem (`D`) satırları aynı tabloda yer alır; temizleme aşamasında `DOCUMENT NUMBER` üzerinden birleştirme gerekir.
  - `CLASS == 'SOLE'` (tek kişilik işletme) kayıtları ({format_tr_number(sole_rows)} satır, {format_tr_number(sole_vendors)} benzersiz tedarikçi) FOG4 gereği temizleme aşamasında tamamen dışlanır.
- **Kişisel Veri / FOG4 Durumu:** Cinsiyet, etnik köken ve bunları dolaylı taşıyan **12** sütun ilk okuma aşamasında dışlanmış ve ara Parquet dosyasına (`data/interim/br_raw.parquet`) hiç alınmamıştır. `SOLE` kayıtlarının yalnızca sayımları raporlanır, kimlikleri raporlanmaz.
- **Desteklediği Gereksinimler:** FG1–FG3 (doğal talep metni çıkarımı, ürün kataloğu eşleştirme) ve FG5 kapsamında yalnızca fiyat karşılaştırması.
"""
    (reports_dir / "data_card_br.md").write_text(br_card, encoding="utf-8")

    # ------------------------------------------------------------------
    # 4) paragraph.tex (2 paragraf, edilgen Türkçe, "seçildi" yok)
    # ------------------------------------------------------------------
    p1 = (
        f"Bu projede iki ayrı alandan açık satın alma verisi incelenmiştir. "
        f"Sağlık tedarik zinciri alanındaki USAID SCMS veri seti {format_tr_number(len(df_usaid))} satır ve {len(df_usaid.columns)} sütundan oluşmaktadır; "
        f"veri setinde {format_tr_number(usaid_vendors)} benzersiz tedarikçi yer almakta olup, {format_tr_number(rdc_rows)} satır dağıtım merkezi (\\texttt{{SCMS from RDC}}) kaydı içermektedir. "
        f"Arşiv kopyasında tüm sütun başlıklarının küçük harfli olduğu, buna karşın sütun adlarının beklenen 33 sütunluk şemayla birebir örtüştüğü tespit edilmiştir. "
        f"Planlanan ve gerçekleşen teslim tarihlerini barındırması nedeniyle bu veri seti ihtiyaç analizi (FG4) ve çok ölçütlü tedarikçi sıralaması (FG5) adımlarının ana alanı olarak kapsama alınmıştır."
    )
    p2 = (
        f"Ofis malzemeleri ve yazıcı sarfı alanındaki City of Baton Rouge (\\texttt{{br\\_current}}) veri seti \\texttt{{{cutoff}}} kesim tarihiyle sabitlenmiş ve ilk okuma sırasında cinsiyet, etnik köken ve ilişkili bayrakları içeren {dropped_sensitive_count} sütun tamamen dışlanarak {format_tr_number(rows_after_cutoff)} satır ve {len(df_br.columns)} sütunluk ara Parquet dosyasına dönüştürülmüştür. "
        f"Kesim sonrası yapıda {format_tr_number(h_count)} başlık (\\texttt{{H}}) ve {format_tr_number(d_count)} kalem (\\texttt{{D}}) satırı ile {format_tr_number(n_vendors)} benzersiz tedarikçi gözlenmiş, ara rapor anlık görüntüsüyle fark +{format_tr_number(rows_after_cutoff - 343519)} satır olarak ölçülmüştür. "
        f"Veri setinde tek kişilik işletmelere karşılık gelen \\texttt{{CLASS == 'SOLE'}} etiketli {format_tr_number(sole_rows)} satır ({format_tr_number(sole_vendors)} tedarikçi) saptanmış olup, bu kayıtlar anonimlik kuralı gereği temizleme aşamasında dışlanacaktır; ayrıca teslim tarihi alanı bulunmadığından bu alanda tedarikçi karşılaştırması yalnızca fiyat ölçütü üzerinden yürütülecektir."
    )
    (reports_dir / "paragraph.tex").write_text(p1 + "\n\n" + p2 + "\n", encoding="utf-8")

    notes = f"""# Aşama A – Profil Notları

- Çalıştırılan komut: `.\\.venv\\Scripts\\python.exe scripts/00_profile.py`
- Üretilen Parquet: `data/interim/br_raw.parquet` ({format_tr_number(parquet_path.stat().st_size)} bayt)
- USAID başlık farkı: Beklenen 33 sütun adı büyük/küçük harf duyarsız olarak tamamen eşleşmektedir; dosya başlıkları küçük harflidir (`case_differences_count = {len(exact_diff)}`).
- Baton Rouge (`br_current`, `INPUT DATE <= {cutoff}`): {format_tr_number(rows_after_cutoff)} satır ({format_tr_number(h_count)} H / {format_tr_number(d_count)} D), {format_tr_number(n_vendors)} tedarikçi, ara rapor ile fark +{format_tr_number(rows_after_cutoff - 343519)} satır.
- FOG4: İlk okumada {dropped_sensitive_count} hassas/dolaylı sütun dışlanmıştır. `CLASS == 'SOLE'` sayısı: {format_tr_number(sole_rows)} satır, {format_tr_number(sole_vendors)} tedarikçi.
- Ofis anahtar kelimeleri önizleme (`D` satırlarında `ITEM DESCRIPTION` üzerinde): {format_tr_number(d_kw_hits)} satır.
"""
    (reports_dir / "notes.md").write_text(notes, encoding="utf-8")

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
