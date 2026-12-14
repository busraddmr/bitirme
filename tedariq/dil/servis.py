"""Dil parçasının web'e açılan tek kapısı: talebi_yorumla(metin, urunler, bugun) -> TalepYorumu.

Bilgiyi çıkarır, ürünü eşleştirir, eksikleri bildirir. Stok bu fonksiyona verilmez.
Deneme: python -m tedariq.dil.servis "1.000 kutu izoniazid 300 mg lazım"
"""
import argparse
import re
import sys
from datetime import date

from tedariq.dil import cikar_llm
from tedariq.dil.cikar_kural import BIRDEN_FAZLA_URUN
from tedariq.dil.eslestir import Eslestirici
from tedariq.ortak.modeller import Eslesme, Talep, TalepYorumu, Urun, UrunAdayi

ESLESTIRME_YONTEMI = "sozluk"  # (c) sözlük + TF-IDF; Aşama 5'te üç yöntem karşılaştırılır

_eslestiriciler: dict[tuple, Eslestirici] = {}


def _eslestirici(urunler: list[Urun]) -> Eslestirici:
    """Katalog değişmedikçe eşleştirici bir kez kurulur (her talepte yeniden kurulmaz)."""
    anahtar = tuple((u.kod, u.ad, u.doz, u.birim, u.kutu) for u in urunler)
    if anahtar not in _eslestiriciler:
        _eslestiriciler.clear()
        _eslestiriciler[anahtar] = Eslestirici(urunler, ESLESTIRME_YONTEMI)
    return _eslestiriciler[anahtar]


def eslesmeyi_bul(talep: Talep, eslestirici: Eslestirici) -> Eslesme:
    """Çıkarılmış talebin ürününü eşleştirir. Ölçüm (olc.py) de aynı kuralı kullanır."""
    if BIRDEN_FAZLA_URUN in talep.uyarilar:
        return Eslesme(durum="emin_degil", adaylar=[],
                       gerekce="Birden fazla ürün yazıldı; her ürün için ayrı talep girilmeli.")
    if talep.urun_metni is None:
        return Eslesme(durum="bulunamadi", gerekce="Cümlede ürün adı bulunamadı.")
    return eslestirici.eslestir(talep.urun_metni, talep.kutu_ici_adet)


def kodla_bul(metin: str, urunler: list[Urun]) -> Urun | None:
    """Cümlede yazan ürün kodu. Yalnızca rakamdan oluşan kod miktarla karışabileceği için aranmaz."""
    kelimeler = set(re.findall(r"[^\s,;:'’()\"]+", metin.lower().rstrip(".!?")))
    uyan = [u for u in urunler if len(u.kod) > 2 and not u.kod.isdigit() and u.kod.lower() in kelimeler]
    return uyan[0] if len(uyan) == 1 else None


def yuklenen_veride(eslesme: Eslesme, metin: str, urunler: list[Urun]) -> Eslesme:
    """Şirketin yüklediği katalogda ürün yalnızca koduyla kesin seçilir; benzer ad aday olarak sorulur.

    Eşikler ilaç adlarıyla seçildi. "Rulman 6204" yazana, listede yalnızca 6205 varken "bulundu" denmemeli.
    """
    urun = kodla_bul(metin, urunler)
    if urun:
        return Eslesme(durum="bulundu", secilen=urun, adaylar=[UrunAdayi(urun=urun, benzerlik=1)],
                       gerekce=f"Cümlede {urun.kod} ürün kodu yazıyor.")
    if eslesme.durum == "bulundu":
        return Eslesme(durum="emin_degil", adaylar=eslesme.adaylar, gerekce="Ürün kodu yazılmadı; ürünü onaylayın.")
    return eslesme


def talebi_yorumla(metin: str, urunler: list[Urun], bugun: date) -> TalepYorumu:
    talep = cikar_llm.cikar(metin or "", bugun)
    eslesme = eslesmeyi_bul(talep, _eslestirici(urunler))
    # Global Fund ürünlerinin grubu vardır; yüklenen dosyadan gelen ürünlerin grubu boştur.
    if urunler and not any(u.grup for u in urunler):
        eslesme = yuklenen_veride(eslesme, metin or "", urunler)
    return TalepYorumu(talep=talep, eslesme=eslesme)


def _yazdir(yorum: TalepYorumu) -> None:
    t, e = yorum.talep, yorum.eslesme
    print(f"Cümle      : {t.ham_metin}")
    print(f"Ürün metni : {t.urun_metni}")
    print(f"Miktar     : {t.miktar} {t.birim or ''}".rstrip())
    print(f"Kutu içi   : {t.kutu_ici_adet}")
    print(f"Son tarih  : {t.son_tarih}")
    print(f"Eksik      : {', '.join(t.eksik_alanlar) or '-'}")
    for uyari in t.uyarilar:
        print(f"Uyarı      : {uyari}")
    print(f"Eşleşme    : {e.durum} ({e.gerekce})")
    for aday in e.adaylar:
        u = aday.urun
        print(f"  - {u.kod}  {u.ad} | {u.doz} | {u.birim} {u.kutu}  benzerlik {aday.benzerlik}")


def main() -> None:
    from tedariq.dil.katalog import katalogu_oku  # dosya okuma yalnızca komut satırında

    ayristirici = argparse.ArgumentParser(description="Talep cümlesini yorumlar.")
    ayristirici.add_argument("metin")
    ayristirici.add_argument("--bugun", type=date.fromisoformat, default=date.today(),
                             help="YYYY-AA-GG; verilmezse bugünün tarihi")
    argumanlar = ayristirici.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # Windows konsolunda Türkçe harf çökertmesin
    _yazdir(talebi_yorumla(argumanlar.metin, katalogu_oku(), argumanlar.bugun))


if __name__ == "__main__":
    main()
