# Dil parçası, Aşama 4: Servis

**Ne yapar?** `talebi_yorumla(metin, urunler, bugun)` dil parçasının web'e açılan tek kapısıdır. Cümleden bilgiyi çıkarır, ürünü katalogla eşleştirir ve tek bir `TalepYorumu` döndürür: içinde `talep` (ürün metni, miktar, birim, kutu içi adet, son tarih, eksikler, uyarılar) ve `eslesme` (bulundu / emin_degil / bulunamadi, adaylar, gerekçe) vardır.

**Neden böyle?** Web, karar ve dil parçaları birbirinden ayrı geliştiriliyor. Aralarında tek bir fonksiyon ve ortak veri tanımı (`tedariq/ortak/modeller.py`) olunca parçalar birleşirken kimse ötekinin içini bilmek zorunda kalmaz.
- Stok bu fonksiyona verilmez; cümlede "elimizde 200 var" yazsa bile 200 talep sayılmaz. Stok, stok listesinden gelir.
- Ürün bulunamadıysa veya emin değilse ürün seçilmez; kullanıcı adaylardan seçer.
- Boş veya anlamsız metin hata vermez; eksikler bildirilir.
- Dil modeli tanımlı değilse kural sürümü kullanılır ve bu, uyarılarda yazılır.

**Küçük örnek:**
```
python -m tedariq.dil.servis "1.000 kutu izoniazid 300 mg lazım" --bugun 2026-12-13
Ürün metni : izoniazid 300 mg
Miktar     : 1000 kutu
Eksik      : son_tarih
Eşleşme    : bulundu (Isoniazid 300mg | tab ...)
```
Kutuyu tablete çevirmek ve "Kutuda kaç tablet var?" diye sormak karar ve web parçalarının işidir; dil parçası miktarı cümledeki haliyle verir.

**Hoca ne sorabilir?**
- *İki ürün yazılırsa ne olur?* Eşleşme `emin_degil`, aday listesi boş, uyarı: "Her ürün için ayrı talep girin."
- *Ürün bulunamazsa miktar kaybolur mu?* Hayır; talep bilgileri ayrı tutulur, kullanıcı ürünü listeden seçip devam edebilir.
