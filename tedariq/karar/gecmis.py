"""Geçmiş alımları tarar: aynı ürün o günlerde başka firmadan daha ucuza alınmış mı?

Yalnızca siparişten ÖNCEKİ kayıtlara bakılır; alım günü bilinemeyecek bir fiyat "kaçırılmış" sayılmaz.
Farkın nedeni kayıtta yazmaz (aciliyet, ruhsat, stok vb.), bu yüzden sonuca "zarar" ya da "tasarruf" denmez.
"""
from bisect import bisect_left
from collections import defaultdict
from datetime import date, timedelta
from statistics import median

from tedariq.karar.donem import DONEM_YIL
from tedariq.karar.karsilastir import firma_ozetleri

# GEÇİCİ KARAR: aşağıdaki sınırlar danışmanla netleşecek.
PENCERE_GUN = 180        # daha eski fiyat, alım günündeki piyasayı göstermeyebilir
EN_AZ_DAYANAK = 2        # tek siparişin fiyatı rastlantı olabilir
EN_AZ_FARK = 0.10        # küçük fiyat oynamaları bulgu sayılmaz
EN_COK_MIKTAR_KATI = 3   # çok daha büyük siparişin toptan fiyatıyla kıyaslamak haksız olur
SUPHELI_KAT = 3          # bundan büyük fark büyük olasılıkla kutu ya da birim yazım hatasıdır


def _ucuz_secenek(s, oncekiler):
    """Aynı koşuldaki önceki siparişlerde ortancası en düşük başka firma: (firma, fiyat, kayıtlar) ya da None."""
    firmalar = defaultdict(list)
    for o in oncekiler:
        # Navlun fiyata dahilse ve diğerinde değilse iki fiyat karşılaştırılamaz.
        if (o["firma"] != s["firma"] and o["navlun"] == s["navlun"]
                and o["miktar"] <= s["miktar"] * EN_COK_MIKTAR_KATI):
            firmalar[o["firma"]].append(o)
    secenekler = [(median(o["fiyat"] for o in liste), firma, liste)
                  for firma, liste in firmalar.items() if len(liste) >= EN_AZ_DAYANAK]
    if not secenekler:
        return None
    fiyat, firma, liste = min(secenekler, key=lambda x: x[:2])
    return firma, fiyat, sorted(o["kayit_no"] for o in liste)


def _urunu_tara(liste, baslangic):
    """Her incelenen sipariş için (sipariş, en ucuz seçenek) üretir."""
    liste = sorted(liste, key=lambda s: (s["siparis"], s["kayit_no"]))
    gunler = [s["siparis"] for s in liste]
    for s in liste:
        if s["siparis"] < baslangic:
            continue
        ilk_gun = (date.fromisoformat(s["siparis"]) - timedelta(days=PENCERE_GUN)).isoformat()
        oncekiler = liste[bisect_left(gunler, ilk_gun):bisect_left(gunler, s["siparis"])]
        secenek = _ucuz_secenek(s, oncekiler)
        if secenek:
            yield s, secenek


def _bulgu(urun_kod, firma, ucuz_firma, satirlar, ozet):
    teslim = lambda ad: {a: ozet[ad][a] for a in ("gun", "oran", "siparis_sayisi")} if ad in ozet else None
    return {"urun_kod": urun_kod, "firma": firma, "ucuz_firma": ucuz_firma, "siparis_sayisi": len(satirlar),
            "fark": sum(s["fark"] for s in satirlar), "tutar": sum(s["tutar"] for s in satirlar),
            "teslim": teslim(firma), "ucuz_teslim": teslim(ucuz_firma),
            "siparisler": sorted(satirlar, key=lambda s: -s["fark"])}


def gecmis_analizi(siparisler, bugun):
    """Son dönemdeki alımların bulguları, farkı büyük olan önce."""
    baslangic = (bugun - timedelta(days=365 * DONEM_YIL)).isoformat()
    urunler = defaultdict(list)
    for s in siparisler:
        urunler[s["urun_kod"]].append(s)
    incelenen = kiyaslanan = supheli = 0
    bulgular = []
    for kod, liste in urunler.items():
        donem = [s for s in liste if s["siparis"] >= baslangic]
        incelenen += len(donem)
        gruplar = defaultdict(list)
        for s, (ucuz_firma, ucuz_fiyat, dayanak) in _urunu_tara(liste, baslangic):
            if s["fiyat"] > ucuz_fiyat * SUPHELI_KAT:
                supheli += 1
                continue
            kiyaslanan += 1
            if s["fiyat"] > ucuz_fiyat * (1 + EN_AZ_FARK):
                gruplar[s["firma"], ucuz_firma].append({
                    "kayit_no": s["kayit_no"], "siparis": s["siparis"], "ulke": s["ulke"], "miktar": s["miktar"],
                    "fiyat": s["fiyat"], "ucuz_fiyat": ucuz_fiyat, "tutar": s["miktar"] * s["fiyat"],
                    "fark": (s["fiyat"] - ucuz_fiyat) * s["miktar"], "dayanak": dayanak})
        ozet = {f["firma"]: f for f in firma_ozetleri(donem)} if gruplar else {}
        bulgular += [_bulgu(kod, *firmalar, satirlar, ozet) for firmalar, satirlar in gruplar.items()]
    bulgular.sort(key=lambda b: (-b["fark"], b["urun_kod"], b["firma"], b["ucuz_firma"]))
    return {"baslangic": baslangic, "incelenen": incelenen, "kiyaslanan": kiyaslanan, "supheli": supheli,
            "pahali": sum(b["siparis_sayisi"] for b in bulgular), "fark": sum(b["fark"] for b in bulgular),
            "bulgular": bulgular}


def urune_gore(bulgular):
    """Bulguları ürün altında toplar; farkı büyük olan ürün önce."""
    gruplar = defaultdict(list)
    for b in bulgular:
        gruplar[b["urun_kod"]].append(b)
    toplam = lambda liste, alan: sum(b[alan] for b in liste)
    satirlar = [{"urun_kod": kod, "siparis_sayisi": toplam(liste, "siparis_sayisi"), "fark": toplam(liste, "fark"),
                 "tutar": toplam(liste, "tutar"), "bulgular": liste} for kod, liste in gruplar.items()]
    return sorted(satirlar, key=lambda u: (-u["fark"], u["urun_kod"]))
