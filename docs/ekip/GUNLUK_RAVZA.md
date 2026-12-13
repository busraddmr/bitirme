# Ravza günlüğü (gece çalışması, 13.12.2026)

## SABAH ÖZETİ (önce bunu oku)

**Biten aşamalar:** 0, 1, 2, 3, 4 bitti. 5'in programı hazır, ama **ölçüm yapılamadı**: `testler/dil/talepler_ekip.csv` yok (ilk 10 test talebi yazılmamış). Kurala göre bu dosyayı ben yazmadım.

**Testlerin gerçek sonucu:** `pytest` → **131 geçti, 0 başarısız** (Python 3.13.2; bilgisayarda 3.12 yoktu). Her aşama ayrı yerel git kaydında (6 kayıt). GitHub'a hiçbir şey gönderilmedi.

**Denenecek 3 komut** (proje klasöründe, `.venv\Scripts\activate` sonrası):
1. `python -m tedariq.dil.servis "1.000 kutu izoniazid 300 mg lazım, elimizde 200 kutu var, 1 Haziran 2027'ye kadar" --bugun 2026-12-13` → bulundu (140a2e170a), miktar 1000, stok uyarısı
2. `python -m tedariq.dil.servis "500 kutu etambutol haftaya cuma" --bugun 2026-12-13` → emin_degil, 3 aday, son tarih 18.12.2026
3. `python -m tedariq.dil.servis "200 kutu nitril eldiven lazım" --bugun 2026-12-13` → bulunamadi

**Çalışmayanlar / sınırlar:**
- Dil modeli bağlı değil (karar bekliyor); servis şimdilik hep kural sürümünü kullanıyor. Aşama 3 testleri sahte cevaplarla; gerçek başarı ölçümü değil.
- Ölçüm sonucu yok (test talepleri yok).
- Kural sürümü listede olmayan kalıpları tanımıyor (ör. "ocak sonuna kadar").

**Sözlükte kontrol edilecek satırlar:** `tedariq/dil/sozluk.csv` içindeki 52 satırın hepsi (Claude önerisi, `kontrol_edildi` boş). Öncelikli: `dörtlü verem ilacı` (halk arasındaki ad), `fosfat`, `enjeksiyonluk su`, `pirimetamin`/`primetamin`.

**KARAR GEREKİYOR:**
1. Dil modeli: API mi yerel mi, hangi model? (`cikar_llm.varsayilan_istemci()`)
2. Geçici kararlar ekibin onayına: "haftaya cuma" = sonraki takvim haftasının cuması; "tane" → `adet`; yazılan doz veya biçim katalogda yoksa `bulunamadi`; eşleşme eşikleri (`eslestir.py` başında, nedeniyle).
3. Doz yazılmamış ve 3'ten çok seçenek varsa hangi 3 aday gösterilsin? (Sipariş sayısına göre sıralamak için `Urun` modeline alan eklemek gerekir → ORTAK.md değişikliği.)

**Sabah birleştirme için Büşra'ya gidecekler:** `tedariq/dil/`, `testler/dil/`, `docs/anlatim/dil_0*.md`, bu günlük. `tedariq/ortak/modeller.py` ORTAK.md ile birebir aynı (kontrol edildi).

---

