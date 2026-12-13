"""Aşama 2: ürün eşleştirme. Görevdeki örnekler üçüncü yöntemle (sözlük + TF-IDF) geçmelidir.

Bu örnekler geliştirme testidir; başarı ölçümüne (olc.py) katılmaz.
"""
import pytest

from tedariq.dil.eslestir import Eslestirici
from tedariq.dil.katalog import katalogu_oku

URUNLER = katalogu_oku()
SOZLUK = Eslestirici(URUNLER, "sozluk")


def kodlar(eslesme):
    return [a.urun.kod for a in eslesme.adaylar]


# --- Görev dosyasındaki örnekler -------------------------------------------

def test_izoniazid_300_bulundu():
    e = SOZLUK.eslestir("izoniazid 300 mg")
    assert e.durum == "bulundu"
    assert e.secilen.kod == "140a2e170a"


def test_izoniazid_300_672lik_kutu_bulundu():
    e = SOZLUK.eslestir("izoniazid 300 mg", kutu_ici_adet=672)
    assert e.durum == "bulundu"
    assert e.secilen.kod == "140a2e170a"


def test_izoniazid_300_28lik_kutu_emin_degil():
    e = SOZLUK.eslestir("izoniazid 300 mg", kutu_ici_adet=28)
    assert e.durum == "emin_degil"
    assert e.secilen is None
    assert {"140a2e170a", "68dca6e470"} <= set(kodlar(e))


def test_izoniazid_100_normal_ve_suda_dagilan_emin_degil():
    e = SOZLUK.eslestir("izoniazid 100 mg")
    assert e.durum == "emin_degil"
    dozlar = {a.urun.doz for a in e.adaylar}
    assert dozlar == {"100mg | tab", "100mg | dispers tab"}
    assert all(a.urun.birim == "tablet" for a in e.adaylar)  # kural 5: kutu kayıtları yok


def test_etambutol_dozsuz_emin_degil():
    e = SOZLUK.eslestir("etambutol")
    assert e.durum == "emin_degil"
    assert 1 <= len(e.adaylar) <= 3
    assert all(a.urun.ad == "Ethambutol" for a in e.adaylar)


def test_nitril_eldiven_bulunamadi():
    e = SOZLUK.eslestir("nitril eldiven")
    assert e.durum == "bulunamadi"
    assert e.secilen is None and e.adaylar == []


def test_yazim_hatasi_izoniasit():
    e = SOZLUK.eslestir("izoniasit 300 mg")
    assert e.durum in ("bulundu", "emin_degil")
    assert e.secilen is None or e.secilen.kod == "140a2e170a"
    assert "140a2e170a" in kodlar(e)


# --- Karar kuralları ---------------------------------------------------------

def test_tekli_birlesik_karistirilmaz():
    # Kural 2: "izoniazid" yazana Isoniazid+Rifampicin kesin sonuç olarak verilmez.
    e = SOZLUK.eslestir("izoniazid")
    assert e.durum == "emin_degil"
    assert all(a.urun.ad == "Isoniazid" for a in e.adaylar)
    # Isoniazid+Rifampicin 150+150 mg var; tek Isoniazid'in 150 mg'ı yok: birleşik seçilmez.
    e = SOZLUK.eslestir("izoniazid 150 mg")
    assert e.durum == "bulunamadi"


def test_birlesik_ilac_iki_etkenle_bulunur():
    e = SOZLUK.eslestir("izoniazid rifampisin 75/150 mg")
    assert all(a.urun.ad.startswith("Isoniazid+Rifampicin") for a in e.adaylar)
    assert e.durum == "bulundu"
    assert e.secilen.doz == "75mg+150mg | tab"


def test_yalniz_birlesikte_olan_etken_emin_degil():
    # Amoksisilin katalogda yalnızca klavulanatla birlikte var: kesin verilmez, aday gösterilir.
    e = SOZLUK.eslestir("amoksisilin 500 mg")
    assert e.durum == "emin_degil"
    assert all(a.urun.ad.startswith("Amoxicillin+Clavulanate") for a in e.adaylar)


def test_katalogda_olmayan_doz_en_yakin_secilmez():
    # Kural 4: Isoniazid 250 mg yok; 300 mg seçilmez.
    e = SOZLUK.eslestir("izoniazid 250 mg")
    assert e.durum == "bulunamadi"
    assert "300mg" in e.gerekce


