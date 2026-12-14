"""Veriler ekranının adresleri: dosya seç → sayfa seç → sütunları eşleştir → önizle → onayla → kaydet.

Dosya kaydedilene kadar yalnızca bellekte durur. Kullanıcı onaylamadan hiçbir veri değişmez.
"""
import hashlib
from uuid import uuid4

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from tedariq.karar.aciklama import bicim
from tedariq.veri import kaynak as kaynaklar
from tedariq.veri.siparis_denetle import denetle, para_birimleri, para_coz, sorulari_bul, urunlere_ayir
from tedariq.veri.siparis_dosyasi import (ALANLAR, KONTROL, SABIT_OLABILEN, ZORUNLU, eksik_alanlar, sablon,
                                          sutunlari_oner, tabloyu_oku)
from tedariq.veri.tablo_oku import DosyaOkunamadi, sayfa_adlari
from tedariq.web.istekler import IstekHatasi
from tedariq.web.stok import XLSX_TURU, govde_oku

EN_COK_BAYT = 20 * 1024 * 1024
ONIZLEME_SATIRI = 8
DENEME_UYARISI = "Bu bir deneme dosyasıdır, gerçek şirket verisi değildir."


class SayfaIstegi(BaseModel):
    dosya_no: str
    sayfa: str | None = None


class EslesmeIstegi(SayfaIstegi):
    eslesme: dict[str, int]                              # alan → sütun sırası
    sabit: dict[str, str] = Field(default_factory=dict)  # sütunu olmayan birim ve para birimi
    bicimler: dict[str, str] = Field(default_factory=dict)
    birimler: dict[str, str] = Field(default_factory=dict)


class KayitIstegi(EslesmeIstegi):
    uzerine_yaz: bool = False


class SecimIstegi(BaseModel):
    ad: str


class BekleyenDosya:
    """Onay bekleyen son dosya. Yeni dosya seçilince ya da kayıt bitince bırakılır."""

    def __init__(self):
        self.no, self.ad, self.icerik, self._tablolar = None, "", b"", {}

    def koy(self, ad, icerik):
        self.no, self.ad, self.icerik, self._tablolar = uuid4().hex, ad, icerik, {}
        return self.no

    def birak(self):
        self.__init__()

    def tablo(self, istek):
        if istek.dosya_no != self.no:
            raise IstekHatasi("Dosya artık açık değil. Yeniden seçin.", 409)
        if istek.sayfa not in self._tablolar:
            self._tablolar[istek.sayfa] = tabloyu_oku(self.icerik, self.ad, istek.sayfa)
        return self._tablolar[istek.sayfa]

    @property
    def deneme(self):
        return hashlib.sha256(self.icerik).hexdigest() in kaynaklar.DENEME_OZETLERI


def _eslesmeyi_denetle(istek, sutun_sayisi):
    if set(istek.eslesme) - set(ALANLAR) or any(not 0 <= i < sutun_sayisi for i in istek.eslesme.values()):
        raise IstekHatasi("Sütun eşleştirmesi bu dosyaya uymuyor. Dosyayı yeniden seçin.")
    if len(set(istek.eslesme.values())) < len(istek.eslesme):
        raise IstekHatasi("Bir sütun iki ayrı bilgiye bağlanmış. Eşleştirmeyi düzeltin.")
    eksik = eksik_alanlar(istek.eslesme, istek.sabit)
    if eksik:
        raise IstekHatasi(f"Eksik bilgi var: {', '.join(eksik)}. Sütunu seçin ya da dosyaya ekleyin.", eksik="sutun")


def _incele(bekleyen, istek, bugun):
    """(ekran özeti, ürünler, siparişler). Önizleme ve kayıt aynı hesabı kullanır."""
    basliklar, satirlar = bekleyen.tablo(istek)
    _eslesmeyi_denetle(istek, len(basliklar))
    sabit = {a: d for a, d in istek.sabit.items() if a in SABIT_OLABILEN and d}
    sorular, bicimler = sorulari_bul(satirlar, istek.eslesme, sabit, istek.bicimler, istek.birimler)
    paralar = para_birimleri(satirlar, istek.eslesme, sabit)
    ozet = {"okunan": len(satirlar), "sorular": sorular, "hazir": False, "engel": None, "para": None, "cikan": [],
            "alinan": 0, "ornekler": [], "uyari": DENEME_UYARISI if bekleyen.deneme else None}
    if len(paralar) > 1:
        return {**ozet, "engel": f"Dosyada birden fazla para birimi var: {', '.join(paralar)}. Kur çevirmiyoruz; "
                                 "her para birimini ayrı dosyada yükleyin."}, [], []
    if any(s["secilen"] is None for s in sorular):
        return ozet, [], []
    alinan, cikan = denetle(satirlar, istek.eslesme, sabit, bicimler, istek.birimler, bugun)
    ozet |= {"cikan": cikan, "alinan": len(alinan)}
    if not alinan:
        return {**ozet, "engel": "Dosyada kaydedilebilecek sipariş yok. Nedenleri aşağıda yazıyor."}, [], []
    urunler, siparisler = urunlere_ayir(alinan)
    adlar = {u["kod"]: u for u in urunler}
    ornekler = [{**{a: s[a] for a in ("kayit_no", "firma", "miktar", "fiyat", "siparis", "planlanan", "gerceklesen")},
                 "urun": adlar[s["urun_kod"]]["ad"], "birim": adlar[s["urun_kod"]]["birim"]}
                for s in siparisler[:ONIZLEME_SATIRI]]
    return {**ozet, "hazir": True, "para": paralar[0], "ornekler": ornekler, "urun_sayisi": len(urunler),
            "firma_sayisi": len({s["firma"] for s in siparisler})}, urunler, siparisler


