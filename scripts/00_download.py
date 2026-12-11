"""
TedarIQ – Aşama 0: Resmî kaynaklardan veri indirme, USAID doğrulama,
FOG4 sütun filtreleme ve ara rapor karşılaştırması.
"""
from __future__ import annotations

import csv
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from tedariq.io_utils import (
    compute_sha256,
    format_tr_number,
    get_git_commit,
    load_yaml,
    utc_now_iso,
    write_latex_table,
)


def _session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": "TedarIQ-DataPipeline/0.2 (+academic-research)"})
    return s


def _request_with_retry(
    sess: requests.Session,
    url: str,
    *,
    stream: bool = False,
    retries: int = 3,
    timeout: tuple[int, int] = (20, 120),
) -> requests.Response:
    last_exc: Optional[Exception] = None
    for attempt in range(1, retries + 1):
        try:
            resp = sess.get(url, stream=stream, timeout=timeout, allow_redirects=True)
            if resp.status_code in (401, 403):
                raise PermissionError(
                    f"Erişim reddedildi (HTTP {resp.status_code}): {url}"
                )
            resp.raise_for_status()
            # HTML giriş/captcha sayfası dönmediğinden emin ol
            ctype = resp.headers.get("Content-Type", "").lower()
            if "text/html" in ctype:
                raise PermissionError(
                    f"CSV/JSON yerine HTML (olası giriş veya captcha) döndü: {url}"
                )
            return resp
        except PermissionError:
            raise
        except Exception as exc:
            last_exc = exc
            if attempt < retries:
                time.sleep(2 * attempt)
    raise RuntimeError(f"{retries} deneme sonunda indirilemedi ({url}): {last_exc}")


