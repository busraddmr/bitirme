"""Gecikme riski deneyi: dört yöntemi üç dönemde sınar. Çalıştırma: python -m tedariq.ml.deney

Sonuç docs/anlatim/05_ml_sonuc.md dosyasına yazılır. Siteye bağlı değildir.
"""
from pathlib import Path

import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score

from tedariq.ml.modeller import ARTIRMA_AYARLARI, LOJISTIK_AYARLARI, FirmaOrani, HepGecikir, artirma, lojistik
from tedariq.ml.ozellikler import ADLAR, girdiler, hedef, zamana_gore_ayir
from tedariq.ml.risk import nedenler, risk_duzeyi, risk_sinirlari
from tedariq.veri import depo

KESIMLER = [2021, 2022, 2023]
SINAMA_YILI = 2
SONUC = Path(__file__).resolve().parents[2] / "docs" / "anlatim" / "05_ml_sonuc.md"


def ayar_sec(kur, ayarlar, egitim, kesim_yili):
    """Ayarı yalnızca eğitim bölümünün son yılında dener; sınama siparişlerine bakılmaz."""
    ic_egitim, ic_sinama = zamana_gore_ayir(egitim, f"{kesim_yili - 1}-01-01", f"{kesim_yili}-01-01")
    def basari(ayar):
        model = kur(ayar).fit(girdiler(ic_egitim), hedef(ic_egitim))
        return roc_auc_score(hedef(ic_sinama), model.predict_proba(girdiler(ic_sinama))[:, 1])
    return max(ayarlar, key=basari)


def olc(gercek, olasilik):
    tahmin = (olasilik >= 0.5).astype(int)
    return {"Doğruluk": accuracy_score(gercek, tahmin), "Precision": precision_score(gercek, tahmin, zero_division=0),
            "Recall": recall_score(gercek, tahmin), "F1": f1_score(gercek, tahmin),
            "AUC": roc_auc_score(gercek, olasilik)}


def donem_sina(df, yil):
    """Bir kesim yılı için (ölçümler, risk düzeyleri, örnek açıklamalar)."""
    egitim, sinama = zamana_gore_ayir(df, f"{yil}-01-01", f"{yil + SINAMA_YILI}-01-01")
    X, y, X_sinama, gercek = girdiler(egitim), hedef(egitim), girdiler(sinama), hedef(sinama)
    c, ayar = ayar_sec(lojistik, LOJISTIK_AYARLARI, egitim, yil), ayar_sec(artirma, ARTIRMA_AYARLARI, egitim, yil)
    yontemler = {"Her siparişe gecikir": HepGecikir(), "Firmanın geçmiş oranı": FirmaOrani(),
                 "Lojistik regresyon": lojistik(c), "Gradyan artırma": artirma(ayar)}
    donem = f"{yil}–{yil + SINAMA_YILI - 1}"
    olcumler = [{"Dönem": donem, "Yöntem": ad, **olc(gercek, m.fit(X, y).predict_proba(X_sinama)[:, 1])}
                for ad, m in yontemler.items()]

    model = yontemler["Lojistik regresyon"]
    sinirlar = risk_sinirlari(model.predict_proba(X)[:, 1])
    olasilik = pd.Series(model.predict_proba(X_sinama)[:, 1], index=sinama.index)
    duzey = olasilik.map(lambda p: risk_duzeyi(p, sinirlar))
    riskler = [{"Dönem": donem, "Risk": d, "Sipariş": int((duzey == d).sum()),
                "Gerçekten geciken": gercek[duzey == d].mean()} for d in ("düşük", "orta", "yüksek")]
    bilgi = {"Dönem": donem, "Eğitim": len(egitim), "Sınama": len(sinama), "Eğitimde geciken": y.mean(),
             "Sınamada geciken": gercek.mean(), "Lojistik ayarı": c, "Artırma ayarı": str(ayar)}
    return bilgi, olcumler, riskler, ornekler(model, X, X_sinama, sinama, olasilik, duzey, gercek)


def ornekler(model, X, X_sinama, sinama, olasilik, duzey, gercek):
    """En düşük, ortanca ve en yüksek riskli birer sipariş; sonucu iyi görünenler seçilmez."""
    sirali = olasilik.sort_values(kind="stable").index
    secilen = [sirali[0], sirali[len(sirali) // 2], sirali[-1]]
    katki = nedenler(model, X, X_sinama.loc[secilen])
    satirlar = []
    for i in secilen:
        artan, azalan = katki.loc[i].nlargest(2), katki.loc[i].nsmallest(2)
        satirlar.append({"Kayıt no": int(sinama.loc[i, "kayit_no"]), "Risk": f"{duzey[i]} (%{olasilik[i] * 100:.0f})",
                         "Artıran": ", ".join(ADLAR[a] for a in artan[artan > 0].index) or "–",
                         "Azaltan": ", ".join(ADLAR[a] for a in azalan[azalan < 0].index) or "–",
                         "Gerçekte": "gecikti" if gercek[i] else "gecikmedi"})
    return satirlar


def tablo(satirlar):
    def yaz(x):
        return f"{x:.3f}".replace(".", ",") if isinstance(x, float) else str(x)
    basliklar = list(satirlar[0])
    return "\n".join(["| " + " | ".join(basliklar) + " |", "|" + "---|" * len(basliklar)]
                     + ["| " + " | ".join(yaz(s[b]) for b in basliklar) + " |" for s in satirlar])


def calistir():
    df = pd.DataFrame(depo.tum_siparisler())
    sonuclar = [donem_sina(df, yil) for yil in KESIMLER]
    bilgiler, olcumler, riskler, _ = zip(*sonuclar)
    duz = lambda listeler: [s for liste in listeler for s in liste]
    return "\n\n".join([
        "# Gecikme riski deneyi: ölçüm sonuçları",
        "`python -m tedariq.ml.deney` komutuyla üretilir, elle değiştirilmez. Yorumu `05_ml.md` içindedir.",
        "## Dönemler", tablo(list(bilgiler)), "## Yöntemler", tablo(duz(olcumler)),
        "## Risk düzeyleri (lojistik regresyon)", tablo(duz(riskler)),
        "## Örnek açıklamalar (son dönem)", tablo(sonuclar[-1][3])]) + "\n"


if __name__ == "__main__":
    metin = calistir()
    SONUC.write_text(metin, encoding="utf-8", newline="\n")
    print(f"Yazıldı: {SONUC.name}".encode("ascii", "replace").decode())
