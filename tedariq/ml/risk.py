"""Lojistik modelin tahminini düşük/orta/yüksek riske ve nedenlerine çevirir."""
import numpy as np
import pandas as pd

from tedariq.ml.ozellikler import GIRDILER


def risk_sinirlari(egitim_olasiliklari):
    """GEÇİCİ KARAR: eğitimdeki siparişlerin en düşük ve en yüksek üçte birini ayıran değerler."""
    return tuple(np.quantile(egitim_olasiliklari, [1 / 3, 2 / 3]))


def risk_duzeyi(olasilik, sinirlar):
    alt, ust = sinirlar
    return "düşük" if olasilik < alt else "orta" if olasilik < ust else "yüksek"


def _girdi_adi(sutun):
    """"onehotencoder__firma_Cipla" → "firma". Uzun ad önce denenir; biri diğerinin başı olabilir."""
    ad = sutun.split("__", 1)[1]
    return next(g for g in sorted(GIRDILER, key=len, reverse=True) if ad == g or ad.startswith(g + "_"))


def _katkilar(model, X):
    donustur, son = model[0], model[-1]
    matris = donustur.transform(X)
    matris = matris.toarray() if hasattr(matris, "toarray") else matris
    katki = pd.DataFrame(matris * son.coef_[0], index=X.index)
    return katki.T.groupby([_girdi_adi(s) for s in donustur.get_feature_names_out()]).sum().T


def nedenler(model, X_egitim, X):
    """Her tahminde her bilginin riske katkısı: artı artırır, eksi azaltır, 0 ortalama siparişle aynı.

    Lojistik modelde puan, katkıların toplamıdır; bu yüzden açıklama yaklaşık değil, tamdır.
    """
    return _katkilar(model, X) - _katkilar(model, X_egitim).mean()
