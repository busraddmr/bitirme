"""Stok dosyası okuma: Excel, CSV, hatalı satır ve şablon."""
import io

import pytest
from openpyxl import Workbook, load_workbook

from tedariq.ortak.modeller import Urun
from tedariq.veri.stok_dosyasi import DosyaOkunamadi, sablon, satirlari_oku, tam_sayi, urunlere_bagla

URUNLER = [Urun(kod="aaaa", grup="Verem", ad="Isoniazid", doz="300mg | tab", birim="tablet", kutu_adetleri=[28, 672]),
           Urun(kod="1234567890", grup="Verem", ad="Streptomycin", doz="1g | powder", birim="kutu", kutu="Vial - 50")]


def excel(*satirlar):
    kitap, cikti = Workbook(), io.BytesIO()
    for s in satirlar:
        kitap.active.append(s)
    kitap.save(cikti)
    return cikti.getvalue()


def bagla(icerik, ad="stok.xlsx"):
    return urunlere_bagla(satirlari_oku(icerik, ad), URUNLER)


def test_excel_kod_ve_ad_ile_eslesir():
    s = bagla(excel(["Ürün Kodu", "ÜRÜN ADI", "Mevcut Stok", "Kritik Stok", "Hedef", "Birim"],
                    ["aaaa", "", 10, 20, "1.000", "Kutu"], [None, "ISONIAZID, 300mg · tab", 5, 1, None, "Tablet"],
                    ["aaaa", "", None, 3, None, "kutu"]))
    assert len(s) == 2   # stoğu boş satır atlanır
    assert s[0]["urun"].kod == "aaaa" and (s[0]["miktar"], s[0]["en_az"], s[0]["hedef"]) == (10, 20, 1000)
    assert s[1]["urun"].kod == "aaaa" and s[1]["birim"] == "tablet" and s[1]["satir"] == 3


def test_benzer_ad_tahmin_edilmez():
    s = bagla(excel(["Ürün", "Stok"], ["Isoniazid", 5]))
    assert s[0]["urun"] is None and s[0]["yazi"] == "Isoniazid"


@pytest.mark.parametrize("kodlama", ["utf-8", "utf-8-sig", "cp1254"])
@pytest.mark.parametrize("ayrac", [";", ",", "\t"])
def test_csv(kodlama, ayrac):
    metin = ayrac.join(["Ürün kodu", "Stok", "En az"]) + "\r\n" + ayrac.join(["aaaa", "7", "9"]) + "\r\n"
    s = bagla(metin.encode(kodlama), "STOK.CSV")
    assert s[0]["urun"].kod == "aaaa" and (s[0]["miktar"], s[0]["en_az"]) == (7, 9)


def test_hatali_sayi_satirda_soylenir():
    s = bagla(excel(["Kod", "Stok", "En az"], ["aaaa", 1.5, -3]))
    assert "Stok" in s[0]["hata"] and "En az miktar" in s[0]["hata"]


@pytest.mark.parametrize("icerik, ad", [
    (b"bozuk", "a.xlsx"), (b"x", "a.pdf"), (excel(["Ürün"], ["a"]), "a.xlsx"), (excel(["Kod", "Stok"]), "a.xlsx"),
    (b"", "a.csv"), (excel(["Stok", "Miktar", "Kod"], [1, 2, "aaaa"]), "a.xlsx")])
def test_okunamayan_dosya(icerik, ad):
    with pytest.raises(DosyaOkunamadi):
        satirlari_oku(icerik, ad)


def test_tam_sayi():
    assert [tam_sayi(x, "") for x in (None, " ", 3, 3.0, "1.250")] == [None, None, 3, 3, 1250]
    for kotu in (True, "1,5", "abc", -1, 2.5):
        with pytest.raises(ValueError):
            tam_sayi(kotu, "Stok")


def test_sablon_doldurulunca_geri_okunur():
    kitap = load_workbook(io.BytesIO(sablon(URUNLER)))
    sayfa = kitap.active
    assert sayfa.max_row == 3
    sayfa["C3"], sayfa["D3"] = 4, 2
    cikti = io.BytesIO()
    kitap.save(cikti)
    s = bagla(cikti.getvalue())
    assert len(s) == 1 and s[0]["urun"].kod == "1234567890" and s[0]["miktar"] == 4
