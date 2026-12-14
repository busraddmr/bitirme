"""Şirketin sipariş satırlarını denetler, ürünlere bağlar ve veritabanına hazır hale getirir.

Alınmayan her satırın nedeni ve satır numarası tutulur: okunan = alınan + çıkarılan.
"""
import hashlib
from collections import Counter, defaultdict

from tedariq.veri.bicim import (BELIRSIZ, SAYI_BICIMLERI, TARIH_BICIMLERI, bos, sayi_bicimi, sayi_oku, tarih_bicimi,
                                tarih_oku)
from tedariq.veri.siparis_dosyasi import ALANLAR, hucre_yazisi
from tedariq.veri.tablo_oku import sade

SAYI_ALANLARI, TARIH_ALANLARI = ("miktar", "fiyat", "kutu_adedi"), ("siparis", "planlanan", "gerceklesen")
METIN_ALANLARI = ("kod", "ad", "ozellik", "firma", "siparis_no", "ulke", "araci", "navlun")
BIRIM_YAZILARI = {
    "tablet": ("tablet", "tab", "tb", "tbl"), "kapsül": ("kapsul", "kaps", "capsule", "caps"),
    "kutu": ("kutu", "kt", "box"), "adet": ("adet", "ad", "ad.", "adt", "pcs", "each"),
}
BIRIMLER = tuple(BIRIM_YAZILARI)
ALMA = "alma"   # kullanıcı bu birimdeki satırları almak istemedi (örneğin kg)
PARA_YAZILARI = {"$": ("$", "usd", "dolar"), "€": ("€", "eur", "euro", "avro"), "TL": ("tl", "try", "₺"),
                 "£": ("£", "gbp", "sterlin")}
GELMEMIS = "Henüz teslim edilmemiş, karşılaştırmaya katılmadı"


def birim_coz(yazi, birimler):
    """Standart birim, ALMA ya da None (tanınmadı). birimler: kullanıcının eşleştirdikleri."""
    yazi = sade(yazi)
    return next((b for b, yazilar in BIRIM_YAZILARI.items() if yazi in yazilar), None) or birimler.get(yazi)


def para_coz(yazi):
    yazi = str(yazi).strip()
    return next((s for s, yazilar in PARA_YAZILARI.items() if yazi.lower() in yazilar), yazi.upper())


def _hucreler(satirlar, eslesme, sabit):
    for no, satir in satirlar:
        h = {a: satir[i] if i < len(satir) else None for a, i in eslesme.items()}
        for alan, deger in sabit.items():
            if alan not in eslesme:
                h[alan] = deger
        yield no, h, satir


def sorulari_bul(satirlar, eslesme, sabit, bicimler, birimler):
    """Cevabı dosyadan anlaşılamayan sorular. Hepsi cevaplanmadan kayıt yapılmaz."""
    sorular, degerler = [], defaultdict(list)
    for _, h, _ in _hucreler(satirlar, eslesme, sabit):
        for alan, deger in h.items():
            degerler[alan].append(deger)
    bulunan = {}
    for alanlar, bul, secenekler in ((SAYI_ALANLARI, sayi_bicimi, SAYI_BICIMLERI),
                                     (TARIH_ALANLARI, tarih_bicimi, TARIH_BICIMLERI)):
        for alan in alanlar:
            bicim = bul(degerler[alan])
            if bicim == BELIRSIZ:
                secilen = bicimler.get(alan)
                bulunan[alan] = secilen if secilen in secenekler else None
                ornek = next(y for y in map(str, degerler[alan]) if bul([y]))
                sorular.append({"tur": "bicim", "alan": alan, "secilen": bulunan[alan],
                                "soru": f"{ALANLAR[alan]} sütunu nasıl yazılmış? Dosyadaki örnek: {ornek}",
                                "secenekler": [{"deger": k, "yazi": v} for k, v in secenekler.items()]})
            else:
                bulunan[alan] = bicim
    yabanci = {}
    for yazi in degerler["birim"]:
        if not bos(yazi) and not birim_coz(yazi, {}):
            yabanci.setdefault(sade(yazi), hucre_yazisi(yazi))
    for anahtar, yazi in yabanci.items():
        secilen = birimler.get(anahtar)
        sorular.append({"tur": "birim", "alan": anahtar, "secilen": secilen if secilen in (*BIRIMLER, ALMA) else None,
                        "soru": f"“{yazi}” hangi birim?",
                        "secenekler": [{"deger": b, "yazi": b} for b in BIRIMLER]
                        + [{"deger": ALMA, "yazi": "Bu satırları alma"}]})
    return sorular, bulunan


def para_birimleri(satirlar, eslesme, sabit):
    """Dosyada geçen farklı para birimleri, en çok kullanılan önce."""
    return [p for p, _ in Counter(para_coz(h["para"]) for _, h, _ in _hucreler(satirlar, eslesme, sabit)
                                  if not bos(h.get("para"))).most_common()]


def _coz(no, h, bicimler, birimler):
    s = {"kayit_no": no, **{a: "" if bos(h.get(a)) else hucre_yazisi(h[a]) for a in METIN_ALANLARI}}
    s |= {a: sayi_oku(h.get(a), bicimler.get(a)) for a in SAYI_ALANLARI}
    s |= {a: tarih_oku(h.get(a), bicimler.get(a)) for a in TARIH_ALANLARI}
    s["birim"] = None if bos(h.get("birim")) else birim_coz(h["birim"], birimler)
    s["para"] = "" if bos(h.get("para")) else para_coz(h["para"])
    return s


