# Dil parçası, Aşama 5: Ölçüm

**Durum (14.12.2026):** Ölçüm, doğru cevapları önceden belirlenmiş 30 taleple yapıldı (`testler/dil/talepler_yapayzeka.csv`). Sonuç aşağıdadır.

**Ne yapar?** `testler/dil/talepler_ekip.csv` dosyasındaki talepleri okur, sistemi çalıştırır ve doğru cevaplarla karşılaştırır. Tek komutla tablo üretir:

```
python -m tedariq.dil.olc
```

Ölçülenler:
- **Bilgi çıkarma** (ürün metni hariç): miktar, birim, son tarih için precision, recall, F1. Yanlış bir değer hem "fazla" (FP) hem "eksik" (FN) sayılır: yanlış bir şey söylenmiş, doğrusu söylenmemiştir. Boş bırakılan alan yalnızca "eksik" sayılır. Kural sürümü her zaman ölçülür. `.env` ile dil modeli açıksa o da ayrı tabloda ölçülür ve modelin cevaplayamayıp kurala düşen talep sayısı yazılır.
- **Eşleştirme**, üç yöntem aynı tabloda:
  - Doğru ürün oranı: "bulundu" denmiş ve kod doğru.
  - Doğru ürün ilk 3 adayda: kullanıcı listeden seçebilir mi?
  - "bulunamadi" başarısı: listede olmayan üründe gerçekten "bulamadım" dedi mi?
  - Yanlış ürüne "bulundu" deme sayısı: en zararlı hata, ayrıca sayılır.
  - Durum uyumu: bulundu / emin_degil / bulunamadi beklenenle aynı mı?
- Yanlış yapılan her talep, beklenen ve bulunan değerle listelenir.

**Neden böyle?** Geliştirme sırasında yazılan örnekler (testlerdeki cümleler) sistemi kuran kişinin bildiği örneklerdir; başarıyı olduğundan iyi gösterir. Bu yüzden başarı yalnızca ekibin ayrıca yazdığı taleplerle ölçülür. Claude bu dosyaya talep eklemez ve doğru cevapları değiştirmez.

**Talep dosyasının biçimi:** Sütunlar `id, metin, urun_kodu, miktar, birim, son_tarih, beklenen_durum, not`. `urun_kodu` `veri/katalog.csv` içinden alınır; birden fazla doğru cevap `;` ile ayrılır, listede yoksa boş kalır. `beklenen_durum`: `bulundu`, `emin_degil` ya da `bulunamadi`. "Bugün" 13.12.2026 sayılır. Başka bir dosya da ölçülebilir: `python -m tedariq.dil.olc dosya.csv`.

**Ölçümün geçerliliği için kurallar**
- Talepleri yapay zekâ yazdıysa dosya `talepler_ekip.csv` adıyla kaydedilmez ve raporda "ekip hazırladı" denmez.
- Sonuca bakılıp aynı taleplere göre kural veya eşik değiştirilmez. Akla gelen düzeltmeler günlüğe yazılır; sonra yeni taleplerle denenir.
- Eşikler (Aşama 2) ekip talepleri kullanılmadan seçildi.
- 10 talep küçük bir deneme sayısıdır; raporda kesin başarı gibi sunulmaz. PROJE.md'deki hedef 30–50 taleptir.
- Eşleştirme, kural sürümünün çıkardığı ürün metniyle yapılır; yani çıkarma hatası eşleştirmeye de yansır.

**Küçük örnek (programın sınanması, ölçüm DEĞİL):** Testte 4 cümlelik geçici bir dosya kullanıldı; birinde doğru cevap bilerek yanlış yazıldı. Program miktar için precision %75, recall %75 buldu ve yanlış talebi listeledi. Bu sayılar yalnızca programın doğru saydığını gösterir.

**Hoca ne sorabilir?**
- *Neden precision ve recall ayrı?* Precision "söylediği doğru mu?", recall "söylenmesi gerekeni söyledi mi?" sorusudur. Bilmediğini boş bırakan bir sistem yüksek precision, düşük recall alır; tahmin eden sistem tersini. Bu proje boş bırakmayı tercih eder.
- *Yanlış "bulundu" neden ayrı?* Kullanıcı sistemi onaylarsa yanlış ilaç için tedarikçi karşılaştırılır. "Emin değilim" demek bundan daha az zararlıdır.

