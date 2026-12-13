"""Ekip test talepleriyle dil parçasını ölçer ve tek tablo yazdırır.

Çalıştırma: python -m tedariq.dil.olc  [talep dosyası]
- Bilgi çıkarma (ürün metni hariç): miktar, birim, son tarih için precision, recall, F1.
- Eşleştirme: üç yöntem aynı tabloda; doğru ürün, ilk 3 aday, "bulunamadi" başarısı,
  yanlış ürüne "bulundu" deme sayısı. Yanlış yapılan her talep listelenir.
Bu sonuca bakılarak kural veya eşik DEĞİŞTİRİLMEZ; aksi halde ölçüm geçersiz olur.
"""
import argparse
import csv
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Callable

from tedariq.dil import cikar_kural, cikar_llm
from tedariq.dil.eslestir import Eslestirici
from tedariq.dil.katalog import katalogu_oku
from tedariq.dil.servis import eslesmeyi_bul
from tedariq.ortak.modeller import Talep, Urun

TALEP_YOLU = Path(__file__).resolve().parents[2] / "testler" / "dil" / "talepler_ekip.csv"
BUGUN = date(2026, 12, 13)  # GOREV_RAVZA.md: tüm taleplerde "bugün" 13.12.2026
YONTEMLER = ["kelime", "tfidf", "sozluk"]
ALANLAR = ["miktar", "birim", "son_tarih"]
DURUMLAR = {"bulundu", "emin_degil", "bulunamadi"}
BIRIMLER = {"kutu", "adet", "tablet", "kapsül", "flakon", "şişe", "paket", "koli"}
KURAL_CIKARIM: Callable[[str, date], Talep] = cikar_kural.cikar


@dataclass
class EkipTalebi:
    id: str
    metin: str
    urun_kodlari: frozenset[str]
    miktar: int | None
    birim: str | None
    son_tarih: date | None
    beklenen_durum: str


@dataclass
class AlanSayaci:
    """Bir alan için: doğru değer, fazla/yanlış değer (FP), eksik/yanlış değer (FN).

    Yanlış bir değer hem FP hem FN sayılır: yanlış bir şey söylendi, doğrusu söylenmedi.
    """
    dogru: int = 0
    fazla: int = 0
    eksik: int = 0

    @property
    def precision(self) -> float | None:
        return self.dogru / (self.dogru + self.fazla) if self.dogru + self.fazla else None

    @property
    def recall(self) -> float | None:
        return self.dogru / (self.dogru + self.eksik) if self.dogru + self.eksik else None

    @property
    def f1(self) -> float | None:
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if p and r else (0.0 if p is not None and r is not None else None)


@dataclass
class EslestirmeSonucu:
    toplam: int = 0
    urunlu: int = 0                 # doğru cevabında ürün kodu olan talep
    dogru_urun: int = 0             # "bulundu" ve kod doğru
    ilk_3: int = 0                  # doğru kod adaylar arasında
    bulunamadi_beklenen: int = 0
    bulunamadi_dogru: int = 0
    yanlis_bulundu: int = 0         # "bulundu" ama kod yanlış: en zararlı hata
    durum_uyan: int = 0
    hatalar: list[str] = field(default_factory=list)


# --- Okuma -----------------------------------------------------------------------

def _satiri_coz(satir: dict) -> EkipTalebi:
    """Hatalı satırda ValueError verir; satır ölçüme katılmaz, bildirilir."""
    miktar = satir["miktar"].strip()
    birim = satir["birim"].strip().lower() or None
    tarih = satir["son_tarih"].strip()
    durum = satir["beklenen_durum"].strip()
    if not satir["metin"].strip():
        raise ValueError("metin boş (cümle henüz yazılmamış)")
    if miktar and (not miktar.isdigit() or int(miktar) <= 0):
        raise ValueError(f"miktar pozitif tam sayı değil: '{miktar}'")
    if birim and birim not in BIRIMLER:
        raise ValueError(f"birim listede yok: '{birim}'")
    if durum not in DURUMLAR:
        raise ValueError(f"beklenen_durum geçersiz: '{durum}'")
    return EkipTalebi(
        id=satir["id"].strip(),
        metin=satir["metin"],
        urun_kodlari=frozenset(k.strip() for k in satir["urun_kodu"].split(";") if k.strip()),
        miktar=int(miktar) if miktar else None,
        birim=birim,
        son_tarih=date.fromisoformat(tarih) if tarih else None,
        beklenen_durum=durum,
    )


