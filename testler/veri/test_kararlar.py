"""Karar kaydı, ayar ve eski stok dosyasının güncellenmesi."""
import sqlite3
from contextlib import closing

from tedariq.veri import depo, kararlar


def test_karar_yazilir_ve_okunur(tmp_path):
    yol = tmp_path / "k.db"
    kayit = {"tarih": "2026-12-13", "urun_kod": "u", "durum": "Onaylandı", "onerilen": "A", "secilen": "A",
             "neden": "", "stok_miktari": 3, "ayrinti": {"firma": "Şişli"}}
    assert [kararlar.karar_yaz(kayit, yol), kararlar.karar_yaz(kayit, yol)] == [1, 2]
    liste = kararlar.kararlari_getir(yol)
    assert [k["no"] for k in liste] == [2, 1] and liste[0]["ayrinti"] == {"firma": "Şişli"}


def test_ayar(tmp_path):
    yol = tmp_path / "k.db"
    assert kararlar.ayar_getir("ulke", yol) is None
    kararlar.ayar_yaz("ulke", "Kenya", yol)
    assert kararlar.ayar_getir("ulke", yol) == "Kenya"
    kararlar.ayar_yaz("ulke", None, yol)
    assert kararlar.ayar_getir("ulke", yol) is None


def test_eski_stok_listesi_korunur(tmp_path):
    yol = tmp_path / "k.db"
    with closing(sqlite3.connect(yol)) as bag:
        bag.execute("CREATE TABLE stok (urun_kod TEXT PRIMARY KEY, miktar INTEGER, en_az INTEGER, birim TEXT, kutu_adedi INTEGER)")
        bag.execute("INSERT INTO stok VALUES ('u', 5, 2, 'kutu', 28)")
        bag.commit()
    assert depo.stok_listesi(yol) == [{"urun_kod": "u", "miktar": 5, "en_az": 2, "birim": "kutu", "kutu_adedi": 28,
                                      "hedef": None}]
