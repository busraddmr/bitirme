"""
TedarIQ – tek komut: Aşama A→H ve J (eşleştirme değerlendirmesi) betiklerini sırayla çalıştırır (onay noktaları config'te
onaylanmış hâliyle), ardından pytest çalıştırır ve reports/09_quality/tab_test_summary.tex üretir.

Kullanım:
    .\\.venv\\Scripts\\python.exe scripts/run_all.py              # ham veri yerindeyse
    .\\.venv\\Scripts\\python.exe scripts/run_all.py --with-download   # Aşama 0 dahil (ağ gerekir)
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from tedariq.io_utils import write_latex_table  # noqa: E402

STEPS = [
    ("0", "00_download.py"),
    ("A", "00_profile.py"),
    ("B", "01_clean_usaid.py"),
    ("C", "02_clean_baton_rouge.py"),
    ("C3", "02c_clean_california.py"),
    ("D", "03_load_db.py"),
    ("E", "04_make_synthetic_inventory.py"),
    ("F", "05_supplier_coverage.py"),
    ("G", "06_make_test_requests.py"),
    ("H", "07_make_unit_fixtures.py"),
    ("J", "08_eval_nlp.py"),
    ("J-A", "09_eval_challenge.py --part A"),
    ("J-B", "09_eval_challenge.py --part B"),
]


def run(cmd: list[str]) -> int:
    t0 = time.time()
    print(f"\n>>> {' '.join(cmd)}", flush=True)
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    rc = subprocess.call(cmd, cwd=ROOT, env=env)
    print(f"<<< çıkış kodu {rc} ({time.time() - t0:.0f} sn)", flush=True)
    return rc


def test_summary(junit: Path, out_dir: Path) -> pd.DataFrame:
    root = ET.parse(junit).getroot()
    rows: dict[str, dict[str, int]] = {}
    for tc in root.iter("testcase"):
        f = (tc.get("classname") or "").split(".")[-1] + ".py"
        r = rows.setdefault(f, {"Test sayısı": 0, "Geçen": 0, "Atlanan": 0, "Başarısız": 0})
        r["Test sayısı"] += 1
        if tc.find("skipped") is not None:
            r["Atlanan"] += 1
        elif tc.find("failure") is not None or tc.find("error") is not None:
            r["Başarısız"] += 1
        else:
            r["Geçen"] += 1
    df = pd.DataFrame([{"Test dosyası": k, **v} for k, v in sorted(rows.items())])
    total = df.drop(columns="Test dosyası").sum()
    df = pd.concat([df, pd.DataFrame([{"Test dosyası": "Toplam", **total.to_dict()}])], ignore_index=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    write_latex_table(df, out_dir / "tab_test_summary.tex", caption="Otomatik test özeti (run_all.py çalıştırmasından).",
                      label="tab:test_summary", align="lrrrr",
                      footnote="Atlanan testler, karar modülleri Bitirme II'de yazıldığında açılacak iskelet testlerdir.")
    return df


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--with-download", action="store_true", help="Aşama 0 (veri indirme) dahil")
    args = ap.parse_args()
    py = sys.executable
    for stage, script in STEPS:
        if stage == "0" and not args.with_download:
            print("Aşama 0 atlandı (ham veri yerinde varsayılır; --with-download ile çalıştırılır).")
            continue
        name, *extra = script.split()
        if run([py, str(ROOT / "scripts" / name), *extra]) != 0:
            print(f"Aşama {stage} başarısız; durduruldu.")
            return 1
    junit = ROOT / "reports" / "09_quality" / "pytest_junit.xml"
    junit.parent.mkdir(parents=True, exist_ok=True)
    rc = run([py, "-m", "pytest", "-q", f"--junitxml={junit}"])
    df = test_summary(junit, junit.parent)
    print(df.to_string(index=False))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
