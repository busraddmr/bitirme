# Büşra günlüğü

## Aşama 0: Kurulum (13.12.2026) – bitti
- Python 3.12.10, `.venv`, `requirements.txt` paketleri kuruldu. Yerel git başlatıldı.
- `modeller.py`, `ORTAK.md` içindeki koddan aynen alındı.
- Test: 2 geçti.
- Not: Bilgisayarda git kimliği yoktu; yalnızca bu projede nötr kimlik kullanıldı (`TedarIQ ekibi`, `ekip@localhost`).

## Aşama 1: Veri – bitti
- 41.688 sipariş, 310 ürün, 76 üretici. Grup, tek üretici (175), karşılaştırılabilir (104) ve tablet/kapsül (174 ürün, 35.842 sipariş) sayıları tuttu.
- `veri/katalog.csv` yeniden üretildi, önceki dosyayla birebir aynı.
- Test: 27 geçti (asıl veriyle yapılan denetimler içinde).
- Görev dosyasında olmayan küçük `hazirla.py` eklendi; üç dosyayı sırayla çalıştırır.
- Veritabanına sipariş no, ülke, aracı ve navlun eklendi (ML deneyi için gerekli).
- Kökteki `veri_hazirla.py` kaldırıldı; git geçmişinde duruyor.

## Aşama 2: Karar – bitti
- `ihtiyac.py`, `karsilastir.py`, `aciklama.py`, `uyarilar.py`. Kökteki `hesap.py` kaldırıldı.
- Dörtlü verem ilacının iki kontrol sonucu (40/30/30 ve 70/10/20) tuttu.
- Test: toplam 56 geçti.
- **KARAR GEREKİYOR:** "Puanlar birbirine yakın" uyarısı ilk iki firma arasında 5 puandan az fark varken çıkıyor. Tasarımda sınır yazmıyordu, 5 geçicidir.

## Aşama 3: Web sunucusu – bitti
- Görevdeki dört adres çalışıyor. "Tümünü göster" bağlantısı için salt okunur `GET /api/siparisler` eklendi.
- Test: toplam 90 geçti.
- **KARAR GEREKİYOR:** Teslim tarihi boş bırakılabiliyor. Boşsa yalnızca "yetişmeyebilir" kontrolü yapılmıyor. Zorunlu olsun mu?
- **KARAR GEREKİYOR:** Tek firmada "öneriyoruz" denmiyor, yalnızca kayıtları gösteriliyor.

## Aşama 4: Ekranlar – bitti
- Stok ve Yeni talep ekranları Chrome'da baştan sona denendi: 1440 ve 390 px, görüntüler `docs/ekran/` içinde. Sayfa yana kaymıyor.
- `baslat.bat` çalıştırıldı, site 8000 kapısından açıldı.
- Denemeler geçici stok dosyasıyla yapıldı; gerçek stok listesi boş başlıyor.
- Cümle kutusu hazır, dil parçası gelene kadar gizli. Sahte cevaplarla denendi; bu gerçek bir başarı ölçümü değildir.
- IBM Plex Sans bilgisayarda kurulu değilse Segoe UI görünür; yazı tipi internetten yüklenmiyor.
- Tasarımdaki `Güncel fiyat gir` bu gecenin görev listesinde olmadığı için yapılmadı.
- **KARAR GEREKİYOR:** Ortanca fiyat eski fiyatlardan etkileniyor. Dörtlü verem ilacında Macleods ortanca 45,90 $ ile birinci öneriliyor, ama son fiyatı 66,04 $ ve dört firma içinde en pahalısı. Ekranda uyarı var. Son fiyat ya da yalnızca son 2–3 yılın ortancası düşünülebilir.
- **KARAR GEREKİYOR:** `Sandoz Pty Ltd` ve `Sandoz Pvt Ltd` gibi benzer adlar ayrı firma sayılıyor. Aynı firma oldukları doğrulanmadan birleştirilmedi.

## Aşama 5: Gecikme riski deneyi – bitti
- Üç dönemde dört yöntem sınandı. Lojistik regresyon AUC 0,615 / 0,658 / 0,670; gradyan artırma 0,617 / 0,697 / 0,693. Firmanın geçmiş oranı 0,50–0,52.
- Komut iki kez çalıştırıldı, sonuç dosyası birebir aynı çıktı. scikit-learn sürümü değişirse küçük farklar olabilir.
- Siteye bağlanmadı; önce ekran tasarımı onaylanacak.
- **KARAR GEREKİYOR:** Lojistik regresyon nedeni tam gösterilebildiği için öneriliyor. Gradyan artırma biraz daha iyi ama nedeni için ek yöntem gerekir.
- **KARAR GEREKİYOR:** Risk sınırları eğitimdeki siparişlerin üçte birlik dilimleridir, geçicidir.
- **KARAR GEREKİYOR:** "Yeterli kayıt yok" demek için en az sipariş sayısı henüz denenmedi.

## Sabah özeti
- Aşama 0–5 bitti. Son test: 96 geçti, 0 kaldı.
- Site: `baslat.bat` dosyasına çift tıkla. Kapatmak için açılan siyah pencereyi kapat.
- GitHub'a gönderim yapılmadı. Ham veri dosyası değişmedi.
- Çalışmayan: Cümleyle talep, Ravza'nın parçasını bekliyor.
- `PROJE.md` bölüm 9'daki durum cümlesi güncellendi; başka karar değiştirilmedi.
- Önce konuşulacak karar: ortanca fiyat mı, son fiyat mı (Aşama 4 notu).

