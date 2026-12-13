"""Dil modeli olmadan, kurallarla talep cümlesinden bilgi çıkarır: cikar(metin, bugun) -> Talep.

İnternet yokken yedek olarak çalışır ve raporda dil modeliyle karşılaştırılır.
Miktar cümledeki haliyle verilir; kutu-tablet çevirisi karar parçasının işidir.
"""
import re
from dataclasses import dataclass
from datetime import date

from tedariq.dil.normallestir import kucuk_harf
from tedariq.dil.sayilar import carpan_mi, kelimeleri_topla, rakam_mi, sayi_kelimesi_mi
from tedariq.dil.tarih import tarihi_bul
from tedariq.ortak.modeller import Talep

BIRDEN_FAZLA_URUN = "Birden fazla ürün yazdınız. Her ürün için ayrı talep girin."
STOK_KULLANILMADI = "Cümledeki stok bilgisi kullanılmadı; stok, stok listesinden alınır."

# Kelimenin başı -> ORTAK.md'deki birim adı. "tane" günlük dilde "adet" demektir.
BIRIM_KOKLERI = {
    "kutu": "kutu", "adet": "adet", "tane": "adet", "tablet": "tablet",
    "kapsül": "kapsül", "kapsul": "kapsül", "flakon": "flakon", "şişe": "şişe",
    "sise": "şişe", "paket": "paket", "koli": "koli",
}
DOZ_BIRIMLERI = {"mg", "mcg", "µg", "g", "gr", "ml", "iu", "miligram", "gram", "mililitre", "%"}
# Ek almış doz birimi de dozdur: "400 miligramlık", "250 gramlık", "5 mililitrelik".
EKLI_DOZ_BIRIMI = re.compile(r"^(?:mg|mcg|gr|ml|miligram|mikrogram|gram|mililitre)\w*$")
DOZ_BAGLACLARI = {"+", "/"}  # 75/150 mg, 300+300 mg: birleşik ilaç dozu
# Miktara bağlı olmayan birim kelimesi: paket birimleri atılır; tablet, kapsül, flakon
# biçim bilgisidir ("kapsülden 40 kutu"), eşleştirme için ürün metninde kalır.
PAKET_BIRIMLERI = {"kutu", "adet", "paket", "koli", "şişe"}
LIK_EKLERI = {"lik", "lık", "luk", "lük", "li", "lı", "lu", "lü"}
KUTU_ICI_ON_KELIMELERI = {"kutuda", "kutusunda", "kutularda", "kutusu"}
ADET_KELIMELERI = {"tablet", "kapsül", "kapsul", "adet", "tane"}

# Stok: "elimizde", "stokta", "depomuzda" gibi bulunma ekli kelimeler veya "var" fiili.
STOK_KELIMESI = re.compile(r"^(?:elimiz|elim|stok|stoğ|stog|depo|ambar)\w*(?:da|de|ta|te)$")
STOK_KELIMELERI = {"eldeki", "elde", "mevcut", "mevcutta", "mevcudumuz"}
STOK_FIILLERI = {"var", "mevcut", "kaldı", "bulunuyor", "bulunmakta", "duruyor"}
STOK_ARAMA_PENCERESI = 4  # sayıdan önce/sonra kaç kelimeye bakılır; cümle bölümü dışına taşmasın
TALEP_KELIMELERI = {"lazım", "lazim", "gerek", "gerekiyor", "gerekli", "istiyoruz", "istiyorum"}
BOLUM_SINIRLARI = {",", ";", ".", "!", "?", "ama", "fakat", "ancak"}

BELIRSIZ_MIKTAR = {"birkaç", "birkac", "biraz", "birazcık", "bolca", "yeterince", "epey",
                   "epeyce", "miktar"}
