"""
TedarIQ – Ortak G/Ç, sha256, ETL çalıştırma kaydı ve LaTeX tablo yardımcıları.
"""
from __future__ import annotations

import hashlib
import json
import math
import sqlite3
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import pandas as pd
import yaml


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def load_yaml(path: str | Path) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def compute_sha256(path: str | Path, chunk_size: int = 1024 * 1024) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(chunk_size):
            h.update(chunk)
    return h.hexdigest()


def get_git_commit(root: Optional[Path] = None) -> Optional[str]:
    cwd = root or repo_root()
    try:
        res = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=True,
        )
        return res.stdout.strip() or None
    except Exception:
        return None


def start_run(
    conn: sqlite3.Connection,
    step: str,
    script: str,
    params: Optional[dict[str, Any]] = None,
    *,
    random_seed: Optional[int] = None,
    input_file: Optional[str] = None,
    input_sha256: Optional[str] = None,
    rows_in: Optional[int] = None,
) -> str:
    started_at = utc_now_iso()
    run_id = f"{started_at}_{step}"
    # Aynı saniyede birden fazla çalıştırmada benzersizlik
    existing = conn.execute(
        "SELECT COUNT(*) FROM etl_runs WHERE run_id LIKE ?", (f"{run_id}%",)
    ).fetchone()[0]
    if existing:
        run_id = f"{run_id}_{existing + 1}"

    conn.execute(
        """
        INSERT INTO etl_runs (
            run_id, step, script_name, git_commit, random_seed,
            input_file, input_sha256, rows_in, params_json, started_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            run_id,
            step,
            script,
            get_git_commit(),
            random_seed,
            input_file,
            input_sha256,
            rows_in,
            json.dumps(params, ensure_ascii=False) if params is not None else None,
            started_at,
        ),
    )
    conn.commit()
    return run_id


def finish_run(
    conn: sqlite3.Connection,
    run_id: str,
    *,
    rows_in: Optional[int] = None,
    rows_out: Optional[int] = None,
    params: Optional[dict[str, Any]] = None,
) -> None:
    finished_at = utc_now_iso()
    updates = ["finished_at = ?"]
    values: list[Any] = [finished_at]
    if rows_in is not None:
        updates.append("rows_in = ?")
        values.append(rows_in)
    if rows_out is not None:
        updates.append("rows_out = ?")
        values.append(rows_out)
    if params is not None:
        updates.append("params_json = ?")
        values.append(json.dumps(params, ensure_ascii=False))
    values.append(run_id)
    conn.execute(f"UPDATE etl_runs SET {', '.join(updates)} WHERE run_id = ?", values)
    conn.commit()


def log_rule(
    log: list[dict[str, Any]],
    rule_id: str,
    description: str,
    rows_before: int,
    rows_after: int,
    *,
    affected: Optional[int] = None,
    note: Optional[str] = None,
) -> None:
    log.append(
        {
            "rule_id": rule_id,
            "description": description,
            "rows_before": int(rows_before),
            "rows_after": int(rows_after),
            "affected": int(affected) if affected is not None else int(rows_before - rows_after),
            "note": note or "",
        }
    )


def format_tr_number(value: Any, decimals: Optional[int] = None) -> str:
    """Sayıları Türkçe biçimde (binlik ayırıcı nokta, ondalık virgül) biçimlendirir."""
    if value is None:
        return "—"
    if isinstance(value, float) and math.isnan(value):
        return "—"
    if isinstance(value, bool):
        return "Evet" if value else "Hayır"
    if isinstance(value, int):
        return f"{value:,}".replace(",", ".")
    if isinstance(value, float):
        if decimals is None:
            if value.is_integer():
                return f"{int(value):,}".replace(",", ".")
            decimals = 2
        formatted = f"{value:,.{decimals}f}"
        return formatted.replace(",", "X").replace(".", ",").replace("X", ".")
    return str(value)


def escape_latex(text: str) -> str:
    replacements = [
        ("\\", r"\textbackslash{}"),
        ("&", r"\&"),
        ("%", r"\%"),
        ("$", r"\$"),
        ("#", r"\#"),
        ("_", r"\_"),
        ("{", r"\{"),
        ("}", r"\}"),
        ("~", r"\textasciitilde{}"),
        ("^", r"\textasciicircum{}"),
    ]
    out = str(text)
    for old, new in replacements:
        out = out.replace(old, new)
    return out


def write_latex_table(
    df: pd.DataFrame,
    path: str | Path,
    caption: str,
    label: str,
    *,
    col_decimals: Optional[dict[str, int]] = None,
    align: Optional[str] = None,
    footnote: Optional[str] = None,
) -> Path:
    """Booktabs biçiminde, Türkçe sayı formatlı tam .tex tablo parçası yazar."""
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    col_decimals = col_decimals or {}

    cols = list(df.columns)
    if align is None:
        col_aligns = []
        for c in cols:
            if pd.api.types.is_numeric_dtype(df[c]):
                col_aligns.append("r")
            else:
                col_aligns.append("l")
        align = "".join(col_aligns)

    header_line = " & ".join(escape_latex(str(c)) for c in cols) + r" \\"
    body_lines: list[str] = []
    for _, row in df.iterrows():
        cells: list[str] = []
        for c in cols:
            val = row[c]
            if pd.isna(val):
                cells.append("—")
            elif isinstance(val, (int, float)) and not isinstance(val, bool):
                dec = col_decimals.get(str(c))
                cells.append(escape_latex(format_tr_number(val, decimals=dec)))
            else:
                cells.append(escape_latex(str(val)))
        body_lines.append(" & ".join(cells) + r" \\")

    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        f"\\caption{{{escape_latex(caption)}}}",
        f"\\label{{{label}}}",
        f"\\begin{{tabular}}{{{align}}}",
        r"\toprule",
        header_line,
        r"\midrule",
        *body_lines,
        r"\bottomrule",
        r"\end{tabular}",
    ]
    if footnote:
        lines.append(r"\par\vspace{0.3em}")
        lines.append(f"{{\\footnotesize {escape_latex(footnote)}}}")
    lines.append(r"\end{table}")

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_path
