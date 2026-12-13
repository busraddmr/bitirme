"""Karşılaştırmada kullanılacak siparişleri seçer: önce son 3 yıl, yetmezse bütün kayıtlar."""
from collections import Counter
from datetime import timedelta

from tedariq.karar.karsilastir import EN_AZ_SIPARIS

# Ekip kararı (13.12.2026): eski fiyatlar bugünü yansıtmaz. 2 yıl yerine 3 yıl seçildi,
# çünkü 2 yılda 43, 3 yılda 57 ürün karşılaştırılabiliyor.
DONEM_YIL = 3


def _yeterli_firma(siparisler):
    return sum(n >= EN_AZ_SIPARIS for n in Counter(s["firma"] for s in siparisler).values())


def donem_sec(siparisler, bugun):
    """(kullanılacak siparişler, dönemin ilk günü). Bütün kayıtlar kullanıldıysa ilk gün None olur."""
    baslangic = (bugun - timedelta(days=365 * DONEM_YIL)).isoformat()
    yeni = [s for s in siparisler if s["siparis"] >= baslangic]
    # Kıyas için iki firma gerekir; ürünün zaten tek yeterli firması varsa o firma yeter.
    gereken = min(2, _yeterli_firma(siparisler))
    if gereken and _yeterli_firma(yeni) >= gereken:
        return yeni, baslangic
    return siparisler, None
