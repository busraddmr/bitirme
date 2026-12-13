"""Geçmiş alım analizi: elle hesaplanmış küçük örnekler. Kayıtlar test için yazıldı."""
from datetime import date

import pytest

from tedariq.karar.gecmis import gecmis_analizi

BUGUN = date(2026, 12, 13)


def s(no, firma, gun, fiyat, miktar=100, navlun="ayrı", urun="u"):
    return {"kayit_no": no, "urun_kod": urun, "firma": firma, "siparis": gun, "fiyat": fiyat, "miktar": miktar,
            "navlun": navlun, "ulke": "X", "adet": 1, "planlanan": "2026-12-01", "gerceklesen": "2026-12-01"}


UCUZ = [s(1, "Ucuz", "2026-01-01", 8), s(2, "Ucuz", "2026-01-10", 10)]


def test_fark_elle_hesapla_ayni():
    c = gecmis_analizi(UCUZ + [s(3, "Pahalı", "2026-02-01", 12)], BUGUN)
    assert (c["incelenen"], c["kiyaslanan"], c["pahali"]) == (3, 1, 1)
    b = c["bulgular"][0]
    # Ortanca (8, 10) = 9; fark (12 − 9) × 100 = 300
    assert (b["firma"], b["ucuz_firma"], b["fark"]) == ("Pahalı", "Ucuz", 300)
    assert b["siparisler"][0]["dayanak"] == [1, 2]


@pytest.mark.parametrize("siparis", [
    s(3, "Pahalı", "2026-01-10", 12),                  # aynı gün verilen sipariş önceden bilinmez
    s(3, "Pahalı", "2025-12-01", 12),                  # ucuz fiyat sonradan ortaya çıkmış
    s(3, "Pahalı", "2026-09-01", 12),                  # kayıtlar 180 günden eski
    s(3, "Pahalı", "2026-02-01", 12, navlun="dahil"),  # navlun koşulu farklı
    s(3, "Pahalı", "2026-02-01", 12, miktar=30),       # ucuz alımlar 3 kattan büyük
    s(3, "Pahalı", "2026-02-01", 12, urun="baska"),
    s(3, "Ucuz", "2026-02-01", 12)])                   # başka firma yok
def test_adil_olmayan_kiyas_yapilmaz(siparis):
    c = gecmis_analizi(UCUZ + [siparis], BUGUN)
    assert c["kiyaslanan"] == 0 and c["bulgular"] == []


def test_kucuk_fark_bulgu_degildir_cok_buyuk_fark_suphelidir():
    c = gecmis_analizi(UCUZ + [s(3, "Pahalı", "2026-02-01", 9.5), s(4, "Pahalı", "2026-02-02", 90)], BUGUN)
    assert c["kiyaslanan"] == 1 and c["supheli"] == 1 and c["bulgular"] == [] and c["fark"] == 0


def test_eski_siparis_incelenmez():
    eski = [{**x, "siparis": x["siparis"].replace("2026", "2020")} for x in UCUZ + [s(3, "Pahalı", "2026-02-01", 12)]]
    assert gecmis_analizi(eski, BUGUN)["incelenen"] == 0
