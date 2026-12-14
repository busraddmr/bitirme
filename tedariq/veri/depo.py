"""Sipariş ve stok için SQLite okuma ve yazma. Karar kayıtlarının SQL'i kararlar.py dosyasındadır.

Siparişler yeniden üretilebilir (tedariq.db). Kullanıcının stoğu ayrı dosyadadır (kullanici.db);
veri yeniden hazırlanınca silinmez.
"""
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from tedariq.ortak.modeller import Urun

VERI_KLASORU = Path(__file__).resolve().parents[2] / "veri"
SIPARIS_DB = VERI_KLASORU / "tedariq.db"
KULLANICI_DB = VERI_KLASORU / "kullanici.db"

SIPARIS_ALANLARI = ("kayit_no", "siparis_no", "urun_kod", "firma", "araci", "ulke", "navlun", "miktar", "fiyat",
                    "kutu", "adet", "kutu_miktari", "kutu_fiyati", "siparis", "planlanan", "gerceklesen")
SEMA = """
    CREATE TABLE urun (kod TEXT PRIMARY KEY, grup TEXT, ad TEXT, doz TEXT, birim TEXT, kutu TEXT,
        kutu_adetleri TEXT);
    -- miktar ve fiyat ürünün birimiyledir; kutu_* sütunları dosyadaki asıl değerlerdir.
    CREATE TABLE siparis (kayit_no INTEGER PRIMARY KEY, siparis_no TEXT, urun_kod TEXT REFERENCES urun(kod),
        firma TEXT, araci TEXT, ulke TEXT, navlun TEXT, miktar REAL, fiyat REAL, kutu TEXT, adet INTEGER,
        kutu_miktari REAL, kutu_fiyati REAL, siparis TEXT, planlanan TEXT, gerceklesen TEXT);
    CREATE INDEX siparis_urun ON siparis(urun_kod);
    -- Verinin kendisiyle ilgili bilgiler: para birimi, yüklenen dosyanın adı ve tarihi.
    CREATE TABLE bilgi (ad TEXT PRIMARY KEY, deger TEXT);
"""
STOK_SEMASI = """CREATE TABLE IF NOT EXISTS stok (urun_kod TEXT PRIMARY KEY,
    miktar INTEGER NOT NULL CHECK (miktar >= 0), en_az INTEGER NOT NULL CHECK (en_az >= 0),
    birim TEXT NOT NULL, kutu_adedi INTEGER, hedef INTEGER)"""
STOK_ALANLARI = ("urun_kod", "miktar", "en_az", "birim", "kutu_adedi", "hedef")


class VeriHazirDegil(Exception):
    """Sipariş veritabanı henüz üretilmemiş."""


def siparis_db_yaz(urunler, siparisler, yol=SIPARIS_DB, bilgi=None):
    # Önce geçici dosyaya yazılır; işlem yarıda kalırsa eldeki veritabanı bozulmaz.
    yol, gecici = Path(yol), Path(f"{yol}.gecici")
    gecici.unlink(missing_ok=True)
    with closing(sqlite3.connect(gecici)) as bag:
        bag.executescript(SEMA)
        bag.executemany("INSERT INTO urun VALUES (:kod,:grup,:ad,:doz,:birim,:kutu,:kutu_adetleri)", urunler)
        bag.executemany(f"INSERT INTO siparis VALUES ({','.join(':' + a for a in SIPARIS_ALANLARI)})", siparisler)
        bag.executemany("INSERT INTO bilgi VALUES (?, ?)", (bilgi or {}).items())
        bag.commit()
    os.replace(gecici, yol)


def _siparis_sorgu(yol, sql, parametre=()):
    # connect() olmayan dosyayı boş oluşturur; bu da "veri yok" hatasını gizlerdi.
    if not Path(yol).exists():
        raise VeriHazirDegil("Sipariş verisi yok. Önce çalıştırın: python -m tedariq.veri.hazirla")
    with closing(sqlite3.connect(yol)) as bag:
        bag.row_factory = sqlite3.Row
        return [dict(s) for s in bag.execute(sql, parametre)]


