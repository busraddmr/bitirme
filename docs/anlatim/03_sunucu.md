# 3. Web sunucusu

**Ne yapar?** Ekrandan gelen isteği alır, ilgili parçayı çağırır ve cevabı geri verir. Kendisi hesap yapmaz. Yalnızca bu bilgisayardan açılır (`127.0.0.1`).

| Adres | İşi |
|---|---|
| `GET /api/urunler` | Ürün listesi ve sipariş sayısı |
| `GET, PUT, DELETE /api/stok` | Stok listesi |
| `POST /api/oneri` | İhtiyaç, sıralama, gerekçe, uyarılar, dayanak siparişler |
| `GET /api/siparisler` | Bir firmanın bütün siparişleri |
| `POST /api/yorumla` | Cümleyi yorumlar (Ravza'nın parçası eklenince) |

**Dosyalar:** `sunucu.py` adresler, `istekler.py` gelen bilginin tanımı, `oneri.py` öneri cevabının hazırlanması.

**Küçük örnek:** Miktar yazılmadan öneri istenirse cevap `Ne kadar gerekiyor?` olur ve hiçbir firma önerilmez. Kutudaki adet bilinmiyorsa `Kutuda kaç tablet var?` diye sorulur.

**Neden böyle?** Eksik bilgiyi tahmin etmek yanlış miktarda alıma yol açar. Sormak daha güvenlidir.

**Hoca ne sorabilir?**
- *Sistem sipariş gönderebilir mi?* Hayır. Böyle bir adres yoktur ve bunu denetleyen bir test vardır.
- *Gösterilen kayıtlar gerçek mi?* Her kayıt numarasının veritabanında bulunduğu testle denetlenir.
- *Cümleyle talep yoksa site çalışır mı?* Evet, form kullanılır.
- *Tek firmada ne olur?* Firmanın kayıtları gösterilir ama "öneriyoruz" denmez.
