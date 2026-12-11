"""
TedarIQ – Aşama G: Etiketli test talebi şablonu (scripts/06_make_test_requests.py)

67 talep iskeleti (taslak Türkçe metin + kalem başına altın etiket) üretilir, LabeledRequest ile
doğrulanır, data/processed/test_requests.jsonl ve requests / request_items tablolarına yazılır.
Metinler taslaktır (text_status='draft'); ekip tarafından yeniden yazılacaktır.
"""
from __future__ import annotations

import json
import math
import random
import re
import sqlite3
import sys
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Optional

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from tedariq.nlp.match import soft_tokens  # noqa: E402  (etiket geçerliliği eşleştiriciyle aynı kelime tanımını kullanır)
from tedariq.io_utils import finish_run, format_tr_number, load_yaml, start_run, write_latex_table  # noqa: E402
from tedariq.schemas import LabeledItem, LabeledRequest  # noqa: E402

PLAN = {  # scenario: (br_office, usaid_health)
    "normal": (16, 10),
    "missing_field": (8, 4),
    "out_of_catalog": (5, 3),
    "ambiguous_variant": (4, 2),
    "stock_sufficient": (3, 3),
    "past_due_date": (2, 1),
    "multi_item": (4, 2),
}
MISSING_PLAN = {
    "br_office": ["quantity", "quantity", "quantity", "unit", "unit", "due_date", "due_date", "product"],
    "usaid_health": ["quantity", "unit", "due_date", "product"],
}
OUT_OF_CATALOG = {  # (Türkçe ifade, katalogda aranan İngilizce kalıplar)
    "br_office": [
        ("ergonomik ofis sandalyesi", [r"\bchairs?\b"]),
        ("projeksiyon cihazı", [r"\bprojectors?\b"]),
        ("klima", [r"\bair\s+condition", r"\bac\s+unit"]),
        ("su sebili", [r"\bwater\s+(?:cooler|dispenser)"]),
        ("bekleme salonu kanepesi", [r"\bsofas?\b", r"\bcouch"]),
        ("pencere perdesi", [r"\bcurtains?\b", r"\bdrapes?\b", r"\bblinds?\b"]),
        ("bulaşık makinesi", [r"\bdishwash"]),
        ("televizyon", [r"\btelevision", r"\btvs?\b"]),
        ("forklift", [r"\bforklifts?\b"]),
        ("lobi için akvaryum", [r"\baquariums?\b", r"\bfish\s+tank"]),
        ("koşu bandı", [r"\btreadmills?\b"]),
        ("piyano", [r"\bpianos?\b"]),
    ],
    "usaid_health": [
        ("cerrahi maske", [r"\bmasks?\b"]),
        ("tekerlekli sandalye", [r"\bwheelchairs?\b"]),
        ("insülin kalemi", [r"\binsulin\b"]),
        ("steril eldiven", [r"\bgloves?\b"]),
    ],
}
UNIT_TR = {"each": "adet", "box": "kutu", "pack": "paket", "ream": "top", "case": "koli", "carton": "karton",
           "dozen": "düzine", "set": "takım", "cartridge": "kartuş"}
UNIT_TR_SHORT = {"each": "ad.", "box": "kt", "pack": "pk", "ream": "top", "case": "koli", "carton": "krt",
                 "dozen": "dz", "set": "takım", "cartridge": "kartuş"}
COLOR_WORDS = r"\b(?:black|cyan|magenta|yellow|blue|red|green|white|purple|orange|pink|gray|grey|tri-color|color|colour|assorted)\b"
WEEKDAYS_TR = ["pazartesi", "salı", "çarşamba", "perşembe", "cuma", "cumartesi", "pazar"]
MONTHS_TR = ["", "ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos", "eylül", "ekim", "kasım", "aralık"]

ONES = ["", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
TENS = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]


def number_to_tr(n: int) -> str:
    """1–9999 arası tam sayıları Türkçe yazıya çevirir."""
    if n <= 0 or n >= 10000:
        return str(n)
    parts = []
    th, rem = divmod(n, 1000)
    if th:
        parts.append(("" if th == 1 else ONES[th] + " ") + "bin")
    h, rem = divmod(rem, 100)
    if h:
        parts.append(("" if h == 1 else ONES[h] + " ") + "yüz")
    t, o = divmod(rem, 10)
    if t:
        parts.append(TENS[t])
    if o:
        parts.append(ONES[o])
    return " ".join(parts)


