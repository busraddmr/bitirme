"""Global Fund dosyasını temizler; veri/tedariq.db ve veri/katalog.csv dosyalarını yazar.

Tablet ve kapsülde ürün = ilaç + doz; farklı kutular tablet başına fiyatla karşılaştırılır.
Şurup, iğne, set ve fiyatı tutarsız kutularda ürün = ilaç + doz + kutu.
"""
import csv
import hashlib
import re
import sqlite3
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from statistics import median

KOK = Path(__file__).parent
HAM = KOK / "veri" / "ham" / "global_fund_pqr_2026-12-12.csv"
DB = KOK / "veri" / "tedariq.db"
KATALOG = KOK / "veri" / "katalog.csv"
BASLANGIC = "2015-01-01"
GRUPLAR = {
    "Anti-Retroviral and COVID-19 medicine": "HIV",
    "Anti-TB medicine": "Verem",
    "Anti-malaria medicine": "Sıtma",
}
# GEÇİCİ KARAR: tablet fiyatı, ürünün en çok alınan kutusundan bu kattan fazla farklıysa kutu
# birleştirilmez. Bazı kayıtlarda "24'lük" yazar ama fiyat 30 x 24'lük koliye aittir.
FIYAT_FARKI_SINIRI = 3
KUTU_YAZISI = re.compile(
    r"(?:^|of )(\d+) (?:tab|caps)|^(?:Blister|Bottle|Strip|Container|Bag) ?- ?(\d+)(?: \(|$)")
BELIRSIZ = re.compile(r"unknown|other|n/s|not spec|various", re.I)


def sayi(metin):
    try:
        return float((metin or "").replace(",", ""))
    except ValueError:
        return None


def tarih(metin, bicim):
    try:
        return datetime.strptime(metin or "", bicim).date()
    except ValueError:
        return None


def oku(dosya):
    """Her sipariş dosyada üç satırdır (miktar, fiyat, toplam); tek kayıtta birleştirir."""
    kayitlar = {}
    with open(dosya, encoding="utf-8-sig", newline="") as f:
        okuyucu = csv.reader(f)
        basliklar = [b.strip() for b in next(okuyucu)]
        for satir in okuyucu:
            s = dict(zip(basliklar, satir))
            no = s["Primary Key"]
            if not no.isdigit():
                continue
            k = kayitlar.setdefault(no, {**s, "olcu": {}})
            k["olcu"][s["Measure Names"]] = sayi(s["Measure Values"])
    return kayitlar


def temizle(kayitlar):
    gorulen, temiz = set(), []
    uzun = "%m/%d/%Y %I:%M:%S %p"
    for no, k in kayitlar.items():
        if k["Product Category"] not in GRUPLAR:
            continue
        sip = tarih(k["Purchase Order Date"], uzun)
        ger = tarih(k["Actual Delivery Date"], uzun)
        plan = tarih(k["Scheduled Delivery Date"], "%d-%b-%y")
        miktar = k["olcu"].get("Pack quantity")
        fiyat = k["olcu"].get("Product pack (USD)")
        uretici = k["Manufacturer"].strip()
        if not (sip and ger and plan) or sip.isoformat() < BASLANGIC:
            continue
        if ger < sip or plan < sip or abs((ger - plan).days) > 365:
            continue
        if not (miktar and fiyat and miktar > 0 and fiyat > 0):
            continue
        if not (sayi(k["Nb of Suom in Pack"]) or 0) > 0:
            continue
        if not uretici or BELIRSIZ.search(uretici):
            continue
        urun = (k["Product"].strip(), k["Description"].strip(), k["Product Pack"].strip())
        iz = (k["Purchase Order Number"], k["Country/Teritorry"], *urun, uretici,
              k["Supplier/Agent/Manufacturer/Intermediatry"], miktar, fiyat, sip, plan, ger)
        if iz in gorulen:
            continue
        gorulen.add(iz)
        temiz.append({
            "kayit_no": int(no), "kategori": k["Product Category"], "grup": GRUPLAR[k["Product Category"]],
            "ad": urun[0], "doz": urun[1], "kutu": urun[2], "firma": uretici,
            "kutu_adedi": sayi(k["Nb of Suom in Pack"]), "kutu_miktari": miktar, "kutu_fiyati": fiyat,
            "siparis": sip.isoformat(), "planlanan": plan.isoformat(), "gerceklesen": ger.isoformat(),
        })
    return temiz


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


def yaz(temiz, db=DB, katalog_dosyasi=KATALOG):
    db = Path(db)
    db.unlink(missing_ok=True)
    urunler = katalog(temiz)
    bag = sqlite3.connect(db)
    bag.executescript("""
        CREATE TABLE urun (kod TEXT PRIMARY KEY, grup TEXT, ad TEXT, doz TEXT, birim TEXT, kutu TEXT,
            kutu_adetleri TEXT);
        -- miktar ve fiyat ürünün birimiyledir; kutu_* sütunları dosyadaki asıl değerlerdir.
        CREATE TABLE siparis (kayit_no INTEGER PRIMARY KEY, urun_kod TEXT REFERENCES urun(kod),
            firma TEXT, miktar REAL, fiyat REAL, kutu TEXT, adet INTEGER, kutu_miktari REAL, kutu_fiyati REAL,
            siparis TEXT, planlanan TEXT, gerceklesen TEXT);
        CREATE INDEX siparis_urun ON siparis(urun_kod);
    """)
    bag.executemany("INSERT INTO urun VALUES (:kod,:grup,:ad,:doz,:birim,:kutu,:kutu_adetleri)", urunler)
    bag.executemany("""INSERT INTO siparis VALUES (:kayit_no,:urun_kod,:firma,:miktar,:fiyat,:kutu,:adet,
        :kutu_miktari,:kutu_fiyati,:siparis,:planlanan,:gerceklesen)""", temiz)
    bag.commit()
    bag.close()
    with open(katalog_dosyasi, "w", encoding="utf-8-sig", newline="") as f:
        yazici = csv.DictWriter(f, urunler[0].keys())
        yazici.writeheader()
        yazici.writerows(urunler)
    return urunler


if __name__ == "__main__":
    temiz = urunlere_ayir(temizle(oku(HAM)))
    urunler = yaz(temiz)
    print(f"Hazır: {len(temiz)} sipariş, {len(urunler)} ürün")
