// Üç ağırlık kaydırıcısı. Toplam her zaman %100 kalır.
import { bul, oge } from "./ortak.js";

const VARSAYILAN = { fiyat: 40, sure: 30, teslim: 30 }; // GEÇİCİ KARAR; karar/karsilastir.py ile aynı olmalı
const OLCUTLER = { fiyat: "Fiyat", sure: "Teslim süresi", teslim: "Zamanında teslim" };
const ADIM = 5;
const BEKLEME_MS = 150; // kaydırırken her adımda istek gitmesin

// Bir ağırlık değişince kalan yüzde diğer ikisine eski oranlarıyla dağıtılır.
function dagit(agirlik, degisen, yeni) {
  const [a, b] = Object.keys(agirlik).filter((k) => k !== degisen);
  const kalan = 100 - yeni, eski = agirlik[a] + agirlik[b];
  const pay = eski ? (kalan * agirlik[a]) / eski : kalan / 2;
  const ilk = Math.round(pay / ADIM) * ADIM; // kaydırıcı yalnızca beşer beşer durabilir
  return { ...agirlik, [degisen]: yeni, [a]: ilk, [b]: kalan - ilk };
}

export function agirlikAyari(degisince) {
  let agirlik = { ...VARSAYILAN }, bekleyen;
  const satirlar = Object.entries(OLCUTLER).map(([olcut, yazi]) => {
    const girdi = oge("input", { id: `a-${olcut}`, type: "range", min: 0, max: 100, step: ADIM });
    const deger = oge("output", { for: `a-${olcut}` });
    girdi.addEventListener("input", () => degistir(dagit(agirlik, olcut, Number(girdi.value))));
    bul("kaydiricilar").append(oge("div", { class: "kaydirici" }, oge("label", { for: `a-${olcut}` }, yazi), girdi, deger));
    return { olcut, girdi, deger };
  });

  function ciz() {
    for (const { olcut, girdi, deger } of satirlar) {
      girdi.value = agirlik[olcut];
      deger.textContent = `%${agirlik[olcut]}`;
    }
  }
  function degistir(yeni) {
    agirlik = yeni;
    ciz();
    clearTimeout(bekleyen);
    bekleyen = setTimeout(() => degisince(agirlik), BEKLEME_MS);
  }
  bul("varsayilan").addEventListener("click", () => degistir({ ...VARSAYILAN }));
  ciz();
  return { deger: () => agirlik, durdur: () => clearTimeout(bekleyen) };
}
