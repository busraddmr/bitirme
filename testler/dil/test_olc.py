"""Aşama 5: ölçüm programının kendisi doğru sayıyor mu?

Buradaki talepler geçici dosyaya yazılan GELİŞTİRME örnekleridir; ekip test talepleri
(testler/dil/talepler_ekip.csv) değildir ve başarı sonucuna katılmaz.
"""
import csv
from datetime import date

import pytest

from tedariq.dil import olc
from tedariq.dil.katalog import katalogu_oku

URUNLER = katalogu_oku()
IZONIAZID_100_TAB = next(u.kod for u in URUNLER if u.ad == "Isoniazid" and u.doz == "100mg | tab")
SUTUNLAR = ["id", "metin", "urun_kodu", "miktar", "birim", "son_tarih", "beklenen_durum", "not"]

SATIRLAR = [
    ["1", "1.000 kutu izoniazid 300 mg lazım, 1 Haziran 2027'ye kadar", "140a2e170a", "1000",
     "kutu", "2027-06-01", "bulundu", ""],
    ["2", "200 kutu nitril eldiven", "", "200", "kutu", "", "bulunamadi", ""],
    ["3", "izoniazid 100 mg 50 kutu", IZONIAZID_100_TAB, "50", "kutu", "", "emin_degil", ""],
    # Bilerek yanlış cevap: sayaçların hatayı yakaladığını görmek için.
    ["4", "izoniazid 300 mg 10 kutu", "68dca6e470", "20", "kutu", "", "bulundu", "bilerek yanlış"],
]


def csv_yaz(yol, satirlar):
    with open(yol, "w", encoding="utf-8-sig", newline="") as dosya:
        yazici = csv.writer(dosya)
        yazici.writerow(SUTUNLAR)
        yazici.writerows(satirlar)
    return yol


@pytest.fixture
def ornek_csv(tmp_path):
    return csv_yaz(tmp_path / "talepler.csv", SATIRLAR)


def test_dosya_okunur(ornek_csv):
    talepler, sorunlar = olc.talepleri_oku(ornek_csv)
    assert len(talepler) == 4 and sorunlar == []
    assert talepler[0].urun_kodlari == frozenset({"140a2e170a"})
    assert talepler[0].son_tarih == date(2027, 6, 1)
    assert talepler[1].urun_kodlari == frozenset()


def test_birden_fazla_dogru_kod(tmp_path):
    yol = csv_yaz(tmp_path / "t.csv", [["1", "etambutol", "a;b", "", "", "", "emin_degil", ""]])
    talepler, _ = olc.talepleri_oku(yol)
    assert talepler[0].urun_kodlari == frozenset({"a", "b"})


def test_bozuk_satir_atlanir_ve_bildirilir(tmp_path):
    yol = csv_yaz(tmp_path / "t.csv", [
        ["1", "x", "", "bin", "", "", "bulunamadi", ""],
        ["2", "x", "", "", "", "2027-02-31", "bulunamadi", ""],
        ["3", "x", "", "", "", "", "belki", ""],
        ["4", "", "abc", "", "", "", "bulundu", "cümle henüz yazılmadı"],
    ])
    talepler, sorunlar = olc.talepleri_oku(yol)
    assert talepler == [] and len(sorunlar) == 4


def test_cikarim_sayaclari(ornek_csv):
    talepler, _ = olc.talepleri_oku(ornek_csv)
    sayaclar, hatalar = olc.cikarimi_olc(talepler, olc.KURAL_CIKARIM)
    m = sayaclar["miktar"]
    assert (m.dogru, m.fazla, m.eksik) == (3, 1, 1)
    assert m.precision == pytest.approx(0.75) and m.recall == pytest.approx(0.75)
    assert m.f1 == pytest.approx(0.75)
    b = sayaclar["birim"]
    assert (b.dogru, b.fazla, b.eksik) == (4, 0, 0)
    t = sayaclar["son_tarih"]
    assert (t.dogru, t.fazla, t.eksik) == (1, 0, 0)
    assert len(hatalar) == 1 and "4" in hatalar[0] and "miktar" in hatalar[0]


def test_eslestirme_sayaclari(ornek_csv):
    talepler, _ = olc.talepleri_oku(ornek_csv)
    sonuc = olc.eslestirmeyi_olc(talepler, olc.KURAL_CIKARIM, URUNLER, "sozluk")
    assert sonuc.urunlu == 3
    assert sonuc.dogru_urun == 1          # yalnız 1. talep
    assert sonuc.ilk_3 == 2               # 1. ve 3. talep
    assert (sonuc.bulunamadi_beklenen, sonuc.bulunamadi_dogru) == (1, 1)
    assert sonuc.yanlis_bulundu == 1      # 4. talep
    assert (sonuc.durum_uyan, sonuc.toplam) == (4, 4)
    assert any(h.startswith("[4]") for h in sonuc.hatalar)


def test_rapor_uc_yontemi_ayni_tabloda_gosterir(ornek_csv, capsys):
    assert olc.main([str(ornek_csv)]) == 0
    cikti = capsys.readouterr().out
    for parca in ["kelime", "tfidf", "sozluk", "Precision", "Recall", "F1", "Yanlış talepler",
                  "dil modeli"]:
        assert parca in cikti


def test_dosya_yoksa_test_talebi_yok(tmp_path, capsys):
    assert olc.main([str(tmp_path / "yok.csv")]) == 0
    assert "test talebi yok" in capsys.readouterr().out


def test_yalniz_baslik_varsa_test_talebi_yok(tmp_path, capsys):
    assert olc.main([str(csv_yaz(tmp_path / "bos.csv", []))]) == 0
    assert "test talebi yok" in capsys.readouterr().out


def test_model_tablosu_kurala_dusenleri_sayar(monkeypatch):
    class Istemci:
        model = "sahte-model"

        def tamamla(self, talimat, mesaj):
            raise ConnectionError("ağ yok")

    monkeypatch.setattr(olc.cikar_llm, "varsayilan_istemci", lambda azami_bekleme=0: Istemci())
    talep = olc.EkipTalebi("1", "5 kutu izoniazid", frozenset(), 5, "kutu", None, "emin_degil")
    sayaclar = olc.rapor([talep], [], katalogu_oku())
    assert "sahte-model" in sayaclar and "kuralla doldurulan talep: 1/1" in sayaclar
