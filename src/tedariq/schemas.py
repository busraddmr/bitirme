"""
TedarIQ – Modüller arası veri sözleşmesi (Pydantic v2)
Sürüm 0.2 – 11.12.2026 – Bitirme I

v0.2 değişiklikleri (v0.1'e göre):
  * Talep artık bir KALEM LİSTESİDİR (ExtractionResult.items). Adım 2–5 kalem başına
    çalışır (item_no). Her kalemin kendi missing_fields ve risk_flags alanı vardır.
  * ApprovalAssessment: tutar ve tedarikçi geçmişine dayalı, kural tabanlı onay seviyesi
    (standard / manager_required). Limitler koda gömülmez, config'den gelir; config boşsa
    güvenli tarafta kalınır (manager_required + 'policy_not_configured').
  * RFQDraft: onaylanan tedarikçi için kopyalanabilir teklif isteme (RFQ) e-posta taslağı.
    LLM ile DEĞİL, sabit şablonla ve veritabanı kayıtlarından üretilir; sistem göndermez.
  * SupplierMetrics: zamanında teslim oranının Wilson alt sınırı (az kayıtlı tedarikçiler için).

Akış (kalem başına):
    RequestInput
      -> [1] ExtractionResult(items)  (FG1, FG2)   produced_by: llm | rule_baseline
      -> [2] MatchResult              (FG3)        produced_by: llm | lexical_baseline | embedding
      -> [3] NeedAnalysisResult       (FG4)        produced_by: "rule"
      -> [4] SupplierRankingResult    (FG5)        produced_by: "rule"
      -> [5] ItemRecommendation + ApprovalAssessment (FOG1)  -> Recommendation (talep düzeyi)
      -> HumanDecision (FG6)  -> isteğe bağlı RFQDraft (produced_by: "template")

Kırmızı çizgiler tip düzeyinde kodlanmıştır:
  * İhtiyaç, sıralama ve onay seviyesi yalnızca kural tabanlıdır (Literal["rule"]).
  * Hiçbir nesne sipariş oluşturmaz/göndermez: auto_order, order_created, sent daima False.
  * Öneri ancak tüm adımlar başarılıysa ve her açıklama cümlesi en az bir veritabanı
    kaydına (RecordRef) dayanıyorsa kurulabilir.
  * Eşik/limit değerleri koda gömülmez; config'den gelir ve deneysel/kurumsal olarak belirlenir.
"""
from __future__ import annotations

import math
from datetime import date, datetime
from enum import Enum
from typing import Literal, Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    computed_field,
    field_validator,
    model_validator,
)

SCHEMA_VERSION = "0.2"


# ---------------------------------------------------------------------------
# Ortak tipler
# ---------------------------------------------------------------------------
class _Strict(BaseModel):
    """Tüm sözleşme modelleri: bilinmeyen alan kabul etmez, atamada doğrular."""
    model_config = ConfigDict(extra="forbid", validate_assignment=True)


class Domain(str, Enum):
    usaid_health = "usaid_health"
    br_office = "br_office"
    br_general = "br_general"   # v2: Baton Rouge ofis dışı mal alımları
    ca_general = "ca_general"   # v2: California eyaleti mal alımları


class InputFormat(str, Enum):
    email = "email"
    note = "note"
    pdf_text = "pdf_text"
    excel_text = "excel_text"


class RequiredField(str, Enum):
    product = "product"
    quantity = "quantity"
    unit = "unit"
    due_date = "due_date"
    variant = "variant"          # ör. beden/doz belirtilmemiş, katalogda birden çok varyant var


class RiskFlag(str, Enum):
    """Akışı durdurmayan ya da durduran istisna bayrakları (Didero'daki istisna yönetiminden esinli)."""
    # Metinden görülebilenler (bilgi çıkarma)
    due_date_in_past = "due_date_in_past"
    vague_quantity = "vague_quantity"                  # "birkaç", "biraz"
    # Karar adımlarında kuralla eklenenler
    due_date_before_lead_time = "due_date_before_lead_time"   # istenen tarih < bugün + ort. teslim süresi
    low_supplier_history = "low_supplier_history"      # teslim kaydı config'teki minimumdan az
    single_supplier = "single_supplier"                # sıralanabilir tek tedarikçi
    missing_delivery_criteria = "missing_delivery_criteria"   # ör. Baton Rouge'da teslim verisi yok
    price_outlier = "price_outlier"
    synthetic_stock_used = "synthetic_stock_used"


