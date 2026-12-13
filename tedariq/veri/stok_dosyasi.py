"""Excel ya da CSV stok dosyasını okur, satırları katalogdaki ürünlere bağlar, boş şablonu üretir.

Ürün yalnızca kod ya da tam ad ile eşleşir. Benzer ada bakıp tahmin yapılmaz; bulunamayan satırı kullanıcı seçer.
"""
import csv
import io
import re
import unicodedata
from zipfile import BadZipFile

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font

EN_COK_SATIR = 5000
SUTUNLAR = {   # alan → şirket dosyalarında görülebilecek başlıklar (sade yazımla)
    "kod": ("urun kodu", "kod", "malzeme kodu", "stok kodu"),
    "urun": ("urun", "urun adi", "malzeme", "malzeme adi", "ad"),
    "miktar": ("stok", "stok miktari", "mevcut stok", "eldeki stok", "eldeki", "miktar"),
    "en_az": ("en az", "en az miktar", "minimum", "min stok", "minimum stok", "kritik stok"),
    "hedef": ("hedef", "hedef stok", "maksimum stok", "max stok"),
    "birim": ("birim",),
    "kutu_adedi": ("kutudaki adet", "kutu adedi", "kutu ici adet"),
}
SAYILAR = {"miktar": "Stok", "en_az": "En az miktar", "hedef": "Hedef stok", "kutu_adedi": "Kutudaki adet"}
SABLON_BASLIKLARI = ["Ürün kodu", "Ürün", "Stok", "En az", "Hedef", "Birim", "Kutudaki adet"]


class DosyaOkunamadi(ValueError):
    """Kullanıcıya gösterilecek dosya hatası."""


def sade(metin):
    """Büyük/küçük harf, Türkçe harf, noktalama ve boşluk farkını yok sayar."""
    metin = unicodedata.normalize("NFKD", str(metin or "").replace("İ", "i").replace("I", "i").lower())
    metin = "".join(h for h in metin if not unicodedata.combining(h)).replace("ı", "i")
    return " ".join(re.sub(r"[^\w.+/%]+", " ", metin).split())


def urun_adi(u):
    return ", ".join(p for p in (u.ad, u.doz.replace(" | ", " · "), u.kutu) if p)


def _excel_satirlari(icerik):
    try:
        kitap = load_workbook(io.BytesIO(icerik), read_only=True, data_only=True)
    except (BadZipFile, KeyError, ValueError, OSError) as hata:
        raise DosyaOkunamadi("Bu dosyayı açamadık. Excel (.xlsx) ya da CSV dosyası yükleyin.") from hata
    try:
        yield from kitap.worksheets[0].iter_rows(values_only=True)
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
        raise DosyaOkunamadi("Bu dosyayı açamadık. Excel (.xlsx) ya da CSV dosyası yükleyin.")
    ilk = metin.split("\n", 1)[0]
    return csv.reader(io.StringIO(metin), delimiter=max(";,\t", key=ilk.count))


def _sutunlari_bul(baslik):
    yazilar = [sade(b) for b in baslik]
    yerler = {}
    for alan, adlar in SUTUNLAR.items():
        uyan = [i for i, y in enumerate(yazilar) if y in adlar]
        if len(uyan) > 1:
            raise DosyaOkunamadi(f"Dosyada aynı bilgiye ait iki sütun var: {baslik[uyan[0]]} ve {baslik[uyan[1]]}.")
        if uyan:
            yerler[alan] = uyan[0]
    if "miktar" not in yerler or not {"kod", "urun"} & set(yerler):
        raise DosyaOkunamadi("İlk satırda Ürün kodu (ya da Ürün) ve Stok başlıkları olmalı. Boş şablonu kullanabilirsiniz.")
    return yerler


