// Geçmiş kararlar: liste, durum süzgeci ve o günkü önerinin değiştirilemeyen ayrıntısı.
import { bul, iste, mesajGoster, oge, para, sayi, sayiHucresi, tabloyaYaz, tarih, urunAdi } from "./ortak.js";
import { riskHucresi } from "./risk.js";

const AYRINTI_BASLIKLARI = [["Tedarikçi"], ["Ortanca fiyat", "sayi"], ["Ortanca teslim", "sayi"], ["Zamanında teslim", "sayi"],
  ["Gecikme riski"], ["Puan", "sayi"], ["Son siparişleri (kayıt no)"]];

// Para birimi karar günündekidir; sonradan başka para biriminde dosya yüklenmiş olabilir.
function firmaSatiri(f, secilen, birim) {
  return oge("tr", { class: f.firma === secilen ? "secili" : "" },
    oge("td", { class: "metin" }, f.firma), sayiHucresi(para(f.fiyat, birim)), sayiHucresi(`${sayi(f.gun)} gün`),
    sayiHucresi(`%${sayi(f.oran * 100)}`, `${sayi(f.siparis_sayisi)} sipariş`), riskHucresi(f.risk),
    sayiHucresi(f.puan === undefined ? "–" : sayi(f.puan, 1)), oge("td", { class: "metin" }, f.son_siparisler.map((s) => s.kayit_no).join(", ")));
}

export function kararlarEkrani() {
  let kararlar = [];

  function ayrintiCiz(k) {
    const o = k.ayrinti, a = o.agirlik, tablo = oge("table");
    tabloyaYaz(tablo, AYRINTI_BASLIKLARI, [...o.firmalar, ...o.az_kayit].map((f) => firmaSatiri(f, k.secilen, o.para)));
    bul("karar-ayrinti-basligi").textContent = `${tarih(k.tarih)}: ${urunAdi(k.urun)}`;
    bul("karar-ayrinti-icerik").replaceChildren(
      oge("p", { class: "hesap" }, k.hesap),
      oge("p", {}, `Önerilen: ${k.onerilen || "yok"}. Karar: ${k.durum}${k.secilen ? ` (${k.secilen})` : ""}.${k.neden ? ` Neden: ${k.neden}` : ""}`),
      oge("p", {}, o.gerekce.join(" ")),
      oge("p", { class: "ikincil" }, `Ağırlıklar: fiyat ${sayi(a.fiyat)}, teslim süresi ${sayi(a.sure)}, zamanında teslim ${sayi(a.teslim)}. `
        + `Fiyatlar ${o.fiyat_birimi} başınadır. Bunlar karar günündeki bilgilerdir, değiştirilemez.`),
      oge("div", { class: "tablo-kabi", tabindex: 0, role: "region", "aria-label": "Karar günündeki karşılaştırma" }, tablo));
    bul("karar-ayrinti").hidden = false;
    bul("karar-ayrinti").scrollIntoView({ block: "start" });
    bul("karar-ayrinti-basligi").focus({ preventScroll: true });
  }

  const ac = (k) => iste(`/api/kararlar/${k.no}`).then(ayrintiCiz).catch((hata) => mesajGoster(bul("genel-hata"), hata.message));

  function ciz() {
    const durum = bul("karar-durumu").value;
    const gorunen = kararlar.filter((k) => !durum || k.durum === durum);
    const bos = kararlar.length ? "Bu durumda karar yok." : "Henüz karar vermediniz.";
    mesajGoster(bul("karar-bos"), gorunen.length ? "" : bos);
    bul("karar-kabi").hidden = !gorunen.length;
    tabloyaYaz(bul("karar-tablosu"), [["Tarih"], ["Ürün"], ["Önerilen"], ["Seçilen"], ["Durum"], ["Neden"]], gorunen.map((k) => oge("tr", {},
      oge("td", {}, tarih(k.tarih)),
      oge("td", { class: "metin" }, oge("button", { type: "button", class: "baglanti", onclick: () => ac(k) }, urunAdi(k.urun)), oge("small", {}, k.hesap)),
      oge("td", {}, k.onerilen || "–"), oge("td", {}, k.secilen || "–"), oge("td", {}, k.durum), oge("td", { class: "metin" }, k.neden || "–"))));
  }
  bul("karar-durumu").addEventListener("change", ciz);

  return {
    async yenile() {
      kararlar = await iste("/api/kararlar");
      bul("karar-ayrinti").hidden = true;
      ciz();
    },
  };
}
