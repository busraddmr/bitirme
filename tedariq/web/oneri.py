"""Öneri cevabını hazırlar: eksikleri sorar, karar parçasını çağırır, sonucu ekranın birimiyle yazar."""
from collections import defaultdict

from tedariq.karar.aciklama import bicim, gerekce
from tedariq.karar.donem import donem_sec
from tedariq.karar.ihtiyac import BirimCevrilemez, birime_cevir, kutu_sayisi, net_ihtiyac
from tedariq.karar.karsilastir import karsilastir, varsayilan_agirlik
from tedariq.karar.uyarilar import firma_uyarilari, genel_uyarilar
from tedariq.web.istekler import IstekHatasi

SON_SIPARIS = 5          # ekranda ilk açılışta gösterilen dayanak sayısı
TABLET_FIYAT_ADEDI = 1000   # tek tabletin fiyatı çok küçük görünür, 1.000 tanesi okunur


def _eksik(mesaj, alan):
    return IstekHatasi(mesaj, eksik=alan)


def eksikleri_denetle(istek, urun, bugun):
    if istek.miktar is None:
        raise _eksik("Ne kadar gerekiyor?", "miktar")
    if not istek.birim:
        raise _eksik("Kaç kutu gerekiyor?" if urun.birim == "kutu" else f"Kaç kutu ya da kaç {urun.birim} gerekiyor?",
                     "birim")
    if istek.son_tarih and istek.son_tarih < bugun:
        raise _eksik("En geç teslim tarihi geçmiş bir gün. Tarihi düzeltin.", "son_tarih")


def _cevir(miktar, birim, urun, kutu_adedi):
    try:
        return birime_cevir(miktar, birim, urun.birim, kutu_adedi)
    except BirimCevrilemez as hata:
        raise _eksik(str(hata), "kutu_adedi" if birim == "kutu" else "birim") from hata


def _stok_miktari(istek, urun, stok_kaydi):
    """Ürünün birimiyle eldeki stok. Kullanıcı bu talep için yazdıysa o, yoksa stok listesi."""
    if istek.stok is not None:
        return _cevir(istek.stok, istek.birim, urun, istek.kutu_adedi)
    if stok_kaydi:
        return _cevir(stok_kaydi["miktar"], stok_kaydi["birim"], urun, stok_kaydi["kutu_adedi"])
    raise _eksik(f"Elinizde kaç {istek.birim} var?", "stok")


def _hesap(talep, stok, istek, urun):
    """Hesap satırı. Sayılar ürünün birimiyledir; net_kutu, kutu boyu biliniyorsa yazılır."""
    net = net_ihtiyac(talep, stok)
    kutu_adedi = 1 if urun.birim == "kutu" else istek.kutu_adedi
    net_kutu = kutu_sayisi(net, kutu_adedi) if kutu_adedi else None
    b = lambda x: bicim(x, 0)
    # Stok tam kutu etmiyorsa hesap tabletle yazılır; yoksa satırdaki çıkarma tutmaz.
    kutuyla = istek.birim == "kutu" and stok % kutu_adedi == 0
    if kutuyla:
        eldeki = f"{b(stok // kutu_adedi)} kutu"
        metin = f"{b(talep // kutu_adedi)} − {b(stok // kutu_adedi)} = {b(net_kutu)} kutu satın alınmalı"
        metin += "" if urun.birim == "kutu" else f" ({b(net)} {urun.birim})"
    else:
        eldeki = f"{b(stok)} {urun.birim}"
        metin = f"{b(talep)} − {b(stok)} = {b(net)} {urun.birim} satın alınmalı"
        metin += f" (en az {b(net_kutu)} kutu, kutuda {b(kutu_adedi)} {urun.birim})" if net_kutu is not None else ""
    return {"talep": talep, "stok": stok, "net": net, "net_kutu": net_kutu, "birim": urun.birim, "metin": metin,
            "eldeki": eldeki}


def _fiyat_gosterimi(istek, urun):
    """(çarpan, yazı): birim fiyatı kullanıcının alıştığı büyüklüğe çevirir. Sıralamayı etkilemez."""
    if urun.birim == "kutu":
        return 1, "kutu"
    if istek.birim == "kutu":
        return istek.kutu_adedi, f"{bicim(istek.kutu_adedi, 0)} {urun.birim}lik kutu".replace("kapsüllik", "kapsüllük")
    if urun.birim == "adet":
        return 1, "adet"
    return TABLET_FIYAT_ADEDI, f"{bicim(TABLET_FIYAT_ADEDI, 0)} {urun.birim}"


def siparis_satiri(s, carpan=1):
    """Dayanak tablosunun bir satırı; asıl kutu ve kutu fiyatı da gösterilir ki kayıt denetlenebilsin."""
    alanlar = ("kayit_no", "siparis", "planlanan", "gerceklesen", "kutu", "kutu_miktari", "kutu_fiyati", "miktar")
    return {**{a: s[a] for a in alanlar}, "fiyat": s["fiyat"] * carpan}


def oneri_hazirla(istek, urun, siparisler, stok_kaydi, bugun, para="$"):
    eksikleri_denetle(istek, urun, bugun)
    talep = _cevir(istek.miktar, istek.birim, urun, istek.kutu_adedi)
    hesap = _hesap(talep, _stok_miktari(istek, urun, stok_kaydi), istek, urun)
    if hesap["net"] == 0:
        return {"alim_gerekli": False, "hesap": hesap,
                "mesaj": f"Elinizdeki {hesap['eldeki']} bu ihtiyacı karşılıyor. Satın alma önermiyoruz."}

    agirlik = istek.agirlik.model_dump() if istek.agirlik else varsayilan_agirlik()
    siparisler, donem_baslangici = donem_sec(siparisler, bugun)
    try:
        sirali, az_kayit = karsilastir(siparisler, agirlik)
    except ValueError as hata:
        raise IstekHatasi(str(hata)) from hata

    carpan, fiyat_birimi = _fiyat_gosterimi(istek, urun)
    istenen_kutu = istek.kutu_adedi if urun.birim != "kutu" else None
    firmanin = defaultdict(list)
    for s in siparisler:
        firmanin[s["firma"]].append(s)

    def ekrana(f):
        return {**f, "fiyat": f["fiyat"] * carpan, "son_fiyat": f["son_fiyat"] * carpan,
                "uyarilar": firma_uyarilari(f, bugun, istek.son_tarih, istenen_kutu),
                "son_siparisler": [siparis_satiri(s, carpan) for s in firmanin[f["firma"]][:SON_SIPARIS]]}

    return {
        "alim_gerekli": True, "hesap": hesap, "agirlik": agirlik, "fiyat_birimi": fiyat_birimi,
        "para": para,
        "fiyat_carpani": carpan, "donem_baslangici": donem_baslangici,
        # Tek firma varken "öneriyoruz" demek, yapılmamış bir kıyaslamayı yapılmış gibi gösterir.
        "oneri": sirali[0]["firma"] if len(sirali) > 1 else None,
        "gerekce": gerekce(sirali, carpan, fiyat_birimi, para),
        "firmalar": [ekrana(f) for f in sirali], "az_kayit": [ekrana(f) for f in az_kayit],
        "uyarilar": genel_uyarilar(sirali, az_kayit, eski_kayitlar=donem_baslangici is None),
    }
