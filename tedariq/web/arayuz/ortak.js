// Ekranların ortak yardımcıları: sunucuya istek, Türkçe sayı, güvenli öğe oluşturma, birim alanları.

export const bul = (id) => document.getElementById(id);

// Açık olan verinin para birimi ve sürümü; sayfa açılırken sunucudan gelir.
let simge = "$", surum = "";
export function veriyiTanit(yeniSimge, yeniSurum) { simge = yeniSimge; surum = yeniSurum; }
// Başka sekmede veri değiştiyse sunucu bu başlıktan anlar ve isteği reddeder.
const surumBasligi = () => (surum ? { "X-Veri-Surumu": surum } : {});

export async function dosyaGonder(adres, dosya, ad) {
  let cevap;
  try {
    cevap = await fetch(`${adres}?ad=${encodeURIComponent(ad)}`, { method: "POST", headers: surumBasligi(), body: dosya });
  } catch {
    throw new Error("Dosya okunamadı. Dosya Excel'de açıksa kapatın, baslat.bat penceresinin açık olduğunu kontrol edin.");
  }
  const veri = await cevap.json().catch(() => ({}));
  if (!cevap.ok) throw new Error(veri.mesaj || "Beklenmeyen bir hata oluştu.");
  return veri;
}

export async function iste(adres, yontem = "GET", govde) {
  let cevap;
  try {
    cevap = await fetch(adres, {
      method: yontem,
      headers: { ...surumBasligi(), ...(govde ? { "Content-Type": "application/json" } : {}) },
      body: govde ? JSON.stringify(govde) : undefined,
    });
  } catch {
    throw new Error("Sunucuya ulaşılamadı. baslat.bat penceresinin açık olduğunu kontrol edin.");
  }
  const veri = await cevap.json().catch(() => ({}));
  if (!cevap.ok) throw Object.assign(new Error(veri.mesaj || "Beklenmeyen bir hata oluştu."), { eksik: veri.eksik });
  return veri;
}

export const sayi = (x, basamak = 0) =>
  x.toLocaleString("tr-TR", { minimumFractionDigits: basamak, maximumFractionDigits: basamak });
// Çok küçük fiyat 0,00 görünmesin diye dört basamağa çıkar.
export const para = (x, birim = simge) => `${sayi(x, x < 0.1 ? 4 : 2)} ${birim}`;
export const tutar = (x) => `${sayi(x)} ${simge}`; // büyük toplamlar kuruşsuz yazılır
export const tarih = (iso) => iso.split("-").reverse().join(".");

// Yazılar metin olarak basılır; veriden ya da kullanıcıdan gelen yazı kod olarak çalışamaz.
export function oge(etiket, ozellik = {}, ...cocuklar) {
  const o = document.createElement(etiket);
  for (const [ad, deger] of Object.entries(ozellik)) {
    if (ad.startsWith("on")) o.addEventListener(ad.slice(2), deger);
    else if (deger !== null && deger !== false) o.setAttribute(ad, deger === true ? "" : deger);
  }
  o.append(...cocuklar.filter((c) => c !== null && c !== undefined));
  return o;
}

export function tabloyaYaz(tablo, basliklar, satirlar) {
  const baslik = oge("tr", {}, ...basliklar.map(([yazi, sinif]) => oge("th", { scope: "col", class: sinif || "" }, yazi)));
  tablo.replaceChildren(oge("thead", {}, baslik), oge("tbody", {}, ...satirlar));
}

// Tablo hücresi: sayılar sağa yaslanır, ek bilgi altında küçük yazılır.
export const sayiHucresi = (yazi, ek) => oge("td", { class: "sayi" }, yazi, ek ? oge("small", {}, ek) : null);

export function mesajGoster(kutu, yazi) {
  kutu.textContent = yazi || "";
  kutu.hidden = !yazi;
}

// "1.000" ve "1000" aynı sayıdır. Boşsa null döner; sayı değilse ya da ondalıklıysa hata verir.
export function tamSayi(metin, ad) {
  const t = metin.trim();
  if (!t) return null;
  if (!/^(\d+|\d{1,3}(\.\d{3})+)$/.test(t)) throw new Error(`${ad} eksi olmayan bir tam sayı olmalı. Örnek: 1.000`);
  return Number(t.replaceAll(".", ""));
}

export const urunAdi = (u) => [u.ad, u.doz.replace(" | ", " · "), u.kutu].filter(Boolean).join(", ");

// Ürüne göre birim listesini ve "Kutuda kaç ... var?" alanını ayarlar. onek: alan kimliklerinin başı.
export function birimAlanlariniKur(urun, onek = "") {
  const tekli = Boolean(urun) && urun.birim !== "kutu";
  const adetler = tekli ? urun.kutu_adetleri : [];
  bul(`${onek}birim`).replaceChildren(...["kutu", ...(tekli ? [urun.birim] : [])].map((b) => oge("option", { value: b }, b)));
  bul(`${onek}kutu-adedi-alani`).hidden = !tekli;
  bul(`${onek}kutu-adetleri`).replaceChildren(...adetler.map((a) => oge("option", { value: a })));
  if (tekli) bul(`${onek}kutu-adedi-etiketi`).textContent = `Kutuda kaç ${urun.birim} var?`;
  // Tek kutu boyu varsa tahmin değildir; birden fazlaysa kullanıcı seçer.
  bul(`${onek}kutu-adedi`).value = adetler.length === 1 ? adetler[0] : "";
}
