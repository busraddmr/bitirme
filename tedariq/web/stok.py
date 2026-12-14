"""Stok adresleri: liste, tek kayıt, dosyadan toplu yükleme ve boş Excel şablonu."""
from fastapi import Request, Response

from tedariq.karar.ihtiyac import BirimCevrilemez, birime_cevir
from tedariq.karar.uyarilar import stok_azaldi
from tedariq.veri import depo
from tedariq.veri.stok_dosyasi import DosyaOkunamadi, sablon, satirlari_oku, urunlere_bagla
from tedariq.web.istekler import EN_COK, IstekHatasi, StokIstegi, TopluStokIstegi

EN_COK_BAYT = 5 * 1024 * 1024
XLSX_TURU = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def stok_satirlari(siparis_db, kullanici_db):
    """Azalan ürünler önce. Katalog değişip ürün kalktıysa kayıt silinmez; yalnızca gösterilmez."""
    katalog = {u.kod: u for u in depo.urunleri_getir(siparis_db)}
    satirlar = [{**s, "urun": katalog[s["urun_kod"]], "azaldi": stok_azaldi(s["miktar"], s["en_az"])}
                for s in depo.stok_listesi(kullanici_db) if s["urun_kod"] in katalog]
    return sorted(satirlar, key=lambda s: (not s["azaldi"], s["urun"].ad, s["urun"].doz))


def denetle(istek, urun):
    """Sonradan öneride hata çıkaracak kaydı baştan reddeder."""
    try:
        birime_cevir(istek.miktar, istek.birim, urun.birim, istek.kutu_adedi)
    except BirimCevrilemez as hata:
        raise IstekHatasi(str(hata), eksik="kutu_adedi" if istek.birim == "kutu" else "birim") from hata
    if istek.hedef is not None and istek.hedef <= istek.en_az:
        raise IstekHatasi("Hedef stok, en az miktardan büyük olmalı.", eksik="hedef")


def _onizleme_satiri(s, eski):
    """Dosyadaki satırı kaydedilebilir hale getirir. Yazılmayan bilgi varsa eski kayıttan alınır, yoksa sorulur."""
    urun, hata = s["urun"], s["hata"]
    if not urun:
        return {**s, "guncelleme": False, "hata": hata or "Bu ürünü kayıtlarınızda bulamadık."}
    for alan in ("en_az", "hedef", "birim", "kutu_adedi"):
        if s[alan] is None and eski and not hata:
            s[alan] = eski[alan]
    if s["birim"] is None and urun.birim == "kutu":
        s["birim"] = "kutu"
    if s["kutu_adedi"] is None and len(urun.kutu_adetleri) == 1:
        s["kutu_adedi"] = urun.kutu_adetleri[0]   # tek seçenek var, tahmin değildir
    if not hata and s["en_az"] is None:
        hata = "En az miktar yazılmamış."
    if not hata and any((s[a] or 0) > EN_COK for a in ("miktar", "en_az", "hedef", "kutu_adedi")):
        hata = "Sayı çok büyük."
    if not hata:
        try:
            denetle(StokIstegi(urun_kod=urun.kod, **{a: s[a] for a in ("miktar", "en_az", "kutu_adedi", "hedef")},
                               birim=s["birim"] or ""), urun)
        except ValueError:   # hedef ya da kutudaki adet 0 yazılmış
            hata = "Hedef stok ve kutudaki adet sıfır olamaz."
        except IstekHatasi as istek_hatasi:
            hata = istek_hatasi.mesaj
    return {**s, "guncelleme": bool(eski), "hata": hata}


async def govde_oku(istek, en_cok=EN_COK_BAYT):
    icerik = bytearray()
    async for parca in istek.stream():
        icerik += parca
        if len(icerik) > en_cok:
            raise IstekHatasi(f"Dosya {en_cok // 1024 ** 2} MB'tan büyük olamaz.", 413)
    return bytes(icerik)


def adresleri_ekle(app, kaynak, urunu_bul):
    @app.get("/api/stok")
    def stok_listesi():
        return stok_satirlari(kaynak.siparis_db, kaynak.kullanici_db)

    @app.put("/api/stok")
    def stok_yaz(istek: StokIstegi):
        denetle(istek, urunu_bul(istek.urun_kod))
        depo.stoklari_yaz([istek.model_dump()], kaynak.kullanici_db)
        return {"mesaj": "Stok kaydedildi."}

    @app.delete("/api/stok/{urun_kod:path}")
    def stok_sil(urun_kod: str):
        if not depo.stok_sil(urun_kod, kaynak.kullanici_db):
            raise IstekHatasi("Bu ürün stok listesinde yok.", 404)
        return {"mesaj": "Ürün stok listesinden çıkarıldı."}

    @app.get("/api/stok/sablon")
    def stok_sablonu():
        return Response(sablon(depo.urunleri_getir(kaynak.siparis_db)), media_type=XLSX_TURU,
                        headers={"Content-Disposition": 'attachment; filename="tedariq_stok.xlsx"'})

    @app.post("/api/stok/dosya")
    async def dosya_oku(istek: Request, ad: str):
        """Yalnızca okur ve gösterir; kullanıcı onaylamadan stok değişmez."""
        icerik = await govde_oku(istek)
        try:
            satirlar = urunlere_bagla(satirlari_oku(icerik, ad), depo.urunleri_getir(kaynak.siparis_db))
        except DosyaOkunamadi as hata:
            raise IstekHatasi(str(hata)) from hata
        eskiler = {s["urun_kod"]: s for s in depo.stok_listesi(kaynak.kullanici_db)}
        sonuc, gorulen = [], {}
        for s in satirlar:
            kod = s["urun"].kod if s["urun"] else None
            satir = _onizleme_satiri(s, eskiler.get(kod))
            if kod in gorulen:   # hangisinin doğru olduğu bilinemez
                satir["hata"] = f"Bu ürün {gorulen[kod]}. satırda da var."
            elif kod:
                gorulen[kod] = s["satir"]
            sonuc.append(satir)
        return {"satirlar": sonuc, "hazir": sum(not s["hata"] for s in sonuc)}

    @app.put("/api/stok/toplu")
    def toplu_yaz(istek: TopluStokIstegi):
        urunler = {u.kod: u for u in depo.urunleri_getir(kaynak.siparis_db)}
        if len({s.urun_kod for s in istek.satirlar}) < len(istek.satirlar):
            raise IstekHatasi("Aynı ürün listede iki kez var. Hiçbir satır kaydedilmedi.")
        for s in istek.satirlar:
            if s.urun_kod not in urunler:
                raise IstekHatasi("Listede bulunmayan bir ürün var. Hiçbir satır kaydedilmedi.", 404)
            denetle(s, urunler[s.urun_kod])
        depo.stoklari_yaz([s.model_dump() for s in istek.satirlar], kaynak.kullanici_db)
        return {"mesaj": f"{len(istek.satirlar)} ürünün stoğu kaydedildi."}
