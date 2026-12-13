// Gecikme riskinin gösterimi. Düzey renkle değil yazıyla belirtilir, nedenleri altında durur.
import { oge } from "./ortak.js";

const ADLAR = { düşük: "Düşük", orta: "Orta", yüksek: "Yüksek" };

const nedenler = (r) => [
  r.artiran.length ? `Artıran: ${r.artiran.join(", ")}` : "", r.azaltan.length ? `Azaltan: ${r.azaltan.join(", ")}` : "",
].filter(Boolean);

export function riskHucresi(risk) {
  if (!risk) return oge("td", {}, "–");
  if (!risk.duzey) return oge("td", { class: "metin" }, oge("small", {}, risk.mesaj));
  return oge("td", {}, risk.duzey === "yüksek" ? oge("strong", {}, ADLAR.yüksek) : ADLAR[risk.duzey],
    ...nedenler(risk).map((n) => oge("small", {}, n)));
}

export function riskCumlesi(risk) {
  if (!risk) return "";
  if (!risk.duzey) return `Gecikme riski: ${risk.mesaj}`;
  return [`Gecikme riski: ${risk.duzey}`, ...nedenler(risk)].map((c) => `${c}.`).join(" ");
}