def _cikarma_nedeni(s, h, bugun):
    """Satırın takıldığı ilk kuralın adı; sorun yoksa None."""
    if not (s["kod"] or s["ad"]):
        return "Ürün yazılmamış"
    for alan in ("firma", "birim", "para", "miktar", "fiyat", "siparis", "planlanan"):
        if bos(h.get(alan)):
            return f"{ALANLAR[alan]} yazılmamış"
    if s["birim"] == ALMA:
        return "Birimi desteklenmiyor"
    for alan in ("miktar", "fiyat", "kutu_adedi", *TARIH_ALANLARI):
        if s[alan] is None and not bos(h.get(alan)):
            return f"{ALANLAR[alan]} okunamadı"
    if s["miktar"] <= 0 or s["fiyat"] <= 0 or (s["kutu_adedi"] is not None and s["kutu_adedi"] <= 0):
        return "Miktar, fiyat ya da kutudaki adet sıfır veya eksi"
    if s["kutu_adedi"] is not None and not s["kutu_adedi"].is_integer():
        return "Kutudaki adet tam sayı değil"
    if s["planlanan"] < s["siparis"] or (s["gerceklesen"] and s["gerceklesen"] < s["siparis"]):
        return "Teslim tarihi siparişten önce"
    if s["siparis"] > bugun or (s["gerceklesen"] and s["gerceklesen"] > bugun):
        return "Sipariş ya da gerçekleşen teslim tarihi gelecekte"
    return None if s["gerceklesen"] else GELMEMIS


def denetle(satirlar, eslesme, sabit, bicimler, birimler, bugun):
    """(alınan siparişler, [{neden, sayi, satirlar}]). En çok satır çıkaran neden önce gelir."""
    alinan, cikan, gorulen = [], defaultdict(list), set()
    for no, h, satir in _hucreler(satirlar, eslesme, sabit):
        s = _coz(no, h, bicimler, birimler)
        # Satırın bütün sütunlarına bakılır: yalnızca kalem numarası farklı iki satır ayrı siparişlerdir.
        iz = tuple("" if bos(x) else str(x).strip() for x in satir)
        neden = _cikarma_nedeni(s, h, bugun)
        if not neden and iz in gorulen:
            neden = "Aynen tekrar eden satır"
        if neden:
            cikan[neden].append(no)
            continue
        gorulen.add(iz)
        alinan.append(s)
    return alinan, sorted(({"neden": n, "sayi": len(l), "satirlar": l} for n, l in cikan.items()),
                          key=lambda c: -c["sayi"])


def _birimi_hazirla(s):
    """Kutudaki adet yazıyorsa adet başına fiyatla, yazmıyorsa kutuyla karşılaştırılır; adet tahmin edilmez."""
    ham = {"kutu_miktari": s["miktar"], "kutu_fiyati": s["fiyat"]}
    if s["birim"] == "kutu" and s["kutu_adedi"]:
        n = int(s["kutu_adedi"])
        return {**s, **ham, "birim": "adet", "adet": n, "kutu": f"{n} adetlik kutu",
                "miktar": s["miktar"] * n, "fiyat": s["fiyat"] / n}
    return {**s, **ham, "kutu": "", "adet": 1 if s["birim"] == "kutu" else None}


def _kimlik(s):
    """Şirketin kodu varsa kod, yoksa ad + özellik. Birim farklıysa fiyatlar kıyaslanamaz, ürün de ayrıdır."""
    return (s["kod"], "", s["birim"]) if s["kod"] else (s["ad"], s["ozellik"], s["birim"])


def urunlere_ayir(alinan):
    """(ürünler, siparişler): depo.siparis_db_yaz ile yazılacak biçimde."""
    gruplar = defaultdict(list)
    for s in map(_birimi_hazirla, alinan):
        gruplar[bool(s["kod"]), _kimlik(s)].append(s)
    birim_sayisi = Counter(k[0] for kodlu, k in gruplar if kodlu)
    urunler, siparisler = [], []
    for (kodlu, kimlik), liste in gruplar.items():
        if kodlu:
            kod = kimlik[0] if birim_sayisi[kimlik[0]] == 1 else f"{kimlik[0]} ({kimlik[2]})"
        else:
            kod = hashlib.sha1("|".join(kimlik).encode()).hexdigest()[:10]
        # Aynı kodun adı yıllar içinde değişmiş olabilir; en çok kullanılan yazım gösterilir.
        sik = lambda alan: Counter(s[alan] for s in liste if s[alan]).most_common(1)
        ad, ozellik = sik("ad"), sik("ozellik")
        adetler = sorted({s["adet"] for s in liste if s["adet"]}) if kimlik[2] != "kutu" else []
        urunler.append({"kod": kod, "grup": "", "ad": ad[0][0] if ad else kod, "doz": ozellik[0][0] if ozellik else "",
                        "birim": kimlik[2], "kutu": "", "kutu_adetleri": ";".join(map(str, adetler))})
        siparisler += [{**s, "urun_kod": kod, **{a: s[a].isoformat() for a in TARIH_ALANLARI}} for s in liste]
    return urunler, sorted(siparisler, key=lambda s: s["kayit_no"])