def talepleri_oku(yol: Path) -> tuple[list[EkipTalebi], list[str]]:
    """(okunan talepler, okunamayan satırlar için açıklamalar)."""
    if not Path(yol).exists():
        return [], []
    talepler, sorunlar = [], []
    with open(yol, encoding="utf-8-sig", newline="") as dosya:
        for satir in csv.DictReader(dosya):
            if not any((v or "").strip() for v in satir.values()):
                continue  # boş satır
            try:
                talepler.append(_satiri_coz(satir))
            except (ValueError, KeyError) as hata:
                sorunlar.append(f"[{satir.get('id', '?')}] okunamadı: {hata}")
    return talepler, sorunlar


# --- Ölçüm --------------------------------------------------------------------------

def cikarimi_olc(talepler: list[EkipTalebi], cikar: Callable[[str, date], Talep]):
    """Her alan için sayaçlar ve yanlış talepler listesi."""
    sayaclar = {alan: AlanSayaci() for alan in ALANLAR}
    hatalar = []
    for t in talepler:
        bulunan = cikar(t.metin, BUGUN)
        farklar = []
        for alan in ALANLAR:
            beklenen, tahmin = getattr(t, alan), getattr(bulunan, alan)
            sayac = sayaclar[alan]
            if tahmin is not None and tahmin == beklenen:
                sayac.dogru += 1
                continue
            sayac.fazla += tahmin is not None
            sayac.eksik += beklenen is not None
            if tahmin != beklenen:
                farklar.append(f"{alan}: beklenen {beklenen}, bulunan {tahmin}")
        if farklar:
            hatalar.append(f"[{t.id}] {t.metin} — " + "; ".join(farklar))
    return sayaclar, hatalar


def eslestirmeyi_olc(talepler: list[EkipTalebi], cikar: Callable[[str, date], Talep],
                     urunler: list[Urun], yontem: str) -> EslestirmeSonucu:
    eslestirici = Eslestirici(urunler, yontem)
    s = EslestirmeSonucu(toplam=len(talepler))
    for t in talepler:
        e = eslesmeyi_bul(cikar(t.metin, BUGUN), eslestirici)
        aday_kodlari = [a.urun.kod for a in e.adaylar]
        secilen = e.secilen.kod if e.secilen else None
        dogru_secim = e.durum == "bulundu" and secilen in t.urun_kodlari
        ilk_3_te = bool(t.urun_kodlari & set(aday_kodlari))
        yanlis = e.durum == "bulundu" and secilen not in t.urun_kodlari

        s.urunlu += bool(t.urun_kodlari)
        s.dogru_urun += dogru_secim
        s.ilk_3 += ilk_3_te
        s.bulunamadi_beklenen += t.beklenen_durum == "bulunamadi"
        s.bulunamadi_dogru += t.beklenen_durum == "bulunamadi" and e.durum == "bulunamadi"
        s.yanlis_bulundu += yanlis
        s.durum_uyan += e.durum == t.beklenen_durum

        if e.durum != t.beklenen_durum or yanlis or (t.urun_kodlari and not ilk_3_te):
            beklenen = ";".join(sorted(t.urun_kodlari)) or "-"
            bulunan = secilen or (";".join(aday_kodlari) or "-")
            s.hatalar.append(f"[{t.id}] {t.metin} — beklenen {t.beklenen_durum} ({beklenen}), "
                             f"bulunan {e.durum} ({bulunan})")
    return s


# --- Rapor ---------------------------------------------------------------------------

def _yuzde(deger: float | None) -> str:
    return "-" if deger is None else f"%{deger * 100:.0f}"


def _oran(pay: int, payda: int) -> str:
    return f"{pay}/{payda} ({_yuzde(pay / payda if payda else None)})"


def _cikarim_tablosu(baslik: str, sayaclar: dict[str, AlanSayaci]) -> list[str]:
    satirlar = [f"\n## Bilgi çıkarma: {baslik}", "",
                "| Alan | Doğru | Fazla/yanlış (FP) | Eksik/yanlış (FN) | Precision | Recall | F1 |",
                "|---|---|---|---|---|---|---|"]
    toplam = AlanSayaci()
    for alan, s in sayaclar.items():
        toplam.dogru, toplam.fazla, toplam.eksik = (toplam.dogru + s.dogru, toplam.fazla + s.fazla,
                                                    toplam.eksik + s.eksik)
        satirlar.append(f"| {alan} | {s.dogru} | {s.fazla} | {s.eksik} | {_yuzde(s.precision)} "
                        f"| {_yuzde(s.recall)} | {_yuzde(s.f1)} |")
    satirlar.append(f"| **toplam** | {toplam.dogru} | {toplam.fazla} | {toplam.eksik} | "
                    f"{_yuzde(toplam.precision)} | {_yuzde(toplam.recall)} | {_yuzde(toplam.f1)} |")
    return satirlar