def _fetch_socrata_metadata(
    sess: requests.Session,
    key: str,
    cfg: dict[str, Any],
    interim_dir: Path,
) -> dict[str, Any]:
    meta_url = cfg["metadata_url"]
    resp = _request_with_retry(sess, meta_url, stream=False)
    meta = resp.json()

    rows_updated_ts = meta.get("rowsUpdatedAt")
    if isinstance(rows_updated_ts, (int, float)):
        portal_last_modified = datetime.fromtimestamp(
            rows_updated_ts, tz=timezone.utc
        ).strftime("%Y-%m-%dT%H:%M:%SZ")
    else:
        portal_last_modified = str(rows_updated_ts) if rows_updated_ts else None

    sensitive_set = {c.strip().upper() for c in cfg.get("sensitive_columns", [])}
    raw_cols = meta.get("columns", [])
    safe_cols: list[dict[str, Any]] = []
    dropped_count = 0
    for col in raw_cols:
        col_name = str(col.get("name", "")).strip()
        if col_name.upper() in sensitive_set:
            dropped_count += 1
            continue
        safe_cols.append(
            {
                "name": col_name,
                "fieldName": col.get("fieldName"),
                "dataTypeName": col.get("dataTypeName"),
                "description": col.get("description"),
            }
        )

    col_out = interim_dir / f"{key}_columns.json"
    col_out.parent.mkdir(parents=True, exist_ok=True)
    col_out.write_text(
        json.dumps(
            {
                "dataset": key,
                "socrata_id": cfg["socrata_id"],
                "portal_last_modified": portal_last_modified,
                "license": (
                    meta["license"].get("name")
                    if isinstance(meta.get("license"), dict)
                    else meta.get("licenseId")
                )
                or "Belirtilmemiş (Socrata metadata)",
                "dropped_sensitive_count": dropped_count,
                "column_count_kept": len(safe_cols),
                "columns": safe_cols,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    license_name = None
    if isinstance(meta.get("license"), dict):
        license_name = meta["license"].get("name")
    license_name = license_name or meta.get("licenseId") or "Belirtilmemiş (Socrata metadata)"

    return {
        "portal_last_modified": portal_last_modified,
        "license": license_name,
        "dropped_sensitive_count": dropped_count,
        "metadata_column_count": len(raw_cols),
    }


def _download_stream(
    sess: requests.Session,
    url: str,
    dest: Path,
    label: str,
) -> tuple[int, int]:
    part_path = dest.with_suffix(dest.suffix + ".part")
    resp = _request_with_retry(sess, url, stream=True)
    status = resp.status_code
    total_bytes = 0
    next_report = 10 * 1024 * 1024
    with open(part_path, "wb") as f:
        for chunk in resp.iter_content(chunk_size=1024 * 1024):
            if not chunk:
                continue
            f.write(chunk)
            total_bytes += len(chunk)
            if total_bytes >= next_report:
                print(f"  [{label}] {total_bytes / (1024 * 1024):.1f} MB indirildi...")
                next_report += 10 * 1024 * 1024
    part_path.replace(dest)
    print(f"  [{label}] Tamamlandı: {total_bytes / (1024 * 1024):.2f} MB")
    return status, total_bytes


def _download_soda_paginated(
    sess: requests.Session,
    soda_url: str,
    dest: Path,
    label: str,
    limit: int = 50000,
) -> tuple[int, int]:
    part_path = dest.with_suffix(dest.suffix + ".part")
    offset = 0
    total_bytes = 0
    last_status = 200
    with open(part_path, "wb") as out_f:
        while True:
            page_url = f"{soda_url}?$limit={limit}&$offset={offset}&$order=:id"
            resp = _request_with_retry(sess, page_url, stream=False)
            last_status = resp.status_code
            lines = resp.content.splitlines(keepends=True)
            if not lines:
                break
            if offset == 0:
                out_f.writelines(lines)
                total_bytes += sum(len(x) for x in lines)
                data_rows = len(lines) - 1
            else:
                if len(lines) <= 1:
                    break
                out_f.writelines(lines[1:])
                total_bytes += sum(len(x) for x in lines[1:])
                data_rows = len(lines) - 1
            print(f"  [{label}] SODA sayfa offset={offset}, satır={data_rows}")
            if data_rows < limit:
                break
            offset += limit
    part_path.replace(dest)
    return last_status, total_bytes


def _load_existing_manifest(manifest_path: Path) -> dict[str, dict[str, Any]]:
    if not manifest_path.exists():
        return {}
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    out: dict[str, dict[str, Any]] = {}
    for entry in data.get("runs", []):
        out[entry["input_file"]] = entry
    return out


def _read_csv_header_and_count(path: Path) -> tuple[list[str], int]:
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        row_count = sum(1 for _ in reader)
    return header, row_count


def _read_br_safe(
    csv_path: Path,
    sensitive_cols: list[str],
    interim_dir: Path,
    key: str,
) -> tuple[pd.DataFrame, int, int]:
    """FOG4: hassas sütunları ilk okumadan dışlar (usecols ile hiç okumaz)."""
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        header = next(csv.reader(f))

    sensitive_upper = {c.strip().upper() for c in sensitive_cols}
    keep_cols = [c for c in header if c.strip().upper() not in sensitive_upper]
    dropped_in_csv = len(header) - len(keep_cols)

    # Eğer metadata JSON mevcut değilse veya CSV'de ek kontrol gerekirse güncelle
    col_json_path = interim_dir / f"{key}_columns.json"
    if not col_json_path.exists():
        col_json_path.parent.mkdir(parents=True, exist_ok=True)
        col_json_path.write_text(
            json.dumps(
                {
                    "dataset": key,
                    "dropped_sensitive_count": dropped_in_csv,
                    "column_count_kept": len(keep_cols),
                    "columns": [{"name": c} for c in keep_cols],
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    df = pd.read_csv(
        csv_path,
        usecols=keep_cols,
        dtype=str,
        keep_default_na=False,
        low_memory=False,
    )
    return df, len(header), dropped_in_csv


def _parse_dates_series(s: pd.Series) -> pd.Series:
    cleaned = s.astype(str).str.strip()
    cleaned = cleaned.replace({"": pd.NA, "nan": pd.NA, "None": pd.NA})
    return pd.to_datetime(cleaned, errors="coerce")


def _analyze_br_dataset(df: pd.DataFrame, name: str) -> dict[str, Any]:
    rec_col = "RECORD TYPE" if "RECORD TYPE" in df.columns else None
    vendor_col = "VENDOR NAME 1" if "VENDOR NAME 1" in df.columns else None
    vtype_col = "VENDOR TYPE" if "VENDOR TYPE" in df.columns else None
    class_col = "CLASS" if "CLASS" in df.columns else None

    rec_counts: dict[str, int] = {}
    if rec_col:
        vc = df[rec_col].str.strip().value_counts(dropna=False)
        rec_counts = {str(k): int(v) for k, v in vc.items()}

    n_vendors_all = 0
    n_vendors_h = 0
    if vendor_col:
        v_series = df[vendor_col].astype(str).str.strip()
        v_non_empty = v_series[v_series != ""]
        n_vendors_all = int(v_non_empty.nunique())
        if rec_col:
            h_mask = df[rec_col].str.strip() == "H"
            vh = df.loc[h_mask, vendor_col].astype(str).str.strip()
            n_vendors_h = int(vh[vh != ""].nunique())

    sole_rows = None
    sole_vendors = None
    sole_col_found = None
    has_vendor_type = vtype_col is not None
    has_class = class_col is not None
    for cand in (class_col, vtype_col):
        if cand:
            vals = df[cand].astype(str).str.strip().str.upper()
            m = vals == "SOLE"
            if m.any():
                sole_col_found = cand
                sole_rows = int(m.sum())
                if vendor_col:
                    sv = df.loc[m, vendor_col].astype(str).str.strip()
                    sole_vendors = int(sv[sv != ""].nunique())
                break
    if sole_col_found is None and (has_class or has_vendor_type):
        sole_rows = 0
        sole_vendors = 0

    # Tarih sütunlarını incele
    date_candidates = [c for c in df.columns if "DATE" in c.upper()]
    date_ranges: dict[str, dict[str, Any]] = {}
    for dc in date_candidates:
        parsed = _parse_dates_series(df[dc])
        valid = parsed.dropna()
        if len(valid) > 0:
            date_ranges[dc] = {
                "non_null": int(len(valid)),
                "min": valid.min().strftime("%Y-%m-%d"),
                "max": valid.max().strftime("%Y-%m-%d"),
            }

    return {
        "dataset": name,
        "rows": int(len(df)),
        "record_type_counts": rec_counts,
        "h_count": rec_counts.get("H", 0),
        "d_count": rec_counts.get("D", 0),
        "unique_vendors_all": n_vendors_all,
        "unique_vendors_h": n_vendors_h,
        "has_vendor_type": has_vendor_type,
        "has_class": has_class,
        "sole_column": sole_col_found,
        "sole_rows": sole_rows,
        "sole_unique_vendors": sole_vendors,
        "date_ranges": date_ranges,
    }


def _find_cutoff_for_target(
    df: pd.DataFrame,
    date_col: str,
    target_rows: int = 343519,
    label: str = "",
) -> Optional[dict[str, Any]]:
    if date_col not in df.columns:
        return None
    dates = _parse_dates_series(df[date_col])
    # H satırından D satırına tarih taşıma (eğer PO NUM varsa ve D satırında tarih boşsa)
    work = pd.DataFrame({"dt": dates})
    if "RECORD TYPE" in df.columns:
        work["rec"] = df["RECORD TYPE"].astype(str).str.strip()
    if "VENDOR NAME 1" in df.columns:
        work["vendor"] = df["VENDOR NAME 1"].astype(str).str.strip()
    if "PO NUMBER" in df.columns:
        work["po"] = df["PO NUMBER"].astype(str).str.strip()

    # Eğer D satırlarında date boş ama aynı PO'nun H satırında doluysa doldurmayı da dene
    if "po" in work.columns and work["dt"].isna().any():
        po_dates = work.dropna(subset=["dt"]).groupby("po")["dt"].first()
        work["dt_filled"] = work["dt"].fillna(work["po"].map(po_dates))
        used_col = "dt_filled"
    else:
        used_col = "dt"

    valid = work.dropna(subset=[used_col]).copy()
    if valid.empty:
        return None

    daily = valid.groupby(valid[used_col].dt.strftime("%Y-%m-%d")).size().sort_index()
    cum = daily.cumsum()
    diffs = (cum - target_rows).abs()
    best_date = diffs.idxmin()
    best_cum = int(cum.loc[best_date])
    exact_matches = cum[cum == target_rows]
    exact_date = str(exact_matches.index[0]) if len(exact_matches) > 0 else None

    sub = valid[valid[used_col].dt.strftime("%Y-%m-%d") <= best_date]
    h_sub = int((sub["rec"] == "H").sum()) if "rec" in sub.columns else None
    d_sub = int((sub["rec"] == "D").sum()) if "rec" in sub.columns else None
    v_sub = int(sub.loc[sub["vendor"] != "", "vendor"].nunique()) if "vendor" in sub.columns else None

    return {
        "label": label,
        "date_col": date_col,
        "valid_dated_rows": int(len(valid)),
        "null_dated_rows": int(len(work) - len(valid)),
        "exact_match_date": exact_date,
        "closest_cutoff_date": str(best_date),
        "cumulative_rows_at_cutoff": best_cum,
        "diff_from_343519": int(best_cum - target_rows),
        "h_at_cutoff": h_sub,
        "d_at_cutoff": d_sub,
        "unique_vendors_at_cutoff": v_sub,
    }


def main() -> int:
    sources_cfg = load_yaml(ROOT / "config" / "sources.yaml")["sources"]
    settings_cfg = load_yaml(ROOT / "config" / "settings.yaml")
    raw_dir = ROOT / settings_cfg["paths"]["raw_dir"]
    interim_dir = ROOT / settings_cfg["paths"]["interim_dir"]
    reports_dir = ROOT / settings_cfg["paths"]["reports_dir"] / "00_download"
    manifest_path = ROOT / settings_cfg["paths"]["manifest_json"]
    raw_dir.mkdir(parents=True, exist_ok=True)
    interim_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    existing_manifest = _load_existing_manifest(manifest_path)
    git_commit = get_git_commit(ROOT)
    sess = _session()

    manifest_runs: list[dict[str, Any]] = []
    provenance_rows: list[dict[str, Any]] = []
    provenance_md_blocks: list[str] = []

    # ------------------------------------------------------------------
    # 1) USAID (indirme yok, sadece doğrulama)
    # ------------------------------------------------------------------
    u_cfg = sources_cfg["usaid"]
    u_path = ROOT / u_cfg["target_file"]
    if not u_path.exists():
        print(
            f"HATA: {u_path} bulunamadı. USAID dosyası otomatik indirilmez; "
            f"lütfen dosyayı {u_path} konumuna yerleştirin.",
            file=sys.stderr,
        )
        return 1

    u_started = utc_now_iso()
    u_sha256 = compute_sha256(u_path)
    u_bytes = u_path.stat().st_size
    u_header, u_rows = _read_csv_header_and_count(u_path)
    u_cols = len(u_header)
    u_sha_ok = u_sha256 == u_cfg["expected_sha256"]
    print(
        f"[usaid] Doğrulama: satır={u_rows} (beklenen {u_cfg['expected_rows']}), "
        f"sütun={u_cols} (beklenen {u_cfg['expected_cols']}), "
        f"sha256_eşleşti={u_sha_ok}"
    )

    # USAID sütun listesini data/interim/usaid_columns.json içine kaydet
    (interim_dir / "usaid_columns.json").write_text(
        json.dumps(
            {
                "dataset": "usaid",
                "socrata_id": u_cfg["socrata_id"],
                "portal_last_modified": u_cfg["portal_last_modified"],
                "dropped_sensitive_count": 0,
                "column_count_kept": u_cols,
                "columns": [{"name": c} for c in u_header],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    u_finished = utc_now_iso()
    u_params = {
        "url": u_cfg["manual_source_url"],
        "socrata_id": u_cfg["socrata_id"],
        "downloaded_at_utc": u_cfg["archived_at"] + "T18:51:37Z",
        "http_status": None,
        "bytes": u_bytes,
        "portal_last_modified": u_cfg["portal_last_modified"],
        "verified_at_utc": u_finished,
        "expected_sha256_match": u_sha_ok,
    }
    manifest_runs.append(
        {
            "run_id": f"{u_started}_download_usaid",
            "step": "download",
            "script_name": "scripts/00_download.py",
            "git_commit": git_commit,
            "random_seed": None,
            "input_file": u_cfg["target_file"],
            "input_sha256": u_sha256,
            "rows_in": None,
            "rows_out": u_rows,
            "params_json": u_params,
            "started_at": u_started,
            "finished_at": u_finished,
        }
    )
    provenance_rows.append(
        {
            "Kaynak": "USAID SCMS (Internet Archive)",
            "Kimlik": u_cfg["socrata_id"],
            "İndirme / Arşiv Tarihi (UTC)": u_cfg["archived_at"],
            "Satır": u_rows,
            "Sütun": u_cols,
        }
    )
    provenance_md_blocks.append(
        "\n".join(
            [
                "### `usaid` – USAID Supply Chain Shipment Pricing Data",
                f"- **Kaynak / Portal:** {u_cfg['portal']} (Internet Archive kopyası; portal Şubat 2025'te kapandı)",
                f"- **Socrata Kimliği:** `{u_cfg['socrata_id']}`",
                f"- **Adres:** `{u_cfg['manual_source_url']}`",
                f"- **Arşiv Tarihi (UTC):** `{u_cfg['archived_at']}` (doğrulama: `{u_finished}`)",
                f"- **Dosya:** `{u_cfg['target_file']}`",
                f"- **SHA-256:** `{u_sha256}` (beklenenle eşleşme: `{u_sha_ok}`)",
                f"- **Boyut:** {format_tr_number(u_bytes)} bayt ({u_rows} satır × {u_cols} sütun)",
                f"- **Portal Son Güncelleme:** `{u_cfg['portal_last_modified']}`",
                "- **Lisans / Kullanım Koşulu:** AmeriGEOSS metadata'sında `CC BY-ND 4.0`; `rights` alanında `CC-BY` + kaynak ortağa atıf (iki kayıt da korunmuştur).",
            ]
        )
    )

    # ------------------------------------------------------------------
    # 2) Baton Rouge (br_current ve br_legacy) indirme
    # ------------------------------------------------------------------
    br_stats: dict[str, dict[str, Any]] = {}
    br_dfs: dict[str, pd.DataFrame] = {}

    for key in ("br_current", "br_legacy"):
        cfg = sources_cfg[key]
        dest = ROOT / cfg["target_file"]
        started = utc_now_iso()

        prev = existing_manifest.get(cfg["target_file"])
        reused = False
        used_url = cfg["urls"][0]
        http_status: Optional[int] = None
        col_json_path = interim_dir / f"{key}_columns.json"

        if dest.exists() and prev and prev.get("input_sha256"):
            curr_sha = compute_sha256(dest)
            if curr_sha == prev["input_sha256"]:
                reused = True
                sha256_val = curr_sha
                size_bytes = dest.stat().st_size
                prev_params = prev.get("params_json", {})
                used_url = prev_params.get("url", used_url)
                http_status = prev_params.get("http_status")
                downloaded_at = prev_params.get("downloaded_at_utc", utc_now_iso())
                if col_json_path.exists():
                    col_meta = json.loads(col_json_path.read_text(encoding="utf-8"))
                    meta_info = {
                        "portal_last_modified": prev_params.get("portal_last_modified")
                        or col_meta.get("portal_last_modified"),
                        "license": col_meta.get("license") or "Belirtilmemiş (Socrata metadata)",
                        "dropped_sensitive_count": col_meta.get("dropped_sensitive_count", 0),
                    }
                else:
                    meta_info = _fetch_socrata_metadata(sess, key, cfg, interim_dir)
                print(f"[{key}] Mevcut dosya SHA-256 eşleşti; yeniden indirilmedi.")

        if not reused:
            meta_info = _fetch_socrata_metadata(sess, key, cfg, interim_dir)

        if not reused:
            downloaded = False
            failure_reasons: list[str] = []
            for candidate_url in cfg["urls"]:
                try:
                    print(f"[{key}] İndiriliyor: {candidate_url}")
                    http_status, size_bytes = _download_stream(sess, candidate_url, dest, key)
                    used_url = candidate_url
                    downloaded = True
                    break
                except PermissionError as exc:
                    print(
                        f"DURDURULDU [{key}]: {candidate_url} -> {exc}\n"
                        f"Lütfen dosyayı manuel olarak {cfg['target_file']} konumuna yerleştirin.",
                        file=sys.stderr,
                    )
                    return 2
                except Exception as exc:
                    failure_reasons.append(f"{candidate_url} -> {exc}")

            if not downloaded and cfg.get("soda_url"):
                try:
                    print(f"[{key}] SODA sayfalama deneniyor: {cfg['soda_url']}")
                    http_status, size_bytes = _download_soda_paginated(
                        sess, cfg["soda_url"], dest, key
                    )
                    used_url = cfg["soda_url"]
                    downloaded = True
                except PermissionError as exc:
                    print(
                        f"DURDURULDU [{key}]: {cfg['soda_url']} -> {exc}\n"
                        f"Lütfen dosyayı manuel olarak {cfg['target_file']} konumuna yerleştirin.",
                        file=sys.stderr,
                    )
                    return 2
                except Exception as exc:
                    failure_reasons.append(f"{cfg['soda_url']} -> {exc}")

            if not downloaded:
                print(
                    f"HATA [{key}]: Tüm indirme adresleri başarısız:\n"
                    + "\n".join(f"  - {r}" for r in failure_reasons)
                    + f"\nLütfen dosyayı {cfg['target_file']} konumuna yerleştirin.",
                    file=sys.stderr,
                )
                return 3

            sha256_val = compute_sha256(dest)
            downloaded_at = utc_now_iso()

        # İlk okumada FOG4 sütunlarını dışla
        df_br, raw_col_count, dropped_csv = _read_br_safe(
            dest, cfg.get("sensitive_columns", []), interim_dir, key
        )
        br_dfs[key] = df_br
        stats = _analyze_br_dataset(df_br, key)
        stats["raw_col_count"] = raw_col_count
        stats["kept_col_count"] = len(df_br.columns)
        stats["dropped_sensitive_count"] = dropped_csv
        br_stats[key] = stats

        finished = utc_now_iso()
        params = {
            "url": used_url,
            "socrata_id": cfg["socrata_id"],
            "downloaded_at_utc": downloaded_at,
            "http_status": http_status,
            "bytes": size_bytes,
            "portal_last_modified": meta_info["portal_last_modified"],
            "dropped_sensitive_count": dropped_csv,
        }
        manifest_runs.append(
            {
                "run_id": f"{started}_download_{key}",
                "step": "download",
                "script_name": "scripts/00_download.py",
                "git_commit": git_commit,
                "random_seed": None,
                "input_file": cfg["target_file"],
                "input_sha256": sha256_val,
                "rows_in": None,
                "rows_out": int(len(df_br)),
                "params_json": params,
                "started_at": started,
                "finished_at": finished,
            }
        )
        provenance_rows.append(
            {
                "Kaynak": cfg["title"],
                "Kimlik": cfg["socrata_id"],
                "İndirme / Arşiv Tarihi (UTC)": downloaded_at[:10],
                "Satır": int(len(df_br)),
                "Sütun": f"{len(df_br.columns)} (ham {raw_col_count}, {dropped_csv} hassas dışlandı)",
            }
        )
        provenance_md_blocks.append(
            "\n".join(
                [
                    f"### `{key}` – {cfg['title']}",
                    f"- **Kaynak / Portal:** {cfg['portal']}",
                    f"- **Socrata Kimliği:** `{cfg['socrata_id']}`",
                    f"- **Adres:** `{used_url}`",
                    f"- **İndirme Tarihi (UTC):** `{downloaded_at}`",
                    f"- **Dosya:** `{cfg['target_file']}`",
                    f"- **SHA-256:** `{sha256_val}`",
                    f"- **Boyut:** {format_tr_number(size_bytes)} bayt ({format_tr_number(len(df_br))} satır × {raw_col_count} ham sütun; ilk okumada {dropped_csv} hassas/kişisel sütun dışlandı → {len(df_br.columns)} sütun)",
                    f"- **Portal Son Güncelleme (`rowsUpdatedAt`):** `{meta_info['portal_last_modified']}`",
                    f"- **Lisans / Kullanım Koşulu:** `{meta_info['license']}` (katalog: {cfg['catalog_url']})",
                ]
            )
        )

    # MANIFEST.json yaz
    manifest_path.write_text(
        json.dumps(
            {
                "generated_at_utc": utc_now_iso(),
                "git_commit": git_commit,
                "runs": manifest_runs,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    # ------------------------------------------------------------------
    # 3) Ara rapor karşılaştırması ve kesim tarihi (343.519 hedefi)
    # ------------------------------------------------------------------
    cur_df = br_dfs["br_current"]
    leg_df = br_dfs["br_legacy"]

    # Birleşim analizi (ortak sütunlar üzerinden)
    common_cols = [c for c in cur_df.columns if c in set(leg_df.columns)]
    combined_df = pd.concat(
        [leg_df[common_cols], cur_df[common_cols]], ignore_index=True
    )
    combined_stats = _analyze_br_dataset(combined_df, "br_legacy+br_current")

    # SOLE aktarım testi: br_current'taki SOLE VENDOR NAME 1 değerleri br_legacy'de kaç satırda var?
    cur_sole_vendors = set()
    sole_col = br_stats["br_current"].get("sole_column")
    if sole_col and sole_col in cur_df.columns and "VENDOR NAME 1" in cur_df.columns:
        sole_mask = cur_df[sole_col].astype(str).str.strip().str.upper() == "SOLE"
        cur_sole_vendors = {
            v.strip().upper()
            for v in cur_df.loc[sole_mask, "VENDOR NAME 1"].astype(str)
            if v.strip()
        }
    leg_sole_match_rows = 0
    leg_sole_match_vendors = 0
    if "VENDOR NAME 1" in leg_df.columns and cur_sole_vendors:
        leg_v_norm = leg_df["VENDOR NAME 1"].astype(str).str.strip().str.upper()
        m = leg_v_norm.isin(cur_sole_vendors)
        leg_sole_match_rows = int(m.sum())
        leg_sole_match_vendors = int(leg_v_norm[m].nunique())

    # Kesim tarihi aramaları (343.519 hedefi)
    cutoff_candidates: list[dict[str, Any]] = []
    for ds_name, df_obj in (
        ("br_current", cur_df),
        ("br_legacy+br_current", combined_df),
    ):
        for dc in [c for c in df_obj.columns if "DATE" in c.upper()]:
            res = _find_cutoff_for_target(df_obj, dc, target_rows=343519, label=ds_name)
            if res:
                cutoff_candidates.append(res)

    # En yakın adayı bul
    best_cutoff = (
        min(cutoff_candidates, key=lambda x: abs(x["diff_from_343519"]))
        if cutoff_candidates
        else None
    )

    analysis = {
        "usaid": {
            "rows": u_rows,
            "cols": u_cols,
            "sha256": u_sha256,
            "expected_sha256_match": u_sha_ok,
        },
        "interim_baseline_br": {
            "rows": 343519,
            "h_count": 92733,
            "d_count": 250786,
            "unique_vendors": 4035,
        },
        "br_current": br_stats["br_current"],
        "br_legacy": br_stats["br_legacy"],
        "br_combined": combined_stats,
        "sole_transfer_check": {
            "sole_column_in_br_current": sole_col,
            "br_current_sole_rows": br_stats["br_current"]["sole_rows"],
            "br_current_sole_vendors": br_stats["br_current"]["sole_unique_vendors"],
            "br_legacy_has_class": br_stats["br_legacy"].get("has_class"),
            "br_legacy_has_vendor_type": br_stats["br_legacy"].get("has_vendor_type"),
            "br_legacy_matched_rows_by_vendor_name": leg_sole_match_rows,
            "br_legacy_matched_vendors_by_vendor_name": leg_sole_match_vendors,
        },
        "cutoff_candidates": cutoff_candidates,
        "best_cutoff": best_cutoff,
    }
    (interim_dir / "br_cutoff_analysis.json").write_text(
        json.dumps(analysis, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # ------------------------------------------------------------------
    # 4) Rapor çıktıları (reports/00_download/)
    # ------------------------------------------------------------------
    (reports_dir / "provenance.md").write_text(
        "# TedarIQ – Aşama 0 Veri Kökeni (Provenance)\n\n"
        + "\n\n".join(provenance_md_blocks)
        + "\n",
        encoding="utf-8",
    )

    df_prov = pd.DataFrame(provenance_rows)
    write_latex_table(
        df_prov,
        reports_dir / "tab_data_provenance.tex",
        caption="Aşama 0 kapsamında doğrulanan ve indirilen veri kaynaklarının köken özeti.",
        label="tab:data_provenance",
        footnote="USAID verisi Şubat 2025 öncesi Internet Archive kopyasından doğrulanmıştır; Baton Rouge verilerinde hassas/kişisel sütunlar ilk okumada dışlanmıştır.",
    )

    # Ara rapor vs yeni indirme karşılaştırma tablosu
    cur_s = br_stats["br_current"]
    leg_s = br_stats["br_legacy"]
    cur_date_range = cur_s["date_ranges"].get("ORDER DATE") or next(iter(cur_s["date_ranges"].values()), {})
    leg_date_range = leg_s["date_ranges"].get("ORDER DATE") or next(iter(leg_s["date_ranges"].values()), {})

    comp_rows = [
        {
            "Ölçüt": "USAID satır × sütun",
            "Ara Rapor": "10.324 × 33",
            "Yeni İndirme / Doğrulama": f"{format_tr_number(u_rows)} × {u_cols}",
            "Fark": format_tr_number(u_rows - 10324) + " satır",
        },
        {
            "Ölçüt": "BR toplam satır (br_current)",
            "Ara Rapor": "343.519",
            "Yeni İndirme / Doğrulama": format_tr_number(cur_s["rows"]),
            "Fark": format_tr_number(cur_s["rows"] - 343519),
        },
        {
            "Ölçüt": "BR H / D satırları (br_current)",
            "Ara Rapor": "92.733 / 250.786",
            "Yeni İndirme / Doğrulama": f"{format_tr_number(cur_s['h_count'])} / {format_tr_number(cur_s['d_count'])}",
            "Fark": f"{format_tr_number(cur_s['h_count'] - 92733)} / {format_tr_number(cur_s['d_count'] - 250786)}",
        },
        {
            "Ölçüt": "BR tedarikçi sayısı (br_current, tüm / H)",
            "Ara Rapor": "4.035",
            "Yeni İndirme / Doğrulama": f"{format_tr_number(cur_s['unique_vendors_all'])} / {format_tr_number(cur_s['unique_vendors_h'])}",
            "Fark": format_tr_number(cur_s["unique_vendors_all"] - 4035),
        },
        {
            "Ölçüt": "BR toplam satır (br_legacy)",
            "Ara Rapor": "343.519",
            "Yeni İndirme / Doğrulama": format_tr_number(leg_s["rows"]),
            "Fark": format_tr_number(leg_s["rows"] - 343519),
        },
        {
            "Ölçüt": "BR H / D satırları (br_legacy)",
            "Ara Rapor": "92.733 / 250.786",
            "Yeni İndirme / Doğrulama": f"{format_tr_number(leg_s['h_count'])} / {format_tr_number(leg_s['d_count'])}",
            "Fark": f"{format_tr_number(leg_s['h_count'] - 92733)} / {format_tr_number(leg_s['d_count'] - 250786)}",
        },
        {
            "Ölçüt": "BR toplam satır (birleşim)",
            "Ara Rapor": "343.519",
            "Yeni İndirme / Doğrulama": format_tr_number(combined_stats["rows"]),
            "Fark": format_tr_number(combined_stats["rows"] - 343519),
        },
    ]
    if best_cutoff:
        comp_rows.append(
            {
                "Ölçüt": f"En yakın kesim ({best_cutoff['label']}, {best_cutoff['date_col']} <= {best_cutoff['closest_cutoff_date']})",
                "Ara Rapor": "343.519",
                "Yeni İndirme / Doğrulama": format_tr_number(best_cutoff["cumulative_rows_at_cutoff"]),
                "Fark": format_tr_number(best_cutoff["diff_from_343519"]),
            }
        )

    write_latex_table(
        pd.DataFrame(comp_rows),
        reports_dir / "tab_interim_vs_download.tex",
        caption="Ara rapor veri özeti ile resmî kaynaklardan indirilen/doğrulanan verilerin karşılaştırması.",
        label="tab:interim_vs_download",
        align="lrrr",
        footnote="Baton Rouge kaynaklarında tarih aralığı br_current için "
        + f"{cur_date_range.get('min', '?')}..{cur_date_range.get('max', '?')}, "
        + f"br_legacy için {leg_date_range.get('min', '?')}..{leg_date_range.get('max', '?')} olarak gözlenmiştir.",
    )

    # paragraph.tex ("seçildi" yok!)
    cutoff_text = (
        f"Canlı veri setinin ara rapor dönemindeki büyüklüğüne en yakın kesim noktası "
        f"\\texttt{{{best_cutoff['closest_cutoff_date']}}} tarihi olarak belirlenmiş "
        f"ve bu kesimde {format_tr_number(best_cutoff['cumulative_rows_at_cutoff'])} satıra ulaşılmıştır."
        if best_cutoff
        else "Canlı veri seti için kesim tarihi incelemesi tamamlanmıştır."
    )
    paragraph_tex = (
        "Bu çalışmada iki açık satın alma veri kaynağı kapsama alınmıştır. "
        f"Sağlık tedarik zinciri alanındaki USAID SCMS veri seti (Socrata kimliği \\texttt{{{u_cfg['socrata_id']}}}), "
        f"resmî portalın Şubat 2025'te kapanması nedeniyle 29 Ocak 2025 tarihli Internet Archive kopyasından "
        f"sağlanan dosya üzerinden SHA-256 doğrulaması ile {format_tr_number(u_rows)} satır ve {u_cols} sütun olarak teyit edilmiştir. "
        f"Ofis ve yazıcı sarfı alanındaki City of Baton Rouge satın alma verileri ise \\texttt{{data.brla.gov}} portalından "
        f"\\texttt{{br\\_current}} (\\texttt{{{sources_cfg['br_current']['socrata_id']}}}, {format_tr_number(cur_s['rows'])} satır) ve "
        f"\\texttt{{br\\_legacy}} (\\texttt{{{sources_cfg['br_legacy']['socrata_id']}}}, {format_tr_number(leg_s['rows'])} satır) "
        f"kaynaklarından indirilmiş, cinsiyet/etnik köken ve kişisel veri içeren sütunlar ilk okuma aşamasında dışlanmıştır. "
        f"{cutoff_text}\n"
    )
    (reports_dir / "paragraph.tex").write_text(paragraph_tex, encoding="utf-8")

    notes_md = (
        "# Aşama 0 Notları\n\n"
        "- Çalıştırılan komut: `.\\.venv\\Scripts\\python.exe scripts/00_download.py`\n"
        "- Üretilen ara analiz: `data/interim/br_cutoff_analysis.json`\n"
        "- Köken günlüğü: `data/raw/MANIFEST.json`\n"
        "- Sütun listeleri (hassas sütun adları hariç): `data/interim/usaid_columns.json`, "
        "`data/interim/br_current_columns.json`, `data/interim/br_legacy_columns.json`\n"
    )
    (reports_dir / "notes.md").write_text(notes_md, encoding="utf-8")

    print("\n=== ONAY NOKTASI 0 ÖZETİ ===")
    print(json.dumps(analysis, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
