"""Kullanıcının karar vermeden önce bilmesi gerekenler. Uyarılar puanı ve sırayı değiştirmez."""
from datetime import date

from tedariq.karar.aciklama import bicim
from tedariq.karar.donem import DONEM_YIL

ESKI_GUN = 730          # 2 yıldan eski fiyat ve süre bugünü iyi temsil etmez
FIYAT_ARTIS_SINIRI = 0.10   # GEÇİCİ KARAR: küçük oynamalar uyarı olmasın
YAKIN_PUAN = 5          # GEÇİCİ KARAR: ilk iki firma arasında bundan az puan farkı "yakın" sayılır
SABIT_NOT = "Geçmiş sonuçlar geleceği garanti etmez."


def stok_azaldi(stok, en_az):
    return stok <= en_az


def firma_uyarilari(firma, bugun, son_gun=None, kutu_adedi=None):
    """Tek firmaya ait uyarılar. kutu_adedi: kullanıcının istediği kutu boyu."""
    uyarilar = []
    if kutu_adedi and firma["kutu_boylari"] and kutu_adedi not in firma["kutu_boylari"]:
        uyarilar.append(f"Geçmişte {kutu_adedi} adetlik kutu satmamış.")
    if (bugun - date.fromisoformat(firma["son_tarih"])).days > ESKI_GUN:
        uyarilar.append("Son siparişi 2 yıldan eski.")
    if firma["son_fiyat"] > firma["fiyat"] * (1 + FIYAT_ARTIS_SINIRI):
        artis = bicim((firma["son_fiyat"] / firma["fiyat"] - 1) * 100, 0)
        uyarilar.append(f"Son fiyatı ortanca fiyatından %{artis} yüksek.")
    if son_gun and (son_gun - bugun).days < firma["gun"]:
        uyarilar.append(f"Geçmişteki süreye göre {son_gun:%d.%m.%Y} tarihine yetişmeyebilir.")
    return uyarilar


def genel_uyarilar(sirali, az_kayit, eski_kayitlar=False):
    """Sonucun bütününe ait uyarılar. eski_kayitlar: son yılların siparişi yetmedi, hepsi kullanıldı."""
    if not sirali and not az_kayit:
        return ["Bu ürün için geçmiş alım yok. Tedarikçi önermiyoruz."]
    uyarilar = []
    if len(sirali) + len(az_kayit) == 1:
        uyarilar.append("Karşılaştıracak başka firma yok.")
    elif not sirali:
        uyarilar.append("Hiçbir firmanın yeterli siparişi yok. Tedarikçi önermiyoruz.")
    elif len(sirali) == 1:
        uyarilar.append("Yalnızca bir firmanın yeterli siparişi var. Kıyaslama yapamıyoruz.")
    elif sirali[0]["puan"] - sirali[1]["puan"] < YAKIN_PUAN:
        uyarilar.append("Puanlar birbirine yakın. Kararınızı vermeden önce güncel fiyatları sorun.")
    if eski_kayitlar:
        uyarilar.append(f"Son {DONEM_YIL} yılda yeterli sipariş yok. Bütün kayıtlar kullanıldı; "
                        "fiyatlar bugünü yansıtmayabilir.")
    return uyarilar + [SABIT_NOT]
