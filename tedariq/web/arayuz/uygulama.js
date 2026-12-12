// Başlangıç: ürünleri alır, iki ekranı kurar, adresteki #stok ya da #talep bölümüne göre birini gösterir.
import { bul, iste, mesajGoster, sayi } from "./ortak.js";
import { stokEkrani } from "./stok.js";
import { talepEkrani } from "./talep.js";

const hataYaz = (hata) => mesajGoster(bul("genel-hata"), hata.message);

function kur({ urunler, siparis_sayisi, dil_hazir }) {
  bul("veri-bilgisi").textContent = `Global Fund verisi · ${sayi(siparis_sayisi)} sipariş`;
  const talep = talepEkrani(urunler, dil_hazir);
  let acilacak = null; // stok ekranında "Talep oluştur" denen kayıt
  const stok = stokEkrani(urunler, (kayit) => { acilacak = kayit; location.hash = "talep"; });

  function ekraniGoster() {
    const ekran = location.hash === "#stok" ? "stok" : "talep";
    for (const ad of ["talep", "stok"]) bul(`ekran-${ad}`).hidden = ad !== ekran;
    document.querySelectorAll(".ust a").forEach((a) => {
      if (a.hash === `#${ekran}`) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    });
    mesajGoster(bul("genel-hata"), "");
    if (ekran === "stok") stok.yenile().catch(hataYaz);
    else if (acilacak) { talep.urunleAc(acilacak); acilacak = null; }
    else talep.stokuYenile();
  }
  addEventListener("hashchange", ekraniGoster);
  ekraniGoster();
}

iste("/api/urunler").then(kur).catch(hataYaz);
