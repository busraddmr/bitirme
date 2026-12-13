"""Elle hesaplanmış ihtiyaç ve birim örnekleri."""
import pytest

from tedariq.karar.ihtiyac import BirimCevrilemez, birime_cevir, kutu_sayisi, net_ihtiyac


@pytest.mark.parametrize("talep, stok, sonuc", [(100, 40, 60), (1000, 1200, 0), (1000, 200, 800), (5, 5, 0)])
def test_net_ihtiyac(talep, stok, sonuc):
    assert net_ihtiyac(talep, stok) == sonuc


def test_negatif_sayi_kabul_edilmez():
    with pytest.raises(ValueError):
        net_ihtiyac(-1, 0)


def test_kutu_tablete_cevrilir():
    assert birime_cevir(800, "kutu", "tablet", 672) == 537600
    assert birime_cevir(50, "tablet", "tablet") == 50
    assert birime_cevir(50, "kutu", "kutu") == 50


@pytest.mark.parametrize("birim, urun_birimi, adet", [
    ("kutu", "tablet", None), ("kutu", "tablet", 0), ("flakon", "kutu", 10), ("tablet", "kapsül", 10)])
def test_bilinmeyen_cevrim_tahmin_edilmez(birim, urun_birimi, adet):
    with pytest.raises(BirimCevrilemez):
        birime_cevir(10, birim, urun_birimi, adet)


def test_kutu_yukari_yuvarlanir():
    assert kutu_sayisi(1000, 672) == 2
    assert kutu_sayisi(1344, 672) == 2
    assert kutu_sayisi(0, 672) == 0
