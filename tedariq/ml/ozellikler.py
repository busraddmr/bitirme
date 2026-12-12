"""Siparişten modelin girdilerini ve hedefi çıkarır, kayıtları zamana göre ayırır."""
import numpy as np
import pandas as pd

METIN_GIRDILERI = ["urun_kod", "grup", "firma", "ulke", "araci", "navlun", "ay"]
SAYI_GIRDILERI = ["miktar", "tutar", "planlanan_sure"]
GIRDILER = METIN_GIRDILERI + SAYI_GIRDILERI
ADLAR = {"urun_kod": "ürün", "grup": "ürün grubu", "firma": "firma", "ulke": "ülke", "araci": "aracı kurum",
         "navlun": "navlun", "ay": "sipariş ayı", "miktar": "miktar", "tutar": "tutar",
         "planlanan_sure": "planlanan süre"}


def girdiler(df):
    """Yalnızca sipariş verilirken bilinenler. Gerçekleşen teslim tarihi burada kullanılmaz (sızıntı olur)."""
    siparis, planlanan = pd.to_datetime(df["siparis"]), pd.to_datetime(df["planlanan"])
    x = df[["urun_kod", "grup", "firma", "ulke", "araci", "navlun"]].astype(object).copy()
    x["ay"] = siparis.dt.month.astype(str).astype(object)
    # Miktar ve tutar birkaç taneden milyonlara uzanır; logaritma büyük siparişlerin ezmesini önler.
    x["miktar"] = np.log1p(df["miktar"])
    x["tutar"] = np.log1p(df["miktar"] * df["fiyat"])
    x["planlanan_sure"] = (planlanan - siparis).dt.days.astype(float)
    return x[GIRDILER]


def hedef(df):
    """1: planlanan günden sonra geldi. GEÇİCİ KARAR: bir gün sonrası bile geç sayılır."""
    return (df["gerceklesen"] > df["planlanan"]).astype(int)


def zamana_gore_ayir(df, kesim, son):
    """Eğitim: kesimden önce teslim edilenler. Sınama: kesim ile son arasında verilenler.

    Kesimde henüz yolda olan sipariş eğitime girmez; o gün sonucu bilinmiyordu.
    """
    sinama = df[(df["siparis"] >= kesim) & (df["siparis"] < son)]
    egitim = df[(df["gerceklesen"] < kesim) & ~df["siparis_no"].isin(sinama["siparis_no"])]
    return egitim, sinama
