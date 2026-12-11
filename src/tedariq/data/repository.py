"""
Çalışma zamanı veri erişimi (salt okunur).

Karar akışının (pipeline) ihtiyaç duyduğu bütün SQL burada toplanır: katalog, stok ve
tedarikçi performansı. Diğer modüller SQL bilmez; veritabanı değişirse yalnız bu dosya değişir.
ETL betikleri (scripts/) yazma işlerini kendi yapar; bu sınıf yazma yapmaz.
"""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class CatalogEntry:
    product_id: str
    name: str                 # name_norm (yoksa name_raw)
    base_unit: Optional[str]


@dataclass(frozen=True)
class StockRecord:
    inventory_id: str
    unit: str
    on_hand_qty: float
    reserved_qty: float
    available_qty: float
    is_synthetic: bool


@dataclass(frozen=True)
class SupplierPerf:
    supplier_id: str
    supplier_name: str
    include_in_ranking: bool
    exclusion_reason: Optional[str]
    n_orders: int
    mean_unit_price: Optional[float]
    mean_lead_time_days: Optional[float]
    n_delivery_records: int
    n_not_late: int
    evidence_po_line_ids: tuple[str, ...]


class Repository:
    """SQLite üzerinde salt okunur erişim. `with Repository(path) as repo:` ile kullanılabilir."""

    def __init__(self, db_path: str | Path):
        path = Path(db_path)
        if not path.exists():
            raise FileNotFoundError(f"veritabanı yok: {path} (önce scripts/run_all.py çalıştırılmalı)")
        # salt okunur bağlantı: akış veritabanını değiştiremez
        self._conn = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "Repository":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    # ------------------------------------------------------------------ katalog
    def catalog(self, domain: str) -> list[CatalogEntry]:
        rows = self._conn.execute(
            "SELECT product_id, COALESCE(name_norm, name_raw), base_unit FROM products "
            "WHERE domain = ? ORDER BY product_id", (domain,)).fetchall()
        return [CatalogEntry(*r) for r in rows]

    def product_name(self, product_id: str) -> Optional[str]:
        r = self._conn.execute("SELECT COALESCE(name_norm, name_raw) FROM products WHERE product_id = ?",
                               (product_id,)).fetchone()
        return r[0] if r else None

    # ------------------------------------------------------------------ stok
    def stock(self, product_id: str) -> Optional[StockRecord]:
        """Ürünün en güncel stok kaydı (birden çok depo varsa kimliğe göre ilki)."""
        r = self._conn.execute(
            "SELECT inventory_id, unit, on_hand_qty, COALESCE(reserved_qty, 0), available_qty, is_synthetic "
            "FROM v_current_inventory WHERE product_id = ? ORDER BY location_id, inventory_id LIMIT 1",
            (product_id,)).fetchone()
        if r is None:
            return None
        return StockRecord(str(r[0]), r[1], float(r[2]), float(r[3]), float(r[4]), bool(r[5]))

    # ------------------------------------------------------------------ tedarikçi
    def supplier_performance(self, product_id: str) -> list[SupplierPerf]:
        rows = self._conn.execute(
            "SELECT v.supplier_id, COALESCE(s.name_norm, s.name_raw), v.include_in_ranking, s.exclusion_reason, "
            "v.n_orders, v.mean_unit_price, v.mean_lead_time_days, v.n_delivery_records, v.n_not_late, "
            "v.evidence_po_line_ids "
            "FROM v_supplier_product_perf v JOIN suppliers s USING (supplier_id) "
            "WHERE v.product_id = ? ORDER BY v.supplier_id", (product_id,)).fetchall()
        out = []
        for r in rows:
            ids = tuple(sorted(str(x) for x in json.loads(r[9] or "[]")))
            out.append(SupplierPerf(r[0], r[1], bool(r[2]), r[3], int(r[4]), r[5], r[6], int(r[7] or 0),
                                    int(r[8] or 0), ids))
        return out
