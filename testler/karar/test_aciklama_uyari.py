"""Öneri cümleleri ve uyarılar."""
from datetime import date

from tedariq.karar.aciklama import bicim, gerekce
from tedariq.karar.uyarilar import firma_uyarilari, genel_uyarilar, stok_azaldi

BUGUN = date(2026, 12, 13)


def firma(**ek):
    return {"firma": "A", "siparis_sayisi": 10, "zamaninda": 4, "oran": .4, "fiyat": 1.0, "gun": 30,
            "son_fiyat": 1.0, "son_tarih": "2026-06-01", "kutu_boylari": [60], "puan": 90, **ek}


def test_turkce_sayi_bicimi():
    assert bicim(47400) == "47.400,00" and bicim(1234.5, 1) == "1.234,5"


def test_gerekce_sayilari_tablodan_gelir():
    metin = " ".join(gerekce([firma(fiyat=2.0), firma(firma="B", gun=50, puan=80)], 10, "10 tabletlik kutu"))
    assert "(B) 10 tabletlik kutu başına 10,00 $ fazla" in metin
    assert "ortanca 30 gün" in metin
    assert "10 siparişinin 4 tanesini" in metin


def test_tek_firma_icin_ustunluk_cumlesi_kurulmaz():
    assert gerekce([firma()]) == []


def test_esit_surede_en_kisa_denmez():
    metin = " ".join(gerekce([firma(), firma(firma="B")]))
    assert "en kısa sürede teslim eden firma" not in metin


def test_dusuk_stok():
    assert stok_azaldi(10, 10) and not stok_azaldi(11, 10)


def test_sorunsuz_firma_uyari_almaz():
    assert firma_uyarilari(firma(), BUGUN) == []


def test_firma_uyarilari():
    assert "2 yıldan eski" in firma_uyarilari(firma(son_tarih="2024-12-12"), BUGUN)[0]
    assert "yetişmeyebilir" in firma_uyarilari(firma(), BUGUN, son_gun=date(2027, 1, 11))[0]
    assert firma_uyarilari(firma(), BUGUN, son_gun=date(2027, 1, 12)) == []
    assert "672" in firma_uyarilari(firma(), BUGUN, kutu_adedi=672)[0]
    assert "%11" in firma_uyarilari(firma(son_fiyat=1.11), BUGUN)[0]
    assert firma_uyarilari(firma(son_fiyat=1.10), BUGUN) == []


def test_genel_uyarilar():
    iki = genel_uyarilar([firma(), firma(firma="B", puan=80)], [])
    assert iki == ["Geçmiş sonuçlar geleceği garanti etmez."]
    assert "Karşılaştıracak başka firma yok." in genel_uyarilar([firma()], [])
    assert not any("başka firma yok" in u for u in genel_uyarilar([firma()], [firma(firma="B")]))
    assert "Bu ürün için geçmiş alım yok. Tedarikçi önermiyoruz." in genel_uyarilar([], [])
    assert any("birbirine yakın" in u for u in genel_uyarilar([firma(), firma(firma="B", puan=89)], []))
