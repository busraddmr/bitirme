# TedarIQ: Site Tasarım Dosyası

Bu dosya, sitenin ekranlarını tasarlayacak yapay zekâ aracı içindir. İstenen şey **tıklanabilir bir ekran taslağıdır**: şirketlere tanıtım yapan bir açılış sayfası, demo girişi ve uygulamanın yedi ekranı. Sunucu, veritabanı, gerçek üyelik ve gerçek dosya işleme istenmiyor.

## 1. Ürün

TedarIQ, şirketlerin satın alma sorumlusuna karar vermede yardım eden bir web uygulamasıdır. Şirket geçmiş sipariş listesini yükler, ihtiyacını tek cümleyle yazar. TedarIQ ne kadar alınması gerektiğini hesaplar, daha önce çalışılan tedarikçileri kıyaslar, birini önerir ve nedenini gösterir.

Cevapladığı tek soru: **"Bunu kimden almalıyım, neden?"**

**Kullanıcı:** Satın alma sorumlusu. Masaüstünde çalışır, Excel'e alışıktır, teknik değildir. Önerinin arkasındaki kayıtları görmeden karar vermez.

**Değişmeyen kurallar**

1. Sistem sipariş oluşturmaz ve göndermez. Son kararı insan verir, onay yalnızca kararı kaydeder.
2. Her sayının hangi kayıtlardan geldiği görülebilir.
3. Sistem emin değilse tahmin etmez, bunu açıkça söyler.
4. Ürün tek bir sektöre ait değildir. Örnekte ilaç geçse de arayüzde hastane ya da ilaç görselleri kullanılmaz.

## 2. Teknik istekler

- Sade HTML, CSS ve JavaScript kullan. Çerçeve (React vb.) kullanma; ekranlar sonra Python'a bağlanacak.
- Renk, yazı ve boşluk değerlerini CSS değişkeni olarak tanımla.
- Tüm metinler Türkçe olsun. `ı, İ, ş, ğ, ç, ö, ü` harfleri doğru görünsün.
- Sayı biçimi `47.400,00`, tarih biçimi `23.03.2026`.
- 1440 px bilgisayar ekranı için tasarla. Telefon görünümü istenmiyor.
- Düğmeler, ağırlık ayarı ve ekran geçişleri çalışsın. Veri sayfanın içinde sabit durabilir.

## 3. Görünüm

**His:** Sakin, güvenilir, düzenli. Şirkete satılan ciddi bir yazılım gibi görünmeli.

- **Açılış sayfası** daha iddialı olabilir: büyük başlık, geniş boşluk, öne çıkan ürün ekranı.
- **Uygulama ekranları** daha sade ve sıkı olur; en belirgin şey öneri ve gerekçesidir.
- İkisi aynı ürün gibi durmalıdır: aynı renk, yazı tipi ve düğmeler.

Şu anki çalışan sürümün görüntüsü (`talep_oneri_1440.png`) yalnızca içeriği göstermek içindir, görünümü örnek alınmaz. Aşağıdaki değerler başlangıçtır; okunurluğu koruyan daha iyi bir renk ve yazı tipi önerisi varsa gerekçesiyle sunulabilir.

| Öğe | Karar |
|---|---|
| Zemin | Beyaz `#FFFFFF`, ikinci yüzey `#F5F7F7` |
| Ana metin | `#14201F` |
| İkincil metin | `#55625F` |
| Çizgiler | `#DDE3E1` |
| Vurgu (ana düğme, seçili öğe) | Koyu petrol `#0F5C57` |
| Uyarı | Metin `#8A4B00`, zemin `#FFF4E2` |
| Hata | Metin `#A32A22`, zemin `#FDEDEB` |
| Yazı tipi | IBM Plex Sans; tablo rakamları eşit genişlikte |
| Yazı boyutu | Gövde 16 px, tablo 15 px, sayfa başlığı 28 px |
| Köşe | 6 px |
| Boşluk | 8 px'in katları |

