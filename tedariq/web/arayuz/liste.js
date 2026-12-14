// Alım listesi: azalan ürünler için hazır öneriler ve geçmiş alımlardan dikkat çekenler. İlk açılan ekran.
import { kararAlani } from "./karar.js";
import { bul, iste, oge, sayi, sayiHucresi, tabloyaYaz, tarih, tutar, urunAdi } from "./ortak.js";
import { riskCumlesi } from "./risk.js";
import { ulkeVar } from "./ulke.js";

const ILK_URUN = 3; // tamamı Geçmiş alımlar ekranındadır

const firmaEki = (karar) => (karar.secilen ? ` (${karar.secilen})` : "");

function stokYazisi(stok) {
  const hedef = stok.hedef ? ` Hedef stok ${sayi(stok.hedef)} ${stok.birim}.` : "";
  return `Stok ${sayi(stok.miktar)} ${stok.birim}, en az miktar ${sayi(stok.en_az)} ${stok.birim}.${hedef}`;
}

function oneriYazilari(o) {
  const ilk = o.firmalar[0];
  const uyarilar = [...(o.oneri ? ilk.uyarilar : []), ...o.uyarilar];
  return [
    oge("p", { class: "hesap" }, o.hesap.metin),
    oge("p", { class: "oneri-yazisi" }, oge("strong", {}, o.oneri ? `${o.oneri} firmasını öneriyoruz.` : "Firma önermiyoruz."), ` ${o.gerekce.join(" ")}`),
    o.oneri && ilk.risk ? oge("p", {}, riskCumlesi(ilk.risk)) : null,
    oge("ul", { class: "uyari" }, ...uyarilar.map((u) => oge("li", {}, u))),
  ];
}

export function listeEkrani(talebeGit) {
  let sira = 0;

  function kalem({ stok, oneri, istek, son_karar }) {
    const karar = oge("div");
    if (oneri) kararAlani(karar, istek, oneri, "ikinci");
    const incele = oge("button", { type: "button", class: "baglanti", onclick: () => talebeGit(stok) },
      oneri ? "Karşılaştırmayı ve dayandığı siparişleri incele" : "Miktarı yaz ve karşılaştır");
    const eskiKarar = son_karar && oge("p", { class: "uyari-yazi" },
      `${tarih(son_karar.tarih)} tarihli kararınız: ${son_karar.durum}${firmaEki(son_karar)}. Stok o günden sonra değişti.`);
    return oge("article", { class: "kalem" }, oge("h2", {}, urunAdi(stok.urun)), oge("p", { class: "ikincil" }, stokYazisi(stok)), eskiKarar,
      ...(oneri ? oneriYazilari(oneri) : [oge("p", {}, "Hedef stok yazılmadığı için ne kadar alınacağını bilmiyoruz.")]), incele, karar);
  }

  function ozetiYaz(stokSayisi, bekleyen) {
    const ozet = bul("liste-ozeti");
    if (!stokSayisi) ozet.replaceChildren("Stok listeniz boş. ", oge("a", { href: "#stok" }, "Excel'den yükleyin"), ", azalan ürünler burada önerisiyle çıksın.");
    else if (bekleyen) ozet.textContent = `${sayi(bekleyen)} ürün için kararınız bekleniyor.`;
    else ozet.textContent = `Bekleyen alım yok. ${sayi(stokSayisi)} ürün izleniyor.`;
  }

  function listeyiCiz({ stok_sayisi, satirlar }) {
    const bekleyen = satirlar.filter((s) => s.bekliyor), kararli = satirlar.filter((s) => !s.bekliyor);
    ozetiYaz(stok_sayisi, bekleyen.length);
    bul("liste-ulke").hidden = !ulkeVar() || !bekleyen.some((s) => s.oneri);
    bul("liste-satirlari").replaceChildren(...bekleyen.map(kalem));
    const kutu = bul("liste-kararli");
    kutu.hidden = !kararli.length;
    kutu.querySelector("summary").textContent = `Karar verdiğiniz ${sayi(kararli.length)} ürün`;
    kutu.querySelector("ul").replaceChildren(...kararli.map(({ stok, son_karar: k }) => oge("li", {},
      `${urunAdi(stok.urun)}: ${k.durum}${firmaEki(k)}, ${tarih(k.tarih)}. Stok değişirse yeniden sorulur.`)));
  }

  function analiziCiz({ urunler }) {
    bul("liste-analiz").hidden = !urunler.length;
    tabloyaYaz(bul("liste-analiz-tablosu"), [["Ürün"], ["Sipariş", "sayi"], ["Fiyat farkı", "sayi"]],
      urunler.slice(0, ILK_URUN).map((u) => oge("tr", {}, oge("td", { class: "metin" }, urunAdi(u.urun)),
        sayiHucresi(sayi(u.siparis_sayisi)), sayiHucresi(tutar(u.fark)))));
  }

  return {
    async yenile() {
      sira += 1;
      const benim = sira;
      bul("liste-ozeti").textContent = "Liste hazırlanıyor…";
      const [liste, analiz] = await Promise.all([iste("/api/alim-listesi"), iste("/api/gecmis-analizi")]);
      if (benim !== sira) return; // ülke art arda değişirse geç gelen cevap yenisini ezmesin
      listeyiCiz(liste);
      analiziCiz(analiz);
    },
  };
}