def _eslestirme_tablosu(sonuclar: dict[str, EslestirmeSonucu]) -> list[str]:
    s = sonuclar
    olcutler = [
        ("Doğru ürün (bulundu + doğru kod)", lambda r: _oran(r.dogru_urun, r.urunlu)),
        ("Doğru ürün ilk 3 adayda", lambda r: _oran(r.ilk_3, r.urunlu)),
        ("\"bulunamadi\" başarısı", lambda r: _oran(r.bulunamadi_dogru, r.bulunamadi_beklenen)),
        ("Yanlış ürüne \"bulundu\" (az olmalı)", lambda r: str(r.yanlis_bulundu)),
        ("Durum uyumu (bulundu/emin_degil/bulunamadi)", lambda r: _oran(r.durum_uyan, r.toplam)),
    ]
    satirlar = ["\n## Ürün eşleştirme (girdi: kural sürümünün çıkardığı ürün metni)", "",
                "| Ölçüt | " + " | ".join(s) + " |", "|---|" + "---|" * len(s)]
    satirlar += [f"| {ad} | " + " | ".join(f(r) for r in s.values()) + " |" for ad, f in olcutler]
    return satirlar


def rapor(talepler: list[EkipTalebi], sorunlar: list[str], urunler: list[Urun]) -> str:
    satirlar = [f"# Dil parçası ölçümü ({len(talepler)} talep, bugün = {BUGUN:%d.%m.%Y})"]
    satirlar += [f"Uyarı: {s}" for s in sorunlar]

    kural_sayac, kural_hata = cikarimi_olc(talepler, KURAL_CIKARIM)
    satirlar += _cikarim_tablosu("kural sürümü", kural_sayac)
    model_hata = []
    istemci = cikar_llm.varsayilan_istemci(azami_bekleme=90)  # kota dolarsa bekler
    if istemci is None:
        satirlar.append("\nBilgi çıkarma: dil modeli tanımlı değil, ölçülmedi.")
    else:
        kurala_dusen = 0

        def model_cikarim(metin: str, bugun: date) -> Talep:
            nonlocal kurala_dusen
            talep = cikar_llm.cikar(metin, bugun, istemci)
            kurala_dusen += bool({cikar_llm.BAGLANTI_YOK, cikar_llm.BOZUK_CEVAP} & set(talep.uyarilar))
            return talep

        model_sayac, model_hata = cikarimi_olc(talepler, model_cikarim)
        satirlar += _cikarim_tablosu(f"dil modeli ({istemci.model})", model_sayac)
        satirlar.append(f"\nModelin cevaplayamadığı, kuralla doldurulan talep: {kurala_dusen}/{len(talepler)}."
                        + (" Bu tablo yalnızca modelin başarısı sayılmaz." if kurala_dusen else ""))

    sonuclar = {y: eslestirmeyi_olc(talepler, KURAL_CIKARIM, urunler, y) for y in YONTEMLER}
    satirlar += _eslestirme_tablosu(sonuclar)

    satirlar.append("\n## Yanlış talepler")
    gruplar = [("Bilgi çıkarma, kural", kural_hata), ("Bilgi çıkarma, dil modeli", model_hata)]
    gruplar += [(f"Eşleştirme, {y}", r.hatalar) for y, r in sonuclar.items()]
    for baslik, hatalar in gruplar:
        if hatalar:
            satirlar += [f"\n### {baslik} ({len(hatalar)})", *[f"- {h}" for h in hatalar]]

    satirlar.append(f"\nNot: {len(talepler)} talep küçük bir deneme sayısıdır; sonuç kesin başarı "
                    "gibi sunulmaz. Bu sonuca bakılarak kural veya eşik değiştirilmez.")
    return "\n".join(satirlar)


def main(argv: list[str] | None = None) -> int:
    ayristirici = argparse.ArgumentParser(description="Dil parçasını ekip talepleriyle ölçer.")
    ayristirici.add_argument("dosya", nargs="?", default=str(TALEP_YOLU))
    yol = Path(ayristirici.parse_args(argv).dosya)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    talepler, sorunlar = talepleri_oku(yol)
    if not talepler:
        for sorun in sorunlar:
            print(f"Uyarı: {sorun}")
        print(f"test talebi yok ({yol})")
        return 0
    print(rapor(talepler, sorunlar, katalogu_oku()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
