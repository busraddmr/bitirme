# Büşra'nın görevi: veri, karar, web ve ML deneyi

Önce `PROJE.md`, sonra `ORTAK.md`, sonra bu dosya okunur. Ekran yazıları ve renkleri `SITE_TASARIM.md` dosyasındadır.

## Claude'a yapıştırılacak başlangıç mesajı

> PROJE.md, ORTAK.md ve GOREV_BUSRA.md dosyalarını oku. Bu dosyalardaki tasarımı onaylıyorum. Aşama 0'dan başla, sırayla ilerle, her aşamada testleri çalıştır. Gece boyunca bana soru sorma; ORTAK.md 6. bölümdeki gece kurallarına uy. GitHub'a gönderme. Her aşamadan sonra GUNLUK_BUSRA.md dosyasını güncelle. Bitince ya da ilerleyemeyince sabah okuyacağım kısa bir özet yaz.

## Uyumadan önce

- [ ] Bilgisayar şarja takılı, **uyku modu kapalı**
- [ ] Diskte en az 5 GB boş yer var
- [ ] `veri/ham/global_fund_pqr_2026-12-12.csv` yerinde
- [ ] Başlangıç mesajı gönderildi, Aşama 0'ın bittiği görüldü (ilk izin soruları genelde burada çıkar)

## Aşama 0: Kurulum

- Python 3.12 ile proje içinde `.venv` kur, `requirements.txt` paketlerini yükle.
- Klasörde git yoksa yerel olarak başlat. `.gitignore`: `.venv/`, `/veri/`, `/arsiv/`, `*.db`, `*.zip`, `*.xlsx`, `.env`, `__pycache__/`. Baştaki `/` önemlidir: `veri/` yazılırsa `tedariq/veri/` içindeki kod da git dışında kalır.
- `ORTAK.md` 1. bölümdeki klasörleri ve 2. bölümdeki `modeller.py` dosyasını oluştur.

**Bitti sayılır:** `pytest` çalışıyor, `modeller.py` içe aktarılabiliyor.

## Aşama 1: Veri (`tedariq/veri/`)

| Dosya | İşi |
|---|---|
| `temizle.py` | Ham CSV'yi okur, temizler. Kökteki `veri_hazirla.py` içindeki okuma ve temizleme buraya taşınır. |
| `urunler.py` | Siparişi ürüne bağlar, tablet başına fiyatı bulur, kataloğu yazar. Kuralı aynı taslaktadır. |
| `depo.py` | SQLite okuma ve yazma: ürünler, siparişler, stok. SQL yalnızca burada bulunur. |

- Sipariş veritabanı: `veri/tedariq.db` (yeniden üretilebilir). Yarım kalmış eski dosya yeniden oluşturulur.
- Kullanıcının stok kayıtları ayrı dosyada: `veri/kullanici.db`. Veri yeniden hazırlanınca silinmez.
- Her temizleme kuralının kaç kayıt çıkardığı `docs/anlatim/01_veri.md` içine tablo olarak yazılır. Bu tablo raporda kullanılacak.

**Bitti sayılır:** 41.688 sipariş, 310 ürün, 76 üretici; HIV 20.496, verem 14.987, sıtma 6.205. Tek üreticili ürün 175, karşılaştırılabilir ürün 104. Tablet veya kapsül birimli ürün 174 (35.842 sipariş). `veri/katalog.csv` yeniden üretilince değişmiyor. Sayı tutmazsa kural değiştirilip sayı uydurulmaz, fark araştırılır.

## Aşama 2: Karar (`tedariq/karar/`)

Kökteki `hesap.py` şu dosyalara bölünür, sonra kökteki kopya kaldırılır:

| Dosya | İşi |
|---|---|
| `ihtiyac.py` | `net ihtiyaç = talep − stok`, en az 0; kutuyu tablete çevirme |
| `karsilastir.py` | Firma özetleri, puan, sıralama |
| `aciklama.py` | Öneri cümleleri; her sayı tablodan gelir |
| `uyarilar.py` | Aşağıdaki uyarılar |

**Puan (GEÇİCİ KARAR):** `SITE_TASARIM.md` içindeki formül, ortanca fiyatla. Ağırlıklar %40 fiyat, %30 süre, %30 zamanında teslim; kullanıcı değiştirir. Zamanında: gerçekleşen tarih ≤ planlanan tarih.

**Birim:** Talep ve stok, ürünün birimine (tablet, kapsül veya kutu) çevrilip hesaplanır. Sıralama birim fiyatla yapılır. Ekranda fiyat kullanıcının kutu boyuna çevrilir (`672 tabletlik kutu başına 59,25 $`); kullanıcı tabletle yazdıysa 1.000 tablet başına gösterilir. Sonuçta sipariş edilecek miktar hem tablet hem kutu olarak yazılır, kutu yukarı yuvarlanır. Firmanın sattığı kutu boyları tabloda görünür.

**Uyarılar:**
- Firma, kullanıcının istediği kutu boyunu geçmişte hiç satmamış
- Düşük stok: `stok ≤ en az miktar`
- Tek üretici: "Karşılaştıracak başka firma yok."
- Firmanın 5'ten az siparişi: sıralamaya girmez, ayrı gösterilir
- Son sipariş 2 yıldan eski
- Son fiyat, firmanın ortanca fiyatından %10'dan fazla yüksek (GEÇİCİ KARAR)
- İstenen tarihe geçmişteki süreye göre yetişmeyebilir
- Sabit not: "Geçmiş sonuçlar geleceği garanti etmez."

