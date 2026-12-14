# TedarIQ: Proje Rehberi

> Güncelleme: 14.12.2026. Yeni sohbetler buradan başlar.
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
| **Test talepleri** | Ekip 30–50 talep yazar, doğru cevaplarını belirler | Sistemi sınama; ekibin yazdığı raporda belirtilir |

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

## 4. Ne yapacağız?

**Önce temel sistem**
1. Veriyi temizlemek ve veritabanına koymak
2. Temel ekran: ilaç seçilir, ihtiyaç yazılır, stok listeden gelir, firmalar sıralanır, nedeni gösterilir
3. Cümleyle talep girme ve ürünü bulma
4. Onay ve geçmiş kararlar
5. Sistemi sınama
6. Gecikme riski modeli (ML)

**Sonra kolay ekler.** Zor çıkan ertelenir.

1. **Uyarılar:**
   - **Düşük stok:** kullanıcı her ürün için en az miktar belirler (örneğin 10 kutu). Stok bu sayıya inince veya altına düşünce sistem uyarır ve "talep oluştur" düğmesi gösterir; kendiliğinden talep veya sipariş açmaz.
   - Tek üretici var
   - Son fiyat geçmişe göre yüksek
2. **Tedarikçi sayfası:** geçmiş fiyat, teslim süresi, zamanında teslim oranı
3. **Talep takibi:** bekliyor, onaylandı, reddedildi
4. **Teklif isteme taslağı:** metni hazırlar; kullanıcı kopyalar, sistem göndermez

**Gelecek planı (bitirmede yapılmayacak)**
- Fatura işleme
- Pazarlık desteği
- İnsan onayıyla sipariş oluşturma

**Yapılmayacak:** ERP bağlantısı, taranmış belge okuma (OCR).

## 5. Sistem nasıl sınanacak?

| Sınama | Ölçüt |
|---|---|
| Talebi doğru anlıyor mu? | Precision, recall, F1 |
| Doğru ürünü buluyor mu, listede yoksa "bulamadım" diyor mu? | Doğru eşleşme oranı; "bulamadım" ayrıca ölçülür |
| İhtiyaç hesabı doğru mu? | Elle hesaplanmış örnekler |
| Önerisi işe yarıyor mu? | Eski siparişlerle önerir, sonraki siparişlerde "yalnızca en ucuz" yöntemiyle kıyaslanır |
| Açıklamadaki sayılar doğru mu? | Gösterilen her kayıt veritabanında bulunmalı |

**İlk sınama (13.12.2026, eski kutu bazlı ürünlerle; yeniden yapılacak):** Geçmişte iyi olan firmanın sonraki siparişlerde de iyi çıkma oranı fiyatta %59–72, teslim süresinde %49–63, zamanında teslimde %44–61 (%50 yazı turadır). Geçmiş, geleceği garanti etmez; ekranda da belirtilir.

Başarı eşiği önceden uydurulmaz; ilk ölçümlerden sonra danışmanla belirlenir.

## 6. Teknoloji ve dosyalar

Python, Pydantic, SQLite, scikit-learn, Git/GitHub (`busraddmr/bitirme`).

- `SITE_TASARIM.md`: açılış sayfası, demo girişi, ekranlar, yazılar ve araca verilecek istemler
- `docs/ekip/`: `ORTAK.md`, `GOREV_*.md` ve `GUNLUK_*.md` dosyaları
- `GOREV_RAPOR.md`: kod bitince yazılacak rapor; en az 20 akademik kaynak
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

## 8. Raporda yapılacak değişiklikler

| Değişiklik | Durum |
|---|---|
| Ana veri olarak USAID yerine Global Fund; USAID "incelendi" diye anlatılır | Danışmana sorulacak |
| Sağlık satın almasının uygulama alanı olması | Danışmana sorulacak |
| Sentetik stok yerine stoğu kullanıcının girmesi | Danışmana sorulacak |
| Düşük stok uyarısının eklenmesi | Ekip önerdi, metin yazılacak |
| Girdinin sitede tek cümle olarak yazılması; PDF/Excel talep okumanın şimdilik yapılmaması | Danışmana sorulacak |
| Ürünün ilaç + doz sayılması, tablet başına fiyatla karşılaştırma | Ekip onayladı, danışmana bilgi verilecek |
| Gecikme riski modelinin (ML) eklenmesi; riskin nedeni de gösterilir | Ekip onayladı, metin yazılacak |
| Şirketlere tanıtım yapan açılış sayfası ve demo girişi | Büşra istedi; Ravza onaylayacak, danışmana bilgi verilecek |
| Excel'den stok yükleme, hazır alım listesi, geçmiş alım analizi | Büşra istedi; Ravza onaylayacak, danışmana bilgi verilecek |
| Şirketin sipariş geçmişini Excel/CSV ile yüklemesi | Eklendi; Ravza onaylayacak, danışmana bilgi verilecek |
| Dört kolay ek ve gelecek planı | Ekip onayladı, metin yazılacak |

