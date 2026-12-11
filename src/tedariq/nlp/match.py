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
    "kapsül": "capsules", "test": "test", "kiti": "kit", "kit": "kit",
    "çözelti": "solution", "dezenfektan": "disinfectant", "sabun": "soap", "havlu": "towel",
    "çöp": "trash", "torbası": "bags", "poşet": "bags", "ampul": "lamp bulb", "lamba": "lamp",
    "kuru": "dry", "silinebilir": "erase", "uç": "tip", "uçlu": "tip", "uyumlu": "compatible",
    "şurup": "oral", "tb": "tablets", "makas": "scissors", "pil": "batteries",
}
VARIANT_TOKENS = re.compile(
    r"^(?:black|blue|red|green|yellow|cyan|magenta|white|purple|orange|pink|gray|grey|tri|color|colour|assorted|"
    r"fine|medium|bold|extra|small|large|xl|xxl|xs|letter|legal|tabloid|size|\d+(?:[./]\d+)*|mg|ml|g|tabs?|caps?|"
    r"pack|pk|box|ct|count|sheet|sheets|oz|in|inch|mm|cm|ft|x)$")


_NOISE_TAIL = re.compile(r"\b(?:supplier\s*part\s*no|manufacturer\s*(?:part|name)|supplier\s*quote|nigp|unspsc)\b.*$")
_NOISE_HEAD = re.compile(r"^(?:item\s+|office supplies general not otherwise classified\s+)+")


def clean_catalog_name(s: str) -> str:
    """Katalog adındaki satıcı/parça numarası kuyruğunu ve şablon önekini atar (yalnız dizinleme için)."""
    s = _NOISE_TAIL.sub("", s)
    s = re.sub(r"(?:corporation|corp|inc|llc|group|company)?supplier\b.*$", "", s)
    return _NOISE_HEAD.sub("", s).strip()


def _tok(s: str) -> list[str]:
    return [t for t in re.split(r"[\s/,-]+", s) if t]


COLORS = {"black", "blue", "red", "green", "yellow", "cyan", "magenta", "white", "purple", "orange", "pink",
          "gray", "grey", "brown", "tri-color", "tricolor", "assorted", "clear", "gold", "silver"}
STOP = {"for", "with", "and", "of", "the", "a", "an", "-", "in", "per", "item", "x"}
ATTRS = ("color", "strength", "volume", "paper_size", "pack_count")
_STRENGTH_RE = re.compile(r"(\d+(?:\.\d+)?(?:/\d+(?:\.\d+)?)*)\s*mg\b")
_PACK_RE = re.compile(r"\b(\d+)\s*(?:tabs|caps|tests|ct|count)\b|\b(\d+)\s*/?\s*(?:pack|pk|box|bx)\b")
_VOL_RE = re.compile(r"(?<![/\w.])(\d+(?:\.\d+)?)\s*ml\b")
_SIZE_RE = re.compile(r"\b(letter|legal|tabloid|a4|a3)\b")


def attributes(name: str) -> dict:
    """Varyant nitelikleri: renk, doz (mg), kâğıt boyu, paket içeriği."""
    n = name.lower()
    n = re.sub(r"\btru\s+red\b", "trured", n)      # marka adı (Staples Tru Red), renk değil
    out: dict = {}
    cols = sorted(t for t in re.split(r"[\s/,]+", n) if t in COLORS)
    if cols:
        out["color"] = " ".join(cols)
    m = _STRENGTH_RE.search(n)
    if m:
        out["strength"] = m.group(1)
    m = _VOL_RE.search(n)
    if m:
        out["volume"] = m.group(1)
    m = _SIZE_RE.search(n)
    if m:
        out["paper_size"] = m.group(1)
    m = _PACK_RE.search(n)
    if m:
        out["pack_count"] = m.group(1) or m.group(2)
    return out


def _stem(t: str) -> str:
    return t[:-1] if len(t) > 3 and t.endswith("s") and not t.endswith("ss") else t


def soft_tokens(s: str) -> set[str]:
    """Varyant kontrolü için içerik kelimeleri: tekil biçim, durak kelime ve parça kodu (harf+rakam) atılır."""
    out = set()
    for t in _tok(s.lower()):
        if t in STOP or (re.search(r"\d", t) and re.search(r"[a-z]", t) and len(t) >= 4):
            continue
        if t in COLORS:
            continue
        out.add(_stem(t))
    return out


_LETTER_DIGIT = re.compile(r"(?<=[a-z])(?=\d)|(?<=\d)(?=[a-z])")


def covers(q_tokens: set[str], name_tokens: set[str]) -> bool:
    """Sorgunun her içerik kelimesi adda var mı? Yazım farkına dayanıklı: ön ek (≥5 harf) veya %88 benzerlik."""
    for t in q_tokens:
        if t in name_tokens:
            continue
        if len(t) >= 5 and any(n.startswith(t) or t.startswith(n) for n in name_tokens if len(n) >= 5):
            continue
        if len(t) >= 5 and any(fuzz.ratio(t, n) >= 88 for n in name_tokens if abs(len(n) - len(t)) <= 2):
            continue
        return False
    return True


_TR_SUFFIXES = ("ları", "leri", "lar", "ler", "sı", "si", "su", "sü", "yı", "yi", "yu", "yü", "ı", "i", "u", "ü")
_SOFT = {"b": "p", "d": "t", "ğ": "k", "c": "ç"}


