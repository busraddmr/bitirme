"""Alım listesi, kararlar, geçmiş alım analizi ve teslim ülkesi adresleri.

Karar yalnızca kaydedilir; hiçbir adres sipariş oluşturmaz ya da göndermez.
"""
from tedariq.karar.gecmis import gecmis_analizi, urune_gore
from tedariq.veri import depo, kararlar
from tedariq.web.istekler import AyarIstegi, IstekHatasi, KararIstegi, OneriIstegi
from tedariq.web.stok import stok_satirlari

ONAY, BASKA, RET = "Onaylandı", "Başka firma seçildi", "Reddedildi"


def _karar_durumu(oneri, secilen, neden):
    if not oneri["alim_gerekli"]:
        raise IstekHatasi("Stok yeterli olduğu için karar verilecek bir alım yok.")
    if secilen is not None and secilen not in {f["firma"] for f in oneri["firmalar"] + oneri["az_kayit"]}:
        raise IstekHatasi("Seçilen firma bu ürünün kayıtlarında yok.")
    durum = RET if secilen is None else ONAY if secilen == oneri["oneri"] else BASKA
    if durum != ONAY and not neden:
        raise IstekHatasi("Kısa bir neden yazın.", eksik="neden")
    return durum


def _karar_ozeti(k):
    o = k["ayrinti"]["oneri"]
    return {**{a: k[a] for a in ("no", "tarih", "urun_kod", "durum", "onerilen", "secilen", "neden")},
            "urun": o["urun"], "hesap": o["hesap"]["metin"]}


def adresleri_ekle(app, kaynak, bugun, oneri_uret):
    def alim_satiri(stok, karar):
        """Azalan bir ürün için hazır öneri. Hedef yazılmadıysa miktar tahmin edilmez."""
        satir = {"stok": stok, "son_karar": karar, "istek": None, "oneri": None,
                 # Karardan sonra stok değişmediyse ürün için yapılacak bir şey kalmamıştır.
                 "bekliyor": not karar or karar["stok_miktari"] != stok["miktar"]}
        if stok["hedef"] and satir["bekliyor"]:
            istek = OneriIstegi(urun_kod=stok["urun_kod"], miktar=stok["hedef"], birim=stok["birim"],
                                kutu_adedi=stok["kutu_adedi"])
            satir |= {"istek": istek, "oneri": oneri_uret(istek)}
        return satir

    @app.get("/api/alim-listesi")
    def alim_listesi():
        stoklar = stok_satirlari(kaynak.siparis_db, kaynak.kullanici_db)
        son_karar = {}
        for k in kararlar.kararlari_getir(kaynak.kullanici_db):
            son_karar.setdefault(k["urun_kod"], {a: k[a] for a in ("tarih", "durum", "secilen", "stok_miktari")})
        return {"stok_sayisi": len(stoklar),
                "satirlar": [alim_satiri(s, son_karar.get(s["urun_kod"])) for s in stoklar if s["azaldi"]]}

    @app.post("/api/karar")
    def karar_ver(istek: KararIstegi):
        talep = OneriIstegi(**istek.model_dump(exclude={"secilen", "neden"}))
        oneri, neden = oneri_uret(talep), istek.neden.strip()
        durum = _karar_durumu(oneri, istek.secilen, neden)
        stok = depo.stok_getir(istek.urun_kod, kaynak.kullanici_db)
        oneri = {**oneri, "urun": oneri["urun"].model_dump()}
        kararlar.karar_yaz({"tarih": bugun().isoformat(), "urun_kod": istek.urun_kod, "durum": durum,
                            "onerilen": oneri["oneri"], "secilen": istek.secilen, "neden": neden,
                            "stok_miktari": stok["miktar"] if stok else None,
                            "ayrinti": {"istek": talep.model_dump(mode="json"), "oneri": oneri}}, kaynak.kullanici_db)
        return {"durum": durum, "mesaj": "Kararınız kaydedildi. Sipariş gönderilmedi."}

    @app.get("/api/kararlar")
    def karar_listesi():
        return [_karar_ozeti(k) for k in kararlar.kararlari_getir(kaynak.kullanici_db)]

    @app.get("/api/kararlar/{no}")
    def karar_ayrintisi(no: int):
        karar = next((k for k in kararlar.kararlari_getir(kaynak.kullanici_db) if k["no"] == no), None)
        if not karar:
            raise IstekHatasi("Bu karar kaydı yok.", 404)
        return {**_karar_ozeti(karar), "ayrinti": karar["ayrinti"]["oneri"]}

    @app.get("/api/gecmis-analizi")
    def analiz():
        sonuc = gecmis_analizi(depo.tum_siparisler(kaynak.siparis_db), bugun())
        katalog = {u.kod: u for u in depo.urunleri_getir(kaynak.siparis_db)}
        urunler = [{**u, "urun": katalog[u["urun_kod"]]} for u in urune_gore(sonuc.pop("bulgular"))]
        return {**sonuc, "urunler": urunler}

    @app.get("/api/ayar")
    def ayar():
        return {"ulke": kararlar.ayar_getir("ulke", kaynak.kullanici_db), "ulkeler": depo.ulkeler(kaynak.siparis_db)}

    @app.put("/api/ayar")
    def ayar_yaz(istek: AyarIstegi):
        if istek.ulke and istek.ulke not in depo.ulkeler(kaynak.siparis_db):
            raise IstekHatasi("Bu ülke kayıtlarda yok.", eksik="ulke")
        kararlar.ayar_yaz("ulke", istek.ulke, kaynak.kullanici_db)
        return {"mesaj": "Teslim ülkesi kaydedildi."}
