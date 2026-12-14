"""Ürün metnini katalogla eşleştirir; emin değilse aday gösterir, yoksa "bulunamadı" der.

Karar sırası (GOREV_RAVZA.md, Aşama 2):
1. Etken madde benzerliği düşükse bulunamadi.
2. Tekli ve birleşik ilaç karıştırılmaz.
3. Doz veya (kutu birimli üründe) kutu yazılmamışsa ve birden çok seçenek varsa emin_degil.
4. Yazılan doz katalogda yoksa en yakın doz seçilmez: bulunamadi.
5. Aynı ilaç ve dozda tablet kaydı varken kutu kaydı yalnızca o kutu yazılınca aday olur.
6. Tek ve güçlü aday varsa bulundu.
"""
from dataclasses import dataclass, replace

import numpy as np

from tedariq.dil.benzerlik import YONTEMLER
from tedariq.dil.normallestir import normallestir
from tedariq.dil.urun_ozellik import (Sorgu, UrunOzelligi, bicim_uyar_mi, katalogu_hazirla,
                                      sorguyu_coz)
from tedariq.ortak.modeller import Eslesme, Urun, UrunAdayi

# Eşikler yönteme göre ayrıdır; benzerlik ölçekleri farklıdır.
# Nasıl seçildi (13.12.2026, ekip test talepleri KULLANILMADAN): sözlükteki 47 tek kelimelik
# Türkçe-İngilizce çift, katalogda olmayan 22 ilgisiz kelime (parasetamol, eldiven, maske...) ve 8 yazım hatası
# ("izoniasit", "etambutl"...) ile kelime benzerlikleri ölçüldü.
#   kelime: ilgisiz en yüksek 0,63 (metformin~mefloquine); doğru çiftlerin en düşüğü de 0,63
#           (klorokin). Ayrım zayıf; kabul ilgisizlerin üstünde 0,70.
#   tfidf:  ilgisiz en yüksek 0,36; doğru çiftlerin en düşüğü 0,32. Kabul 0,45.
#   sozluk: ilgisiz en yüksek 0,47; yazım hatalarının en düşüğü 0,66. Kabul 0,55.
# Güçlü eşik (tek aday kalınca "bulundu" demek için) kabulün 0,10-0,15 üstündedir: yanlış
# ürüne "bulundu" demek, kullanıcıya sormaktan pahalıdır.
# GEÇİCİ KARAR: daha fazla geliştirme örneğiyle yeniden ölçülecek; ekip talepleriyle ayarlanmaz.
ESIKLER = {
    # yöntem: (kabul eşiği, güçlü eşik)
    "kelime": (0.70, 0.80),
    "tfidf": (0.45, 0.60),
    "sozluk": (0.55, 0.70),
}
# Puanı en iyiye bu kadar yakın olan ürünler de aday sayılır (ör. "Chloroquine" ve
# "Chloroquine phosphate" aynı etken adını taşır, puanları eşittir).
BERABERLIK_PAYI = 0.02
EN_COK_ADAY = 3


def _sayi(deger: float) -> str:
    """Gerekçe kullanıcıya gösterilir: Türkçe ondalık virgülü."""
    return f"{deger:.2f}".replace(".", ",")


@dataclass
class Puan:
    ozellik: UrunOzelligi
    puan: float          # min(katalog_kapsami, sorgu_kapsami)
    sorgu_kapsami: float  # sorgudaki her ad kelimesi bu üründe var mı