## 9. Şu anki adım

**Durum (14.12.2026):** İki parça Büşra'nın bilgisayarında birleşti, şirket verisi yükleme eklendi, 382 testin hepsi geçti. Birleşmiş hali henüz GitHub'daki `main` dalına gönderilmedi. Sırada ekranların görünümü var. Görevler: `GOREV_BUSRA.md`, `GOREV_RAVZA.md`. Ortak kurallar ve birleştirme: `ORTAK.md`.

Büşra'nın tarafında iki ekranlı ilk sürüm:

1. **Stok listesi:** ürün, stok ve en az miktar girilir; azalınca uyarı çıkar.
2. **Yeni talep:** ilaç listeden seçilir, miktar yazılır; ihtiyaç hesaplanır, firmalar sıralanır, nedeni gösterilir.

Sonradan eklenenler (13.12.2026): hazır alım listesi (ilk açılan ekran), Excel'den stok yükleme, geçmiş alım analizi, gecikme riski ve karar kaydı. Anlatım: `docs/anlatim/06_yeni_ekranlar.md`.

**Veriler ekranı (14.12.2026):** Şirket sipariş geçmişini Excel ya da CSV ile yükler; sütunları eşleştirir, önizler, onaylar. Gerçek bir şirket dosyasıyla denenmedi, yalnızca Global Fund kayıtlarından hazırlanmış deneme dosyasıyla denendi. Anlatım: `docs/anlatim/07_veri_yukleme.md`.

Cümleyle talep yazma (Ravza'nın parçası) siteye eklendi. Varsayılan olarak kurallı yöntemle çalışır; `.env` ile Groq veya Ollama açılabilir (`docs/anlatim/dil_03_dil_modeli.md`). Gerçek modelle küçük bir deneme yapıldı; başarı ölçümü için ekibin 10 talebi bekleniyor (`docs/anlatim/dil_05_olcum.md`). Bekleyen kararlar: `GUNLUK_BUSRA.md`, `GUNLUK_RAVZA.md`. Site `baslat.bat` ile açılır. Eski, kutu bazlı halleri `Desktop\tedariq-arsiv\kutu_bazli` içindedir.

Rapor Word olarak `rapor/` klasöründedir (`GOREV_RAPOR.md`); 14.12.2026'da son koda göre güncellendi. Açık işler: `rapor/NOTLAR.md`, eklenecek şekiller: `rapor/SEKIL_LISTESI.md`.

Ana sayfa ve giriş ekranı `tedariq/web/arayuz/site/` içindedir. Giriş henüz çalışmıyor.

- **Büşra:** Global Fund değişikliğini danışmana sorar, teslim gününü teyit eder.
- **Ravza:** İlk 10 test talebini doğru cevaplarıyla yazar.

**Sıradaki iş (yeni sohbet):** Ekranların görünümü. Esas dosya `SITE_TASARIM.md`, görüntüler `docs/ekran/`, kod `tedariq/web/arayuz/`. Hesaplar ve sunucu adresleri değişmez.

**Tasarım:** Görünüm ayrı bir araçta yaptırılacak (`SITE_TASARIM.md`), sonra çalışan siteye bağlanacak.

**Verilen kararlar (Büşra, 13.12.2026)**
- Karşılaştırmada son 3 yılın siparişleri ve bu dönemin ortanca fiyatı kullanılır. Yeterli sipariş yoksa bütün kayıtlar uyarıyla kullanılır. 3 yılla 57, 2 yılla 43 ürün karşılaştırılabiliyor; bütün kayıtlarla 104.
- En geç teslim tarihi isteğe bağlıdır.
- Benzer firma adları birleştirilmez.
- Gecikme riski için lojistik regresyon kullanılır.

**Karar bekleyenler**
- `Urun.birim` değerlerine `adet` eklendi; Ravza onaylayacak.
- Puan formülü ne olacak? Tasarım dosyasındaki formül geçicidir.
- Planlanan tarihten kaç gün sonrası "geç" sayılacak?
