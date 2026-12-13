"""Aşama 1: dil modeli olmadan, kurallarla bilgi çıkarma.

Bu örnekler geliştirme testidir; başarı ölçümüne (olc.py) katılmaz.
"""
from datetime import date

import pytest

from tedariq.dil.cikar_kural import BIRDEN_FAZLA_URUN, cikar

BUGUN = date(2026, 12, 13)  # pazar; görev dosyasındaki sabit "bugün"
CARSAMBA = date(2026, 12, 16)


# --- Miktar ---------------------------------------------------------------

@pytest.mark.parametrize("metin, miktar", [
    ("1000 kutu izoniazid 300 mg lazım", 1000),
    ("1.000 kutu izoniazid 300 mg lazım", 1000),
    ("bin kutu izoniazid 300 mg lazım", 1000),
    ("1,5 bin kutu izoniazid 300 mg lazım", 1500),
    ("iki yüz elli kutu izoniazid 300 mg lazım", 250),
    ("izoniazid 300 mg iki bin beş yüz tablet", 2500),
    ("10 bin tablet etambutol 400 mg", 10000),
    ("1.250.000 tablet izoniazid 300 mg", 1250000),
])
def test_miktar_bicimleri(metin, miktar):
    assert cikar(metin, BUGUN).miktar == miktar


def test_belirsiz_miktar_bos_kalir():
    t = cikar("birkaç kutu izoniazid 300 mg lazım", BUGUN)
    assert t.miktar is None
    assert "miktar" in t.eksik_alanlar


def test_kesirli_miktar_kabul_edilmez():
    t = cikar("1,5 kutu izoniazid 300 mg", BUGUN)
    assert t.miktar is None
    assert "miktar" in t.eksik_alanlar
    assert t.uyarilar


def test_birimsiz_rakam_miktar_olur_birim_eksik():
    t = cikar("1000 izoniazid 300 mg lazım", BUGUN)
    assert t.miktar == 1000
    assert t.birim is None
    assert "birim" in t.eksik_alanlar


# --- Birim ----------------------------------------------------------------

@pytest.mark.parametrize("metin, birim", [
    ("500 kutu izoniazid 300 mg", "kutu"),
    ("500 adet izoniazid 300 mg", "adet"),
    ("500 tane izoniazid 300 mg", "adet"),
    ("500 tablet izoniazid 300 mg", "tablet"),
    ("500 kapsül rifampisin 300 mg", "kapsül"),
    ("500 flakon amikasin", "flakon"),
    ("500 şişe lamivudin şurup", "şişe"),
    ("500 paket PAS", "paket"),
    ("20 koli izoniazid 300 mg", "koli"),
])
def test_birim_yazildigi_gibi(metin, birim):
    t = cikar(metin, BUGUN)
    assert t.miktar == 500 or t.miktar == 20
    assert t.birim == birim


# --- Kutudaki adet ----------------------------------------------------------

@pytest.mark.parametrize("metin", [
    "50 kutu izoniazid 300 mg 672 tabletlik kutu",
    "50 kutu izoniazid 300 mg, kutuda 672 tablet",
    "50 kutu izoniazid 300 mg 672'lik kutu",
    "50 kutu izoniazid 300 mg 672lik kutu",
])
def test_kutu_ici_adet(metin):
    t = cikar(metin, BUGUN)
    assert t.kutu_ici_adet == 672
    assert t.miktar == 50
    assert t.birim == "kutu"


# --- Karıştırılmaması gerekenler ------------------------------------------

def test_doz_miktar_sayilmaz():
    t = cikar("izoniazid 300 mg lazım", BUGUN)
    assert t.miktar is None
    assert "miktar" in t.eksik_alanlar


def test_bitisik_doz_miktar_sayilmaz():
    t = cikar("200 kutu izoniazid 300mg", BUGUN)
    assert t.miktar == 200


def test_stok_talep_miktari_sayilmaz():
    t = cikar("1.000 kutu izoniazid 300 mg lazım, elimizde 200 kutu var", BUGUN)
    assert t.miktar == 1000
    assert t.birim == "kutu"
    assert any("stok" in u.lower() for u in t.uyarilar)


def test_stok_once_yazilsa_da_sayilmaz():
    t = cikar("stokta 200 kutu var, 1000 kutu izoniazid 300 mg lazım", BUGUN)
    assert t.miktar == 1000


def test_yalniz_stok_yazilirsa_miktar_eksik():
    t = cikar("izoniazid 300 mg elimizde 200 kutu var", BUGUN)
    assert t.miktar is None
    assert "miktar" in t.eksik_alanlar


