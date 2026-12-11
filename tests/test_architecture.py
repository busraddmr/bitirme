"""
Modülerlik testi: katmanlar arası bağımlılık kuralları (docs/MIMARI.md).

    app  ->  pipeline  ->  core | nlp | data  ->  schemas

Kurallar kaynak koddaki import satırlarından (ast) okunur; kural bozulursa test kalır.
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src" / "tedariq"


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            out.add(node.module)
    return out


def _modules(sub: str) -> list[Path]:
    base = SRC / sub if sub else SRC
    return sorted(p for p in (base.rglob("*.py") if sub else base.glob("*.py")) if "__pycache__" not in p.parts)


def _internal(imps: set[str]) -> set[str]:
    return {i for i in imps if i == "tedariq" or i.startswith("tedariq.")}


def _violations(files: list[Path], forbidden_prefixes: tuple[str, ...]) -> list[str]:
    bad = []
    for f in files:
        for i in _imports(f):
            if any(i == p or i.startswith(p + ".") for p in forbidden_prefixes):
                bad.append(f"{f.relative_to(SRC)} -> {i}")
    return bad


def test_schemas_depend_on_nothing_internal():
    assert _internal(_imports(SRC / "schemas.py")) == set()


def test_core_is_pure_rules():
    """core yalnız sözleşmeleri ve kendi kardeşlerini bilir; veritabanı, dosya, NLP, ML yok."""
    allowed = {"tedariq.schemas"} | {f"tedariq.core.{p.stem}" for p in _modules("core")} | {"tedariq.core"}
    bad = []
    for f in _modules("core"):
        imps = _imports(f)
        bad += [f"{f.name} -> {i}" for i in _internal(imps) - allowed]
        bad += [f"{f.name} -> {i}" for i in imps if i.split(".")[0] in {"sqlite3", "pandas", "sklearn", "numpy"}]
    assert not bad, bad


def test_nlp_does_not_know_decisions_or_storage():
    assert not _violations(_modules("nlp"), ("tedariq.core", "tedariq.data", "tedariq.pipeline", "tedariq.app",
                                             "sqlite3"))


def test_data_layer_does_not_know_upper_layers():
    assert not _violations(_modules("data"), ("tedariq.core", "tedariq.nlp", "tedariq.pipeline", "tedariq.app"))


def test_pipeline_has_no_sql_and_no_ui():
    assert not _violations([SRC / "pipeline.py"], ("sqlite3", "tedariq.app"))


def test_only_app_uses_app():
    files = [f for f in _modules("") + _modules("core") + _modules("nlp") + _modules("data")
             if f.name != "__main__.py"]
    assert not _violations(files, ("tedariq.app",))


@pytest.mark.parametrize("pkg", ["core", "nlp", "data"])
def test_sqlite_only_in_data_layer(pkg):
    """Çalışma zamanında veritabanına yalnız data/ dokunur (ETL betikleri ve io_utils bu kuralın dışında)."""
    if pkg == "data":
        return
    assert not _violations(_modules(pkg), ("sqlite3",))