**Bitti sayılır:** şu testler geçiyor:
- Talep 100, stok 40 → 60. Talep 1.000, stok 1.200 → 0.
- Stok 10, en az 10 → uyarı var. Stok 11 → yok.
- 800 kutu × 672 = 537.600 tablet. Kutudaki adet bilinmiyorsa hata verir, tahmin etmez.
- Dörtlü verem ilacı (`kod = b29a32ee06`), yalnızca 2019 ve sonrası: 40/30/30 ile Svizera 91,7 · Micro Labs 90,4 · Macleods 89,9 · Lupin 89,3; 70/10/20 ile Macleods 96,0 birinci.
- Uygulama 2015 ve sonrasını kullanır; yukarıdaki 2019 süzgeci yalnızca kontrol testidir.
- Tek firma, hiç sipariş yok, sıfır ağırlık durumları çökmeden anlaşılır sonuç veriyor.
- Aynı girdi iki kez çalıştırılınca ihtiyaç, puan ve sıra aynı çıkıyor (rapor FOG2).

## Aşama 3: Web sunucusu (`tedariq/web/sunucu.py`)

FastAPI. Yalnızca bu bilgisayardan açılır (`127.0.0.1`). Sunucu hesap yapmaz, `karar` ve `veri` parçalarını çağırır.

| Adres | İşi |
|---|---|
| `GET /api/urunler` | Ürün listesi |
| `GET, PUT, DELETE /api/stok` | Stok listesi; miktar ve en az miktar negatif olamaz |
| `POST /api/oneri` | Ürün, miktar, tarih, ağırlık → ihtiyaç, sıralama, gerekçe, uyarılar, dayanak siparişler |
| `POST /api/yorumla` | `dil/servis.py` varsa cümleyi yorumlar; yoksa "henüz hazır değil" der |

**Bitti sayılır:** her adres için başarılı ve hatalı istek testi geçiyor. Miktar veya ürün eksikse öneri üretilmiyor, eksik bilgi söyleniyor (H2, H3). Öneride gösterilen her kayıt numarası veritabanında bulunuyor (H6). Sipariş oluşturan veya gönderen adres yok (H7). Ürün stok listesinde yoksa öneri eldeki miktarı istiyor. Kutudaki adet bilinmiyorsa `Kutuda kaç tablet var?` bilgisini istiyor.

## Aşama 4: Ekranlar (`tedariq/web/arayuz/`)

Sade HTML, CSS, JavaScript. `SITE_TASARIM.md` içindeki renk, yazı ve metinler kullanılır. Bu aşamada iki ekran vardır:

1. **Stok:** ürün ekle, düzelt, sil. Azalan ürün üstte ve `Talep oluştur` düğmeli. Liste boş başlar, örnek stok eklenmez.
2. **Yeni talep ve öneri:** ürün ara ve seç, miktar, birim (kutu veya tablet), kutudaki adet ve tarih gir. Altında hesap satırı, öneri, karşılaştırma tablosu, ağırlık ayarı, dayanak siparişler.

- Firma adları gerçek adlarıyla gösterilir. A/B/C yalnızca dış tasarım aracı içindi.
- Sipariş gönderen düğme yoktur. Karar kaydetme bu gece yapılmaz.
- Kullanıcıdan veya veriden gelen yazı ekrana güvenli basılır (`textContent`).
- `baslat.bat`: çift tıklayınca sunucuyu ve tarayıcıyı açar.

**Bitti sayılır:** iki ekran tarayıcıda açılıp denendi; 1440 ve 390 px ekran görüntüleri `docs/ekran/` içinde. Denenemediyse günlükte açıkça yazıyor.

## Aşama 5: Gecikme riski deneyi (`tedariq/ml/`)

Ekip ML'yi onayladı (13.12.2026). Bu aşama **deneydir**; sonuç görülüp ekran tasarımı onaylanınca siteye bağlanır. Önceki aşamalar bitmeden başlanmaz.

- **Soru:** Sipariş planlanan tarihten geç gelir mi?
- **Girdiler:** ürün, grup, firma, ülke, aracı kurum, navlun, miktar, tutar, sipariş ayı, planlanan süre. Gerçekleşen teslimden türeyen hiçbir bilgi girdi olamaz.
- **Ayırma:** zamana göre. Kesim tarihinden önce **teslim edilmiş** siparişlerle eğit, sonra **verilmiş** siparişlerle sına. Aynı sipariş numarası iki tarafta bulunamaz. Kesimler: 2021, 2022, 2023; her sınama 2 yıl.
- **Yöntemler:** her siparişe "gecikir" demek, firmanın geçmiş gecikme oranı, lojistik regresyon, gradyan artırma.
- **Açıklama:** Her tahminin yanında riski en çok artıran ve azaltan bilgiler verilir. Nedeni gösterilemeyen model seçilmez.
- **Ölçütler:** doğruluk, precision, recall, F1, AUC. Ayar yalnızca eğitim bölümünde yapılır.
- **Beklenti:** ilk denemede AUC 0,58–0,68 çıktı. 0,90 gibi bir sonuç çıkarsa sevinmeden önce veri sızıntısı aranır.

**Bitti sayılır:** tek komutla aynı sonuç yeniden üretiliyor; sonuç tablosu ve sade yorumu `docs/anlatim/05_ml.md` içinde.

## Sabah özetinde bulunacaklar

Biten aşamalar, testlerin gerçek sonucu, sitenin nasıl açılacağı, çalışmayanlar, `KARAR GEREKİYOR` maddeleri.
