"""veri/katalog.csv dosyasını ürün listesine (list[Urun]) çevirir.

Yalnızca okur; ürünlerin nasıl oluşturulduğu Büşra'nın veri hazırlama işidir.
"""
import csv
from pathlib import Path

from tedariq.ortak.modeller import Urun

# Proje kökünden göreli yol; testler ve servis aynı dosyayı kullanır.
KATALOG_YOLU = Path(__file__).resolve().parents[2] / "veri" / "katalog.csv"


def _adetleri_ayir(metin: str) -> list[int]:
    """'10;672;1000' -> [10, 672, 1000]. Boş metin boş liste olur."""
    return [int(parca) for parca in metin.split(";") if parca.strip()]


def katalogu_oku(yol: Path = KATALOG_YOLU) -> list[Urun]:
    # utf-8-sig: dosya Excel'den geldiği için başında BOM bulunuyor.
    with open(yol, encoding="utf-8-sig", newline="") as dosya:
        return [
            Urun(
                kod=satir["kod"],
                grup=satir["grup"],
                ad=satir["ad"],
                doz=satir["doz"],
                birim=satir["birim"],
                kutu=satir["kutu"],
                kutu_adetleri=_adetleri_ayir(satir["kutu_adetleri"]),
            )
            for satir in csv.DictReader(dosya)
        ]
