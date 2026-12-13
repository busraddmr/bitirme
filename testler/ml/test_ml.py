"""Gecikme riski deneyi: zaman ayrımı, sızıntı ve açıklama denetimleri. Kayıtlar test için yazıldı."""
import numpy as np
import pandas as pd
import pytest

from tedariq.ml.modeller import FirmaOrani, HepGecikir, lojistik
from tedariq.ml.ozellikler import GIRDILER, girdiler, hedef, zamana_gore_ayir
from tedariq.ml.risk import nedenler, risk_duzeyi, risk_sinirlari


def siparis(no, sip, plan, ger, firma="A", siparis_no=None, **ek):
    return {"kayit_no": no, "siparis_no": siparis_no or f"S{no}", "urun_kod": "u", "grup": "HIV", "firma": firma,
            "ulke": "X", "araci": "Y", "navlun": "Z", "miktar": 100.0, "fiyat": 2.0, "siparis": sip,
            "planlanan": plan, "gerceklesen": ger, **ek}


def ornek(n=200):
    """A firması hep geç, B firması hep zamanında."""
    return pd.DataFrame([siparis(i, "2020-01-01", "2020-02-01", "2020-02-05" if i % 2 else "2020-01-30",
                                 "A" if i % 2 else "B", miktar=100.0 + i % 7) for i in range(n)])


def test_hedef_planlanan_gunden_sonrasi_gec():
    df = pd.DataFrame([siparis(1, "2020-01-01", "2020-02-01", "2020-02-01"),
                       siparis(2, "2020-01-01", "2020-02-01", "2020-02-02")])
    assert hedef(df).tolist() == [0, 1]


def test_gerceklesen_teslim_girdileri_etkilemez():
    df = ornek()
    degisik = df.assign(gerceklesen="2099-01-01")
    pd.testing.assert_frame_equal(girdiler(df), girdiler(degisik))
    assert list(girdiler(df).columns) == GIRDILER
    assert not {"gerceklesen", "kayit_no", "siparis_no"} & set(GIRDILER)


def test_zaman_ayrimi():
    df = pd.DataFrame([
        siparis(1, "2020-01-01", "2020-02-01", "2020-12-31"),                     # eğitim
        siparis(2, "2020-12-01", "2021-02-01", "2021-01-01"),                     # kesimde yolda: hiçbiri
        siparis(3, "2021-01-01", "2021-02-01", "2021-02-01"),                     # sınama
        siparis(4, "2022-12-31", "2023-02-01", "2023-02-01"),                     # sınama
        siparis(5, "2023-01-01", "2023-02-01", "2023-02-01"),                     # iki yıldan sonra: hiçbiri
        siparis(6, "2020-01-01", "2020-02-01", "2020-02-01", siparis_no="ORTAK"),  # eğitimden çıkar
        siparis(7, "2021-05-01", "2021-06-01", "2021-06-01", siparis_no="ORTAK")])
    egitim, sinama = zamana_gore_ayir(df, "2021-01-01", "2023-01-01")
    assert egitim["kayit_no"].tolist() == [1] and sinama["kayit_no"].tolist() == [3, 4, 7]
    assert not set(egitim["siparis_no"]) & set(sinama["siparis_no"])


def test_taban_yontemler():
    df = ornek()
    X, y = girdiler(df), hedef(df)
    assert (HepGecikir().fit(X, y).predict_proba(X)[:, 1] == 1).all()
    olasilik = FirmaOrani().fit(X, y).predict_proba(X.assign(firma="yeni"))[:, 1]
    assert np.allclose(olasilik, .5)   # görülmemiş firmaya genel oran verilir


def test_lojistik_ogrenir_ve_nedeni_tutarli():
    df = ornek()
    X, y = girdiler(df), hedef(df)
    model = lojistik(1.0).fit(X, y)
    assert (model.predict(X) == y).all()
    neden = nedenler(model, X, X.iloc[[0, 1]])
    assert neden.iloc[1].idxmax() == "firma" and neden.iloc[0].idxmin() == "firma"
    # Katkıların toplamı, modelin verdiği puanın ortalamadan farkına eşit olmalı.
    puan = model.decision_function(X)
    assert neden.sum(axis=1).to_numpy() == pytest.approx(puan[:2] - puan.mean())


def test_risk_duzeyi():
    sinir = risk_sinirlari(np.linspace(0, 1, 100))
    assert [risk_duzeyi(p, sinir) for p in (.1, .5, .9)] == ["düşük", "orta", "yüksek"]
