"""Şirket sipariş dosyası: sütun tanıma, satır denetimi, ürün kurma. Değerler test için yazıldı."""
import io
from datetime import date, datetime
from pathlib import Path

import pytest
from openpyxl import Workbook

from tedariq.veri.siparis_denetle import ALMA, GELMEMIS, denetle, para_birimleri, sorulari_bul, urunlere_ayir
from tedariq.veri.siparis_dosyasi import (ESLESTI, KONTROL, eksik_alanlar, sablon, sutunlari_oner, tabloyu_oku)
from tedariq.veri.tablo_oku import DosyaOkunamadi, sayfa_adlari

BUGUN = date(2026, 12, 14)
BASLIK = ["Malzeme Kodu", "Malzeme Adı", "Cari Adı", "Miktar", "Birim", "Br. Fiyat", "Para Birimi", "Sipariş Tar.",
          "Termin", "Gerçekleşen Teslim", "Kalem"]
ESLESME = {a: i for i, a in enumerate(("kod", "ad", "firma", "miktar", "birim", "fiyat", "para", "siparis", "planlanan",
                                       "gerceklesen"))}


def satir(**ek):
    s = {"kod": "K1", "ad": "Boru", "firma": "A", "miktar": 10, "birim": "adet", "fiyat": 5.5, "para": "TL",
         "siparis": datetime(2026, 1, 5), "planlanan": datetime(2026, 2, 1), "gerceklesen": datetime(2026, 2, 3),
         "kalem": 1, **ek}
    return list(s.values())


def excel(*satirlar, sayfa="Siparişler", ilk_sayfa=None):
    kitap, cikti = Workbook(), io.BytesIO()
    if ilk_sayfa:
        kitap.active.title = ilk_sayfa
        kitap.create_sheet(sayfa)
    else:
        kitap.active.title = sayfa
    for s in satirlar:
        kitap[sayfa].append(s)
    kitap.save(cikti)
    return cikti.getvalue()


def incele(*satirlar, birimler=None, bicimler=None, eslesme=ESLESME, sabit=None):
    tablo = [(i, s) for i, s in enumerate(satirlar, 2)]
    sorular, bulunan = sorulari_bul(tablo, eslesme, sabit or {}, bicimler or {}, birimler or {})
    return sorular, *denetle(tablo, eslesme, sabit or {}, bulunan, birimler or {}, BUGUN)


def nedenler(cikan):
    return {c["neden"]: c["satirlar"] for c in cikan}


# --- sütun tanıma ---
def test_basliklar_taninir_ve_belirsiz_olan_kontrol_ettirilir():
    basliklar, satirlar = tabloyu_oku(excel(BASLIK, satir()), "a.xlsx")
    s = {x["baslik"]: x for x in sutunlari_oner(basliklar, satirlar)}
    assert {a: i["alan"] for a, i in s.items()} == dict(zip(BASLIK, [*ESLESME, None]))
    assert s["Malzeme Adı"]["durum"] == s["Br. Fiyat"]["durum"] == ESLESTI
    assert s["Cari Adı"]["durum"] == s["Termin"]["durum"] == KONTROL
    assert s["Sipariş Tar."]["ornekler"] == ["05.01.2026"]


@pytest.mark.parametrize("basliklar, alanlar, durumlar", [
    (["Firma", "Tedarikçi"], [None, "firma"], [KONTROL, ESLESTI]),
    (["Satıcı", "Tedarikçi"], ["firma", None], [KONTROL, KONTROL])])
def test_ayni_alana_iki_sutun_uyarsa_biri_secilir(basliklar, alanlar, durumlar):
    s = sutunlari_oner(basliklar, [(2, ["x", "y"])])
    assert [x["alan"] for x in s] == alanlar and [x["durum"] for x in s] == durumlar


def test_eksik_sutun_soylenir_ve_birim_para_sabit_olabilir():
    e = {k: v for k, v in ESLESME.items() if k not in ("kod", "ad", "birim", "para", "gerceklesen")}
    assert eksik_alanlar(e, {}) == ["Ürün kodu ya da Ürün adı", "Birim", "Para birimi", "Gerçekleşen teslim"]
    assert eksik_alanlar({**e, "kod": 0}, {"birim": "adet", "para": "TL"}) == ["Gerçekleşen teslim"]


def test_sayfa_secilir_ve_satir_numarasi_dosyadakidir():
    icerik = excel(BASLIK, [None] * 3, satir(), ilk_sayfa="Kapak")
    assert sayfa_adlari(icerik, "a.xlsx") == ["Kapak", "Siparişler"]
    assert tabloyu_oku(icerik, "a.xlsx", "Siparişler")[1][0][0] == 3   # boş satır atlanır, numara kaymaz
    with pytest.raises(DosyaOkunamadi):
        tabloyu_oku(icerik, "a.xlsx", "Kapak")
    with pytest.raises(DosyaOkunamadi):
        tabloyu_oku(icerik, "a.xlsx", "Yok")


@pytest.mark.parametrize("ad, icerik", [("a.xlsx", b"bozuk"), ("a.pdf", b"x"), ("a.csv", b""), ("a.csv", b"Kod;Ad\n")])
def test_bozuk_ya_da_bos_dosya(ad, icerik):
    with pytest.raises(DosyaOkunamadi):
        tabloyu_oku(icerik, ad)


