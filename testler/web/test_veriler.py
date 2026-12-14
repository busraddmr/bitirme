"""Sipariş dosyası yükleme: önizle, onayla, kaydet, veri değiştir. Her şey geçici klasöre yazılır."""
import hashlib
import io
import os
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from statistics import median

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook, load_workbook

from tedariq.veri import depo, kaynak
from tedariq.web.sunucu import uygulama_kur

BUGUN = date(2026, 12, 14)
DENEME_DOSYASI = Path(__file__).resolve().parents[2] / "veri" / "ornek" / "ornek_sirket.xlsx"
BASLIK = ["Ürün kodu", "Ürün adı", "Tedarikçi", "Miktar", "Birim", "Birim fiyat", "Para birimi", "Sipariş tarihi",
          "Planlanan teslim", "Gerçekleşen teslim"]


def siparis(firma="A", fiyat=10, gun=1, para="TL", kod="K/1", teslim=20):
    return [kod, "Boru", firma, 100, "adet", fiyat, para, datetime(2026, 1, gun), datetime(2026, 2, 20), datetime(2026, 2, teslim)]


def excel(*satirlar, baslik=BASLIK):
    kitap, cikti = Workbook(), io.BytesIO()
    for s in (baslik, *satirlar):
        kitap.active.append(s)
    kitap.save(cikti)
    return cikti.getvalue()


IKI_FIRMA = [siparis("A", 10 + i, i + 1) for i in range(5)] + [siparis("B", 20 + i, i + 1, teslim=10) for i in range(5)]


@pytest.fixture
def ortam(tmp_path):
    db = tmp_path / "s.db"
    depo.siparis_db_yaz([{"kod": "gf", "grup": "Verem", "ad": "İlaç", "doz": "1mg | tab", "birim": "tablet", "kutu": "",
                          "kutu_adetleri": "60"}], [], db)
    web = TestClient(uygulama_kur(db, tmp_path / "k.db", bugun=lambda: BUGUN))
    web.put("/api/stok", json={"urun_kod": "gf", "miktar": 5, "en_az": 1, "birim": "tablet"})
    return web, tmp_path


def yukle(web, icerik, ad="firma.xlsx", sayfa=None, **ek):
    """(istek gövdesi, dosya cevabı): ekranda onaylanan önerilen eşleştirmeyle."""
    dosya = web.post("/api/veriler/dosya", params={"ad": ad}, content=icerik)
    if dosya.status_code != 200:
        return None, dosya
    d = dosya.json()
    sayfa = sayfa or next(iter(d["sayfalar"]), None)
    sutunlar = web.post("/api/veriler/sutunlar", json={"dosya_no": d["dosya_no"], "sayfa": sayfa}).json()["sutunlar"]
    return {"dosya_no": d["dosya_no"], "sayfa": sayfa, "eslesme": {s["alan"]: s["sira"] for s in sutunlar if s["alan"]}, **ek}, dosya


def ozet(yol):
    return hashlib.sha256(Path(yol).read_bytes()).hexdigest()


def test_onizleme_kaydetmez_onay_kaydeder_ve_ornek_veri_degismez(ortam):
    web, klasor = ortam
    once = ozet(klasor / "s.db"), ozet(klasor / "k.db")
    istek, _ = yukle(web, excel(*IKI_FIRMA, siparis("A", 0)))
    o = web.post("/api/veriler/onizle", json=istek).json()
    assert (o["okunan"], o["alinan"], o["hazir"], o["para"]) == (11, 10, True, "TL") and o["cikan"][0]["satirlar"] == [12]
    assert not (klasor / "sirket").exists()

    assert web.post("/api/veriler/kaydet", json=istek).json()["acik"] == "sirket"
    u = web.get("/api/urunler").json()
    assert u["veri"]["yazi"] == "Kendi veriniz" and u["siparis_sayisi"] == 10 and u["para"] == "TL"
    # Ortanca fiyat elle: A 10..14 → 12, B 20..24 → 22. Fark 10 TL.
    c = web.post("/api/oneri", json={"urun_kod": "K/1", "miktar": 100, "birim": "adet", "stok": 20}).json()
    assert [(f["firma"], f["fiyat"]) for f in c["firmalar"]] == [("A", 12), ("B", 22)] and c["fiyat_birimi"] == "adet"
    assert c["hesap"]["net"] == 80 and c["gerekce"][0] == "Ortanca fiyatı en düşük: adet başına 12,00 TL."
    assert "$" not in str(c) and c["risk_notu"].startswith("Yeterli kayıt yok")

    # Stok, karar ve analiz de birlikte değişir; kodunda / olan ürün silinebilir.
    assert web.get("/api/stok").json() == []
    web.put("/api/stok", json={"urun_kod": "K/1", "miktar": 5, "en_az": 1, "birim": "adet"})
    assert web.delete("/api/stok/K%2F1").status_code == 200
    karar = web.post("/api/karar", json={"urun_kod": "K/1", "miktar": 100, "birim": "adet", "stok": 20, "secilen": "A"})
    assert karar.json()["durum"] == "Onaylandı" and len(web.get("/api/kararlar").json()) == 1
    assert (ozet(klasor / "s.db"), ozet(klasor / "k.db")) == once
    assert web.put("/api/veriler/secim", json={"ad": "ornek"}).status_code == 200
    assert web.get("/api/kararlar").json() == [] and [s["miktar"] for s in web.get("/api/stok").json()] == [5]


