"""Firmaları geçmiş siparişlerine göre özetler, puanlar ve sıralar. Yapay zekâ kullanılmaz.

GEÇİCİ KARAR: puan formülü ve ortanca fiyat kullanımı danışmanla netleşecek.
"""
from collections import defaultdict
from datetime import date
from statistics import median

EN_AZ_SIPARIS = 5   # daha az siparişten çıkan ortanca ve oran güvenilir değildir
VARSAYILAN_AGIRLIK = {"fiyat": 40, "sure": 30, "teslim": 30}   # GEÇİCİ KARAR; kullanıcı değiştirir


def varsayilan_agirlik():
    return dict(VARSAYILAN_AGIRLIK)


def zamaninda_mi(siparis):
    # GEÇİCİ KARAR: planlanan günden bir gün sonrası bile geç sayılır.
    return siparis["gerceklesen"] <= siparis["planlanan"]


def teslim_gunu(siparis):
    return (date.fromisoformat(siparis["gerceklesen"]) - date.fromisoformat(siparis["siparis"])).days


def planlanan_gun(siparis):
    return (date.fromisoformat(siparis["planlanan"]) - date.fromisoformat(siparis["siparis"])).days


def _firma_ozeti(firma, liste):
    son = max(liste, key=lambda s: (s["siparis"], s["kayit_no"]))
    zamaninda = sum(map(zamaninda_mi, liste))
    return {
        "firma": firma, "siparis_sayisi": len(liste), "zamaninda": zamaninda, "oran": zamaninda / len(liste),
        # Ortanca, tek bir aşırı pahalı ya da geç siparişten etkilenmez.
        "fiyat": median(s["fiyat"] for s in liste), "gun": median(map(teslim_gunu, liste)),
        "plan_gun": median(map(planlanan_gun, liste)),   # gecikme riski modeli kullanır, puana girmez
        "son_fiyat": son["fiyat"], "son_tarih": son["siparis"],
        "kutu_boylari": sorted({s["adet"] for s in liste if s["adet"]}),   # şirket dosyasında yazmayabilir
    }


def firma_ozetleri(siparisler):
    firmalar = defaultdict(list)
    for s in siparisler:
        firmalar[s["firma"]].append(s)
    return [_firma_ozeti(firma, firmalar[firma]) for firma in sorted(firmalar)]


def _agirlik_orani(agirlik):
    if min(agirlik.values()) < 0 or sum(agirlik.values()) <= 0:
        raise ValueError("Ağırlıklar negatif olamaz; en az bir ağırlık sıfırdan büyük olmalı.")
    toplam = sum(agirlik.values())
    return {olcut: deger / toplam for olcut, deger in agirlik.items()}


def _puan_ver(firmalar, w):
    en_fiyat = min(f["fiyat"] for f in firmalar)
    # Aynı gün teslimde süre 0 olur; sıfıra bölmemek için en az 1 gün sayılır.
    en_gun = max(1, min(f["gun"] for f in firmalar))
    en_oran = max(f["oran"] for f in firmalar)
    return [{**f, "puan": 100 * (w["fiyat"] * en_fiyat / f["fiyat"]
                                 + w["sure"] * en_gun / max(1, f["gun"])
                                 + w["teslim"] * (f["oran"] / en_oran if en_oran else 0))} for f in firmalar]


def karsilastir(siparisler, agirlik):
    """(sıralanan firmalar, az kayıtlı firmalar). Fiyatlar ürünün birimi (tablet, kapsül, kutu) başınadır."""
    w = _agirlik_orani(agirlik)
    ozetler = firma_ozetleri(siparisler)
    yeterli = [f for f in ozetler if f["siparis_sayisi"] >= EN_AZ_SIPARIS]
    az_kayit = [f for f in ozetler if f["siparis_sayisi"] < EN_AZ_SIPARIS]
    sirali = _puan_ver(yeterli, w) if yeterli else []
    return sorted(sirali, key=lambda f: (-f["puan"], f["firma"])), az_kayit
