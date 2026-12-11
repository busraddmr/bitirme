"""FG1–FG2 – Türkçe serbest metin talepten kalem bilgisi çıkarma (kural tabanlı taban çizgisi).

Tasarım ilkeleri
- Tahmin yok: metinde olmayan alan boş bırakılır ve missing_fields'e yazılır.
- Her dolu alan için talepteki metin parçası evidence_spans'e konur (izlenebilirlik).
- Çok kalemli talepler madde işaretli satırlardan ayrılır; kalem içinde tarih yoksa belge düzeyindeki tarih kullanılır.
- Göreli tarihler talebin alındığı zamana göre çözülür: "haftaya cuma", "12 gün içinde", "yarın", "ay sonu".
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Optional

EXTRACTOR_VERSION = "rule_tr_v1"

UNIT_WORDS = {
    "adet": "each", "ad": "each", "tane": "each",
    "kutu": "box", "kt": "box",
    "paket": "pack", "pk": "pack", "pkt": "pack",
    "top": "ream", "koli": "case", "karton": "carton", "krt": "carton",
    "düzine": "dozen", "dz": "dozen", "takım": "set", "set": "set", "kartuş": "cartridge",
    "şişe": "bottle", "rulo": "roll", "kit": "kit", "çift": "pair", "galon": "gallon",
    "litre": "liter", "lt": "liter", "kg": "kg", "kilo": "kg", "metre": "meter", "mt": "meter",
}
# Uzun biçimler önce denensin diye uzunluğa göre sıralı
_UNIT_ALT = "|".join(sorted((re.escape(u) for u in UNIT_WORDS), key=len, reverse=True))

ONES = {"bir": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5, "altı": 6, "yedi": 7, "sekiz": 8, "dokuz": 9}
TENS = {"on": 10, "yirmi": 20, "otuz": 30, "kırk": 40, "elli": 50, "altmış": 60, "yetmiş": 70, "seksen": 80, "doksan": 90}
NUM_WORDS = set(ONES) | set(TENS) | {"yüz", "bin"}
_NUMW_ALT = "|".join(sorted(NUM_WORDS, key=len, reverse=True))
_NUM_RE = rf"(?:\d+(?:[.,]\d+)?|(?:(?:{_NUMW_ALT})\s+)*(?:{_NUMW_ALT}))"

MONTHS = {"ocak": 1, "şubat": 2, "mart": 3, "nisan": 4, "mayıs": 5, "haziran": 6, "temmuz": 7, "ağustos": 8,
          "eylül": 9, "ekim": 10, "kasım": 11, "aralık": 12}
WEEKDAYS = {"pazartesi": 0, "salı": 1, "çarşamba": 2, "perşembe": 3, "cuma": 4, "cumartesi": 5, "pazar": 6}
_MONTH_ALT = "|".join(MONTHS)
_WD_ALT = "|".join(sorted(WEEKDAYS, key=len, reverse=True))

VAGUE_RE = re.compile(r"\b(birkaç|biraz|bir\s+miktar|yeterince|epey|bolca|birazcık)\b", re.I)
PLACEHOLDER_RE = re.compile(r"^(?:şu|bu|o)\s+(?:malzeme|ürün|şey|kalem)\w*$|^(?:malzeme|ürün|şey)\w*$|^(?:bundan|şundan|ondan)$", re.I)

# Ürün adının bittiği yer: Türkçe yüklem/bağlaç kalıpları
END_MARKERS = re.compile(
    r"\s*(?:\bbitti\b|\blazım\b|\bgerek\w*|\btalep\s+ed\w*|\balabilir\s+miyiz|\btemin\s+\w+|\bkalmamış\b|"
    r"\bsipariş\w*|\brica\s+ed\w*|\bistiyoruz\b|\bistenmektedir\b|\bihtiyac\w*|\bihtiyaç\w*|\bgönder\w*|"
    r"\balınması\b|\balalım\b|\bacil\b|\btükendi\b|\bkalmadı\b|\beksik\w*|\byine\b|\btekrar\b|\bgelirse\b|"
    r"\bgelmesi\b|\bteslim\b|\btarih\w*|\ben\s+geç\b|\bmümkünse\b|\bkadar\b)", re.I)
LEAD_FILLER = re.compile(
    r"^(?:merhaba|selam|selamlar|iyi\s+günler|sayın\s+[^,\n]+|not|acil|rica\s+etsem|ihtiyaç\s+listesi|"
    r"yeni\s+dönem\s+için|birimimiz\s+için|depoda|lütfen|bize|bizim\s+için)[\s,:;!.-]*", re.I)
TRAIL_JUNK = re.compile(r"[\s,;:.\-–]+$|\s+(?:ve|ile|için|da|de|den|dan)$", re.I)


@dataclass
class RawItem:
    item_no: int
    product_text: Optional[str] = None
    quantity: Optional[float] = None
    unit: Optional[str] = None
    due_date: Optional[date] = None
    evidence_spans: dict[str, str] = field(default_factory=dict)
    missing_fields: list[str] = field(default_factory=list)
    risk_flags: list[str] = field(default_factory=list)


def tr_lower(s: str) -> str:
    return s.replace("I", "ı").replace("İ", "i").lower()


def parse_number(tok: str) -> Optional[float]:
    tok = tok.strip()
    if re.fullmatch(r"\d+(?:[.,]\d+)?", tok):
        if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", tok):        # 15.000 → binlik ayırıcı
            return float(tok.replace(".", ""))
        return float(tok.replace(",", "."))
    total, cur = 0, 0
    for w in tok.split():
        if w in ONES:
            cur += ONES[w]
        elif w in TENS:
            cur += TENS[w]
        elif w == "yüz":
            cur = (cur or 1) * 100
        elif w == "bin":
            total += (cur or 1) * 1000; cur = 0
        else:
            return None
    v = total + cur
    return float(v) if v > 0 else None


# ----------------------------------------------------------------- tarih
_DATE_PATTERNS = [
    ("in_days", re.compile(r"\b(\d+|" + _NUMW_ALT + r")\s+gün\s+(?:içinde|içerisinde|sonra)", re.I)),
    ("next_week_wd", re.compile(rf"\b(?:haftaya|gelecek\s+hafta|önümüzdeki\s+hafta)\s+({_WD_ALT})\b", re.I)),
    ("this_week_wd", re.compile(rf"\bbu\s+({_WD_ALT})\b", re.I)),
    ("abs_month", re.compile(rf"\b(\d{{1,2}})\s+({_MONTH_ALT})(?:\s+(\d{{4}}))?\b", re.I)),
    ("numeric", re.compile(r"\b(\d{1,2})[./](\d{1,2})(?:[./](\d{2,4}))?\b")),
    ("tomorrow", re.compile(r"\byarın\b", re.I)),
    ("day_after", re.compile(r"\böbür\s+gün\b", re.I)),
    ("next_week", re.compile(r"\b(?:haftaya|gelecek\s+hafta|önümüzdeki\s+hafta)\b", re.I)),
    ("month_end", re.compile(r"\bay\s+sonu\w*\b", re.I)),
]


def _resolve(kind: str, m: re.Match, ref: date) -> Optional[date]:
    if kind == "in_days":
        n = parse_number(m.group(1)); return ref + timedelta(days=int(n)) if n else None
    if kind == "next_week_wd":
        monday_next = ref + timedelta(days=7 - ref.weekday())
        return monday_next + timedelta(days=WEEKDAYS[tr_lower(m.group(1))])
    if kind == "this_week_wd":
        d = ref + timedelta(days=(WEEKDAYS[tr_lower(m.group(1))] - ref.weekday()) % 7)
        return d
    if kind == "abs_month":
        y = int(m.group(3)) if m.group(3) else ref.year
        try:
            return date(y, MONTHS[tr_lower(m.group(2))], int(m.group(1)))
        except ValueError:
            return None
    if kind == "numeric":
        d, mo = int(m.group(1)), int(m.group(2))
        y = m.group(3)
        y = ref.year if y is None else (2000 + int(y) if len(y) == 2 else int(y))
        try:
            return date(y, mo, d)
        except ValueError:
            return None
    if kind == "tomorrow":
        return ref + timedelta(days=1)
    if kind == "day_after":
        return ref + timedelta(days=2)
    if kind == "next_week":
        return ref + timedelta(days=7 - ref.weekday() + 4)   # gelecek haftanın cuması
    if kind == "month_end":
        nxt = date(ref.year + (ref.month == 12), ref.month % 12 + 1, 1)
        return nxt - timedelta(days=1)
    return None


def find_date(text: str, ref: date) -> tuple[Optional[date], Optional[str], Optional[tuple[int, int]]]:
    low = tr_lower(text)
    best = None
    for kind, rx in _DATE_PATTERNS:
        for m in rx.finditer(low):
            # sayısal kalıp ürün kodlarına (ör. 1/2, 500/25) takılmasın: yalnız tarih bağlamında
            if kind == "numeric":
                ctx = low[max(0, m.start() - 25):m.end() + 25]
                if not re.search(r"teslim|tarih|kadar|gelmesi|lazım|en\s+geç", ctx):
                    continue
            d = _resolve(kind, m, ref)
            if d is not None and (best is None or m.start() < best[2][0]):
                best = (d, text[m.start():m.end()], (m.start(), m.end()))
        if best:
            break
    return best if best else (None, None, None)


# ----------------------------------------------------------------- miktar / birim
QTY_UNIT_RE = re.compile(rf"(?<![\w/.-])({_NUM_RE})\s*({_UNIT_ALT})(?:\.|\b)", re.I)
UNIT_ONLY_RE = re.compile(rf"(?<![\w/.-])({_UNIT_ALT})\b", re.I)
LEAD_NUM_RE = re.compile(rf"^({_NUM_RE})\s+(?=[^\d\s])", re.I)


def find_qty_unit(seg: str) -> dict:
    low = tr_lower(seg)
    m = QTY_UNIT_RE.search(low)
    if m:
        return {"quantity": parse_number(m.group(1)), "unit": UNIT_WORDS[m.group(2).lower().rstrip(".")],
                "q_span": seg[m.start(1):m.end(1)], "u_span": seg[m.start(2):m.end(2)], "end": m.end(), "start": m.start()}
    v = VAGUE_RE.search(low)
    if v:
        um = UNIT_ONLY_RE.search(low, v.end())
        unit = UNIT_WORDS[um.group(1).lower()] if um and um.start() - v.end() < 3 else None
        end = um.end() if unit else v.end()
        return {"quantity": None, "unit": unit, "vague": seg[v.start():v.end()], "u_span": seg[um.start():um.end()] if unit else None,
                "end": end, "start": v.start()}
    core = LEAD_FILLER.sub("", low.strip()).strip()
    offset = low.find(core) if core else 0
    lm = LEAD_NUM_RE.match(core)
    if lm:
        return {"quantity": parse_number(lm.group(1)), "unit": None, "q_span": seg[offset + lm.start(1):offset + lm.end(1)],
                "end": offset + lm.end(), "start": offset}
    um = UNIT_ONLY_RE.search(core)
    if um and um.start() < 3:
        return {"quantity": None, "unit": UNIT_WORDS[um.group(1).lower()], "u_span": seg[offset + um.start():offset + um.end()],
                "end": offset + um.end(), "start": offset}
    return {"quantity": None, "unit": None, "end": offset, "start": offset}


def find_product(seg: str, qu: dict, date_span: Optional[tuple[int, int]]) -> Optional[str]:
    text = seg
    if date_span:
        text = text[:date_span[0]] + " " * (date_span[1] - date_span[0]) + text[date_span[1]:]
    tail = text[qu["end"]:]
    if qu.get("start", 0) > 0 and not tail.strip():
        tail = text[:qu["start"]]
    tail = tail.split("\n")[0]
    tail = re.split(r"\(", tail)[0]
    m = END_MARKERS.search(tail)
    if m:
        tail = tail[:m.start()]
    tail = re.split(r"[?!](?:\s|$)|\.\s+(?=[A-ZÇĞİÖŞÜ])|\.$", tail, maxsplit=1)[0]
    tail = re.sub(r"\s+", " ", tail).strip()
    tail = LEAD_FILLER.sub("", tail)
    prev = None
    while prev != tail:
        prev = tail; tail = TRAIL_JUNK.sub("", tail).strip()
    if len(tail) < 2 or PLACEHOLDER_RE.match(tr_lower(tail)):
        return None
    return tail


# ----------------------------------------------------------------- kalemler
BULLET_RE = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+(.+)$", re.M)


def split_items(text: str) -> tuple[list[str], str]:
    bullets = BULLET_RE.findall(text)
    if len(bullets) >= 1 and re.search(r"(?m)^\s*[-*•]\s+", text):
        rest = BULLET_RE.sub("", text)
        return bullets, rest
    return [text], ""


def extract(raw_text: str, received_at: datetime) -> list[RawItem]:
    ref = received_at.date()
    segs, rest = split_items(raw_text)
    doc_date = find_date(rest, ref) if rest else (None, None, None)
    items: list[RawItem] = []
    for i, seg in enumerate(segs, 1):
        it = RawItem(item_no=i)
        d, dspan_text, dspan = find_date(seg, ref)
        if d is None and doc_date[0] is not None:
            d, dspan_text = doc_date[0], doc_date[1]
        body = seg
        if len(segs) == 1:
            # tek kalemde ürün cümlesi tarih cümlesinden önce gelir
            body = seg
        qu = find_qty_unit(body)
        prod = find_product(body, qu, dspan if dspan and len(segs) >= 1 else None)
        it.product_text, it.quantity, it.unit, it.due_date = prod, qu.get("quantity"), qu.get("unit"), d
        if prod: it.evidence_spans["product"] = prod
        if qu.get("q_span"): it.evidence_spans["quantity"] = qu["q_span"]
        if qu.get("u_span"): it.evidence_spans["unit"] = qu["u_span"]
        if dspan_text: it.evidence_spans["due_date"] = dspan_text
        if qu.get("vague"):
            it.risk_flags.append("vague_quantity"); it.evidence_spans["quantity"] = qu["vague"]
        if d is not None and d < ref:
            it.risk_flags.append("due_date_in_past")
        for f in ("product", "quantity", "unit", "due_date"):
            if getattr(it, "product_text" if f == "product" else f) is None:
                it.missing_fields.append(f)
        items.append(it)
    return items


def to_contract(request_id: str, raw_text: str, received_at: datetime):
    from tedariq.schemas import ExtractedItem, ExtractionResult
    items = [ExtractedItem(item_no=r.item_no, product_text=r.product_text, quantity=r.quantity, unit=r.unit,
                           due_date=r.due_date, evidence_spans=r.evidence_spans, missing_fields=r.missing_fields,
                           risk_flags=r.risk_flags) for r in extract(raw_text, received_at)]
    return ExtractionResult(request_id=request_id, produced_by="rule_baseline", extractor_version=EXTRACTOR_VERSION, items=items)