def test_yeniden_yukleme_once_uyarir_ve_stogu_korur(ortam):
    web, _ = ortam
    istek, _ = yukle(web, excel(*IKI_FIRMA))
    web.post("/api/veriler/kaydet", json=istek)
    web.put("/api/stok", json={"urun_kod": "K/1", "miktar": 5, "en_az": 1, "birim": "adet"})
    istek, _ = yukle(web, excel(siparis()))
    assert web.post("/api/veriler/onizle", json=istek).json()["eski"]["siparis"] == 10
    assert web.post("/api/veriler/kaydet", json=istek).status_code == 409
    assert web.get("/api/urunler").json()["siparis_sayisi"] == 10
    assert web.post("/api/veriler/kaydet", json={**istek, "uzerine_yaz": True}).status_code == 200
    assert web.get("/api/urunler").json()["siparis_sayisi"] == 1 and len(web.get("/api/stok").json()) == 1


def test_yarida_kalan_yazma_eski_veriyi_bozmaz(ortam, monkeypatch):
    web, klasor = ortam
    istek, _ = yukle(web, excel(*IKI_FIRMA))
    web.post("/api/veriler/kaydet", json=istek)
    once = ozet(klasor / "sirket" / "tedariq.db")
    istek, _ = yukle(web, excel(siparis()))

    def kopar(*_):
        raise PermissionError("disk")
    monkeypatch.setattr(depo.os, "replace", kopar)
    c = web.post("/api/veriler/kaydet", json={**istek, "uzerine_yaz": True})
    assert c.status_code == 500 and "Eski veriniz değişmedi" in c.json()["mesaj"]
    assert ozet(klasor / "sirket" / "tedariq.db") == once


def test_karisik_para_birimi_kaydedilmez(ortam):
    web, klasor = ortam
    istek, _ = yukle(web, excel(siparis(), siparis(para="USD")))
    o = web.post("/api/veriler/onizle", json=istek).json()
    assert not o["hazir"] and "birden fazla para birimi" in o["engel"]
    assert web.post("/api/veriler/kaydet", json=istek).status_code == 422 and not (klasor / "sirket").exists()


def test_eksik_sutun_belirsiz_tarih_ve_bozuk_dosya(ortam):
    web, _ = ortam
    istek, _ = yukle(web, excel(siparis()[:-1], baslik=BASLIK[:-1]))
    c = web.post("/api/veriler/onizle", json=istek)
    assert c.status_code == 422 and "Gerçekleşen teslim" in c.json()["mesaj"]
    s = siparis()
    s[7] = "03.04.2025"
    istek, _ = yukle(web, excel(s))
    assert web.post("/api/veriler/kaydet", json=istek).status_code == 422
    assert web.post("/api/veriler/kaydet", json={**istek, "bicimler": {"siparis": "gun_ay"}}).status_code == 200
    _, cevap = yukle(web, b"bozuk")
    assert cevap.status_code == 422 and "açamadık" in cevap.json()["mesaj"]
    assert web.post("/api/veriler/onizle", json=istek).status_code == 409   # kayıttan sonra dosya bırakılır


def test_gecersiz_eslesme_reddedilir(ortam):
    web, _ = ortam
    istek, _ = yukle(web, excel(siparis()))
    for bozuk in ({"firma": 99}, {"yok": 1}, {"firma": 0}):
        assert web.post("/api/veriler/onizle", json={**istek, "eslesme": {**istek["eslesme"], **bozuk}}).status_code == 422


