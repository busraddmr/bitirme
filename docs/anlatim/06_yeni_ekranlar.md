# Alım listesi, Excel yükleme, geçmiş alımlar ve gecikme riski

## Ne yapar?

1. **Excel yükleme:** Stok dosyası okunur, önce ekranda gösterilir, kullanıcı onaylayınca kaydedilir.
2. **Alım listesi:** Stok en az miktara inince ürün, hazır öneriyle listeye girer. Kullanıcı onaylar, başka firma seçer ya da reddeder.
3. **Geçmiş alımlar:** Son 3 yılın siparişlerini tarar; aynı ürün o günlerde başka firmadan daha ucuza alınmışsa gösterir.
4. **Gecikme riski:** Her firma için düşük, orta ya da yüksek risk ve nedenleri yazılır.

## Neden böyle?

- **Hedef stok:** Net ihtiyaç = hedef − stok. Formül değişmedi; hedef, talebin yerine geçer. Hedef yazılmadıysa miktar tahmin edilmez.
- **Ürün eşleştirme:** Dosyadaki ürün yalnızca kod ya da tam adla eşleşir. Bulunamayan satırda ürünü kullanıcı seçer.
- **Karar sonrası:** Ürün listeden düşer. Stok değişirse yeniden sorulur.
- **Karar kaydı:** Öneri tarayıcıdan alınmaz, sunucuda yeniden hesaplanır. O günkü karşılaştırma kararla birlikte saklanır.

### Geçmiş alım kuralları (GEÇİCİ KARAR)

| Kural | Neden? |
|---|---|
| Yalnızca önceki 180 gün | Alım günü bilinemeyecek fiyat "kaçırılmış" sayılmaz |
| Diğer firmanın en az 2 siparişi | Tek fiyat rastlantı olabilir |
| Navlun bilgisi aynı | Navlun dahil ve hariç fiyat karşılaştırılamaz |
| Diğer sipariş en çok 3 kat büyük | Toptan fiyatla haksız kıyas yapılmaz |
| Fark %10'dan büyük | Küçük oynamalar bulgu değildir |
| 3 kattan pahalı olan sayılmaz | Büyük olasılıkla birim yazım hatasıdır |

**Sonuç (13.12.2026):** 6.057 siparişin 3.202 tanesi kıyaslanabildi. 815 tanesinde daha ucuz bir firma kayıtlıydı; fark toplam 54,2 milyon $. 21 şüpheli sipariş toplama katılmadı.

Bu fark **tasarruf ya da zarar değildir.** Aciliyet, ruhsat, firmanın o günkü stoğu ve kutu boyu kayıtlarda yazmaz.

### Gecikme riski

- Lojistik regresyon, bütün geçmiş siparişlerle eğitilir. Sıralamayı değiştirmez.
- Yeni talepte aracı kurum ve navlun bilinmez, modelden çıkarıldı. Ülke de çıkınca AUC 0,58–0,59'a düştüğü için teslim ülkesi kullanıcıya bir kez sorulur.
- Üç dönemde AUC 0,590 / 0,639 / 0,658. Bütün bilgilerle 0,615 / 0,658 / 0,670 idi. Orta düzeyde bir sonuçtur.
- Son dönemde "düşük" denenlerin %44'ü, "yüksek" denenlerin %75'i gecikti. Ekranda da yazar. **Düşük risk, gecikmez demek değildir.**
- 1.000 siparişten azında risk yazılmaz: 30 denemenin hiçbirinin yazı turanın altına düşmediği en küçük sayıdır. 20'den az siparişi olan firmada da yazılmaz.
- Teslim tarihi yazılmadıysa firmanın o üründe genelde söz verdiği süre kullanılır.

Ayrıntı: `06_risk_sonuc.md`, komut: `python -m tedariq.ml.site_deneyi`.

## Küçük örnek

Önceki 180 günde Ucuz firmaya 8 $ ve 10 $ ödenmiş, ortanca 9 $. Aynı ürün Pahalı firmadan 12 $'a 100 adet alınmış. Fark (12 − 9) × 100 = 300 $.

## Hoca ne sorabilir?

- *Neden zarar demiyorsunuz?* Nedeni kayıtta yazmıyor; ucuz firma o gün ürünü veremiyor olabilir.
- *Sistem kendiliğinden sipariş veriyor mu?* Hayır. Liste öneridir, onay yalnızca kaydedilir. Sipariş gönderen adres olmadığı testle denetlenir.
- *Risk neden sıralamaya girmiyor?* Sıralama sabit ve elle kontrol edilebilir kalsın diye. Modelin başarısı da orta düzeydedir.
