"""Kullanıcının kararları ve teslim ülkesi ayarı (kullanici.db). Karar kaydı sonradan değiştirilemez."""
import json
import sqlite3
from contextlib import closing

from tedariq.veri.depo import KULLANICI_DB

SEMA = """
    CREATE TABLE IF NOT EXISTS karar (no INTEGER PRIMARY KEY AUTOINCREMENT, tarih TEXT NOT NULL,
        urun_kod TEXT NOT NULL, durum TEXT NOT NULL, onerilen TEXT, secilen TEXT, neden TEXT NOT NULL,
        stok_miktari INTEGER, ayrinti TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS ayar (ad TEXT PRIMARY KEY, deger TEXT NOT NULL);
"""
ALANLAR = ("tarih", "urun_kod", "durum", "onerilen", "secilen", "neden", "stok_miktari", "ayrinti")


def _baglan(yol):
    bag = sqlite3.connect(yol)
    bag.row_factory = sqlite3.Row
    bag.executescript(SEMA)
    return bag


def karar_yaz(kayit, yol=KULLANICI_DB):
    """ayrinti: o gün ekranda görünen önerinin tamamı. Veri sonradan değişse de karar anlaşılır kalır."""
    satir = {**kayit, "ayrinti": json.dumps(kayit["ayrinti"], ensure_ascii=False, default=str)}
    with closing(_baglan(yol)) as bag:
        no = bag.execute(f"INSERT INTO karar ({', '.join(ALANLAR)}) VALUES ({', '.join(':' + a for a in ALANLAR)})",
                         satir).lastrowid
        bag.commit()
    return no


def kararlari_getir(yol=KULLANICI_DB):
    """Yeni karar önce."""
    with closing(_baglan(yol)) as bag:
        satirlar = [dict(s) for s in bag.execute("SELECT * FROM karar ORDER BY no DESC")]
    return [{**s, "ayrinti": json.loads(s["ayrinti"])} for s in satirlar]


def ayar_getir(ad, yol=KULLANICI_DB):
    with closing(_baglan(yol)) as bag:
        satir = bag.execute("SELECT deger FROM ayar WHERE ad = ?", (ad,)).fetchone()
    return satir["deger"] if satir else None


def ayar_yaz(ad, deger, yol=KULLANICI_DB):
    with closing(_baglan(yol)) as bag:
        if deger:
            bag.execute("INSERT OR REPLACE INTO ayar VALUES (?, ?)", (ad, deger))
        else:
            bag.execute("DELETE FROM ayar WHERE ad = ?", (ad,))
        bag.commit()
