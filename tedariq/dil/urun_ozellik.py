"""Katalog ürününden ve kullanıcının ürün metninden karşılaştırılacak özellikleri çıkarır.

Özellikler: etken maddeler, doz (mg), biçim (tablet, şurup...), kutu sayısı.
Benzerlik hesabı ve karar burada yoktur; onlar eslestir.py içindedir.
"""
import re
from dataclasses import dataclass, field

from tedariq.dil.normallestir import normallestir
from tedariq.ortak.modeller import Urun

# Katalog adlarında etken madde olmayan kelimeler ("Abacavir+Lamivudine - FDC").
KATALOG_DOLGU = {"fdc", "co", "blister", "coblister", "as", "salt", "for", "of", "or", "inj", "base"}

# Katalog biçimi (doz yazısının "|" sonrası) -> ortak biçim adı. Sıra önemli: "dispers tab"
# önce "dispers" olarak yakalanmalı.
KATALOG_BICIMLERI = [
    ("dispers", "dispers"), ("chewable", "cigneme"), ("capsule", "kapsul"),
    ("oral liquid", "sivi"), ("oral sol", "sivi"), ("infusion", "enjeksiyon"),
    ("inj", "enjeksiyon"), ("granule", "granul"), ("suppository", "fitil"),
    ("tab", "tablet"), ("co blister", "tablet"),
]
# Kullanıcının yazdığı biçim kelimesinin başı -> ortak biçim adı (normalleştirilmiş, ASCII).
SORGU_BICIMLERI = {
    "dispers": "dispers", "dagilan": "dispers", "dagilabilir": "dispers",
    "cigne": "cigneme", "kapsul": "kapsul", "tablet": "tablet", "tab": "tablet",
    "surup": "sivi", "suspansiyon": "sivi", "solusyon": "sivi", "cozelti": "sivi",
    "sivi": "sivi", "damla": "sivi", "enjeksiyon": "enjeksiyon", "igne": "enjeksiyon",
    "ampul": "enjeksiyon", "flakon": "enjeksiyon", "infuzyon": "enjeksiyon",
    "granul": "granul", "sase": "granul", "fitil": "fitil",
}
# "tablet" yazan, suda dağılan veya çiğneme tabletini de kastetmiş olabilir; tahmin edilmez.
BICIM_KAPSAMI = {"tablet": {"tablet", "dispers", "cigneme"}}
# Ürün adı sayılmayan genel kelimeler.
SORGU_DOLGU = {"ilac", "ilaci", "ilaclar", "ilaclari", "verem", "tuberkuloz", "sitma", "hiv",
               "mg", "mcg", "ml", "g", "kutu", "suda", "oral", "kombine", "kombinasyon"}

DOZ_DESENI = re.compile(r"(\d+(?:\.\d+)?)\s*(mg|mcg|g)\b")
SORGU_DOZ_DESENI = re.compile(
    r"(?<![\w.])(\d+(?:\.\d+)?(?:\s*[+/]\s*\d+(?:\.\d+)?)*)\s*(mg|mcg|ml|g)?(?![\w.])")
KUTU_SAYISI_DESENI = re.compile(r"(?:-|\bof)\s*(\d+)")
MG_CARPANI = {"mg": 1.0, "g": 1000.0, "mcg": 0.001, None: 1.0}  # birimsiz doz mg sayılır


@dataclass
class Etken:
    ana: str                                        # katalogdaki etken adı: "isoniazid"
    takma: list[str] = field(default_factory=list)  # kısaltma: "3tc", "abc"
    ek: list[str] = field(default_factory=list)     # tuz vb.: "phosphate"


@dataclass
class UrunOzelligi:
    urun: Urun
    sira: int                     # katalogdaki sıra; eşit puanda sabit sıralama için
    etkenler: list[Etken]
    dozlar: frozenset[float]      # mg
    bicim: str
    kutu_sayisi: int | None
    ayrik_kutu: bool = False      # kural 5: tablet kaydı olan ilacın ayrı tutulmuş kutusu


@dataclass
class Sorgu:
    ad_kelimeleri: list[str]
    dozlar: frozenset[float]
    hacimler: frozenset[float]    # ml; şurup ve iğnelerde kutu (şişe) boyu
    bicim: str | None


def _yuvarla(sayi: float) -> float:
    return round(sayi, 3)


