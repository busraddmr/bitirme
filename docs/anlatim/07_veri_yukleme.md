# Şirket verisini yükleme

**Ne yapar?** Şirket, geçmiş siparişlerinin Excel ya da CSV dosyasını **Veriler** ekranından yükler. Bütün ekranlar o veriyle çalışır.

## Adımlar

1. Dosya ve sayfa seçilir.
2. Sütunlar eşleştirilir. Sistem tanıdıklarını önerir, emin olmadığına "Kontrol edin" yazar.
3. Önizleme açılır: kaç satır alınacak, hangi satır neden alınmayacak. Bu adımda **hiçbir şey kaydedilmez.**
4. Kullanıcı onaylayınca kaydedilir.

## Neden böyle?

- **Zorunlu alanlar eksikse ilerlenmez.** Birim ya da para birimi sütunu yoksa kullanıcı bütün dosya için bir kez seçer.
- **Tahmin edilmez, sorulur.** `03.04.2025` gün-ay mı ay-gün mü belli değilse sorulur. Sayılardaki nokta ve virgül için de aynıdır.
- **Karışık para birimi çevrilmez;** kullanıcı hangisinin alınacağını seçer.
- **Veriler karışmaz.** Örnek veri ile yüklenen verinin siparişleri, stoğu ve kararları ayrı dosyalardadır (`veri/sirket/`). İkisi de git'e girmez.
- **Yükleme yarıda kalırsa** eski veri bozulmaz. İkinci yükleme eskisinin yerine geçer, önce onay istenir.
- **Cümleyle talep:** Yüklenen veride yalnızca ürün kodu kesin "bulundu" sayılır. Benzer adlar kullanıcıya sorulur ("6204" yazana "6205" verilmez).

## Deneme dosyası

`ornek_sirket.xlsx`, **Global Fund kayıtlarından hazırlanmış deneme dosyasıdır; bir şirketin verisi değildir.** Yalnızca testte kullanılır, uygulama kodunda adı geçmez, git'e girmez. Stok sayfası sentetik olduğu için kullanılmaz.

Dosya SHA-256 özetiyle tanınır ve ekranda "Deneme verisi (gerçek şirket verisi değildir)" yazar. **Sınır:** Dosya Excel'de değiştirilip yeniden kaydedilirse özet değişir ve tanınmaz.

**Sonuç (14.12.2026):** 2.785 satırın hepsi alındı; 215 ürün, 99 tedarikçi. Dosyada birim sütunu olmadığı için "adet" seçildi. Son 3 yılda iki yeterli firması olan ürün çıkmadı; iki firmalı karşılaştırma örnek veriyle denendi.

## Hoca ne sorabilir?

- *Her şirkette çalışır mı?* Gerçek bir şirket dosyasıyla denenmedi. Gereken sütunlar varsa yüklenebilir; sonuçlar yalnızca Global Fund verisiyle sınandı.
- *Gecikme riski yeni veride doğru mu?* Sınanmadı, ekranda da yazar. 1.000 siparişten azında risk hiç gösterilmez.
