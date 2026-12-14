// Karar düğmeleri: onayla, başka firma seç, reddet. Yalnızca kararı kaydeder, sipariş göndermez.
import { iste, mesajGoster, oge } from "./ortak.js";

let sayac = 0;

// onayYazisi ve notYaz: alım listesi kartında firma adı ile not zaten sayfada yazar, düğme satırı kısa kalır.
export function kararAlani(kap, istek, oneri, { onayYazisi = `${oneri.oneri} firmasını onayla`, notYaz = true } = {}) {
  sayac += 1;
  const onek = `karar-${sayac}`;
  const firmalar = [...oneri.firmalar, ...oneri.az_kayit].map((f) => f.firma).filter((f) => f !== oneri.oneri);
  const hata = oge("p", { class: "hata", role: "alert", hidden: true });
  const formYeri = oge("div");

  function dugmeleriKapat(kapali) {
    kap.querySelectorAll("button").forEach((b) => { b.disabled = kapali; });
  }

  async function kaydet(secilen, neden = "") {
    dugmeleriKapat(true); // çift tıklama iki karar yazmasın
    try {
      const cevap = await iste("/api/karar", "POST", { ...istek, secilen, neden });
      kap.replaceChildren(oge("p", { class: "buyuk", role: "status" }, `${cevap.durum}. ${cevap.mesaj}`),
        oge("a", { href: "#kararlar" }, "Geçmiş kararları aç"));
    } catch (h) {
      mesajGoster(hata, h.message);
      dugmeleriKapat(false);
    }
  }

  function formAc(firmaSorulsun) {
    const secim = firmaSorulsun ? oge("select", { id: `${onek}-firma` }, ...firmalar.map((f) => oge("option", { value: f }, f))) : null;
    const neden = oge("input", { id: `${onek}-neden`, maxlength: 300, autocomplete: "off" });
    const gonder = (e) => { e.preventDefault(); kaydet(secim ? secim.value : null, neden.value); };
    mesajGoster(hata, "");
    formYeri.replaceChildren(oge("form", { class: "karar-formu", onsubmit: gonder },
      secim ? oge("label", { for: secim.id }, "Firma") : null, secim,
      oge("label", { for: neden.id }, firmaSorulsun ? "Neden bu firma?" : "Neden reddediyorsunuz?"), neden,
      oge("div", { class: "dugmeler" }, oge("button", { class: "ikinci" }, firmaSorulsun ? "Seçimi kaydet" : "Reddi kaydet"))));
    (secim || neden).focus();
  }

  const dugme = (yazi, sinif, tikla) => oge("button", { type: "button", class: sinif, onclick: tikla }, yazi);
  kap.replaceChildren(
    oge("div", { class: "dugmeler" },
      oneri.oneri ? dugme(onayYazisi, "ana", () => kaydet(oneri.oneri)) : null,
      firmalar.length ? dugme(oneri.oneri ? "Başka firma seç" : "Firma seç", "ikinci", () => formAc(true)) : null,
      dugme("Reddet", "ikinci", () => formAc(false))),
    formYeri, hata, ...(notYaz ? [oge("p", { class: "ikincil" }, "Onay yalnızca kararınızı kaydeder, sipariş göndermez.")] : []));
}
