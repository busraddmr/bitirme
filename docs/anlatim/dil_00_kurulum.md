# Dil parçası, Aşama 0: Kurulum ve katalog okuma

**Ne yapar?** `tedariq/dil/katalog.py`, `veri/katalog.csv` dosyasındaki 310 ürünü `Urun` nesnelerine çevirir. Eşleştirme ve servis ürün listesini buradan alır.

**Neden böyle?** Ürünleri oluşturmak veri tarafının (Büşra) işidir; dil parçası yalnızca okur. `Urun` tanımı `tedariq/ortak/modeller.py` içindedir ve iki tarafta aynıdır, böylece parçalar birleşince aynı veriyi konuşur. Dosya Excel'den geldiği için başında BOM bulunur; `utf-8-sig` ile okunur.

**Küçük örnek:** Katalogdaki `140a2e170a,Verem,Isoniazid,300mg | tab,tablet,,10;672;1000` satırı şu ürün olur: ad `Isoniazid`, doz `300mg | tab`, birim `tablet`, kutu boş, kutu adetleri `[10, 672, 1000]`.

**Hoca ne sorabilir?**
- *Kutu adetleri neden liste?* Tablet ürünlerinde aynı ilaç ve doz farklı kutularla alınmış; fiyat tablet başına karşılaştırıldığı için hepsi tek ürün sayılır. Liste, kullanıcıya "Kutuda kaç tablet var?" diye sorarken seçenek olarak kullanılır.
- *Veri neden GitHub'da yok?* Global Fund verisinin lisansı netleşmedi; netleşene kadar `veri/` klasörü depoya konmaz.