EXTRACTION_FLAGS = {RiskFlag.due_date_in_past, RiskFlag.vague_quantity}
BLOCKING_FLAGS = {RiskFlag.due_date_in_past}          # öneriyi durdurur -> needs_clarification


class PipelineStatus(str, Enum):
    recommendation = "recommendation"            # tüm kontroller geçti
    missing_info = "missing_info"                # FG2: zorunlu alan eksik
    not_in_catalog = "not_in_catalog"            # FG3: güvenilir eşleşme yok
    needs_clarification = "needs_clarification"  # FG3: varyant belirsiz / tarih geçmiş
    no_purchase_needed = "no_purchase_needed"    # FG4: stok yeterli
    insufficient_data = "insufficient_data"      # FG5: sıralanabilir tedarikçi yok


class RecordRef(_Strict):
    """FOG1: bir gerekçenin dayandığı veritabanı kaydı."""
    table: Literal["products", "suppliers", "purchase_history", "inventory",
                   "requests", "request_items"]
    record_id: str = Field(min_length=1)
    field: Optional[str] = None          # ör. "unit_price", "available_qty"
    value: Optional[float | str] = None  # açıklamada kullanılan değer (izlenebilirlik kontrolü için)

    def key(self) -> tuple[str, str]:
        return (self.table, self.record_id)


def wilson_lower_bound(successes: int, n: int, z: float) -> Optional[float]:
    """Zamanında teslim oranı için Wilson skor aralığının alt sınırı (kural tabanlı, deterministik).
    z config'ten gelir (ör. %95 güven için 1,96 – istatistiksel sabit, başarı eşiği değildir)."""
    if n <= 0:
        return None
    p = successes / n
    denom = 1 + z * z / n
    centre = p + z * z / (2 * n)
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, (centre - margin) / denom)


# ---------------------------------------------------------------------------
# 0) Girdi
# ---------------------------------------------------------------------------
class RequestInput(_Strict):
    request_id: str = Field(pattern=r"^REQ-\d{4}$")
    domain: Domain
    raw_text: str = Field(min_length=1)
    input_format: InputFormat = InputFormat.email
    language: Literal["tr", "en"] = "tr"
    received_at: datetime           # göreli tarih ifadeleri buna göre çözülür


# ---------------------------------------------------------------------------
# 1) Bilgi çıkarma  (FG1, FG2)  – LLM'in kullanılabildiği adım
# ---------------------------------------------------------------------------
class ExtractedItem(_Strict):
    item_no: int = Field(ge=1)
    product_text: Optional[str] = None
    quantity: Optional[float] = Field(default=None, gt=0)   # "birkaç kutu" -> None (tahmin yok)
    unit: Optional[str] = None
    due_date: Optional[date] = None
    evidence_spans: dict[str, str] = Field(default_factory=dict)  # alan -> talepteki metin parçası
    missing_fields: list[RequiredField] = Field(default_factory=list)
    risk_flags: list[RiskFlag] = Field(default_factory=list)

    @model_validator(mode="after")
    def _consistency(self) -> "ExtractedItem":
        values = {
            RequiredField.product: self.product_text,
            RequiredField.quantity: self.quantity,
            RequiredField.unit: self.unit,
            RequiredField.due_date: self.due_date,
        }
        for f, v in values.items():
            if v is None and f not in self.missing_fields:
                raise ValueError(f"kalem {self.item_no}: '{f.value}' boş ama missing_fields içinde değil (FG2)")
            if v is not None and f in self.missing_fields:
                raise ValueError(f"kalem {self.item_no}: '{f.value}' dolu ama missing_fields içinde")
        bad = set(self.risk_flags) - EXTRACTION_FLAGS
        if bad:
            raise ValueError(f"bilgi çıkarma yalnız metin kaynaklı bayrak koyabilir: {sorted(b.value for b in bad)}")
        return self

    @computed_field  # type: ignore[prop-decorator]
    @property
    def is_complete(self) -> bool:
        return not self.missing_fields and not (set(self.risk_flags) & BLOCKING_FLAGS)


