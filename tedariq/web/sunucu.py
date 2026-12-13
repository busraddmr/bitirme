"""Web sunucusu: adresler ve hata mesajları. Hesap yapmaz; karar, veri ve dil parçalarını çağırır.

Çalıştırma: python -m tedariq.web.sunucu  (yalnızca bu bilgisayardan açılır)
Sipariş oluşturan veya gönderen adres bilerek yoktur; kararı insan verir.
"""
import mimetypes
from datetime import date
from importlib import import_module
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from tedariq.veri import depo
from tedariq.web import alim, stok
from tedariq.web.istekler import CumleIstegi, IstekHatasi, OneriIstegi
from tedariq.web.risk import RiskServisi
from tedariq.web.oneri import oneri_hazirla, siparis_satiri

ARAYUZ = Path(__file__).parent / "arayuz"
# Bazı Windows bilgisayarlarda .js türü yanlış kayıtlıdır; tarayıcı o zaman dosyayı çalıştırmaz.
mimetypes.add_type("text/javascript", ".js")
ADRES, KAPI = "127.0.0.1", 8000
ALAN_ADLARI = {"miktar": "Miktar", "en_az": "En az miktar", "stok": "Stok", "kutu_adedi": "Kutudaki adet",
               "hedef": "Hedef stok", "neden": "Neden", "son_tarih": "Tarih", "birim": "Birim", "urun_kod": "Ürün", "metin": "Talep"}


def _dil_servisi():
    """Ravza'nın parçası; henüz eklenmediyse None. Her çağrıda bakılır ki sonradan eklenince çalışsın."""
    try:
        return import_module("tedariq.dil.servis")
    except ModuleNotFoundError as hata:
        if hata.name and hata.name.startswith("tedariq.dil"):
            return None
        raise   # parçanın içindeki başka bir eksik gizlenmesin


def _hata_cevaplari(app):
    @app.exception_handler(IstekHatasi)
    def istek_hatasi(_: Request, hata: IstekHatasi):
        return JSONResponse({"mesaj": hata.mesaj, "eksik": hata.eksik}, hata.durum)

    @app.exception_handler(depo.VeriHazirDegil)
    def veri_yok(_: Request, hata: depo.VeriHazirDegil):
        return JSONResponse({"mesaj": str(hata), "eksik": None}, 503)

    @app.exception_handler(RequestValidationError)
    def gecersiz_bilgi(_: Request, hata: RequestValidationError):
        alan = str(hata.errors()[0]["loc"][-1])
        return JSONResponse({"mesaj": f"{ALAN_ADLARI.get(alan, alan)} uygun değil. Kontrol edip yeniden yazın.",
                             "eksik": alan}, 422)


def uygulama_kur(siparis_db=depo.SIPARIS_DB, kullanici_db=depo.KULLANICI_DB, bugun=date.today):
    """Veritabanı yolları ve bugünün tarihi dışarıdan verilir; testler gerçek dosyalara dokunmaz."""
    app = FastAPI(title="TedarIQ")
    # Başka bir web sitesinin tarayıcı üzerinden bu bilgisayardaki sunucuya erişmesini engeller.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])
    _hata_cevaplari(app)

    risk = RiskServisi(siparis_db, kullanici_db, bugun)

    def urunu_bul(kod):
        urun = next((u for u in depo.urunleri_getir(siparis_db) if u.kod == kod), None)
        if not urun:
            raise IstekHatasi("Bu ürünü kayıtlarınızda bulamadık. Tahmin yürütmedik.", 404, "urun")
        return urun

    def oneri_uret(istek: OneriIstegi):
        if not istek.urun_kod:
            raise IstekHatasi("Hangi ürün gerekiyor?", eksik="urun")
        urun = urunu_bul(istek.urun_kod)
        sonuc = oneri_hazirla(istek, urun, depo.siparisleri_getir(urun.kod, siparis_db),
                              depo.stok_getir(urun.kod, kullanici_db), bugun())
        return risk.ekle({"urun": urun, **sonuc}, istek.son_tarih)

    stok.adresleri_ekle(app, siparis_db, kullanici_db, urunu_bul)
    alim.adresleri_ekle(app, siparis_db, kullanici_db, bugun, oneri_uret)

    @app.get("/api/urunler")
    def urunler():
        return {"urunler": depo.urunleri_getir(siparis_db), "siparis_sayisi": depo.siparis_sayisi(siparis_db),
                "dil_hazir": _dil_servisi() is not None}

    @app.post("/api/oneri")
    def oneri(istek: OneriIstegi):
        return oneri_uret(istek)

    @app.get("/api/siparisler")
    def siparisler(urun_kod: str, firma: str, carpan: int = 1, baslangic: str = ""):
        """Bir firmanın dayanak siparişleri. baslangic: önerinin kullandığı dönemin ilk günü; boşsa hepsi."""
        return [siparis_satiri(s, carpan) for s in depo.siparisleri_getir(urun_kod, siparis_db)
                if s["firma"] == firma and s["siparis"] >= baslangic]

    @app.post("/api/yorumla")
    def yorumla(istek: CumleIstegi):
        servis = _dil_servisi()
        if not servis:
            raise IstekHatasi("Cümleyle talep henüz hazır değil. Aşağıdaki formu kullanın.", 503)
        return servis.talebi_yorumla(istek.metin, depo.urunleri_getir(siparis_db), bugun())

    app.mount("/", StaticFiles(directory=ARAYUZ, html=True), name="arayuz")
    return app


if __name__ == "__main__":
    uvicorn.run(uygulama_kur(), host=ADRES, port=KAPI)