def test_kutu_ici_adet_miktar_sayilmaz():
    t = cikar("izoniazid 300 mg 672 tabletlik kutu", BUGUN)
    assert t.miktar is None
    assert t.kutu_ici_adet == 672


def test_birlesik_doz_miktar_sayilmaz():
    t = cikar("100 kutu izoniazid+rifampisin 75/150 mg", BUGUN)
    assert t.miktar == 100


# --- Tarih ----------------------------------------------------------------

@pytest.mark.parametrize("metin, beklenen", [
    ("1 Haziran 2027'ye kadar 100 kutu izoniazid 300 mg", date(2027, 6, 1)),
    ("100 kutu izoniazid 300 mg 01.06.2027", date(2027, 6, 1)),
    ("100 kutu izoniazid 300 mg 1 Haziran'a kadar", date(2027, 6, 1)),
    ("100 kutu izoniazid 300 mg 20 aralık", date(2026, 12, 20)),
    ("100 kutu izoniazid 300 mg 10 aralığa kadar", date(2027, 12, 10)),
    ("100 kutu izoniazid 300 mg cuma gününe kadar", date(2026, 12, 18)),
    ("100 kutu izoniazid 300 mg cumaya kadar", date(2026, 12, 18)),
    ("100 kutu izoniazid 300 mg 2 hafta içinde", date(2026, 12, 27)),
    ("100 kutu izoniazid 300 mg iki hafta içinde", date(2026, 12, 27)),
    ("100 kutu izoniazid 300 mg 10 gün içinde", date(2026, 12, 23)),
    ("100 kutu izoniazid 300 mg ay sonuna kadar", date(2026, 12, 31)),
    ("100 kutu izoniazid 300 mg 2027-06-01", date(2027, 6, 1)),
])
def test_tarih_bicimleri(metin, beklenen):
    t = cikar(metin, BUGUN)
    assert t.son_tarih == beklenen
    assert t.miktar == 100


def test_cuma_carsamba_gunu():
    assert cikar("100 kutu izoniazid 300 mg cumaya kadar", CARSAMBA).son_tarih == date(2026, 12, 18)


def test_haftaya_cuma():
    # GEÇİCİ KARAR: bir sonraki takvim haftasının (pazartesi-pazar) cuması.
    assert cikar("100 kutu izoniazid 300 mg haftaya cuma", CARSAMBA).son_tarih == date(2026, 12, 25)
    assert cikar("100 kutu izoniazid 300 mg haftaya cuma", BUGUN).son_tarih == date(2026, 12, 18)


def test_gelecek_hafta_cuma_alinir_ve_uyarir():
    t = cikar("100 kutu izoniazid 300 mg gelecek hafta", CARSAMBA)
    assert t.son_tarih == date(2026, 12, 25)
    assert any("hafta" in u for u in t.uyarilar)


def test_gecmis_tarih_duzeltilmez_uyarilir():
    t = cikar("100 kutu izoniazid 300 mg 01.06.2025", BUGUN)
    assert t.son_tarih == date(2025, 6, 1)
    assert any("geçmiş" in u for u in t.uyarilar)


def test_gecersiz_tarih_alinmaz():
    t = cikar("100 kutu izoniazid 300 mg 31.02.2027", BUGUN)
    assert t.son_tarih is None
    assert t.uyarilar


def test_tarih_yoksa_eksik():
    t = cikar("100 kutu izoniazid 300 mg", BUGUN)
    assert t.son_tarih is None
    assert "son_tarih" in t.eksik_alanlar


def test_tarih_sayilari_miktar_sayilmaz():
    t = cikar("izoniazid 300 mg 2 hafta içinde", BUGUN)
    assert t.miktar is None


# --- Birden fazla ürün ------------------------------------------------------

@pytest.mark.parametrize("metin", [
    "500 kutu izoniazid 300 mg ve 200 kutu etambutol 400 mg lazım",
    "izoniazid ve etambutol lazım",
])
def test_birden_fazla_urun(metin):
    t = cikar(metin, BUGUN)
    assert t.urun_metni is None
    assert t.miktar is None
    assert "urun" in t.eksik_alanlar and "miktar" in t.eksik_alanlar
    assert "Birden fazla ürün yazdınız. Her ürün için ayrı talep girin." in t.uyarilar


# --- Ürün metni ve eksikler -------------------------------------------------

def test_urun_metni_doz_icerir_dolgu_icermez():
    t = cikar("1.000 kutu izoniazid 300 mg lazım", BUGUN)
    assert t.urun_metni == "izoniazid 300 mg"


