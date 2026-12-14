"""Dil modeliyle bilgi çıkarma: cikar(metin, bugun) -> Talep, kural sürümüyle aynı arayüz.

Modele yalnızca cümle ve bugünün tarihi gider; stok, fiyat, katalog gitmez.
Cevap Pydantic ile denetlenir. Bağlantı yoksa veya cevap bozuksa kural sürümüne geçilir.
Bağlantının kendisi baglanti.py'dedir; .env ile açılır, varsayılan olarak kapalıdır.
"""
import json
import logging
import re
from datetime import date
from pathlib import Path
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from tedariq.dil import baglanti, cikar_kural
from tedariq.dil.cikar_kural import BIRDEN_FAZLA_URUN, eksik_alanlari
from tedariq.dil.tarih import gecmis_tarih_uyarisi
from tedariq.ortak.modeller import Talep

kayit = logging.getLogger(__name__)

TALIMAT_YOLU = Path(__file__).with_name("talimat.txt")

MODEL_TANIMLI_DEGIL = "Dil modeli tanımlı değil; kurallı yöntem kullanıldı."
BAGLANTI_YOK = "Dil modeline bağlanılamadı; kurallı yöntem kullanıldı."
BOZUK_CEVAP = "Dil modelinin cevabı geçersizdi; kurallı yöntem kullanıldı."


class ModelIstemcisi(Protocol):
    """Modelle konuşan tek yer. Model değişirse yalnızca bunu uygulayan sınıf değişir."""

    def tamamla(self, talimat: str, mesaj: str) -> str: ...


def varsayilan_istemci(azami_bekleme: float = 0) -> ModelIstemcisi | None:
    """.env dosyasında seçilen model; seçim yoksa None."""
    return baglanti.istemci_kur(azami_bekleme)


class ModelCevabi(BaseModel):
    """Modelden beklenen JSON. Eksik/yanlış tipte alan, listede olmayan birim reddedilir."""
    model_config = ConfigDict(extra="ignore")

    urun_metni: str | None = None
    miktar: int | None = Field(default=None, gt=0)
    birim: Literal["kutu", "adet", "tablet", "kapsül", "flakon", "şişe", "paket", "koli"] | None = None
    kutu_ici_adet: int | None = Field(default=None, gt=0)
    son_tarih: date | None = None
    birden_fazla_urun: bool = False
    uyarilar: list[str] = Field(default_factory=list)


def talimati_oku() -> str:
    return TALIMAT_YOLU.read_text(encoding="utf-8")


def mesaji_kur(metin: str, bugun: date) -> str:
    return f"Bugün: {bugun.isoformat()}\nCümle: {metin}"


def cevabi_coz(ham: str) -> ModelCevabi:
    """Model bazen JSON'u ```json ... ``` içine koyar; ilk { ile son } arası alınır."""
    eslesme = re.search(r"\{.*\}", ham, re.DOTALL)
    if not eslesme:
        raise ValueError("cevapta JSON nesnesi yok")
    return ModelCevabi.model_validate(json.loads(eslesme[0]))


def _talebe_cevir(metin: str, bugun: date, cevap: ModelCevabi) -> Talep:
    # Eksik alanlar, geçmiş tarih ve birden fazla ürün kuralı modele bırakılmaz;
    # kural sürümüyle aynı davranış için burada hesaplanır.
    uyarilar = list(cevap.uyarilar)
    urun, miktar, birim = cevap.urun_metni or None, cevap.miktar, cevap.birim
    if cevap.birden_fazla_urun:
        urun, miktar, birim = None, None, None
        uyarilar.append(BIRDEN_FAZLA_URUN)
    # "Haftaya cuma" gibi ifadelerde model günü yanlış hesapladı (14.12.2026 denemesi, 20 cümlede 3 hata).
    # Takvim hesabı sabit kuralla yapılır; modelin tarihi yalnızca kural tarih bulamayınca kullanılır.
    son_tarih = cikar_kural.cikar(metin, bugun).son_tarih or cevap.son_tarih
    if son_tarih and son_tarih < bugun:
        uyarilar.append(gecmis_tarih_uyarisi(son_tarih))
    return Talep(
        ham_metin=metin,
        urun_metni=urun,
        miktar=miktar,
        birim=birim,
        kutu_ici_adet=cevap.kutu_ici_adet,
        son_tarih=son_tarih,
        eksik_alanlar=eksik_alanlari(urun, miktar, birim, son_tarih),
        uyarilar=uyarilar,
    )


def _kurala_gec(metin: str, bugun: date, neden: str) -> Talep:
    talep = cikar_kural.cikar(metin, bugun)
    talep.uyarilar.insert(0, neden)
    return talep


def cikar(metin: str, bugun: date, istemci: ModelIstemcisi | None = None) -> Talep:
    istemci = istemci or varsayilan_istemci()
    if istemci is None:
        return _kurala_gec(metin, bugun, MODEL_TANIMLI_DEGIL)
    try:
        ham = istemci.tamamla(talimati_oku(), mesaji_kur(metin, bugun))
    except Exception as hata:  # ağ, zaman aşımı, kimlik, kota: hepsinde kurallı yöntem sürer
        kayit.warning("Dil modeline bağlanılamadı: %s: %s", type(hata).__name__, hata)
        return _kurala_gec(metin, bugun, BAGLANTI_YOK)
    try:
        return _talebe_cevir(metin, bugun, cevabi_coz(ham))
    except (ValueError, ValidationError):  # json.JSONDecodeError da ValueError'dur
        return _kurala_gec(metin, bugun, BOZUK_CEVAP)