def nice_quantity(q: float, at_least: float = 0.0) -> int:
    """Tipik miktara yakın yuvarlak sayı; at_least'ten büyük olur."""
    q = max(q, 1.0)
    if q < 10:
        v = math.ceil(q)
    elif q < 100:
        v = int(round(q / 5.0) * 5)
    elif q < 1000:
        v = int(round(q / 10.0) * 10)
    else:
        v = int(round(q / 100.0) * 100)
    v = max(v, 1)
    while v <= at_least:
        v += 1 if v < 10 else (5 if v < 100 else 10)
    return v


def nice_quantity_at_most(q: float, cap: float) -> int:
    v = nice_quantity(q)
    while v > cap and v > 1:
        v -= 1 if v <= 10 else (5 if v <= 100 else 10)
    return max(1, min(v, int(cap)))


def next_week_weekday(d: date, weekday: int) -> date:
    """'haftaya <gün>': bir sonraki takvim haftasındaki (pazartesi başlangıçlı) gün."""
    monday_next = d + timedelta(days=7 - d.weekday())
    return monday_next + timedelta(days=weekday)


_PART_RE = re.compile(r"\b(?=\w*\d)(?=\w*[a-z])\w{5,}\b")


def short_name(name_norm: str, max_words: int = 7) -> str:
    s = _PART_RE.sub(" ", name_norm)
    s = re.sub(r"\bsupplier part no\b.*$", " ", s)
    s = re.sub(r"[()\[\]#]", " ", s)
    s = re.sub(r"\s+-\s+", " ", s)
    words = [w for w in s.split() if w not in {"item", "-", "/"}]
    return " ".join(words[:max_words]).strip(" ,.-")


@dataclass
class Item:
    gold_product_text: Optional[str]
    gold_product_id: Optional[str]
    gold_quantity: Optional[float]
    gold_unit: Optional[str]
    gold_due_date: Optional[date]
    outcome: str
    missing: list[str] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)
    net_need: Optional[float] = None
    # yalnız metin üretimi için
    qty_style: str = "digit"   # digit | words | vague | none
    unit_style: str = "full"   # full | short | none
    date_style: str = "explicit"  # explicit | relative_weekday | in_days | none | past
    product_style: str = "name"   # name | none


