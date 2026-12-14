"""Önerinin nedenini cümleyle anlatır. Her sayı karşılaştırma tablosundan gelir, yeni bilgi üretilmez."""


def bicim(x, basamak=2):
    """Türkçe sayı yazımı: 47.400,00"""
    return f"{x:,.{basamak}f}".translate(str.maketrans(",.", ".,"))


def _fiyat_cumlesi(ilk, sirali, carpan, birim_yazisi, para):
    ucuz = min(sirali, key=lambda f: f["fiyat"])
    if ilk["fiyat"] <= ucuz["fiyat"]:
        return f"Ortanca fiyatı en düşük: {birim_yazisi} başına {bicim(ilk['fiyat'] * carpan)} {para}."
    fark = bicim((ilk["fiyat"] - ucuz["fiyat"]) * carpan)
    return f"Ortanca fiyatı en ucuz firmadan ({ucuz['firma']}) {birim_yazisi} başına {fark} {para} fazla."


def _sure_cumlesi(ilk, sirali):
    en_kisa_diger = min(f["gun"] for f in sirali if f is not ilk)
    if ilk["gun"] < en_kisa_diger:
        return f"Geçmişte en kısa sürede teslim eden firma: ortanca {bicim(ilk['gun'], 0)} gün."
    if ilk["gun"] == en_kisa_diger:
        return f"Ortanca teslim süresi {bicim(ilk['gun'], 0)} gün; en kısa süreyle aynı."
    return f"Ortanca teslim süresi {bicim(ilk['gun'], 0)} gün; en kısa süre {bicim(en_kisa_diger, 0)} gün."


def gerekce(sirali, carpan=1, birim_yazisi="birim", para="$"):
    """carpan ve birim_yazisi fiyatı kullanıcının kutusuna çevirir: 672, "672 tabletlik kutu"."""
    if len(sirali) < 2:   # kıyaslanacak firma yokken "en düşük" demek yanıltıcı olur
        return []
    ilk = sirali[0]
    return [_fiyat_cumlesi(ilk, sirali, carpan, birim_yazisi, para), _sure_cumlesi(ilk, sirali),
            f"{ilk['siparis_sayisi']} siparişinin {ilk['zamaninda']} tanesini zamanında teslim etmiş."]
