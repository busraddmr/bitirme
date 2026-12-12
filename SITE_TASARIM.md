# TedarIQ: Site Tasarım Dosyası

Bu dosya, sitenin ekranlarını tasarlayacak yapay zekâ aracı içindir. İstenen şey **tıklanabilir bir ekran taslağıdır**. Sunucu, veritabanı, üyelik ve gerçek dosya işleme istenmiyor.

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
- Önce 1440 px masaüstü için tasarla. 390 px telefonda da sayfa yana kaymadan kullanılabilsin.
- Düğmeler, ağırlık ayarı ve ekran geçişleri çalışsın. Veri sayfanın içinde sabit durabilir.

## 3. Görünüm

**His:** Sakin, güvenilir, düzenli. İyi hazırlanmış bir çalışma belgesi gibi. Ekranda en belirgin şey öneri ve gerekçesi olsun.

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
- Tanıtım sayfası, slogan, müşteri yorumu ya da fiyat sayfası ekleme.
- Bu dosyada olmayan sayı, özellik ya da başarı oranı uydurma.

## 4. Genel düzen

Üstte ince bir çubuk: solda `TedarIQ` yazısı, yanında dört bağlantı: **Yeni talep**, **Stok**, **Geçmiş kararlar**, **Veriler**. Sağda yüklü veri: `Örnek veri · 41.688 sipariş`.

Yan menü, bildirim simgesi ve profil resmi yok.

Akış: `Veriler → Yeni talep → Öneri → Geçmiş kararlar`. Veri yüklüyse uygulama **Yeni talep** ekranıyla açılır.

## 5. Ekranlar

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

4. Eksik bilgi uyarısı: `Gerçekleşen teslim tarihi yok. Tedarikçileri yalnızca fiyata göre kıyaslayabiliriz.`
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
| Tarih yazılmamış | `Ne zamana kadar gerekiyor?` | Tarih seçer |
| Kutudaki adet bilinmiyor | `Kutuda kaç tablet var?` | Listeden seçer ya da yazar |
| Emin değil | `Hangisini kastettiniz?` ve en çok 3 ürün | Birini seçer ya da `Hiçbiri` der |
| Ürün yok | `Bu ürünü kayıtlarınızda bulamadık. Tahmin yürütmedik.` | Yazıyı düzeltir |
| Stok yeterli | `Elinizdeki 1.200 kutu bu ihtiyacı karşılıyor. Satın alma önermiyoruz.` | Yeni talebe döner |

### Ekran 3: Öneri (en önemli ekran)

**Amaç:** Kullanıcı kimi, neden seçeceğine karar verir.

**a) Talep özeti.** Üstte tek satır: ürün, `800 kutu`, `en geç 01.06.2027`, `Talebi düzenle` bağlantısı.

**b) Öneri.** Ekranın en güçlü bölümü:

> **Firma A'yı öneriyoruz**
> Geçmişte en kısa sürede teslim eden firma. Fiyatı en ucuz firmadan 672 tabletlik kutu başına 6,37 dolar fazla. 53 siparişinin 23 tanesini zamanında teslim etmiş.

Altında uyarı: `Puanlar birbirine yakın. Kararınızı vermeden önce güncel fiyatları sorun.`

**c) Karşılaştırma tablosu**

