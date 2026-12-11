"""FG5 – Tedarikçi sıralama.

Ana yöntem (spec, fixture R01–R08): min-max normalize edilmiş ölçütlerin ağırlıklı toplamı.
  küçük iyi (fiyat, teslim süresi): (max − x) / (max − min);  büyük iyi (zamanında teslim): (x − min) / (max − min)
  max = min ise skor 1. Tüm adaylarda eksik olan ölçüt düşer ve kalan ağırlıklar yeniden ölçeklenir.
  Bazı adaylarda eksik olan ölçüt o aday için 0 alır ve missing_criteria'ya yazılır (kanıtsız ödül yok).
  Eşitlikte düşük fiyat, sonra tedarikçi kimliği.
Karşılaştırma yöntemi: TOPSIS (vektör normalizasyonu, ideal/anti-ideal uzaklık).
Duyarlılık: ağırlık uzayında ızgara taraması → birinci sıranın kararlılık oranı.
"""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field
from typing import Optional

CRITERIA = ("price", "lead_time", "on_time_rate")
LOWER_IS_BETTER = {"price": True, "lead_time": True, "on_time_rate": False}
RULE_VERSION = "rank_wsum_v1"


class WeightsError(ValueError):
    code = "weights_must_sum_to_one"


@dataclass
class Candidate:
    id: str
    price: Optional[float] = None
    lead_time: Optional[float] = None
    on_time_rate: Optional[float] = None
    include_in_ranking: bool = True
    exclusion_reason: Optional[str] = None


@dataclass
class Scored:
    id: str
    rank: int
    total: float
    scores: dict[str, float]
    missing: list[str] = field(default_factory=list)


@dataclass
class RankOutcome:
    ranked: list[Scored]
    excluded: list[dict]
    effective_weights: dict[str, float]
    missing_criteria: list[str]


def _validate(weights: dict[str, float]) -> None:
    if any(w < 0 for w in weights.values()) or abs(sum(weights.values()) - 1.0) > 1e-6:
        raise WeightsError(f"ağırlık toplamı 1 olmalı: {sum(weights.values())}")


def _effective_weights(cands: list[Candidate], weights: dict[str, float]) -> tuple[dict[str, float], list[str]]:
    all_missing = [c for c in CRITERIA if all(getattr(x, c) is None for x in cands)]
    used = {c: w for c, w in weights.items() if c not in all_missing and w > 0}
    s = sum(used.values())
    if s <= 0:
        raise WeightsError("kullanılabilir ölçüt kalmadı")
    return {c: w / s for c, w in used.items()}, all_missing


def minmax_scores(cands: list[Candidate], crit: str) -> dict[str, Optional[float]]:
    vals = [getattr(c, crit) for c in cands if getattr(c, crit) is not None]
    out: dict[str, Optional[float]] = {}
    if not vals:
        return {c.id: None for c in cands}
    lo, hi = min(vals), max(vals)
    for c in cands:
        v = getattr(c, crit)
        if v is None:
            out[c.id] = None
        elif hi == lo:
            out[c.id] = 1.0
        elif LOWER_IS_BETTER[crit]:
            out[c.id] = (hi - v) / (hi - lo)
        else:
            out[c.id] = (v - lo) / (hi - lo)
    return out


def _order(items: list[tuple[str, float]], cmap: dict[str, Candidate]) -> list[str]:
    def key(t: tuple[str, float]):
        p = cmap[t[0]].price
        return (-round(t[1], 12), math.inf if p is None else p, t[0])
    return [i for i, _ in sorted(items, key=key)]


def rank_weighted_sum(cands: list[Candidate], weights: dict[str, float]) -> RankOutcome:
    _validate(weights)
    excluded = [{"supplier_id": c.id, "reason": c.exclusion_reason or "excluded"} for c in cands if not c.include_in_ranking]
    pool = [c for c in cands if c.include_in_ranking]
    if not pool:
        return RankOutcome([], excluded, {}, [])
    eff, all_missing = _effective_weights(pool, weights)
    per = {crit: minmax_scores(pool, crit) for crit in eff}
    totals, scores, missing = {}, {}, {}
    for c in pool:
        sc, miss, tot = {}, [], 0.0
        for crit, w in eff.items():
            v = per[crit][c.id]
            if v is None:
                miss.append(crit); v = 0.0
            sc[crit] = v
            tot += w * v
        totals[c.id], scores[c.id], missing[c.id] = tot, sc, miss
    cmap = {c.id: c for c in pool}
    order = _order(list(totals.items()), cmap)
    ranked = [Scored(i, r, totals[i], scores[i], all_missing + missing[i]) for r, i in enumerate(order, 1)]
    return RankOutcome(ranked, excluded, eff, all_missing)


def rank_topsis(cands: list[Candidate], weights: dict[str, float]) -> list[tuple[str, float]]:
    """TOPSIS yakınlık katsayısı (0–1, yüksek iyi). Eksik değer: ölçüt sütununun en kötü değeriyle doldurulur."""
    _validate(weights)
    pool = [c for c in cands if c.include_in_ranking]
    eff, _ = _effective_weights(pool, weights)
    mat: dict[str, list[float]] = {}
    for crit in eff:
        vals = [getattr(c, crit) for c in pool]
        known = [v for v in vals if v is not None]
        worst = max(known) if LOWER_IS_BETTER[crit] else min(known)
        vals = [worst if v is None else float(v) for v in vals]
        norm = math.sqrt(sum(v * v for v in vals)) or 1.0
        mat[crit] = [eff[crit] * v / norm for v in vals]
    best = {k: (min(v) if LOWER_IS_BETTER[k] else max(v)) for k, v in mat.items()}
    worst = {k: (max(v) if LOWER_IS_BETTER[k] else min(v)) for k, v in mat.items()}
    out = []
    for i, c in enumerate(pool):
        dp = math.sqrt(sum((mat[k][i] - best[k]) ** 2 for k in mat))
        dn = math.sqrt(sum((mat[k][i] - worst[k]) ** 2 for k in mat))
        out.append((c.id, 1.0 if dp + dn == 0 else dn / (dp + dn)))
    cmap = {c.id: c for c in pool}
    order = _order(out, cmap)
    d = dict(out)
    return [(i, d[i]) for i in order]


def weight_grid(step: float = 0.1) -> list[dict[str, float]]:
    n = int(round(1 / step))
    grid = []
    for a, b in itertools.product(range(n + 1), repeat=2):
        if a + b <= n:
            grid.append({"price": a / n, "lead_time": b / n, "on_time_rate": (n - a - b) / n})
    return grid


def sensitivity(cands: list[Candidate], step: float = 0.1) -> dict:
    """Ağırlık ızgarasında hangi tedarikçinin kaç kez birinci olduğunu sayar (karar kararlılığı)."""
    wins: dict[str, int] = {}
    total = 0
    for w in weight_grid(step):
        try:
            res = rank_weighted_sum(cands, w)
        except WeightsError:
            continue
        if res.ranked:
            total += 1
            wins[res.ranked[0].id] = wins.get(res.ranked[0].id, 0) + 1
    share = {k: v / total for k, v in sorted(wins.items(), key=lambda t: -t[1])} if total else {}
    return {"n_weight_sets": total, "first_place_share": share}
