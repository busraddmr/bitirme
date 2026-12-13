"""Dil modeli bağlantısı. Gerçek istek gitmez; cevabı sahte sunucu verir."""
import json
from datetime import date

import httpx
import pytest

from tedariq.dil import baglanti, cikar_llm
from tedariq.dil.baglanti import CEVAP_SEMASI, SAGLAYICILAR, HttpIstemcisi, istemci_kur
from tedariq.dil.cikar_llm import BAGLANTI_YOK, ModelCevabi, cikar

BUGUN = date(2026, 12, 13)
CEVAP = {"urun_metni": "izoniazid 300 mg", "miktar": 1000, "birim": "kutu", "kutu_ici_adet": None,
         "son_tarih": None, "birden_fazla_urun": False, "uyarilar": []}


def tamam():
    return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(CEVAP)}}]})


def istemci(isle, **ek):
    s = SAGLAYICILAR["groq"]
    return HttpIstemcisi(s, s.model, s.adres, "gizli-123", tasima=httpx.MockTransport(isle), **ek)


@pytest.fixture
def env(tmp_path, monkeypatch):
    """Geçici .env yazar; gerçek .env ve ortam değişkenleri karışmaz."""
    for ad in baglanti.AYAR_ADLARI:
        monkeypatch.delenv(ad, raising=False)
    yol = tmp_path / ".env"
    monkeypatch.setattr(baglanti, "AYAR_YOLU", yol)
    return lambda metin: yol.write_text(metin, encoding="utf-8-sig")


def test_istek_ve_cevap():
    istekler = []

    def isle(istek):
        istekler.append(istek)
        return tamam()

    t = cikar("1000 kutu izoniazid 300 mg", BUGUN, istemci=istemci(isle))
    assert (t.urun_metni, t.miktar, t.birim, t.uyarilar) == ("izoniazid 300 mg", 1000, "kutu", [])
    istek, = istekler
    assert str(istek.url) == "https://api.groq.com/openai/v1/chat/completions"
    assert istek.headers["authorization"] == "Bearer gizli-123"
    govde = json.loads(istek.content)
    assert [m["role"] for m in govde["messages"]] == ["system", "user"]
    assert govde["messages"][1]["content"].endswith("Cümle: 1000 kutu izoniazid 300 mg")


def test_sema_model_cevabiyla_ayni_alanlari_tasir():
    assert set(CEVAP_SEMASI["properties"]) == set(ModelCevabi.model_fields)
    assert set(CEVAP_SEMASI["required"]) == set(ModelCevabi.model_fields)


@pytest.mark.parametrize("kod", [401, 429, 500])
def test_hata_kodunda_kurala_gecilir_anahtar_yazilmaz(kod, caplog):
    t = cikar("5 kutu izoniazid", BUGUN, istemci=istemci(lambda i: httpx.Response(kod)))
    assert BAGLANTI_YOK in t.uyarilar and t.miktar == 5
    assert str(kod) in caplog.text and "gizli-123" not in caplog.text


def test_zaman_asiminda_kurala_gecilir():
    def isle(istek):
        raise httpx.ReadTimeout("geç kaldı")

    assert BAGLANTI_YOK in cikar("5 kutu izoniazid", BUGUN, istemci=istemci(isle)).uyarilar


def test_olcumde_kota_beklenir(monkeypatch):
    beklenen, cevaplar = [], [httpx.Response(429, headers={"retry-after": "7"}), tamam()]
    monkeypatch.setattr(baglanti.time, "sleep", beklenen.append)
    i = istemci(lambda istek: cevaplar.pop(0), azami_bekleme=60)
    assert json.loads(i.tamamla("t", "m")) == CEVAP
    assert beklenen == [8.0]


def test_ayar_yoksa_kapali(env):
    assert istemci_kur() is None and cikar_llm.varsayilan_istemci() is None


@pytest.mark.parametrize("icerik", ["DIL_MODELI=groq\nDIL_MODELI_ANAHTARI=\n", "DIL_MODELI=baska\n"])
def test_eksik_veya_yanlis_ayarda_kapali(env, icerik):
    env(icerik)
    assert istemci_kur() is None


def test_groq_acilir(env):
    env('# açıklama\nDIL_MODELI=groq\nDIL_MODELI_ANAHTARI="abc"\n')
    i = istemci_kur()
    assert i.model == "openai/gpt-oss-120b"
    assert i._ayar["headers"] == {"Authorization": "Bearer abc"}


def test_ollama_adi_degisir_anahtar_gitmez(env):
    env("DIL_MODELI=ollama\nDIL_MODELI_ADI=deneme:1b\nDIL_MODELI_ANAHTARI=abc\n")
    i = istemci_kur()
    assert i.model == "deneme:1b" and i._ayar["headers"] == {}
