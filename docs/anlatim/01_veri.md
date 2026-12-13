# 1. Veri

**Ne yapar?** Global Fund dosyasını okur, hatalı kayıtları çıkarır, her siparişi bir ürüne bağlar ve SQLite veritabanına yazar. Yeniden üretmek için: `python -m tedariq.veri.hazirla`

| Dosya | İşi |
|---|---|
| `temizle.py` | Okuma ve temizleme kuralları |
| `urunler.py` | Ürün tanımı, tablet başına fiyat, katalog |
| `depo.py` | Veritabanı; projedeki tek SQL dosyası |
| `hazirla.py` | Üçünü sırayla çalıştırır |

## Hangi kural kaç kayıt çıkardı?

Kurallar aşağıdaki sırayla uygulanır. Bir kayıt yalnızca takıldığı ilk kuralda sayılır.

| Kural | Çıkan sipariş |
|---|---|
| Dosyadaki sipariş | 99.346 |
| Kapsam dışı ürün grubu (tanı kiti, cibinlik, prezervatif vb.) | −24.260 |
| Eksik tarih | 0 |
| 2015 öncesi sipariş | −32.466 |
| Teslim tarihi siparişten önce | 0 |
| Plandan 365 günden fazla sapma | −166 |
| Miktar veya fiyat yok ya da sıfır | 0 |
| Kutudaki adet yok | 0 |
| Üretici belirsiz | 0 |
| Tekrar eden kayıt | −766 |
| **Kalan** | **41.688** |

Sıfır çıkan kurallar, dosyanın yeni sürümünde hatalı kayıt gelirse diye durur.

**Neden böyle?** Aynı ilaç 60'lık ve 30'luk kutuda satılabilir. Kutu fiyatları doğrudan karşılaştırılırsa büyük kutu pahalı görünür. Tablet başına fiyat bu sorunu giderir.

**Küçük örnek:** 60 tabletlik kutu 6 $, 30 tabletlik kutu 3 $ ise ikisinde de tablet 0,10 $ eder.

**Hoca ne sorabilir?**
- *Neden 2015?* Ekip kararıdır. Eski fiyat ve süreler bugünü iyi temsil etmez.
- *Bazı kutular neden ayrı?* Tablet fiyatı, ürünün en çok alınan kutusundan 3 kattan fazla farklıysa kayıttaki kutu bilgisine güvenilmez. 3 kat sınırı geçicidir.
- *Tekrar eden kayıt nasıl bulundu?* Sipariş numarası, ülke, ürün, firma, miktar, fiyat ve üç tarihin hepsi aynıysa.
- *Stok nerede?* Ayrı dosyada (`kullanici.db`). Siparişler yeniden hazırlanınca silinmez.
