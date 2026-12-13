// Stok ekranı: ürün ekleme, yerinde düzeltme, silme. Azalan ürünleri sunucu üste sıralar.
import { birimAlanlariniKur, bul, iste, mesajGoster, oge, sayi, tabloyaYaz, tamSayi, urunAdi } from "./ortak.js";
import { stokYukleme } from "./stok_yukle.js";
import { urunSecici } from "./urun_secici.js";

const BASLIKLAR = [["Ürün"], ["Stok", "sayi"], ["En az", "sayi"], ["Hedef", "sayi"], ["Birim"], ["Durum"], ["İşlem"]];

export function stokEkrani(urunler, talepOlustur) {
  const ADLAR = { miktar: "Stok", en_az: "En az miktar", hedef: "Hedef stok" };
  const yukleme = stokYukleme(urunler, yenile);
  const secici = urunSecici(bul("stok-urun"), "s-urun", urunler, (urun) => birimAlanlariniKur(urun, "s-"));

  function formuAc(acik) {
    bul("stok-formu").hidden = !acik;
    bul("stok-ekle-ac").hidden = bul("stok-yukle-ac").hidden = acik; // ekranda tek ana düğme kalsın
    mesajGoster(bul("stok-hatasi"), "");
    if (acik) secici.odaklan();
  }

  async function duzelt(kayit, alan, girdi) {
    try {
      const yeni = tamSayi(girdi.value, ADLAR[alan]);
      if (yeni === null && alan !== "hedef") throw new Error("Bu alan boş bırakılamaz.");
      const { urun_kod, miktar, en_az, birim, kutu_adedi, hedef } = kayit;
      await iste("/api/stok", "PUT", { urun_kod, miktar, en_az, birim, kutu_adedi, hedef, [alan]: yeni });
      await yenile("Stok kaydedildi.");
    } catch (hata) {
      girdi.setAttribute("aria-invalid", "true");
      bul("stok-durumu").textContent = `Kaydedilmedi: ${hata.message}`;
    }
  }

  async function sil(kayit) {
    if (!confirm(`${urunAdi(kayit.urun)} stok listesinden silinsin mi?`)) return;
    try {
      await iste(`/api/stok/${encodeURIComponent(kayit.urun_kod)}`, "DELETE");
      await yenile("Ürün stok listesinden çıkarıldı.");
    } catch (hata) {
      bul("stok-durumu").textContent = hata.message;
    }
  }

  function satir(k) {
    const ad = urunAdi(k.urun);
    const sayiHucresi = (alan, etiket) => oge("td", { class: "sayi" }, oge("input", {
      value: k[alan] === null ? "" : sayi(k[alan]), inputmode: "numeric", "aria-label": `${ad}: ${etiket}`, onchange: (e) => duzelt(k, alan, e.target),
    }));
    const dugme = (yazi, islem) => oge("button", { type: "button", class: "baglanti", "aria-label": `${yazi}: ${ad}`, onclick: islem }, yazi);
    const kutuBoyu = k.birim === "kutu" && k.urun.birim !== "kutu" ? ` (${sayi(k.kutu_adedi)} ${k.urun.birim})` : "";
    const durum = k.azaldi
      ? [oge("span", { class: "uyari-yazi" }, "Stok azaldı"), dugme("Talep oluştur", () => talepOlustur(k))]
      : ["Yeterli"];
    return oge("tr", {}, oge("td", { class: "metin" }, ad), sayiHucresi("miktar", "stok"), sayiHucresi("en_az", "en az miktar"), sayiHucresi("hedef", "hedef stok"),
      oge("td", {}, k.birim + kutuBoyu), oge("td", {}, ...durum), oge("td", {}, dugme("Sil", () => sil(k))));
  }

  async function yenile(durum = "") {
    const liste = await iste("/api/stok");
    bul("stok-bos").hidden = liste.length > 0;
    bul("stok-kabi").hidden = !liste.length;
    tabloyaYaz(bul("stok-tablosu"), BASLIKLAR, liste.map(satir));
    bul("stok-durumu").textContent = durum;
  }

  async function ekle() {
    const urun = secici.secilen();
    if (!urun) throw new Error("Listeden bir ürün seçin.");
    const miktar = tamSayi(bul("s-miktar").value, "Stok");
    const en_az = tamSayi(bul("s-en-az").value, "En az miktar");
    const hedef = tamSayi(bul("s-hedef").value, "Hedef stok");
    if (miktar === null || en_az === null) throw new Error("Stok ve en az miktarı yazın.");
    // Sunucu aynı ürünü günceller; kullanıcı fark etmeden eski stoğun üstüne yazmasın.
    if ((await iste("/api/stok")).some((k) => k.urun_kod === urun.kod)) throw new Error("Bu ürün listede var. Aşağıdaki satırdan düzeltin.");
    const kutu_adedi = tamSayi(bul("s-kutu-adedi").value, "Kutudaki adet");
    await iste("/api/stok", "PUT", { urun_kod: urun.kod, miktar, en_az, hedef, birim: bul("s-birim").value, kutu_adedi });
  }

  bul("stok-ekle-ac").addEventListener("click", () => formuAc(true));
  bul("stok-yukle-ac").addEventListener("click", yukleme.ac);
  bul("stok-vazgec").addEventListener("click", () => formuAc(false));
  bul("stok-formu").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await ekle();
      bul("stok-formu").reset();
      secici.sec(null);
      formuAc(false);
      await yenile("Stok kaydedildi.");
    } catch (hata) {
      mesajGoster(bul("stok-hatasi"), hata.message);
    }
  });
  birimAlanlariniKur(null, "s-");
  return { yenile };
}
