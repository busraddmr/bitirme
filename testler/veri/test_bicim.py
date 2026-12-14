"""Sayı ve tarih biçimi: sütunun tamamına bakılır, anlaşılmıyorsa tahmin edilmez."""
from datetime import date, datetime

import pytest

from tedariq.veri.bicim import BELIRSIZ, sayi_bicimi, sayi_oku, tarih_bicimi, tarih_oku


@pytest.mark.parametrize("degerler, beklenen", [
    (["1.234", "1.234,56"], "tr"), (["1,234", "1,234.56"], "en"), (["12,5", "1.234"], "tr"), (["0.125", "1.234"], "en"),
    (["1.234.567"], "tr"), (["1.234", "2.500"], BELIRSIZ), (["1,234"], BELIRSIZ), (["12,5", "12.5"], BELIRSIZ),
    (["250", "1000"], None), ([1.234, 5], None), (["yok", None], None)])
def test_sayi_bicimi(degerler, beklenen):
    assert sayi_bicimi(degerler) == beklenen


@pytest.mark.parametrize("deger, bicim, beklenen", [
    ("1.234,56", "tr", 1234.56), ("1,234.56", "en", 1234.56), ("1.234", "tr", 1234), ("1.234", "en", 1.234),
    (12.5, None, 12.5), ("250", None, 250), ("12.5", "tr", None), ("-5", None, -5), ("abc", "tr", None),
    ("", None, None), (True, None, None), (float("nan"), None, None)])
def test_sayi_oku(deger, bicim, beklenen):
    assert sayi_oku(deger, bicim) == beklenen


@pytest.mark.parametrize("degerler, beklenen", [
    (["03.04.2026", "25.04.2026"], "gun_ay"), (["04/03/2026", "04/25/2026"], "ay_gun"), (["03.04.2026"], BELIRSIZ),
    (["25.04.2026", "04/25/2026"], BELIRSIZ), (["05.05.2026"], None), (["2026-04-03"], None),
    ([datetime(2026, 4, 3)], None)])
def test_tarih_bicimi(degerler, beklenen):
    assert tarih_bicimi(degerler) == beklenen


def test_tarih_oku():
    nisan = date(2026, 4, 3)
    assert tarih_oku("03.04.2026", "gun_ay") == tarih_oku("04/03/2026", "ay_gun") == nisan
    assert tarih_oku("2026-04-03 00:00:00") == tarih_oku(datetime(2026, 4, 3, 9, 30)) == tarih_oku("3.4.26") == nisan
    assert tarih_oku("31.02.2026", "gun_ay") is None and tarih_oku("yakında") is None and tarih_oku(45000) is None
