// Başlangıç: ürünleri alır, ekranları kurar, adresteki bölüme (#stok gibi) göre birini gösterir.
import { analizEkrani } from "./analiz.js";
import { kararlarEkrani } from "./kararlar.js";
import { listeEkrani } from "./liste.js";
import { bul, iste, mesajGoster, sayi, veriyiTanit } from "./ortak.js";
import { stokEkrani } from "./stok.js";
import { talepEkrani } from "./talep.js";
import { ulkeSecimiKur } from "./ulke.js";
import { verilerEkrani } from "./veriler.js";

const hataYaz = (hata) => mesajGoster(bul("genel-hata"), hata.message);

function kur({ urunler, siparis_sayisi, dil_hazir, para, veri }) {
  veriyiTanit(para, veri.surum);
  bul("veri-bilgisi").textContent = `${veri.yazi} · ${sayi(siparis_sayisi)} sipariş`;
  // Kutudaki örnek, açık olan verideki bir ürünle yazılır; listede olmayan ilacı önermesin.
  if (veri.ad !== "ornek" && urunler.length) bul("cumle").placeholder = `100 ${urunler[0].birim} ${urunler[0].ad} lazım.`;
  const talep = talepEkrani(urunler, dil_hazir);
  let acilacak = null; // başka ekranda "İncele" ya da "Talep oluştur" denen stok kaydı
  const talebeGit = (kayit) => { acilacak = kayit; location.hash = "talep"; };
  const stok = stokEkrani(urunler, talebeGit);
  const liste = listeEkrani(talebeGit);
  const yenileyen = { stok, liste, analiz: analizEkrani(), kararlar: kararlarEkrani(), veriler: verilerEkrani() };
  ulkeSecimiKur(() => { if (!bul("ekran-liste").hidden) liste.yenile().catch(hataYaz); }).catch(hataYaz);

  function ekraniGoster() {
    const adlar = [...Object.keys(yenileyen), "talep"];
    const ekran = adlar.find((ad) => location.hash === `#${ad}`) || "liste";
    for (const ad of adlar) bul(`ekran-${ad}`).hidden = ad !== ekran;
    document.querySelectorAll(".ust nav a").forEach((a) => {
      if (a.hash === `#${ekran}`) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    });
    mesajGoster(bul("genel-hata"), "");
    if (yenileyen[ekran]) yenileyen[ekran].yenile().catch(hataYaz);
    else if (acilacak) { talep.urunleAc(acilacak); acilacak = null; }
    else talep.stokuYenile();
  }
  addEventListener("hashchange", ekraniGoster);
  ekraniGoster();
}

iste("/api/urunler").then(kur).catch((hata) => {
  // Örnek veri hazır olmasa da kullanıcı kendi dosyasını yükleyebilsin.
  hataYaz(hata);
  bul("ekran-veriler").hidden = false;
  verilerEkrani().yenile().catch(hataYaz);
});
