"""Küçük harfli Türkçe metinde son tarihi bulur ve tarihe çevirir.

"Bugün" dışarıdan verilir; böylece aynı cümle her gün aynı sonucu verir.
Bulunan tarih ifadesi metinden silinir ki içindeki sayılar miktar sanılmasın.
"""
import calendar
import re
from dataclasses import dataclass, field
from datetime import date, timedelta

AYLAR = {  # kök -> ay numarası; ünsüz yumuşaması için iki kök (aralık / aralığa)
    "ocak": 1, "ocağ": 1, "ocag": 1, "şubat": 2, "subat": 2, "mart": 3, "nisan": 4,
    "mayıs": 5, "mayis": 5, "haziran": 6, "temmuz": 7, "ağustos": 8, "agustos": 8,
    "eylül": 9, "eylul": 9, "ekim": 10, "kasım": 11, "kasim": 11,
    "aralık": 12, "aralığ": 12, "aralik": 12, "aralig": 12,
}
# Uzun ad önce: "pazartesi" "pazar"dan, "cumartesi" "cuma"dan önce denenmeli.
GUNLER = {
    "pazartesi": 0, "salı": 1, "sali": 1, "çarşamba": 2, "carsamba": 2,
    "perşembe": 3, "persembe": 3, "cumartesi": 5, "cuma": 4, "pazar": 6,
}
KUCUK_SAYILAR = {"bir": 1, "iki": 2, "üç": 3, "uc": 3, "dört": 4, "dort": 4, "beş": 5,
                 "bes": 5, "altı": 6, "alti": 6, "yedi": 7, "sekiz": 8, "dokuz": 9, "on": 10}
CUMA = 4  # "gelecek hafta" için alınan gün. GEÇİCİ KARAR: haftanın cuması.

_EK = r"[a-zçğıöşü'’]*"
_AY = "|".join(sorted(AYLAR, key=len, reverse=True))
_GUN = "|".join(GUNLER)
_SAYI = r"\d+|" + "|".join(KUCUK_SAYILAR)
_GELECEK_HAFTA = r"(?:haftaya|gelecek\s+hafta(?:nın|nin)?|önümüzdeki\s+hafta(?:nın|nin)?)"

