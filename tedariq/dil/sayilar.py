"""Rakamla veya yazıyla yazılmış Türkçe sayıları değere çevirir.

Örnekler: '1.000' -> 1000, '1,5' + 'bin' -> 1500, 'iki yüz elli' -> 250.
"""
import re

BIRLER_ONLAR = {
    "sıfır": 0, "sifir": 0, "bir": 1, "iki": 2, "üç": 3, "uc": 3, "dört": 4, "dort": 4,
    "beş": 5, "bes": 5, "altı": 6, "alti": 6, "yedi": 7, "sekiz": 8, "dokuz": 9,
    "on": 10, "yirmi": 20, "otuz": 30, "kırk": 40, "kirk": 40, "elli": 50,
    "altmış": 60, "altmis": 60, "yetmiş": 70, "yetmis": 70, "seksen": 80, "doksan": 90,
}
CARPANLAR = {"yüz": 100, "yuz": 100, "bin": 1000, "milyon": 1_000_000}

# Türkçede nokta binlik ayırıcıdır (1.000), virgül ondalık ayırıcıdır (1,5).
BINLIK_DESENI = re.compile(r"^\d{1,3}(\.\d{3})+$")
RAKAM_DESENI = re.compile(r"^\d+(?:[.,]\d+)*$")


def sayi_kelimesi_mi(kelime: str) -> bool:
    return kelime in BIRLER_ONLAR or kelime in CARPANLAR


def carpan_mi(kelime: str) -> bool:
    return kelime in CARPANLAR


def rakam_mi(kelime: str) -> bool:
    return bool(RAKAM_DESENI.match(kelime))


def rakami_coz(yazi: str) -> float:
    """'1.000' -> 1000, '1,5' -> 1.5, '300' -> 300."""
    if BINLIK_DESENI.match(yazi):
        return float(yazi.replace(".", ""))
    return float(yazi.replace(",", "."))


def kelimeleri_topla(kelimeler: list[str]) -> float:
    """Ardışık sayı kelimelerini tek değere çevirir: ['iki', 'bin', 'beş', 'yüz'] -> 2500."""
    toplam, ara = 0.0, 0.0
    for kelime in kelimeler:
        if rakam_mi(kelime):
            ara += rakami_coz(kelime)
        elif kelime in ("yüz", "yuz"):
            ara = (ara or 1) * 100
        elif kelime in CARPANLAR:
            toplam += (ara or 1) * CARPANLAR[kelime]
            ara = 0.0
        else:
            ara += BIRLER_ONLAR[kelime]
    return toplam + ara