def test_urun_metni_turkce_buyuk_harf():
    t = cikar("100 kutu İZONİAZİD 300 MG", BUGUN)
    assert t.urun_metni == "izoniazid 300 mg"


def test_tam_talep():
    t = cikar("1.000 kutu izoniazid 300 mg lazım, 1 Haziran 2027'ye kadar", BUGUN)
    assert (t.urun_metni, t.miktar, t.birim, t.son_tarih) == (
        "izoniazid 300 mg", 1000, "kutu", date(2027, 6, 1))
    assert t.eksik_alanlar == []
    assert t.ham_metin == "1.000 kutu izoniazid 300 mg lazım, 1 Haziran 2027'ye kadar"


@pytest.mark.parametrize("metin", ["", "   ", "asdf qwer", "!!!"])
def test_bos_veya_anlamsiz_hata_vermez(metin):
    t = cikar(metin, BUGUN)
    assert t.miktar is None
    assert "miktar" in t.eksik_alanlar


def test_bos_metinde_tum_alanlar_eksik():
    t = cikar("", BUGUN)
    assert t.eksik_alanlar == ["urun", "miktar", "birim", "son_tarih"]


def test_ayni_girdi_ayni_sonuc():
    a = cikar("100 kutu izoniazid 300 mg cumaya kadar", BUGUN)
    b = cikar("100 kutu izoniazid 300 mg cumaya kadar", BUGUN)
    assert a == b


def test_rakamli_kisaltma_bolunmez():
    # "3TC" lamivudinin kısaltmasıdır; "3" miktar ya da ayrı sayı sanılmamalı.
    t = cikar("300 kutu lamivudin 3TC 150 mg", BUGUN)
    assert t.urun_metni == "lamivudin 3tc 150 mg"
    assert t.miktar == 300


# --- İlk deneme ölçümünde bulunan hatalar (14.12.2026) ------------------------

def test_kesme_isaretli_ek_urun_metnine_karismaz():
    t = cikar("Rifampisin 300 mg'lık kapsülden 40 kutu", BUGUN)
    assert t.urun_metni == "rifampisin 300 mg kapsülden"
    assert cikar("3TC'den 50 kutu", BUGUN).urun_metni == "3tc"


def test_virgulden_sonraki_fiil_ikinci_urun_sayilmaz():
    t = cikar("Pirazinamid 500 mg 300 kutu, yılbaşından önce gelsin", BUGUN)
    # "yılbaşından" listede olmayan bir kelime; ürün metninde kalır, eşleştirmede yok sayılır.
    assert t.urun_metni.startswith("pirazinamid 500 mg")
    assert t.miktar == 300
    assert BIRDEN_FAZLA_URUN not in t.uyarilar


def test_sayisiz_stok_kelimesi_urun_metnine_karismaz():
    t = cikar("Rifabutin 150 mg 70 kutu, ay sonuna kadar elimizde olsun", BUGUN)
    assert t.urun_metni == "rifabutin 150 mg"


def test_ve_ile_ayrilan_iki_urun_hala_yakalanir():
    t = cikar("klofazimin ile linezolid lazım", BUGUN)
    assert BIRDEN_FAZLA_URUN in t.uyarilar


# --- İkinci deneme ölçümünde bulunan hatalar (14.12.2026) ----------------------

@pytest.mark.parametrize("metin", [
    "Levofloksasin 250 miligramlık tablet 30 kutu",
    "Levofloksasin 250 mg'lık tablet 30 kutu",
    "Levofloksasin 250 miligram tablet 30 kutu",
])
def test_ekli_doz_birimi_doz_sayilir(metin):
    t = cikar(metin, BUGUN)
    assert t.miktar == 30 and t.birim == "kutu"
    assert "250" in t.urun_metni


@pytest.mark.parametrize("metin, beklenen", [
    ("30 kutu levofloksasin 250 mg, şubatın 5'ine kadar", date(2027, 2, 5)),
    ("30 kutu levofloksasin 250 mg mart 3'üne kadar", date(2027, 3, 3)),
    ("30 kutu levofloksasin 250 mg aralığın 28'i", date(2026, 12, 28)),
    ("30 kutu levofloksasin 250 mg aralığın 1'ine kadar", date(2027, 12, 1)),
])
def test_ayin_gunu_kalibi(metin, beklenen):
    t = cikar(metin, BUGUN)
    assert t.son_tarih == beklenen
    assert t.miktar == 30