# İki ürünü ayıran kelimeler. Virgül ayırıcı DEĞİLDİR: virgülden sonra çoğu zaman tarih veya
# fiil gelir ("..., 2 hafta içinde gelmeli"); ilk ölçümde ikinci ürün sanılıyordu.
AYIRICILAR = {"ve", "ile"}
# Talep cümlelerinde sık geçen fiiller; ürün adı değildir. Liste tam olamaz: listede olmayan
# kelimeler eşleştirmede, katalogda karşılığı yoksa ayrıca yok sayılır (eslestir.py).
TALEP_FIILLERI = {
    "gelsin", "gelmeli", "gelmesi", "gelmesini", "olsun", "olmalı", "olması", "edelim", "edin",
    "edilsin", "edilmeli", "verelim", "verin", "verilsin", "alalım", "alın", "alınacak",
    "gönderin", "gönderilsin", "gönderelim", "sağlansın", "sağlayın", "ulaşsın", "ulaşmalı",
    "bekliyoruz", "gerekmekte", "gerekecek", "istenmektedir", "lazımdı", "isteriz", "rica",
}
DOLGU_KELIMELERI = TALEP_KELIMELERI | {
    "gerekmektedir", "istenir", "istiyor", "rica", "ediyoruz", "ederiz", "ediyorum",
    "ihtiyaç", "ihtiyacı", "ihtiyacımız", "ihtiyacimiz", "sipariş", "siparişi", "siparis",
    "almak", "alalım", "alınsın", "alınması", "alınmalı", "temin", "edilmesi", "edilsin",
    "talep", "talebi", "acil", "acilen", "lütfen", "lutfen", "hemen", "için", "icin",
    "kadar", "bize", "bizim", "toplam", "daha", "olarak", "an", "önce", "en", "geç",
    "son", "tarih", "tarihi", "teslim", "teslimat", "mı", "mi", "olsun", "lazımdır",
    "bir", "şu", "bu", "da", "de", "ki", "yok",
} | STOK_FIILLERI | STOK_KELIMELERI | BELIRSIZ_MIKTAR | TALEP_FIILLERI


@dataclass
class SayiIfadesi:
    """Cümlede bir sayı ve ne olduğu: doz, kutu içi adet, stok, talep miktarı."""
    bas: int            # ilk kelimenin sırası
    son: int            # son kelimeden sonraki sıra
    deger: float
    rakamla: bool       # "1000" gibi rakamla mı yazıldı, "bir" gibi yazıyla mı
    tur: str = ""       # doz | kutu_ici | stok | miktar | yalin
    birim: str | None = None


def _kelimelere_ayir(metin: str) -> list[str]:
    # Bitişik yazılanlar ayrılır: "300mg" -> "300 mg", "672'lik" / "672lik" -> "672 lik".
    metin = re.sub(r"(\d)['’]", r"\1 ", metin)
    # Kelimeden sonraki kesme işaretli ek atılır: "mg'dan" -> "mg", "3tc'den" -> "3tc".
    # Sayıdan sonraki ek ("672'lik") yukarıda ayrıldı; kutu içi adeti gösterir, korunur.
    metin = re.sub(r"([^\W\d_])['’][^\W\d_]+", r"\1", metin)
    metin = re.sub(r"(\d)(mg|mcg|ml|gr|g|iu|lik|lık|luk|lük|li|lı|lu|lü)\b", r"\1 \2", metin)
    # "3tc" gibi rakamla başlayan kısaltmalar tek kelime kalır.
    return re.findall(r"\d+[^\W\d_]+\w*|\d+(?:[.,]\d+)*|[^\W\d_]+|[^\w\s]", metin)


def _birim(kelime: str) -> str | None:
    return next((birim for kok, birim in BIRIM_KOKLERI.items() if kelime.startswith(kok)), None)