## Sabah kararları (13.12.2026)
- Büşra'nın kararları: benzer firma adları birleştirilmeyecek, teslim tarihi isteğe bağlı kalacak, gecikme riskinde lojistik regresyon kullanılacak, karşılaştırma son 2–3 yılla yapılacak.
- Son 3 yıl uygulandı (`tedariq/karar/donem.py`). 3 yılla 57, 2 yılla 43 ürün karşılaştırılabiliyor. Dörtlü verem ilacında artık Svizera birinci, Macleods dördüncü.
- Son 3 yılda yeterli siparişi olmayan üründe bütün kayıtlar kullanılır ve ekranda uyarı çıkar.
- Test: 104 geçti. Öneri ekranı Chrome'da yeniden denendi.
- `SITE_TASARIM.md` içine açılış sayfası ve demo girişi eklendi; örnek sayılar son 3 yıla göre yenilendi.
- **KARAR GEREKİYOR:** Açılış sayfası ve demo girişi raporda yok. Ravza onaylamalı, danışmana bilgi verilmeli.

## Proje büyütme (13.12.2026) – bitti
- Büşra projeyi fazla basit buldu ve dört ekleme istedi: Excel'den stok yükleme, hazır alım listesi, geçmiş alım analizi, gecikme riskinin siteye bağlanması. Onay ve ret kaydı da eklendi.
- Site artık Alım listesi ile açılıyor. Anlatım: `docs/anlatim/06_yeni_ekranlar.md`.
- Test: 157 geçti. Bütün ekranlar Chrome'da geçici stok dosyasıyla denendi, görüntüler `docs/ekran/` içinde.
- Yeni paket: `openpyxl`. Excel dosyası okumak ve şablon üretmek için gerekli. `ORTAK.md` listesinde yok; Ravza da kurmalı (`pip install -r requirements.txt`).
- `web` artık `ml` parçasını da çağırıyor. `ORTAK.md` bölüm 1'deki bağımlılık yönüne eklenmeli. Ravza'nın dosyaları ve `modeller.py` değişmedi.
- **KARAR GEREKİYOR (Ravza):** Dört ekleme ve karar ekranı.
- **KARAR GEREKİYOR (danışmana bilgi):** Geçmiş alım analizi ve Excel'den stok yükleme raporda yok.
- **KARAR GEREKİYOR:** Geçmiş alım kuralları (180 gün, %10, 3 kat) ve risk için 1.000 sipariş sınırı geçicidir.
- Ekranda gerçek firma adları görünüyor. Açılış sayfasındaki "Firma adları değiştirildi" cümlesi için ya adlar gizlenmeli ya cümle değişmeli.
- GitHub'a gönderildi (`busraddmr/bitirme`, Büşra'nın isteğiyle). Eski projenin geçmişi korundu. `arsiv/` proje klasöründen `Desktop\tedariq-arsiv` içine taşındı.
- Tasarım yalnızca bilgisayar ekranı için yapılacak; telefon görünümü istenmiyor (Büşra).
- Ravza siteyi çalıştırmak için `veri/ham/` dosyasını Büşra'dan almalı; veri GitHub'da yoktur.

## Şirket verisi yükleme (14.12.2026) – bitti
- Yeni ekran: **Veriler**. Excel/CSV seçilir, sütunlar eşleştirilir, önizlenir, onaylanınca kaydedilir. Anlatım: `docs/anlatim/07_veri_yukleme.md`.
- Test: 382 geçti. Yükleme, cümleyle talep ve karşılaştırma Chrome'da geçici klasörle denendi.
- Deneme dosyası Global Fund kayıtlarından hazırlandı, şirket verisi değildir ve git'e girmez.
- **KARAR GEREKİYOR (Ravza):** `ortak/modeller.py` içinde `Urun.birim` değerlerine `adet` eklendi (`ORTAK.md` de güncellendi). Ravza kendi tarafında aynısını yapmalı.
- **KARAR GEREKİYOR (Ravza):** `tedariq/dil/` içinde üç değişiklik: ilaç dışı katalogda çökme düzeltildi; yüklenen veride yalnızca ürün kodu kesin sayılıyor; dil modeli açıkken tarihi önce kural hesaplıyor.
- **EKSİK:** Ekibin yazacağı 10 talep (`testler/dil/talepler_ekip.csv`). Bu dosya olmadan dil parçasının başarısı ölçülemez.
- **KARAR GEREKİYOR:** Gerçekleşen teslim tarihi zorunlu tutuldu; `SITE_TASARIM.md` yoksa yalnız fiyatla kıyaslanabileceğini yazıyordu.

## Bitirme I kapanışı (15.12.2026)
- Test: 382 geçti.
- Dil parçası 30 taleple ölçüldü; yukarıdaki "EKSİK: 10 talep" notu Bitirme I için kapandı. Yeni talepler İP1'de yazılacak.
- Rapor v3 oldu: 2. bölüm Ravza'nın metni, kaynakça bağlantılı. Eski raporlar `Desktop\tedariq-arsiv\rapor_eski_2026-12-14` içinde.
- Sunum dosyaları `sunum/` klasörüne taşındı. Eski yeşil tasarımın ekran görüntüleri arşive kaldırıldı, yenileri kondu.
- Açık kararlar `PROJE.md` bölüm 9'da toplandı.
