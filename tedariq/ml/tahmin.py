"""Sitedeki gecikme riski: şirketin kendi siparişleriyle eğitilir, yeni talep için düzey ve neden verir.

Yeni talepte aracı kurum ve navlun bilinmez; bu iki bilgi modelden çıkarılmıştır. Sıralamayı değiştirmez.
"""
import pandas as pd

from tedariq.ml.modeller import EN_AZ_TEKRAR, lojistik
from tedariq.ml.ozellikler import ADLAR, METIN_GIRDILERI, girdiler, hedef
from tedariq.ml.risk import katkilar, risk_duzeyi, risk_sinirlari

SITE_METIN = [g for g in METIN_GIRDILERI if g not in ("araci", "navlun")]
AYAR = 0.01             # deneydeki üç dönemde de bu değer seçildi
# GEÇİCİ KARAR: site_deneyi.py ölçümünde, 30 denemenin hiçbirinin yazı turanın altına düşmediği en küçük sayı.
EN_AZ_KAYIT = 1000
ALANLAR = ("urun_kod", "grup", "firma", "ulke", "siparis", "planlanan", "miktar", "fiyat")


class YeterliKayitYok(Exception):
    """Şirketin geçmişi model eğitmeye yetmiyor."""


def egit(siparisler):
    """(model, eğitim girdileri). Deney ve site aynı modeli kullanır."""
    X = girdiler(siparisler)
    return lojistik(AYAR, SITE_METIN).fit(X, hedef(siparisler)), X


class RiskModeli:
    def __init__(self, siparisler, bugun):
        df = pd.DataFrame(siparisler)
        # Henüz gelmemiş siparişin sonucu bilinmez.
        df = df[df["gerceklesen"] < bugun.isoformat()] if len(df) else df
        if len(df) < EN_AZ_KAYIT or hedef(df).nunique() < 2:
            raise YeterliKayitYok(f"Yeterli kayıt yok: gecikme tahmini için en az {EN_AZ_KAYIT:,} sipariş gerekir.".replace(",", "."))
        self.kayit_sayisi = len(df)
        self.firma_sayilari = df["firma"].value_counts()
        self.model, X = egit(df)
        self.sinirlar = risk_sinirlari(self.model.predict_proba(X)[:, 1])
        # Nedenler ortalama siparişe göre yazılır; ortalama her tahminde yeniden hesaplanmasın.
        self.ortalama_katki = katkilar(self.model, X).mean()

    def tahmin(self, talepler):
        """Her talep için {"duzey", "artiran", "azaltan"}; firmanın kaydı azsa {"duzey": None, "mesaj"}."""
        if not talepler:
            return []
        df = pd.DataFrame(talepler)[list(ALANLAR)].assign(araci="", navlun="")
        X = girdiler(df)
        olasiliklar, katki = self.model.predict_proba(X)[:, 1], katkilar(self.model, X) - self.ortalama_katki
        return [self._sonuc(df.loc[i, "firma"], p, katki.loc[i]) for i, p in zip(df.index, olasiliklar)]

    def _sonuc(self, firma, olasilik, katki):
        if self.firma_sayilari.get(firma, 0) < EN_AZ_TEKRAR:   # model bu firmayı "diğer" sayar
            return {"duzey": None, "mesaj": "Bu firma için yeterli kayıt yok."}
        artan, azalan = katki.nlargest(2), katki.nsmallest(2)
        return {"duzey": risk_duzeyi(olasilik, self.sinirlar),
                "artiran": [ADLAR[a] for a in artan[artan > 0].index],
                "azaltan": [ADLAR[a] for a in azalan[azalan < 0].index]}
