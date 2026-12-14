"""Öneriye gecikme riskini ekler. Model ilk istekte eğitilir, veri ya da gün değişince yenilenir."""
import json
from datetime import date
from pathlib import Path
from threading import Lock

from tedariq.ml.tahmin import RiskModeli, YeterliKayitYok
from tedariq.veri import depo, kararlar
from tedariq.veri.kaynak import ORNEK

OLCUM = Path(__file__).resolve().parents[1] / "ml" / "olcum.json"
# Global Fund ölçümü başka bir verinin başarısı gibi gösterilemez.
SINANMADI = "Risk, sıralamayı değiştirmez. Bu tahmin yüklediğiniz veride sınanmadı; yalnızca ek bilgi olarak bakın."
ULKE_YOK = "Gecikme riskini görmek için teslim ülkesini seçin."


def _sinama_notu():
    o = json.loads(OLCUM.read_text(encoding="utf-8"))
    yuzde = lambda x: f"%{x * 100:.0f}"
    return (f"Risk, sıralamayı değiştirmez. {o['donem']} siparişleriyle yapılan sınamada düşük riskli denenlerin "
            f"{yuzde(o['dusuk_geciken'])} kadarı, yüksek riskli denenlerin {yuzde(o['yuksek_geciken'])} kadarı gecikti.")


class RiskServisi:
    def __init__(self, kaynak, bugun):
        self.kaynak, self.bugun = kaynak, bugun
        self._kilit, self._anahtar, self._model = Lock(), None, None

    def _modeli_getir(self):
        anahtar = (self.bugun(), self.kaynak.surum)
        with self._kilit:   # aynı anda gelen iki istek modeli iki kez eğitmesin
            if self._anahtar != anahtar:
                try:
                    self._model = RiskModeli(depo.tum_siparisler(self.kaynak.siparis_db), self.bugun())
                except YeterliKayitYok as hata:
                    self._model = str(hata)
                self._anahtar = anahtar
            return self._model

    def ekle(self, oneri, son_tarih):
        """Her firmaya "risk" alanı ekler. Hesaplanamıyorsa nedeni "risk_notu" alanındadır."""
        if not oneri["alim_gerekli"]:
            return oneri
        firmalar = oneri["firmalar"] + oneri["az_kayit"]
        ulke, model = kararlar.ayar_getir("ulke", self.kaynak.kullanici_db), None
        if not firmalar:
            notu = None
        elif not ulke and depo.ulkeler(self.kaynak.siparis_db):
            notu = ULKE_YOK
        else:
            model = self._modeli_getir()
            notu = model if isinstance(model, str) else _sinama_notu() if self.kaynak.ad == ORNEK else SINANMADI
        if model is None or isinstance(model, str):
            sonuclar = [None] * len(firmalar)
        else:
            sonuclar = model.tahmin([self._girdi(oneri, f, ulke or "", son_tarih) for f in firmalar])
        for f, risk in zip(firmalar, sonuclar):
            f["risk"] = risk
        return {**oneri, "risk_notu": notu}

    def _girdi(self, oneri, firma, ulke, son_tarih):
        bugun, urun = self.bugun(), oneri["urun"]
        # Tarih yazılmadıysa firmanın bu üründe genelde söz verdiği süre kullanılır.
        planlanan = son_tarih or date.fromordinal(bugun.toordinal() + round(firma["plan_gun"]))
        return {"urun_kod": urun.kod, "grup": urun.grup, "firma": firma["firma"], "ulke": ulke,
                "siparis": bugun.isoformat(), "planlanan": planlanan.isoformat(), "miktar": oneri["hesap"]["net"],
                "fiyat": firma["fiyat"] / oneri["fiyat_carpani"]}