def tr_lookup(t: str) -> Optional[str]:
    """Sözlük araması Türkçe çekim ekine dayanıklı: ek atılır, ünsüz yumuşaması geri alınır (şurubu → şurup)."""
    if t in TR_EN:
        return TR_EN[t]
    for suf in _TR_SUFFIXES:
        if t.endswith(suf) and len(t) - len(suf) >= 3:
            stem = t[: -len(suf)]
            for cand in (stem, stem[:-1] + _SOFT.get(stem[-1], stem[-1])):
                if cand in TR_EN:
                    return TR_EN[cand]
    return None


def expand_query(q: str) -> str:
    """Türkçe tedarik terimlerini sözlükteki İngilizce karşılığıyla değiştirir; bitişik harf-rakam kodlarını
    (ör. hp26a) ayrık biçimle de ekler. Çeviri tahmini yapılmaz: sözlükte olmayan kelime olduğu gibi kalır."""
    toks = []
    for t in q.split():
        lt = t.lower()
        tr = tr_lookup(lt)
        if tr is not None:
            toks.append(tr)
        else:
            toks.append(t)
            sp = _LETTER_DIGIT.sub(" ", lt)
            if sp != lt and re.fullmatch(r"[a-z]+\d+[a-z]*", lt):
                toks.append(sp)
    return " ".join(toks)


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
    variant_attr: Optional[str] = None


class CatalogIndex:
    def __init__(self, product_ids: list[str], names: list[str], abbrev: Optional[dict] = None,
                 units: Optional[list[str]] = None, already_normalized: bool = False):
        self.ids = list(product_ids)
        base = names if already_normalized else [normalize_product_text(n, abbrev) for n in names]
        self.names = [clean_catalog_name(n) or n for n in base]
        self.units = list(units) if units is not None else [None] * len(self.ids)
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

    UNIT_BONUS = 0.03
    CONFLICT_PENALTY = 0.10
    # (karakter benzerliği, token_set_ratio, kapsama) – dev bölümünde ayarlanır, config'e yazılır
    weights: tuple[float, float, float] = (0.5, 0.3, 0.2)

    def search(self, query: str, method: str = "hybrid", k: int = 10, unit: Optional[str] = None) -> list[Candidate]:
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
        comps = self.components(query, unit, cs=cs, q=q)
        return self.score_components(comps, self.weights, k)

    def components(self, query: str, unit: Optional[str] = None, cs: Optional[np.ndarray] = None,
                   q: Optional[str] = None) -> list[dict]:
        """Hibrit skorun bileşenleri (ağırlıktan bağımsız); ayar sırasında bir kez hesaplanır."""
        q = q if q is not None else self._norm_query(query)
        if not q:
            return []
        cs = cs if cs is not None else self.char_scores(q)
        bs = self.bm25_scores(q)
        pool = set(np.argsort(-cs, kind="stable")[:50]) | set(np.argsort(-bs, kind="stable")[:50])
        qt = set(_tok(q))
        qa = attributes(q)
        out = []
        for i in sorted(pool):
            nt = set(self.tokens[i])
            ca = attributes(self.names[i]) if qa else {}
            out.append({
                "i": int(i), "char": float(cs[i]),
                "token_set": fuzz.token_set_ratio(q, self.names[i]) / 100.0,
                "coverage": len(qt & nt) / len(qt) if qt else 0.0,
                "unit_bonus": self.UNIT_BONUS if unit and self.units[i] == unit else 0.0,
                "attr_penalty": self.CONFLICT_PENALTY * sum(1 for kk, v in qa.items() if ca.get(kk) not in (None, v)),
            })
        return out

    def score_components(self, comps: list[dict], weights: tuple[float, float, float], k: int = 10) -> list[Candidate]:
        wc, wt, wv = weights
        out = []
        for c in comps:
            sc = wc * c["char"] + wt * c["token_set"] + wv * c["coverage"] + c["unit_bonus"] - c["attr_penalty"]
            i = c["i"]
            out.append(Candidate(self.ids[i], self.names[i], round(max(0.0, min(1.0, sc)), 6),
                                 {kk: v for kk, v in c.items() if kk != "i"}))
        out.sort(key=lambda c: (-c.score, c.product_id))
        return out[:k]

    def decide(self, query: str, threshold: float, method: str = "hybrid", delta: float = 0.08, k: int = 10,
               unit: Optional[str] = None) -> MatchOutcome:
        cands = self.search(query, method, k, unit=unit)
        if not cands or cands[0].score < threshold:
            return MatchOutcome("not_in_catalog", cands, None, threshold, method)
        # Varyant kontrolü: sorgudaki tüm içerik kelimelerini taşıyan adaylar bir nitelikte (renk, doz,
        # kâğıt boyu, paket içeriği) farklı değerler alıyorsa ve sorgu o niteliği belirtmiyorsa sorulur.
        qn = self._norm_query(query)
        qs, qa = soft_tokens(qn), attributes(qn)
        full = [c for c in cands if c.score >= threshold and covers(qs, soft_tokens(c.name))]
        if qa:   # sorgu bir nitelik belirtiyorsa çelişen adaylar elenir
            full = [c for c in full if all(attributes(c.name).get(k) in (None, v) for k, v in qa.items())]
        if len(full) >= 2:
            for attr in ATTRS:
                if attr in qa:
                    continue
                vals = {attributes(c.name).get(attr) for c in full} - {None}
                if len(vals) >= 2:
                    return MatchOutcome("ambiguous_variant", cands, None, threshold, method,
                                        variant_group=[c.product_id for c in full], variant_attr=attr)
        return MatchOutcome("matched", cands, cands[0].product_id, threshold, method)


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