def _sayilari_bul(kelimeler: list[str]) -> list[SayiIfadesi]:
    """Ardışık sayı kelimelerini tek ifade yapar: '1,5 bin', 'iki yüz elli'."""
    ifadeler, i = [], 0
    while i < len(kelimeler):
        if not (rakam_mi(kelimeler[i]) or sayi_kelimesi_mi(kelimeler[i])):
            i += 1
            continue
        j = i + 1
        # Rakamdan sonra yalnızca çarpan gelebilir ("10 bin"); iki rakam ayrı sayıdır.
        while j < len(kelimeler) and sayi_kelimesi_mi(kelimeler[j]) and (
                not rakam_mi(kelimeler[j - 1]) or carpan_mi(kelimeler[j])):
            j += 1
        parca = kelimeler[i:j]
        ifadeler.append(SayiIfadesi(i, j, kelimeleri_topla(parca), any(map(rakam_mi, parca))))
        i = j
    return ifadeler


def _stok_mu(kelimeler: list[str], ifade: SayiIfadesi, kullanilan: set[int]) -> bool:
    """Sayının önünde "elimizde/stokta" veya arkasında "var" varsa stok bilgisidir."""
    for k in range(ifade.bas - 1, max(-1, ifade.bas - 1 - STOK_ARAMA_PENCERESI), -1):
        if kelimeler[k] in BOLUM_SINIRLARI:
            break
        if STOK_KELIMESI.match(kelimeler[k]) or kelimeler[k] in STOK_KELIMELERI:
            kullanilan.add(k)
            return True
    for k in range(ifade.son, min(len(kelimeler), ifade.son + STOK_ARAMA_PENCERESI + 1)):
        if kelimeler[k] in BOLUM_SINIRLARI or kelimeler[k] in TALEP_KELIMELERI:
            break
        if kelimeler[k] in STOK_FIILLERI:
            kullanilan.add(k)
            return True
    return False


def _siniflandir(kelimeler: list[str], ifade: SayiIfadesi, kullanilan: set[int]) -> None:
    """Sayının ne olduğunu çevresindeki kelimelere bakarak belirler."""
    sonraki = kelimeler[ifade.son] if ifade.son < len(kelimeler) else ""
    onceki = kelimeler[ifade.bas - 1] if ifade.bas > 0 else ""

    if (sonraki in DOZ_BIRIMLERI or EKLI_DOZ_BIRIMI.match(sonraki) or sonraki in DOZ_BAGLACLARI
            or onceki in DOZ_BAGLACLARI | {"%"}):
        ifade.tur = "doz"  # doz ürün metninde kalır; eşleştirme için gereklidir
        return

    kutu_ici_eki = sonraki in LIK_EKLERI or re.fullmatch(
        r"(?:tablet|kapsül|kapsul)(?:lik|lık|luk|lük|li|lı|lu|lü)", sonraki)
    if kutu_ici_eki or (sonraki in ADET_KELIMELERI and onceki in KUTU_ICI_ON_KELIMELERI):
        ifade.tur = "kutu_ici"
        kullanilan.update(range(ifade.bas, ifade.son + 1))
        if kutu_ici_eki and ifade.son + 1 < len(kelimeler) and kelimeler[ifade.son + 1].startswith("kutu"):
            kullanilan.add(ifade.son + 1)
        if not kutu_ici_eki:
            kullanilan.add(ifade.bas - 1)
        return

    ifade.birim = _birim(sonraki)
    son = ifade.son + 1 if ifade.birim else ifade.son
    kullanilan.update(range(ifade.bas, son))
    if _stok_mu(kelimeler, SayiIfadesi(ifade.bas, son, 0, True), kullanilan):
        ifade.tur = "stok"
    elif ifade.birim:
        ifade.tur = "miktar"
    else:
        ifade.tur = "yalin" if ifade.rakamla else "yok"  # yazıyla yalın "bir": "bir an önce"


def _urun_parcalari(kelimeler: list[str], kullanilan: set[int]) -> list[str]:
    """Kullanılmayan kelimelerden ürün metnini kurar; ayırıcılara göre parçalara böler."""
    parcalar, simdiki = [], []
    for k, kelime in enumerate(kelimeler):
        if k in kullanilan:
            continue
        if kelime in AYIRICILAR:
            parcalar.append(simdiki)
            simdiki = []
        elif (kelime in DOLGU_KELIMELERI or _birim(kelime) in PAKET_BIRIMLERI
              or kelime in LIK_EKLERI or STOK_KELIMESI.match(kelime) or kelime == ","):
            continue
        elif kelime.isalnum() or kelime in DOZ_BAGLACLARI or kelime == "%" or rakam_mi(kelime):
            simdiki.append(kelime)
    parcalar.append(simdiki)
    metinler = [" ".join(p) for p in parcalar if any(ch.isalpha() for ch in " ".join(p))]
    return [re.sub(r"\s*([+/])\s*", r"\1", m) for m in metinler]


