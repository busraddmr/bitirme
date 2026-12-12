# Dil parçası, Aşama 5: Ölçüm

**Durum (13.12.2026 gecesi):** Ölçüm programı hazır ve sınandı, ancak **ekip test talepleri henüz yazılmadığı için gerçek bir ölçüm sonucu yoktur.** `python -m tedariq.dil.olc` şu an "test talebi yok" der. Aşağıdaki "Sonuç" bölümü talepler yazılınca doldurulacaktır.

**Ne yapar?** `testler/dil/talepler_ekip.csv` dosyasındaki talepleri okur, sistemi çalıştırır ve doğru cevaplarla karşılaştırır. Tek komutla tablo üretir:

```
python -m tedariq.dil.olc
```

Ölçülenler:
- **Bilgi çıkarma** (ürün metni hariç): miktar, birim, son tarih için precision, recall, F1. Yanlış bir değer hem "fazla" (FP) hem "eksik" (FN) sayılır: yanlış bir şey söylenmiş, doğrusu söylenmemiştir. Boş bırakılan alan yalnızca "eksik" sayılır. Dil modeli tanımlı olmadığı için şimdilik yalnızca kural sürümü ölçülür.
- **Eşleştirme**, üç yöntem aynı tabloda:
  - Doğru ürün oranı: "bulundu" denmiş ve kod doğru.
  - Doğru ürün ilk 3 adayda: kullanıcı listeden seçebilir mi?
  - "bulunamadi" başarısı: listede olmayan üründe gerçekten "bulamadım" dedi mi?
  - Yanlış ürüne "bulundu" deme sayısı: en zararlı hata, ayrıca sayılır.
  - Durum uyumu: bulundu / emin_degil / bulunamadi beklenenle aynı mı?
- Yanlış yapılan her talep, beklenen ve bulunan değerle listelenir.

**Neden böyle?** Geliştirme sırasında yazılan örnekler (testlerdeki cümleler) sistemi kuran kişinin bildiği örneklerdir; başarıyı olduğundan iyi gösterir. Bu yüzden başarı yalnızca ekibin ayrıca yazdığı taleplerle ölçülür. Claude bu dosyaya talep eklemez ve doğru cevapları değiştirmez.

**Ölçümün geçerliliği için kurallar**
- Sonuca bakılıp aynı taleplere göre kural veya eşik değiştirilmez. Akla gelen düzeltmeler günlüğe yazılır; sonra yeni taleplerle denenir.
- Eşikler (Aşama 2) ekip talepleri kullanılmadan seçildi.
- 10 talep küçük bir deneme sayısıdır; raporda kesin başarı gibi sunulmaz. PROJE.md'deki hedef 30–50 taleptir.
- Eşleştirme, kural sürümünün çıkardığı ürün metniyle yapılır; yani çıkarma hatası eşleştirmeye de yansır.

**Küçük örnek (programın sınanması, ölçüm DEĞİL):** Testte 4 cümlelik geçici bir dosya kullanıldı; birinde doğru cevap bilerek yanlış yazıldı. Program miktar için precision %75, recall %75 buldu ve yanlış talebi listeledi. Bu sayılar yalnızca programın doğru saydığını gösterir.

**Hoca ne sorabilir?**
- *Neden precision ve recall ayrı?* Precision "söylediği doğru mu?", recall "söylenmesi gerekeni söyledi mi?" sorusudur. Bilmediğini boş bırakan bir sistem yüksek precision, düşük recall alır; tahmin eden sistem tersini. Bu proje boş bırakmayı tercih eder.
- *Yanlış "bulundu" neden ayrı?* Kullanıcı sistemi onaylarsa yanlış ilaç için tedarikçi karşılaştırılır. "Emin değilim" demek bundan daha az zararlıdır.

## Sonuç

Henüz yok: `testler/dil/talepler_ekip.csv` yazılınca `python -m tedariq.dil.olc` çalıştırılıp tablo buraya eklenecek ve yorumlanacaktır.
