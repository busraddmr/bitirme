"""Ham dosyadan sipariş veritabanını ve kataloğu üretir. Çalıştırma: python -m tedariq.veri.hazirla"""
from pathlib import Path

from tedariq.veri import depo
from tedariq.veri.temizle import oku, temizle
from tedariq.veri.urunler import katalog, katalog_yaz, urunlere_ayir

HAM = depo.VERI_KLASORU / "ham" / "global_fund_pqr_2026-12-12.csv"
KATALOG = depo.VERI_KLASORU / "katalog.csv"


def hazirla(ham=HAM, db=depo.SIPARIS_DB, katalog_dosyasi=KATALOG):
    """(siparişler, ürünler, asıl kayıt sayısı, çıkan kayıtlar) döndürür."""
    kayitlar = oku(Path(ham))
    temiz, cikan = temizle(kayitlar)
    siparisler = urunlere_ayir(temiz)
    urunler = katalog(siparisler)
    depo.siparis_db_yaz(urunler, siparisler, db)
    katalog_yaz(urunler, katalog_dosyasi)
    return siparisler, urunler, len(kayitlar), cikan


if __name__ == "__main__":
    siparisler, urunler, asil, cikan = hazirla()
    print(f"Dosyadaki sipariş: {asil}")
    for kural, n in cikan.most_common():
        print(f"  - {kural}: {n}")
    print(f"Kalan: {len(siparisler)} sipariş, {len(urunler)} ürün")
