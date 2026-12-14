"""Sunucu adresleri: başarılı ve hatalı istekler. Veriler test için yazıldı, gerçek dosyalara dokunulmaz."""
import sys
from datetime import date
from types import ModuleType

import pytest
from fastapi.testclient import TestClient

from tedariq.ortak.modeller import Eslesme, Talep, TalepYorumu
from tedariq.veri import depo
from tedariq.web.sunucu import uygulama_kur

BUGUN = date(2026, 12, 13)


def urun(kod, birim="tablet", adetler="60;672"):
    return {"kod": kod, "grup": "Verem", "ad": f"İlaç {kod}", "doz": "300mg | tab", "birim": birim,
            "kutu": "" if birim == "tablet" else "Vial - 10", "kutu_adetleri": adetler if birim == "tablet" else ""}


def siparisler(kod, firma, n, baslangic, fiyat, gun):
    return [{"kayit_no": baslangic + i, "siparis_no": "S", "urun_kod": kod, "firma": firma, "araci": "", "ulke": "",
             "navlun": "", "miktar": 6000, "fiyat": fiyat, "kutu": "Bottle - 60", "adet": 60, "kutu_miktari": 100,
             "kutu_fiyati": fiyat * 60, "siparis": f"2026-01-{i + 1:02d}", "planlanan": "2026-03-01",
             "gerceklesen": f"2026-02-{gun:02d}"} for i in range(n)]


@pytest.fixture
def yollar(tmp_path):
    db = tmp_path / "s.db"
    depo.siparis_db_yaz(
        [urun("cok"), urun("tek"), urun("bos"), urun("igne", "kutu")],
        siparisler("cok", "Ucuz", 7, 100, .01, 20) + siparisler("cok", "Hızlı", 6, 200, .02, 10)
        + siparisler("cok", "Yeni", 2, 300, .005, 5) + siparisler("tek", "Ucuz", 6, 400, .01, 20)
        + siparisler("igne", "Ucuz", 6, 500, 5, 20) + siparisler("igne", "Hızlı", 6, 600, 6, 10), db)
    return db, tmp_path / "k.db"


@pytest.fixture
def web(yollar):
    return TestClient(uygulama_kur(*yollar, bugun=lambda: BUGUN))


def iste(web, **ek):
    govde = {"urun_kod": "cok", "miktar": 1000, "birim": "kutu", "kutu_adedi": 672, "stok": 200, **ek}
    return web.post("/api/oneri", json={k: v for k, v in govde.items() if v is not None})


# --- ürünler ---
def test_urunler(web):
    cevap = web.get("/api/urunler").json()
    assert len(cevap["urunler"]) == 4 and cevap["siparis_sayisi"] == 33


def test_veri_yoksa_ne_yapilacagi_soylenir(tmp_path):
    cevap = TestClient(uygulama_kur(tmp_path / "yok.db", tmp_path / "k.db")).get("/api/urunler")
    assert cevap.status_code == 503 and "tedariq.veri.hazirla" in cevap.json()["mesaj"]


# --- stok ---
def test_stok_ekle_listele_sil(web):
    assert web.get("/api/stok").json() == []
    web.put("/api/stok", json={"urun_kod": "cok", "miktar": 11, "en_az": 10, "birim": "tablet"})
    web.put("/api/stok", json={"urun_kod": "tek", "miktar": 10, "en_az": 10, "birim": "tablet"})
    liste = web.get("/api/stok").json()
    assert [(s["urun"]["kod"], s["azaldi"]) for s in liste] == [("tek", True), ("cok", False)]
    assert web.delete("/api/stok/tek").status_code == 200
    assert web.delete("/api/stok/tek").status_code == 404


@pytest.mark.parametrize("ek, kod", [
    ({"miktar": -1}, 422), ({"en_az": -1}, 422), ({"miktar": 1.5}, 422), ({"urun_kod": "yok"}, 404),
    ({"birim": "kutu"}, 422), ({"birim": "flakon"}, 422)])
def test_hatali_stok_kaydedilmez(web, ek, kod):
    cevap = web.put("/api/stok", json={"urun_kod": "cok", "miktar": 1, "en_az": 1, "birim": "tablet", **ek})
    assert cevap.status_code == kod and cevap.json()["mesaj"]
    assert web.get("/api/stok").json() == []


