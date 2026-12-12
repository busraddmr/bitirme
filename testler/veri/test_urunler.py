"""Siparişin ürüne bağlanması ve birim fiyat."""
from tedariq.veri.urunler import sayma_birimi, urunlere_ayir, yazidaki_adet


def siparis(no, kutu, adet, fiyat, doz="300mg | tab"):
    return {"kayit_no": no, "kategori": "Anti-TB medicine", "grup": "Verem", "ad": "Isoniazid", "doz": doz,
            "kutu": kutu, "firma": "F", "kutu_adedi": float(adet), "kutu_miktari": 10.0,
            "kutu_fiyati": float(fiyat), "siparis": "2020-01-01"}


def test_sayma_birimi():
    assert sayma_birimi("300mg | tab") == "tablet"
    assert sayma_birimi("300mg | caps") == "kapsül"
    assert sayma_birimi("20mg/ml | oral liquid") is None
    assert sayma_birimi("1+1 | Co-Blister tab") is None


def test_kutu_yazisindaki_adet():
    assert yazidaki_adet("Bottle - 60") == 60
    assert yazidaki_adet("Bottle of 240 ml") is None


def test_farkli_kutular_tek_urun_ve_tablet_fiyati():
    a, b = urunlere_ayir([siparis(1, "Bottle - 60", 60, 6), siparis(2, "Bottle - 30", 30, 3)])
    assert a["urun_kod"] == b["urun_kod"]
    assert (a["birim"], a["fiyat"], a["miktar"]) == ("tablet", 0.1, 600)


def test_fiyati_uc_kattan_fazla_farkli_kutu_ayri_kalir():
    a, _, c = urunlere_ayir([siparis(1, "Bottle - 60", 60, 6), siparis(2, "Bottle - 60", 60, 6),
                             siparis(3, "Bottle - 30", 30, 90)])
    assert a["urun_kod"] != c["urun_kod"]
    assert (c["birim"], c["fiyat"]) == ("kutu", 90)


def test_kutu_yazisi_adetle_uyusmazsa_birlestirilmez():
    assert urunlere_ayir([siparis(1, "Bottle - 60", 30, 6)])[0]["birim"] == "kutu"
