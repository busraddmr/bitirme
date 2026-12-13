"""Stok dosyası, alım listesi, karar, analiz ve risk adresleri. Kayıtlar test için yazıldı."""
import io
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook

from tedariq.veri import depo
from tedariq.web.sunucu import uygulama_kur

BUGUN = date(2026, 12, 13)
KOD = "abc123"


def siparis(no, firma, gun, fiyat, gec):
    s = date.fromisoformat(gun)
    plan = s + timedelta(days=60)
    return {"kayit_no": no, "siparis_no": f"S{no}", "urun_kod": KOD, "firma": firma, "araci": "", "ulke": "Kenya",
            "navlun": "", "miktar": 6000 + no % 5, "fiyat": fiyat, "kutu": "Bottle - 60", "adet": 60, "kutu_miktari": 100,
            "kutu_fiyati": fiyat * 60, "siparis": gun, "planlanan": plan.isoformat(),
            "gerceklesen": (plan + timedelta(days=5 if gec else -5)).isoformat()}


def kur(tmp_path, n):
    """Ucuz firma hep zamanında, Pahalı firma hep geç teslim eder."""
    urun = {"kod": KOD, "grup": "Verem", "ad": "İlaç", "doz": "300mg | tab", "birim": "tablet", "kutu": "",
            "kutu_adetleri": "60;100"}
    gunler = [(date(2024, 1, 1) + timedelta(days=i % 700)).isoformat() for i in range(n)]
    db = tmp_path / "s.db"
    depo.siparis_db_yaz([urun], [siparis(i, "Pahalı" if i % 2 else "Ucuz", g, .02 if i % 2 else .01, i % 2)
                                 for i, g in enumerate(gunler)], db)
    return TestClient(uygulama_kur(db, tmp_path / "k.db", bugun=lambda: BUGUN))


@pytest.fixture
def web(tmp_path):
    return kur(tmp_path, 40)


def stok_ekle(web, **ek):
    cevap = web.put("/api/stok", json={"urun_kod": KOD, "miktar": 5, "en_az": 10, "birim": "kutu", "kutu_adedi": 60,
                                       "hedef": 100, **ek})
    assert cevap.status_code == 200, cevap.json()


def excel(*satirlar):
    kitap, cikti = Workbook(), io.BytesIO()
    for s in satirlar:
        kitap.active.append(s)
    kitap.save(cikti)
    return cikti.getvalue()


def yukle(web, icerik, ad="stok.xlsx"):
    return web.post("/api/stok/dosya", params={"ad": ad}, content=icerik)


BASLIK = ["Ürün kodu", "Stok", "En az", "Hedef", "Birim", "Kutudaki adet"]


# --- stok dosyası ---
def test_dosya_once_gosterilir_onaylaninca_kaydedilir(web):
    c = yukle(web, excel(BASLIK, [KOD, 5, 10, 100, "kutu", 60], ["yok", 1, 1, None, "kutu", None])).json()
    assert c["hazir"] == 1 and c["satirlar"][1]["urun"] is None and "bulamadık" in c["satirlar"][1]["hata"]
    assert web.get("/api/stok").json() == []   # okumak kaydetmek değildir
    s = c["satirlar"][0]
    satir = {"urun_kod": s["urun"]["kod"], **{a: s[a] for a in ("miktar", "en_az", "hedef", "birim", "kutu_adedi")}}
    assert "1 ürünün" in web.put("/api/stok/toplu", json={"satirlar": [satir]}).json()["mesaj"]
    assert web.get("/api/stok").json()[0]["hedef"] == 100
    # Yalnızca stok sütunu olan yeni dosya, eski en az ve hedef bilgisini silmez.
    s = yukle(web, excel(["Ürün kodu", "Stok"], [KOD, 50])).json()["satirlar"][0]
    assert (s["hata"], s["guncelleme"], s["miktar"], s["en_az"], s["hedef"]) == (None, True, 50, 10, 100)


@pytest.mark.parametrize("satir, hata", [
    ([KOD, 5, None, None, "kutu", 60], "En az"), ([KOD, 5, 10, 10, "kutu", 60], "Hedef stok"),
    ([KOD, 5, 10, None, "kutu", None], "Kutuda kaç"), ([KOD, 5, 10, None, None, None], "Kaç kutu"),
    ([KOD, 5.5, 10, None, "kutu", 60], "tam sayı"), ([KOD, 5, 10, 0, "kutu", 60], "sıfır"),
    ([KOD, 10**12, 10, None, "kutu", 60], "büyük")])
def test_hatali_satir_nedeniyle_gosterilir(web, satir, hata):
    c = yukle(web, excel(BASLIK, satir)).json()
    assert c["hazir"] == 0 and hata in c["satirlar"][0]["hata"]


def test_dosyada_iki_kez_yazilan_urun(web):
    c = yukle(web, excel(BASLIK, [KOD, 5, 1, None, "kutu", 60], [KOD, 6, 1, None, "kutu", 60])).json()
    assert c["hazir"] == 1 and "2. satırda" in c["satirlar"][1]["hata"]


def test_bozuk_ve_buyuk_dosya(web):
    assert yukle(web, b"bozuk").status_code == 422
    assert yukle(web, b"x" * (5 * 1024 * 1024 + 1)).status_code == 413


def test_toplu_yazma_ya_hep_ya_hic(web):
    iyi = {"urun_kod": KOD, "miktar": 5, "en_az": 10, "birim": "kutu", "kutu_adedi": 60}
    for kotu in ({**iyi}, {**iyi, "urun_kod": "yok"}):
        assert web.put("/api/stok/toplu", json={"satirlar": [iyi, kotu]}).status_code in (404, 422)
    assert web.get("/api/stok").json() == []


