"""Puan, sıralama ve sınır durumları. Firmalar test için yazıldı."""
from copy import deepcopy

import pytest

from tedariq.karar.karsilastir import firma_ozetleri, karsilastir, varsayilan_agirlik


def siparisler(firma, n, fiyat=1.0, gun=10, gec=0, baslangic=0):
    return [{"kayit_no": baslangic + i, "firma": firma, "fiyat": fiyat, "adet": 60, "siparis": "2026-01-01",
             "planlanan": f"2026-01-{1 + gun:02d}" if i >= gec else "2026-01-02",
             "gerceklesen": f"2026-01-{1 + gun:02d}"} for i in range(n)]


def test_ozet_elle_hesapla_ayni():
    ozet, = firma_ozetleri(siparisler("A", 4, 2.0, 10, gec=1))
    assert (ozet["fiyat"], ozet["gun"], ozet["zamaninda"], ozet["oran"]) == (2.0, 10, 3, 0.75)
    assert ozet["kutu_boylari"] == [60]


def test_puan_elle_hesapla_ayni():
    sirali, _ = karsilastir(siparisler("A", 5, 1.0, 20) + siparisler("B", 5, 2.0, 10), varsayilan_agirlik())
    # A: 0,4×1 + 0,3×(10/20) + 0,3×1 = 0,85.  B: 0,4×(1/2) + 0,3×1 + 0,3×1 = 0,80
    assert [(f["firma"], round(f["puan"], 6)) for f in sirali] == [("A", 85.0), ("B", 80.0)]


def test_bes_siparisten_azi_siralanmaz():
    sirali, az = karsilastir(siparisler("A", 5) + siparisler("B", 4, 0.1), varsayilan_agirlik())
    assert [f["firma"] for f in sirali] == ["A"] and [f["firma"] for f in az] == ["B"]
    assert "puan" not in az[0]


def test_siparis_yoksa_bos_sonuc():
    assert karsilastir([], varsayilan_agirlik()) == ([], [])


def test_hic_zamaninda_teslim_yoksa_bolme_hatasi_olmaz():
    sirali, _ = karsilastir(siparisler("A", 5, gec=5), varsayilan_agirlik())
    assert sirali[0]["puan"] == pytest.approx(70)


@pytest.mark.parametrize("agirlik", [
    {"fiyat": 0, "sure": 0, "teslim": 0}, {"fiyat": -1, "sure": 1, "teslim": 1}])
def test_gecersiz_agirlik_anlasilir_hata(agirlik):
    with pytest.raises(ValueError, match="ağırlı"):
        karsilastir(siparisler("A", 5), agirlik)


def test_ayni_girdi_ayni_sonuc_ve_girdi_degismez():
    veri = siparisler("B", 6) + siparisler("A", 6)
    kopya = deepcopy(veri)
    ilk = karsilastir(veri, varsayilan_agirlik())
    assert ilk == karsilastir(veri, varsayilan_agirlik()) == karsilastir(veri[::-1], varsayilan_agirlik())
    assert veri == kopya
    assert [f["firma"] for f in ilk[0]] == ["A", "B"]   # eşit puanda alfabetik sıra