| Sıra | Tedarikçi | Ortanca fiyat | Son fiyat | Ortanca teslim | Zamanında teslim | Puan |
|---|---|---|---|---|---|---|
| 1 | Firma A | 59,25 $ | 63,60 $ (23.03.2026) | 152 gün | %43 (53 siparişin 23'ü) | 91,7 |
| 2 | Firma D | 64,61 $ | 64,61 $ (07.09.2025) | 165 gün | %50 (6 siparişin 3'ü) | 90,4 |
| 3 | Firma C | 52,88 $ | 66,04 $ (02.10.2025) | 208 gün | %47 (90 siparişin 42'si) | 89,9 |
| 4 | Firma B | 62,56 $ | 63,69 $ (08.06.2026) | 165 gün | %46 (338 siparişin 157'si) | 89,3 |

- Tablonun üstünde `Fiyatlar 672 tabletlik kutu başınadır.` yazar. Sıralama tablet başına fiyatla yapılır, böylece farklı kutu satan firmalar karşılaştırılabilir.

- Her sütunun en iyi değeri kalın yazılır.
- Firma C satırında uyarı: `Geçmişteki süreye göre 01.06.2027'ye yetişmeyebilir.`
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

Fiyat olarak ortanca fiyat kullanılır; kullanıcı güncel fiyat girdiyse o geçer. Hesapta yuvarlanmamış oranlar kullanılır (23/53, 3/6, 42/90, 157/338).

Kontrol: Ağırlıklar %70, %10, %20 olunca Firma C 96,0 puanla birinci olmalı.

**e) Dayandığı siparişler.** Başlık: `Firma A'nın son 5 siparişi`

| Kayıt no | Sipariş | Miktar | Fiyat | Planlanan teslim | Gerçekleşen teslim | Sonuç |
|---|---|---|---|---|---|---|
| 139794 | 23.03.2026 | 6.548 | 63,60 $ | 01.05.2026 | 27.08.2026 | 118 gün geç |
| 139232 | 23.03.2026 | 6.548 | 63,60 $ | 01.05.2026 | 06.08.2026 | 97 gün geç |
| 139162 | 23.03.2026 | 6.547 | 63,60 $ | 01.05.2026 | 05.08.2026 | 96 gün geç |
| 139649 | 02.10.2025 | 18.441 | 69,62 $ | 21.05.2026 | 06.05.2026 | 15 gün erken |
| 137272 | 18.06.2025 | 962 | 59,25 $ | 30.07.2025 | 30.07.2025 | Zamanında |

Altında bağlantı: `53 siparişin tümünü göster`

**f) Karar.** Ana düğme `Firma A'yı onayla`. Yanında `Başka firma seç` ve `Reddet`. Başka firma seçilir ya da öneri reddedilirse kısa bir neden istenir. Düğmelerin altında: `Onay yalnızca kararınızı kaydeder, sipariş göndermez.`

Onaydan sonra: `Kararınız kaydedildi. Sipariş gönderilmedi.`

**Diğer durumlar**

| Durum | Metin |
|---|---|
| Az kayıt | `Bu firmanın yalnızca 3 siparişi var. Sonuca güvenimiz düşük.` |
| Tek firma | `Bu ürünü yalnızca bir firmadan almışsınız. Kıyaslama yapamıyoruz.` |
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

1. Başlık: `Stok listesi`. Ana düğme: `Ürün ekle`.
2. Tablo; stok ve en az miktar yerinde düzeltilebilir:

| Ürün | Stok | En az | Durum |
|---|---|---|---|
| Dörtlü verem ilacı | 200 | 50 | Yeterli |
| Artesunat 60 mg | 8 | 10 | Stok azaldı · `Talep oluştur` |

- Stok en az miktara eşitse veya altındaysa `Stok azaldı` yazar; azalan ürünler üstte durur.
- `Talep oluştur`, Yeni talep ekranını bu ürünle açar. Kendiliğinden talep ya da sipariş oluşmaz.
- Yeni talep ekranında stok bu listeden gelir. Ürün listede yoksa `Elinizde kaç kutu var?` diye sorulur.

**Boş durum:** `Stok listeniz boş.` ve `Ürün ekle` düğmesi.

## 6. Örnek veri hakkında

5. bölümdeki fiyat, süre ve sipariş bilgileri gerçek, herkese açık satın alma kayıtlarından hesaplandı. Yalnızca 2019 ve sonrasındaki siparişler kullanıldı, firma adları Firma A, B, C, D olarak değiştirildi. Sütun eşleştirme, talep, stok ve geçmiş karar satırları anlatım için yazıldı.

## 7. Teslim kontrolü

- [ ] Beş ekran ve bölümler arası geçişler çalışıyor.
- [ ] 2. ve 3. ekrandaki tüm özel durumlar görülebiliyor.
- [ ] Ağırlık değişince puan, sıra ve öneri metni birlikte yenileniyor.
- [ ] Hiçbir yerde sipariş gönderen bir düğme yok.
- [ ] Türkçe harfler, tarih ve sayı biçimleri doğru.
- [ ] 390 px genişlikte sayfa yana kaymıyor; geniş tablolar kendi içinde kayıyor ya da satır düzenine geçiyor.
- [ ] Klavyeyle kullanılabiliyor, yazı ile zemin arasındaki fark okunmaya yetiyor.

## 8. Araca yapıştırılacak istemler

Bu dosyayı araca ekleyin, istemleri sırayla verin. Dosya eklenemiyorsa 1–4. bölümleri ve ilgili ekranın bölümünü yapıştırın.

**1. İstem**
> Ekteki tasarım dosyasını oku. Önce yalnızca Ekran 3'ü (Öneri) 1440 px masaüstü için tasarla. Renkleri, yazı tipini, metinleri ve örnek verileri dosyadan aynen al. Dosyada olmayan özellik ya da sayı ekleme.

**2. İstem**
> Bu ekranın görünümünü koruyarak Ekran 2'yi (Yeni talep) tasarla. Tablodaki beş özel durumu da göster.

**3. İstem**
> Aynı görünümle Ekran 1'i (Veriler), Ekran 4'ü (Geçmiş kararlar) ve Ekran 5'i (Stok) tasarla.

**4. İstem**
> Beş ekranı birbirine bağla. Ağırlık kaydırıcılarını dosyadaki formülle çalıştır. 390 px telefon görünümünü ekle. Sonucu sade HTML, CSS ve JavaScript olarak ver, 7. bölümdeki listeyi tek tek kontrol et.
