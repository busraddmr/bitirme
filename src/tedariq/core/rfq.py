"""RFQ taslağı – sabit şablon (LLM yok), sistem göndermez."""
from __future__ import annotations

from string import Template
from typing import Optional

TEMPLATE_VERSION = "rfq_tr_v1"
SUBJECT = Template("Teklif Talebi (RFQ) – $product_name ($request_id)")
BODY = Template(
    "Sayın $supplier_name Yetkilisi,\n\n"
    "$request_id numaralı satın alma talebimiz kapsamında aşağıda belirtilen ürün için birim fiyat ve teslim süresi "
    "teklifinizi rica ederiz:\n\n"
    "- Ürün: $product_name\n- Miktar: $quantity $unit\n- İstenen Teslim Tarihi: $due_date\n\n"
    "Dayanak kayıtlar: $refs\n\n"
    "Saygılarımızla,\nSatın Alma Birimi\n"
    "(Bu metin TedarIQ tarafından taslak olarak hazırlanmıştır; sistem tarafından otomatik gönderilmez.)\n"
)


class SupplierNotSelected(ValueError):
    code = "supplier_not_selected"


def render(*, request_id: str, supplier_name: str, product_name: str, quantity, unit: str,
           due_date: Optional[str], refs: str, decision: str, selected_supplier_id: str,
           rfq_supplier_id: str) -> Optional[dict]:
    if decision not in ("accepted", "modified"):
        return None
    if rfq_supplier_id != selected_supplier_id:
        raise SupplierNotSelected("RFQ yalnız kullanıcının seçtiği tedarikçiye hazırlanır")
    q = quantity
    if isinstance(q, float) and q.is_integer():
        q = int(q)
    vals = dict(request_id=request_id, supplier_name=supplier_name, product_name=product_name, quantity=q,
                unit=unit, due_date=due_date or "belirtilmedi", refs=refs)
    return {"subject": SUBJECT.substitute(vals), "body": BODY.substitute(vals)}
