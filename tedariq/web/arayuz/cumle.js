// Cümleyle talep kutusu. Yalnızca dil parçası (tedariq/dil) eklenince görünür. Bulunanlar forma yazılır,
// kullanıcı kontrol edip düzeltir; cümleden doğrudan öneri üretilmez.
import { bul, iste, oge, urunAdi } from "./ortak.js";

const MESAJ = {
  bulundu: "Doğru anladık mı? Aşağıdaki alanları kontrol edin.",
  emin_degil: "Hangisini kastettiniz?",
  bulunamadi: "Bu ürünü kayıtlarınızda bulamadık. Tahmin yürütmedik.",
};
const BILINEN_BIRIMLER = ["kutu", "tablet", "kapsül"];

export function cumleKutusu(urunler, formuDoldur) {
  const kutu = bul("cumle-sonucu");
  const katalogdan = (u) => (u && urunler.find((x) => x.kod === u.kod)) || null;

  function adayListesi(talep, adaylar) {
    const dugme = (yazi, urun) => oge("li", {}, oge("button", {
      type: "button", class: "baglanti", onclick: () => { formuDoldur(talep, urun); kutu.replaceChildren(); },
    }, yazi));
    return oge("ul", {}, ...adaylar.map((a) => dugme(urunAdi(a.urun), katalogdan(a.urun))), dugme("Hiçbiri", null));
  }

  function goster({ talep, eslesme }) {
    const { durum, adaylar } = eslesme;
    formuDoldur(talep, durum === "bulundu" ? katalogdan(eslesme.secilen) : null);
    const adaySor = durum === "emin_degil" && adaylar.length > 0;
    const uyarilar = [...talep.uyarilar];
    const bilinen = [...BILINEN_BIRIMLER, ...new Set(urunler.map((u) => u.birim))];
    if (talep.birim && !bilinen.includes(talep.birim)) uyarilar.push(`“${talep.birim}” birimini çeviremedik. Kaç kutu ya da kaç tablet gerekiyor?`);
    kutu.replaceChildren(
      oge("p", {}, durum === "emin_degil" && !adaySor ? "Ürünü belirleyemedik. Listeden seçin." : MESAJ[durum]),
      adaySor ? adayListesi(talep, adaylar) : "",
      uyarilar.length ? oge("ul", { class: "uyari" }, ...uyarilar.map((u) => oge("li", {}, u))) : "",
    );
  }

  bul("cumle-formu").hidden = false;
  bul("cumle-formu").addEventListener("submit", async (e) => {
    e.preventDefault();
    const metin = bul("cumle").value.trim();
    if (!metin) { bul("cumle").focus(); return; }
    try {
      goster(await iste("/api/yorumla", "POST", { metin }));
    } catch (hata) {
      kutu.replaceChildren(oge("p", { class: "hata" }, hata.message));
    }
  });
}
