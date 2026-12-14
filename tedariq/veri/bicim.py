"""Yazıyla girilmiş sayı ve tarihleri okur. Biçim, sütunun tamamına bakılarak bulunur.

1.234 hem bin iki yüz otuz dört hem 1,234 olabilir; 03.04.2026 hem 3 Nisan hem 4 Mart olabilir.
Sütundaki diğer değerler de ayırt ettirmiyorsa tahmin yapılmaz, kullanıcıya sorulur.
"""
import re
from datetime import date, datetime

# Excel'in gerçek sayı ve tarih hücreleri bu biçimlere gerek duymaz.
SAYI_BICIMLERI = {"tr": "1.234,56 (nokta binlik, virgül ondalık)", "en": "1,234.56 (virgül binlik, nokta ondalık)"}
TARIH_BICIMLERI = {"gun_ay": "gün.ay.yıl (03.04.2026 = 3 Nisan)", "ay_gun": "ay.gün.yıl (03.04.2026 = 4 Mart)"}
BELIRSIZ = "belirsiz"

_SAYI = {"tr": re.compile(r"-?(\d{1,3}(\.\d{3})+|\d+)(,\d+)?"), "en": re.compile(r"-?(\d{1,3}(,\d{3})+|\d+)(\.\d+)?")}
_ISO = re.compile(r"(\d{4})-(\d{1,2})-(\d{1,2})")
_TARIH = re.compile(r"(\d{1,2})[./-](\d{1,2})[./-](\d{4}|\d{2})")
_SAAT = re.compile(r"[ T]\d{1,2}:\d{2}(:\d{2}(\.\d+)?)?$")


def bos(deger):
    return deger is None or not str(deger).strip()


def _yazilar(degerler):
    return [str(d).strip() for d in degerler if isinstance(d, str) and d.strip()]


def _karar(uyan):
    """Her yazı için uyduğu biçimler verilir. Yalnızca tek biçime uyan yazılar kanıttır."""
    kanit = {next(iter(u)) for u in uyan if len(u) == 1}
    if len(kanit) == 1:
        return kanit.pop()
    return BELIRSIZ if kanit or any(len(u) > 1 for u in uyan) else None


def _sayi_uyumu(yazi):
    degerler = {b: _sayi(yazi, b) for b in _SAYI}
    if degerler["tr"] == degerler["en"]:
        return set()   # "250" iki biçimde de aynıdır, bir şey kanıtlamaz
    return {b for b, d in degerler.items() if d is not None}


def sayi_bicimi(degerler):
    """tr, en, BELIRSIZ ya da None (ayrım gerektiren yazı yok)."""
    return _karar([_sayi_uyumu(y) for y in _yazilar(degerler)])


def _sayi(yazi, bicim):
    if not _SAYI[bicim].fullmatch(yazi):
        return None
    binlik, ondalik = (".", ",") if bicim == "tr" else (",", ".")
    # 0.125 yazısında sıfırdan sonra binlik ayırıcı olmaz.
    if re.match(rf"-?0\d*{re.escape(binlik)}", yazi):
        return None
    return float(yazi.replace(binlik, "").replace(ondalik, "."))


def sayi_oku(deger, bicim=None):
    """Sayı ya da None (okunamadı). bicim yoksa yalnızca ayırıcısız yazı okunur."""
    if isinstance(deger, bool) or bos(deger):
        return None
    if isinstance(deger, (int, float)):
        return float(deger) if deger == deger and abs(deger) != float("inf") else None
    if not isinstance(deger, str):
        return None
    return _sayi(deger.strip(), bicim or "tr")


def _tarih(yazi, bicim):
    e = _TARIH.fullmatch(yazi)
    if not e:
        return None
    ilk, ikinci, yil = int(e[1]), int(e[2]), int(e[3])
    gun, ay = (ilk, ikinci) if bicim == "gun_ay" else (ikinci, ilk)
    try:
        return date(yil + 2000 if yil < 100 else yil, ay, gun)
    except ValueError:
        return None


def _tarih_uyumu(yazi):
    yazi = _SAAT.sub("", yazi)
    sonuc = {b: _tarih(yazi, b) for b in TARIH_BICIMLERI}
    if sonuc["gun_ay"] == sonuc["ay_gun"]:
        return set()   # 05.05.2026 ya da tarih olmayan yazı
    return {b for b, t in sonuc.items() if t}


def tarih_bicimi(degerler):
    """gun_ay, ay_gun, BELIRSIZ ya da None (ayrım gerektiren yazı yok)."""
    return _karar([_tarih_uyumu(y) for y in _yazilar(degerler)])


def tarih_oku(deger, bicim=None):
    if isinstance(deger, datetime):
        return deger.date()
    if isinstance(deger, date):
        return deger
    if not isinstance(deger, str):
        return None
    yazi = _SAAT.sub("", deger.strip())
    iso = _ISO.fullmatch(yazi)
    if iso:
        try:
            return date(*map(int, iso.groups()))
        except ValueError:
            return None
    return _tarih(yazi, bicim or "gun_ay")
