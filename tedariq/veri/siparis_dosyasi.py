"""Şirketin sipariş dosyasındaki sütunları tanır ve eksikleri söyler. Son eşleştirmeyi kullanıcı onaylar.

Başlıklar sabit listeyle tanınır; yapay zekâ kullanılmaz ve dosya bilgisayardan çıkmaz.
"""
import io

from openpyxl import Workbook
from openpyxl.styles import Font

from tedariq.veri import tablo_oku
from tedariq.veri.bicim import bos
from tedariq.veri.tablo_oku import DosyaOkunamadi, sade

EN_COK_SATIR = 50_000
ORNEK_SAYISI = 3
ESLESTI, KONTROL, BOS = "Eşleşti", "Kontrol edin", "Kullanılmıyor"

ALANLAR = {   # alan → ekrandaki adı
    "kod": "Ürün kodu", "ad": "Ürün adı", "ozellik": "Ürün özelliği", "firma": "Tedarikçi", "miktar": "Miktar",
    "birim": "Birim", "kutu_adedi": "Kutudaki adet", "fiyat": "Birim fiyat", "para": "Para birimi",
    "siparis": "Sipariş tarihi", "planlanan": "Planlanan teslim", "gerceklesen": "Gerçekleşen teslim",
    "siparis_no": "Sipariş no", "ulke": "Ülke", "araci": "Aracı", "navlun": "Navlun",
}
ZORUNLU = ("firma", "miktar", "birim", "fiyat", "para", "siparis", "planlanan", "gerceklesen")
SABIT_OLABILEN = ("birim", "para")   # sütunu yoksa bütün dosya için tek değer seçilir

# Başlığı bu yazılardan biriyse anlamı bellidir.
KESIN = {
    "kod": ("urun kodu", "malzeme kodu", "stok kodu", "malzeme no", "urun no"),
    "ad": ("urun", "urun adi", "malzeme", "malzeme adi", "stok adi", "malzeme tanimi", "urun tanimi"),
    "ozellik": ("ozellik", "urun ozelligi", "doz", "teknik ozellik"),
    "firma": ("tedarikci", "tedarikci adi", "satici", "satici adi", "tedarikci firma"),
    "miktar": ("miktar", "siparis miktari", "alinan miktar"),
    "birim": ("birim", "olcu birimi", "miktar birimi"),
    "kutu_adedi": ("kutudaki adet", "kutu adedi", "kutu ici adet"),
    "fiyat": ("birim fiyat", "birim fiyati", "br fiyat"),
    "para": ("para birimi", "doviz", "doviz cinsi", "para br"),
    "siparis": ("siparis tarihi", "siparis tar"),
    "planlanan": ("planlanan teslim", "planlanan teslim tarihi", "termin tarihi"),
    "gerceklesen": ("gerceklesen teslim", "gerceklesen teslim tarihi", "teslim alma tarihi"),
    "siparis_no": ("siparis no", "siparis numarasi"),
    "ulke": ("ulke", "teslim ulkesi"),
    "araci": ("araci", "araci kurum"),
    "navlun": ("navlun", "navlun durumu"),
}
# Bu başlıklar çoğu dosyada bu anlama gelir ama başka bir şey de olabilir; kullanıcı kontrol eder.
OLASI = {
    "kod": ("kod", "malzeme", "item code"), "ad": ("ad", "aciklama", "kalem", "item"), "ozellik": ("aciklama 2", "model"),
    "firma": ("cari", "cari adi", "cari unvan", "cari unvani", "firma", "firma adi", "uretici", "supplier", "vendor"),
    "miktar": ("adet", "quantity", "qty"), "birim": ("br", "unit"), "kutu_adedi": ("paket ici", "koli ici"),
    "fiyat": ("fiyat", "unit price", "price"), "para": ("currency", "pb"),
    "siparis": ("tarih", "belge tarihi", "order date"),
    "planlanan": ("termin", "vade", "istenen teslim", "beklenen teslim", "istenen tarih"),
    "gerceklesen": ("teslim", "teslim tarihi", "irsaliye tarihi", "giris tarihi", "mal kabul tarihi"),
    "siparis_no": ("belge no", "evrak no", "order no"), "ulke": ("country",), "araci": ("distributor",),
    "navlun": ("nakliye", "teslim sekli"),
}