class Eslestirici:
    def __init__(self, urunler: list[Urun], yontem: str = "sozluk"):
        self.yontem_adi = yontem
        self.yontem = YONTEMLER[yontem]()
        self.esik, self.guclu_esik = ESIKLER[yontem]
        # Adında hiç kelime olmayan ürün ("6204") ada göre eşleştirilemez; listeden elle seçilir.
        self.katalog = [o for o in katalogu_hazirla(urunler) if o.etkenler]
        kelimeler = {k for o in self.katalog for e in o.etkenler for k in [e.ana, *e.takma, *e.ek]}
        self.kelimeler = sorted(kelimeler)
        self.kelime_sirasi = {k: i for i, k in enumerate(self.kelimeler)}
        if self.kelimeler:
            self.yontem.hazirla(self.kelimeler)

    # --- 1-2. Etken madde puanı ----------------------------------------------

    def _puanla(self, sorgu: Sorgu) -> list[Puan]:
        matris = self.yontem.benzerlik(sorgu.ad_kelimeleri)
        puanlar = []
        for o in self.katalog:
            # Katalog kapsamı: ürünün her etkeni sorguda olmalı (izoniazid -> I+R düşük puan).
            etken_puanlari = [
                matris[:, [self.kelime_sirasi[k] for k in [e.ana, *e.takma]]].max()
                for e in o.etkenler
            ]
            # Sorgu kapsamı: sorgudaki her ad kelimesi üründe karşılık bulmalı
            # (izoniazid rifampisin -> yalnız Isoniazid düşük puan).
            tum = [self.kelime_sirasi[k] for e in o.etkenler for k in [e.ana, *e.takma, *e.ek]]
            sorgu_kapsami = float(matris[:, tum].max(axis=1).mean())
            katalog_kapsami = float(np.mean(etken_puanlari))
            puanlar.append(Puan(o, min(katalog_kapsami, sorgu_kapsami), sorgu_kapsami))
        return puanlar

    # --- Yardımcılar -----------------------------------------------------------

    @staticmethod
    def _adaylar(puanlar: list[Puan]) -> list[UrunAdayi]:
        sirali = sorted(puanlar, key=lambda p: (-p.puan, p.ozellik.sira))
        return [UrunAdayi(urun=p.ozellik.urun, benzerlik=round(min(max(p.puan, 0), 1), 3))
                for p in sirali[:EN_COK_ADAY]]

    def _emin_degil(self, puanlar: list[Puan], gerekce: str) -> Eslesme:
        return Eslesme(durum="emin_degil", adaylar=self._adaylar(puanlar), gerekce=gerekce)

    @staticmethod
    def _bulunamadi(gerekce: str) -> Eslesme:
        return Eslesme(durum="bulunamadi", gerekce=gerekce)

    @staticmethod
    def _doz_listesi(puanlar: list[Puan]) -> str:
        dozlar = sorted({p.ozellik.urun.doz.split("|")[0].strip() for p in puanlar})
        return ", ".join(dozlar)

    # --- Ana karar ------------------------------------------------------------

    def _ad_kelimelerini_ayir(self, sorgu: Sorgu) -> tuple[Sorgu, list[str], str]:
        """Katalogdaki hiçbir ada benzemeyen kelime ("edelim", "gelmeli") ürün adı sayılmaz.

        Neden: puan en düşük kapsama göre hesaplanır; listede olmayan tek bir fiil puanı
        yarıya indiriyordu (ilk ölçüm, 14.12.2026). Başka bir ilaca benzeyen kelime ise
        sayılmaya devam eder; böylece "izoniazid rifampisin" yazana yalnız Isoniazid verilmez.
        Döndürür: (ürün kelimeleriyle sorgu, yok sayılanlar, en yakın katalog kelimesi açıklaması).
        """
        matris = self.yontem.benzerlik(sorgu.ad_kelimeleri)
        en_iyiler = matris.max(axis=1)
        sayilan = [k for k, b in zip(sorgu.ad_kelimeleri, en_iyiler) if b >= self.esik]
        yok_sayilan = [k for k, b in zip(sorgu.ad_kelimeleri, en_iyiler) if b < self.esik]
        en_yakin = self.kelimeler[int(matris.max(axis=0).argmax())]
        aciklama = f"en yakın: {en_yakin}, benzerlik {_sayi(float(en_iyiler.max()))}"
        return replace(sorgu, ad_kelimeleri=sayilan), yok_sayilan, aciklama

    def eslestir(self, urun_metni: str | None, kutu_ici_adet: int | None = None) -> Eslesme:
        sorgu = sorguyu_coz(self.yontem.on_isle(normallestir(urun_metni or "")))
        if not sorgu.ad_kelimeleri or not self.kelimeler:
            return self._bulunamadi("Ürün adı anlaşılamadı.")
        sorgu, yok_sayilan, en_yakin = self._ad_kelimelerini_ayir(sorgu)
        if not sorgu.ad_kelimeleri:
            return self._bulunamadi(f"Katalogda benzer ürün bulunamadı ({en_yakin}).")
        eslesme = self._karar_ver(sorgu, kutu_ici_adet)
        if yok_sayilan:
            eslesme.gerekce += f" Ürün adı sayılmayan kelimeler: {', '.join(yok_sayilan)}."
        return eslesme

    def _karar_ver(self, sorgu: Sorgu, kutu_ici_adet: int | None) -> Eslesme:
        puanlar = self._puanla(sorgu)
        en_iyi = max(puanlar, key=lambda p: p.puan)

        if en_iyi.puan < self.esik:
            # Kural 2: yazılan ilaç tek başına yok ama onu içeren birleşik ilaçlar var.
            birlesikler = [p for p in puanlar if p.sorgu_kapsami >= self.guclu_esik]
            birlesikler = self._doza_gore(birlesikler, sorgu) if sorgu.dozlar else birlesikler
            if birlesikler:
                return self._emin_degil(birlesikler, "Yazılan ilaç katalogda tek başına yok; "
                                        "onu içeren birleşik ilaçlar gösteriliyor.")
            return self._bulunamadi(
                f"Katalogda benzer ürün bulunamadı (en yakın: {en_iyi.ozellik.urun.ad}, "
                f"benzerlik {_sayi(en_iyi.puan)}).")

        adaylar = [p for p in puanlar if p.puan >= en_iyi.puan - BERABERLIK_PAYI]
        ad = en_iyi.ozellik.urun.ad

        # Kural 4: yazılan doz yoksa en yakını seçilmez.
        if sorgu.dozlar:
            doza_uyan = self._doza_gore(adaylar, sorgu)
            if not doza_uyan:
                return self._bulunamadi(
                    f"Yazılan doz katalogda yok. {ad} için mevcut dozlar: {self._doz_listesi(adaylar)}.")
            adaylar = doza_uyan

        if sorgu.bicim:
            bicime_uyan = [p for p in adaylar if bicim_uyar_mi(sorgu.bicim, p.ozellik.bicim)]
            if not bicime_uyan:
                return self._bulunamadi(f"Yazılan biçim ({sorgu.bicim}) bu ilaç ve dozda katalogda yok.")
            adaylar = bicime_uyan

        adaylar, zorla_emin = self._kutu_kurali(adaylar, sorgu, kutu_ici_adet)

        if len(adaylar) == 1 and not zorla_emin and adaylar[0].puan >= self.guclu_esik:
            secilen = adaylar[0]
            return Eslesme(durum="bulundu", secilen=secilen.ozellik.urun,
                           adaylar=self._adaylar(adaylar),
                           gerekce=f"{secilen.ozellik.urun.ad} {secilen.ozellik.urun.doz} "
                                   f"(benzerlik {_sayi(secilen.puan)}); tek uygun seçenek.")
        return self._emin_degil(adaylar, self._belirsizlik_nedeni(adaylar, sorgu, zorla_emin))

    @staticmethod
    def _doza_gore(puanlar: list[Puan], sorgu: Sorgu) -> list[Puan]:
        return [p for p in puanlar if sorgu.dozlar <= p.ozellik.dozlar]

    @staticmethod
    def _kutu_kurali(adaylar: list[Puan], sorgu: Sorgu, kutu_ici_adet: int | None):
        """Kural 3 ve 5. (kalan adaylar, yalnızca emin_degil verilebilir mi) döndürür."""
        kutu_bilgisi = set(sorgu.hacimler) | ({kutu_ici_adet} if kutu_ici_adet else set())
        ayriklar = [p for p in adaylar if p.ozellik.ayrik_kutu]
        normaller = [p for p in adaylar if not p.ozellik.ayrik_kutu]

        kutulular = [p for p in normaller if p.ozellik.urun.birim == "kutu"]
        kutusu_uyan = [p for p in kutulular if p.ozellik.kutu_sayisi in kutu_bilgisi]
        if kutusu_uyan:
            normaller = [p for p in normaller if p.ozellik.urun.birim != "kutu"] + kutusu_uyan

        ayrik_uyan = [p for p in ayriklar if p.ozellik.kutu_sayisi in kutu_bilgisi]
        if ayrik_uyan:
            # Kutu açıkça yazıldı; ama bu kayıtların fiyatı şüpheli olduğu için kesin seçilmez.
            return normaller + ayrik_uyan, True
        if not normaller:
            return ayriklar, True
        return normaller, False

    @staticmethod
    def _belirsizlik_nedeni(adaylar: list[Puan], sorgu: Sorgu, zorla_emin: bool) -> str:
        if zorla_emin:
            return ("Yazılan kutu ayrı tutulan (fiyatı şüpheli) bir kayda uyuyor; "
                    "normal kayıt ve kutu kaydı birlikte gösteriliyor.")
        if len(adaylar) == 1:
            return "Benzerlik zayıf; lütfen ürünü onaylayın."
        if not sorgu.dozlar:
            return "Doz yazılmadı; birden fazla seçenek var."
        bicimler = sorted({p.ozellik.bicim for p in adaylar if p.ozellik.bicim})
        if len(bicimler) > 1:
            return f"Birden fazla biçim var ({', '.join(bicimler)}); lütfen seçin."
        if any(p.ozellik.urun.birim == "kutu" for p in adaylar):
            return "Kutu (şişe, flakon) boyu yazılmadı; birden fazla seçenek var."
        return "Aynı doz için birden fazla biçim veya ürün var; lütfen seçin."


def eslestir(urun_metni: str | None, urunler: list[Urun], kutu_ici_adet: int | None = None,
             yontem: str = "sozluk") -> Eslesme:
    """Tek seferlik kullanım için kısayol. Çok sorguda Eslestirici bir kez kurulmalı."""
    return Eslestirici(urunler, yontem).eslestir(urun_metni, kutu_ici_adet)
