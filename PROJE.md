# TedarIQ: Proje Rehberi

> Güncelleme: 15.12.2026. Yeni sohbetler buradan başlar.
> Esas belge Kasım 2026 tarihli ara rapordur: `Desktop\Demir_Çalışkan (2).pdf`. Rapordan farklı kararlar bölüm 8'dedir. Orada yazmayan bir çelişki çıkarsa rapor geçerlidir ve ekibe sorulur.

## 1. Proje nedir?

Satın alma yapan kişiye karar desteği veren bir web sitesi. Kullanıcı ihtiyacını yazar; sistem ne kadar alınması gerektiğini hesaplar, geçmiş siparişlere bakarak tedarikçileri karşılaştırır ve nedenini gösterir. **Kararı insan verir.**

- **Resmî ad:** Yapay Zekâ Destekli Açıklanabilir Satın Alma Karar Destek Sistemi
- **Kurum:** İstanbul Sabahattin Zaim Üniversitesi, Bilgisayar Mühendisliği, Bitirme Çalışması I–II
- **Danışman:** Dr. Öğr. Üyesi Sahra Tilki
- **Ekip:** Ravza Çalışkan (dil işleme), Büşra Demir (veri ve karar)
- **Sıradaki teslim:** 19 Aralık 2026 olarak biliniyor. Adı ve günü danışmandan teyit edilecek.

## 2. Sistem nasıl çalışır?

Örnek: "1.000 kutu dörtlü verem ilacı lazım, stokta 200 kutu var."

| Adım | Ne olur? | Kim yapar? | Hedef |
|---|---|---|---|
| 1. Talebi anlama | Ürün, miktar, birim ve tarih bulunur; eksik bilgi veya geçmiş tarih bildirilir | Hazır dil modeli | H1, H2 |
| 2. Ürünü bulma | Ürün listeyle eşleştirilir; emin değilse "bulamadım" der | Metin benzerliği, gerekirse hazır model | H3 |
| 3. İhtiyaç hesabı | 1.000 − 200 = 800 kutu. Stok yeterliyse alım önerilmez | Bizim kod | H4 |
| 4. Tedarikçi karşılaştırma | Fiyat, teslim süresi, zamanında teslim; önem derecesini kullanıcı seçer | Bizim kod | H5 |
| 5. Açıklama | Önerinin nedeni ve dayandığı siparişler gösterilir | Bizim kod | H6 |
| 6. İnsan kararı | Kullanıcı onaylar veya reddeder; karar kaydedilir | Kullanıcı | H7 |

**Değişmeyen kurallar**
- Sistem sipariş oluşturmaz ve göndermez.
- Formülde emniyet stoğu yoktur: net ihtiyaç = talep − kullanılabilir stok. En az stok sınırı yalnızca uyarı içindir, hesaba girmez.
- İhtiyaç hesabı ve sıralama sabit kurallarla yapılır. Tek eğitilen model gecikme riski modelidir; sıralamayı değiştirmez.
- Dil modelinin API'den mi yerelde mi çalışacağı henüz açıktır.

### Dil modeli nasıl bağlanacak?

1. Kullanıcının cümlesi hazır modele gönderilir; model ürün, miktar, birim ve tarihi ayrı ayrı döndürür. Yazmayan bilgiyi boş bırakır.
2. Kodumuz cevabı Pydantic ile kontrol eder, eksik alanı kullanıcıya sorar.
3. Kullanıcı "Doğru anladım mı?" ekranında onaylar veya düzeltir.

- Model yalnızca cümleyi görür; stok, fiyat ve sıralama ona verilmez.
- Bağlantı kodda tek yerde durur, böylece model kolayca değiştirilebilir. API ile başlamak önerildi, karar açık.
- API anahtarı ayrı ayar dosyasında durur; GitHub'a ve sohbete konmaz.
- Model çalışmazsa kullanıcı bilgileri formdan girer.

