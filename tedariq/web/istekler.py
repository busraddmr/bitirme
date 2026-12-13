"""Tarayıcıdan gelen bilgilerin tanımı ve hata türü. Uygun olmayan bilgi hesaba girmeden reddedilir."""
from datetime import date

from pydantic import BaseModel, Field

EN_COK = 1_000_000_000   # yanlışlıkla yazılan çok uzun sayılar veritabanını ve hesabı bozmasın


class IstekHatasi(Exception):
    """Kullanıcıya gösterilecek hata. eksik: hangi alanın sorulacağı."""

    def __init__(self, mesaj, durum=422, eksik=None):
        super().__init__(mesaj)
        self.mesaj, self.durum, self.eksik = mesaj, durum, eksik


class StokIstegi(BaseModel):
    urun_kod: str
    miktar: int = Field(ge=0, le=EN_COK)
    en_az: int = Field(ge=0, le=EN_COK)
    birim: str
    kutu_adedi: int | None = Field(default=None, gt=0, le=EN_COK)
    hedef: int | None = Field(default=None, gt=0, le=EN_COK)   # azalınca tamamlanacak miktar; isteğe bağlı


class TopluStokIstegi(BaseModel):
    satirlar: list[StokIstegi] = Field(min_length=1, max_length=5000)


class Agirlik(BaseModel):
    fiyat: float = Field(ge=0, le=100)
    sure: float = Field(ge=0, le=100)
    teslim: float = Field(ge=0, le=100)


class OneriIstegi(BaseModel):
    """Boş bırakılabilen alanlar eksikse tahmin edilmez, kullanıcıya sorulur."""
    urun_kod: str | None = None
    miktar: int | None = Field(default=None, gt=0, le=EN_COK)
    birim: str | None = None
    kutu_adedi: int | None = Field(default=None, gt=0, le=EN_COK)
    stok: int | None = Field(default=None, ge=0, le=EN_COK)   # talebin birimiyle; boşsa stok listesine bakılır
    son_tarih: date | None = None
    agirlik: Agirlik | None = None


class KararIstegi(OneriIstegi):
    """Talebin kendisi ve karar. Öneri tarayıcıdan alınmaz, sunucuda yeniden hesaplanır."""
    secilen: str | None = None   # None: reddedildi
    neden: str = Field(default="", max_length=300)


class AyarIstegi(BaseModel):
    ulke: str | None = None


class CumleIstegi(BaseModel):
    metin: str = Field(min_length=1, max_length=1000)
