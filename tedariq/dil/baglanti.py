"""Dil modeline giden tek bağlantı. Groq ve Ollama aynı istek biçimini kullanır.

Ayarlar proje klasöründeki .env dosyasından okunur (örnek: .env.ornek). Ayar yoksa bağlantı
kapalıdır ve kurallı yöntem çalışır. Anahtar koda, günlüğe ve GitHub'a yazılmaz.
"""
import logging
import os
import time
from dataclasses import dataclass
from pathlib import Path

import httpx

AYAR_YOLU = Path(__file__).resolve().parents[2] / ".env"
AYAR_ADLARI = ("DIL_MODELI", "DIL_MODELI_ANAHTARI", "DIL_MODELI_ADI", "DIL_MODELI_ADRESI")
kayit = logging.getLogger(__name__)


@dataclass(frozen=True)
class Saglayici:
    adres: str
    model: str
    zaman_asimi: float  # saniye
    anahtar_gerekli: bool
    ek_alanlar: dict


SAGLAYICILAR = {
    "groq": Saglayici("https://api.groq.com/openai/v1", "openai/gpt-oss-120b", 15, True,
                      {"reasoning_effort": "low"}),
    # Yerel model ekran kartı olmayan bilgisayarda yavaştır; süre bu yüzden uzundur.
    "ollama": Saglayici("http://localhost:11434/v1", "gemma3:4b", 120, False, {}),
}


def _bos_olabilir(tur: str) -> dict:
    return {"type": [tur, "null"]}


# Groq'un "strict" biçimi bütün alanların zorunlu olmasını ister; bilinmeyen alan null gelir.
# Değerlerin denetimi (pozitif miktar, izinli birim, geçerli tarih) ModelCevabi'ndadır.
_ALANLAR = {
    "urun_metni": _bos_olabilir("string"),
    "miktar": _bos_olabilir("integer"),
    "birim": _bos_olabilir("string"),
    "kutu_ici_adet": _bos_olabilir("integer"),
    "son_tarih": _bos_olabilir("string"),
    "birden_fazla_urun": {"type": "boolean"},
    "uyarilar": {"type": "array", "items": {"type": "string"}},
}
CEVAP_SEMASI = {"type": "object", "properties": _ALANLAR, "required": list(_ALANLAR),
                "additionalProperties": False}


class HttpIstemcisi:
    """cikar_llm.ModelIstemcisi'ni uygular."""

    def __init__(self, saglayici: Saglayici, model: str, adres: str, anahtar: str = "",
                 azami_bekleme: float = 0, tasima: httpx.BaseTransport | None = None):
        self.model = model
        self._ek_alanlar = saglayici.ek_alanlar
        self._azami_bekleme = azami_bekleme
        self._url = adres.rstrip("/") + "/chat/completions"
        self._ayar = {
            "headers": {"Authorization": f"Bearer {anahtar}"} if anahtar else {},
            "timeout": saglayici.zaman_asimi,
            "transport": tasima,
        }

    def tamamla(self, talimat: str, mesaj: str) -> str:
        govde = {
            "model": self.model,
            "messages": [{"role": "system", "content": talimat},
                         {"role": "user", "content": mesaj}],
            "temperature": 0,
            "response_format": {"type": "json_schema", "json_schema": {
                "name": "talep", "strict": True, "schema": CEVAP_SEMASI}},
            **self._ek_alanlar,
        }
        with httpx.Client(**self._ayar) as http:
            cevap = http.post(self._url, json=govde)
            if cevap.status_code == 429:  # kota: sitede beklenmez, ölçümde bir kez beklenir
                bekleme = _bekleme_suresi(cevap)
                if bekleme <= self._azami_bekleme:
                    time.sleep(bekleme)
                    cevap = http.post(self._url, json=govde)
        cevap.raise_for_status()
        return cevap.json()["choices"][0]["message"]["content"]


def _bekleme_suresi(cevap: httpx.Response) -> float:
    try:
        return max(0.0, float(cevap.headers["retry-after"])) + 1
    except (KeyError, ValueError):
        return 30.0


def ayarlari_oku() -> dict[str, str]:
    """.env dosyası; aynı adlı ortam değişkeni varsa o geçerlidir."""
    ayarlar = {}
    if AYAR_YOLU.exists():
        for satir in AYAR_YOLU.read_text(encoding="utf-8-sig").splitlines():
            ad, esittir, deger = satir.partition("=")
            if esittir and not ad.strip().startswith("#"):
                ayarlar[ad.strip()] = deger.strip().strip("\"'")
    return {ad: os.environ.get(ad, ayarlar.get(ad, "")) for ad in AYAR_ADLARI}


def istemci_kur(azami_bekleme: float = 0) -> HttpIstemcisi | None:
    """Ayar kapalı veya eksikse None; eksikliğin nedeni sunucu penceresine yazılır."""
    ayar = ayarlari_oku()
    secim = ayar["DIL_MODELI"].lower()
    if secim in ("", "kapali", "kapalı"):
        return None
    saglayici = SAGLAYICILAR.get(secim)
    if saglayici is None:
        kayit.warning("DIL_MODELI tanınmadı. Geçerli değerler: kapali, %s", ", ".join(SAGLAYICILAR))
        return None
    if saglayici.anahtar_gerekli and not ayar["DIL_MODELI_ANAHTARI"]:
        kayit.warning("DIL_MODELI=%s için DIL_MODELI_ANAHTARI boş.", secim)
        return None
    # Yerel modele anahtar gönderilmez: .env içinde Groq anahtarı kalmış olabilir.
    anahtar = ayar["DIL_MODELI_ANAHTARI"] if saglayici.anahtar_gerekli else ""
    return HttpIstemcisi(saglayici, ayar["DIL_MODELI_ADI"] or saglayici.model,
                         ayar["DIL_MODELI_ADRESI"] or saglayici.adres, anahtar, azami_bekleme)