class Generator:
    def __init__(self, conn: sqlite3.Connection, settings: dict[str, Any]):
        self.seed = int(settings["seed"])
        self.rng = random.Random(self.seed)
        self.conn = conn
        self.prod = pd.read_sql_query(
            """SELECT p.product_id, p.domain, p.name_raw, p.name_norm, p.base_unit, p.attributes_json,
                      i.on_hand_qty, i.reserved_qty, i.available_qty, i.stock_scenario,
                      json_extract(i.derived_from_json, '$.typical_order_qty') AS typical_qty
               FROM products p LEFT JOIN v_current_inventory i USING (product_id)
               ORDER BY p.product_id""", conn)
        self.used: set[str] = set()
        self.ooc_evidence: list[dict[str, Any]] = []
        self.templates_used: set[str] = set()
        self._tok_cache: dict[str, list[set[str]]] = {}
        self._text_cache: dict[str, Optional[str]] = {}
        self.label_rejects = 0

    # ---------- ürün seçimi ----------
    def pick(self, domain: str, buckets: tuple[str, ...]) -> pd.Series:
        cand = self.prod[(self.prod["domain"] == domain) & self.prod["stock_scenario"].isin(buckets)
                         & ~self.prod["product_id"].isin(self.used)]
        if domain == "br_office":  # okunabilir kısa ad ve makul miktar
            cand = cand[cand["name_norm"].map(lambda s: len(short_name(s).split()) >= 2)
                        & (cand["typical_qty"] <= 500)]
        # v2: talep metnindeki kısa ad katalogda yalnız bu ürünü işaret etmeli; aksi hâlde etiket
        # "recommendation" değil "needs_clarification" olurdu (etiket geçerliliği). Tekil kısa ad yoksa ürün atlanır.
        while True:
            row = cand.iloc[self.rng.randrange(len(cand))]
            self.used.add(row["product_id"])
            cand = cand[cand["product_id"] != row["product_id"]]
            if self.unique_text(row) is not None:
                return row
            self.label_rejects += 1

    def _token_sets(self, domain: str) -> list[set[str]]:
        if domain not in self._tok_cache:
            names = self.prod.loc[self.prod["domain"] == domain, "name_norm"]
            self._tok_cache[domain] = [soft_tokens(n) for n in names]
        return self._tok_cache[domain]

    def unique_text(self, row: pd.Series) -> Optional[str]:
        pid = row["product_id"]
        if pid in self._text_cache:
            return self._text_cache[pid]
        start = 6 if row["domain"] == "usaid_health" else 7
        full = short_name(row["name_norm"], max_words=99)
        sets = self._token_sets(row["domain"])
        out = None
        for mw in range(start, 40):
            t = short_name(row["name_norm"], max_words=mw)
            toks = soft_tokens(t)
            if toks and sum(1 for s in sets if toks <= s) == 1:
                out = t
                break
            if t == full:
                break
        self._text_cache[pid] = out
        return out

    def product_text(self, row: pd.Series) -> str:
        t = self.unique_text(row)
        if t is None:
            raise RuntimeError(f"{row['product_id']}: tekil kısa ad yok")
        return t

    def due(self, received: datetime) -> date:
        return (received + timedelta(days=self.rng.randint(3, 20))).date()

    # ---------- senaryolar ----------
    def item_normal(self, domain: str, received: datetime) -> Item:
        r = self.pick(domain, ("zero", "partial"))
        avail = float(r["available_qty"])
        q = nice_quantity(float(r["typical_qty"]), at_least=avail)
        d = self.due(received)
        return Item(self.product_text(r), r["product_id"], float(q), r["base_unit"], d, "recommendation",
                    net_need=float(max(0.0, q - avail)), qty_style=self.rng.choice(["digit", "digit", "words"]),
                    unit_style=self.rng.choice(["full", "full", "short"]),
                    date_style=self.rng.choice(["explicit", "relative_weekday", "in_days"]))

    def item_sufficient(self, domain: str, received: datetime) -> Item:
        r = self.pick(domain, ("sufficient",))
        avail = float(r["available_qty"])
        q = nice_quantity_at_most(float(r["typical_qty"]), avail)
        return Item(self.product_text(r), r["product_id"], float(q), r["base_unit"], self.due(received),
                    "no_purchase_needed", net_need=0.0, date_style=self.rng.choice(["explicit", "in_days"]))

    def item_missing(self, domain: str, received: datetime, what: str, vague: bool = False) -> Item:
        r = self.pick(domain, ("zero", "partial"))
        it = Item(self.product_text(r), r["product_id"], float(nice_quantity(float(r["typical_qty"]),
                  at_least=float(r["available_qty"]))), r["base_unit"], self.due(received), "missing_info",
                  missing=[what], date_style=self.rng.choice(["explicit", "relative_weekday"]))
        if what == "quantity":
            it.gold_quantity = None
            it.qty_style = "vague" if vague else "none"
            if vague:
                it.flags = ["vague_quantity"]
        elif what == "unit":
            it.gold_unit = None
            it.unit_style = "none"
        elif what == "due_date":
            it.gold_due_date = None
            it.date_style = "none"
        elif what == "product":
            it.gold_product_id = None
            it.gold_product_text = None
            it.product_style = "none"
        return it

    def item_out_of_catalog(self, domain: str, received: datetime) -> Item:
        names = self.prod[self.prod["domain"] == domain]["name_norm"]
        for tr, pats in OUT_OF_CATALOG[domain]:
            if any(e["text"] == tr for e in self.ooc_evidence):
                continue
            hits = {p: int(names.str.contains(p, regex=True).sum()) for p in pats}
            if sum(hits.values()) == 0:
                self.ooc_evidence.append({"domain": domain, "text": tr, "patterns": hits})
                unit = "each" if domain == "br_office" else "pack"
                return Item(tr, None, float(self.rng.choice([1, 2, 5, 10, 20])), unit, self.due(received),
                            "not_in_catalog", date_style="explicit")
            self.ooc_evidence.append({"domain": domain, "text": tr, "patterns": hits, "rejected": True})
        raise RuntimeError(f"{domain}: katalog dışı aday kalmadı")

    def ambiguous_groups(self, domain: str) -> list[tuple[str, list[str]]]:
        p = self.prod[(self.prod["domain"] == domain)]
        if domain == "br_office":
            key = p["name_norm"].map(lambda s: re.sub(r"\s+", " ", re.sub(COLOR_WORDS, " ", short_name(s, 9))).strip())
            has_color = p["name_norm"].str.contains(COLOR_WORDS, regex=True)
            sub = p[has_color].assign(key=key[has_color],
                                      color=p.loc[has_color, "name_norm"].map(lambda s: " ".join(sorted(set(re.findall(COLOR_WORDS, s))))))
            # v2: grup gerçekten renk varyantı olmalı (aynı renkli yinelenen kayıtlar belirsizlik değildir)
            n_colors = sub.groupby("key")["color"].nunique()
            g = sub.groupby("key")["product_id"].apply(list)
            g = g[(g.map(len) >= 2) & (g.index.str.split().str.len() >= 3) & (n_colors.reindex(g.index) >= 2)]
            g = g[~g.index.str.contains(r"copier|lease|service|maintenance|rental|scan", regex=True)]
        else:
            attrs = p["attributes_json"].map(lambda s: json.loads(s) if s else {})
            # v2: kullanıcı dozu belirtmeden "molekül + biçim" yazar (ör. "nevirapine tablets"); grup dozla ayrışmalı
            def form_word(a: dict) -> str:
                f = (a.get("dosage_form") or "").lower()
                return ("tablets" if "tablet" in f else "capsules" if "capsule" in f else
                        "oral solution" if "solution" in f or "suspension" in f else "")
            key = attrs.map(lambda a: f"{(a.get('molecule_test_type') or '').lower()} {form_word(a)}".strip())
            strength = p["name_norm"].str.extract(r"(\d+(?:\.\d+)?(?:/\d+(?:\.\d+)?)*)\s*mg", expand=False)
            sub = p.assign(key=key, strength=strength)
            sub = sub[attrs.map(form_word) != ""]
            n_str = sub.groupby("key")["strength"].nunique()
            g = sub.groupby("key")["product_id"].apply(list)
            g = g[(g.map(len) >= 2) & (g.index.str.len() > 3) & (n_str.reindex(g.index) >= 2)]
        return sorted(g.items())

    def item_ambiguous(self, domain: str, received: datetime, groups: list) -> Item:
        key, pids = groups.pop(self.rng.randrange(len(groups)))
        unit = self.prod.set_index("product_id").loc[pids[0], "base_unit"]
        return Item(key, None, float(self.rng.choice([2, 5, 10, 20])), unit, self.due(received),
                    "needs_clarification", missing=["variant"], date_style="explicit")

    def item_past_due(self, domain: str, received: datetime) -> Item:
        r = self.pick(domain, ("zero", "partial"))
        q = nice_quantity(float(r["typical_qty"]), at_least=float(r["available_qty"]))
        d = (received - timedelta(days=self.rng.randint(2, 10))).date()
        return Item(self.product_text(r), r["product_id"], float(q), r["base_unit"], d, "needs_clarification",
                    flags=["due_date_in_past"], date_style="past")

    # ---------- metin ----------
    def qty_text(self, it: Item) -> str:
        if it.qty_style == "none":
            return ""
        if it.qty_style == "vague":
            return "birkaç"
        q = int(it.gold_quantity)
        return number_to_tr(q) if it.qty_style == "words" and q <= 100 else str(q)

    def unit_text(self, it: Item) -> str:
        if it.unit_style == "none" or it.gold_unit is None:
            return ""
        table = UNIT_TR_SHORT if it.unit_style == "short" else UNIT_TR
        return table.get(it.gold_unit, it.gold_unit)

    def date_text(self, it: Item, received: datetime) -> tuple[str, Optional[date]]:
        """Metindeki tarih ifadesi ve bu ifadenin çözümlendiği tarih (altın etiketle aynı olmalı)."""
        if it.date_style == "none" or it.gold_due_date is None:
            return "", None
        d = it.gold_due_date
        if it.date_style == "relative_weekday":
            wd = d.weekday() if d.weekday() < 5 else 4
            target = next_week_weekday(received.date(), wd)
            it.gold_due_date = target
            return f"haftaya {WEEKDAYS_TR[wd]}", target
        if it.date_style == "in_days":
            n = (d - received.date()).days
            return f"{n} gün içinde", d
        return f"{d.day} {MONTHS_TR[d.month]}", d

    def line(self, it: Item, received: datetime) -> str:
        parts = [self.qty_text(it), self.unit_text(it)]
        prod = it.gold_product_text if it.product_style == "name" else "şu malzemeden"
        parts.append(prod or "")
        return re.sub(r"\s+", " ", " ".join(p for p in parts if p)).strip()

    TEMPLATES = [
        ("resmi_1", "Merhaba,\n{line} talep ediyoruz. {due_sentence}\nİyi çalışmalar."),
        ("resmi_2", "Sayın Satın Alma Birimi,\nBirimimiz için {line} temin edilmesini rica ederiz. {due_sentence}\nSaygılarımızla."),
        ("gundelik_1", "Selam, {line} lazım. {due_sentence}"),
        ("gundelik_2", "{line} bitti, sipariş geçebilir misiniz? {due_sentence}"),
        ("not_1", "Not: {line}. {due_sentence}"),
        ("acil_1", "Acil: {line} gerekiyor. {due_sentence}"),
        ("liste_1", "İhtiyaç listesi:\n- {line}\n{due_sentence}"),
        ("depo_1", "Depoda {line} kalmamış gibi, temin edelim. {due_sentence}"),
        ("rica_1", "Rica etsem {line} alabilir miyiz? {due_sentence}"),
        ("kisa_1", "{line}. {due_sentence}"),
        ("proje_1", "Yeni dönem için {line} gerekecek. {due_sentence}"),
        ("tekrar_1", "Geçen ay aldığımız {line} yine lazım. {due_sentence}"),
    ]

    def due_sentence(self, dtext: str, style: str) -> str:
        if not dtext:
            return ""
        if style == "past":
            return f"{dtext} tarihine kadar elimizde olması gerekiyordu."
        return self.rng.choice([f"{dtext} tarihine kadar gelmesi gerekiyor.", f"Teslim: {dtext}.",
                                f"En geç {dtext} lazım."]) if style == "explicit" else f"{dtext.capitalize()} gelirse iyi olur."

    def render(self, items: list[Item], received: datetime) -> str:
        if len(items) == 1:
            it = items[0]
            dtext, _ = self.date_text(it, received)
            name, tpl = self.rng.choice(self.TEMPLATES)
            self.templates_used.add(name)
            return tpl.format(line=self.line(it, received), due_sentence=self.due_sentence(dtext, it.date_style)).strip()
        lines = []
        for it in items:
            dtext, _ = self.date_text(it, received)
            suffix = f" ({dtext})" if dtext else ""
            lines.append(f"- {self.line(it, received)}{suffix}")
        self.templates_used.add("coklu_1")
        return "Merhaba, aşağıdaki kalemlere ihtiyacımız var:\n" + "\n".join(lines) + "\nTeşekkürler."


