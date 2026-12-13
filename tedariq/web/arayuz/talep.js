// Yeni talep ekranı: formu okur ve öneri ister. Sonucu oneri.js, cümle kutusunu cumle.js çizer.
import { birimAlanlariniKur, bul, iste, mesajGoster, sayi, tamSayi } from "./ortak.js";
import { cumleKutusu } from "./cumle.js";
import { oneriEkrani } from "./oneri.js";
import { ulkeKaydedildi } from "./ulke.js";
import { urunSecici } from "./urun_secici.js";

// Sunucunun "eksik" dediği bilgi → ekrandaki alan
const ALANLAR = { urun: "t-urun", miktar: "miktar", birim: "birim", kutu_adedi: "kutu-adedi", stok: "stok-miktari", son_tarih: "son-tarih" };

export function talepEkrani(urunler, dilHazir) {
  let stokKaydi = null, sonIstek = null, sira = 0;
  const secici = urunSecici(bul("talep-urun"), "t-urun", urunler, urunSecildi);
  const sonuc = oneriEkrani((agirlik) => sonIstek && oneriIste({ ...sonIstek, agirlik }, true));

  function urunSecildi(urun) {
    sonucuKapat();
    birimAlanlariniKur(urun);
    return stokuOku();
  }

  async function stokuOku() {
    const urun = secici.secilen();
    stokKaydi = null;
    if (urun) {
      const kayitlar = await iste("/api/stok").catch(() => []);
      if (secici.secilen() !== urun) return; // cevap gelene kadar başka ürün seçilmiş
      stokKaydi = kayitlar.find((k) => k.urun_kod === urun.kod) || null;
    }
    stokAlaniniKur();
  }

  function stokAlaniniKur() {
    const k = stokKaydi;
    const kutuBoyu = k && k.birim === "kutu" && k.urun.birim !== "kutu" ? ` (kutuda ${sayi(k.kutu_adedi)} ${k.urun.birim})` : "";
    bul("stok-etiketi").textContent = k ? "Eldeki stok" : `Elinizde kaç ${bul("birim").value || "kutu"} var?`;
    bul("stok-miktari").hidden = Boolean(k);
    mesajGoster(bul("stok-listeden"), k ? `Stok listenizden: ${sayi(k.miktar)} ${k.birim}${kutuBoyu}` : "");
  }

  // Form değişince eski sonuç ekranda kalırsa yeni talebe aitmiş gibi okunur.
  function sonucuKapat() {
    sira += 1;
    sonIstek = null;
    sonuc.kapat();
  }

  function hataGoster(hata) {
    mesajGoster(bul("talep-hatasi"), hata.message);
    const alan = bul(ALANLAR[hata.eksik]);
    if (!alan || alan.hidden) return;
    alan.setAttribute("aria-invalid", "true");
    alan.focus();
  }
  function hatayiTemizle() {
    mesajGoster(bul("talep-hatasi"), "");
    Object.values(ALANLAR).forEach((id) => bul(id).removeAttribute("aria-invalid"));
  }

  function formuOku() {
    const urun = secici.secilen();
    if (!urun) throw Object.assign(new Error("Listeden bir ürün seçin."), { eksik: "urun" });
    return {
      urun_kod: urun.kod, miktar: tamSayi(bul("miktar").value, "Miktar"), birim: bul("birim").value,
      kutu_adedi: tamSayi(bul("kutu-adedi").value, "Kutudaki adet"),
      stok: stokKaydi ? null : tamSayi(bul("stok-miktari").value, "Stok"),
      son_tarih: bul("son-tarih").value || null, agirlik: sonuc.agirlik(),
    };
  }

  async function oneriIste(istek, yalnizAgirlik = false) {
    sira += 1;
    const benim = sira;
    try {
      await ulkeKaydedildi(); // yeni seçilen ülke kaydedilmeden risk hesaplanmasın
      const cevap = await iste("/api/oneri", "POST", istek);
      if (benim !== sira) return; // daha yeni bir istek var; geç gelen cevap onu ezmesin
      sonIstek = istek;
      sonuc.goster(cevap, yalnizAgirlik, istek);
    } catch (hata) {
      if (benim === sira) hataGoster(hata);
    }
  }

  async function formuDoldur(talep, urun) {
    secici.sec(urun);
    bul("miktar").value = talep.miktar ? sayi(talep.miktar) : "";
    if ([...bul("birim").options].some((o) => o.value === talep.birim)) bul("birim").value = talep.birim;
    if (talep.kutu_ici_adet && urun && urun.birim !== "kutu") bul("kutu-adedi").value = talep.kutu_ici_adet;
    bul("son-tarih").value = talep.son_tarih || "";
    stokAlaniniKur();
  }

  const form = bul("talep-formu");
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    hatayiTemizle();
    try { oneriIste(formuOku()); } catch (hata) { hataGoster(hata); }
  });
  form.addEventListener("input", () => { hatayiTemizle(); sonucuKapat(); });
  bul("birim").addEventListener("change", stokAlaniniKur);
  if (dilHazir) cumleKutusu(urunler, formuDoldur);
  urunSecildi(null);

  return {
    // Stok ekranından gelince ürün seçili açılır; miktarı kullanıcı yazar.
    // Hedef stok yazılmışsa miktar bellidir, sonuç hemen gösterilir.
    async urunleAc(kayit) {
      const ulke = bul("t-ulke").value;
      form.reset();
      bul("t-ulke").value = ulke;
      hatayiTemizle();
      secici.sec(urunler.find((u) => u.kod === kayit.urun_kod));
      bul("birim").value = kayit.birim;
      if (kayit.kutu_adedi) bul("kutu-adedi").value = kayit.kutu_adedi;
      if (!kayit.hedef) {
        bul("miktar").focus();
        return;
      }
      bul("miktar").value = sayi(kayit.hedef);
      await stokuOku();
      form.requestSubmit();
    },
    // Stok başka ekranda değişmiş olabilir; eski stokla hesaplanan sonuç gösterilmez.
    stokuYenile() { sonucuKapat(); stokuOku(); },
  };
}