## Sonuç

### Ölçüm: 30 etiketli talep (14.12.2026)

Talepleri, sistemin kurallarını görmeyen ayrı bir yapay zekâ aracı yalnızca katalogla yazdı; cevapları ekip kontrol etti. Raporda "ekip yazdı" denmez. Ölçümden önce 14. talepte "tane" birimi `adet` yapıldı ve dosya git'e kaydedildi. Sonuca bakılarak kural ya da cevap değiştirilmedi.

Komut: `python -m tedariq.dil.olc testler/dil/talepler_yapayzeka.csv`

| Bilgi çıkarma, toplam | Precision | Recall | F1 |
|---|---|---|---|
| Kural | %97 | %91 | %94 |
| Dil modeli (Groq, `openai/gpt-oss-120b`) | %96 | %94 | %95 |

| Eşleştirme | kelime | tfidf | sozluk |
|---|---|---|---|
| Doğru ürün kesin bulundu ("bulundu" beklenen 21 talep) | 9 | 11 | 11 |
| Doğru ürün ilk 3 adayda (26 talep) | 19 | 22 | 23 |
| "bulunamadi" başarısı (4 talep) | 4 | 4 | 4 |
| Yanlış ürüne "bulundu" | 0 | 0 | 0 |

- Program ilk satırı 26 üzerinden yazar (11/26, %42); bunların 5'i dozsuz olduğu için zaten "emin_degil" beklenir.
- **Kuralın hataları:** "önümüzdeki ayın 5'i", "1 ay içinde", birimsiz "yüz elli", "80 flakonluk ambalaj" (miktar sanıldı), "kutu bazında", "şişe olarak alınacak".
- **Eşleştirme:** 10 hatanın 7'sinde doğru ürün adaylarda; 1, 17 ve 28. taleplerde bulunamadı.
- Bu hatalar düzeltilirse aynı 30 taleple yeniden ölçüm geçersiz olur; yeni talep gerekir.

### İlk deneme: Claude'un yazdığı 10 talep (13.12.2026)

