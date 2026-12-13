"""SQLite okuma ve yazma. Stok kayıtları sipariş verisinden ayrı dosyadadır."""
import pytest

from tedariq.veri import depo

URUN = {"kod": "k1", "grup": "Verem", "ad": "Isoniazid", "doz": "300mg | tab", "birim": "tablet", "kutu": "",
        "kutu_adetleri": "28;672"}
SIPARIS = {"kayit_no": 5, "siparis_no": "S", "urun_kod": "k1", "firma": "F", "araci": "A", "ulke": "U",
           "navlun": "Unknown", "miktar": 280, "fiyat": 0.1, "kutu": "Blister - 28", "adet": 28,
           "kutu_miktari": 10, "kutu_fiyati": 2.8, "siparis": "2020-01-01", "planlanan": "2020-02-01",
           "gerceklesen": "2020-02-02"}


@pytest.fixture
def siparis_db(tmp_path):
    yol = tmp_path / "s.db"
    depo.siparis_db_yaz([URUN], [SIPARIS], yol)
    return yol


def test_urun_ve_siparis_geri_okunur(siparis_db):
    urun, = depo.urunleri_getir(siparis_db)
    assert urun.kutu_adetleri == [28, 672]
    assert depo.siparisleri_getir("k1", siparis_db) == [SIPARIS]
    assert depo.siparisleri_getir("yok", siparis_db) == []


def test_veri_hazir_degilse_anlasilir_hata(tmp_path):
    with pytest.raises(depo.VeriHazirDegil):
        depo.urunleri_getir(tmp_path / "yok.db")


def test_stok_yaz_guncelle_sil(tmp_path):
    yol = tmp_path / "k.db"
    assert depo.stok_listesi(yol) == []
    depo.stok_yaz("k1", 200, 50, "kutu", 672, yol)
    depo.stok_yaz("k1", 10, 50, "tablet", None, yol)
    beklenen = {"urun_kod": "k1", "miktar": 10, "en_az": 50, "birim": "tablet", "kutu_adedi": None, "hedef": None}
    assert depo.stok_listesi(yol) == [beklenen]
    assert depo.stok_getir("k1", yol) == beklenen
    assert depo.stok_sil("k1", yol) is True
    assert depo.stok_sil("k1", yol) is False
    assert depo.stok_getir("k1", yol) is None


def test_veri_yeniden_hazirlaninca_stok_silinmez(tmp_path, siparis_db):
    yol = tmp_path / "k.db"
    depo.stok_yaz("k1", 1, 0, "tablet", None, yol)
    depo.siparis_db_yaz([URUN], [SIPARIS], siparis_db)
    assert len(depo.stok_listesi(yol)) == 1