@pytest.mark.parametrize("kodlama", ["utf-8", "utf-8-sig", "cp1254"])
def test_turkce_csv(kodlama):
    metin = "Malzeme Adı;Tedarikçi;Miktar\nÇığ şeridi İğ;Öztürk Ğ;5\n"
    basliklar, satirlar = tabloyu_oku(metin.encode(kodlama), "a.csv")
    assert [s["alan"] for s in sutunlari_oner(basliklar, satirlar)] == ["ad", "firma", "miktar"]
    assert satirlar == [(2, ["Çığ şeridi İğ", "Öztürk Ğ", "5"])]


def test_sablon_kendi_basliklarini_tanir():
    with pytest.raises(DosyaOkunamadi):   # içinde uydurma sipariş yoktur
        tabloyu_oku(sablon(), "sablon.xlsx")


# --- satır denetimi ---
def test_her_kural_satir_numarasiyla_sayilir_ve_toplam_tutar():
    satirlar = [
        satir(), satir(), satir(kalem=2),                                          # 2, 3 (tekrar), 4 ayrı kalem
        satir(firma=" "), satir(miktar=0), satir(fiyat=-1), satir(miktar="çok"),    # 5–8
        satir(planlanan=datetime(2025, 1, 1)), satir(gerceklesen=datetime(2026, 1, 1)),   # 9, 10
        satir(gerceklesen=None), satir(gerceklesen=datetime(2027, 1, 1)), satir(kod=None, ad=None)]   # 11–13
    _, alinan, cikan = incele(*satirlar)
    assert [s["kayit_no"] for s in alinan] == [2, 4]
    assert nedenler(cikan) == {
        "Aynen tekrar eden satır": [3], "Tedarikçi yazılmamış": [5],
        "Miktar, fiyat ya da kutudaki adet sıfır veya eksi": [6, 7], "Miktar okunamadı": [8],
        "Teslim tarihi siparişten önce": [9, 10], GELMEMIS: [11],
        "Sipariş ya da gerçekleşen teslim tarihi gelecekte": [12], "Ürün yazılmamış": [13]}
    assert len(alinan) + sum(c["sayi"] for c in cikan) == len(satirlar)


def test_belirsiz_bicim_sorulur_ve_cevapla_okunur():
    s = satir(fiyat="1.234", siparis="03.04.2026", planlanan=datetime(2026, 6, 1), gerceklesen=datetime(2026, 6, 1))
    sorular, _, _ = incele(s)
    assert [(q["alan"], q["secilen"]) for q in sorular] == [("fiyat", None), ("siparis", None)]
    sorular, alinan, _ = incele(s, bicimler={"fiyat": "en", "siparis": "ay_gun"})
    assert all(q["secilen"] for q in sorular)
    assert alinan[0]["fiyat"] == 1.234 and alinan[0]["siparis"] == date(2026, 3, 4)


def test_taninmayan_birim_sorulur():
    satirlar = satir(birim="Dispers Tab"), satir(birim="KG"), satir(birim="AD.")
    sorular, _, _ = incele(*satirlar)
    assert [(q["tur"], q["alan"]) for q in sorular] == [("birim", "dispers tab"), ("birim", "kg")]
    _, alinan, cikan = incele(*satirlar, birimler={"dispers tab": "tablet", "kg": ALMA})
    assert [s["birim"] for s in alinan] == ["tablet", "adet"] and nedenler(cikan) == {"Birimi desteklenmiyor": [3]}


def test_para_birimleri():
    tablo = lambda *p: [(i, satir(para=x)) for i, x in enumerate(p)]
    assert para_birimleri(tablo("TL", "TRY", "₺"), ESLESME, {}) == ["TL"]
    assert para_birimleri(tablo("USD", "USD", "EUR"), ESLESME, {}) == ["$", "€"]


# --- ürün ---
def urunler(*satirlar, eslesme=ESLESME, sabit=None):
    return urunlere_ayir(incele(*satirlar, eslesme=eslesme, sabit=sabit)[1])


def test_kod_varsa_kodla_yoksa_ad_ve_birimle_eslesir():
    u, _ = urunler(satir(), satir(ad="Boru 1/2", kalem=2), satir(kalem=3), satir(kod=None, ad="Vana"), satir(kod=None, ad="Vana "),
                   satir(kod=None, ad="Vanа X"), satir(kod=10234.0, ad="Dirsek"))
    assert [(x["ad"], x["kod"]) for x in u][0] == ("Boru", "K1") and u[-1]["kod"] == "10234"
    assert len(u) == 4   # Vana ve boşluklu hali aynı, benzer adlı olan ayrı


def test_kutudaki_adet_yaziyorsa_adet_fiyati_yazmiyorsa_kutu():
    e = {**ESLESME, "kutu_adedi": 11}
    u, s = urunler([*satir(birim="kutu", miktar=3, fiyat=50), 25], [*satir(birim="kutu", miktar=3, fiyat=50), None], eslesme=e)
    assert [(x["kod"], x["birim"], x["kutu_adetleri"]) for x in u] == [("K1 (adet)", "adet", "25"), ("K1 (kutu)", "kutu", "")]
    assert (s[0]["miktar"], s[0]["fiyat"], s[0]["kutu_miktari"], s[0]["kutu_fiyati"]) == (75, 2, 3, 50)
    assert (s[1]["miktar"], s[1]["fiyat"], s[1]["adet"]) == (3, 50, 1)


# --- deneme dosyası canlı veri olarak kullanılamaz ---
def test_uygulama_kodu_deneme_dosyasinin_yolunu_bilmez():
    kok = Path(__file__).resolve().parents[2]
    for dosya in (kok / "tedariq").rglob("*"):
        if dosya.suffix in (".py", ".js", ".html", ".css"):
            metin = dosya.read_text(encoding="utf-8")
            assert "ornek_sirket" not in metin and "veri/ornek" not in metin and '"ornek" /' not in metin, dosya