def _etken(parca: str) -> Etken | None:
    """'rifampicin (rhze) fdc' -> Etken('rifampicin', takma=['rhze'])."""
    takma = [k for p in re.findall(r"\(([^)]*)\)", parca) for k in normallestir(p).split()
             if k not in KATALOG_DOLGU]
    kelimeler = [k for k in normallestir(re.sub(r"\([^)]*\)", " ", parca)).split()
                 if k not in KATALOG_DOLGU and not k.isdigit()]
    if not kelimeler:
        return None
    return Etken(ana=kelimeler[0], takma=takma, ek=kelimeler[1:])


def etkenleri_ayir(ad: str, doz: str) -> list[Etken]:
    """Katalog adını etken maddelere böler: '[Lamivudine+Tenofovir] + Nevirapine' -> 3 etken."""
    kucuk = ad.lower()
    if kucuk.startswith("tb india") and re.match(r"[A-Za-z]", doz):
        # Bu kayıtlarda ilacın adı doz sütununda yazar: "Pyridoxine 100mg | tab".
        return [Etken(ana=normallestir(doz.split()[0]))]
    if "kit" in kucuk.split() or kucuk.startswith("tb india"):
        # Hasta kitleri tek ürün gibi ele alınır; içerikleri ad üzerinden ayrıştırılmaz.
        return [Etken(ana="kit", ek=[k for k in normallestir(ad).split() if k != "kit"])]
    parcalar = re.split(r"[+/]", re.sub(r"[\[\]]", " ", ad))
    return [e for e in map(_etken, parcalar) if e]


def katalog_bicimi(doz: str) -> str:
    sag = normallestir(doz.split("|", 1)[1]) if "|" in doz else ""
    return next((ad for anahtar, ad in KATALOG_BICIMLERI if anahtar in sag), "")


def katalog_dozlari(doz: str) -> frozenset[float]:
    sol = doz.split("|", 1)[0]
    return frozenset(_yuvarla(float(s) * MG_CARPANI[b]) for s, b in DOZ_DESENI.findall(sol.lower()))


def kutu_sayisi(kutu: str) -> int | None:
    """'Blister-28' -> 28, 'Bottle of 240 ml' -> 240, 'Kit' -> None."""
    eslesme = KUTU_SAYISI_DESENI.search(kutu)
    return int(eslesme[1]) if eslesme else None


def katalogu_hazirla(urunler: list[Urun]) -> list[UrunOzelligi]:
    ozellikler = [
        UrunOzelligi(u, i, etkenleri_ayir(u.ad, u.doz), katalog_dozlari(u.doz),
                     katalog_bicimi(u.doz), kutu_sayisi(u.kutu))
        for i, u in enumerate(urunler)
    ]
    tablet_kayitlari = {(o.urun.ad, o.urun.doz) for o in ozellikler if o.urun.birim != "kutu"}
    for o in ozellikler:
        o.ayrik_kutu = o.urun.birim == "kutu" and (o.urun.ad, o.urun.doz) in tablet_kayitlari
    return ozellikler


def sorguyu_coz(metin: str) -> Sorgu:
    """metin normalleştirilmiş (ve gerekirse sözlükle çevrilmiş) ürün metnidir."""
    dozlar, hacimler = set(), set()
    for sayilar, birim in SORGU_DOZ_DESENI.findall(metin):
        degerler = [float(s) for s in re.split(r"\s*[+/]\s*", sayilar)]
        if birim == "ml":
            hacimler.update(map(_yuvarla, degerler))
        else:
            dozlar.update(_yuvarla(d * MG_CARPANI[birim or None]) for d in degerler)
    kalan = SORGU_DOZ_DESENI.sub(" ", metin)
    bicim, ad_kelimeleri = None, []
    for kelime in re.findall(r"[a-z0-9]+", kalan):
        kelime_bicimi = next((b for kok, b in SORGU_BICIMLERI.items() if kelime.startswith(kok)), None)
        if kelime_bicimi:
            bicim = bicim or kelime_bicimi
        elif kelime not in SORGU_DOLGU and len(kelime) > 1 and not kelime.isdigit():
            ad_kelimeleri.append(kelime)
    return Sorgu(ad_kelimeleri, frozenset(dozlar), frozenset(hacimler), bicim)


def bicim_uyar_mi(sorgu_bicimi: str, urun_bicimi: str) -> bool:
    return urun_bicimi in BICIM_KAPSAMI.get(sorgu_bicimi, {sorgu_bicimi})
