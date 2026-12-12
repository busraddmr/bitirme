"""İhtiyaç hesabı ve birim çevirme. Net ihtiyaç = talep − stok; en az stok sınırı hesaba girmez."""
from math import ceil


class BirimCevrilemez(ValueError):
    """Eksik ya da belirsiz birim. Tahmin yerine kullanıcıya sorulur."""


def net_ihtiyac(talep, stok):
    if talep < 0 or stok < 0:
        raise ValueError("Talep ve stok negatif olamaz.")
    return max(0, talep - stok)


def birime_cevir(miktar, birim, urun_birimi, kutu_adedi=None):
    """Miktarı ürünün birimine çevirir. Yalnızca kutu → tablet/kapsül çevrilebilir."""
    if birim == urun_birimi:
        return miktar
    if urun_birimi == "kutu":
        raise BirimCevrilemez("Bu ürün kutuyla karşılaştırılıyor. Miktarı kutu olarak yazın.")
    if birim != "kutu":
        raise BirimCevrilemez(f"Kaç kutu ya da kaç {urun_birimi} gerekiyor?")
    if not kutu_adedi or kutu_adedi < 0:
        raise BirimCevrilemez(f"Kutuda kaç {urun_birimi} var?")
    return miktar * kutu_adedi


def kutu_sayisi(miktar, kutu_adedi):
    """Yarım kutu alınamayacağı için yukarı yuvarlar."""
    return ceil(miktar / kutu_adedi)
