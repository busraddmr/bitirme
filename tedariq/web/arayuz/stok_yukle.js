// Stok dosyası yükleme: dosya okunur, sonuç gösterilir, kullanıcı onaylayınca kaydedilir.
import { bul, iste, mesajGoster, oge, sayi, sayiHucresi, tabloyaYaz, urunAdi } from "./ortak.js";
import { urunSecici } from "./urun_secici.js";

const BASLIKLAR = [["Satır", "sayi"], ["Ürün"], ["Stok", "sayi"], ["En az", "sayi"], ["Hedef", "sayi"], ["Birim"], ["Durum"]];
const yaz = (x) => (x === null ? "–" : sayi(x));

async function dosyayiGonder(dosya, ad) {
  let cevap;
  try {
    cevap = await fetch(`/api/stok/dosya?ad=${encodeURIComponent(ad)}`, { method: "POST", body: dosya });
  } catch {
    throw new Error("Dosya okunamadı. Dosya Excel'de açıksa kapatın, baslat.bat penceresinin açık olduğunu kontrol edin.");
  }
  const veri = await cevap.json().catch(() => ({}));
  if (!cevap.ok) throw new Error(veri.mesaj || "Beklenmeyen bir hata oluştu.");
  return veri.satirlar;
}

export function stokYukleme(urunler, kaydedilince) {
  let satirlar = [], sira = 0; // sira: yeni dosya seçilince ya da vazgeçilince eski cevap yok sayılır
  const hazir = () => satirlar.filter((s) => !s.hata);
  const hataYaz = (hata) => mesajGoster(bul("yukleme-hatasi"), hata ? hata.message : "");

  function sonucuKapat() {
    sira += 1;
    satirlar = [];
    bul("yukleme-sonucu").hidden = bul("yukleme-kaydet").hidden = true;
    hataYaz(null);
  }

  function ac(acik) {
    sonucuKapat();
    bul("yukleme").hidden = !acik;
    bul("stok-yukle-ac").hidden = bul("stok-ekle-ac").hidden = acik;
    if (acik) bul("stok-dosyasi").focus();
  }

  function urunHucresi(s, i) {
    if (s.urun) return oge("td", { class: "metin" }, urunAdi(s.urun));
    const kap = oge("div", { class: "alan" });
    urunSecici(kap, `y-urun-${i}`, urunler, (urun) => { if (urun) urunuBagla(s, urun); });
    return oge("td", { class: "metin" }, `Dosyada: ${s.yazi || "(boş)"}`, kap);
  }

  function durumHucresi(s) {
    if (s.hata) return oge("td", { class: "metin" }, oge("span", { class: "satir-hatasi" }, s.hata));
    return oge("td", {}, s.guncelleme ? "Listede var, güncellenecek" : "Eklenecek");
  }

  function ciz() {
    const n = hazir().length, sorunlu = satirlar.length - n;
    bul("yukleme-sonucu").hidden = false;
    bul("yukleme-ozeti").textContent = `${sayi(satirlar.length)} satır okundu, ${sayi(n)} satır hazır.`
      + (sorunlu ? ` ${sayi(sorunlu)} satır kaydedilmeyecek, nedeni yanında yazıyor.` : "");
    mesajGoster(bul("yukleme-kaydet"), n ? `${sayi(n)} ürünü kaydet` : "");
    tabloyaYaz(bul("yukleme-tablosu"), BASLIKLAR, satirlar.map((s, i) => oge("tr", {},
      sayiHucresi(String(s.satir)), urunHucresi(s, i), sayiHucresi(yaz(s.miktar)), sayiHucresi(yaz(s.en_az)), sayiHucresi(yaz(s.hedef)),
      oge("td", {}, s.birim || "–", s.kutu_adedi && s.birim === "kutu" ? oge("small", {}, `kutuda ${sayi(s.kutu_adedi)}`) : null),
      durumHucresi(s))));
  }

  // Kullanıcının seçtiği ürünle satır sunucuda yeniden denetlenir; kurallar burada tekrar yazılmaz.
  async function urunuBagla(s, urun) {
    const ayni = satirlar.find((x) => x !== s && x.urun && x.urun.kod === urun.kod);
    if (ayni) {
      hataYaz(new Error(`Bu ürün ${ayni.satir}. satırda da var.`));
      return;
    }
    const degerler = [urun.kod, s.miktar, s.en_az, s.hedef, s.birim, s.kutu_adedi].map((x) => x ?? "");
    const csv = `Ürün kodu;Stok;En az;Hedef;Birim;Kutudaki adet\n${degerler.join(";")}`;
    const benim = sira;
    try {
      const [yeni] = await dosyayiGonder(new Blob([csv]), "satir.csv");
      if (benim !== sira) return;
      hataYaz(null);
      Object.assign(s, yeni, { satir: s.satir, yazi: s.yazi });
      ciz();
    } catch (hata) {
      if (benim === sira) hataYaz(hata);
    }
  }

  async function dosyaSecildi(girdi) {
    const dosya = girdi.files[0];
    if (!dosya) return;
    sonucuKapat();
    const benim = sira;
    try {
      const sonuc = await dosyayiGonder(dosya, dosya.name);
      if (benim !== sira) return;
      satirlar = sonuc;
      ciz();
    } catch (hata) {
      if (benim === sira) hataYaz(hata);
    }
    girdi.value = ""; // aynı dosya düzeltilip yeniden seçilebilsin
  }

  async function kaydet() {
    const gonder = hazir().map(({ urun, miktar, en_az, hedef, birim, kutu_adedi }) => ({ urun_kod: urun.kod, miktar, en_az, hedef, birim, kutu_adedi }));
    try {
      const { mesaj } = await iste("/api/stok/toplu", "PUT", { satirlar: gonder });
      ac(false);
      await kaydedilince(mesaj);
    } catch (hata) {
      hataYaz(hata);
    }
  }

  bul("stok-dosyasi").addEventListener("change", (e) => dosyaSecildi(e.target));
  bul("yukleme-kaydet").addEventListener("click", kaydet);
  bul("yukleme-vazgec").addEventListener("click", () => ac(false));
  return { ac: () => ac(true) };
}
