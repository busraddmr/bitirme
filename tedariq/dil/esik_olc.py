"""eslestir.py içindeki eşiklerin nasıl seçildiğini tekrar üretir.

Ekip test talepleri burada KULLANILMAZ; yalnızca sözlük çiftleri, katalogda olmayan
kelimeler ve yazım hatası örnekleri ölçülür. Çalıştırma: python -m tedariq.dil.esik_olc
"""
from tedariq.dil.benzerlik import sozlugu_oku
from tedariq.dil.eslestir import Eslestirici
from tedariq.dil.katalog import katalogu_oku

ILGISIZ = ["parasetamol", "ibuprofen", "aspirin", "metformin", "insulin", "nitril", "eldiven",
           "cerrahi", "maske", "siringa", "gazli", "bez", "omeprazol", "diklofenak", "serum",
           "fizyolojik", "antibiyotik", "vitamin", "atropin", "heparin", "morfin", "kortizon"]
YAZIM_HATALI = ["izoniasit", "rifampsin", "etambutl", "pirazinamit", "lamivudn", "efavirens",
                "zidovudn", "artemetr"]


def _en_yakin(eslestirici: Eslestirici, kelime: str) -> tuple[float, str]:
    matris = eslestirici.yontem.benzerlik(eslestirici.yontem.on_isle(kelime).split())
    sutun = int(matris.max(axis=0).argmax())
    return float(matris.max()), eslestirici.kelimeler[sutun]


def _dogru_cift_puani(eslestirici: Eslestirici, turkce: str, ingilizce: str) -> float:
    matris = eslestirici.yontem.benzerlik(eslestirici.yontem.on_isle(turkce).split())
    return float(matris[:, eslestirici.kelime_sirasi[ingilizce]].max())


def main() -> None:
    urunler = katalogu_oku()
    ciftler = [(t, e) for t, e in sozlugu_oku() if " " not in t and " " not in e and t != "fosfat"]
    print(f"{len(ciftler)} sözlük çifti, {len(ILGISIZ)} ilgisiz kelime, {len(YAZIM_HATALI)} yazım hatası")
    for yontem in ["kelime", "tfidf", "sozluk"]:
        e = Eslestirici(urunler, yontem)
        dogru = sorted((round(_dogru_cift_puani(e, t, en), 2), t) for t, en in ciftler)
        ilgisiz = sorted(((round(_en_yakin(e, k)[0], 2), k, _en_yakin(e, k)[1]) for k in ILGISIZ),
                         reverse=True)
        hatali = sorted((round(_en_yakin(e, k)[0], 2), k) for k in YAZIM_HATALI)
        print(f"\n== {yontem} (eşikler: {e.esik}, {e.guclu_esik})")
        print("  doğru çift, en düşük 5:   ", dogru[:5])
        print("  ilgisiz, en yüksek 5:     ", ilgisiz[:5])
        print("  yazım hatası, en düşük 5: ", hatali[:5])


if __name__ == "__main__":
    main()