# --- öneri ---
def test_oneri_hesabi_ve_siralamasi(web):
    c = iste(web).json()
    assert c["hesap"]["net"] == 537600 and c["hesap"]["net_kutu"] == 800
    assert c["hesap"]["metin"] == "1.000 − 200 = 800 kutu satın alınmalı (537.600 tablet)"
    assert c["oneri"] == c["firmalar"][0]["firma"] and len(c["firmalar"]) == 2
    assert [f["firma"] for f in c["az_kayit"]] == ["Yeni"]
    assert c["fiyat_birimi"] == "672 tabletlik kutu"
    ucuz = next(f for f in c["firmalar"] if f["firma"] == "Ucuz")
    assert ucuz["fiyat"] == pytest.approx(6.72)
    assert any("672 adetlik kutu satmamış" in u for u in ucuz["uyarilar"])


def test_agirlik_sirayi_degistirir(web):
    assert iste(web, agirlik={"fiyat": 100, "sure": 0, "teslim": 0}).json()["oneri"] == "Ucuz"
    assert iste(web, agirlik={"fiyat": 0, "sure": 100, "teslim": 0}).json()["oneri"] == "Hızlı"
    assert iste(web, agirlik={"fiyat": 0, "sure": 0, "teslim": 0}).status_code == 422


def test_tabletle_talep_bin_tablet_fiyatiyla_gosterilir(web):
    c = iste(web, birim="tablet", kutu_adedi=None, miktar=1000, stok=0).json()
    assert c["fiyat_birimi"] == "1.000 tablet" and c["hesap"]["net"] == 1000
    assert c["hesap"]["net_kutu"] is None


def test_tabletle_talep_kutuya_yukari_yuvarlanir(web):
    h = iste(web, birim="tablet", kutu_adedi=60, miktar=1000, stok=0).json()["hesap"]
    assert h["net_kutu"] == 17 and "17 kutu" in h["metin"]


def test_kutu_birimli_urun(web):
    c = iste(web, urun_kod="igne", kutu_adedi=None).json()
    assert c["hesap"]["metin"] == "1.000 − 200 = 800 kutu satın alınmalı" and c["fiyat_birimi"] == "kutu"


def test_stok_listesi_kullanilir_ve_birimi_cevrilir(web):
    web.put("/api/stok", json={"urun_kod": "cok", "miktar": 672, "en_az": 0, "birim": "tablet"})
    h = iste(web, stok=None).json()["hesap"]
    assert h["stok"] == 672 and h["net"] == 999 * 672 and h["net_kutu"] == 999


def test_stok_yeterliyse_alim_onerilmez(web):
    c = iste(web, stok=1200).json()
    assert c["alim_gerekli"] is False and "firmalar" not in c
    assert c["mesaj"] == "Elinizdeki 1.200 kutu bu ihtiyacı karşılıyor. Satın alma önermiyoruz."


@pytest.mark.parametrize("cikan, eksik, soru", [
    ("urun_kod", "urun", "Hangi ürün"), ("miktar", "miktar", "Ne kadar"), ("birim", "birim", "Kaç kutu"),
    ("stok", "stok", "Elinizde kaç kutu var?"), ("kutu_adedi", "kutu_adedi", "Kutuda kaç tablet var?")])
def test_eksik_bilgide_oneri_uretilmez(web, cikan, eksik, soru):
    cevap = iste(web, **{cikan: None})
    assert cevap.status_code == 422
    assert cevap.json()["eksik"] == eksik and soru in cevap.json()["mesaj"]
    assert "firmalar" not in cevap.json()


@pytest.mark.parametrize("ek, kod", [
    ({"urun_kod": "yok"}, 404), ({"miktar": 0}, 422), ({"miktar": "çok"}, 422), ({"stok": -1}, 422),
    ({"son_tarih": "2026-12-12"}, 422), ({"son_tarih": "yarın"}, 422)])
def test_hatali_oneri_istegi(web, ek, kod):
    cevap = iste(web, **ek)
    assert cevap.status_code == kod and cevap.json()["mesaj"]


