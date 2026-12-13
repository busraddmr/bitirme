"""Siparişi ürüne bağlar, birim fiyatı bulur ve ürün kataloğunu çıkarır.

Tablet ve kapsülde ürün = ilaç + doz; farklı kutular tablet başına fiyatla karşılaştırılır.
Şurup, iğne, set ve fiyatı tutarsız kutularda ürün = ilaç + doz + kutu.
"""
import csv
import hashlib
import re
from collections import Counter, defaultdict
from statistics import median

# GEÇİCİ KARAR: tablet fiyatı, ürünün en çok alınan kutusundan bu kattan fazla farklıysa kutu
# birleştirilmez. Bazı kayıtlarda "24'lük" yazar ama fiyat 30 x 24'lük koliye aittir.
FIYAT_FARKI_SINIRI = 3
KUTU_YAZISI = re.compile(
    r"(?:^|of )(\d+) (?:tab|caps)|^(?:Blister|Bottle|Strip|Container|Bag) ?- ?(\d+)(?: \(|$)")
KARSILASTIRMA_EN_AZ_SIPARIS = 5   # daha az siparişten çıkan ortanca güvenilir değildir


def sayma_birimi(doz):
    """Tek tek sayılabilen ilaçta 'tablet' ya da 'kapsül', diğerlerinde None."""
    bicim = doz.split("|")[-1].lower()
    if "blister" in bicim:      # Co-Blister: kutuda iki ayrı ilaç var, tek tek sayılamaz
        return None
    return "kapsül" if "caps" in bicim else "tablet" if "tab" in bicim else None


def yazidaki_adet(kutu):
    m = KUTU_YAZISI.search(kutu)
    return int(m[1] or m[2]) if m else None


def birlesen_kutular(liste):
    """Aynı ilaç ve dozda, tablet fiyatı tutarlı olan kutuların adları."""
    kutular = defaultdict(list)
    for s in liste:
        kutular[s["kutu"]].append((int(s["siparis"][:4]), s["kutu_fiyati"] / s["kutu_adedi"]))
    ana = max(kutular, key=lambda k: (len(kutular[k]), k))
    yillar = defaultdict(list)
    for yil, fiyat in kutular[ana]:
        yillar[yil].append(fiyat)
    ana_fiyat = {yil: median(f) for yil, f in yillar.items()}

    def fark(kayitlar):
        # En yakın yılla karşılaştırılır; yoksa yıllar içindeki fiyat düşüşü hata sanılır.
        return median(f / ana_fiyat[min(ana_fiyat, key=lambda y: (abs(y - yil), y))] for yil, f in kayitlar)

    return {k for k, v in kutular.items() if 1 / FIYAT_FARKI_SINIRI <= fark(v) <= FIYAT_FARKI_SINIRI}


def urunlere_ayir(temiz):
    """Her siparişe ürün kodu, birim ve birim fiyat ekler."""
    adaylar = defaultdict(list)
    for s in temiz:
        s["birim"] = sayma_birimi(s["doz"])
        # Kutu yazısı ile dosyadaki adet sütunu aynı değilse adede güvenilmez.
        if s["birim"] and yazidaki_adet(s["kutu"]) == s["kutu_adedi"]:
            adaylar[s["ad"], s["doz"]].append(s)
    birlesen = {(*urun, k) for urun, liste in adaylar.items() for k in birlesen_kutular(liste)}
    for s in temiz:
        kimlik = [s["kategori"], s["ad"], s["doz"]]
        if (s["ad"], s["doz"], s["kutu"]) in birlesen:
            s["urun_kutusu"], s["adet"] = "", int(s["kutu_adedi"])
        else:
            s["birim"], s["urun_kutusu"], s["adet"] = "kutu", s["kutu"], 1
            kimlik.append(s["kutu"])
        s["urun_kod"] = hashlib.sha1("|".join(kimlik).encode()).hexdigest()[:10]
        s["miktar"], s["fiyat"] = s["kutu_miktari"] * s["adet"], s["kutu_fiyati"] / s["adet"]
    return temiz


def katalog(temiz):
    urunler = defaultdict(list)
    for s in temiz:
        urunler[s["urun_kod"]].append(s)
    satirlar = []
    for kod, liste in urunler.items():
        s = liste[0]
        adetler = sorted({x["adet"] for x in liste}) if s["birim"] != "kutu" else []
        satirlar.append({"kod": kod, "grup": s["grup"], "ad": s["ad"], "doz": s["doz"], "birim": s["birim"],
                         "kutu": s["urun_kutusu"], "kutu_adetleri": ";".join(map(str, adetler)),
                         "siparis_sayisi": len(liste), "firma_sayisi": len({x["firma"] for x in liste})})
    return sorted(satirlar, key=lambda u: (u["grup"], u["ad"], u["doz"], u["kutu"]))


def katalog_yaz(urunler, dosya):
    # BOM, dosyanın Excel'de Türkçe harflerle doğru açılması içindir.
    with open(dosya, "w", encoding="utf-8-sig", newline="") as f:
        yazici = csv.DictWriter(f, urunler[0].keys())
        yazici.writeheader()
        yazici.writerows(urunler)


def karsilastirilabilir(siparisler):
    """En az iki firması, her birinin de en az 5 siparişi olan ürünlerin kodları."""
    sayim = Counter((s["urun_kod"], s["firma"]) for s in siparisler)
    yeterli = Counter(kod for (kod, _), n in sayim.items() if n >= KARSILASTIRMA_EN_AZ_SIPARIS)
    return {kod for kod, firma_sayisi in yeterli.items() if firma_sayisi >= 2}
