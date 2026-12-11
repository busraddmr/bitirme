"""Aşama J2 (v2) – Elle yazılmış zorlu test seti değerlendirmesi.

  --part A : geliştirme parçası (hatalar incelenip yöntem iyileştirilir)
  --part B : kapalı parça (yöntem dondurulduktan sonra bir kez ölçülür; sonuç olduğu gibi raporlanır)
Çıktı: reports/10_eval_nlp/challenge_<part>.csv ve tab_challenge.tex (B çalıştırıldığında)
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tedariq.io_utils import format_tr_number, load_yaml, write_latex_table  # noqa: E402
from tedariq.nlp.extract import extract  # noqa: E402
from tedariq.nlp.match import CatalogIndex  # noqa: E402


def load_index(conn, domains, tuned, abbrev):
    prods = pd.read_sql_query("SELECT product_id, domain, name_norm, base_unit FROM products ORDER BY product_id", conn)
    w = tuned["hybrid_weights"]
    idx = {}
    for d, g in prods.groupby("domain"):
        if d in domains:
            ix = CatalogIndex(g.product_id.tolist(), g.name_norm.tolist(), abbrev, units=g.base_unit.tolist(), already_normalized=True)
            ix.weights = (w["char"], w["token_set"], w["coverage"])
            idx[d] = ix
    return idx


def evaluate(cases, idx, thr) -> pd.DataFrame:
    rows = []
    for c in cases:
        got = extract(c["text"], datetime.fromisoformat(c["received_at"]))
        for j, gold in enumerate(c["items"]):
            g = got[j] if j < len(got) else None
            row = {"id": c["id"], "item": j + 1, "n_items_ok": len(got) == len(c["items"])}
            if g is None:
                row.update(qty_ok=False, unit_ok=False, date_ok=False, missing_ok=False, status="(kalem yok)", decision_ok=False)
                rows.append(row); continue
            gm = sorted(m for m in gold.get("missing", []) if m != "variant")
            row.update(
                qty_ok=g.quantity == gold["quantity"], unit_ok=g.unit == gold["unit"],
                date_ok=(str(g.due_date) if g.due_date else None) == gold["due_date"],
                missing_ok=sorted(g.missing_fields) == gm, product_text=g.product_text,
                got_qty=g.quantity, got_unit=g.unit, got_date=str(g.due_date) if g.due_date else None)
            if g.product_text:
                o = idx[c["domain"]].decide(g.product_text, thr, unit=g.unit)
                row["status"], row["selected"] = o.status, o.selected_product_id
                row["top"] = o.candidates[0].name if o.candidates else None
                row["top_score"] = o.candidates[0].score if o.candidates else None
            else:
                row["status"], row["selected"] = "(ürün yok)", None
            exp = gold["expected"]
            row["expected"] = exp
            row["decision_ok"] = row["status"] == exp and (exp != "matched" or row["selected"] in gold["accept"])
            rows.append(row)
    return pd.DataFrame(rows)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", choices=["A", "B"], required=True)
    args = ap.parse_args()
    settings = load_yaml(ROOT / "config/settings.yaml")
    tuned = load_yaml(ROOT / "config/matching_tuned.yaml")
    cases = [c for c in yaml.safe_load((ROOT / "tests/challenge/challenge_requests.yaml").read_text(encoding="utf-8"))
             if c["part"] == args.part]
    conn = sqlite3.connect(ROOT / settings["paths"]["db_path"])
    idx = load_index(conn, {c["domain"] for c in cases}, tuned, settings.get("abbreviations") or {})
    df = evaluate(cases, idx, tuned["threshold"])
    rep = ROOT / settings["paths"]["reports_dir"] / "10_eval_nlp"
    rep.mkdir(parents=True, exist_ok=True)
    df.to_csv(rep / f"challenge_{args.part}.csv", index=False, encoding="utf-8")
    summ = {k: f"{int(df[k].sum())}/{len(df)}" for k in ("qty_ok", "unit_ok", "date_ok", "missing_ok", "decision_ok")}
    print(json.dumps(summ, ensure_ascii=False))
    if args.part == "B" and (rep / "challenge_A.csv").exists():
        rows = []
        for part, d in (("A (geliştirme)", pd.read_csv(rep / "challenge_A.csv")), ("B (kapalı)", df)):
            rows.append({"Parça": part, "Kalem": len(d),
                         **{lab: f"{int(d[k].sum())}/{len(d)}" for k, lab in (("qty_ok", "Miktar"), ("unit_ok", "Birim"),
                            ("date_ok", "Tarih"), ("missing_ok", "Eksik alan"), ("decision_ok", "Eşleştirme kararı"))}})
        write_latex_table(pd.DataFrame(rows), rep / "tab_challenge.tex",
                          caption="Elle yazılmış zorlu talepler üzerinde bilgi çıkarma ve eşleştirme kararı doğruluğu.",
                          label="tab:challenge", align="lrrrrrr",
                          footnote="A parçası yöntemi geliştirmek için incelenmiş, B parçası yöntem dondurulduktan sonra bir kez ölçülmüştür. "
                                   "Eşleştirme kararı; eşleşti (doğru ürünle), katalogda yok ve varyant belirsiz durumlarının beklenenle uyumudur.")
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 60)
    print(df[["id", "item", "got_qty", "got_unit", "got_date", "product_text", "expected", "status", "decision_ok", "top"]].to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