**Yap**
- Bölümleri kutular yerine boşluk ve ince çizgilerle ayır.
- Tabloda metni sola, sayıyı sağa hizala.
- Her ekranda yalnızca bir ana düğme olsun.
- Durumu renk yanında yazıyla da belirt.
- Düğme, alan ve bağlantıların üzerine gelme, klavye odağı ve devre dışı görünümlerini tasarla.

**Yapma**
- Mor-mavi renk geçişi, cam efekti, parlayan gölge, emoji, robot ya da yıldız simgesi kullanma.
- Her bilgiyi ayrı karta koyma.
- Müşteri yorumu, müşteri logosu ya da fiyat sayfası ekleme.
- Bu dosyada olmayan sayı, özellik ya da başarı oranı uydurma.

## 4. Genel düzen

Bu bölüm uygulama ekranları (1–7) içindir. Üstte ince bir çubuk: solda `TedarIQ` yazısı, yanında altı bağlantı: **Alım listesi**, **Yeni talep**, **Stok**, **Geçmiş alımlar**, **Kararlar**, **Veriler**. Sağda yüklü veri: `Örnek veri · 41.688 sipariş`.

Yan menü, bildirim simgesi ve profil resmi yok.

Akış: `Açılış → Demoya giriş → Alım listesi → Öneri → Kararlar`. Demoda veri yüklüdür, uygulama **Alım listesi** ekranıyla açılır; kullanıcı bir şey yazmadan hazır önerileri görür. **Veriler** ekranına üst çubuktan gidilir.

## 5. Ekranlar

### Ekran 0: Açılış sayfası

**Amaç:** Siteye ilk kez gelen bir şirket çalışanı TedarIQ'nun ne yaptığını bir dakikada anlar ve demoyu açar.

**Örnek alınan düzen:** lio.ai gibi kurumsal satın alma yazılımlarının açılış sayfası. Yalnızca bölüm düzeni örnek alınır; metin, görsel, logo ve renk kopyalanmaz.

Bu sayfada 4. bölümdeki uygulama çubuğu yoktur. Kendi üst çubuğu vardır: solda `TedarIQ`, ortada `Nasıl çalışır?`, `Kimler için?`, `Sorular` (sayfa içi bağlantılar), sağda `Giriş yap` ve ana düğme `Demoyu aç`.

Yukarıdan aşağıya bölümler:

1. **Giriş alanı**
   - Başlık: `Kimden almalısınız, neden?`
   - Alt metin: `TedarIQ geçmiş siparişlerinizi inceler, tedarikçilerinizi karşılaştırır ve önerisinin nedenini gösterir. Kararı siz verirsiniz.`
   - Ana düğme `Demoyu aç`, ikinci bağlantı `Nasıl çalışır?`
   - Yanında ya da altında **gerçek ürün ekranı:** Ekran 3'teki öneri ve karşılaştırma tablosunun sade hali. Stok fotoğrafı ya da soyut çizim kullanılmaz.
2. **Nasıl çalışır?** Üç adım; her adımda ilgili ekrandan küçük bir parça gösterilir.
   - `İhtiyacınızı yazın` · `Tek cümle yeter. Eksik bilgi varsa TedarIQ sorar.`
   - `Stoğunuz düşülür` · `1.000 kutu gerekiyor, 200 kutu var: 800 kutu alınmalı.`
   - `Tedarikçiler karşılaştırılır` · `Fiyat, teslim süresi ve zamanında teslim. Hangisinin önemli olduğunu siz seçersiniz.`
3. **Neden güvenebilirsiniz?**
   - `Her sayının kaynağı görünür.` Önerinin dayandığı siparişler listelenir.
   - `Emin değilse tahmin etmez.` Ürünü bulamazsa bunu söyler.
   - `Sipariş göndermez.` Son kararı insan verir.
4. **Kimler için?** Başlık: `Farklı şirketler, aynı yöntem`. Şirketin nasıl alım yaptığına göre üç satır:

