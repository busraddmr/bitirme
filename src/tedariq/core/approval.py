"""Onay seviyesi – kural tabanlı. Limitler config'ten gelir; tanımsızsa güvenli taraf (yönetici onayı)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

RULE_VERSION = "approval_v1"
# Yalnız bilgi amaçlı bayrak: tek başına yönetici onayı gerektirmez
INFO_ONLY = {"synthetic_stock_used"}


@dataclass(frozen=True)
class ApprovalOutcome:
    amount: float
    triggers: list[str]
    tier: str


def assess(policy: dict, net_need: float, first_supplier_mean_unit_price: float,
           first_supplier_delivery_records: Optional[int], n_rankable_suppliers: int,
           synthetic_stock_used: bool) -> ApprovalOutcome:
    amount = round(float(net_need) * float(first_supplier_mean_unit_price), 6)
    trig: list[str] = []
    limit, min_rec = policy.get("amount_limit"), policy.get("min_delivery_records")
    if limit is None or min_rec is None:
        trig.append("policy_not_configured")
    if limit is not None and amount > float(limit):
        trig.append("amount_over_limit")
    if min_rec is not None and (first_supplier_delivery_records or 0) < int(min_rec):
        trig.append("low_supplier_history")
    if n_rankable_suppliers == 1:
        trig.append("single_supplier")
    if synthetic_stock_used:
        trig.append("synthetic_stock_used")
    tier = "manager_required" if any(t not in INFO_ONLY for t in trig) else "standard"
    return ApprovalOutcome(amount, trig, tier)