def satirlari_oku(icerik, dosya_adi):
    """[{satir, kod, urun, miktar, ...}]: hücreler yazıldığı gibi. Stok yazılmamış satır atlanır."""
    ad = dosya_adi.lower()
    if not ad.endswith((".xlsx", ".csv")):
        raise DosyaOkunamadi("Excel (.xlsx) ya da CSV dosyası yükleyin.")
    satirlar = iter(_excel_satirlari(icerik) if ad.endswith(".xlsx") else _csv_satirlari(icerik))
    try:
        yerler = _sutunlari_bul(next(satirlar, ()))
        sonuc = []
        for no, satir in enumerate(satirlar, 2):
            hucre = {alan: satir[i] if i < len(satir) else None for alan, i in yerler.items()}
            if hucre["miktar"] is None or not str(hucre["miktar"]).strip():
                continue   # şablonda doldurulmayan ürünler
            sonuc.append({"satir": no, **hucre})
            if len(sonuc) > EN_COK_SATIR:
                raise DosyaOkunamadi(f"Dosyada en çok {EN_COK_SATIR} dolu satır olabilir.")
    except csv.Error as hata:
        raise DosyaOkunamadi("Bu dosyayı açamadık. Excel (.xlsx) ya da CSV dosyası yükleyin.") from hata
    if not sonuc:
        raise DosyaOkunamadi("Dosyada stok yazılmış satır yok.")
    return sonuc


def tam_sayi(deger, ad):
    """Excel sayısı ya da "1.000" gibi yazı. Boşsa None; ondalıklı ya da eksi değerde hata."""
    if deger is None or not str(deger).strip():
        return None
    if isinstance(deger, float) and deger.is_integer():
        deger = int(deger)
    yazi = str(deger).strip()
    if isinstance(deger, bool) or not re.fullmatch(r"\d+|\d{1,3}(\.\d{3})+", yazi) or isinstance(deger, float):
        raise ValueError(f"{ad} eksi olmayan bir tam sayı olmalı.")
    return int(yazi.replace(".", ""))


def urunlere_bagla(satirlar, urunler):
    """Her satıra ürün ve sayıları ekler. Sorun varsa hata alanına yazılır, satır düşürülmez."""
    kodlar = {u.kod: u for u in urunler}
    adlar = {sade(urun_adi(u)): u for u in urunler}
    sonuc = []
    for s in satirlar:
        kod, yazi = str(s.get("kod") or "").strip(), str(s.get("urun") or "").strip()
        urun = kodlar.get(kod) if kod else adlar.get(sade(yazi))
        kayit = {"satir": s["satir"], "yazi": yazi or kod, "urun": urun, "hata": None,
                 "birim": sade(s.get("birim")).replace("kapsul", "kapsül") or None}
        hatalar = []
        for alan, ad in SAYILAR.items():
            try:
                kayit[alan] = tam_sayi(s.get(alan), ad)
            except ValueError as hata:
                kayit[alan] = None
                hatalar.append(str(hata))
        if hatalar:
            kayit["hata"] = " ".join(hatalar)
        sonuc.append(kayit)
    return sonuc


def sablon(urunler):
    """Bütün ürünlerin yazılı olduğu boş Excel; kullanıcı yalnızca kendi ürünlerinin stoğunu doldurur."""
    kitap = Workbook()
    sayfa = kitap.active
    sayfa.title = "Stok"
    sayfa.append(SABLON_BASLIKLARI)
    for hucre in sayfa[1]:
        hucre.font = Font(bold=True)
    for u in urunler:
        # Tek seçenek varsa yazılır; birden fazlaysa kullanıcı kendi kutusunu yazar.
        tek_kutu = u.kutu_adetleri[0] if len(u.kutu_adetleri) == 1 else None
        sayfa.append([u.kod, urun_adi(u), None, None, None, "kutu", tek_kutu])
        sayfa.cell(sayfa.max_row, 1).number_format = "@"   # 1234567890 gibi kodu Excel sayıya çevirmesin
    for sutun, genislik in zip("ABCDEFG", (14, 70, 10, 10, 10, 10, 16)):
        sayfa.column_dimensions[sutun].width = genislik
    sayfa.freeze_panes = "A2"
    cikti = io.BytesIO()
    kitap.save(cikti)
    return cikti.getvalue()
