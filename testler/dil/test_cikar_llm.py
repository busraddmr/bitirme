"""Aşama 3: dil modeli bağlantısı. Gerçek model yok; modelin yerini sahte istemciler tutar.

Bu testler bağlantı ve denetim kodunu sınar; dil modelinin başarısını ÖLÇMEZ.
"""
import json
from datetime import date

from tedariq.dil import cikar_llm
from tedariq.dil.cikar_kural import cikar as kural_cikar
from tedariq.dil.cikar_llm import (BAGLANTI_YOK, BOZUK_CEVAP, MODEL_TANIMLI_DEGIL, cikar,
                                   talimati_oku)

BUGUN = date(2026, 12, 13)
METIN = "1.000 kutu izoniazid 300 mg lazım, elimizde 200 kutu var, 1 Haziran 2027'ye kadar"


class SahteIstemci:
    """Verilen cevabı döndürür, kendisine gönderileni saklar."""

    def __init__(self, cevap: str):
        self.cevap = cevap
        self.gonderilen = None

    def tamamla(self, talimat: str, mesaj: str) -> str:
        self.gonderilen = (talimat, mesaj)
        return self.cevap


class HataVerenIstemci:
    def tamamla(self, talimat: str, mesaj: str) -> str:
        raise ConnectionError("ağ yok")


def cevap(**alanlar) -> str:
    temel = {"urun_metni": None, "miktar": None, "birim": None, "kutu_ici_adet": None,
             "son_tarih": None, "birden_fazla_urun": False, "uyarilar": []}
    return json.dumps({**temel, **alanlar}, ensure_ascii=False)


DOGRU = cevap(urun_metni="izoniazid 300 mg", miktar=1000, birim="kutu", son_tarih="2027-06-01")


# --- Doğru cevap ----------------------------------------------------------------

def test_dogru_cevap_talebe_donusur():
    t = cikar(METIN, BUGUN, istemci=SahteIstemci(DOGRU))
    assert (t.urun_metni, t.miktar, t.birim, t.son_tarih) == (
        "izoniazid 300 mg", 1000, "kutu", date(2027, 6, 1))
    assert t.ham_metin == METIN
    assert t.eksik_alanlar == []
    assert t.uyarilar == []


def test_kod_blogu_icindeki_json_okunur():
    t = cikar(METIN, BUGUN, istemci=SahteIstemci(f"```json\n{DOGRU}\n```"))
    assert t.miktar == 1000


def test_eksik_alanlari_bizim_kodumuz_hesaplar():
    t = cikar("izoniazid lazım", BUGUN, istemci=SahteIstemci(cevap(urun_metni="izoniazid")))
    assert t.eksik_alanlar == ["miktar", "birim", "son_tarih"]


def test_gecmis_tarih_uyarisini_bizim_kodumuz_ekler():
    t = cikar("x", BUGUN, istemci=SahteIstemci(cevap(urun_metni="izoniazid", son_tarih="2025-06-01")))
    assert t.son_tarih == date(2025, 6, 1)
    assert any("geçmiş" in u for u in t.uyarilar)


def test_birden_fazla_urun_kurali_uygulanir():
    t = cikar("x", BUGUN, istemci=SahteIstemci(
        cevap(urun_metni="izoniazid", miktar=5, birim="kutu", birden_fazla_urun=True)))
    assert t.urun_metni is None and t.miktar is None
    assert "Birden fazla ürün yazdınız. Her ürün için ayrı talep girin." in t.uyarilar


def test_modelin_uyarilari_tasinir():
    t = cikar("x", BUGUN, istemci=SahteIstemci(cevap(urun_metni="a", uyarilar=["varsayım yaptım"])))
    assert "varsayım yaptım" in t.uyarilar


# --- Modele ne gönderilir? ---------------------------------------------------------

def test_modele_yalniz_cumle_ve_bugun_gider():
    istemci = SahteIstemci(DOGRU)
    cikar(METIN, BUGUN, istemci=istemci)
    talimat, mesaj = istemci.gonderilen
    assert talimat == talimati_oku()
    assert mesaj == f"Bugün: 2026-12-13\nCümle: {METIN}"


def test_talimatta_tahmin_etme_kurali_var():
    talimat = talimati_oku()
    assert "boş bırak" in talimat and "Tahmin etme" in talimat


# --- Bozuk cevap -> kural sürümü ------------------------------------------------------

def _kurala_dustu(t, uyari):
    beklenen = kural_cikar(METIN, BUGUN)
    assert (t.urun_metni, t.miktar, t.birim, t.son_tarih) == (
        beklenen.urun_metni, beklenen.miktar, beklenen.birim, beklenen.son_tarih)
    assert uyari in t.uyarilar


def test_json_olmayan_cevap():
    _kurala_dustu(cikar(METIN, BUGUN, istemci=SahteIstemci("Elbette! Ürün izoniazid.")), BOZUK_CEVAP)


def test_yarim_json():
    _kurala_dustu(cikar(METIN, BUGUN, istemci=SahteIstemci('{"miktar": 1000, ')), BOZUK_CEVAP)


def test_yanlis_tipte_miktar():
    _kurala_dustu(cikar(METIN, BUGUN, istemci=SahteIstemci(cevap(miktar="bin"))), BOZUK_CEVAP)


def test_kesirli_veya_negatif_miktar():
    _kurala_dustu(cikar(METIN, BUGUN, istemci=SahteIstemci(cevap(miktar=1.5))), BOZUK_CEVAP)
    _kurala_dustu(cikar(METIN, BUGUN, istemci=SahteIstemci(cevap(miktar=-3))), BOZUK_CEVAP)


def test_listede_olmayan_birim():
    _kurala_dustu(cikar(METIN, BUGUN, istemci=SahteIstemci(cevap(birim="ton"))), BOZUK_CEVAP)


def test_gecersiz_tarih():
    _kurala_dustu(cikar(METIN, BUGUN, istemci=SahteIstemci(cevap(son_tarih="2027-02-31"))), BOZUK_CEVAP)


def test_json_dizi_donerse():
    _kurala_dustu(cikar(METIN, BUGUN, istemci=SahteIstemci("[1, 2, 3]")), BOZUK_CEVAP)


# --- Bağlantı hatası -> kural sürümü -------------------------------------------------

def test_baglanti_hatasi():
    _kurala_dustu(cikar(METIN, BUGUN, istemci=HataVerenIstemci()), BAGLANTI_YOK)


def test_istemci_yoksa_kural_surumu(monkeypatch):
    monkeypatch.setattr(cikar_llm, "varsayilan_istemci", lambda: None)
    _kurala_dustu(cikar(METIN, BUGUN), MODEL_TANIMLI_DEGIL)


def test_ayni_arayuz():
    # Kural ve model sürümü aynı biçimde çağrılır: cikar(metin, bugun) -> Talep.
    assert type(cikar(METIN, BUGUN)) is type(kural_cikar(METIN, BUGUN))


def test_gun_adi_takvimden_hesaplanir_modele_birakilmaz():
    class Yanlis:
        def tamamla(self, talimat, mesaj):
            return '{"urun_metni": "izoniazid", "miktar": 400, "birim": "kutu", "son_tarih": "2026-12-16"}'
    talep = cikar("400 kutu izoniazid lazım, cuma gününe kadar.", date(2026, 12, 13), Yanlis())
    assert talep.son_tarih == date(2026, 12, 18)