class ExtractionResult(_Strict):
    request_id: str
    produced_by: Literal["llm", "rule_baseline"]
    extractor_version: str
    items: list[ExtractedItem] = Field(min_length=1)

    @field_validator("items")
    @classmethod
    def _item_numbers(cls, v: list[ExtractedItem]) -> list[ExtractedItem]:
        if [i.item_no for i in v] != list(range(1, len(v) + 1)):
            raise ValueError("item_no değerleri 1..n ardışık olmalı")
        return v

    @computed_field  # type: ignore[prop-decorator]
    @property
    def is_multi_item(self) -> bool:
        return len(self.items) > 1


# ---------------------------------------------------------------------------
# 2) Ürün eşleştirme  (FG3)  – kalem başına
# ---------------------------------------------------------------------------
class MatchCandidate(_Strict):
    product_id: str
    product_name: str
    score: float = Field(ge=0.0, le=1.0)


class MatchResult(_Strict):
    request_id: str
    item_no: int = Field(ge=1)
    produced_by: Literal["llm", "lexical_baseline", "embedding"]
    method_version: str
    query_text: str
    candidates: list[MatchCandidate] = Field(default_factory=list)  # skora göre azalan
    threshold: float = Field(ge=0.0, le=1.0)   # config'den gelir; dev setinde belirlenir
    status: Literal["matched", "not_in_catalog", "ambiguous_variant"]
    selected_product_id: Optional[str] = None
    clarification_needed: Optional[RequiredField] = None   # ör. variant

    @field_validator("candidates")
    @classmethod
    def _sorted_desc(cls, v: list[MatchCandidate]) -> list[MatchCandidate]:
        if any(a.score < b.score for a, b in zip(v, v[1:])):
            raise ValueError("candidates skora göre azalan sırada olmalı")
        return v

    @model_validator(mode="after")
    def _status_rules(self) -> "MatchResult":
        top = self.candidates[0] if self.candidates else None
        if self.status == "matched":
            if self.selected_product_id is None or top is None:
                raise ValueError("matched durumunda selected_product_id ve aday zorunlu")
            if self.selected_product_id != top.product_id:
                raise ValueError("seçilen ürün en yüksek skorlu aday olmalı")
            if top.score < self.threshold:
                raise ValueError("eşik altı skor 'matched' olamaz (FG3)")
        elif self.selected_product_id is not None:
            raise ValueError(f"{self.status} durumunda ürün seçilemez (tahmin yok)")
        if self.status == "ambiguous_variant" and self.clarification_needed is None:
            raise ValueError("ambiguous_variant için clarification_needed belirtilmeli")
        return self


# ---------------------------------------------------------------------------
# 3) İhtiyaç analizi  (FG4)  – %100 kural tabanlı, kalem başına
# ---------------------------------------------------------------------------
class NeedAnalysisResult(_Strict):
    request_id: str
    item_no: int = Field(ge=1)
    produced_by: Literal["rule"] = "rule"
    rule_version: str
    product_id: str
    unit: str
    requested_qty: float = Field(gt=0)
    available_qty: float = Field(ge=0)
    inventory_ref: RecordRef
    inventory_is_synthetic: bool
    net_need: float = Field(ge=0)

    @model_validator(mode="after")
    def _formula(self) -> "NeedAnalysisResult":
        expected = max(0.0, self.requested_qty - self.available_qty)
        if abs(self.net_need - expected) > 1e-9:
            raise ValueError(f"net_need = max(0, talep − kullanılabilir stok) = {expected} olmalı")
        if self.inventory_ref.table != "inventory":
            raise ValueError("inventory_ref 'inventory' tablosuna işaret etmeli")
        return self

    @computed_field  # type: ignore[prop-decorator]
    @property
    def purchase_required(self) -> bool:
        return self.net_need > 0


# ---------------------------------------------------------------------------
# 4) Tedarikçi karşılaştırma  (FG5)  – %100 kural tabanlı, kalem başına
# ---------------------------------------------------------------------------
Criterion = Literal["price", "lead_time", "on_time_rate"]


