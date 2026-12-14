# 4. Ekranlar

**Ne yapar?** Altı ekran vardır: Alım listesi (ilk açılan), Yeni talep, Stok, Geçmiş alımlar, Kararlar ve Veriler. Bu dosya Stok ve Yeni talep ekranlarını anlatır; diğerleri `06_yeni_ekranlar.md` ve `07_veri_yukleme.md` içindedir. **Stok**ta ürün, stok ve en az miktar tutulur. **Yeni talep**te ürün ve miktar girilir; hesap, öneri, karşılaştırma ve dayanak siparişler görünür. Açmak için `baslat.bat` dosyasına çift tıklanır.

| Dosya | İşi |
|---|---|
| `uygulama.js` | Başlangıç ve ekran geçişi |
| `stok.js` | Stok ekranı |
| `talep.js` | Talep formu |
| `oneri.js`, `agirlik.js` | Sonuç ve ağırlık kaydırıcıları |
| `cumle.js` | Cümle kutusu; bulduklarını forma yazar |
| `liste.js`, `karar.js`, `kararlar.js` | Alım listesi, karar verme ve geçmiş kararlar |
| `stok_yukle.js` | Excel'den stok yükleme |
| `analiz.js` | Geçmiş alımlar |
| `veriler.js` | Şirket verisini yükleme |
| `risk.js`, `ulke.js` | Gecikme riski ve teslim ülkesi |
| `urun_secici.js`, `ortak.js` | Ürün arama ve ortak yardımcılar |

**Küçük örnek:** Stok listesinde 200 kutu (672 tabletlik) dörtlü verem ilacı var. 1.000 kutu istenince `1.000 − 200 = 800 kutu satın alınmalı (537.600 tablet)` yazar.

**Neden böyle?**
- Hesap ekranda yapılmaz, sunucudan gelir. Aynı sayı iki yerde farklı çıkmaz.
- Form değişince eski sonuç kapanır; eski öneri yeni talebe aitmiş gibi okunmaz.
- Önerilen firmanın uyarıları önerinin hemen altında da yazar.

**Nasıl denendi?** Chrome ile baştan sona denendi; cümleyle talep de birleştirmeden sonra Chrome'da denendi (14.12.2026). Tasarım bilgisayar ekranı içindir. Güncel görüntüler `docs/ekran/` içindedir.

**Hoca ne sorabilir?**
- *Bir yere tıklayınca sipariş gider mi?* Hayır, böyle bir düğme yok.
- *Düşük stokta kendiliğinden talep açılır mı?* Hayır. `Talep oluştur` yalnızca formu o ürünle açar.
