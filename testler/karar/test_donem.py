"""Karşılaştırmada hangi dönemin siparişleri kullanılır? Firmalar test için yazıldı."""
from datetime import date

from tedariq.karar.donem import donem_sec

BUGUN = date(2026, 12, 13)
YENI, ESKI = "2026-01-01", "2020-01-01"


def liste(firma, n, tarih):
    return [{"firma": firma, "siparis": tarih}] * n


def test_son_uc_yil_yetiyorsa_eskiler_disarida():
    yeni = liste("A", 5, YENI) + liste("B", 5, YENI)
    assert donem_sec(yeni + liste("A", 50, ESKI), BUGUN) == (yeni, "2023-12-14")


def test_son_uc_yilda_iki_firma_yoksa_tum_kayitlar():
    hepsi = liste("A", 5, YENI) + liste("B", 4, YENI) + liste("B", 5, ESKI)
    assert donem_sec(hepsi, BUGUN) == (hepsi, None)


def test_urunun_tek_firmasi_varsa_yeni_kayitlari_yeter():
    yeni = liste("A", 5, YENI)
    assert donem_sec(yeni + liste("A", 9, ESKI), BUGUN) == (yeni, "2023-12-14")


def test_sinir_gunu_icerde_bir_onceki_gun_disarida():
    icerde = liste("A", 5, "2023-12-14")
    assert donem_sec(icerde + liste("A", 5, "2023-12-13"), BUGUN)[0] == icerde


def test_az_ya_da_hic_kayit():
    assert donem_sec([], BUGUN) == ([], None)
    az = liste("A", 2, YENI)
    assert donem_sec(az, BUGUN) == (az, None)
