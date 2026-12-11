"""FG3 – Talep kalemini ürün kataloğuyla eşleştirme.

Yöntemler (aynı arayüz, karşılaştırmalı değerlendirme için):
  bm25    : kelime düzeyinde BM25 (lexical_baseline)
  char    : karakter 3–5-gram TF-IDF kosinüs benzerliği (yazım farkına dayanıklı)
  hybrid  : BM25 + karakter n-gram ile aday üretimi, ardından
            skor = 0.5·char_cos + 0.3·token_set_ratio + 0.2·kapsama (sorgu kelimelerinin üründe bulunma oranı)
Karar: en iyi skor < eşik → not_in_catalog; eşiği geçen ve sorgunun tüm kelimelerini içeren birden çok
aday birbirine δ kadar yakınsa ve aralarındaki fark yalnız varyant kelimelerindeyse → ambiguous_variant.
Türkçe sorgular için küçük bir tedarik terimleri sözlüğüyle sorgu genişletme yapılır (çeviri tahmini değil, ek terim).
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Optional

import numpy as np
from rank_bm25 import BM25Okapi
from rapidfuzz import fuzz
from sklearn.feature_extraction.text import TfidfVectorizer

from tedariq.text_norm import normalize_product_text

METHOD_VERSION = "match_hybrid_v1"

TR_EN = {
    "kağıt": "paper", "kâğıt": "paper", "kağıdı": "paper", "kâğıdı": "paper", "fotokopi": "copy",
    "tükenmez": "ballpoint pen", "kalem": "pen", "kurşun": "pencil", "kurşunkalem": "pencil",
    "fosforlu": "highlighter", "işaretleyici": "marker", "keçeli": "marker",
    "zımba": "stapler", "zımbası": "stapler", "tel": "staples", "ataş": "paper clips", "klips": "binder clips",
    "dosya": "file folder", "klasör": "binder", "zarf": "envelope", "zarfı": "envelope", "etiket": "label",
    "bant": "tape", "bandı": "tape", "makas": "scissors", "yapıştırıcı": "glue", "silgi": "eraser",
    "not": "notes", "yapışkan": "sticky", "defter": "notebook", "ajanda": "planner", "toner": "toner",
    "kartuş": "cartridge", "mürekkep": "ink", "pil": "batteries", "siyah": "black", "mavi": "blue",
    "kırmızı": "red", "yeşil": "green", "sarı": "yellow", "beyaz": "white", "renkli": "color",
    "eldiven": "gloves", "maske": "mask", "şırınga": "syringe", "iğne": "needle", "tablet": "tablets",
    "kapsül": "capsules", "şurup": "oral solution", "test": "test", "kiti": "kit", "kit": "kit",
    "çözelti": "solution", "dezenfektan": "disinfectant", "sabun": "soap", "havlu": "towel",
    "çöp": "trash", "torbası": "bags", "poşet": "bags", "ampul": "lamp bulb", "lamba": "lamp",
}
VARIANT_TOKENS = re.compile(
    r"^(?:black|blue|red|green|yellow|cyan|magenta|white|purple|orange|pink|gray|grey|tri|color|colour|assorted|"
    r"fine|medium|bold|extra|small|large|xl|xxl|xs|letter|legal|tabloid|size|\d+(?:[./]\d+)*|mg|ml|g|tabs?|caps?|"
    r"pack|pk|box|ct|count|sheet|sheets|oz|in|inch|mm|cm|ft|x)$")


def _tok(s: str) -> list[str]:
    return [t for t in re.split(r"[\s/,-]+", s) if t]


def expand_query(q: str) -> str:
    extra = [TR_EN[t] for t in _tok(q.lower()) if t in TR_EN]
    return q if not extra else q + " " + " ".join(extra)


@dataclass
class Candidate:
    product_id: str
    name: str
    score: float
    parts: dict = field(default_factory=dict)


@dataclass
class MatchOutcome:
    status: str                                  # matched | not_in_catalog | ambiguous_variant
    candidates: list[Candidate]
    selected_product_id: Optional[str]
    threshold: float
    method: str
    variant_group: list[str] = field(default_factory=list)


class CatalogIndex:
    def __init__(self, product_ids: list[str], names: list[str], abbrev: Optional[dict] = None):
        self.ids = list(product_ids)
        self.names = [normalize_product_text(n, abbrev) for n in names]
        self.abbrev = abbrev
        self.tokens = [_tok(n) for n in self.names]
        self.bm25 = BM25Okapi(self.tokens)
        self.vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=1, sublinear_tf=True)
        self.mat = self.vec.fit_transform(self.names)

    def _norm_query(self, q: str) -> str:
        return normalize_product_text(expand_query(q), self.abbrev)

    def char_scores(self, q: str) -> np.ndarray:
        v = self.vec.transform([q])
        return (self.mat @ v.T).toarray().ravel()

    def bm25_scores(self, q: str) -> np.ndarray:
        return np.asarray(self.bm25.get_scores(_tok(q)), dtype=float)

    def search(self, query: str, method: str = "hybrid", k: int = 10) -> list[Candidate]:
        q = self._norm_query(query)
        if not q:
            return []
        if method == "bm25":
            s = self.bm25_scores(q)
            top = np.argsort(-s, kind="stable")[:k]
            mx = s[top[0]] if len(top) and s[top[0]] > 0 else 1.0
            # BM25 sınırsızdır; sorgunun kendisiyle eşleşmenin üst sınırına göre [0,1]'e ölçeklenir
            self_max = sum(self.bm25.idf.get(t, 0.0) for t in set(_tok(q))) * (self.bm25.k1 + 1) or 1.0
            return [Candidate(self.ids[i], self.names[i], float(min(1.0, max(0.0, s[i] / self_max))), {"bm25": float(s[i])})
                    for i in top if s[i] > 0]
        cs = self.char_scores(q)
        if method == "char":
            top = np.argsort(-cs, kind="stable")[:k]
            return [Candidate(self.ids[i], self.names[i], float(cs[i]), {"char": float(cs[i])}) for i in top if cs[i] > 0]
        # hybrid: iki kaynaktan aday havuzu
        bs = self.bm25_scores(q)
        pool = set(np.argsort(-cs, kind="stable")[:50]) | set(np.argsort(-bs, kind="stable")[:50])
        qt = set(_tok(q))
        out = []
        for i in pool:
            nt = set(self.tokens[i])
            cover = len(qt & nt) / len(qt) if qt else 0.0
            tsr = fuzz.token_set_ratio(q, self.names[i]) / 100.0
            sc = 0.5 * float(cs[i]) + 0.3 * tsr + 0.2 * cover
            out.append(Candidate(self.ids[i], self.names[i], round(min(1.0, sc), 6),
                                 {"char": float(cs[i]), "token_set": tsr, "coverage": cover}))
        out.sort(key=lambda c: (-c.score, c.product_id))
        return out[:k]

    def decide(self, query: str, threshold: float, method: str = "hybrid", delta: float = 0.08, k: int = 10) -> MatchOutcome:
        cands = self.search(query, method, k)
        if not cands or cands[0].score < threshold:
            return MatchOutcome("not_in_catalog", cands, None, threshold, method)
        q = self._norm_query(query)
        qt = set(_tok(normalize_product_text(query, self.abbrev)))
        top = cands[0]
        close = [c for c in cands if top.score - c.score <= delta and c.score >= threshold]
        # Sorgunun tüm kelimelerini içeren ve yalnız varyant kelimeleriyle ayrışan adaylar
        containing = [c for c in close if qt <= set(_tok(c.name))]
        if len(containing) >= 2 and not any(set(_tok(c.name)) == qt for c in containing):
            diffs = set()
            for c in containing:
                diffs |= set(_tok(c.name)) - qt
            if diffs and all(VARIANT_TOKENS.match(t) for t in diffs):
                return MatchOutcome("ambiguous_variant", cands, None, threshold, method,
                                    variant_group=[c.product_id for c in containing])
        _ = q
        return MatchOutcome("matched", cands, top.product_id, threshold, method)


def to_contract(request_id: str, item_no: int, query: str, out: MatchOutcome):
    from tedariq.schemas import MatchCandidate, MatchResult, RequiredField
    produced = {"bm25": "lexical_baseline", "char": "lexical_baseline", "hybrid": "lexical_baseline",
                "embedding": "embedding"}.get(out.method, "lexical_baseline")
    return MatchResult(
        request_id=request_id, item_no=item_no, produced_by=produced, method_version=f"{METHOD_VERSION}:{out.method}",
        query_text=query,
        candidates=[MatchCandidate(product_id=c.product_id, product_name=c.name, score=round(c.score, 6)) for c in out.candidates],
        threshold=out.threshold, status=out.status, selected_product_id=out.selected_product_id,
        clarification_needed=RequiredField.variant if out.status == "ambiguous_variant" else None)
