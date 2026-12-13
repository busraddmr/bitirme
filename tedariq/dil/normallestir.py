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


TURKCE_HARFLER = str.maketrans("ıiöüşçğâîû", "iiouscgaiu")


def normallestir(metin: str) -> str:
    """Küçük harf, doz yazımı ve noktalama: 'İzoniazid 300MG, 0,5mg' -> 'izoniazid 300 mg 0.5 mg'.

    Türkçe harfler ASCII'ye katlanır: katalog İngilizcedir ("Isoniazid" -> "isoniazid",
    "ısoniazid" değil) ve kullanıcı Türkçe karakter kullanmadan da yazabilir.
    '+' ve '/' korunur: birleşik ilaç dozlarını (75/150 mg) ayırırlar.
    """
    metin = kucuk_harf(metin).translate(TURKCE_HARFLER)
    metin = re.sub(r"([a-z])['’][a-z]+", r"\1", metin)            # "mg'dan" -> "mg": ek atılır
    metin = re.sub(r"\bmiligram\w*", "mg", metin)                   # "400 miligramlik" -> "400 mg"
    metin = re.sub(r"\bmikrogram\w*", "mcg", metin)
    metin = re.sub(r"\bmililitre\w*", "ml", metin)
    metin = re.sub(r"(\d)\s*gram\w*", r"\1 g", metin)
    metin = re.sub(r"(\d),(\d)", r"\1.\2", metin)                 # ondalık virgül -> nokta
    metin = re.sub(r"(\d)\s*(mg|mcg|ml|g)\b", r"\1 \2", metin)   # 300mg -> 300 mg
    metin = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", metin)            # yalnız sayı içindeki nokta kalır
    metin = re.sub(r"[^\w\s+/.%]", " ", metin)                   # tire, parantez, virgül vb.
    metin = metin.replace("_", " ")
    return re.sub(r"\s+", " ", metin).strip()