def adresleri_ekle(app, kaynak, bugun):
    bekleyen = BekleyenDosya()

    @app.get("/api/veriler")
    def veriler():
        return {"acik": kaynak.ad, "kaynaklar": [kaynak.ozet(ad) for ad in kaynaklar.ADLAR]}

    @app.put("/api/veriler/secim")
    def veri_sec(istek: SecimIstegi):
        try:
            kaynak.sec(istek.ad)
        except KeyError as hata:
            raise IstekHatasi("Bu veri henüz yüklenmemiş.", 404) from hata
        return {"mesaj": f"{kaynaklar.ADLAR[istek.ad]} açıldı."}

    @app.get("/api/veriler/sablon")
    def siparis_sablonu():
        return Response(sablon(), media_type=XLSX_TURU,
                        headers={"Content-Disposition": 'attachment; filename="tedariq_siparis.xlsx"'})

    @app.post("/api/veriler/dosya")
    async def dosya_al(istek: Request, ad: str):
        icerik = await govde_oku(istek, EN_COK_BAYT)
        sayfalar = sayfa_adlari(icerik, ad)
        return {"dosya_no": bekleyen.koy(ad, icerik), "ad": ad, "sayfalar": sayfalar,
                "uyari": DENEME_UYARISI if bekleyen.deneme else None}

    @app.post("/api/veriler/sutunlar")
    def sutunlar(istek: SayfaIstegi):
        basliklar, satirlar = bekleyen.tablo(istek)
        return {"sutunlar": sutunlari_oner(basliklar, satirlar), "satir_sayisi": len(satirlar),
                "alanlar": [{"alan": a, "yazi": y, "zorunlu": a in ZORUNLU, "sabit_olabilir": a in SABIT_OLABILEN}
                            for a, y in ALANLAR.items()], "kontrol": KONTROL}

    @app.post("/api/veriler/onizle")
    def onizle(istek: EslesmeIstegi):
        ozet, _, _ = _incele(bekleyen, istek, bugun())
        hedef = kaynaklar.DENEME if bekleyen.deneme else kaynaklar.SIRKET
        return {**ozet, "eski": kaynak.ozet(hedef) if kaynak.var(hedef) else None}

    @app.post("/api/veriler/kaydet")
    def kaydet(istek: KayitIstegi):
        ozet, urunler, siparisler = _incele(bekleyen, istek, bugun())
        if not ozet["hazir"]:
            raise IstekHatasi(ozet["engel"] or "Önce dosyayla ilgili soruları cevaplayın.")
        hedef = kaynaklar.DENEME if bekleyen.deneme else kaynaklar.SIRKET
        if kaynak.var(hedef) and not istek.uzerine_yaz:
            raise IstekHatasi("Daha önce yüklenmiş siparişler var. Üzerine yazmak için onaylayın.", 409, "uzerine_yaz")
        try:
            kaynak.kaydet(hedef, urunler, siparisler, {"para": para_coz(ozet["para"]), "dosya": bekleyen.ad,
                                                       "tarih": bugun().isoformat()})
        except OSError as hata:
            raise IstekHatasi("Dosya yazılamadı. Eski veriniz değişmedi, yeniden deneyin.", 500) from hata
        bekleyen.birak()
        return {"mesaj": f"{bicim(len(siparisler), 0)} sipariş kaydedildi.", "acik": kaynak.ad}

    @app.exception_handler(DosyaOkunamadi)
    def dosya_hatasi(_: Request, hata: DosyaOkunamadi):
        return JSONResponse({"mesaj": str(hata), "eksik": None}, 422)