def urunleri_getir(yol=SIPARIS_DB):
    satirlar = _siparis_sorgu(yol, "SELECT * FROM urun ORDER BY grup, ad, doz, kutu")
    return [Urun(**{**s, "kutu_adetleri": [int(a) for a in s["kutu_adetleri"].split(";") if a]}) for s in satirlar]


def siparisleri_getir(urun_kod, yol=SIPARIS_DB):
    return _siparis_sorgu(yol, "SELECT * FROM siparis WHERE urun_kod = ? ORDER BY siparis DESC, kayit_no DESC",
                          (urun_kod,))


def tum_siparisler(yol=SIPARIS_DB):
    """Ürün bilgisiyle birlikte bütün siparişler; gecikme riski deneyi kullanır."""
    return _siparis_sorgu(yol, """SELECT s.*, u.grup, u.ad, u.doz FROM siparis s
        JOIN urun u ON u.kod = s.urun_kod ORDER BY s.kayit_no""")


def ulkeler(yol=SIPARIS_DB):
    return [s["ulke"] for s in _siparis_sorgu(yol, "SELECT DISTINCT ulke FROM siparis WHERE ulke <> '' ORDER BY ulke")]


def bilgi_getir(yol=SIPARIS_DB):
    """Para birimi ve dosya bilgisi. Bu tablo eklenmeden önce üretilmiş veride boş döner."""
    if not Path(yol).exists() or not _siparis_sorgu(yol, "SELECT 1 FROM sqlite_master WHERE name = 'bilgi'"):
        return {}
    return {s["ad"]: s["deger"] for s in _siparis_sorgu(yol, "SELECT * FROM bilgi")}


def sayilar(yol=SIPARIS_DB):
    return _siparis_sorgu(yol, """SELECT COUNT(*) AS siparis, COUNT(DISTINCT urun_kod) AS urun,
        COUNT(DISTINCT firma) AS firma FROM siparis""")[0]


def siparis_sayisi(yol=SIPARIS_DB):
    return _siparis_sorgu(yol, "SELECT COUNT(*) AS n FROM siparis")[0]["n"]


def _stok_baglan(yol):
    bag = sqlite3.connect(yol)
    bag.row_factory = sqlite3.Row
    bag.execute(STOK_SEMASI)
    # İlk sürümde hedef sütunu yoktu; kullanıcının eski stok listesi silinmeden tamamlanır.
    if "hedef" not in {s["name"] for s in bag.execute("PRAGMA table_info(stok)")}:
        bag.execute("ALTER TABLE stok ADD COLUMN hedef INTEGER")
    return bag


def stok_listesi(yol=KULLANICI_DB):
    with closing(_stok_baglan(yol)) as bag:
        return [dict(s) for s in bag.execute("SELECT * FROM stok ORDER BY urun_kod")]


def stok_getir(urun_kod, yol=KULLANICI_DB):
    return next((s for s in stok_listesi(yol) if s["urun_kod"] == urun_kod), None)


def stoklari_yaz(kayitlar, yol=KULLANICI_DB):
    """Hepsini tek işlemde yazar: biri yazılamazsa hiçbiri yazılmaz. Listede olan ürün güncellenir."""
    with closing(_stok_baglan(yol)) as bag:
        bag.executemany(f"INSERT OR REPLACE INTO stok ({', '.join(STOK_ALANLARI)}) "
                        f"VALUES ({', '.join(':' + a for a in STOK_ALANLARI)})", kayitlar)
        bag.commit()


def stok_yaz(urun_kod, miktar, en_az, birim, kutu_adedi=None, yol=KULLANICI_DB, hedef=None):
    """Ürün listede yoksa ekler, varsa günceller. Miktar kullanıcının yazdığı birimle saklanır."""
    stoklari_yaz([dict(zip(STOK_ALANLARI, (urun_kod, miktar, en_az, birim, kutu_adedi, hedef)))], yol)


def stok_sil(urun_kod, yol=KULLANICI_DB):
    with closing(_stok_baglan(yol)) as bag:
        silinen = bag.execute("DELETE FROM stok WHERE urun_kod = ?", (urun_kod,)).rowcount
        bag.commit()
    return silinen > 0
