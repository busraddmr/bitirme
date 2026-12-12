"""Elle doğrulanmış gerçek örnek: dörtlü verem ilacı, yalnızca 2019 ve sonrası."""
import pytest

from tedariq.karar.karsilastir import karsilastir
from tedariq.veri import depo

pytestmark = pytest.mark.skipif(not depo.SIPARIS_DB.exists(), reason="sipariş verisi bu bilgisayarda yok")


def sirala(fiyat, sure, teslim):
    liste = [s for s in depo.siparisleri_getir("b29a32ee06") if s["siparis"] >= "2019-01-01"]
    sirali, _ = karsilastir(liste, {"fiyat": fiyat, "sure": sure, "teslim": teslim})
    return [(f["firma"].split()[0], round(f["puan"], 1)) for f in sirali]


def test_varsayilan_agirlik():
    assert sirala(40, 30, 30)[:4] == [("Svizera", 91.7), ("Micro", 90.4), ("Macleods", 89.9), ("Lupin", 89.3)]


def test_fiyat_agirlikli():
    assert sirala(70, 10, 20)[0] == ("Macleods", 96.0)