**Bu bir başarı ölçümü değildir.** Talepleri, sistemi yazan Claude yazdı (`testler/dil/talepler_claude.csv`; ölçümden önce git'e kaydedildi, sonra değiştirilmedi). Raporda "ekip hazırladı" denemez. Yine de sistemin gerçek cümlelerde nerede kırıldığını gösterdi.

| | kelime | tfidf | sozluk |
|---|---|---|---|
| Doğru ürün (bulundu + doğru kod) | 2/9 | 2/9 | 2/9 |
| Doğru ürün ilk 3 adayda | 3/9 | 5/9 | 4/9 |
| "bulunamadi" başarısı | 1/1 | 1/1 | 1/1 |
| Yanlış ürüne "bulundu" | 0 | 0 | 0 |

Bilgi çıkarma (kural): miktar ve birim precision %100, recall %78; son tarih 9/9 doğru.

**Yorum:** Sistem hiç yanlış ürüne "bulundu" demedi; tarihleri doğru buldu. Ama doğru ürünü bulma oranı çok düşük. Nedenler incelendi:
1. **Türkçe ek:** "600 mg'dan" yazımında "dan" eki ayrı kelime kalıyor ve ürün adına karışıyor (3, 6, 10. talepler).
2. **Fiiller ürün adına karışıyor:** Dolgu listesinde olmayan fiiller ("edelim", "gelmeli", "olsun") ürün adına giriyor. Puan en düşük kapsama göre hesaplandığı için tek bir fazla kelime puanı yarıya düşürüyor.
3. **Yanlış "birden fazla ürün":** Virgülden sonra fiil kalınca ("…, 2 hafta içinde gelmeli") ikinci ürün sanılıyor; ürün ve miktar boşaltılıyor (1, 2. talepler).

Bunlar kurallardaki genel eksikliklerdir; eşik ayarıyla ilgili değildir. Düzeltmeler bu 10 talebe bakılarak yapılırsa, aynı taleplerle yeniden ölçmek geçersiz olur; düzeltmeden sonraki ölçüm ekibin yazacağı yeni taleplerle yapılmalıdır.

### Düzeltme (13.12.2026)

Üç hata düzeltildi: kesme işaretli ek atılıyor; virgül artık ürün ayırıcı değil; katalogdaki hiçbir ada benzemeyen kelime ürün adı sayılmıyor (gerekçede gösteriliyor). Ayrıca miktara bağlı olmayan "tablet/kapsül" kelimesi artık biçim bilgisi olarak ürün metninde kalıyor.

Aynı 10 talep yalnızca hataların giderildiğini görmek için yeniden çalıştırıldı (sözlük: doğru ürün 6/9, ilk 3 adayda 9/9, yanlış "bulundu" 0). **Bu sayılar ölçüm değildir:** düzeltmeler bu taleplere bakılarak yapıldı. Geçerli ölçüm, ekibin yazacağı yeni taleplerle (`talepler_ekip.csv`) yapılacaktır.

### İkinci deneme: Claude'un yazdığı yeni 10 talep (13.12.2026, düzeltmeden sonra)

**Bu da başarı ölçümü değildir:** talepleri sistemi yazan ve hatalarını bilen Claude yazdı (`testler/dil/talepler_claude_2.csv`; ölçümden önce kaydedildi, değiştirilmedi). Raporda "ekip hazırladı" denemez.

| (sözlük yöntemi) | Sonuç |
|---|---|
| Doğru ürün (bulundu + doğru kod) | 6/9 (dozsuz 2 talepte "bulundu" beklenmediği için en çok 7/9 olabilir) |
| Doğru ürün ilk 3 adayda | 9/9 |
| "bulunamadi" başarısı | 1/1 |
| Yanlış ürüne "bulundu" | 0 |
| Bilgi çıkarma (miktar, birim, tarih) | 26/27; precision %100 |

Kalan iki hata (düzeltilmedi; bu taleplere bakılarak düzeltilirse aynı taleplerle ölçüm geçersiz olur):
1. "400 **miligramlık**": ekli "miligram" doz birimi sayılmıyor; doz bilinmediği için 100 mg ve 400 mg aday kalıyor (emin_degil).
2. "**ocağın 20'sine** kadar" tarih kalıbı tanınmıyor; son tarih boş kalıyor.

### İkinci düzeltme (13.12.2026)

İki hata düzeltildi: ekli doz birimi ("400 miligramlık") doz sayılıyor; "ocağın 20'sine", "mart 3'üne" gibi tarih kalıpları tanınıyor. İki setle yapılan kontrolde bilgi çıkarma 27/27, 2. sette sözlük yöntemiyle doğru ürün 7/9 (en yüksek olası değer). Bu sayılar da ölçüm değildir; düzeltmeler bu taleplere bakılarak yapıldı.

### Dil modeli denemesi (14.12.2026)

**Bu da başarı ölçümü değildir;** aynı iki Claude seti (10'ar talep) kullanıldı. Model: Groq, `openai/gpt-oss-120b`. Ekibin 10 talebi (`talepler_ekip.csv`) henüz yazılmadı.

| Bilgi çıkarma (miktar, birim, tarih) | 1. set | 2. set |
|---|---|---|
| Kural | 27/27 | 27/27 |
| Dil modeli | 25/27 | 26/27 |

- Kural bu taleplere bakılarak düzeltildi, bu yüzden sonucu iyimserdir. "Kural daha iyi" denemez.
- Modelin cevabı hiçbir talepte reddedilmedi. Üç hatanın üçü de gün adlı tarihti ("cuma gününe kadar", "haftaya cuma", "gelecek hafta cuma").
- **Düzeltme:** Tarihi artık önce kural hesaplar; kural bulamazsa modelin tarihi kullanılır. Düzeltmeden sonra model yeniden çalıştırılmadı.
- Ürün bulma (sözlük): doğru ürün 6/9 ve 7/9, ilk 3 adayda 9/9 ve 9/9, yanlış "bulundu" 0.
