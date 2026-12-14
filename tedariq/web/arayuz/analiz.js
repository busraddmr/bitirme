// Geçmiş alımlar: daha ucuz seçenek varken verilen siparişler, ürün ürün. Her sayı sipariş kaydına iner.
import { bul, iste, mesajGoster, oge, para, sayi, sayiHucresi, tabloyaYaz, tarih, tutar, urunAdi } from "./ortak.js";

const ILK_URUN = 15, ILK_SIPARIS = 5;
const TABLET = 1000; // tek tabletin fiyatı okunmayacak kadar küçüktür

const teslimYazisi = (ad, t) => oge("p", { class: "ikincil" },
  `${ad}: ortanca teslim ${sayi(t.gun)} gün, zamanında %${sayi(t.oran * 100)} (${sayi(t.siparis_sayisi)} sipariş)`);

function bulguCiz(b, urun) {
  const tekil = urun.birim === "kutu" || urun.birim === "adet";
  const carpan = tekil ? 1 : TABLET;
  const birim = tekil ? urun.birim : `${sayi(TABLET)} ${urun.birim}`;
  const basliklar = [["Kayıt no"], ["Sipariş"], ["Ülke"], [`Miktar (${urun.birim})`, "sayi"], [`Ödenen (${birim})`, "sayi"],
    [`Diğer firma (${birim})`, "sayi"], ["Fark", "sayi"], ["Diğer firmanın kayıtları"]];
  const tablo = oge("table");
  const ciz = (adet) => tabloyaYaz(tablo, basliklar, b.siparisler.slice(0, adet).map((s) => oge("tr", {},
    oge("td", {}, String(s.kayit_no)), oge("td", {}, tarih(s.siparis)), oge("td", {}, s.ulke), sayiHucresi(sayi(s.miktar)),
    sayiHucresi(para(s.fiyat * carpan)), sayiHucresi(para(s.ucuz_fiyat * carpan)), sayiHucresi(tutar(s.fark)),
    oge("td", { class: "metin" }, s.dayanak.join(", ")))));
  ciz(ILK_SIPARIS);
  const tumu = b.siparisler.length > ILK_SIPARIS && oge("button",
    { type: "button", class: "baglanti", onclick: (e) => { ciz(b.siparisler.length); e.target.remove(); } }, `${sayi(b.siparisler.length)} siparişin tümünü göster`);
  return oge("div", { class: "bulgu" },
    oge("h3", {}, `Alınan: ${b.firma}. Daha ucuz olan: ${b.ucuz_firma}`),
    oge("p", {}, `${sayi(b.siparis_sayisi)} siparişte toplam ${tutar(b.fark)} fiyat farkı.`),
    b.teslim && teslimYazisi(b.firma, b.teslim), b.ucuz_teslim && teslimYazisi(b.ucuz_firma, b.ucuz_teslim),
    oge("div", { class: "tablo-kabi", tabindex: 0, role: "region", "aria-label": `${b.firma} ve ${b.ucuz_firma} siparişleri` }, tablo),
    tumu || null);
}

export function analizEkrani() {
  let veri = null, hepsi = false, secili = null;

  function ayrintiAc(u) {
    secili = u.urun_kod;
    tabloyuCiz();
    bul("analiz-ayrinti").hidden = false;
    bul("analiz-ayrinti-basligi").textContent = urunAdi(u.urun);
    bul("analiz-bulgular").replaceChildren(...u.bulgular.map((b) => bulguCiz(b, u.urun)));
    bul("analiz-ayrinti").scrollIntoView({ block: "start" });
    bul("analiz-ayrinti-basligi").focus({ preventScroll: true });
  }

  function tabloyuCiz() {
    const gorunen = hepsi ? veri.urunler : veri.urunler.slice(0, ILK_URUN);
    tabloyaYaz(bul("analiz-tablosu"), [["Ürün"], ["Sipariş", "sayi"], ["Bu siparişlerin tutarı", "sayi"], ["Fiyat farkı", "sayi"]],
      gorunen.map((u) => oge("tr", { class: u.urun_kod === secili ? "secili" : "" },
        oge("td", { class: "metin" }, oge("button", { type: "button", class: "baglanti", onclick: () => ayrintiAc(u) }, urunAdi(u.urun))),
        sayiHucresi(sayi(u.siparis_sayisi)), sayiHucresi(tutar(u.tutar)),
        sayiHucresi(tutar(u.fark), `tutarın %${sayi((u.fark / u.tutar) * 100)} kadarı`))));
    mesajGoster(bul("analiz-tumu"), gorunen.length < veri.urunler.length ? `${sayi(veri.urunler.length)} ürünün tümünü göster` : "");
  }

  function ozetiYaz() {
    bul("analiz-ozeti").textContent = veri.pahali
      ? `Karşılaştırılabilen ${sayi(veri.kiyaslanan)} siparişin ${sayi(veri.pahali)} tanesinde daha ucuz bir firma kayıtlıydı. Toplam fiyat farkı ${tutar(veri.fark)}.`
      : "Daha ucuz seçenek varken verilmiş sipariş bulamadık.";
    const supheli = veri.supheli ? ` Fiyatı 3 kattan fazla olan ${sayi(veri.supheli)} sipariş, yazım hatası olabileceği için toplama katılmadı.` : "";
    bul("analiz-yontemi").textContent = `${tarih(veri.baslangic)} ve sonrasındaki ${sayi(veri.incelenen)} sipariş incelendi. `
      + "Her sipariş, aynı ürünün önceki 180 gün içinde başka firmalardan alındığı fiyatla kıyaslandı. "
      + `Başka firmanın en az 2 siparişi ve %10'dan büyük fark arandı.${supheli}`;
    bul("analiz-notlari").hidden = !veri.pahali;
  }

  bul("analiz-tumu").addEventListener("click", () => { hepsi = true; tabloyuCiz(); });

  return {
    async yenile() {
      veri = await iste("/api/gecmis-analizi");
      ozetiYaz();
      tabloyuCiz();
    },
  };
}
