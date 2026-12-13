"""Sitede kullanılan risk modelini sınar. Çalıştırma: python -m tedariq.ml.site_deneyi

Sonuç docs/anlatim/06_risk_sonuc.md ve sitenin okuduğu tedariq/ml/olcum.json dosyalarına yazılır.
"""
import json
from pathlib import Path

import pandas as pd
from sklearn.metrics import roc_auc_score

from tedariq.ml.deney import KESIMLER, SINAMA_YILI, tablo
from tedariq.ml.ozellikler import girdiler, hedef, zamana_gore_ayir
from tedariq.ml.risk import risk_duzeyi, risk_sinirlari
from tedariq.ml.tahmin import egit
from tedariq.veri import depo

KAYIT_SAYILARI = [100, 250, 500, 1000, 2000, 4000, 8000]
TEKRAR = 10
OLCUM = Path(__file__).with_name("olcum.json")
SONUC = Path(__file__).resolve().parents[2] / "docs" / "anlatim" / "06_risk_sonuc.md"


def _auc(egitim, sinama):
    model, _ = egit(egitim)
    return roc_auc_score(hedef(sinama), model.predict_proba(girdiler(sinama))[:, 1])


def donem_sina(df, yil):
    egitim, sinama = zamana_gore_ayir(df, f"{yil}-01-01", f"{yil + SINAMA_YILI}-01-01")
    model, X = egit(egitim)
    olasilik, gercek = model.predict_proba(girdiler(sinama))[:, 1], hedef(sinama)
    sinirlar = risk_sinirlari(model.predict_proba(X)[:, 1])
    duzey = pd.Series([risk_duzeyi(p, sinirlar) for p in olasilik], index=sinama.index)
    satir = {"Dönem": f"{yil}–{yil + SINAMA_YILI - 1}", "Sınama": len(sinama), "AUC": float(roc_auc_score(gercek, olasilik))}
    for d in ("düşük", "orta", "yüksek"):
        satir[f"{d}: sipariş"] = int((duzey == d).sum())
        satir[f"{d}: geciken"] = float(gercek[duzey == d].mean())
    return satir


def kayit_sayisi_sina(df, n):
    """Yalnızca n siparişi olan bir şirkette sonuç ne olurdu? Her dönemde rastgele seçim tekrarlanır."""
    sonuclar = []
    for yil in KESIMLER:
        egitim, sinama = zamana_gore_ayir(df, f"{yil}-01-01", f"{yil + SINAMA_YILI}-01-01")
        sonuclar += [_auc(egitim.sample(n, random_state=t), sinama) for t in range(TEKRAR)]
    s = pd.Series(sonuclar)
    return {"Eğitimdeki sipariş": n, "Ortalama AUC": float(s.mean()), "En düşük AUC": float(s.min()),
            "0,50 ve altı": f"{int((s <= .5).sum())}/{len(s)}"}


def calistir():
    df = pd.DataFrame(depo.tum_siparisler())
    donemler = [donem_sina(df, yil) for yil in KESIMLER]
    metin = "\n\n".join([
        "# Sitedeki gecikme riski: ölçüm sonuçları",
        "`python -m tedariq.ml.site_deneyi` komutuyla üretilir, elle değiştirilmez. Yorumu `06_yeni_ekranlar.md` içindedir.",
        "## Dönemler (aracı kurum ve navlun olmadan)", tablo(donemler),
        "## Kaç sipariş yeter?", tablo([kayit_sayisi_sina(df, n) for n in KAYIT_SAYILARI])]) + "\n"
    son = donemler[-1]
    return metin, {"donem": son["Dönem"], "dusuk_geciken": son["düşük: geciken"], "yuksek_geciken": son["yüksek: geciken"]}


if __name__ == "__main__":
    metin, olcum = calistir()
    SONUC.write_text(metin, encoding="utf-8", newline="\n")
    OLCUM.write_text(json.dumps(olcum, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"Yazıldı: {SONUC.name}, {OLCUM.name}".encode("ascii", "replace").decode())
