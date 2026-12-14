"""Kelime benzerliği için üç yöntem; üçü de aynı arayüzle çalışır ki karşılaştırılabilsin.

(a) kelime: harf düzeyinde düzenleme benzerliği (rapidfuzz)
(b) tfidf:  harf parçalarıyla (2-4 harf) TF-IDF ve kosinüs benzerliği
(c) sozluk: Türkçe ad önce sözlükle katalogdaki ada çevrilir, sonra (b)
"""
import csv
import re
from pathlib import Path

import numpy as np
from rapidfuzz import fuzz, process
from sklearn.feature_extraction.text import TfidfVectorizer

from tedariq.dil.normallestir import normallestir

SOZLUK_YOLU = Path(__file__).with_name("sozluk.csv")


class KelimeBenzerligi:
    """(a) 'izoniazid' ile 'isoniazid' arasındaki harf farkına bakar."""
    ad = "kelime"

    def hazirla(self, katalog_kelimeleri: list[str]) -> None:
        self.katalog_kelimeleri = katalog_kelimeleri

    def on_isle(self, metin: str) -> str:
        return metin

    def benzerlik(self, sorgu_kelimeleri: list[str]) -> np.ndarray:
        """Satır: sorgu kelimesi, sütun: katalog kelimesi; değerler 0-1."""
        return process.cdist(sorgu_kelimeleri, self.katalog_kelimeleri, scorer=fuzz.ratio) / 100


class TfidfBenzerligi:
    """(b) Kelimeleri 2-4 harflik parçalara böler; ortak parça çoksa benzer sayar."""
    ad = "tfidf"

    def hazirla(self, katalog_kelimeleri: list[str], ek_kelimeler: list[str] = ()) -> None:
        self.katalog_kelimeleri = katalog_kelimeleri
        self.vektorlestirici = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4))
        self.vektorlestirici.fit([*katalog_kelimeleri, *ek_kelimeler])
        self.katalog_vektorleri = self.vektorlestirici.transform(katalog_kelimeleri)

    def on_isle(self, metin: str) -> str:
        return metin

    def benzerlik(self, sorgu_kelimeleri: list[str]) -> np.ndarray:
        sorgu_vektorleri = self.vektorlestirici.transform(sorgu_kelimeleri)
        # Vektörler birim uzunlukta; iç çarpım kosinüs benzerliğidir.
        return np.clip((sorgu_vektorleri @ self.katalog_vektorleri.T).toarray(), 0, 1)


def sozlugu_oku(yol: Path = SOZLUK_YOLU) -> list[tuple[str, str]]:
    """(türkçe, ingilizce) çiftleri; uzun ifade önce gelir ki 'klavulanik asit' bütün çevrilsin."""
    with open(yol, encoding="utf-8-sig", newline="") as dosya:
        ciftler = [(normallestir(s["turkce"]), normallestir(s["ingilizce"]))
                   for s in csv.DictReader(dosya)]
    return sorted(ciftler, key=lambda c: len(c[0]), reverse=True)


class SozlukTfidf(TfidfBenzerligi):
    """(c) Önce sözlük çevirisi, sonra (b).

    Sözlüğe tam uymayan kelime ("izoniasit") TF-IDF ile hem katalogdaki adlara hem
    sözlüğün Türkçe yazımlarına karşılaştırılır; yazım hatası Türkçe yazıma daha yakındır.
    """
    ad = "sozluk"

    def __init__(self, sozluk: list[tuple[str, str]] | None = None):
        self.sozluk = sozluk if sozluk is not None else sozlugu_oku()

    def hazirla(self, katalog_kelimeleri: list[str]) -> None:
        sira = {k: i for i, k in enumerate(katalog_kelimeleri)}
        # Tek kelimelik, karşılığı katalogda olan Türkçe yazımlar: "izoniazid" -> "isoniazid".
        self.turkce = [(t, sira[e]) for t, e in self.sozluk if " " not in t and e in sira]
        # Türkçe harf parçaları da öğrenilsin ki yazım hatalı Türkçe kelime kaybolmasın.
        super().hazirla(katalog_kelimeleri, [t for t, _ in self.turkce])
        # İlaç dışı bir katalogda sözlüğün hiçbir karşılığı bulunmayabilir.
        if self.turkce:
            self.turkce_vektorleri = self.vektorlestirici.transform([t for t, _ in self.turkce])

    def on_isle(self, metin: str) -> str:
        for turkce, ingilizce in self.sozluk:
            # Türkçe ek alabilir: "izoniazidi", "rifampisinli".
            metin = re.sub(rf"\b{re.escape(turkce)}[a-z]*\b", ingilizce, metin)
        return metin

    def benzerlik(self, sorgu_kelimeleri: list[str]) -> np.ndarray:
        matris = super().benzerlik(sorgu_kelimeleri)
        if not self.turkce:
            return matris
        sorgu_vektorleri = self.vektorlestirici.transform(sorgu_kelimeleri)
        turkce_benzerlik = np.clip((sorgu_vektorleri @ self.turkce_vektorleri.T).toarray(), 0, 1)
        for j, (_, katalog_sirasi) in enumerate(self.turkce):
            matris[:, katalog_sirasi] = np.maximum(matris[:, katalog_sirasi], turkce_benzerlik[:, j])
        return matris


YONTEMLER = {"kelime": KelimeBenzerligi, "tfidf": TfidfBenzerligi, "sozluk": SozlukTfidf}