def build_requests(conn: sqlite3.Connection, settings: dict[str, Any]) -> tuple[list[LabeledRequest], Generator]:
    g = Generator(conn, settings)
    base = datetime(2026, 12, 2, 9, 0)
    reqs: list[tuple[str, str, list[Item], datetime]] = []
    amb = {d: g.ambiguous_groups(d) for d in ("br_office", "usaid_health")}
    for scenario, counts in PLAN.items():
        for domain, n in zip(("br_office", "usaid_health"), counts):
            for k in range(n):
                received = base + timedelta(days=g.rng.randint(0, 9), hours=g.rng.randint(0, 8), minutes=g.rng.choice([0, 15, 30, 45]))
                if scenario == "normal":
                    items = [g.item_normal(domain, received)]
                elif scenario == "stock_sufficient":
                    items = [g.item_sufficient(domain, received)]
                elif scenario == "missing_field":
                    what = MISSING_PLAN[domain][k]
                    vague = what == "quantity" and k == 0
                    items = [g.item_missing(domain, received, what, vague=vague)]
                elif scenario == "out_of_catalog":
                    items = [g.item_out_of_catalog(domain, received)]
                elif scenario == "ambiguous_variant":
                    items = [g.item_ambiguous(domain, received, amb[domain])]
                elif scenario == "past_due_date":
                    items = [g.item_past_due(domain, received)]
                else:  # multi_item: 2–3 kalem; çift sıradakilerde bir kalem sorunlu (kısmi öneri)
                    n_items = g.rng.choice([2, 3])
                    items = [g.item_normal(domain, received) for _ in range(n_items - 1)]
                    if k % 2 == 0:
                        items.append(g.item_missing(domain, received, g.rng.choice(["quantity", "unit"]))
                                     if k % 4 == 0 else g.item_out_of_catalog(domain, received))
                    else:
                        items.append(g.item_normal(domain, received))
                reqs.append((scenario, domain, items, received))

    # Tabakalı dev/test ayrımı (senaryo tipine göre %25 dev)
    split_of: dict[int, str] = {}
    for scenario in PLAN:
        idx = [i for i, r in enumerate(reqs) if r[0] == scenario]
        order = idx[:]
        random.Random(f"{settings['seed']}:{scenario}").shuffle(order)
        n_dev = round(len(idx) * 0.25)
        for j, i in enumerate(order):
            split_of[i] = "dev" if j < n_dev else "test"

    out: list[LabeledRequest] = []
    for i, (scenario, domain, items, received) in enumerate(reqs):
        text = g.render(items, received)
        labeled = [LabeledItem(
            item_no=n, gold_product_text=it.gold_product_text, gold_product_id=it.gold_product_id,
            gold_quantity=it.gold_quantity, gold_unit=it.gold_unit, gold_due_date=it.gold_due_date,
            gold_missing_fields=it.missing, gold_risk_flags=it.flags, gold_expected_outcome=it.outcome,
            gold_net_need=it.net_need) for n, it in enumerate(items, start=1)]
        out.append(LabeledRequest(
            request_id=f"REQ-{i + 1:04d}", domain=domain, raw_text=text,
            input_format="email" if "\n" in text else "note", received_at=received, scenario_type=scenario,
            items=labeled, split=split_of[i], text_status="draft", is_synthetic=True))
    return out, g