## Aşama 0: Kurulum — BİTTİ
- `.venv` kuruldu, `requirements.txt` içindeki 8 paket yüklendi.
- Yerel git başlatıldı, `.gitignore` ve `pytest.ini` ORTAK.md'deki gibi yazıldı.
- `tedariq/ortak/modeller.py` ORTAK.md 2. bölümden aynen kopyalandı.
- `tedariq/dil/katalog.py`: 310 ürün okunuyor.
- Test: `pytest` → 4 geçti, 0 başarısız.
- Not: Bilgisayarda Python 3.12 yok, **3.13.2** kullanıldı. Kod 3.12 ile uyumlu (3.12'ye özgü olmayan özellik kullanılmadı); Büşra'nın tarafında 3.12 ile denenmeli.
- Not: `.gitignore` içindeki `/veri/` nedeniyle `veri/katalog.csv` git kaydına girmez (bilinçli, lisans nedeniyle).
- Açık: `testler/dil/talepler_ekip.csv` yok (ilk 10 test talebi henüz yazılmamış). Claude bu dosyayı yazmaz.

## Aşama 1: Kuralla bilgi çıkarma — BİTTİ
- Dosyalar: `tedariq/dil/cikar_kural.py`, `sayilar.py`, `tarih.py`, `normallestir.py` (şimdilik yalnızca Türkçe küçük harf).
- Görevdeki her örnek için test var (miktar, birim, kutu içi adet, tarih, karıştırılmaması gerekenler, birden fazla ürün, belirsiz miktar). `bugun` dışarıdan veriliyor.
- Test: `pytest` → 66 geçti, 0 başarısız (62 Aşama 1 + 4 Aşama 0).
- Uygulanan geçici kararlar (kodda `GEÇİCİ KARAR` yazılı):
  - "gelecek hafta" → o haftanın cuması + uyarı (görevde yazılı).
  - "haftaya cuma" → bir sonraki takvim haftasının (pazartesi–pazar) cuması. 13.12.2026 pazar olduğu için "cumaya kadar" ile "haftaya cuma" aynı güne (18.12.2026) düşüyor.
- Basit ve geri alınabilir seçimler (görevde ayrıca yazmıyordu):
  - "tane" → birim `adet` olarak veriliyor (ORTAK.md birim listesinde "tane" yok).
  - Birimsiz rakam ("1000 izoniazid") miktar olarak alınıyor, birim eksik yazılıyor; kullanıcıya sorulur.
  - Kesirli miktar ("1,5 kutu") alınmıyor, uyarı veriliyor (`miktar` tam sayı olmalı).
  - "cuma" bugün cumaysa gelecek cuma sayılıyor. Yılsız tarih bugünse bugün alınıyor.
  - Cümlede stok yazıyorsa kullanılmıyor ve "stok listesinden alınır" uyarısı ekleniyor.
- Fikir (uygulanmadı, görevde yok): "ocak sonuna kadar" gibi "<ay> sonu" kalıbı tanınmıyor ve ürün metnine karışıyor.

## Aşama 2: Ürün eşleştirme — BİTTİ
- Dosyalar: `normallestir.py`, `urun_ozellik.py`, `benzerlik.py`, `sozluk.csv`, `eslestir.py`, `esik_olc.py` (eşik ölçümünü tekrar üretir).
- Görevdeki 7 örnek testin hepsi üçüncü yöntemle (sözlük + TF-IDF) geçiyor. Ek olarak kural 2–5, biçim, kısaltma (3TC), halk arasındaki ad testleri var.
- Test: `pytest` → 92 geçti, 0 başarısız.
- Eşikler ve nedeni `eslestir.py` başında yazılı (GEÇİCİ KARAR). Ekip talepleri kullanılmadı.
- Basit ve geri alınabilir seçimler:
  - Normalleştirmede Türkçe harfler ASCII'ye katlanıyor (ı→i, ş→s). Neden: katalog İngilizce; Türkçe küçük harf kuralı "Isoniazid"i "ısoniazid" yapıyordu.
  - Yazılan doz yoksa `bulunamadi` (görev "emin_degil veya bulunamadi" diyordu); yazılan biçim (ör. şurup) yoksa da `bulunamadi`.
  - "tablet" yazılınca suda dağılan ve çiğneme tableti de aday kalıyor (tahmin edilmiyor).
  - Birimsiz doz ("izoniazid 300") mg sayılıyor.
  - Hasta kitleri (TB Kit, TB India) tek "kit" etkeni gibi ele alınıyor; içerikleri ayrıştırılmıyor. TB India PC26/PC31'de ilaç adı doz sütununda (Pyridoxine), oradan alınıyor.
  - (c) yönteminde sözlüğe tam uymayan kelime, sözlüğün Türkçe yazımlarıyla da TF-IDF ile karşılaştırılıyor.
- **Sözlükte kontrol edilecek satırlar:** `tedariq/dil/sozluk.csv` içindeki 52 satırın hepsi Claude önerisi, `kontrol_edildi` boş. Özellikle bakılacaklar:
  - `dörtlü verem ilacı` → RHZE dörtlü kombinasyon (HALK ARASINDAKİ AD olarak işaretli).
  - `fosfat` → phosphate, `enjeksiyonluk su` → water injection (etken madde değil, yardımcı kelime).
  - `pirimetamin` ve `primetamin` ikisi de var (iki yazım da görülüyor).
- Gözlem (ölçüm değil, geliştirme örnekleri): (a) kelime yöntemi "klorokin", "kinin", "izoniasit"i bulamıyor; (b) TF-IDF "izoniasit"i bulamıyor; (c) hepsini aday olarak gösteriyor.

## Aşama 3: Dil modeli bağlantısı — BİTTİ
- Dosyalar: `tedariq/dil/cikar_llm.py`, `tedariq/dil/talimat.txt`.
- Gerçek bağlantı kurulmadı, anahtar istenmedi. Testler sahte istemcilerle: doğru cevap, kod bloğu içinde JSON, bozuk cevap (JSON değil, yarım JSON, yanlış tip, kesirli/negatif miktar, listede olmayan birim, geçersiz tarih, dizi), bağlantı hatası, istemci yok. **Bunlar gerçek bir başarı ölçümü değildir.**
- Test: `pytest` → 110 geçti, 0 başarısız.
- Kural sürümünde iki yardımcı ortak kullanım için herkese açık yapıldı: `cikar_kural.eksik_alanlari`, `tarih.gecmis_tarih_uyarisi` (davranış değişmedi).
- Basit seçim: model cevabındaki fazladan alanlar yok sayılıyor; eksik alanlar ve geçmiş tarih uyarısı modelden alınmıyor, kodla hesaplanıyor.
- **KARAR GEREKİYOR:** Hangi dil modeli (API mi yerel mi)? `varsayilan_istemci()` şimdilik `None` döndürüyor; bu yüzden servis şu an hep kural sürümünü kullanır ve "Dil modeli tanımlı değil" uyarısını ekler.

## Aşama 4: Servis — BİTTİ
- Dosya: `tedariq/dil/servis.py` → `talebi_yorumla(metin, urunler, bugun) -> TalepYorumu` (ORTAK.md 3. bölümdeki imza).
- Testler: açık, eksik, belirsiz, listede olmayan, boş/anlamsız, birden fazla ürün, stok, kutu içi adet, deneme komutu.
- Test: `pytest` → 123 geçti, 0 başarısız.
- Deneme komutu çalışıyor: `python -m tedariq.dil.servis "1.000 kutu izoniazid 300 mg lazım" --bugun 2026-12-13` (`--bugun` verilmezse bugünün tarihi).
- Basit ve geri alınabilir seçimler:
  - Servis `cikar_llm.cikar` kullanıyor; model tanımlı olmadığı için her talepte "Dil modeli tanımlı değil; kurallı yöntem kullanıldı." uyarısı çıkıyor. Web'de gürültü yaparsa kaldırılabilir.
  - Ürün eşleşmezse `eksik_alanlar` içine `urun` eklenmiyor (bu alan cümlede yazmayanı gösterir); web `eslesme.durum`a bakmalı.
  - Eşleştirici katalog değişmedikçe bir kez kuruluyor (bellekte tutuluyor).

## Aşama 5: Ölçüm — PROGRAM HAZIR, ÖLÇÜM YAPILAMADI
- Dosya: `tedariq/dil/olc.py`. Komut: `python -m tedariq.dil.olc` (istenirse başka bir dosya yolu verilebilir).
- `testler/dil/talepler_ekip.csv` yok → program "test talebi yok" diyor. **Claude bu dosyaya talep yazmadı.** Yalnızca başlık satırı olan bir şablon bırakıldı: `testler/dil/talepler_ekip_SABLON.csv` (adını `talepler_ekip.csv` yapıp doldurabilirsin).
- Programın kendisi, testin kendi geçici dosyasındaki 4 cümleyle sınandı (biri bilerek yanlış cevaplı). Sayaçlar elle hesaplananla aynı. Bu bir başarı ölçümü değildir.
- Hatalı satırlar (miktar sayı değil, geçersiz tarih, listede olmayan birim/durum) ölçüme katılmıyor, uyarıyla bildiriliyor.
- `servis.py` içindeki eşleşme kuralı `eslesmeyi_bul` olarak ayrıldı; ölçüm ve servis aynı kuralı kullanıyor.
- Test: `pytest` → 131 geçti, 0 başarısız.
- Yorum: `docs/anlatim/dil_05_olcum.md` (sonuç bölümü talepler yazılınca doldurulacak).

## Açık kalanlar ve fikirler (uygulanmadı)
- Doz yazılmayınca ve 3'ten fazla seçenek varsa (ör. etambutolün 5 kaydı) katalog sırasındaki ilk 3 gösteriliyor. Sipariş sayısına göre sıralamak daha yararlı olurdu, ama `Urun` modelinde sipariş sayısı yok; ORTAK.md değişikliği gerektirir (iki kişinin anlaşması gerekir).
- "<ay> sonuna kadar" (ör. "ocak sonuna kadar") tanınmıyor; ürün metnine karışıyor.
- Çok dilli hazır model (görevde "sonraki adım") denenmedi.
- Hasta kitleri (TB Kit, TB India) ayrıştırılmıyor; bu ürünlerde eşleşme zayıf kalabilir.

## Test talepleri dosyası (Ravza ile birlikte)
- Ravza'nın isteğiyle `testler/dil/talepler_ekip.csv` doldurulmak üzere oluşturuldu. **Cümleleri, miktarı, birimi ve tarihi Claude yazmadı**; o sütunlar boş, Ravza dolduracak.
- Claude yaptı: 10 satırın türü (4 açık, 2 eksik, 2 dozsuz, 1 listede yok, 1 yazım hatalı), hangi ilaç, katalogdan `urun_kodu`, `beklenen_durum`, `not` sütununda yönerge. Geliştirmede çok kullanılan ilaçlar (izoniazid, etambutol) ve geliştirmede denenen ilgisiz kelimeler (parasetamol, eldiven, maske, şırınga) bilerek seçilmedi. Raporda bunu belirt: "ürün seçimi ve kodlar Claude ile hazırlandı, cümleler ekip tarafından yazıldı".
- `olc.py`: cümlesi boş satır artık ölçüme katılmıyor, uyarı veriliyor. Test: 131 geçti.

## İlk deneme ölçümü (Claude'un yazdığı 10 talep)
- Ravza'nın isteğiyle 10 talebi Claude yazdı: `testler/dil/talepler_claude.csv` (ölçümden önce kaydedildi, değiştirilmedi). `talepler_ekip.csv` ekip talepleri için doldurulmayı bekliyor. **Bu sonuç raporda başarı ölçümü olarak kullanılmamalı.**
- Sonuç (sözlük yöntemi): doğru ürün 2/9, ilk 3 adayda 4/9, bulunamadi 1/1, yanlış "bulundu" 0. Bilgi çıkarma: miktar/birim recall %78 (precision %100), tarih 9/9.
- Bulunan genel hatalar (düzeltilmedi):
  1. "mg'dan" → "dan" eki ürün adına karışıyor.
  2. Dolgu listesinde olmayan fiiller ("edelim", "gelmeli", "olsun") ürün adına giriyor; min-kapsam puanını yarıya indiriyor.
  3. Virgülden sonra kalan fiil "ikinci ürün" sanılıyor → ürün ve miktar boşaltılıyor.
- **KARAR GEREKİYOR:** Bu üç hata düzeltilsin mi? Önerilen yol: düzelt, sonra ekibin yazacağı YENİ taleplerle ölç (aynı 10 taleple yeniden ölçmek geçersiz olur).

## 13.12.2026 sabah: üç hata düzeltildi
- (1) Kesme işaretli ek ("mg'dan", "3TC'den") bilgi çıkarmada ve eşleştirmede atılıyor; sayıdan sonraki ek ("672'lik") korunuyor.
- (2) Eşleştirmede katalogdaki hiçbir ada benzemeyen kelime (benzerlik < kabul eşiği) ürün adı sayılmıyor, gerekçede listeleniyor. Başka ilaca benzeyen kelime hâlâ sayılıyor (kural 2 testi geçiyor). Yeni eşik eklenmedi; mevcut kabul eşiği kullanıldı.
- (3) Virgül ürün ayırıcı değil (yalnızca "ve"/"ile"). Sık talep fiilleri ve sayısız stok kelimeleri ("elimizde") ürün metninden atılıyor.
- Ek düzeltme (test sırasında çıktı): miktara bağlı olmayan "tablet/kapsül/flakon" kelimesi artık silinmiyor; biçim bilgisi olarak ürün metninde kalıyor.
- Test: `pytest` → 138 geçti, 0 başarısız (5 yeni test önce başarısız oldu, sonra geçti).
- Aynı 10 Claude talebiyle kontrol (ÖLÇÜM DEĞİL): sözlük doğru ürün 6/9, ilk 3 adayda 9/9, yanlış "bulundu" 0; bilgi çıkarma 27/27.
- **Sırada:** ekip 10 YENİ talep yazar (`testler/dil/talepler_ekip.csv`), ölçüm onlarla yapılır. Sonra dosyalar Büşra'ya verilir; GitHub'a gönderimi ekip onayıyla Büşra yapar.

## 13.12.2026: ikinci deneme (Claude'un yazdığı yeni 10 talep)
- Ravza'nın isteğiyle Claude yazdı: `testler/dil/talepler_claude_2.csv` (ölçümden önce kaydedildi). **Başarı ölçümü değildir**; Claude sistemin hatalarını biliyordu.
- Sözlük: doğru ürün 6/9 (en çok 7/9 mümkün), ilk 3 adayda 9/9, bulunamadi 1/1, yanlış "bulundu" 0. Bilgi çıkarma 26/27.
- Kalan hatalar (düzeltilmedi, fikir): "miligramlık" doz birimi tanınmıyor; "ocağın 20'sine kadar" tarih kalıbı tanınmıyor.
- `talepler_ekip.csv` hâlâ boş: raporda kullanılabilecek tek geçerli ölçüm ekibin yazacağı taleplerle olur.

## 13.12.2026: ikinci deneme hataları düzeltildi
- Ekli doz birimi ("miligramlık", "gramlık", "mililitrelik") bilgi çıkarmada doz sayılıyor; eşleştirmede "miligram" → "mg".
- Yeni tarih kalıbı: "<ay>(ın) <gün>'(s)i..." ("ocağın 20'sine", "mart 3'üne", "aralığın 28'i"); yıl yoksa gelecekteki ilk uygun tarih.
- Test: `pytest` → 146 geçti, 0 başarısız.
- Kontrol (ölçüm değil): iki Claude setinde bilgi çıkarma 27/27; 2. sette sözlük doğru ürün 7/9 (en yüksek olası), yanlış "bulundu" 0.
- Geçerli ölçüm için hâlâ ekip talepleri gerekiyor (`talepler_ekip.csv`).

## 13.12.2026: boş talep dosyaları silindi
- Ravza'nın isteğiyle silindi: `testler/dil/talepler_ekip.csv` (cümlesiz doldurma dosyası) ve `talepler_ekip_SABLON.csv` (yalnızca başlık). Git geçmişinden geri getirilebilir.
- Ekip talepleri yazılınca dosya aynı adla (`testler/dil/talepler_ekip.csv`) oluşturulur; `python -m tedariq.dil.olc` onu okur. Sütunlar: id, metin, urun_kodu, miktar, birim, son_tarih, beklenen_durum, not.

## 13.12.2026: Büşra'nın main dalıyla birleştirme ve web denemesi
- `origin/main`, `ravza-dil` dalına birleştirildi. Çakışan `.gitignore`, `requirements.txt`, `CLAUDE.md`, `PROJE.md` dosyalarında main'deki hali alındı. Kökteki `ORTAK.md` ve `GOREV_RAVZA.md` kaldırıldı (güncelleri `docs/ekip/` içinde), bu günlük `docs/ekip/` altına taşındı.
- Test: `pytest` → 296 geçti, 7 atlandı (ham sipariş verisi bu bilgisayarda yok), 0 başarısız.
- Web denemesi: Bu bilgisayarda `veri/tedariq.db` yok. Bu yüzden `veri/katalog.csv`'deki 310 üründen, siparişi olmayan geçici bir veritabanı kuruldu (proje klasörü dışında). Gerçek sunucu (`uygulama_kur`) bununla çalıştırıldı.
  - `/api/urunler`: 310 ürün, `dil_hazir: true`; ana sayfa ve `cumle.js` açılıyor.
  - `/api/yorumla`:
    - "1.000 kutu dörtlü verem ilacı lazım, stokta 200 kutu var" → bulundu (RHZE), 1000 kutu, stok uyarısı.
    - "500 kutu izoniazid 300 mg 15 Ocak 2027'ye kadar" → bulundu, tarih 2027-01-15.
    - "efavirenz lazım" → emin_degil, 3 aday, miktar eksik.
    - "200 kutu nitril eldiven lazım" → bulunamadi.
    - Boş cümle → 422.
  - Sunucunun döndürdüğü alan adları (`miktar`, `birim`, `kutu_ici_adet`, `son_tarih`, `uyarilar`, `durum`, `secilen`, `adaylar`), `cumle.js` ve `talep.js`'in okuduklarıyla aynı.
- Denenmeyen: Tarayıcıda tıklayarak deneme yapılmadı. Öneri ekranı sipariş verisi gerektirdiği için Büşra'nın bilgisayarında, gerçek veriyle denenmeli.

## 13.12.2026: Bitirme I final raporu taslağı
- Ravza'nın isteğiyle bütün rapor taslağı tek seferde yazıldı: `rapor/main.tex`, `referanslar.bib`, `kaynaklar.csv`, `NOTLAR.md`.
- 25 akademik kaynak var: ara rapordan 7, yeni 18. Künyeler Crossref ve DataCite'tan doğrulandı. 7 kaynağın yalnızca künyesi okunabildi; bunlar `kaynaklar.csv`'de işaretli.
- Bu bilgisayarda LaTeX kurulu olmadığı için taslak derlenmedi. Şablon `.tex` dosyaları ekipten bekleniyor.
- Ekibin karar vermesi gerekenler `rapor/NOTLAR.md` içinde.