class SupplierWeights(_Strict):
    """Kullanıcı tarafından ayarlanabilir ağırlıklar; toplamı 1 olmalı."""
    price: float = Field(ge=0)
    lead_time: float = Field(ge=0)
    on_time_rate: float = Field(ge=0)

    @model_validator(mode="after")
    def _sum_to_one(self) -> "SupplierWeights":
        s = self.price + self.lead_time + self.on_time_rate
        if abs(s - 1.0) > 1e-6:
            raise ValueError(f"ağırlıkların toplamı 1 olmalı (şu an {s})")
        return self


class SupplierMetrics(_Strict):
    supplier_id: str
    n_orders: int = Field(ge=1)
    mean_unit_price: Optional[float] = Field(default=None, ge=0)
    mean_lead_time_days: Optional[float] = None
    n_delivery_records: int = Field(ge=0)
    n_not_late: int = Field(default=0, ge=0)
    on_time_rate: Optional[float] = Field(default=None, ge=0, le=1)
    on_time_rate_wilson_lb: Optional[float] = Field(default=None, ge=0, le=1)
    evidence: list[RecordRef] = Field(min_length=1)   # purchase_history satırları

    @model_validator(mode="after")
    def _rates(self) -> "SupplierMetrics":
        if self.n_not_late > self.n_delivery_records:
            raise ValueError("n_not_late > n_delivery_records olamaz")
        if self.n_delivery_records == 0 and (self.on_time_rate is not None or self.on_time_rate_wilson_lb is not None):
            raise ValueError("teslim kaydı yoksa oran hesaplanamaz")
        if self.n_delivery_records > 0 and self.on_time_rate is not None:
            if abs(self.on_time_rate - self.n_not_late / self.n_delivery_records) > 1e-9:
                raise ValueError("on_time_rate = n_not_late / n_delivery_records olmalı")
        if (self.on_time_rate_wilson_lb is not None and self.on_time_rate is not None
                and self.on_time_rate_wilson_lb > self.on_time_rate + 1e-9):
            raise ValueError("Wilson alt sınırı ham orandan büyük olamaz")
        return self


class SupplierScore(_Strict):
    rank: int = Field(ge=1)
    supplier_id: str
    total_score: float
    component_scores: dict[Criterion, float]       # normalize edilmiş [0,1], yüksek = iyi
    missing_criteria: list[Criterion] = Field(default_factory=list)
    metrics: SupplierMetrics


class ExcludedSupplier(_Strict):
    supplier_id: str
    reason: Literal["distribution_center", "insufficient_history", "unit_mismatch", "no_price"]


class SupplierRankingResult(_Strict):
    request_id: str
    item_no: int = Field(ge=1)
    produced_by: Literal["rule"] = "rule"
    rule_version: str
    product_id: str
    weights: SupplierWeights
    normalization: Literal["min_max", "rank"] = "min_max"
    on_time_measure: Literal["raw_rate", "wilson_lb"] = "raw_rate"
    tie_break: str = "lower_mean_unit_price, then supplier_id"
    ranked: list[SupplierScore]
    excluded: list[ExcludedSupplier] = Field(default_factory=list)
    baseline_cheapest_supplier_id: Optional[str] = None   # H5: yalnız fiyat karşılaştırması

    @model_validator(mode="after")
    def _ranks_contiguous(self) -> "SupplierRankingResult":
        if [s.rank for s in self.ranked] != list(range(1, len(self.ranked) + 1)):
            raise ValueError("rank değerleri 1..n ardışık olmalı")
        if any(a.total_score < b.total_score for a, b in zip(self.ranked, self.ranked[1:])):
            raise ValueError("ranked listesi total_score'a göre azalan olmalı")
        if {s.supplier_id for s in self.ranked} & {e.supplier_id for e in self.excluded}:
            raise ValueError("bir tedarikçi hem sıralı hem dışlanmış olamaz")
        return self


# ---------------------------------------------------------------------------
# 5a) Onay seviyesi – kural tabanlı (Lio/Didero'daki bütçe/risk onayından esinli)
# ---------------------------------------------------------------------------
class ApprovalPolicy(_Strict):
    """config/settings.yaml -> approval. Değerler kurum politikasıdır, başarı eşiği değildir.
    None bırakılırsa ilgili kural 'policy_not_configured' tetikler (güvenli taraf)."""
    amount_limit: Optional[float] = Field(default=None, gt=0)       # para birimi: currency
    currency: str = "USD"
    min_delivery_records: Optional[int] = Field(default=None, ge=1)
    wilson_z: float = Field(default=1.96, gt=0)                     # istatistiksel sabit


