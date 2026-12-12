"""Temizleme kuralları: her kural bir bozuk satırla denenir. Satırlar test için yazıldı."""
import pytest

from tedariq.veri.temizle import oku, temizle

SAGLAM = {
    "Product Category": "Anti-TB medicine", "Product": "Isoniazid", "Description": "300mg | tab",
    "Product Pack": "Bottle - 60", "Nb of Suom in Pack": "60", "Manufacturer": "Firma",
    "Supplier/Agent/Manufacturer/Intermediatry": "Aracı", "Country/Teritorry": "Ülke",
    "Purchase Order Number": "S1", "Freight Cost": "Unknown",
    "Purchase Order Date": "1/5/2020 12:00:00 AM", "Actual Delivery Date": "3/5/2020 12:00:00 AM",
    "Scheduled Delivery Date": "01-Mar-20",
    "olcu": {"Pack quantity": 10.0, "Product pack (USD)": 2.0},
}


def test_saglam_kayit_kalir():
    temiz, cikan = temizle({"1": SAGLAM})
    assert len(temiz) == 1 and sum(cikan.values()) == 0
    assert temiz[0]["siparis"] == "2020-01-05" and temiz[0]["ulke"] == "Ülke"


@pytest.mark.parametrize("alan, deger, kural", [
    ("Product Category", "Condom", "kapsam dışı ürün grubu"),
    ("Actual Delivery Date", "", "eksik tarih"),
    ("Purchase Order Date", "1/5/2014 12:00:00 AM", "2015 öncesi sipariş"),
    ("Actual Delivery Date", "1/1/2020 12:00:00 AM", "teslim tarihi siparişten önce"),
    ("Scheduled Delivery Date", "01-Jan-20", "teslim tarihi siparişten önce"),
    ("Actual Delivery Date", "3/5/2022 12:00:00 AM", "plandan 365 günden fazla sapma"),
    ("olcu", {"Pack quantity": 0.0, "Product pack (USD)": 2.0}, "miktar veya fiyat yok ya da sıfır"),
    ("Nb of Suom in Pack", "", "kutudaki adet yok"),
    ("Manufacturer", "Unknown", "üretici belirsiz"),
])
def test_bozuk_kayit_dogru_kuralla_cikar(alan, deger, kural):
    temiz, cikan = temizle({"1": {**SAGLAM, alan: deger}})
    assert temiz == []
    assert cikan[kural] == 1 and sum(cikan.values()) == 1


def test_tekrar_eden_kayit_bir_kez_sayilir():
    temiz, cikan = temizle({"1": SAGLAM, "2": SAGLAM})
    assert len(temiz) == 1 and cikan["tekrar eden kayıt"] == 1


def test_uc_satir_tek_siparis_olur(tmp_path):
    dosya = tmp_path / "ham.csv"
    dosya.write_text("Primary Key,Product ,Measure Names,Measure Values\n"
                     '7,A,Pack quantity,"1,000"\n7,A,Product pack (USD),2.5\nAll,A,Pack quantity,9\n', "utf-8")
    kayitlar = oku(dosya)
    assert list(kayitlar) == ["7"]
    assert kayitlar["7"]["olcu"] == {"Pack quantity": 1000.0, "Product pack (USD)": 2.5}