| Nasıl alıyorsunuz? | Nasıl karşılaştırılır? |
|---|---|
| Kutuyla alıyorsunuz, içindeki adet yazıyor | Adet başına fiyatla |
| Kilo, litre ya da adetle alıyorsunuz | Aynı birimin fiyatıyla |
| Kutudaki adet yazmıyor | Yalnızca aynı kutular; adet tahmin edilmez |

   Altında: `Şu ana kadar sağlık alımı kayıtlarıyla denendi.` Bu cümle kaldırılmaz.
5. **Sorular** (açılır liste)
   - `TedarIQ benim yerime sipariş verir mi?` → `Hayır. Öneriyi gösterir, kararınızı kaydeder. Siparişi siz verirsiniz.`
   - `Öneri neye göre yapılıyor?` → `Son 3 yıldaki siparişlerinizin fiyatına, teslim süresine ve zamanında teslim oranına göre.`
   - `Demoda hangi veri var?` → `Herkese açık gerçek satın alma kayıtları. Firma adları değiştirildi.`
6. **Kapanış:** `Örnek veriyle kendiniz deneyin.` ve `Demoyu aç` düğmesi.
7. **Alt bilgi:** `TedarIQ · İstanbul Sabahattin Zaim Üniversitesi bitirme projesi`

**Bu sayfada olmayacaklar:** müşteri logosu, müşteri yorumu, "x şirket kullanıyor", tasarruf yüzdesi, fiyat tablosu, telefon numarası. Gerçek müşteri yoktur; varmış gibi gösterilmez.

### Ekran 0b: Demoya giriş

**Amaç:** Kullanıcı bir şirket seçip uygulamaya girer. `Demoyu aç` ve `Giriş yap` buraya gelir.

1. Başlık: `Demoya girin`. Altında: `Şirketinizin verisi yerine örnek veriyle deneyebilirsiniz.`
2. Şirket seçimi: `Örnek sağlık kurumu`, altında `41.688 sipariş · 310 ürün · 76 tedarikçi`. Seçili gelir.
3. Ana düğme: `Demoya gir` → Ekran 6 (Alım listesi) açılır.
4. Altta ikincil yazı: `Şirket hesabıyla giriş bu sürümde kapalı.`

- E-posta, şifre ya da telefon istenmez.
- Tasarım ileride birden çok şirket listelenebilecek biçimde kurulur, ama uydurma şirket eklenmez.
- Demoya girince üst çubukta veri bilgisinin yanında `Demodan çık` bağlantısı görünür; açılış sayfasına döndürür.

### Ekran 1: Veriler

**Amaç:** Şirket kendi Excel'ini yükler ve eksiklerini görür.

1. Başlık: `Şirket verisini yükleyin`. Altında: `ERP'nizden aldığınız Excel ya da CSV dosyasını seçin.`
2. Dosya bırakma alanı, `Dosya seç` düğmesi ve `Örnek şablonu indir` bağlantısı.
3. Yükleme sonrası **sütun eşleştirme** tablosu: `Dosyanızdaki sütun` / `TedarIQ'daki karşılığı` (açılır liste) / `Durum`.

| Dosyanızdaki sütun | TedarIQ'daki karşılığı | Durum |
|---|---|---|
| Malzeme Adı | Ürün | Eşleşti |
| Cari Adı | Tedarikçi | Kontrol edin |
| Br. Fiyat | Birim fiyat | Eşleşti |
| Sipariş Tar. | Sipariş tarihi | Eşleşti |
| Termin | Planlanan teslim | Kontrol edin |
| (bulunamadı) | Gerçekleşen teslim | Eksik |

4. Eksik bilgi uyarısı: `Devam etmek için gerekli: Gerçekleşen teslim.` (14.12.2026: ilk sürümde teslim tarihleri zorunludur; yalnız fiyatla kıyas yapılmaz.)
5. Ana düğme: `Eşleştirmeyi onayla`
6. Yükleme bitince özet satırı: `41.688 sipariş · 310 ürün · 76 tedarikçi`

