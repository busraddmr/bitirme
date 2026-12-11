"""
TedarIQ – Saf metin normalizasyon yardımcıları.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Mapping, Optional

_PUNCT_RE = re.compile(r"[^\w\s./-]+", flags=re.UNICODE)
_SPACE_RE = re.compile(r"\s+")
_NUM_UNIT_RE = re.compile(r"(\d+(?:[.,]\d+)?)([a-zA-Z]+)")


def normalize_whitespace(text: str) -> str:
    return _SPACE_RE.sub(" ", text).strip()


def separate_number_unit(text: str) -> str:
    """'100mg' veya '500ml' gibi bitişik sayı-birim ifadelerini ayırır."""
    return _NUM_UNIT_RE.sub(r"\1 \2", text)


def normalize_supplier_name(text: str) -> str:
    if not text:
        return ""
    s = unicodedata.normalize("NFKC", str(text)).lower()
    s = re.sub(r"[,\.;:\'\"()]+", " ", s)
    return normalize_whitespace(s)


def normalize_product_text(
    text: str,
    abbrev_map: Optional[Mapping[str, str]] = None,
) -> str:
    if not text:
        return ""
    s = unicodedata.normalize("NFKC", str(text)).upper()
    s = separate_number_unit(s)
    if abbrev_map:
        tokens = s.split()
        expanded: list[str] = []
        upper_map = {str(k).upper(): str(v).lower() for k, v in abbrev_map.items()}
        for tok in tokens:
            clean_tok = tok.strip(",.;:()[]{}")
            if clean_tok in upper_map:
                expanded.append(upper_map[clean_tok])
            else:
                expanded.append(tok.lower())
        s = " ".join(expanded)
    else:
        s = s.lower()
    s = _PUNCT_RE.sub(" ", s)
    return normalize_whitespace(s)
