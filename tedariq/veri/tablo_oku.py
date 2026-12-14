"""Excel ve CSV dosyasını satırlara çevirir. Stok ve sipariş yükleme aynı okuyucuyu kullanır.

Hücrelerin ne anlama geldiğine karar vermez; yalnızca yazıldığı gibi verir.
"""
import csv
import io
import re
import unicodedata
from zipfile import BadZipFile

from openpyxl import load_workbook

ACILAMADI = "Bu dosyayı açamadık. Excel (.xlsx) ya da CSV dosyası yükleyin."


class DosyaOkunamadi(ValueError):
    """Kullanıcıya gösterilecek dosya hatası."""


def sade(metin):
    """Büyük/küçük harf, Türkçe harf, noktalama ve boşluk farkını yok sayar."""
    metin = unicodedata.normalize("NFKD", str(metin or "").replace("İ", "i").replace("I", "i").lower())
    metin = "".join(h for h in metin if not unicodedata.combining(h)).replace("ı", "i")
    return " ".join(re.sub(r"[^\w.+/%]+", " ", metin).split())


def _kitap(icerik):
    try:
        return load_workbook(io.BytesIO(icerik), read_only=True, data_only=True)
    except (BadZipFile, KeyError, ValueError, OSError, SyntaxError) as hata:   # SyntaxError: bozuk XML
        raise DosyaOkunamadi(ACILAMADI) from hata


def excel_mi(dosya_adi):
    ad = dosya_adi.lower()
    if not ad.endswith((".xlsx", ".csv")):
        raise DosyaOkunamadi("Excel (.xlsx) ya da CSV dosyası yükleyin.")
    return ad.endswith(".xlsx")


def sayfa_adlari(icerik, dosya_adi):
    """Excel'deki sayfaların adları. CSV'de sayfa yoktur, boş liste döner."""
    if not excel_mi(dosya_adi):
        return []
    kitap = _kitap(icerik)
    try:
        return [s.title for s in kitap.worksheets]
    finally:
        kitap.close()


def _excel_satirlari(icerik, sayfa):
    kitap = _kitap(icerik)
    try:
        if sayfa is None:
            secilen = kitap.worksheets[0]
        elif sayfa in {s.title for s in kitap.worksheets}:
            secilen = kitap[sayfa]
        else:
            raise DosyaOkunamadi("Seçilen sayfa dosyada yok.")
        secilen.reset_dimensions()   # bazı programlar sayfa boyutunu yanlış yazar, sütunlar eksik okunur
        yield from secilen.iter_rows(values_only=True)
    finally:
        kitap.close()


def _csv_satirlari(icerik):
    for kodlama in ("utf-8-sig", "cp1254"):   # Türkçe Excel'in CSV kaydı çoğunlukla cp1254'tür
        try:
            metin = icerik.decode(kodlama)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise DosyaOkunamadi(ACILAMADI)
    ilk = metin.split("\n", 1)[0]
    return csv.reader(io.StringIO(metin), delimiter=max(";,\t", key=ilk.count))


def satirlar(icerik, dosya_adi, sayfa=None):
    """Satırları sırayla verir. sayfa boşsa Excel'in ilk sayfası okunur."""
    try:
        yield from _excel_satirlari(icerik, sayfa) if excel_mi(dosya_adi) else _csv_satirlari(icerik)
    except csv.Error as hata:
        raise DosyaOkunamadi(ACILAMADI) from hata
