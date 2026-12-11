"""
TedarIQ karar akışı (orkestrasyon katmanı).

Modülleri birbirine bağlayan TEK yer burasıdır:

    RequestInput
      -> [1] bilgi çıkarma      nlp.extract          (FG1–FG2)
      -> [2] ürün eşleştirme    Matcher (nlp.match)  (FG3)
      -> [3] ihtiyaç hesabı     core.need            (FG4)
      -> [4] tedarikçi sıralama core.ranking + Wilson (FG5)
      -> [5] onay + açıklama    core.approval, core.explain (FG6, FOG1)
      -> Recommendation (schemas.py sözleşmesi)

Kurallar:
- Veritabanına yalnız `Repository` üzerinden erişilir; burada SQL yoktur.
- Eşleştirici `Matcher` arayüzüyle takılır; sözcük tabanlı yöntem varsayılandır, anlamsal
  (embedding) yöntem aynı arayüzle eklenebilir (Faz 3).
- Sistem sipariş vermez; çıktı her zaman insan onayı bekleyen bir öneridir.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional, Protocol

from tedariq.core import approval as approval_rules
from tedariq.core import explain as explain_rules
from tedariq.core import need as need_rules
from tedariq.core import ranking as ranking_rules
from tedariq.data.repository import Repository, SupplierPerf
from tedariq.io_utils import load_yaml, repo_root
from tedariq.nlp import extract as extract_mod
from tedariq.nlp import match as match_mod
from tedariq.schemas import (ApprovalAssessment, ExcludedSupplier, ExtractedItem, ItemRecommendation, MatchResult,
                             NeedAnalysisResult, PipelineStatus, Recommendation, RecordRef, RequestInput, RiskFlag,
                             SupplierMetrics, SupplierRankingResult, SupplierScore, SupplierWeights,
                             wilson_lower_bound)

EVIDENCE_LIMIT = 50          # sözleşmeye konan kanıt kaydı üst sınırı; sayımlar her zaman tam veriden


# ---------------------------------------------------------------------------- ayarlar
@dataclass(frozen=True)
class PipelineConfig:
    match_threshold: float
    match_delta: float
    hybrid_weights: tuple[float, float, float]
    abbreviations: dict[str, str]
    ranking_weights: dict[str, float]
    on_time_measure: str                 # "wilson_lb" | "raw_rate"
    wilson_z: float
    approval_policy: dict
    db_path: Path

    @classmethod
    def from_files(cls, root: Optional[Path] = None) -> "PipelineConfig":
        root = root or repo_root()
        s = load_yaml(root / "config" / "settings.yaml")
        t = load_yaml(root / "config" / "matching_tuned.yaml")
        hw = t.get("hybrid_weights") or {}
        rk = s.get("ranking") or {}
        return cls(
            match_threshold=float(t["threshold"]),
            match_delta=float(t.get("delta_variant", 0.08)),
            hybrid_weights=(float(hw.get("char", 0.5)), float(hw.get("token_set", 0.3)), float(hw.get("coverage", 0.2))),
            abbreviations=s.get("abbreviations") or {},
            ranking_weights={k: float(v) for k, v in (rk.get("weights") or {}).items()},
            on_time_measure=rk.get("on_time_measure", "wilson_lb"),
            wilson_z=float((s.get("approval") or {}).get("wilson_z", 1.96)),
            approval_policy=s.get("approval") or {},
            db_path=root / s["paths"]["db_path"],
        )


# ---------------------------------------------------------------------------- eşleştirici arayüzü
class Matcher(Protocol):
    """Bir alan (domain) kataloğu üzerinde eşleştirme yapan her yöntem bu arayüzü sağlar."""
    method: str

    def decide(self, query: str, unit: Optional[str]) -> match_mod.MatchOutcome: ...


@dataclass
class LexicalMatcher:
    """Mevcut hibrit sözcük tabanlı eşleştirici (BM25 adayları + karakter/token benzerliği + kurallı doğrulama)."""
    index: match_mod.CatalogIndex
    threshold: float
    delta: float
    method: str = "hybrid"

    def decide(self, query: str, unit: Optional[str]) -> match_mod.MatchOutcome:
        return self.index.decide(query, self.threshold, method=self.method, delta=self.delta, unit=unit)


MatcherFactory = Callable[[str, Repository, PipelineConfig], Matcher]


def lexical_matcher_factory(domain: str, repo: Repository, cfg: PipelineConfig) -> Matcher:
    cat = repo.catalog(domain)
    idx = match_mod.CatalogIndex([c.product_id for c in cat], [c.name for c in cat], cfg.abbreviations,
                                 units=[c.base_unit for c in cat], already_normalized=True)
    idx.weights = cfg.hybrid_weights
    return LexicalMatcher(idx, cfg.match_threshold, cfg.match_delta)


# ---------------------------------------------------------------------------- akış
@dataclass
class TedarIQ:
    repo: Repository
    config: PipelineConfig
    matcher_factory: MatcherFactory = lexical_matcher_factory
    _matchers: dict[str, Matcher] = field(default_factory=dict, repr=False)

    @classmethod
    def open(cls, root: Optional[Path] = None, matcher_factory: MatcherFactory = lexical_matcher_factory) -> "TedarIQ":
        cfg = PipelineConfig.from_files(root)
        return cls(Repository(cfg.db_path), cfg, matcher_factory)

    def matcher(self, domain: str) -> Matcher:
        if domain not in self._matchers:            # katalog dizini alan başına bir kez kurulur
            self._matchers[domain] = self.matcher_factory(domain, self.repo, self.config)
        return self._matchers[domain]

    # ------------------------------------------------------------------ dış arayüz
    def run(self, req: RequestInput) -> Recommendation:
        extraction = extract_mod.to_contract(req.request_id, req.raw_text, req.received_at)
        items = [self._item(req, ex) for ex in extraction.items]
        return Recommendation(request_id=req.request_id, items=items, created_at=req.received_at)

    # ------------------------------------------------------------------ kalem başına
    def _item(self, req: RequestInput, ex: ExtractedItem) -> ItemRecommendation:
        flags = list(ex.risk_flags)

        def done(status: PipelineStatus, message: str, **kw) -> ItemRecommendation:
            return ItemRecommendation(item_no=ex.item_no, status=status, message=message, extraction=ex,
                                      risk_flags=flags, **kw)

        if not ex.product_text:
            return done(PipelineStatus.missing_info, "Talepte ürün bulunamadı.")

        # [2] eşleştirme – ürün metni varsa diğer alanlar eksik olsa da yapılır (kullanıcıya bilgi verir)
        out = self.matcher(req.domain.value).decide(ex.product_text, ex.unit)
        match = match_mod.to_contract(req.request_id, ex.item_no, ex.product_text, out)
        if match.status == "not_in_catalog":
            return done(PipelineStatus.not_in_catalog, "Katalogda güvenilir bir eşleşme bulunamadı.", match=match)
        if match.status == "ambiguous_variant":
            return done(PipelineStatus.needs_clarification,
                        f"Birden fazla ürün uyuyor; '{out.variant_attr}' belirtilmeli.", match=match)

        if ex.missing_fields:
            names = ", ".join(f.value for f in ex.missing_fields)
            return done(PipelineStatus.missing_info, f"Eksik bilgi: {names}.", match=match)
        if set(ex.risk_flags) & {RiskFlag.due_date_in_past}:
            return done(PipelineStatus.needs_clarification, "İstenen teslim tarihi geçmiş.", match=match)

        # [3] ihtiyaç
        pid = match.selected_product_id
        need, msg = self._need(req, ex, pid)
        if need is None:
            return done(PipelineStatus.needs_clarification, msg, match=match)
        if not need.purchase_required:
            return done(PipelineStatus.no_purchase_needed,
                        f"Stok yeterli (kullanılabilir {need.available_qty:g} {need.unit}); satın alma gerekmiyor.",
                        match=match, need=need)

        # [4] sıralama
        ranking = self._rank(req, ex.item_no, pid)
        if not ranking.ranked:
            return done(PipelineStatus.insufficient_data, "Sıralanabilir tedarikçi yok.", match=match, need=need)

        # [5] onay + açıklama
        appr = self._approval(need, ranking)
        flags += self._decision_flags(req, ex, need, ranking, appr)
        expl = explain_rules.explain_recommendation(match, need, ranking, appr)
        return done(PipelineStatus.recommendation,
                    f"Öneri hazır: 1. sırada {ranking.ranked[0].supplier_id}. İnsan onayı bekleniyor.",
                    match=match, need=need, ranking=ranking, approval=appr, explanation=expl)

    @staticmethod
    def _decision_flags(req: RequestInput, ex: ExtractedItem, need: NeedAnalysisResult,
                        ranking: SupplierRankingResult, appr: ApprovalAssessment) -> list[RiskFlag]:
        """Karar adımlarında kuralla eklenen bayraklar (schemas.RiskFlag)."""
        out: list[RiskFlag] = []
        first = ranking.ranked[0]
        if "low_supplier_history" in appr.triggers:
            out.append(RiskFlag.low_supplier_history)
        if "single_supplier" in appr.triggers:
            out.append(RiskFlag.single_supplier)
        if {"lead_time", "on_time_rate"} & set(first.missing_criteria):
            out.append(RiskFlag.missing_delivery_criteria)
        if need.inventory_is_synthetic:
            out.append(RiskFlag.synthetic_stock_used)
        lt = first.metrics.mean_lead_time_days
        if ex.due_date is not None and lt is not None and \
                (ex.due_date - req.received_at.date()).days < lt:
            out.append(RiskFlag.due_date_before_lead_time)
        return out

    def _need(self, req: RequestInput, ex: ExtractedItem, pid: str) -> tuple[Optional[NeedAnalysisResult], str]:
        stock = self.repo.stock(pid)
        if stock is None:
            return None, "Bu ürün için stok kaydı yok; stok durumu teyit edilmeli."
        try:
            n = need_rules.compute_need(ex.quantity, ex.unit, {"unit": stock.unit, "on_hand_qty": stock.on_hand_qty,
                                                              "reserved_qty": stock.reserved_qty})
        except need_rules.UnitMismatch:
            return None, f"Talep birimi '{ex.unit}', stok birimi '{stock.unit}'; birim çevirimi teyit edilmeli."
        return NeedAnalysisResult(
            request_id=req.request_id, item_no=ex.item_no, rule_version=need_rules.RULE_VERSION, product_id=pid,
            unit=n.unit, requested_qty=n.requested_qty, available_qty=n.available_qty,
            inventory_ref=RecordRef(table="inventory", record_id=stock.inventory_id, field="available_qty",
                                    value=stock.available_qty),
            inventory_is_synthetic=stock.is_synthetic, net_need=n.net_need), ""

    def _metrics(self, p: SupplierPerf) -> SupplierMetrics:
        nd = p.n_delivery_records
        raw = p.n_not_late / nd if nd else None
        lb = wilson_lower_bound(p.n_not_late, nd, self.config.wilson_z) if nd else None
        ev = [RecordRef(table="purchase_history", record_id=i) for i in p.evidence_po_line_ids[:EVIDENCE_LIMIT]]
        return SupplierMetrics(supplier_id=p.supplier_id, n_orders=p.n_orders, mean_unit_price=p.mean_unit_price,
                               mean_lead_time_days=p.mean_lead_time_days, n_delivery_records=nd,
                               n_not_late=p.n_not_late, on_time_rate=raw,
                               on_time_rate_wilson_lb=None if lb is None else min(lb, raw), evidence=ev)

    def _rank(self, req: RequestInput, item_no: int, pid: str) -> SupplierRankingResult:
        perfs = self.repo.supplier_performance(pid)
        metrics = {p.supplier_id: self._metrics(p) for p in perfs}
        use_lb = self.config.on_time_measure == "wilson_lb"
        cands = [ranking_rules.Candidate(
            id=p.supplier_id, price=p.mean_unit_price, lead_time=p.mean_lead_time_days,
            on_time_rate=(metrics[p.supplier_id].on_time_rate_wilson_lb if use_lb
                          else metrics[p.supplier_id].on_time_rate),
            include_in_ranking=p.include_in_ranking and p.mean_unit_price is not None,
            exclusion_reason=p.exclusion_reason or ("no_price" if p.mean_unit_price is None else None))
            for p in perfs]
        res = ranking_rules.rank_weighted_sum(cands, self.config.ranking_weights)
        ranked = [SupplierScore(rank=s.rank, supplier_id=s.id, total_score=round(s.total, 9),
                                component_scores={k: round(v, 9) for k, v in s.scores.items()},
                                missing_criteria=sorted(set(s.missing)), metrics=metrics[s.id])
                  for s in res.ranked]
        priced = [c for c in cands if c.include_in_ranking]
        cheapest = min(priced, key=lambda c: (c.price, c.id)).id if priced else None
        return SupplierRankingResult(
            request_id=req.request_id, item_no=item_no, rule_version=ranking_rules.RULE_VERSION, product_id=pid,
            weights=SupplierWeights(**self.config.ranking_weights), on_time_measure=self.config.on_time_measure,
            ranked=ranked, excluded=[ExcludedSupplier(**e) for e in res.excluded],
            baseline_cheapest_supplier_id=cheapest)

    def _approval(self, need: NeedAnalysisResult, ranking: SupplierRankingResult) -> ApprovalAssessment:
        first = ranking.ranked[0].metrics
        a = approval_rules.assess(self.config.approval_policy, need.net_need, first.mean_unit_price,
                                  first.n_delivery_records, len(ranking.ranked), need.inventory_is_synthetic)
        return ApprovalAssessment(rule_version=approval_rules.RULE_VERSION, estimated_amount=a.amount,
                                  currency=self.config.approval_policy.get("currency", "USD"),
                                  triggers=a.triggers, tier=a.tier)


def make_request(text: str, domain: str = "br_office", request_id: str = "REQ-0000",
                 received_at: Optional[datetime] = None) -> RequestInput:
    return RequestInput(request_id=request_id, domain=domain, raw_text=text,
                        received_at=received_at or datetime.now().replace(microsecond=0))
