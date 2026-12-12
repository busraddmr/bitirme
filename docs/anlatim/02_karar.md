# 2. Karar

**Ne yapar?** Ne kadar alınacağını hesaplar, firmaları geçmiş siparişlerine göre sıralar, nedenini yazar ve uyarır. Dosya, veritabanı veya internet kullanmaz; yalnızca hesap yapar.

| Dosya | İşi |
|---|---|
| `ihtiyac.py` | Net ihtiyaç = talep − stok; kutuyu tablete çevirme |
| `karsilastir.py` | Firma özetleri, puan, sıralama |
| `aciklama.py` | Öneri cümleleri |
| `uyarilar.py` | Düşük stok, tek firma, eski sipariş, artan fiyat, geç kalma |

**Puan (geçici karar):**
`100 × (fiyat ağırlığı × en düşük fiyat / firmanın fiyatı + süre ağırlığı × en kısa süre / firmanın süresi + teslim ağırlığı × firmanın oranı / en yüksek oran)`

**Küçük örnek:** A firması 1 $ ve 20 gün, B firması 2 $ ve 10 gün. İkisi de hep zamanında teslim etmiş. Ağırlıklar 40/30/30.
- A = 40 + 15 + 30 = 85
- B = 20 + 30 + 30 = 80 → A öne geçer.

**Neden böyle?**
- Sabit kural olduğu için aynı girdi hep aynı sonucu verir ve her puan elle hesaplanabilir.
- Ortanca kullanılır; tek bir aşırı pahalı sipariş sonucu bozmaz.
- 5'ten az siparişi olan firma sıralanmaz, ayrı gösterilir.
- Kutudaki adet bilinmiyorsa tahmin edilmez, kullanıcıya sorulur.

**Elle doğrulama:** Dörtlü verem ilacı, 2019 ve sonrası. 40/30/30 ile Svizera 91,7 · Micro Labs 90,4 · Macleods 89,9 · Lupin 89,3. 70/10/20 ile Macleods 96,0 puanla birinci olur. Ağırlık değişince sıra da değişir.

**Hoca ne sorabilir?**
- *Neden yapay zekâ sıralamıyor?* Kullanıcı nedeni görüp hesabı denetleyebilsin diye.
- *Ağırlıklar nereden geldi?* Geçici başlangıç değerleridir, kullanıcı değiştirir.
- *En az stok hesaba girer mi?* Hayır, yalnızca uyarı verir.
- *Tek firma varsa?* Öneri yapılmaz, "Karşılaştıracak başka firma yok" denir.