**Diğer durumlar:** henüz dosya yok; dosya okunuyor; dosya okunamadı (`Bu dosyayı açamadık. Excel ya da CSV dosyası yükleyin.`).

### Ekran 2: Yeni talep

**Amaç:** Kullanıcı ihtiyacını yazar, sistemin ne anladığını kontrol eder.

1. Başlık: `Neye ihtiyacınız var?`
2. Geniş yazı alanı. İçindeki örnek: `1.000 kutu dörtlü verem ilacı lazım, 1 Haziran 2027'ye kadar gelsin. Elimizde 200 kutu var.`
3. Ana düğme: `Talebi incele`
4. Aynı sayfada altta açılan **Anladıklarımız** bölümü. Her satır düzeltilebilir:

| Alan | Değer |
|---|---|
| Ürün | Etambutol + İzoniazid + Pirazinamid + Rifampisin, 672 tablet |
| Miktar | 1.000 kutu (kutuda 672 tablet) |
| Eldeki stok | 200 kutu |
| En geç teslim | 01.06.2027 |

5. Hesap satırı: `1.000 − 200 = 800 kutu satın alınmalı (537.600 tablet)`
6. Ana düğme artık `Tedarikçileri karşılaştır` olur.

**Diğer durumlar (hepsini tasarla)**

| Durum | Metin | Kullanıcı ne yapar? |
|---|---|---|
| Stok yazılmamış | `Elinizde kaç kutu var?` | Sayı girer |
| Tarih yazılmamış | `Ne zamana kadar gerekiyor? (isteğe bağlı)` | Tarih seçer ya da boş bırakır |
| Kutudaki adet bilinmiyor | `Kutuda kaç tablet var?` | Listeden seçer ya da yazar |
| Emin değil | `Hangisini kastettiniz?` ve en çok 3 ürün | Birini seçer ya da `Hiçbiri` der |
| Ürün yok | `Bu ürünü kayıtlarınızda bulamadık. Tahmin yürütmedik.` | Yazıyı düzeltir |
| Stok yeterli | `Elinizdeki 1.200 kutu bu ihtiyacı karşılıyor. Satın alma önermiyoruz.` | Yeni talebe döner |

### Ekran 3: Öneri (en önemli ekran)

**Amaç:** Kullanıcı kimi, neden seçeceğine karar verir.

**a) Talep özeti.** Üstte tek satır: ürün, `800 kutu`, `en geç 01.06.2027`, `Talebi düzenle` bağlantısı.

**b) Öneri.** Ekranın en güçlü bölümü:

> **Firma A'yı öneriyoruz**
> Ortanca fiyatı en düşük: 672 tabletlik kutu başına 59,25 $. Geçmişte en kısa sürede teslim eden firma: ortanca 136 gün. 18 siparişinin 9 tanesini zamanında teslim etmiş.

Altında not: `Geçmiş sonuçlar geleceği garanti etmez.`

İlk iki firmanın puan farkı 5'ten azsa şu uyarı da çıkar: `Puanlar birbirine yakın. Kararınızı vermeden önce güncel fiyatları sorun.`

**c) Karşılaştırma tablosu**