ApprovalTrigger = Literal["amount_over_limit", "low_supplier_history", "single_supplier",
                          "synthetic_stock_used", "policy_not_configured"]


class ApprovalAssessment(_Strict):
    produced_by: Literal["rule"] = "rule"
    rule_version: str
    estimated_amount: Optional[float] = Field(default=None, ge=0)   # net_need × 1. tedarikçi ort. fiyatı
    currency: str = "USD"
    triggers: list[ApprovalTrigger] = Field(default_factory=list)
    tier: Literal["standard", "manager_required"]

    @model_validator(mode="after")
    def _tier_matches(self) -> "ApprovalAssessment":
        need_manager = bool(set(self.triggers) - {"synthetic_stock_used"})
        if need_manager and self.tier != "manager_required":
            raise ValueError("tetikleyici varken onay seviyesi 'manager_required' olmalı")
        if not need_manager and self.tier != "standard":
            raise ValueError("yönetici onayı tetikleyicisi yokken seviye 'standard' olmalı")
        return self


# ---------------------------------------------------------------------------
# 5b) Açıklama + kalem önerisi + talep önerisi  (FOG1, FG6)
# ---------------------------------------------------------------------------
class ExplanationItem(_Strict):
    text: str = Field(min_length=1)
    refs: list[RecordRef] = Field(min_length=1)   # dayanaksız cümle olamaz (FOG1)
    uses_synthetic_data: bool = False


class ItemRecommendation(_Strict):
    item_no: int = Field(ge=1)
    status: PipelineStatus
    message: str
    extraction: ExtractedItem
    match: Optional[MatchResult] = None
    need: Optional[NeedAnalysisResult] = None
    ranking: Optional[SupplierRankingResult] = None
    approval: Optional[ApprovalAssessment] = None
    risk_flags: list[RiskFlag] = Field(default_factory=list)   # çıkarım + karar bayrakları birleşik
    explanation: list[ExplanationItem] = Field(default_factory=list)

    @model_validator(mode="after")
    def _status_consistency(self) -> "ItemRecommendation":
        s, ex = self.status, self.extraction
        if ex.item_no != self.item_no or any(
                x is not None and x.item_no != self.item_no for x in (self.match, self.need, self.ranking)):
            raise ValueError("tüm alt sonuçlar aynı item_no'ya ait olmalı")
        if not set(ex.risk_flags) <= set(self.risk_flags):
            raise ValueError("çıkarım bayrakları kalem bayraklarına taşınmalı")
        if s == PipelineStatus.missing_info and not ex.missing_fields:
            raise ValueError("missing_info ama kalemde eksik alan yok")
        if s == PipelineStatus.not_in_catalog and (self.match is None or self.match.status != "not_in_catalog"):
            raise ValueError("not_in_catalog için eşleştirme sonucu gerekli")
        if s == PipelineStatus.no_purchase_needed and (self.need is None or self.need.purchase_required):
            raise ValueError("no_purchase_needed için net_need = 0 olmalı")
        if s == PipelineStatus.recommendation:
            if not (ex.is_complete and self.match and self.match.status == "matched"
                    and self.need and self.need.purchase_required and self.ranking
                    and self.ranking.ranked and self.approval and self.explanation):
                raise ValueError("öneri için tüm adımlar, onay seviyesi ve açıklama dolu olmalı")
        elif self.ranking is not None or self.approval is not None:
            raise ValueError("öneri dışı durumlarda sıralama/onay seviyesi üretilmez")
        return self


