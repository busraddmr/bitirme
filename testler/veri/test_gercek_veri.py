"""Asıl Global Fund dosyasıyla PROJE.md'deki sayıların tuttuğunu denetler (dosya yoksa atlanır)."""
from collections import Counter

import pytest

from tedariq.veri.hazirla import HAM, KATALOG, hazirla
from tedariq.veri.urunler import karsilastirilabilir

pytestmark = pytest.mark.skipif(not HAM.exists(), reason="ham veri bu bilgisayarda yok")


@pytest.fixture(scope="module")
def sonuc(tmp_path_factory):
    klasor = tmp_path_factory.mktemp("veri")
    return hazirla(HAM, klasor / "t.db", klasor / "katalog.csv"), klasor


def test_siparis_ve_urun_sayilari(sonuc):
    (siparisler, urunler, _, _), _ = sonuc
    assert len(siparisler) == 41688 and len(urunler) == 310
    assert len({s["firma"] for s in siparisler}) == 76
    assert Counter(s["grup"] for s in siparisler) == {"HIV": 20496, "Verem": 14987, "Sıtma": 6205}


def test_karsilastirma_sayilari(sonuc):
    (siparisler, urunler, _, _), _ = sonuc
    assert sum(u["firma_sayisi"] == 1 for u in urunler) == 175
    assert len(karsilastirilabilir(siparisler)) == 104
    tekli = {u["kod"] for u in urunler if u["birim"] != "kutu"}
    assert len(tekli) == 174
    assert sum(s["urun_kod"] in tekli for s in siparisler) == 35842


def test_cikan_ve_kalan_toplami_asil_sayiya_esit(sonuc):
    (siparisler, _, asil, cikan), _ = sonuc
    assert asil == len(siparisler) + sum(cikan.values())


def test_katalog_degismedi(sonuc):
    _, klasor = sonuc
    assert (klasor / "katalog.csv").read_bytes() == KATALOG.read_bytes()