| Sıra | Tedarikçi | Ortanca fiyat | Son fiyat | Ortanca teslim | Zamanında teslim | Puan |
|---|---|---|---|---|---|---|
| 1 | Firma A | 59,25 $ | 63,60 $ (23.03.2026) | 136 gün | %50 (18 siparişin 9'u) | 100,0 |
| 2 | Firma D | 64,61 $ | 64,61 $ (07.09.2025) | 165 gün | %50 (6 siparişin 3'ü) | 91,3 |
| 3 | Firma B | 64,67 $ | 63,69 $ (08.06.2026) | 189 gün | %43 (127 siparişin 55'i) | 84,1 |
| 4 | Firma C | 66,04 $ | 66,04 $ (02.10.2025) | 261 gün | %40 (15 siparişin 6'sı) | 75,5 |

- Tablonun üstünde `Fiyatlar 672 tabletlik kutu başınadır. 14.12.2023 ve sonrasındaki siparişler kullanıldı.` yazar. Sıralama tablet başına fiyatla yapılır, böylece farklı kutu satan firmalar karşılaştırılabilir.

- Her sütunun en iyi değeri kalın yazılır.
- Firma B ve Firma C satırlarında uyarı: `Geçmişteki süreye göre 01.06.2027'ye yetişmeyebilir.`
- `Güncel fiyat gir` bağlantısıyla kullanıcı firmadan aldığı yeni fiyatı yazar, sıralama yenilenir.
- Satıra tıklanınca o firmanın siparişleri açılır.

**d) Ağırlıklar.** Başlık: `Sizin için hangisi daha önemli?` Üç kaydırıcı: Fiyat %40, Teslim süresi %30, Zamanında teslim %30. Toplam hep %100 kalır. Değişince tablo ve öneri metni hemen yenilenir. `Varsayılana dön` bağlantısı bulunur.

Taslakta kullanılacak geçici puan formülü:

```
fiyat puanı   = en düşük fiyat / firmanın fiyatı
süre puanı    = en kısa süre / firmanın süresi
teslim puanı  = firmanın zamanında teslim oranı / en yüksek oran
puan = 100 × (ağırlık_fiyat × fiyat + ağırlık_süre × süre + ağırlık_teslim × teslim)
```

Fiyat olarak ortanca fiyat kullanılır; kullanıcı güncel fiyat girdiyse o geçer. Hesapta yuvarlanmamış değerler kullanılır: oranlar 9/18, 3/6, 55/127, 6/15; Firma A'nın süresi 135,5 gün (ekranda 136).

Kontrol:
- Ağırlıklar %70, %10, %20 olunca puanlar: A 100,0 · D 92,4 · B 88,6 · C 84,0. Firma A her ölçütte en iyi olduğu için sıra değişmez, yalnızca puanlar değişir.
- %40, %30, %30 ağırlıkla Firma D için güncel fiyat 45,00 $ girilince Firma D 94,6 puanla birinci, Firma A 90,4 puanla ikinci olur.

**e) Dayandığı siparişler.** Başlık: `Firma A'nın son 5 siparişi`

| Kayıt no | Sipariş | Miktar | Fiyat | Planlanan teslim | Gerçekleşen teslim | Sonuç |
|---|---|---|---|---|---|---|
| 139794 | 23.03.2026 | 6.548 | 63,60 $ | 01.05.2026 | 27.08.2026 | 118 gün geç |
| 139232 | 23.03.2026 | 6.548 | 63,60 $ | 01.05.2026 | 06.08.2026 | 97 gün geç |
| 139162 | 23.03.2026 | 6.547 | 63,60 $ | 01.05.2026 | 05.08.2026 | 96 gün geç |
| 139649 | 02.10.2025 | 18.441 | 69,62 $ | 21.05.2026 | 06.05.2026 | 15 gün erken |
| 137272 | 18.06.2025 | 962 | 59,25 $ | 30.07.2025 | 30.07.2025 | Zamanında |

Altında bağlantı: `18 siparişin tümünü göster`

**Gecikme riski sütunu.** Tabloda Puan'dan önce durur: `Düşük`, `Orta` ya da `Yüksek`; altında küçük yazıyla `Artıran: planlanan süre, tutar` ve `Azaltan: firma`. Tablonun altında: `Risk, sıralamayı değiştirmez. 2023–2024 siparişleriyle yapılan sınamada düşük riskli denenlerin %44 kadarı, yüksek riskli denenlerin %75 kadarı gecikti.` Teslim ülkesi seçilmediyse sütun çıkmaz, `Gecikme riskini görmek için teslim ülkesini seçin.` yazar. Düzey kırmızı ya da yeşille değil yazıyla belirtilir.

**f) Karar.** Ana düğme `Firma A'yı onayla`. Yanında `Başka firma seç` ve `Reddet`. Başka firma seçilir ya da öneri reddedilirse kısa bir neden istenir. Düğmelerin altında: `Onay yalnızca kararınızı kaydeder, sipariş göndermez.`

Onaydan sonra: `Kararınız kaydedildi. Sipariş gönderilmedi.`

**Diğer durumlar**

| Durum | Metin |
|---|---|
| Az kayıt | `Bu firmanın yalnızca 3 siparişi var. Sonuca güvenimiz düşük.` |
| Tek firma | `Bu ürünü yalnızca bir firmadan almışsınız. Kıyaslama yapamıyoruz.` |
| Son 3 yılda sipariş az | `Son 3 yılda yeterli sipariş yok. Bütün kayıtlar kullanıldı; fiyatlar bugünü yansıtmayabilir.` |
| Teslim tarihi yok | `Teslim bilgisi olmadığı için yalnızca fiyata göre sıraladık.` |
| Geçmiş alım yok | `Bu ürün için geçmiş alım yok. Tedarikçi önermiyoruz.` |

### Ekran 4: Geçmiş kararlar

**Amaç:** Kullanıcı hangi öneride ne karar verildiğini görür.

Başlık: `Geçmiş kararlar`. Üstte arama ve durum süzgeci (`Tümü`, `Onaylandı`, `Başka firma seçildi`, `Reddedildi`).

Aşağıdaki satırlar yalnızca görünüm örneğidir:

| Tarih | Ürün | Miktar | Önerilen | Seçilen | Durum | Neden |
|---|---|---|---|---|---|---|
| 13.12.2026 | Dörtlü verem ilacı | 800 | Firma A | Firma A | Onaylandı | – |
| 12.12.2026 | Etambutol 400 mg | 300 | Firma A | Firma D | Başka firma seçildi | Güncel fiyatı daha iyi |
| 11.12.2026 | Artesunat 60 mg | 1.500 | Firma E | – | Reddedildi | Alım ertelendi |

Satıra tıklanınca o günkü öneri, ağırlıklar ve dayandığı siparişler **değiştirilemez** biçimde açılır. Kişi adı gösterilmez.

**Boş durum:** `Henüz karar vermediniz.` ve `Yeni talep oluştur` düğmesi.

### Ekran 5: Stok

**Amaç:** Kullanıcı stoğunu tutar, azalan ürünü görür.

1. Başlık: `Stok listesi`. Ana düğme: `Excel'den yükle`, ikinci düğme: `Tek ürün ekle`.
2. Tablo; stok ve en az miktar yerinde düzeltilebilir:

| Ürün | Stok | En az | Hedef | Durum |
|---|---|---|---|---|
| Dörtlü verem ilacı | 200 | 50 | 1.000 | Yeterli |
| Artesunat 60 mg | 8 | 10 | 100 | Stok azaldı · `Talep oluştur` |

- Stok en az miktara eşitse veya altındaysa `Stok azaldı` yazar; azalan ürünler üstte durur.
- `Talep oluştur`, Yeni talep ekranını bu ürünle açar. Kendiliğinden talep ya da sipariş oluşmaz.
- Yeni talep ekranında stok bu listeden gelir. Ürün listede yoksa `Elinizde kaç kutu var?` diye sorulur.

- **Hedef:** İsteğe bağlı. Stok azalınca bu miktara tamamlanır: `hedef − stok`.

**Excel'den yükleme:** Dosya seçilir, kaydetmeden önce satırlar gösterilir.

1. `Boş şablonu indir` bağlantısı ve dosya alanı (`.xlsx`, `.csv`)
2. Özet: `5 satır okundu, 4 satır hazır. 1 satır kaydedilmeyecek, nedeni yanında yazıyor.`
3. Önizleme tablosu: `Satır`, `Ürün`, `Stok`, `En az`, `Hedef`, `Birim`, `Durum` (`Eklenecek`, `Listede var, güncellenecek` ya da hata)
4. Bulunamayan üründe `Bu ürünü kayıtlarınızda bulamadık.` yazar ve satırın içinde ürün arama alanı açılır.
5. Ana düğme: `4 ürünü kaydet`, yanında `Vazgeç`

**Boş durum:** `Stok listeniz boş.`

### Ekran 6: Alım listesi (uygulamanın ilk ekranı)

**Amaç:** Kullanıcı hiçbir şey yazmadan bugün neye karar vermesi gerektiğini görür.

1. Başlık: `Alım listesi`. Altında: `2 ürün için kararınız bekleniyor.`
2. `Teslim ülkesi (gecikme riski için)` açılır listesi; bir kez seçilir.
3. Her ürün ince çizgiyle ayrılmış bir bölümdür, kart değildir:

> **Dörtlü verem ilacı**
> Stok 200 kutu, en az miktar 250 kutu. Hedef stok 1.000 kutu.
> 1.000 − 200 = 800 kutu satın alınmalı (537.600 tablet)
> **Firma A'yı öneriyoruz.** Ortanca fiyatı en düşük: 672 tabletlik kutu başına 59,25 $. 18 siparişinin 9 tanesini zamanında teslim etmiş.
> Gecikme riski: orta. Artıran: planlanan süre, tutar. Azaltan: ürün grubu, firma.
> `Karşılaştırmayı ve dayandığı siparişleri incele`
> `Firma A'yı onayla` · `Başka firma seç` · `Reddet`

4. `Başka firma seç` ve `Reddet` satırın içinde kısa bir neden alanı açar. Altta: `Onay yalnızca kararınızı kaydeder, sipariş göndermez.`
5. Karar verilen ürünler altta kapalı bir bölümde toplanır: `Karar verdiğiniz 1 ürün`.
6. En altta `Geçmiş alımlarda dikkat çekenler`: ilk 3 ürün ve `Tümünü incele` bağlantısı.

| Durum | Metin |
|---|---|
| Stok listesi boş | `Stok listeniz boş. Excel'den yükleyin, azalan ürünler burada önerisiyle çıksın.` |
| Azalan ürün yok | `Bekleyen alım yok. 5 ürün izleniyor.` |
| Hedef yazılmamış | `Hedef stok yazılmadığı için ne kadar alınacağını bilmiyoruz.` ve `Miktarı yaz ve karşılaştır` |
| Tek firma | `Firma önermiyoruz.` ve `Karşılaştıracak başka firma yok.` |
| Karardan sonra stok değişmiş | `13.12.2026 tarihli kararınız: Onaylandı (Firma A). Stok o günden sonra değişti.` |

### Ekran 7: Geçmiş alımlar

**Amaç:** Kullanıcı hangi alımlarda daha ucuz bir firma kayıtlı olduğunu görür ve kayda kadar inebilir.

1. Başlık: `Geçmiş alımlar`. Öne çıkan cümle: `Karşılaştırılabilen 3.202 siparişin 815 tanesinde daha ucuz bir firma kayıtlıydı. Toplam fiyat farkı 54.217.930 $.`
2. Yöntem, ikincil yazıyla: `14.12.2023 ve sonrasındaki 6.057 sipariş incelendi. Her sipariş, aynı ürünün önceki 180 gün içinde başka firmalardan alındığı fiyatla kıyaslandı.`
3. Kaldırılmayacak uyarı: `Bu fark kesin bir kayıp değildir. Aciliyet, ruhsat, firmanın stoğu ve kutu boyu gibi nedenler kayıtlarda yazmaz.`
4. Ürün tablosu; ilk 15 ürün, altında `45 ürünün tümünü göster`:

| Ürün | Sipariş | Bu siparişlerin tutarı | Fiyat farkı |
|---|---|---|---|
| Dolutegravir + Lamivudin + Tenofovir, 50+300+300 mg | 281 | 256.030.269 $ | 40.394.714 $ (tutarın %16 kadarı) |
| İzoniazid + Rifampisin, 75+150 mg | 59 | 17.255.633 $ | 3.127.262 $ (tutarın %18 kadarı) |
| Dörtlü verem ilacı | 46 | 13.084.279 $ | 2.125.081 $ (tutarın %16 kadarı) |

5. Ürüne tıklanınca alınan firma ve daha ucuz firma yan yana, teslim bilgileriyle gösterilir. Altında siparişler: kayıt no, tarih, ülke, miktar, ödenen, diğer firmanın fiyatı, fark.

"Zarar", "tasarruf" ya da "kaybettiniz" denmez; bu rakam açılış sayfasına başarı gibi yazılmaz.

## 6. Örnek veri hakkında

5. bölümdeki fiyat, süre ve sipariş bilgileri gerçek, herkese açık satın alma kayıtlarından hesaplandı. Yalnızca son 3 yılın siparişleri kullanıldı (14.12.2023 ve sonrası), firma adları Firma A, B, C, D olarak değiştirildi. Sütun eşleştirme, talep, stok ve geçmiş karar satırları anlatım için yazıldı.

## 7. Teslim kontrolü

- [ ] Açılış sayfası, demo girişi ve yedi ekran arasındaki geçişler çalışıyor.
- [ ] Açılış sayfasında uydurma müşteri, logo, yorum ya da başarı oranı yok.
- [ ] 2., 3. ve 6. ekrandaki tüm özel durumlar görülebiliyor.
- [ ] Ağırlık ya da güncel fiyat değişince puan, sıra ve öneri metni birlikte yenileniyor.
- [ ] Hiçbir yerde sipariş gönderen bir düğme yok.
- [ ] Türkçe harfler, tarih ve sayı biçimleri doğru.
- [ ] 1280 ve 1440 px genişlikte sayfa yana kaymıyor; geniş tablolar kendi içinde kayıyor.
- [ ] Klavyeyle kullanılabiliyor, yazı ile zemin arasındaki fark okunmaya yetiyor.

## 8. Araca yapıştırılacak istemler

Bu dosyayı ve `docs/ekran/` içindeki `liste_1440.png`, `talep_oneri_1440.png`, `analiz_1440.png` görüntülerini araca ekleyin, istemleri sırayla verin. Dosya eklenemiyorsa 1–4. bölümleri ve ilgili ekranın bölümünü yapıştırın.

**1. İstem**
> Ekteki tasarım dosyasını oku. Önce yalnızca Ekran 0'ı (Açılış sayfası) 1440 px masaüstü için tasarla. Görünüm için birbirinden belirgin biçimde farklı 3 seçenek sun. Metinleri dosyadan aynen al; müşteri, logo, yorum ya da başarı oranı uydurma.

**2. İstem** (beğendiğiniz seçeneği yazın)
> … numaralı görünümle devam et. Aynı görünümle Ekran 0b'yi (Demoya giriş) ve Ekran 3'ü (Öneri) 1440 px masaüstü için tasarla. Ekran 6'yı (Alım listesi) da ekle. Metinleri ve örnek verileri dosyadan aynen al. Dosyada olmayan özellik ya da sayı ekleme.

**3. İstem**
> Bu ekranın görünümünü koruyarak Ekran 2'yi (Yeni talep) tasarla. Tablodaki özel durumların hepsini de göster.

**4. İstem**
> Aynı görünümle Ekran 1'i (Veriler), Ekran 4'ü (Geçmiş kararlar), Ekran 5'i (Stok) ve Ekran 7'yi (Geçmiş alımlar) tasarla.

**5. İstem**
> Açılış sayfasını, demo girişini ve yedi ekranı birbirine bağla. Ağırlık kaydırıcılarını dosyadaki formülle çalıştır. Sonucu sade HTML, CSS ve JavaScript olarak ver, 7. bölümdeki listeyi tek tek kontrol et.