class Recommendation(_Strict):
    schema_version: Literal["0.2"] = SCHEMA_VERSION
    request_id: str
    items: list[ItemRecommendation] = Field(min_length=1)
    requires_human_approval: Literal[True] = True
    auto_order: Literal[False] = False            # FG6: sistem asla sipariş vermez
    created_at: datetime

    @field_validator("items")
    @classmethod
    def _item_numbers(cls, v: list[ItemRecommendation]) -> list[ItemRecommendation]:
        if [i.item_no for i in v] != list(range(1, len(v) + 1)):
            raise ValueError("item_no değerleri 1..n ardışık olmalı")
        return v

    @computed_field  # type: ignore[prop-decorator]
    @property
    def overall_status(self) -> Literal["all_recommended", "partial", "none_recommended"]:
        n = sum(i.status == PipelineStatus.recommendation for i in self.items)
        return "all_recommended" if n == len(self.items) else ("none_recommended" if n == 0 else "partial")

    @computed_field  # type: ignore[prop-decorator]
    @property
    def approval_tier(self) -> Optional[Literal["standard", "manager_required"]]:
        tiers = [i.approval.tier for i in self.items if i.approval]
        if not tiers:
            return None
        return "manager_required" if "manager_required" in tiers else "standard"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def all_refs(self) -> list[RecordRef]:
        seen, out = set(), []
        for it in self.items:
            for e in it.explanation:
                for r in e.refs:
                    if r.key() not in seen:
                        seen.add(r.key())
                        out.append(r)
        return out


# ---------------------------------------------------------------------------
# 6) İnsan kararı + RFQ taslağı  (FG6)
# ---------------------------------------------------------------------------
class RFQDraft(_Strict):
    """Onaylanan tedarikçiye gönderilmek üzere KOPYALANABİLİR teklif isteme taslağı.
    Sabit şablonla, veritabanı kayıtlarından üretilir; dil modeli kullanılmaz; sistem göndermez."""
    request_id: str
    item_no: int = Field(ge=1)
    produced_by: Literal["template"] = "template"
    template_version: str
    supplier_id: str
    product_id: str
    quantity: float = Field(gt=0)                 # = need.net_need (veya kullanıcının düzelttiği miktar)
    unit: str
    due_date: Optional[date] = None
    subject: str = Field(min_length=1)
    body: str = Field(min_length=1)
    refs: list[RecordRef] = Field(min_length=1)   # en az ürün ve tedarikçi kaydı
    status: Literal["draft"] = "draft"
    sent: Literal[False] = False                  # FG6

    @model_validator(mode="after")
    def _refs_cover(self) -> "RFQDraft":
        keys = {r.key() for r in self.refs}
        if ("products", self.product_id) not in keys or ("suppliers", self.supplier_id) not in keys:
            raise ValueError("RFQ taslağı ürün ve tedarikçi kaydına atıf yapmalı (FOG1)")
        return self


class ItemDecision(_Strict):
    item_no: int = Field(ge=1)
    decision: Literal["accepted", "rejected", "modified"]
    chosen_supplier_id: Optional[str] = None
    final_quantity: Optional[float] = Field(default=None, gt=0)
    rfq_draft: Optional[RFQDraft] = None

    @model_validator(mode="after")
    def _rfq_rules(self) -> "ItemDecision":
        if self.decision == "rejected" and (self.rfq_draft or self.chosen_supplier_id):
            raise ValueError("reddedilen kalem için tedarikçi/RFQ olmaz")
        if self.rfq_draft is not None:
            if self.chosen_supplier_id is None or self.rfq_draft.supplier_id != self.chosen_supplier_id:
                raise ValueError("RFQ taslağı yalnız kullanıcının seçtiği tedarikçi için üretilir")
            if self.rfq_draft.item_no != self.item_no:
                raise ValueError("RFQ taslağı aynı kaleme ait olmalı")
        return self


class HumanDecision(_Strict):
    """Satın alma sorumlusunun kararı. Kabul yalnızca önerinin kabul edildiğini gösterir."""
    request_id: str
    reviewer: str
    reviewer_role: Literal["buyer", "manager"]
    items: list[ItemDecision] = Field(min_length=1)
    comment: Optional[str] = None
    decided_at: datetime
    order_created: Literal[False] = False         # FG6


def check_decision_against(rec: Recommendation, dec: HumanDecision) -> None:
    """Öneri ile karar arasındaki çapraz kurallar (entegrasyonda çağrılır)."""
    if rec.request_id != dec.request_id:
        raise ValueError("request_id uyuşmuyor")
    by_no = {i.item_no: i for i in rec.items}
    for d in dec.items:
        it = by_no.get(d.item_no)
        if it is None:
            raise ValueError(f"kalem {d.item_no} öneride yok")
        if d.decision != "rejected" and it.status != PipelineStatus.recommendation:
            raise ValueError(f"kalem {d.item_no}: öneri üretilmemiş kalem kabul edilemez")
        if it.approval and it.approval.tier == "manager_required" and d.decision != "rejected" \
                and dec.reviewer_role != "manager":
            raise ValueError(f"kalem {d.item_no}: yönetici onayı gerekli")
        if d.chosen_supplier_id and it.ranking and \
                d.chosen_supplier_id not in {s.supplier_id for s in it.ranking.ranked}:
            raise ValueError(f"kalem {d.item_no}: seçilen tedarikçi sıralamada yok")