DESEN_ISO = re.compile(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b")
DESEN_NOKTALI = re.compile(r"\b(\d{1,2})[./](\d{1,2})[./](\d{4})\b")
DESEN_GUN_AY = re.compile(rf"\b(\d{{1,2}})\s+({_AY}){_EK}(?:\s+(\d{{4}}){_EK})?")
# "ocağın 20'sine", "mart 3'üne", "aralığın 28'i": ay adı, sonra iyelik ekli gün.
DESEN_AY_GUN = re.compile(rf"\b({_AY}){_EK}\s+(\d{{1,2}})['’]?s?[ıiuü][a-zçğıöşü]*")
DESEN_SURE = re.compile(rf"\b({_SAYI})\s+(gün|gun|hafta)\s+(?:içinde|icinde|içerisinde|zarfında)")
DESEN_AY_SONU = re.compile(rf"\b(?:bu\s+)?ay\s+sonu{_EK}")
DESEN_HAFTAYA_GUN = re.compile(rf"\b{_GELECEK_HAFTA}\s+({_GUN}){_EK}(?:\s+gün{_EK})?")
DESEN_GUN = re.compile(rf"\b({_GUN}){_EK}(?:\s+gün{_EK})?")
DESEN_GELECEK_HAFTA = re.compile(rf"\b{_GELECEK_HAFTA}\b")


@dataclass
class TarihSonucu:
    tarih: date | None = None
    uyarilar: list[str] = field(default_factory=list)
    kalan_metin: str = ""


def _ay_numarasi(kelime: str) -> int:
    return next(no for kok, no in AYLAR.items() if kelime.startswith(kok))


def _gun_numarasi(kelime: str) -> int:
    return next(no for ad, no in GUNLER.items() if kelime.startswith(ad))


def _sonraki_gun(bugun: date, hafta_gunu: int) -> date:
    """Bugünden sonraki ilk o gün (bugün cumaysa "cuma" gelecek cumadır)."""
    fark = (hafta_gunu - bugun.weekday()) % 7 or 7
    return bugun + timedelta(days=fark)


def _gelecek_haftanin_gunu(bugun: date, hafta_gunu: int) -> date:
    """GEÇİCİ KARAR: bir sonraki takvim haftasının (pazartesi-pazar) o günü."""
    gelecek_pazartesi = bugun + timedelta(days=7 - bugun.weekday())
    return gelecek_pazartesi + timedelta(days=hafta_gunu)


def _yilsiz_tarih(bugun: date, ay: int, gun: int) -> date:
    """Yıl yazılmamışsa gelecekteki ilk uygun tarih (bugün dahil)."""
    aday = date(bugun.year, ay, gun)
    return aday if aday >= bugun else date(bugun.year + 1, ay, gun)


def _sayi(yazi: str) -> int:
    return int(yazi) if yazi.isdigit() else KUCUK_SAYILAR[yazi]


def _eslesmeyi_coz(tur: str, e: re.Match, bugun: date) -> tuple[date, str | None]:
    """Bir eşleşmeyi (tarih, uyarı) olarak döndürür. Geçersiz tarihte ValueError verir."""
    if tur == "iso":
        return date(int(e[1]), int(e[2]), int(e[3])), None
    if tur == "noktali":
        return date(int(e[3]), int(e[2]), int(e[1])), None
    if tur == "gun_ay":
        ay, gun = _ay_numarasi(e[2]), int(e[1])
        return (date(int(e[3]), ay, gun) if e[3] else _yilsiz_tarih(bugun, ay, gun)), None
    if tur == "ay_gun":
        return _yilsiz_tarih(bugun, _ay_numarasi(e[1]), int(e[2])), None
    if tur == "sure":
        gun_sayisi = _sayi(e[1]) * (7 if e[2] == "hafta" else 1)
        return bugun + timedelta(days=gun_sayisi), None
    if tur == "ay_sonu":
        son_gun = calendar.monthrange(bugun.year, bugun.month)[1]
        return date(bugun.year, bugun.month, son_gun), None
    if tur == "haftaya_gun":
        return _gelecek_haftanin_gunu(bugun, _gun_numarasi(e[1])), None
    if tur == "gun":
        return _sonraki_gun(bugun, _gun_numarasi(e[1])), None
    # "gelecek hafta": gün yazılmadığı için cuma alınır ve kullanıcı uyarılır.
    tarih = _gelecek_haftanin_gunu(bugun, CUMA)
    return tarih, (f"“Gelecek hafta” o haftanın cuması ({tarih:%d.%m.%Y}) olarak alındı; "
                   "lütfen kontrol edin.")


# Öncelik sırası: özel desen genel desenden önce (ör. "haftaya cuma", "cuma"dan önce).
DESENLER = [
    ("iso", DESEN_ISO), ("noktali", DESEN_NOKTALI), ("gun_ay", DESEN_GUN_AY), ("ay_gun", DESEN_AY_GUN),
    ("sure", DESEN_SURE), ("ay_sonu", DESEN_AY_SONU), ("haftaya_gun", DESEN_HAFTAYA_GUN),
    ("gun", DESEN_GUN), ("gelecek_hafta", DESEN_GELECEK_HAFTA),
]


def tarihi_bul(metin: str, bugun: date) -> TarihSonucu:
    """metin küçük harfli olmalıdır. İlk yazılan tarih alınır."""
    bulunanlar = []  # (konum, tarih, uyarı)
    uyarilar = []
    for tur, desen in DESENLER:
        for e in desen.finditer(metin):
            try:
                tarih, uyari = _eslesmeyi_coz(tur, e, bugun)
                bulunanlar.append((e.start(), tarih, uyari))
            except ValueError:
                uyarilar.append(f"Tarih anlaşılamadı: '{e[0].strip()}'.")
        # Bulunan ifade silinir: içindeki sayılar sonraki desenlere ve miktara karışmaz.
        metin = desen.sub(lambda e: " " * len(e[0]), metin)

    sonuc = TarihSonucu(uyarilar=uyarilar, kalan_metin=metin)
    if not bulunanlar:
        return sonuc
    bulunanlar.sort(key=lambda b: b[0])
    _, sonuc.tarih, uyari = bulunanlar[0]
    if uyari:
        sonuc.uyarilar.append(uyari)
    if len({b[1] for b in bulunanlar}) > 1:
        sonuc.uyarilar.append("Birden fazla tarih yazdınız; ilk yazılan alındı.")
    if sonuc.tarih < bugun:
        sonuc.uyarilar.append(gecmis_tarih_uyarisi(sonuc.tarih))
    return sonuc


def gecmis_tarih_uyarisi(tarih: date) -> str:
    return f"Son tarih geçmişte kalıyor ({tarih:%d.%m.%Y}). Lütfen kontrol edin."
