"""Metni karşılaştırılabilir hale getirir: Türkçe küçük harf, noktalama, doz yazımı.

Bilgi çıkarma ve ürün eşleştirme aynı kuralları kullansın diye tek yerde durur.
"""
import re


def kucuk_harf(metin: str) -> str:
    """Türkçe küçük harf: 'I' -> 'ı', 'İ' -> 'i'.

    Python'un lower() fonksiyonu 'İ' harfini 'i' + birleşik nokta yapar ve 'I'
    harfini 'i' yapar; ikisi de Türkçe için yanlıştır.
    """
    return metin.replace("I", "ı").replace("İ", "i").lower()
