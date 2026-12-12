"""İhtiyaç hesabı ve tedarikçi karşılaştırma. Yapay zekâ kullanılmaz, sabit kurallardır.

GEÇİCİ KARARLAR (danışmanla netleşecek): puan formülü, ortanca fiyat kullanımı,
"geç" tanımı (planlanan günden sonrası) ve aşağıdaki iki sınır.
"""
from datetime import date
from statistics import median

EN_AZ_SIPARIS = 5      # bundan az siparişi olan firma sıralamaya girmez
ESKI_GUN = 730         # son siparişi bundan eskiyse uyarı verilir


def net_ihtiyac(talep, stok):
    return max(0, talep - stok)


def stok_azaldi(miktar, en_az):
    return miktar <= en_az


def birime_cevir(miktar, birim, urun_birimi, kutu_adedi=None):
    """Kutu olarak yazılan miktarı tablete çevirir. Kutudaki adet bilinmiyorsa tahmin edilmez."""
    if birim == urun_birimi:
        return miktar
    if birim == "kutu" and kutu_adedi and kutu_adedi > 0:
        return miktar * kutu_adedi
    raise ValueError("Kutuda kaç adet olduğu bilinmiyor.")


def firma_ozeti(siparisler):
    firmalar = {}
    for s in siparisler:
        firmalar.setdefault(s["firma"], []).append(s)
    ozet = []
    for firma, liste in firmalar.items():
        son = max(liste, key=lambda s: (s["siparis"], s["kayit_no"]))
        zamaninda = sum(s["gerceklesen"] <= s["planlanan"] for s in liste)
        gunler = [(date.fromisoformat(s["gerceklesen"]) - date.fromisoformat(s["siparis"])).days for s in liste]
        ozet.append({
            "firma": firma, "siparis_sayisi": len(liste), "zamaninda": zamaninda,
            "oran": zamaninda / len(liste), "fiyat": median(s["fiyat"] for s in liste),
            "gun": median(gunler), "son_fiyat": son["fiyat"], "son_tarih": son["siparis"],
        })
    return ozet


def karsilastir(siparisler, agirlik, bugun, son_gun=None, kutu_adedi=1):
    """agirlik: {"fiyat", "sure", "teslim"}; toplamı 1'e tamamlanır.

    Sıralama birim fiyatla yapılır. kutu_adedi yalnızca cümlelerde fiyatı kullanıcının
    kutusuna çevirir; puanı değiştirmez.
    """
    toplam = sum(agirlik.values())
    if toplam <= 0 or min(agirlik.values()) < 0:
        raise ValueError("En az bir ölçütün ağırlığı sıfırdan büyük olmalı.")
    w = {k: v / toplam for k, v in agirlik.items()}
    hepsi = firma_ozeti(siparisler)
    sirali = [f for f in hepsi if f["siparis_sayisi"] >= EN_AZ_SIPARIS]
    az_kayit = sorted((f for f in hepsi if f["siparis_sayisi"] < EN_AZ_SIPARIS), key=lambda f: f["firma"])
    if sirali:
        en_fiyat = min(f["fiyat"] for f in sirali)
        en_gun = max(1, min(f["gun"] for f in sirali))
        en_oran = max(f["oran"] for f in sirali)
        for f in sirali:
            f["puan"] = 100 * (w["fiyat"] * en_fiyat / f["fiyat"]
                               + w["sure"] * en_gun / max(1, f["gun"])
                               + w["teslim"] * (f["oran"] / en_oran if en_oran else 0))
            f["uyarilar"] = []
            if (bugun - date.fromisoformat(f["son_tarih"])).days > ESKI_GUN:
                f["uyarilar"].append("Son siparişi 2 yıldan eski.")
            if son_gun and (son_gun - bugun).days < f["gun"]:
                f["uyarilar"].append("Geçmişteki süreye göre istenen tarihe yetişmeyebilir.")
        sirali.sort(key=lambda f: (-f["puan"], f["firma"]))
    return {"sirali": sirali, "az_kayit": az_kayit, "gerekce": gerekce(sirali, kutu_adedi)}


def bicim(x, basamak=2):
    return f"{x:,.{basamak}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def gerekce(sirali, kutu_adedi=1):
    """Öneri cümleleri; her sayı tablodaki kayıtlardan gelir."""
    if len(sirali) < 2:
        return []
    ilk, diger = sirali[0], sirali[1:]
    metin = []
    ucuz = min(sirali, key=lambda f: f["fiyat"])
    if ilk["fiyat"] <= ucuz["fiyat"]:
        metin.append(f"Ortanca fiyatı en düşük: kutu başına {bicim(ilk['fiyat'] * kutu_adedi)} $.")
    else:
        metin.append(f"Ortanca fiyatı en ucuz firmadan ({ucuz['firma']}) kutu başına {bicim((ilk['fiyat'] - ucuz['fiyat']) * kutu_adedi)} $ fazla.")
    if ilk["gun"] <= min(f["gun"] for f in diger):
        metin.append(f"Geçmişte en kısa sürede teslim eden firma: ortanca {bicim(ilk['gun'], 0)} gün.")
    else:
        metin.append(f"Ortanca teslim süresi {bicim(ilk['gun'], 0)} gün; en kısa süre {bicim(min(f['gun'] for f in diger), 0)} gün.")
    metin.append(f"{ilk['siparis_sayisi']} siparişinin {ilk['zamaninda']} tanesini zamanında teslim etmiş.")
    return metin
