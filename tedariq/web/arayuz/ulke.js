// Teslim ülkesi: bir kez seçilir, sunucuda saklanır. Ekranlardaki bütün ülke alanları aynı değeri gösterir.
import { iste, oge } from "./ortak.js";

let sonKayit = Promise.resolve();
export const ulkeKaydedildi = () => sonKayit;

export async function ulkeSecimiKur(degisince) {
  const alanlar = [...document.querySelectorAll("[data-ulke]")];
  const { ulke, ulkeler } = await iste("/api/ayar");
  for (const alan of alanlar) {
    alan.replaceChildren(oge("option", { value: "" }, "Seçilmedi"), ...ulkeler.map((u) => oge("option", { value: u }, u)));
    alan.value = ulke || "";
    alan.addEventListener("change", () => {
      alanlar.forEach((a) => { a.value = alan.value; });
      sonKayit = iste("/api/ayar", "PUT", { ulke: alan.value || null });
      sonKayit.then(degisince, degisince);
    });
  }
}
