"""FG4 – İhtiyaç analizi: net_need = max(0, talep − (eldeki − rezerve)).

Birimler eşleşmezse dönüşüm tahmini yapılmaz, UnitMismatch fırlatılır (yanlış miktar
önermektense kullanıcıya sormak güvenli taraftır)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

RULE_VERSION = "need_v1"


class UnitMismatch(ValueError):
    code = "unit_mismatch"


@dataclass(frozen=True)
class NeedOutcome:
    status: str                     # purchase_required | no_purchase_needed | no_stock_record
    requested_qty: float
    unit: str
    available_qty: Optional[float]
    net_need: Optional[float]


def compute_need(requested_qty: float, unit: str, inventory: Optional[dict]) -> NeedOutcome:
    if requested_qty is None or requested_qty <= 0:
        raise ValueError("requested_qty > 0 olmalı")
    if inventory is None:
        return NeedOutcome("no_stock_record", requested_qty, unit, None, None)
    if str(inventory["unit"]).lower() != str(unit).lower():
        raise UnitMismatch(f"talep birimi '{unit}', stok birimi '{inventory['unit']}'")
    available = max(0.0, float(inventory["on_hand_qty"]) - float(inventory.get("reserved_qty") or 0.0))
    net = max(0.0, float(requested_qty) - available)
    return NeedOutcome("purchase_required" if net > 0 else "no_purchase_needed",
                       float(requested_qty), unit, available, net)
