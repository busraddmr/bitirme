"""Parçalar arasında gidip gelen verilerin tanımı. Değiştirmeden önce iki kişi anlaşır."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class Urun(BaseModel):
    """Katalogdaki bir ürün.

    Tablet ve kapsülde ilaç + doz: kutu boş, kutu_adetleri dolu.
    Diğerlerinde ilaç + doz + kutu: birim "kutu", kutu_adetleri boş.
    "adet" yalnızca şirketin yüklediği dosyada olur; kutudaki adet biliniyorsa kutu_adetleri dolar.
    """
    kod: str
    grup: str
    ad: str
    doz: str
    birim: Literal["tablet", "kapsül", "kutu", "adet"]
    kutu: str = ""
    kutu_adetleri: list[int] = Field(default_factory=list)


class Talep(BaseModel):
    """Cümleden çıkarılan bilgiler. Cümlede yazmayan bilgi None kalır."""
    ham_metin: str
    urun_metni: str | None = None
    miktar: int | None = Field(default=None, gt=0)
    birim: str | None = None
    kutu_ici_adet: int | None = Field(default=None, gt=0)
    son_tarih: date | None = None
    eksik_alanlar: list[str] = Field(default_factory=list)
    uyarilar: list[str] = Field(default_factory=list)


class UrunAdayi(BaseModel):
    urun: Urun
    benzerlik: float = Field(ge=0, le=1)


class Eslesme(BaseModel):
    """emin_degil: kullanıcı adaylardan seçer. bulunamadi: tahmin yapılmaz."""
    durum: Literal["bulundu", "emin_degil", "bulunamadi"]
    secilen: Urun | None = None
    adaylar: list[UrunAdayi] = Field(default_factory=list, max_length=3)
    gerekce: str


class TalepYorumu(BaseModel):
    """dil parçasının web'e verdiği tek sonuç."""
    talep: Talep
    eslesme: Eslesme
