// Veriler ekranı: şirketin sipariş dosyası adım adım alınır. Kullanıcı onaylamadan hiçbir şey kaydedilmez.
import { bul, dosyaGonder, iste, mesajGoster, oge, para, sayi, sayiHucresi, tabloyaYaz, tarih } from "./ortak.js";

const BIRIMLER = ["tablet", "kapsül", "kutu", "adet"], PARALAR = ["TL", "$", "€", "£"];
const ILK_SATIR_NO = 10; // çıkarılan satırlardan ilk görünenler; kalanı düğmeyle açılır
const MESAJ_ANAHTARI = "veriler-mesaji"; // kayıttan sonra sayfa yenilenir, mesaj kaybolmasın

const secim = (id, secenekler, deger, degisince) => {
  const s = oge("select", { id, onchange: (e) => degisince(e.target.value) },
    ...secenekler.map(([d, yazi]) => oge("option", { value: d }, yazi)));
  s.value = deger ?? "";
  return s;
};

const ozetYazisi = (k) => `${sayi(k.siparis)} sipariş · ${sayi(k.urun)} ürün · ${sayi(k.firma)} tedarikçi`;

export function verilerEkrani() {
  let dosya = null, sayfa = null, tablo = null, sabit = {}, bicimler = {}, birimler = {}, onizleme = null;
  let sira = 0; // yeni dosya ya da sayfa seçilince geç gelen eski cevap yok sayılır

  const hataYaz = (hata) => mesajGoster(bul("v-hata"), hata ? hata.message : "");
  const durumYaz = (yazi) => mesajGoster(bul("v-durum"), yazi);

  function adimlariGizle(...adlar) {
    for (const ad of adlar) bul(`v-${ad}`).hidden = true;
  }

  function bastan() {
    sira += 1;
    dosya = tablo = onizleme = null;
    adimlariGizle("sayfa-adimi", "sutun-adimi", "onizleme-adimi", "deneme-uyarisi");
    hataYaz(null);
    durumYaz("");
  }

  // İşlem sürerken başka dosya seçildiyse sonucu ekrana yazmaz.
  async function calistir(yazi, is, sonra) {
    sira += 1;
    const benim = sira;
    hataYaz(null);
    durumYaz(yazi);
    try {
      const sonuc = await is();
      if (benim !== sira) return;
      durumYaz("");
      sonra(sonuc);
    } catch (hata) {
      if (benim !== sira) return;
      durumYaz("");
      hataYaz(hata);
    }
  }

  // --- 1. Dosya ve sayfa ---
  function dosyaSecildi(secilen) {
    if (!secilen) return;
    bastan();
    calistir("Dosya okunuyor…", () => dosyaGonder("/api/veriler/dosya", secilen, secilen.name), (cevap) => {
      dosya = cevap;
      mesajGoster(bul("v-deneme-uyarisi"), cevap.uyari);
      bul("v-dosya-adi").textContent = `Seçilen dosya: ${cevap.ad}`;
      bul("v-sayfa-adimi").hidden = false;
      const cok = cevap.sayfalar.length > 1;
      bul("v-sayfa-alani").hidden = !cok;
      if (!cok) {
        sayfaSec(cevap.sayfalar[0] ?? null);
        return;
      }
      bul("v-sayfa").replaceChildren(oge("option", { value: "" }, "Sayfa seçin"), ...cevap.sayfalar.map((s) => oge("option", { value: s }, s)));
      bul("v-sayfa").focus();
    });
  }

  function sayfaSec(ad) {
    sayfa = ad;
    adimlariGizle("sutun-adimi", "onizleme-adimi");
    calistir("Sütunlar okunuyor…", () => iste("/api/veriler/sutunlar", "POST", { dosya_no: dosya.dosya_no, sayfa }), (cevap) => {
      tablo = cevap;
      sabit = {}; bicimler = {}; birimler = {};
      bul("v-sutun-adimi").hidden = false;
      sutunlariCiz();
      bul("v-sutun-basligi").scrollIntoView({ block: "start" });
    });
  }

  // --- 2. Sütun eşleştirme ---
  const eslesme = () => Object.fromEntries(tablo.sutunlar.filter((s) => s.alan).map((s) => [s.alan, s.sira]));

  function eksikler() {
    const var_ = eslesme();
    const liste = tablo.alanlar.filter((a) => a.zorunlu && !(a.alan in var_) && !sabit[a.alan]).map((a) => a.yazi);
    return "kod" in var_ || "ad" in var_ ? liste : ["Ürün kodu ya da Ürün adı", ...liste];
  }

  function eslesmeDegisti() {
    onizleme = null;
    bicimler = {};
    birimler = {};
    sira += 1; // bekleyen önizleme eski eşleştirmeye aittir
    adimlariGizle("onizleme-adimi");
    hataYaz(null);
    durumYaz("");
    sutunlariCiz();
  }

  function sutunSatiri(s) {
    const secenekler = [["", "Kullanılmıyor"], ...tablo.alanlar.map((a) => [a.alan, a.yazi])];
    const kutu = secim(`v-sutun-${s.sira}`, secenekler, s.alan, (alan) => {
      for (const diger of tablo.sutunlar) if (alan && diger.alan === alan) { diger.alan = null; diger.durum = "Kullanılmıyor"; }
      s.alan = alan || null;
      s.durum = alan ? "Siz seçtiniz" : "Kullanılmıyor";
      eslesmeDegisti();
      bul(`v-sutun-${s.sira}`).focus();
    });
    kutu.setAttribute("aria-label", `${s.baslik} sütununun karşılığı`);
    return oge("tr", {}, oge("td", { class: "metin" }, s.baslik, oge("small", {}, s.ornekler.join(" · ") || "(boş)")),
      oge("td", {}, kutu), oge("td", {}, s.durum === tablo.kontrol ? oge("strong", { class: "uyari-yazi" }, s.durum) : s.durum));
  }

  function sabitAlani(a) {
    const liste = a.alan === "birim" ? BIRIMLER : PARALAR;
    return oge("div", { class: "alan" }, oge("label", { for: `v-sabit-${a.alan}` }, `${a.yazi} (bütün dosya için)`),
      secim(`v-sabit-${a.alan}`, [["", "Seçin"], ...liste.map((x) => [x, x])], sabit[a.alan], (deger) => {
        sabit[a.alan] = deger;
        eslesmeDegisti();
        bul(`v-sabit-${a.alan}`).focus();
      }));
  }

  function sutunlariCiz() {
    const var_ = eslesme(), eksik = eksikler();
    const eksikSatirlari = eksik.map((yazi) => oge("tr", {}, oge("td", { class: "ikincil" }, "(bulunamadı)"), oge("td", {}, yazi),
      oge("td", {}, oge("strong", { class: "satir-hatasi" }, "Eksik"))));
    tabloyaYaz(bul("v-sutun-tablosu"), [["Dosyanızdaki sütun"], ["TedarIQ'daki karşılığı"], ["Durum"]],
      [...tablo.sutunlar.map(sutunSatiri), ...eksikSatirlari]);
    bul("v-sabitler").replaceChildren(...tablo.alanlar.filter((a) => a.sabit_olabilir && !(a.alan in var_)).map(sabitAlani));
    mesajGoster(bul("v-eksik"), eksik.length ? `Devam etmek için gerekli: ${eksik.join(", ")}.` : "");
    bul("v-eslesme-onayla").disabled = eksik.length > 0;
  }

  // --- 3. Önizleme ---
  const istek = () => ({ dosya_no: dosya.dosya_no, sayfa, eslesme: eslesme(), sabit, bicimler, birimler });

  function onizle() {
    calistir("Satırlar denetleniyor…", () => iste("/api/veriler/onizle", "POST", istek()), (cevap) => {
      onizleme = cevap;
      onizlemeyiCiz();
      bul("v-onizleme-basligi").scrollIntoView({ block: "start" });
    });
  }

  function soruAlani(s, i) {
    return oge("div", { class: "alan" }, oge("label", { for: `v-soru-${i}` }, s.soru),
      secim(`v-soru-${i}`, [["", "Seçin"], ...s.secenekler.map((x) => [x.deger, x.yazi])], s.secilen, (deger) => {
        (s.tur === "bicim" ? bicimler : birimler)[s.alan] = deger;
        s.secilen = deger || null;
        if (onizleme.sorular.every((x) => x.secilen)) onizle();
        else bul("v-kaydet-alani").hidden = true;
      }));
  }

  function cikanSatiri(c) {
    const yaz = (liste) => liste.map(String).join(", ");
    const hucre = oge("td", { class: "metin" }, yaz(c.satirlar.slice(0, ILK_SATIR_NO)));
    if (c.satirlar.length > ILK_SATIR_NO) {
      hucre.append(" ", oge("button", { type: "button", class: "baglanti", onclick: () => { hucre.textContent = yaz(c.satirlar); } }, "tümünü göster"));
    }
    return oge("tr", {}, oge("td", { class: "metin" }, c.neden), sayiHucresi(sayi(c.sayi)), hucre);
  }

  function onizlemeyiCiz() {
    const o = onizleme, cikan = o.okunan - o.alinan;
    bul("v-onizleme-adimi").hidden = false;
    bul("v-sorular").replaceChildren(...o.sorular.map(soruAlani));
    const denetlendi = o.sorular.every((s) => s.secilen) && !(o.engel && !o.cikan.length);
    mesajGoster(bul("v-ozet"), denetlendi
      ? `${sayi(o.okunan)} satır okundu: ${sayi(o.alinan)} sipariş alınacak, ${sayi(cikan)} satır alınmayacak.`
        + (o.hazir ? ` ${sayi(o.urun_sayisi)} ürün, ${sayi(o.firma_sayisi)} tedarikçi, para birimi ${o.para}.` : "")
      : o.sorular.length ? `${sayi(o.okunan)} satır okundu. Devam etmek için soruları cevaplayın.` : "");
    mesajGoster(bul("v-engel"), o.engel);
    bul("v-cikanlar").hidden = !o.cikan.length;
    tabloyaYaz(bul("v-cikan-tablosu"), [["Neden"], ["Satır sayısı", "sayi"], ["Dosyadaki satır numaraları"]], o.cikan.map(cikanSatiri));
    bul("v-ornekler").hidden = !o.ornekler.length;
    tabloyaYaz(bul("v-ornek-tablosu"), [["Satır", "sayi"], ["Ürün"], ["Tedarikçi"], ["Miktar", "sayi"], ["Birim fiyat", "sayi"], ["Sipariş"], ["Planlanan"], ["Gerçekleşen"]],
      o.ornekler.map((s) => oge("tr", {}, sayiHucresi(String(s.kayit_no)), oge("td", { class: "metin" }, s.urun), oge("td", { class: "metin" }, s.firma),
        sayiHucresi(`${sayi(s.miktar)} ${s.birim}`), sayiHucresi(para(s.fiyat, o.para)), oge("td", {}, tarih(s.siparis)), oge("td", {}, tarih(s.planlanan)), oge("td", {}, tarih(s.gerceklesen)))));
    bul("v-kaydet-alani").hidden = !o.hazir;
    bul("v-uzerine-alani").hidden = !o.eski;
    bul("v-uzerine").checked = false;
    if (o.eski) bul("v-uzerine-yazisi").textContent = `Daha önce yüklenen ${sayi(o.eski.siparis)} siparişin yerine bunlar geçsin. Stok listem ve kararlarım kalsın.`;
    bul("v-kaydet").textContent = `${sayi(o.alinan)} siparişi kaydet`;
    kaydetDurumu();
  }
  const kaydetDurumu = () => { bul("v-kaydet").disabled = !onizleme || (Boolean(onizleme.eski) && !bul("v-uzerine").checked); };

  function kaydet() {
    bul("v-kaydet").disabled = true; // çift tıklama iki kayıt başlatmasın
    calistir("Siparişler kaydediliyor…", () => iste("/api/veriler/kaydet", "POST", { ...istek(), uzerine_yaz: bul("v-uzerine").checked })
      .finally(kaydetDurumu), ({ mesaj }) => yenidenAc(`${mesaj} Şimdi bu veriye bakıyorsunuz.`));
  }

  // Ürünler, stok, kararlar ve analiz birlikte değişsin diye sayfa baştan açılır.
  function yenidenAc(mesaj) {
    sessionStorage.setItem(MESAJ_ANAHTARI, mesaj);
    location.hash = "veriler";
    location.reload();
  }

  // --- Yüklü veriler ---
  function kaynagiCiz(k, acik) {
    const durum = k.ad === acik ? oge("strong", {}, "Açık") : oge("button", {
      type: "button", class: "ikinci", "aria-label": `${k.yazi}: bu veriyi aç`,
      onclick: () => calistir("Veri açılıyor…", () => iste("/api/veriler/secim", "PUT", { ad: k.ad }), ({ mesaj }) => yenidenAc(mesaj)),
    }, "Bu veriyi aç");
    const ek = k.dosya ? oge("small", {}, `${k.dosya}, ${tarih(k.tarih)} tarihinde yüklendi. Para birimi ${k.para}.`) : null;
    return oge("tr", {}, oge("td", { class: "metin" }, k.yazi, ek), oge("td", {}, ozetYazisi(k)), oge("td", {}, durum));
  }

  async function yenile() {
    const { acik, kaynaklar } = await iste("/api/veriler");
    const yuklu = kaynaklar.filter((k) => k.var);
    tabloyaYaz(bul("v-kaynak-tablosu"), [["Veri"], ["İçindekiler"], ["Durum"]], yuklu.map((k) => kaynagiCiz(k, acik)));
    bul("v-yok").hidden = yuklu.some((k) => k.ad === "sirket");
    const mesaj = sessionStorage.getItem(MESAJ_ANAHTARI);
    sessionStorage.removeItem(MESAJ_ANAHTARI);
    if (mesaj) mesajGoster(bul("v-sonuc"), mesaj);
  }

  const birakma = bul("v-birakma");
  bul("v-dosya").addEventListener("change", (e) => {
    dosyaSecildi(e.target.files[0]);
    e.target.value = ""; // aynı dosya düzeltilip yeniden seçilebilsin
  });
  birakma.addEventListener("dragover", (e) => { e.preventDefault(); birakma.classList.add("uzerinde"); });
  birakma.addEventListener("dragleave", () => birakma.classList.remove("uzerinde"));
  birakma.addEventListener("drop", (e) => { e.preventDefault(); birakma.classList.remove("uzerinde"); dosyaSecildi(e.dataTransfer.files[0]); });
  bul("v-sayfa").addEventListener("change", (e) => { if (e.target.value) sayfaSec(e.target.value); });
  bul("v-eslesme-onayla").addEventListener("click", onizle);
  bul("v-uzerine").addEventListener("change", kaydetDurumu);
  bul("v-kaydet").addEventListener("click", kaydet);
  bul("v-vazgec").addEventListener("click", bastan);
  return { yenile };
}