def test_kutu_birimli_uründe_kutu_yazilmazsa_emin_degil():
    # Kural 3: Nevirapin şurubu 10, 100, 240 ml şişelerde var.
    e = SOZLUK.eslestir("nevirapin şurup 10 mg/ml")
    assert e.durum == "emin_degil"
    assert len(e.adaylar) == 3


def test_kutu_birimli_uründe_kutu_yazilinca_bulundu():
    e = SOZLUK.eslestir("nevirapin şurup 10 mg/ml 240 ml")
    assert e.durum == "bulundu"
    assert e.secilen.kutu == "Bottle of 240 ml"


def test_ayrik_kutu_yazilmadan_aday_olmaz():
    # Kural 5: Ethambutol 400 mg'ın Blister-28 kaydı yalnızca 28'lik kutu yazılınca aday olur.
    e = SOZLUK.eslestir("etambutol 400 mg")
    assert e.durum == "bulundu"
    assert e.secilen.birim == "tablet"


def test_suda_dagilan_bicim_secilir():
    e = SOZLUK.eslestir("izoniazid 100 mg suda dağılan")
    assert e.durum == "bulundu"
    assert e.secilen.doz == "100mg | dispers tab"


def test_olmayan_bicim_bulunamadi():
    e = SOZLUK.eslestir("izoniazid 300 mg şurup")
    assert e.durum == "bulunamadi"


def test_halk_arasindaki_ad():
    e = SOZLUK.eslestir("dörtlü verem ilacı")
    assert e.durum in ("bulundu", "emin_degil")
    assert all(a.urun.ad.startswith("Ethambutol+Isoniazid+Pyrazinamide+Rifampicin")
               for a in e.adaylar)


def test_kisaltma_ile():
    e = SOZLUK.eslestir("3TC 150 mg")
    assert e.durum == "bulundu"
    assert e.secilen.ad == "Lamivudine (3TC)"


def test_ingilizce_ad_ve_buyuk_harf():
    e = SOZLUK.eslestir("ISONIAZID 300MG")
    assert e.durum == "bulundu" and e.secilen.kod == "140a2e170a"


@pytest.mark.parametrize("metin", [None, "", "300 mg", "!!!"])
def test_ad_yoksa_bulunamadi(metin):
    assert SOZLUK.eslestir(metin).durum == "bulunamadi"


# --- Üç yöntem aynı arayüzle -------------------------------------------------

@pytest.mark.parametrize("yontem", ["kelime", "tfidf", "sozluk"])
def test_uc_yontem_ayni_arayuz(yontem):
    e = Eslestirici(URUNLER, yontem)
    assert e.eslestir("isoniazid 300 mg").secilen.kod == "140a2e170a"
    assert e.eslestir("nitril eldiven").durum == "bulunamadi"
    assert len(e.eslestir("ethambutol").adaylar) <= 3


# --- İlk deneme ölçümünde bulunan hatalar (14.12.2026) ------------------------

def test_katalogda_karsiligi_olmayan_kelime_puani_dusurmez():
    e = SOZLUK.eslestir("klofazimin 100 mg kapsül gönderelim")
    assert e.durum == "bulundu"
    assert e.secilen.ad == "Clofazimine" and e.secilen.birim == "kapsül"
    assert "gonderelim" in e.gerekce  # ürün adı sayılmayan kelime gerekçede gösterilir


def test_kesme_isaretli_ek_eslestirmeyi_bozmaz():
    e = SOZLUK.eslestir("bedakilin 20 mg'lık")
    assert e.durum == "bulundu" and e.secilen.ad == "Bedaquiline"


def test_baska_ilaca_benzeyen_fazla_kelime_hala_sayilir():
    # Kural 2 korunmalı: "rifampisin" katalogda var; yalnız Isoniazid kesin verilmez.
    e = SOZLUK.eslestir("izoniazid rifampisin 300 mg")
    assert not (e.durum == "bulundu" and e.secilen.ad == "Isoniazid")


def test_ekli_doz_birimi_eslestirmede_okunur():
    e = SOZLUK.eslestir("levofloksasin 250 miligramlık")
    assert e.durum == "bulundu" and e.secilen.doz == "250mg | tab"
