"""Aşama 4: web'in çağırdığı tek fonksiyon, talebi_yorumla.

Bu örnekler geliştirme testidir; başarı ölçümüne (olc.py) katılmaz.
"""
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

from tedariq.dil.katalog import katalogu_oku
from tedariq.dil.servis import talebi_yorumla
from tedariq.ortak.modeller import TalepYorumu, Urun

URUNLER = katalogu_oku()
BUGUN = date(2026, 12, 13)
KOK = Path(__file__).resolve().parents[2]


def test_acik_talep():
    y = talebi_yorumla("1.000 kutu izoniazid 300 mg lazım, 1 Haziran 2027'ye kadar", URUNLER, BUGUN)
    assert isinstance(y, TalepYorumu)
    assert y.talep.miktar == 1000 and y.talep.birim == "kutu"
    assert y.talep.son_tarih == date(2027, 6, 1)
    assert y.talep.eksik_alanlar == []
    assert y.eslesme.durum == "bulundu"
    assert y.eslesme.secilen.kod == "140a2e170a"


def test_eksik_talep():
    y = talebi_yorumla("izoniazid 300 mg lazım", URUNLER, BUGUN)
    assert y.eslesme.durum == "bulundu"
    assert y.talep.eksik_alanlar == ["miktar", "birim", "son_tarih"]


def test_belirsiz_talep_urun_secilmez():
    y = talebi_yorumla("500 kutu etambutol lazım", URUNLER, BUGUN)
    assert y.eslesme.durum == "emin_degil"
    assert y.eslesme.secilen is None
    assert 1 <= len(y.eslesme.adaylar) <= 3


def test_listede_olmayan_urun():
    y = talebi_yorumla("200 kutu nitril eldiven lazım", URUNLER, BUGUN)
    assert y.eslesme.durum == "bulunamadi"
    assert y.eslesme.secilen is None
    assert y.talep.miktar == 200  # ürün bulunmasa da miktar bilgisi kaybolmaz


@pytest.mark.parametrize("metin", ["", "   ", "asdf", "???"])
def test_bos_veya_anlamsiz_hata_vermez(metin):
    y = talebi_yorumla(metin, URUNLER, BUGUN)
    assert y.eslesme.durum == "bulunamadi"
    assert y.eslesme.secilen is None
    assert "miktar" in y.talep.eksik_alanlar


def test_bos_metinde_urun_eksik():
    y = talebi_yorumla("", URUNLER, BUGUN)
    assert y.talep.eksik_alanlar == ["urun", "miktar", "birim", "son_tarih"]


def test_birden_fazla_urun_emin_degil_aday_yok():
    y = talebi_yorumla("500 kutu izoniazid 300 mg ve 200 kutu etambutol 400 mg", URUNLER, BUGUN)
    assert y.eslesme.durum == "emin_degil"
    assert y.eslesme.adaylar == []
    assert y.eslesme.secilen is None


def test_stok_talep_sanilmaz():
    y = talebi_yorumla("izoniazid 300 mg, elimizde 200 kutu var", URUNLER, BUGUN)
    assert y.talep.miktar is None


def test_kutu_ici_adet_eslestirmeye_gider():
    y = talebi_yorumla("40 kutu izoniazid 300 mg 28 tabletlik kutu", URUNLER, BUGUN)
    assert y.talep.kutu_ici_adet == 28
    assert y.eslesme.durum == "emin_degil"
    assert "68dca6e470" in [a.urun.kod for a in y.eslesme.adaylar]


def test_deneme_komutu():
    ortam = {**os.environ, "PYTHONPATH": str(KOK), "PYTHONIOENCODING": "utf-8"}
    sonuc = subprocess.run(
        [sys.executable, "-m", "tedariq.dil.servis", "1.000 kutu izoniazid 300 mg lazım",
         "--bugun", "2026-12-13"],
        cwd=KOK, env=ortam, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert sonuc.returncode == 0, sonuc.stderr
    assert "140a2e170a" in sonuc.stdout
    assert "bulundu" in sonuc.stdout


# --- şirketin yüklediği, ilaç olmayan katalog ---
def _sirket(*adlar):
    return [Urun(kod=kod, grup="", ad=ad, doz="", birim="adet") for kod, ad in adlar]


@pytest.mark.parametrize("adlar", [[("K1", "Rulman 6205")], [("1", "6204")], []])
def test_ilac_disi_katalog_cokmez(adlar):
    assert talebi_yorumla("20 adet rulman lazım", _sirket(*adlar), BUGUN).eslesme.durum != "bulundu"


def test_yuklenen_katalogda_benzer_ad_sorulur_kod_kesindir():
    urunler = _sirket(("RLM-05", "Rulman 6205"), ("HDY-46", "Hidrolik Yağ"))
    y = talebi_yorumla("Rulman 6204 için 20 adet alalım", urunler, BUGUN)
    assert y.eslesme.durum == "emin_degil" and y.eslesme.adaylar[0].urun.kod == "RLM-05" and y.talep.miktar == 20
    y = talebi_yorumla("20 adet rlm-05 lazım.", urunler, BUGUN)
    assert y.eslesme.durum == "bulundu" and y.eslesme.secilen.kod == "RLM-05"
    assert talebi_yorumla("10 adet projektör lazım", urunler, BUGUN).eslesme.durum == "bulunamadi"