### Gecikme riski modeli (ML)

Ekip onayladı (13.12.2026); danışmana ayrıca sorulmayacak. Temel site bittikten sonra yapılır.

- **Soru:** "Bu sipariş planlanan tarihten geç gelir mi?" Sonuç düşük, orta veya yüksek risk olarak, nedeniyle gösterilir.
- **Öğrendiği bilgiler:** ürün, firma, ülke, aracı kurum, miktar, tutar, sipariş ayı, planlanan süre, navlun bilgisi.
- **Her şirket için ayrı eğitilir.** Kod aynıdır, model şirketin kendi geçmiş siparişleriyle eğitilir. Bir şirketin modeli başka şirkette kullanılmaz.
- **Geçmişi az olan şirkette** tahmin yapılmaz, "yeterli kayıt yok" denir. Sınır denenerek belirlenir.
- **Projede** Global Fund verisiyle eğitilir ve sınanır. Eski siparişlerle eğitilir, sonraki siparişlerle sınanır.

**İlk deneme (13.12.2026, 3 dönem):** Her siparişe "gecikir" demek %57–61, model %59–67 doğru. AUC 0,58–0,68; yalnızca firmanın geçmiş gecikme oranıyla 0,50–0,52. Orta düzeyde bir sonuçtur.

**Son deney (13.12.2026):** Lojistik regresyon AUC 0,62–0,67, sitede kullanılan sade hali 0,59–0,66. Ayrıntı: `docs/anlatim/05_ml.md`, `06_risk_sonuc.md`.

## 3. Hangi veriler kullanılacak?

| Veri | Nereden? | Ne için? |
|---|---|---|
| **Geçmiş siparişler** | Global Fund, gerçek ve herkese açık | Tedarikçi karşılaştırma, açıklama |
| **Ürün listesi** | Aynı Global Fund dosyasından çıkarılır | Ürünü bulma |
| **Stok** | Kullanıcı stok listesine bir kez girer, değiştikçe günceller | İhtiyaç hesabı, düşük stok uyarısı |
| **Test talepleri** | Bitirme I: 30 etiketli talep (yapay zekâ aracı yazdı, ekip kontrol etti). Bitirme II: yeni talepleri ekip yazacak | Sistemi sınama |

Sentetik veri ve başka bir veri seti kullanılmaz.

### Global Fund verisi