def test_tek_firma_ve_hic_siparis(web):
    tek = iste(web, urun_kod="tek").json()
    assert tek["oneri"] is None and "Karşılaştıracak başka firma yok." in tek["uyarilar"]
    bos = iste(web, urun_kod="bos").json()
    assert bos["oneri"] is None and bos["firmalar"] == [] and "geçmiş alım yok" in bos["uyarilar"][0]


def test_gosterilen_her_kayit_veritabaninda_var(web, yollar):
    c = iste(web).json()
    gercek = {s["kayit_no"]: s["firma"] for s in depo.siparisleri_getir("cok", yollar[0])}
    firmalar = c["firmalar"] + c["az_kayit"]
    assert all(1 <= len(f["son_siparisler"]) <= 5 for f in firmalar)
    for f in firmalar:
        assert all(gercek[s["kayit_no"]] == f["firma"] for s in f["son_siparisler"])


def test_firmanin_tum_siparisleri(web):
    c = web.get("/api/siparisler", params={"urun_kod": "cok", "firma": "Ucuz"}).json()
    assert len(c) == 7 and c[0]["kayit_no"] == 106
    assert web.get("/api/siparisler", params={"urun_kod": "cok", "firma": "Yok"}).json() == []
    assert web.get("/api/siparisler", params={"urun_kod": "cok"}).status_code == 422


# --- cümleyle talep ---
def test_dil_parcasi_yoksa_coker_degil_bildirir(web, monkeypatch):
    monkeypatch.setitem(sys.modules, "tedariq.dil.servis", None)
    cevap = web.post("/api/yorumla", json={"metin": "ilaç"})
    assert cevap.status_code == 503 and "henüz hazır değil" in cevap.json()["mesaj"]
    assert web.get("/api/urunler").json()["dil_hazir"] is False


def test_dil_parcasi_varsa_cagrilir(web, monkeypatch):
    sahte = ModuleType("tedariq.dil.servis")
    sahte.talebi_yorumla = lambda metin, urunler, bugun: TalepYorumu(
        talep=Talep(ham_metin=f"{metin}|{len(urunler)}|{bugun}"),
        eslesme=Eslesme(durum="bulunamadi", gerekce="test"))
    monkeypatch.setitem(sys.modules, "tedariq.dil.servis", sahte)
    assert web.post("/api/yorumla", json={"metin": "x"}).json()["talep"]["ham_metin"] == "x|4|2026-12-13"
    assert web.post("/api/yorumla", json={"metin": ""}).status_code == 422


# --- değişmeyen kurallar ---
def test_siparis_olusturan_adres_yok(web):
    yollar = web.get("/openapi.json").json()["paths"]
    yazan = {(y, m) for y, islem in yollar.items() for m in islem if m != "get"}
    assert yazan == {("/api/stok", "put"), ("/api/stok/{urun_kod}", "delete"), ("/api/oneri", "post"),
                     ("/api/yorumla", "post"), ("/api/stok/dosya", "post"), ("/api/stok/toplu", "put"),
                     ("/api/karar", "post"), ("/api/ayar", "put"), ("/api/veriler/dosya", "post"),
                     ("/api/veriler/sutunlar", "post"), ("/api/veriler/onizle", "post"),
                     ("/api/veriler/kaydet", "post"), ("/api/veriler/secim", "put")}


def test_baska_site_adiyla_erisim_reddedilir(web):
    assert web.get("/api/urunler", headers={"host": "kotu.example"}).status_code == 400


# --- dönem ---
def test_donem_bildirilir_ve_dayanak_listesi_ayni_donemdir(yollar):
    web = TestClient(uygulama_kur(*yollar, bugun=lambda: BUGUN))
    c = iste(web).json()
    assert c["donem_baslangici"] == "2023-12-14" and not any("Son 3 yılda" in u for u in c["uyarilar"])
    sorgu = {"urun_kod": "cok", "firma": "Ucuz"}
    assert len(web.get("/api/siparisler", params=sorgu).json()) == 7
    assert len(web.get("/api/siparisler", params={**sorgu, "baslangic": "2026-01-05"}).json()) == 3


def test_yeni_siparis_yetmezse_eski_kayit_uyarisi(yollar):
    c = iste(TestClient(uygulama_kur(*yollar, bugun=lambda: date(2031, 1, 1)))).json()
    assert c["donem_baslangici"] is None and len(c["firmalar"]) == 2
    assert any("Son 3 yılda" in u for u in c["uyarilar"])