def test_sablon_iner(web):
    c = web.get("/api/stok/sablon")
    assert c.status_code == 200 and "tedariq_stok.xlsx" in c.headers["content-disposition"]
    assert yukle(web, c.content).status_code == 422   # boş şablonda stok yazılmış satır yok


# --- alım listesi ---
def test_azalan_urun_hazir_oneriyle_gelir(web):
    assert web.get("/api/alim-listesi").json() == {"stok_sayisi": 0, "satirlar": []}
    stok_ekle(web)
    s = web.get("/api/alim-listesi").json()["satirlar"][0]
    assert s["bekliyor"] and s["oneri"]["oneri"] == "Ucuz"
    assert s["oneri"]["hesap"]["metin"].startswith("100 − 5 = 95 kutu")


def test_stok_yeterliyse_ya_da_hedef_yoksa(web):
    stok_ekle(web, miktar=11)
    assert web.get("/api/alim-listesi").json() == {"stok_sayisi": 1, "satirlar": []}
    stok_ekle(web, hedef=None)
    s = web.get("/api/alim-listesi").json()["satirlar"][0]
    assert s["bekliyor"] and s["oneri"] is None   # miktar tahmin edilmez


# --- karar ---
def karar(web, secilen, neden="", **ek):
    return web.post("/api/karar", json={"urun_kod": KOD, "miktar": 100, "birim": "kutu", "kutu_adedi": 60,
                                        "secilen": secilen, "neden": neden, **ek})


def test_onay_listeden_dusurur_stok_degisince_geri_getirir(web):
    stok_ekle(web)
    c = karar(web, "Ucuz").json()
    assert c == {"durum": "Onaylandı", "mesaj": "Kararınız kaydedildi. Sipariş gönderilmedi."}
    s = web.get("/api/alim-listesi").json()["satirlar"][0]
    assert s["bekliyor"] is False and s["son_karar"]["secilen"] == "Ucuz"
    stok_ekle(web, miktar=3)
    assert web.get("/api/alim-listesi").json()["satirlar"][0]["bekliyor"] is True


def test_baska_firma_ve_ret_neden_ister(web):
    stok_ekle(web)
    for secilen, durum in (("Pahalı", "Başka firma seçildi"), (None, "Reddedildi")):
        assert karar(web, secilen, " ").json()["eksik"] == "neden"
        assert karar(web, secilen, "Güncel fiyatı iyi").json()["durum"] == durum
    liste = web.get("/api/kararlar").json()
    assert [k["durum"] for k in liste] == ["Reddedildi", "Başka firma seçildi"]
    ayrinti = web.get(f"/api/kararlar/{liste[1]['no']}").json()
    assert ayrinti["ayrinti"]["oneri"] == "Ucuz" and ayrinti["neden"] == "Güncel fiyatı iyi"
    assert web.get("/api/kararlar/99").status_code == 404


def test_gecersiz_karar_kaydedilmez(web):
    stok_ekle(web)
    assert karar(web, "Uydurma", "x").status_code == 422
    assert karar(web, "Ucuz", miktar=1).status_code == 422   # stok yeterli, alım yok
    assert web.get("/api/kararlar").json() == []


# --- geçmiş alım analizi ---
def test_analiz_kayitlara_dayanir(web):
    c = web.get("/api/gecmis-analizi").json()
    assert c["incelenen"] == 40 and c["pahali"] > 0
    u = c["urunler"][0]
    assert u["urun"]["kod"] == KOD and {b["ucuz_firma"] for b in u["bulgular"]} == {"Ucuz"}
    satirlar = [s for b in u["bulgular"] for s in b["siparisler"]]
    assert u["fark"] == pytest.approx(sum(s["miktar"] * (.02 - .01) for s in satirlar))
    assert all(s["kayit_no"] % 2 == 1 and all(n % 2 == 0 for n in s["dayanak"]) for s in satirlar)


# --- gecikme riski ---
def oneri(web, **ek):
    return web.post("/api/oneri", json={"urun_kod": KOD, "miktar": 100, "birim": "kutu", "kutu_adedi": 60, "stok": 0,
                                        **ek}).json()


def test_ulke_secilmeden_ya_da_kayit_azken_risk_yazilmaz(web):
    assert "ülkesini seçin" in oneri(web)["risk_notu"]
    assert web.put("/api/ayar", json={"ulke": "Atlantis"}).status_code == 422
    web.put("/api/ayar", json={"ulke": "Kenya"})
    c = oneri(web)
    assert "en az 1.000 sipariş" in c["risk_notu"] and all(f["risk"] is None for f in c["firmalar"])


def test_risk_nedenle_gelir_ve_sirayi_degistirmez(tmp_path):
    web = kur(tmp_path, 1200)
    once = oneri(web)
    web.put("/api/ayar", json={"ulke": "Kenya"})
    c = oneri(web)
    assert [(f["firma"], f["puan"]) for f in c["firmalar"]] == [(f["firma"], f["puan"]) for f in once["firmalar"]]
    risk = {f["firma"]: f["risk"] for f in c["firmalar"]}
    assert risk["Pahalı"]["duzey"] == "yüksek" and "firma" in risk["Pahalı"]["artiran"]
    # Risk sınırı siparişlerin üçte biridir; yarısı aynı olan veride Ucuz "düşük" ya da "orta" çıkabilir.
    assert risk["Ucuz"]["duzey"] != "yüksek" and "firma" in risk["Ucuz"]["azaltan"]
    assert "sıralamayı değiştirmez" in c["risk_notu"]
