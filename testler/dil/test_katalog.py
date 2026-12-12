"""Aşama 0: katalog dosyası ürün listesi olarak okunur."""
from tedariq.dil.katalog import katalogu_oku
from tedariq.ortak.modeller import Urun


def test_310_urun_okunur():
    urunler = katalogu_oku()
    assert len(urunler) == 310
    assert all(isinstance(u, Urun) for u in urunler)


def test_kodlar_tekil():
    urunler = katalogu_oku()
    assert len({u.kod for u in urunler}) == 310


def test_tablet_urununde_kutu_adetleri_liste():
    urunler = {u.kod: u for u in katalogu_oku()}
    izoniazid = urunler["140a2e170a"]
    assert izoniazid.ad == "Isoniazid"
    assert izoniazid.birim == "tablet"
    assert izoniazid.kutu == ""
    assert izoniazid.kutu_adetleri == [10, 672, 1000]


def test_kutu_urununde_kutu_dolu_adet_bos():
    urunler = {u.kod: u for u in katalogu_oku()}
    u = urunler["68dca6e470"]
    assert u.birim == "kutu"
    assert u.kutu == "Blister-28"
    assert u.kutu_adetleri == []
