// Öneri sonucunu çizer: hesap, öneri, karşılaştırma tabloları, dayanak siparişler. Hesap sunucudadır.
import { agirlikAyari } from "./agirlik.js";
import { kararAlani } from "./karar.js";
import { riskHucresi } from "./risk.js";
import { bul, iste, mesajGoster, oge, para, sayi, tabloyaYaz, tarih } from "./ortak.js";

const GUN_MS = 86400000;
const FIRMA_BASLIKLARI = [["Tedarikçi"], ["Ortanca fiyat", "sayi"], ["Son fiyat", "sayi"], ["Ortanca teslim", "sayi"], ["Zamanında teslim", "sayi"]];

function teslimSonucu(s) {
  const fark = Math.round((Date.parse(s.gerceklesen) - Date.parse(s.planlanan)) / GUN_MS);
  if (fark > 0) return `${sayi(fark)} gün geç`;
  return fark < 0 ? `${sayi(-fark)} gün erken` : "Zamanında";
}

export function oneriEkrani(agirlikDegisti) {
  let cevap = null, secili = null, istek = null;
  const agirlik = agirlikAyari(agirlikDegisti);
  const tumFirmalar = () => [...cevap.firmalar, ...cevap.az_kayit];

  const riskVar = () => tumFirmalar().some((f) => f.risk);
  const basliklar = () => [...FIRMA_BASLIKLARI, ...(riskVar() ? [["Gecikme riski"]] : [])];

  function firmaHucresi(f) {
    const tikla = () => { firmaSec(f.firma); bul("dayanak").scrollIntoView({ block: "nearest" }); };
    // Ürün zaten tek bir kutuysa kutu boyu bilgisi bir şey anlatmaz.
    const kutular = cevap.urun.birim === "kutu" || !f.kutu_boylari.length ? null : oge("small", {}, `Sattığı kutular: ${f.kutu_boylari.map((k) => sayi(k)).join(", ")}`);
    return oge("td", { class: "metin" },
      oge("button", { type: "button", class: "baglanti", "aria-pressed": String(f.firma === secili), onclick: tikla }, f.firma),
      kutular, ...f.uyarilar.map((u) => oge("span", { class: "uyari-yazi" }, u)));
  }

  // enIyi boşsa firma sıralamaya girmemiştir: sıra ve puan yazılmaz.
  function firmaSatiri(f, i, enIyi) {
    const hucre = (yazi, kalin, ek) => oge("td", { class: "sayi" }, kalin ? oge("strong", {}, yazi) : yazi, ek ? oge("small", {}, ek) : null);
    const iyi = (alan) => Boolean(enIyi) && f[alan] === enIyi[alan];
    return oge("tr", { class: f.firma === secili ? "secili" : "" },
      enIyi ? hucre(String(i + 1)) : null, firmaHucresi(f),
      hucre(para(f.fiyat), iyi("fiyat")), hucre(para(f.son_fiyat), iyi("son_fiyat"), tarih(f.son_tarih)),
      hucre(`${sayi(f.gun)} gün`, iyi("gun")),
      hucre(`%${sayi(f.oran * 100)}`, iyi("oran"), `${sayi(f.siparis_sayisi)} siparişten ${sayi(f.zamaninda)}`),
      riskVar() ? riskHucresi(f.risk) : null,
      enIyi ? hucre(sayi(f.puan, 1), i === 0) : null);
  }

  function firmalariCiz() {
    const { firmalar, az_kayit } = cevap;
    const en = (alan, sec) => sec(...firmalar.map((f) => f[alan]));
    const enIyi = { fiyat: en("fiyat", Math.min), son_fiyat: en("son_fiyat", Math.min), gun: en("gun", Math.min), oran: en("oran", Math.max) };
    bul("karsilastirma").hidden = !firmalar.length;
    bul("agirliklar").hidden = firmalar.length < 2;
    bul("az-kayit").hidden = !az_kayit.length;
    tabloyaYaz(bul("firma-tablosu"), [["Sıra", "sayi"], ...basliklar(), ["Puan", "sayi"]], firmalar.map((f, i) => firmaSatiri(f, i, enIyi)));
    tabloyaYaz(bul("az-tablosu"), basliklar(), az_kayit.map((f, i) => firmaSatiri(f, i, null)));
  }

  function dayanakCiz(baslik, siparisler) {
    // Birim fiyat zaten kutu fiyatıysa ya da dosyada kutu yazmıyorsa fiyat iki kez yazılmaz.
    const kutuUrun = cevap.urun.birim === "kutu", kutuVar = !kutuUrun && siparisler.some((s) => s.kutu);
    const tekFiyat = !kutuUrun && !kutuVar;
    const sutunlar = [["Kayıt no"], ["Sipariş"], ["Miktar", "sayi"], ...(tekFiyat ? [] : [["Kutu"], ["Kutu fiyatı", "sayi"]]),
      ...(kutuUrun ? [] : [[cevap.urun.birim === "adet" ? "Birim fiyat" : `${cevap.fiyat_birimi} fiyatı`, "sayi"]]), ["Planlanan teslim"], ["Gerçekleşen teslim"], ["Sonuç"]];
    const kutulu = (s) => kutuUrun || Boolean(s.kutu);
    bul("dayanak-basligi").textContent = baslik;
    tabloyaYaz(bul("dayanak-tablosu"), sutunlar, siparisler.map((s) => oge("tr", {},
      oge("td", {}, String(s.kayit_no)), oge("td", {}, tarih(s.siparis)),
      oge("td", { class: "sayi" }, `${sayi(s.kutu_miktari)} ${kutulu(s) ? "kutu" : cevap.urun.birim}`),
      ...(tekFiyat ? [] : [oge("td", {}, s.kutu || "–"), oge("td", { class: "sayi" }, kutulu(s) ? para(s.kutu_fiyati) : "–")]),
      kutuUrun ? null : oge("td", { class: "sayi" }, para(s.fiyat)),
      oge("td", {}, tarih(s.planlanan)), oge("td", {}, tarih(s.gerceklesen)), oge("td", {}, teslimSonucu(s)))));
  }

  function firmaSec(ad) {
    secili = ad;
    const f = tumFirmalar().find((x) => x.firma === ad);
    firmalariCiz();
    bul("dayanak").hidden = !f;
    if (!f) return;
    const n = f.son_siparisler.length;
    dayanakCiz(`${f.firma}: son ${n} sipariş`, f.son_siparisler);
    mesajGoster(bul("tumunu-goster"), f.siparis_sayisi > n ? `${sayi(f.siparis_sayisi)} siparişin tümünü göster` : "");
  }

  async function tumunuGoster() {
    const firma = secili, kaynak = cevap;
    const sorgu = new URLSearchParams({ urun_kod: kaynak.urun.kod, firma, carpan: kaynak.fiyat_carpani, baslangic: kaynak.donem_baslangici ?? "" });
    try {
      const hepsi = await iste(`/api/siparisler?${sorgu}`);
      if (firma !== secili || kaynak !== cevap) return; // bu arada başka firmaya geçilmiş
      dayanakCiz(`${firma}: ${sayi(hepsi.length)} siparişin tümü`, hepsi);
      mesajGoster(bul("tumunu-goster"), "");
    } catch (hata) {
      bul("tumunu-goster").textContent = `${hata.message} Yeniden deneyin.`;
    }
  }
  bul("tumunu-goster").addEventListener("click", tumunuGoster);

  function oneriyiYaz() {
    bul("oneri-basligi").textContent = cevap.oneri ? `${cevap.oneri} firmasını öneriyoruz` : "Firma önermiyoruz";
    bul("oneri-gerekcesi").textContent = cevap.gerekce.join(" ");
    // Önerilen firmanın kendi uyarıları tabloda gözden kaçmasın diye önerinin yanında da yazılır.
    const onerilen = cevap.oneri ? cevap.firmalar[0].uyarilar : [];
    bul("oneri-uyarilari").replaceChildren(...[...onerilen, ...cevap.uyarilar].map((u) => oge("li", {}, u)));
    bul("fiyat-notu").textContent = `Fiyatlar ${cevap.fiyat_birimi} başınadır. ${cevap.donem_baslangici ? `${tarih(cevap.donem_baslangici)} ve sonrasındaki siparişler kullanıldı.` : "Bütün kayıtlar kullanıldı."} Kalın yazılan değer, sütunun en iyisidir.`;
  }

  function goster(yeni, yalnizAgirlik, yeniIstek) {
    cevap = yeni;
    istek = yeniIstek;
    bul("sonuc").hidden = false;
    mesajGoster(bul("hesap-satiri"), yeni.alim_gerekli ? yeni.hesap.metin : "");
    mesajGoster(bul("stok-yeterli"), yeni.alim_gerekli ? "" : yeni.mesaj);
    bul("oneri-alani").hidden = !yeni.alim_gerekli;
    if (yeni.alim_gerekli) {
      oneriyiYaz();
      mesajGoster(bul("risk-notu"), yeni.risk_notu);
      kararAlani(bul("karar-alani"), istek, cevap);
      const adlar = tumFirmalar().map((f) => f.firma);
      // Ağırlık değişirken kullanıcının incelediği firma değişmesin.
      firmaSec(yalnizAgirlik && adlar.includes(secili) ? secili : adlar[0]);
    }
    if (!yalnizAgirlik) bul("sonuc").scrollIntoView({ block: "start" });
  }

  return { goster, kapat: () => { agirlik.durdur(); bul("sonuc").hidden = true; }, agirlik: agirlik.deger };
}