- **Kaynak:** [Global Fund Price & Quality Reporting](https://www.theglobalfund.org/en/sourcing-management/price-quality-reporting/)
- **Dosya:** `veri/ham/global_fund_pqr_2026-12-12.csv` (indirme: 12.12.2026)
- **SHA-256:** `b9668e1b203e8bd53678ffe27e086c1533abc938289502113794b87f8d2a1e1b`
- **Lisans:** Henüz netleşmedi. Netleşene kadar veri GitHub'a konmaz.
- **İçindekiler:** ürün, doz, kutu, üretici, ülke, miktar, fiyat, sipariş tarihi, planlanan ve gerçekleşen teslim tarihi.
- **Kullanılacak bölüm:** 2015 ve sonrası; HIV, verem ve sıtma ilaçları.

| Grup | Sipariş | Ürün | Karşılaştırılabilir ürün |
|---|---|---|---|
| HIV (kategoride COVID-19 ilaçları da var) | 20.496 | 105 | 43 |
| Verem | 14.987 | 130 | 39 |
| Sıtma | 6.205 | 75 | 22 |
| **Toplam** | **41.688** | **310** | **104** |

- **Ürün (13.12.2026 kararı):** Tablet ve kapsülde aynı ilaç ve aynı doz tek ürün sayılır; farklı kutular **tablet başına fiyatla** karşılaştırılır. Şurup, iğne ve setlerde kutu da aynı olmalıdır.
- **Ayrı kalan kutular:** Tablet fiyatı, ürünün en çok alınan kutusundan 3 kattan fazla farklıysa birleştirilmez (38 kutu, 439 sipariş). Bazı kayıtlarda "24'lük" yazar, fiyat ise 30 × 24'lük koliye aittir. 3 kat sınırı geçicidir.
- **Kontrol:** Kutu yazısından çıkan adet, dosyadaki adet sütunuyla 36.281 siparişin hepsinde aynı çıktı.
- **Karşılaştırılabilir:** En az 2 üreticinin, her birinin en az 5 siparişi vardır.
- Sayılar hatalı ve tekrar eden kayıtlar çıkarıldıktan sonradır. Temizleme kuralları değişirse yeniden hesaplanır.
- 175 ürünün tek üreticisi vardır (kutu ayrı sayılınca 342 idi). Karşılaştırılabilir ürünler siparişlerin %88'ini kapsar (önceden %76).
- Tek üreticili ürünlerde sistem "karşılaştıracak başka firma yok" der.

### Başka bir firmanın verisinde ne olur?

Hesap aynıdır, yalnızca "aynı ürün" tanımı firmanın verisine göre kurulur:

| Firmanın verisi | Nasıl karşılaştırılır? |
|---|---|
| Kutudaki adet yazıyor | Adet başına fiyatla |
| Kilo, litre veya adetle alınıyor | Aynı birimin fiyatıyla |
| Kutudaki adet yazmıyor | Yalnızca aynı kutular; adet tahmin edilmez |

Firmanın ürün kodu varsa ada göre değil koda göre eşleştirilir. Sayılar her firmada farklı çıkar. Projede yalnızca Global Fund verisiyle sınanır.

**Sınır:** Sistem sağlık alımlarında sınanmış olur; "her şirkette denendi" denmez.

## 4. Neler bitti, neler kaldı?

**Bitirme I'de bitenler**
1. Veri temizleme ve veritabanı
2. İhtiyaç hesabı, tedarikçi karşılaştırma ve nedeni
3. Cümleyle talep ve ürünü bulma
4. Onay, ret ve geçmiş kararlar
5. Uyarılar: düşük stok, tek firma, artan fiyat, eski sipariş, geç kalma
6. Gecikme riski modeli
7. Hazır alım listesi, geçmiş alım analizi, Excel'den stok ve sipariş yükleme

**Bitirme II'de yapılacaklar (rapordaki iş paketleri, Ocak–Nisan 2027)**

| Paket | İş | Önce bitmesi gereken |
|---|---|---|
| İP1 | Ekip yeni test talepleri yazar (eksik bilgili ve katalog dışı dahil) | – |
| İP2 | Puan formülü, "geç" sınırı ve geçici eşikler danışmanla netleşir | – |
| İP3 | API ve yerel dil modeli karşılaştırılır, biri seçilir | – |
| İP4 | Dil parçası yeniden ölçülür, hatalar düzeltilir, ilaç sözlüğü kontrol edilir | İP1, İP3 |
| İP5 | Öneri "yalnızca en ucuz" seçimiyle kıyaslanır | İP2 |
| İP6 | PostgreSQL'e geçiş, tedarikçi sayfası, talep takibi, teklif isteme taslağı, gerçek şirket dosyasıyla deneme | İP4 |
| İP7 | Uçtan uca testler, gecikme deneyinin yinelenmesi | İP4–İP6 |
| İP8 | Final raporu, kullanım belgesi, sunum | İP7 |

**En önemli eksik:** Ürün eşleştirme. Kesin bulunması gereken 21 talebin 11'i bulundu. Aynı 30 taleple yeniden ölçülmez.

**Fikirler (karar verilmedi, raporda yok).** Yapılacaksa önce Ravza'ya ve danışmana sorulur.
- Firma risk özeti: gecikme, eski sipariş, fiyat artışı ve az kayıt tek kutuda
- "Şu firma olmazsa?": firma çıkarılıp sıralama yeniden yapılır
- Genel bakış ekranı
- Ekranları modüllere ayırma: talep ve ihtiyaç, tedarikçi karşılaştırma, risk ve uyarılar, harcama analizi
- Sözleşme anlama ya da karbon tahmini; en çok biri. Karbon için gereken ağırlık ve taşıma şekli Global Fund dosyasında yok.

**Bitirmede yapılmayacak:** fatura işleme, pazarlık desteği, insan onayıyla sipariş oluşturma, ERP bağlantısı, taranmış belge okuma (OCR).

## 5. Sistem nasıl sınanacak?

| Sınama | Ölçüt |
|---|---|
| Talebi doğru anlıyor mu? | Precision, recall, F1 |
| Doğru ürünü buluyor mu, listede yoksa "bulamadım" diyor mu? | Doğru eşleşme oranı; "bulamadım" ayrıca ölçülür |
| İhtiyaç hesabı doğru mu? | Elle hesaplanmış örnekler |
| Önerisi işe yarıyor mu? | Eski siparişlerle önerir, sonraki siparişlerde "yalnızca en ucuz" yöntemiyle kıyaslanır |
| Açıklamadaki sayılar doğru mu? | Gösterilen her kayıt veritabanında bulunmalı |

**İlk sınama (13.12.2026, eski kutu bazlı ürünlerle; yeniden yapılacak):** Geçmişte iyi olan firmanın sonraki siparişlerde de iyi çıkma oranı fiyatta %59–72, teslim süresinde %49–63, zamanında teslimde %44–61 (%50 yazı turadır). Geçmiş, geleceği garanti etmez; ekranda da belirtilir.

**Dil ölçümü (14.12.2026, 30 talep):** Bilgi çıkarmada F1 kural %94, dil modeli %95. Ürün eşleştirmede 11/21 kesin bulundu, 23/26 ilk üç adayda, yanlış kesin eşleşme yok. Ayrıntı: `docs/anlatim/dil_05_olcum.md`.

Başarı eşiği önceden uydurulmaz; ilk ölçümlerden sonra danışmanla belirlenir.

## 6. Teknoloji ve dosyalar

Python, Pydantic, SQLite, scikit-learn, Git/GitHub (`busraddmr/bitirme`).

- `docs/ekip/`: `ORTAK.md` (ortak kurallar) ve `GUNLUK_*.md` (günlükler, bekleyen kararlar)
- `docs/anlatim/`: her bölümün sade anlatımı
- `docs/ekran/`: README'deki güncel ekran görüntüleri
- `rapor/`: teslim raporu, kaynaklar ve `NOTLAR.md` (açık işler)
- `sunum/`: sunum dosyaları ve Gantt görseli (değişeceği için henüz GitHub'da değil)
- `Desktop\tedariq-arsiv`: eski raporlar, eski ekran görüntüleri, eski kod
- `veri/ham/`: indirilen asıl veri, değiştirilmez
- `Desktop\tedariq`: eski proje; gerektiğinde yalnızca bakılır

## 7. Çalışma ve rapor kuralları

- Adım adım ilerlenir; sonuç gelmeden sonraki adıma geçilmez. Kod yazmadan önce tasarım onaylanır.
- Rapordan sapan öneri önce ekibe sorulur. GitHub'a gönderim ekip onayıyla yapılır.
- Kişi adı, imza ve kişisel iletişim bilgisi saklanmaz.
- Raporda kişisiz, resmî dil kullanılır ("geliştirilecektir"). "Ajan" değil "karar destek sistemi" denir.
- Veri setleri için "seçildi" değil, "incelenmektedir" veya "kullanılabilecektir" yazılır.
- Kaynaktaki her sayı doğrulanır; doğrulanamayan açıkça belirtilir.
- Rakipler övülmez. Fark; açıklanabilirlik, kayda dayalı öneri, "bulamadım" diyebilme ve insan kararıdır.

## 8. Ara rapordan farklar ve onay durumu

| Değişiklik | Durum |
|---|---|
| Ana veri olarak USAID yerine Global Fund; USAID "incelendi" diye anlatılır | Danışmana sorulacak |
| Sağlık satın almasının uygulama alanı olması | Danışmana sorulacak |
| Sentetik stok yerine stoğu kullanıcının girmesi | Danışmana sorulacak |
| Düşük stok uyarısının eklenmesi | Rapora yazıldı |
| Girdinin sitede tek cümle olarak yazılması; PDF/Excel talep okumanın şimdilik yapılmaması | Danışmana sorulacak |
| Ürünün ilaç + doz sayılması, tablet başına fiyatla karşılaştırma | Ekip onayladı, danışmana bilgi verilecek |
| Gecikme riski modelinin (ML) eklenmesi; riskin nedeni de gösterilir | Ekip onayladı, rapora yazıldı |
| Şirketlere tanıtım yapan açılış sayfası ve demo girişi | Büşra istedi; Ravza onaylayacak, danışmana bilgi verilecek |
| Excel'den stok yükleme, hazır alım listesi, geçmiş alım analizi | Büşra istedi; Ravza onaylayacak, danışmana bilgi verilecek |
| Şirketin sipariş geçmişini Excel/CSV ile yüklemesi | Eklendi; Ravza onaylayacak, danışmana bilgi verilecek |
| Dört kolay ek ve gelecek planı | Ekip onayladı, rapora yazıldı |

## 9. Şu anki adım

**Durum (15.12.2026):** Bitirme I'in kodu bitti, 382 testin hepsi geçiyor. Raporun son düzeltmeleri ve **sunum** kaldı. Sonra Bitirme II başlar.

- **Site:** `baslat.bat` ile açılır. Altı ekran: Alım listesi, Yeni talep, Stok, Geçmiş alımlar, Kararlar, Veriler. Ana sayfa ve giriş ekranı `tedariq/web/arayuz/site/` içindedir; giriş henüz çalışmıyor.
- **Cümleyle talep:** Varsayılan olarak kurallarla çalışır; `.env` ile Groq veya Ollama açılır.
- **Veri yükleme:** Gerçek bir şirket dosyasıyla denenmedi.
- **Rapor:** `rapor/TedarIQ_Rapor_teslim_v3.docx`. Teslimden önce düzeltilecekler `rapor/NOTLAR.md` başındadır.
- **Sunum:** `sunum/` klasöründedir.

**Teslimden önce**
- Büşra, Global Fund değişikliğini danışmana sorar ve teslim gününü teyit eder.
- Rapordaki açık yerler kapatılır, iki kişi raporu baştan sona okur.

**Bitirme II'nin ilk işi:** İP1, ekibin yeni test taleplerini yazması.

**Verilen kararlar (Büşra, 13.12.2026)**
- Karşılaştırmada son 3 yılın siparişleri ve bu dönemin ortanca fiyatı kullanılır. Yeterli sipariş yoksa bütün kayıtlar uyarıyla kullanılır. 3 yılla 57, 2 yılla 43 ürün karşılaştırılabiliyor; bütün kayıtlarla 104.
- En geç teslim tarihi isteğe bağlıdır.
- Benzer firma adları birleştirilmez.
- Gecikme riski için lojistik regresyon kullanılır.

**Karar bekleyenler**
- Ravza: bölüm 8'deki eklemeler; `Urun.birim` değerlerine eklenen `adet`; `tedariq/dil/` içindeki üç değişiklik (`GUNLUK_BUSRA.md`).
- Puan formülü ve "puanlar yakın" sınırı (5 puan) geçicidir.
- Planlanan tarihten kaç gün sonrası "geç" sayılacak?
- Geçmiş alım kuralları (180 gün, %10, 3 kat) geçicidir.
