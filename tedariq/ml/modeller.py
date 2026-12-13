"""Karşılaştırılan dört yöntem. Hepsi aynı arayüzü kullanır: fit, predict_proba."""
import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.compose import make_column_transformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

from tedariq.ml.ozellikler import METIN_GIRDILERI, SAYI_GIRDILERI

TOHUM = 42          # aynı komut hep aynı sonucu versin
EN_AZ_TEKRAR = 20   # daha seyrek görülen firma, ülke vb. "diğer" sayılır; birkaç kayıttan öğrenilmez
EN_COK_SECENEK = 250   # gradyan artırma bir sütunda en çok 255 seçenek kabul eder
LOJISTIK_AYARLARI = [0.01, 0.1, 1.0]
ARTIRMA_AYARLARI = [(7, 0.05), (15, 0.05), (31, 0.05)]   # (yaprak sayısı, öğrenme hızı)


class _Taban(ClassifierMixin, BaseEstimator):
    def predict(self, X):
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)


class HepGecikir(_Taban):
    """Her siparişe "gecikir" der. Modelin en azından bunu geçmesi gerekir."""

    def fit(self, X, y):
        self.classes_ = np.array([0, 1])
        return self

    def predict_proba(self, X):
        return np.tile([0.0, 1.0], (len(X), 1))


class FirmaOrani(_Taban):
    """Firmanın geçmişteki gecikme oranı. Görülmemiş firmaya genel oran verilir."""

    def fit(self, X, y):
        self.classes_ = np.array([0, 1])
        self.genel_, self.oran_ = y.mean(), y.groupby(X["firma"]).mean()
        return self

    def predict_proba(self, X):
        p = X["firma"].map(self.oran_).fillna(self.genel_).to_numpy(dtype=float)
        return np.column_stack([1 - p, p])


def lojistik(c, metin_girdileri=METIN_GIRDILERI):
    """c küçüldükçe model az görülen bilgilere daha temkinli yaklaşır."""
    sutunlar = make_column_transformer(
        (OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=EN_AZ_TEKRAR), list(metin_girdileri)),
        (StandardScaler(), SAYI_GIRDILERI))
    return make_pipeline(sutunlar, LogisticRegression(alpha=1 / c, max_iter=3000))


def artirma(ayar):
    yaprak, hiz = ayar
    sutunlar = make_column_transformer(
        (OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=np.nan, min_frequency=EN_AZ_TEKRAR,
                        max_categories=EN_COK_SECENEK), METIN_GIRDILERI),
        remainder="passthrough")
    return make_pipeline(sutunlar, HistGradientBoostingClassifier(
        max_leaf_nodes=yaprak, learning_rate=hiz, max_iter=200, early_stopping=False, random_state=TOHUM,
        categorical_features=list(range(len(METIN_GIRDILERI)))))
