"""Global Fund dosyasını okur ve hatalı siparişleri çıkarır. Her kuralın kaç kayıt çıkardığını sayar."""
import csv
import re
from collections import Counter
from datetime import datetime

BASLANGIC = "2015-01-01"   # ekip kararı: daha eski fiyat ve süreler bugünü iyi temsil etmez
EN_COK_SAPMA_GUN = 365     # plandan bir yıldan fazla sapan tarih, büyük olasılıkla yazım hatasıdır
GRUPLAR = {
    "Anti-Retroviral and COVID-19 medicine": "HIV",
    "Anti-TB medicine": "Verem",
    "Anti-malaria medicine": "Sıtma",
}
BELIRSIZ = re.compile(r"unknown|other|n/s|not spec|various", re.I)
UZUN_TARIH = "%m/%d/%Y %I:%M:%S %p"
KISA_TARIH = "%d-%b-%y"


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


def _ayristir(no, k):
    """Ham kaydı projedeki alan adlarına çevirir. Okunamayan tarih ve sayı None olur."""
    return {
        "kayit_no": int(no), "siparis_no": k["Purchase Order Number"],
        "kategori": k["Product Category"], "grup": GRUPLAR.get(k["Product Category"]),
        "ad": k["Product"].strip(), "doz": k["Description"].strip(), "kutu": k["Product Pack"].strip(),
        "firma": k["Manufacturer"].strip(), "araci": k["Supplier/Agent/Manufacturer/Intermediatry"].strip(),
        "ulke": k["Country/Teritorry"].strip(), "navlun": k["Freight Cost"].strip(),
        "kutu_adedi": sayi(k["Nb of Suom in Pack"]),
        "kutu_miktari": k["olcu"].get("Pack quantity"), "kutu_fiyati": k["olcu"].get("Product pack (USD)"),
        "siparis": tarih(k["Purchase Order Date"], UZUN_TARIH),
        "planlanan": tarih(k["Scheduled Delivery Date"], KISA_TARIH),
        "gerceklesen": tarih(k["Actual Delivery Date"], UZUN_TARIH),
    }


def _cikarma_nedeni(s):
    """Kaydın takıldığı ilk kuralın adı; sorun yoksa None."""
    if not s["grup"]:
        return "kapsam dışı ürün grubu"
    if not (s["siparis"] and s["planlanan"] and s["gerceklesen"]):
        return "eksik tarih"
    if s["siparis"].isoformat() < BASLANGIC:
        return "2015 öncesi sipariş"
    if min(s["planlanan"], s["gerceklesen"]) < s["siparis"]:
        return "teslim tarihi siparişten önce"
    if abs((s["gerceklesen"] - s["planlanan"]).days) > EN_COK_SAPMA_GUN:
        return "plandan 365 günden fazla sapma"
    if not ((s["kutu_miktari"] or 0) > 0 and (s["kutu_fiyati"] or 0) > 0):
        return "miktar veya fiyat yok ya da sıfır"
    if not (s["kutu_adedi"] or 0) > 0:
        return "kutudaki adet yok"
    if not s["firma"] or BELIRSIZ.search(s["firma"]):
        return "üretici belirsiz"
    return None


def _iz(s):
    """Aynı siparişin iki kez girilip girilmediğini anlamak için karşılaştırılan alanlar."""
    return tuple(s[a] for a in ("siparis_no", "ulke", "ad", "doz", "kutu", "firma", "araci",
                                "kutu_miktari", "kutu_fiyati", "siparis", "planlanan", "gerceklesen"))


def temizle(kayitlar):
    """(temiz siparişler, {kural: çıkan kayıt sayısı}) döndürür."""
    gorulen, temiz, cikan = set(), [], Counter()
    for no, ham in kayitlar.items():
        s = _ayristir(no, ham)
        neden = _cikarma_nedeni(s)
        if not neden and _iz(s) in gorulen:
            neden = "tekrar eden kayıt"
        if neden:
            cikan[neden] += 1
            continue
        gorulen.add(_iz(s))
        temiz.append({**s, **{a: s[a].isoformat() for a in ("siparis", "planlanan", "gerceklesen")}})
    return temiz, cikan