def _miktari_sec(ifadeler: list[SayiIfadesi], uyarilar: list[str]) -> tuple[int | None, str | None]:
    miktarlar = [s for s in ifadeler if s.tur == "miktar"]
    yalinlar = [s for s in ifadeler if s.tur == "yalin"]
    if len(miktarlar) == 1:
        secilen = miktarlar[0]
    elif not miktarlar and len(yalinlar) == 1:
        secilen = yalinlar[0]  # birimsiz rakam: miktar olur, birim kullanıcıya sorulur
    else:
        if len(yalinlar) > 1:
            uyarilar.append("Cümlede birden fazla sayı var; miktar anlaşılamadı.")
        return None, None
    if secilen.deger != int(secilen.deger) or secilen.deger <= 0:
        uyarilar.append(f"Miktar pozitif tam sayı olmalı; '{secilen.deger:g}' alınmadı.")
        return None, secilen.birim
    return int(secilen.deger), secilen.birim


def _belirsiz_birim(kelimeler: list[str]) -> str | None:
    """'birkaç kutu' -> 'kutu': miktar belirsiz olsa da birim bellidir."""
    for k, kelime in enumerate(kelimeler[:-1]):
        if kelime in BELIRSIZ_MIKTAR:
            return _birim(kelimeler[k + 1])
    return None


def eksik_alanlari(urun, miktar, birim, son_tarih) -> list[str]:
    """ORTAK.md'deki sırayla: urun, miktar, birim, son_tarih. Kural ve model sürümü ortak kullanır."""
    alanlar = {"urun": urun, "miktar": miktar, "birim": birim, "son_tarih": son_tarih}
    return [ad for ad, deger in alanlar.items() if deger is None]


def cikar(metin: str, bugun: date) -> Talep:
    tarih = tarihi_bul(kucuk_harf(metin), bugun)
    uyarilar = list(tarih.uyarilar)
    kelimeler = _kelimelere_ayir(tarih.kalan_metin)

    ifadeler = _sayilari_bul(kelimeler)
    kullanilan: set[int] = set()
    for ifade in ifadeler:
        _siniflandir(kelimeler, ifade, kullanilan)

    urun_parcalari = _urun_parcalari(kelimeler, kullanilan)
    miktar_sayisi = sum(s.tur == "miktar" for s in ifadeler)
    if len(urun_parcalari) > 1 or miktar_sayisi > 1:
        # Biri seçilirse kullanıcı yanlış ürünü onaylayabilir; hiçbiri seçilmez.
        uyarilar.append(BIRDEN_FAZLA_URUN)
        urun_metni, miktar, birim = None, None, None
    else:
        urun_metni = urun_parcalari[0] if urun_parcalari else None
        miktar, birim = _miktari_sec(ifadeler, uyarilar)
        birim = birim or _belirsiz_birim(kelimeler)

    if any(s.tur == "stok" for s in ifadeler):
        uyarilar.append(STOK_KULLANILMADI)
    kutu_ici = next((int(s.deger) for s in ifadeler
                     if s.tur == "kutu_ici" and s.deger == int(s.deger) and s.deger > 0), None)

    return Talep(
        ham_metin=metin,
        urun_metni=urun_metni,
        miktar=miktar,
        birim=birim,
        kutu_ici_adet=kutu_ici,
        son_tarih=tarih.tarih,
        eksik_alanlar=eksik_alanlari(urun_metni, miktar, birim, tarih.tarih),
        uyarilar=uyarilar,
    )
