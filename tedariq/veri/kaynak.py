"""Hangi verinin açık olduğunu tutar: örnek veri (Global Fund), şirketin kendi verisi ya da deneme dosyası.

Her kaynağın sipariş, stok ve karar dosyaları ayrı klasördedir; birinde yapılan iş diğerini değiştirmez.
"""
from pathlib import Path

from tedariq.veri import depo

ORNEK, SIRKET, DENEME = "ornek", "sirket", "deneme"
ADLAR = {ORNEK: "Global Fund örnek verisi", SIRKET: "Kendi veriniz",
         DENEME: "Deneme verisi (gerçek şirket verisi değildir)"}
# Projenin deneme dosyası içeriğinden tanınır. Dosya değiştirilip yeniden kaydedilirse tanınmaz.
DENEME_OZETLERI = {"11d13a4954388b1b90d7dc3f1a0852f91c3d4e8c6803077f034d1372d754af34"}


class Kaynak:
    """siparis_db ve kullanici_db o an açık olan veriyi gösterir; bütün adresler bunları kullanır."""

    def __init__(self, siparis_db=depo.SIPARIS_DB, kullanici_db=depo.KULLANICI_DB, sirket_klasoru=None):
        klasor = Path(sirket_klasoru) if sirket_klasoru else Path(siparis_db).parent / "sirket"
        self._yollar = {ORNEK: (Path(siparis_db), Path(kullanici_db)),
                        SIRKET: (klasor / "tedariq.db", klasor / "kullanici.db"),
                        # Deneme dosyasının stoğu ve kararları gerçek şirket verisine karışmasın.
                        DENEME: (klasor / "deneme" / "tedariq.db", klasor / "deneme" / "kullanici.db")}
        self._secim = klasor / "acik_veri.txt"   # site kapanıp açılınca aynı veriyle başlasın

    def var(self, ad):
        return ad == ORNEK or self._yollar[ad][0].exists()

    @property
    def ad(self):
        try:
            secilen = self._secim.read_text(encoding="utf-8").strip()
        except OSError:
            return ORNEK
        return secilen if secilen in self._yollar and self.var(secilen) else ORNEK

    @property
    def siparis_db(self):
        return self._yollar[self.ad][0]

    @property
    def kullanici_db(self):
        return self._yollar[self.ad][1]

    @property
    def surum(self):
        """Veri ya da yükleme değişince değişir; eski veriyi gösteren açık sekme buradan anlaşılır."""
        yol = self.siparis_db
        return f"{self.ad}-{yol.stat().st_mtime_ns if yol.exists() else 0}"

    @property
    def para(self):
        return depo.bilgi_getir(self.siparis_db).get("para", "$")

    def sec(self, ad):
        if ad not in self._yollar or not self.var(ad):
            raise KeyError(ad)
        self._secim.parent.mkdir(parents=True, exist_ok=True)
        self._secim.write_text(ad, encoding="utf-8")

    def kaydet(self, ad, urunler, siparisler, bilgi):
        """Yüklenen siparişleri yazar ve o veriyi açar. Örnek verinin üstüne yazılamaz."""
        if ad not in (SIRKET, DENEME):
            raise ValueError("Yalnızca yüklenen veri değiştirilebilir.")
        yol = self._yollar[ad][0]
        yol.parent.mkdir(parents=True, exist_ok=True)
        depo.siparis_db_yaz(urunler, siparisler, yol, bilgi)
        self.sec(ad)

    def ozet(self, ad):
        yol = self._yollar[ad][0]
        if not yol.exists():
            return {"ad": ad, "yazi": ADLAR[ad], "var": False}
        return {"ad": ad, "yazi": ADLAR[ad], "var": True, **depo.sayilar(yol), **depo.bilgi_getir(yol)}