def baslik_sade(yazi):
    return " ".join(sade(yazi).replace("_", " ").replace(".", " ").split())


def tabloyu_oku(icerik, dosya_adi, sayfa=None):
    """(başlıklar, [(satır no, hücreler)]). Tamamen boş satırlar sayılmaz."""
    basliklar, satirlar = None, []
    for no, satir in enumerate(tablo_oku.satirlar(icerik, dosya_adi, sayfa), 1):
        if all(map(bos, satir)):
            continue
        if basliklar is None:
            basliklar = [str(b).strip() if not bos(b) else "" for b in satir]
            continue
        satirlar.append((no, satir))
        if len(satirlar) > EN_COK_SATIR:
            raise DosyaOkunamadi("Dosyada en çok 50.000 dolu satır olabilir.")
    if not satirlar:
        raise DosyaOkunamadi("Bu sayfada başlık satırı ve altında en az bir sipariş olmalı.")
    return basliklar, satirlar


def _alan_bul(baslik):
    yazi = baslik_sade(baslik)
    for liste, durum in ((KESIN, ESLESTI), (OLASI, KONTROL)):
        alan = next((a for a, yazilar in liste.items() if yazi in yazilar), None)
        if alan:
            return alan, durum
    return None, BOS


def sutunlari_oner(basliklar, satirlar):
    """Her sütun için önerilen alan ve durum. Aynı alana iki sütun uyarsa yalnızca biri seçilir."""
    sutunlar = []
    for i, baslik in enumerate(basliklar):
        alan, durum = _alan_bul(baslik) if baslik else (None, BOS)
        ornekler = []
        for _, satir in satirlar:
            if len(ornekler) == ORNEK_SAYISI:
                break
            if i < len(satir) and not bos(satir[i]):
                ornekler.append(hucre_yazisi(satir[i]))
        sutunlar.append({"sira": i, "baslik": baslik or f"(başlıksız {i + 1}. sütun)", "ornekler": ornekler,
                         "alan": alan, "durum": durum})
    for alan in ALANLAR:
        uyan = [s for s in sutunlar if s["alan"] == alan]
        if len(uyan) < 2:
            continue
        # Başlığı kesin tanınan tek sütun varsa o seçilir; yoksa ilki önerilir ve kontrol ettirilir.
        kesin = [s for s in uyan if s["durum"] == ESLESTI]
        secilen = kesin[0] if kesin else uyan[0]
        for s in uyan:
            s["durum"] = ESLESTI if kesin == [s] else KONTROL
            if s is not secilen:
                s["alan"] = None
    return sutunlar


def hucre_yazisi(deger):
    if hasattr(deger, "strftime"):
        return deger.strftime("%d.%m.%Y")
    if isinstance(deger, float) and deger.is_integer():
        deger = int(deger)   # 10234.0 → 10234
    return " ".join(str(deger).split())


def eksik_alanlar(eslesme, sabit):
    """Dosyada karşılığı olmayan zorunlu bilgilerin ekrandaki adları."""
    eksik = [] if {"kod", "ad"} & set(eslesme) else ["Ürün kodu ya da Ürün adı"]
    return eksik + [ALANLAR[a] for a in ZORUNLU
                    if a not in eslesme and not (a in SABIT_OLABILEN and sabit.get(a))]


def sablon():
    """Yalnızca başlıkların olduğu boş sipariş dosyası. Uydurma örnek satır konmaz."""
    kitap = Workbook()
    sayfa = kitap.active
    sayfa.title = "Siparişler"
    sayfa.append(list(ALANLAR.values()))
    for hucre in sayfa[1]:
        hucre.font = Font(bold=True)
        sayfa.column_dimensions[hucre.column_letter].width = 20
    sayfa.freeze_panes = "A2"
    cikti = io.BytesIO()
    kitap.save(cikti)
    return cikti.getvalue()
