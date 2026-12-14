# 3. Web sunucusu

**Ne yapar?** Ekrandan gelen isteği alır, ilgili parçayı çağırır ve cevabı geri verir. Kendisi hesap yapmaz. Yalnızca bu bilgisayardan açılır (`127.0.0.1`).

| Adres | İşi |
|---|---|
| `GET /api/urunler` | Ürün listesi ve sipariş sayısı |
| `GET, PUT, DELETE /api/stok` | Stok listesi |
| `POST /api/oneri` | İhtiyaç, sıralama, gerekçe, uyarılar, dayanak siparişler |
| `GET /api/siparisler` | Bir firmanın bütün siparişleri |
| `POST /api/yorumla` | Cümleyi yorumlar (`tedariq/dil`) |
| `GET /api/stok/sablon` | Boş Excel şablonu |
| `POST /api/stok/dosya` | Yüklenen dosyayı okur, kaydetmeden gösterir |
| `PUT /api/stok/toplu` | Onaylanan satırları kaydeder |
| `GET /api/alim-listesi` | Stoğu azalan ürünler ve hazır öneriler |
| `POST /api/karar` | Onay, başka firma ya da ret kaydı |
| `GET /api/kararlar`, `/api/kararlar/{no}` | Verilen kararlar ve o günkü karşılaştırma |
| `GET /api/gecmis-analizi` | Daha ucuz firma kayıtlıyken verilen siparişler |
| `GET, PUT /api/ayar` | Teslim ülkesi |
| `GET /api/veriler`, `PUT /api/veriler/secim` | Yüklü veriler ve hangisinin açık olduğu |
| `GET /api/veriler/sablon` | Boş sipariş şablonu |
| `POST /api/veriler/dosya`, `/sutunlar`, `/onizle`, `/kaydet` | Şirket verisini yükleme adımları |

**Dosyalar:** `sunucu.py` adresler, `istekler.py` gelen bilginin tanımı, `oneri.py` öneri cevabının hazırlanması, `stok.py` stok ve Excel, `alim.py` alım listesi, kararlar ve geçmiş analizi, `risk.py` gecikme riski, `veriler.py` şirket verisi yükleme.

**Küçük örnek:** Miktar yazılmadan öneri istenirse cevap `Ne kadar gerekiyor?` olur ve hiçbir firma önerilmez. Kutudaki adet bilinmiyorsa `Kutuda kaç tablet var?` diye sorulur.

**Neden böyle?** Eksik bilgiyi tahmin etmek yanlış miktarda alıma yol açar. Sormak daha güvenlidir.

**Hoca ne sorabilir?**
- *Sistem sipariş gönderebilir mi?* Hayır. Böyle bir adres yoktur ve bunu denetleyen bir test vardır.
- *Gösterilen kayıtlar gerçek mi?* Her kayıt numarasının veritabanında bulunduğu testle denetlenir.
- *Cümleyle talep yoksa site çalışır mı?* Evet, form kullanılır.
- *Tek firmada ne olur?* Firmanın kayıtları gösterilir ama "öneriyoruz" denmez.