def test_yuklenmemis_veri_acilamaz_ve_eski_sekme_yazamaz(ortam):
    web, _ = ortam
    assert web.put("/api/veriler/secim", json={"ad": "sirket"}).status_code == 404
    assert web.put("/api/veriler/secim", json={"ad": "../x"}).status_code == 404
    eski = {"X-Veri-Surumu": web.get("/api/urunler").json()["veri"]["surum"]}
    assert web.get("/api/stok", headers=eski).status_code == 200
    istek, _ = yukle(web, excel(siparis()))
    web.post("/api/veriler/kaydet", json=istek)
    c = web.put("/api/stok", headers=eski, json={"urun_kod": "gf", "miktar": 5, "en_az": 1, "birim": "tablet"})
    assert c.status_code == 409 and "yenileyin" in c.json()["mesaj"]


def test_secim_site_yeniden_acilinca_hatirlanir(ortam):
    web, klasor = ortam
    istek, _ = yukle(web, excel(siparis()))
    web.post("/api/veriler/kaydet", json=istek)
    yeni = TestClient(uygulama_kur(klasor / "s.db", klasor / "k.db", bugun=lambda: BUGUN))
    assert yeni.get("/api/veriler").json()["acik"] == "sirket"
    os.remove(klasor / "sirket" / "tedariq.db")   # veri silinirse örnek veriye dönülür
    assert yeni.get("/api/veriler").json()["acik"] == "ornek"


def test_deneme_dosyasi_uyarir_ve_sirket_verisi_sayilmaz(ortam, monkeypatch):
    web, klasor = ortam
    icerik = excel(*IKI_FIRMA)
    monkeypatch.setattr(kaynak, "DENEME_OZETLERI", {hashlib.sha256(icerik).hexdigest()})
    istek, dosya = yukle(web, icerik)
    uyari = "Bu bir deneme dosyasıdır, gerçek şirket verisi değildir."
    assert dosya.json()["uyari"] == web.post("/api/veriler/onizle", json=istek).json()["uyari"] == uyari
    assert web.post("/api/veriler/kaydet", json=istek).json()["acik"] == "deneme"
    assert web.get("/api/urunler").json()["veri"]["yazi"].startswith("Deneme verisi")
    assert not (klasor / "sirket" / "tedariq.db").exists()


@pytest.mark.skipif(not DENEME_DOSYASI.exists(), reason="Deneme dosyası GitHub'da yoktur.")
def test_deneme_dosyasi_bastan_sona(ortam):
    """Global Fund kayıtlarından hazırlanmış dosya; Stok sayfası sentetik olduğu için okunmaz."""
    web, _ = ortam
    icerik = DENEME_DOSYASI.read_bytes()
    istek, dosya = yukle(web, icerik, DENEME_DOSYASI.name, "GecmisSiparisler", sabit={"birim": "adet"})
    assert dosya.json()["uyari"]
    o = web.post("/api/veriler/onizle", json=istek).json()
    assert o["hazir"] and o["okunan"] == 2785 == o["alinan"] + sum(c["sayi"] for c in o["cikan"])
    assert web.post("/api/veriler/kaydet", json=istek).json()["acik"] == "deneme"

    # Aynı hesap uygulama kodu kullanılmadan, doğrudan dosyadan yapılır.
    kitap = load_workbook(io.BytesIO(icerik), read_only=True, data_only=True)
    ham = [s for s in kitap["GecmisSiparisler"].iter_rows(min_row=2, values_only=True)]
    # Bu dosyada son 3 yılda iki yeterli firması olan ürün yok; site de bütün kayıtları kullanır.
    fiyatlar = defaultdict(lambda: defaultdict(list))
    for s in {s for s in ham if s[3] > 0 and s[4] > 0 and s[8] >= s[6] and s[7] >= s[6]}:
        fiyatlar[s[1]][s[2]].append(s[4])
    urun, firmalar = next((u, f) for u, f in sorted(fiyatlar.items()) if sum(len(x) >= 5 for x in f.values()) >= 2)
    agirlik = {"fiyat": 100, "sure": 0, "teslim": 0}
    c = web.post("/api/oneri", json={"urun_kod": urun, "miktar": 1000, "birim": "adet", "stok": 0, "agirlik": agirlik}).json()
    beklenen = sorted((median(x), ad) for ad, x in firmalar.items() if len(x) >= 5)
    assert \
        [f["firma"] for f in c["firmalar"]] == [ad for _, ad in beklenen]
    assert [f["fiyat"] for f in c["firmalar"]] == pytest.approx([f for f, _ in beklenen])
    assert c["oneri"] == beklenen[0][1] and c["donem_baslangici"] is None and "sınanmadı" in c["risk_notu"] and "%" not in c["risk_notu"]
