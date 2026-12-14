// Alım listesi: azalan ürünler için hazır öneriler. İlk açılan ekran.
import { kararAlani } from "./karar.js";
import { bul, iste, oge, para, sayi, tarih, urunAdi } from "./ortak.js";
import { ulkeVar } from "./ulke.js";

const SABIT_NOT = "Geçmiş sonuçlar geleceği garanti etmez."; // kartta değil, sayfanın altında bir kez yazar

const firmaEki = (karar) => (karar.secilen ? ` (${karar.secilen})` : "");

// Kutu en sık birimdir; yalnızca farklıysa yazılır.
const stokSatiri = ({ miktar, hedef, birim }) => `Stok ${sayi(miktar)} / hedef ${sayi(hedef)}${birim === "kutu" ? "" : ` ${birim}`}`;

const alinacak = ({ net, net_kutu, birim }) => `${net_kutu === null ? `${sayi(net)} ${birim}` : `${sayi(net_kutu)} kutu`} alınmalı`;

const bas = (yazi) => yazi[0].toLocaleUpperCase("tr-TR") + yazi.slice(1);

// Kartta kısa söylenen uyarılar; listede olmayanlar sunucudan geldiği gibi yazar.
const KISA_UYARI = {
  "Puanlar birbirine yakın. Kararınızı vermeden önce güncel fiyatları sorun.": "Fiyatlar yakın, güncel fiyat sorun.",
};

// Önerilen firmanın fiyatı, süresi ve riski. Risk hesaplanamadıysa nedeni altında yazar.
function firmaBilgisi(o) {
  const ilk = o.firmalar[0];
  const riskNotu = ilk.risk ? ilk.risk.mesaj : o.risk_notu;
  const birim = o.fiyat_birimi.endsWith("kutu") ? "kutu" : o.fiyat_birimi;
  return [
    oge("p", { class: "bilgiler" }, [`${para(ilk.fiyat, o.para)} / ${birim}`, `${sayi(ilk.gun)} gün`,
      `Risk: ${ilk.risk?.duzey ? bas(ilk.risk.duzey) : "–"}`].join(" · ")),
    riskNotu && !ilk.risk?.duzey ? oge("p", { class: "ikincil" }, riskNotu) : null,
  ];
}

// Ürüne özel uyarılar her zaman kartın üstünde durur, ayrıntının içine girmez.
function uyariListesi(o) {
  const uyarilar = [...(o.oneri ? o.firmalar[0].uyarilar : []), ...o.uyarilar].filter((u) => u !== SABIT_NOT);
  return oge("ul", { class: "uyari" }, ...uyarilar.map((u) => oge("li", {}, KISA_UYARI[u] ?? u)));
}

export function listeEkrani(talebeGit) {
  let sira = 0;

  function ayrinti(stok, o) {
    const ilk = o.oneri && o.firmalar[0];
    return oge("details", {}, oge("summary", {}, "Detay"),
      ilk ? oge("p", {}, `Zamanında teslim: ${sayi(ilk.zamaninda)} / ${sayi(ilk.siparis_sayisi)}`) : null,
      oge("p", {}, `${sayi(stok.hedef)} − ${sayi(stok.miktar)} = ${sayi(stok.hedef - stok.miktar)} ${stok.birim}`),
      oge("button", { type: "button", class: "baglanti", onclick: () => talebeGit(stok) }, "Karşılaştırmayı incele"));
  }

  // Kartın gövdesi: öneri varsa miktar dışındaki her şey.
  function govde(stok, o, istek) {
    if (!o) {
      return [oge("p", {}, "Hedef stok yazılmadığı için ne kadar alınacağını bilmiyoruz."),
        oge("button", { type: "button", class: "baglanti", onclick: () => talebeGit(stok) }, "Miktarı yaz ve karşılaştır")];
    }
    if (!o.alim_gerekli) return [oge("p", {}, o.mesaj)];
    const karar = oge("div");
    kararAlani(karar, istek, o, { onayYazisi: "Onayla", notYaz: false });
    return [
      oge("p", { class: "onerilen" }, o.oneri ? oge("strong", {}, o.oneri) : "Firma önermiyoruz."),
      ...(o.oneri ? firmaBilgisi(o) : []),
      uyariListesi(o), karar, ayrinti(stok, o),
    ];
  }

  function kalem({ stok, oneri, istek, son_karar }) {
    const eskiKarar = son_karar && oge("p", { class: "uyari-yazi" },
      `${tarih(son_karar.tarih)} tarihli kararınız: ${son_karar.durum}${firmaEki(son_karar)}. Stok o günden sonra değişti.`);
    return oge("article", { class: "kalem" },
      oge("div", { class: "kalem-basi" }, oge("h2", {}, urunAdi(stok.urun)),
        oneri?.alim_gerekli ? oge("p", { class: "miktar" }, alinacak(oneri.hesap)) : null),
      oge("p", { class: "ikincil stok-satiri" }, stok.hedef ? stokSatiri(stok)
        : `Stok ${sayi(stok.miktar)} ${stok.birim}, en az miktar ${sayi(stok.en_az)} ${stok.birim}`),
      eskiKarar, ...govde(stok, oneri, istek));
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
    bul("liste-ulke").hidden = !ulkeVar() || !bekleyen.some((s) => s.oneri?.alim_gerekli);
    bul("liste-satirlari").replaceChildren(...bekleyen.map(kalem));
    const kutu = bul("liste-kararli");
    kutu.hidden = !kararli.length;
    kutu.querySelector("summary").textContent = `Karar verdiğiniz ${sayi(kararli.length)} ürün`;
    kutu.querySelector("ul").replaceChildren(...kararli.map(({ stok, son_karar: k }) => oge("li", {},
      `${urunAdi(stok.urun)}: ${k.durum}${firmaEki(k)}, ${tarih(k.tarih)}. Stok değişirse yeniden sorulur.`)));
  }

  return {
    async yenile() {
      sira += 1;
      const benim = sira;
      bul("liste-ozeti").textContent = "Liste hazırlanıyor…";
      const liste = await iste("/api/alim-listesi");
      if (benim !== sira) return; // ülke art arda değişirse geç gelen cevap yenisini ezmesin
      listeyiCiz(liste);
    },
  };
}