def main() -> int:
    settings = load_yaml(ROOT / "config" / "settings.yaml")
    reports = ROOT / settings["paths"]["reports_dir"] / "07_test_set"
    reports.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(ROOT / settings["paths"]["db_path"])
    conn.execute("PRAGMA foreign_keys = ON")
    run_id = start_run(conn, "test_requests", "scripts/06_make_test_requests.py",
                       params={"plan": PLAN}, random_seed=settings["seed"])
    reqs, g = build_requests(conn, settings)

    jsonl = ROOT / settings["paths"]["processed_dir"] / "test_requests.jsonl"
    jsonl.write_text("".join(r.model_dump_json() + "\n" for r in reqs), encoding="utf-8")
    with conn:
        conn.execute("DELETE FROM request_items")
        conn.execute("DELETE FROM requests")
        for r in reqs:
            conn.execute(
                """INSERT INTO requests (request_id, domain, raw_text, input_format, language, received_at,
                   scenario_type, split, text_status, annotator, second_annotator, is_synthetic, notes)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (r.request_id, r.domain.value, r.raw_text, r.input_format.value, r.language,
                 r.received_at.isoformat(timespec="minutes"), r.scenario_type, r.split, r.text_status,
                 None, None, 1, None))
            for it in r.items:
                conn.execute(
                    """INSERT INTO request_items (request_id, item_no, gold_product_text, gold_product_id, gold_quantity,
                       gold_unit, gold_due_date, gold_missing_fields, gold_risk_flags, gold_expected_outcome, gold_net_need)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                    (r.request_id, it.item_no, it.gold_product_text, it.gold_product_id, it.gold_quantity, it.gold_unit,
                     it.gold_due_date.isoformat() if it.gold_due_date else None,
                     json.dumps([f.value for f in it.gold_missing_fields]),
                     json.dumps([f.value for f in it.gold_risk_flags]), it.gold_expected_outcome, it.gold_net_need))
    n_items = sum(len(r.items) for r in reqs)
    finish_run(conn, run_id, rows_out=len(reqs), params={"plan": PLAN, "n_items": n_items})
    conn.close()

    # tab_testset_distribution.tex
    df = pd.DataFrame([{"scenario": r.scenario_type, "domain": r.domain.value, "split": r.split} for r in reqs])
    tab = df.pivot_table(index="scenario", columns=["domain", "split"], aggfunc="size", fill_value=0)
    tab.columns = [f"{'BR' if d == 'br_office' else 'USAID'} {s}" for d, s in tab.columns]
    tab = tab.reindex(list(PLAN)).reset_index().rename(columns={"scenario": "Senaryo"})
    tab["Toplam"] = tab.drop(columns="Senaryo").sum(axis=1)
    write_latex_table(tab, reports / "tab_testset_distribution.tex",
                      caption="Etiketli test talebi setinin senaryo, alan ve bölüm (dev/test) dağılımı.",
                      label="tab:testset_distribution", align="l" + "r" * (len(tab.columns) - 1),
                      footnote="Talepler sentetiktir ve metinleri taslaktır; ekip tarafından yeniden yazılacaktır.")

    # tab_testset_examples.tex: her senaryodan bir örnek
    ex_rows = []
    for scenario in PLAN:
        r = next(x for x in reqs if x.scenario_type == scenario)
        it = r.items[-1] if scenario == "multi_item" else r.items[0]
        ex_rows.append({
            "Senaryo": scenario, "Talep (kısaltılmış)": re.sub(r"\s+", " ", r.raw_text)[:70] + ("…" if len(r.raw_text) > 70 else ""),
            "Beklenen": it.gold_expected_outcome,
            "Miktar / birim": f"{format_tr_number(it.gold_quantity) if it.gold_quantity else '—'} / {it.gold_unit or '—'}",
            "Net ihtiyaç": format_tr_number(it.gold_net_need) if it.gold_net_need is not None else "—",
        })
    write_latex_table(pd.DataFrame(ex_rows), reports / "tab_testset_examples.tex",
                      caption="Her senaryodan bir örnek talep ve altın etiketleri.", label="tab:testset_examples",
                      align="lp{6cm}lll", footnote="Çok kalemli örnekte son kalemin etiketi gösterilmiştir.")

    (reports / "out_of_catalog_evidence.json").write_text(json.dumps(g.ooc_evidence, ensure_ascii=False, indent=2), encoding="utf-8")

    guide = f"""# Etiketleme kılavuzu (test talepleri)

Bu kılavuz `data/processed/test_requests.jsonl` ve `requests` / `request_items` tablolarındaki altın etiketlerin nasıl belirlendiğini anlatır. Taslak metinler yeniden yazılırken etiketler bu kurallara göre güncellenmelidir.

## Alanlar
- **gold_product_text:** Talepte ürünü anlatan ifade (metindeki hâliyle). Ürün belirtilmemişse boş.
- **gold_product_id:** Katalogdaki doğru ürün. Katalog dışıysa veya varyant belirsizse boş.
- **gold_quantity:** Sayı olarak miktar. Yazıyla yazılmışsa ("elli") sayıya çevrilir (50). "Birkaç", "biraz" gibi belirsiz ifadeler **eksik** sayılır: miktar boş, `gold_missing_fields` içine `quantity`, `gold_risk_flags` içine `vague_quantity` yazılır.
- **gold_unit:** Kanonik birim: {", ".join(f"{v} → `{k}`" for k, v in UNIT_TR.items())}. Kısaltmalar da aynı birime eşlenir (ad. → each, pk → pack, kt → box, dz → dozen).
- **gold_due_date:** `YYYY-MM-DD`. Göreli tarihler talebin geliş zamanına (`received_at`) göre çözülür: "haftaya cuma" = geliş tarihinden sonraki takvim haftasının (pazartesi başlangıçlı) cuması; "N gün içinde" = geliş tarihi + N gün.
- **gold_missing_fields:** `product`, `quantity`, `unit`, `due_date`, `variant` değerlerinden eksik olanlar.
- **gold_risk_flags:** Yalnız metinden görülebilen bayraklar: `due_date_in_past` (istenen tarih geliş tarihinden önce), `vague_quantity`. Onay seviyesi altın etiketlenmez (kurum limitleri tanımlı değildir).
- **gold_expected_outcome:** `recommendation`, `missing_info`, `not_in_catalog`, `needs_clarification`, `no_purchase_needed`.
- **gold_net_need:** `max(0, gold_quantity − available_qty)`. `available_qty`, ürünün sentetik stok kaydından alınır. Yalnız `recommendation` ve `no_purchase_needed` kalemlerinde zorunludur.

## Katalog dışı ölçütü
Bir ürün, aynı alandaki katalogda (`products.name_norm`) ürünü anlatan İngilizce anahtar kelimelerin hiçbiri geçmiyorsa katalog dışı sayılır. Kullanılan kelimeler ve arama sonuçları `out_of_catalog_evidence.json` dosyasındadır; katalogda eşleşme bulunan adaylar (`rejected: true`) kullanılmamıştır.

## Belirsiz varyant ölçütü
Ofis alanında renk dışında aynı olan, USAID alanında aynı etken madde ve dozaj formunun farklı doz veya paket boyutundaki ürünleri, talepte ayırt edici bilgi yoksa `needs_clarification` + `variant` olarak etiketlenir.

## Çift etiketleme ve uyum
Metinler yeniden yazıldıktan sonra `dev` bölümündeki taleplerin tamamı ve `test` bölümünden her senaryodan en az bir talep ikinci bir kişi tarafından bağımsız olarak etiketlenir (`second_annotator`). İki etiketçi arasındaki uyum, ürün, miktar, birim, tarih ve beklenen sonuç alanlarında ayrı ayrı Cohen's kappa ile ölçülecektir. Uyuşmazlıklar tartışılarak tek etikete indirilir.
"""
    (reports / "annotation_guide.md").write_text(guide, encoding="utf-8")

    n_dev = int((df["split"] == "dev").sum())
    para = (
        f"Sistemin talep anlama, katalog eşleştirme ve ihtiyaç analizi adımlarını sınamak için {format_tr_number(len(reqs))} talepten "
        f"ve {format_tr_number(n_items)} kalemden oluşan etiketli bir test seti iskeleti hazırlanmıştır. Talepler yedi senaryo tipine "
        "(normal, eksik alan, katalog dışı ürün, belirsiz varyant, stok yeterli, geçmiş tarih ve çok kalemli) ve iki alana dağıtılmış, "
        f"senaryo tipine göre tabakalı olarak {format_tr_number(n_dev)} talep geliştirme (dev), "
        f"{format_tr_number(len(reqs) - n_dev)} talep test bölümüne ayrılmıştır. Her kalemin altın etiketleri (ürün, miktar, birim, "
        "teslim tarihi, eksik alanlar ve beklenen sonuç) veritabanındaki katalogdan ve sentetik stok kayıtlarından doldurulmuş, "
        "net ihtiyaç değerleri elle doğrulanabilir biçimde hesaplanmıştır. Talepte geçen kısa ürün adının katalogda yalnız etiketlenen "
        "ürünü işaret ettiği denetlenmiş, birden çok ürüne uyan adlar varyant belirsizliği yarattığı için normal senaryolarda kullanılmamıştır. Katalog dışı ürünlerin katalogda bulunmadığı anahtar "
        f"kelime aramasıyla doğrulanmıştır. Talep metinleri {format_tr_number(len(g.templates_used))} farklı kalıpla üretilmiş taslaklardır; "
        "göreli tarih, yazıyla yazılmış sayı ve kısaltma gibi çeşitlilikler içermektedir ve ekip tarafından yeniden yazılacaktır. "
        "Etiketleme kuralları ve iki etiketçi arasındaki uyumun Cohen's kappa ile ölçülmesine ilişkin plan etiketleme kılavuzunda tanımlanmıştır.\n"
    )
    (reports / "paragraph.tex").write_text(para, encoding="utf-8")
    (reports / "notes.md").write_text(
        "# Aşama G – Test talepleri notları\n\n"
        "- Komut: `.\\.venv\\Scripts\\python.exe scripts/06_make_test_requests.py`\n"
        f"- Talep: {len(reqs)}, kalem: {n_items}, dev: {n_dev}\n"
        f"- Kullanılan metin kalıbı: {len(g.templates_used)} ({', '.join(sorted(g.templates_used))})\n"
        f"- Sonuç dağılımı (kalem): {json.dumps(pd.Series([i.gold_expected_outcome for r in reqs for i in r.items]).value_counts().to_dict(), ensure_ascii=False)}\n"
        "- Katalog dışı kanıtı: `out_of_catalog_evidence.json`\n"
        f"- Etiket geçerliliği (v2): kısa adı katalogda birden çok ürüne uyduğu için atlanan ürün sayısı: {g.label_rejects}\n",
        encoding="utf-8")
    print(json.dumps({"requests": len(reqs), "items": n_items, "dev": n_dev, "templates": len(g.templates_used)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
