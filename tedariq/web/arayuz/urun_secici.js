// Yazdıkça süzülen ürün listesi. Klavyeyle kullanılır: yukarı, aşağı, Enter, Esc.
import { oge, urunAdi } from "./ortak.js";

const EN_COK_SONUC = 50; // daha uzun liste okunmaz, kullanıcı yazarak daraltır
const sade = (s) => s.toLocaleLowerCase("tr").normalize("NFD").replace(/[̀-ͯ]/g, "").replaceAll("ı", "i");

export function urunSecici(kap, kimlik, urunler, secilince) {
  let secilen = null, sonuclar = [], isaretli = -1;
  const liste = oge("ul", { id: `${kimlik}-liste`, class: "liste", role: "listbox", "aria-label": "Ürünler", hidden: true });
  const girdi = oge("input", {
    id: kimlik, role: "combobox", autocomplete: "off", "aria-expanded": "false", "aria-autocomplete": "list",
    "aria-controls": liste.id, "aria-describedby": `${kimlik}-not`,
  });
  const not = oge("small", { id: `${kimlik}-not`, class: "ikincil" }, 
    // Yüklenen dosyadaki ürünlerin grubu yoktur; ilaç örneği onlara uymaz.
    urunler.some((u) => u.grup) ? "Ürün adları kayıtlardaki gibi İngilizcedir. Örnek: isoniazid 300" : "Dosyanızdaki ürün adını ya da kodunu yazın.");
  kap.replaceChildren(oge("label", { for: kimlik }, "Ürün"), girdi, liste, not);

  function kapat() {
    liste.hidden = true;
    isaretli = -1;
    girdi.setAttribute("aria-expanded", "false");
    girdi.removeAttribute("aria-activedescendant");
  }

  function sec(urun) {
    secilen = urun;
    girdi.value = urun ? urunAdi(urun) : "";
    kapat();
    secilince(urun);
  }

  function isaretle(yeni) {
    isaretli = (yeni + sonuclar.length) % sonuclar.length;
    liste.querySelectorAll("[role=option]").forEach((li, i) => {
      li.setAttribute("aria-selected", String(i === isaretli));
      if (i !== isaretli) return;
      girdi.setAttribute("aria-activedescendant", li.id);
      li.scrollIntoView({ block: "nearest" });
    });
  }

  function secenek(urun, i) {
    // mousedown: girdi odağı kaybedip listeyi kapatmadan önce seçim yapılsın.
    const tikla = (e) => { e.preventDefault(); sec(urun); };
    return oge("li", { id: `${kimlik}-${i}`, role: "option", "aria-selected": "false", onmousedown: tikla }, urunAdi(urun));
  }

  function ac() {
    const kelimeler = secilen ? [] : sade(girdi.value).split(/\s+/).filter(Boolean);
    const uyan = urunler.filter((u) => {
      const metin = sade(`${urunAdi(u)} ${u.grup || u.kod}`); // yüklenen veride kodla da aranır
      return kelimeler.every((k) => metin.includes(k));
    });
    sonuclar = uyan.slice(0, EN_COK_SONUC);
    isaretli = -1;
    liste.replaceChildren(...sonuclar.map(secenek));
    if (!uyan.length) liste.append(oge("li", {}, "Bu ürünü kayıtlarınızda bulamadık. Tahmin yürütmedik."));
    if (uyan.length > EN_COK_SONUC) liste.append(oge("li", {}, `${uyan.length} ürün var. Daraltmak için yazın.`));
    liste.hidden = false;
    girdi.setAttribute("aria-expanded", "true");
  }

  function tus(e) {
    if (e.key === "Escape") kapat();
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      if (liste.hidden) ac();
      if (sonuclar.length) isaretle(e.key === "ArrowDown" ? isaretli + 1 : Math.max(isaretli, 0) - 1);
    }
    if (e.key === "Enter" && !liste.hidden) {
      e.preventDefault(); // liste açıkken Enter formu göndermesin
      if (isaretli >= 0) sec(sonuclar[isaretli]);
      else if (sonuclar.length === 1) sec(sonuclar[0]);
    }
  }

  girdi.addEventListener("input", () => {
    if (secilen) { secilen = null; secilince(null); } // yazı değişti, eski seçim artık geçerli değil
    ac();
  });
  girdi.addEventListener("click", ac);
  girdi.addEventListener("blur", kapat);
  girdi.addEventListener("keydown", tus);
  return { sec, secilen: () => secilen, odaklan: () => girdi.focus() };
}