# ---------------------------------------------------------------------------
# Test seti satırı (requests + request_items tabloları ile birebir; JSONL)
# ---------------------------------------------------------------------------
class LabeledItem(_Strict):
    item_no: int = Field(ge=1)
    gold_product_text: Optional[str] = None
    gold_product_id: Optional[str] = None
    gold_quantity: Optional[float] = Field(default=None, gt=0)
    gold_unit: Optional[str] = None
    gold_due_date: Optional[date] = None
    gold_missing_fields: list[RequiredField] = Field(default_factory=list)
    gold_risk_flags: list[RiskFlag] = Field(default_factory=list)
    gold_expected_outcome: Literal["recommendation", "missing_info", "not_in_catalog",
                                   "needs_clarification", "no_purchase_needed"]
    gold_net_need: Optional[float] = Field(default=None, ge=0)

    @model_validator(mode="after")
    def _gold_rules(self) -> "LabeledItem":
        o = self.gold_expected_outcome
        if not set(self.gold_risk_flags) <= EXTRACTION_FLAGS:
            raise ValueError("altın etikette yalnız metinden görülebilen bayraklar olur")
        if o == "not_in_catalog" and self.gold_product_id is not None:
            raise ValueError("katalog dışı kalemde gold_product_id boş olmalı")
        if o == "missing_info" and not self.gold_missing_fields:
            raise ValueError("missing_info için gold_missing_fields dolu olmalı")
        if o in ("recommendation", "no_purchase_needed") and self.gold_net_need is None:
            raise ValueError("bu senaryoda elle hesaplanmış gold_net_need zorunlu")
        if o == "no_purchase_needed" and self.gold_net_need != 0:
            raise ValueError("no_purchase_needed ise gold_net_need = 0")
        if o == "recommendation" and not (self.gold_net_need and self.gold_net_need > 0):
            raise ValueError("recommendation ise gold_net_need > 0")
        return self


class LabeledRequest(_Strict):
    request_id: str = Field(pattern=r"^REQ-\d{4}$")
    domain: Domain
    raw_text: str
    input_format: InputFormat = InputFormat.email
    language: Literal["tr", "en"] = "tr"
    received_at: datetime
    scenario_type: Literal["normal", "missing_field", "out_of_catalog", "ambiguous_variant",
                           "stock_sufficient", "past_due_date", "multi_item"]
    items: list[LabeledItem] = Field(min_length=1)
    split: Literal["dev", "test"] = "test"
    text_status: Literal["draft", "human_written", "reviewed"] = "draft"
    annotator: Optional[str] = None
    second_annotator: Optional[str] = None
    is_synthetic: bool = True
    notes: Optional[str] = None

    @model_validator(mode="after")
    def _items(self) -> "LabeledRequest":
        if [i.item_no for i in self.items] != list(range(1, len(self.items) + 1)):
            raise ValueError("item_no değerleri 1..n ardışık olmalı")
        if (self.scenario_type == "multi_item") != (len(self.items) > 1):
            raise ValueError("multi_item senaryosu ≥2 kalem, diğerleri tek kalem olmalı")
        return self


__all__ = [
    "SCHEMA_VERSION", "Domain", "InputFormat", "RequiredField", "RiskFlag", "PipelineStatus",
    "RecordRef", "wilson_lower_bound", "RequestInput", "ExtractedItem", "ExtractionResult",
    "MatchCandidate", "MatchResult", "NeedAnalysisResult", "SupplierWeights", "SupplierMetrics",
    "SupplierScore", "ExcludedSupplier", "SupplierRankingResult", "ApprovalPolicy",
    "ApprovalAssessment", "ExplanationItem", "ItemRecommendation", "Recommendation", "RFQDraft",
    "ItemDecision", "HumanDecision", "check_decision_against", "LabeledItem", "LabeledRequest",
]
