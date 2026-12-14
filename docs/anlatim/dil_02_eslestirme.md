# Dil parçası, Aşama 2: Ürün eşleştirme

**Ne yapar?** Kullanıcının yazdığı ürün metnini ("izoniazid 300 mg") 310 ürünlük katalogla eşleştirir. Üç sonuç verebilir: `bulundu` (tek ve güçlü aday), `emin_degil` (en çok 3 aday, kullanıcı seçer), `bulunamadi` (tahmin yapılmaz).

Dosyalar: `normallestir.py` (küçük harf, Türkçe harfleri ASCII'ye katlama, `300mg` = `300 mg`), `urun_ozellik.py` (etken madde, doz, biçim, kutu), `benzerlik.py` (üç yöntem), `sozluk.csv`, `eslestir.py` (karar).

**Neden böyle?** Talep Türkçe, katalog İngilizce; aynı ilacın birçok dozu ve biçimi var. Yanlış ürüne "bulundu" demek, kullanıcıya sormaktan daha zararlıdır. Bu yüzden karar sabit kurallarla verilir:
1. Etken madde benzerliği eşiğin altındaysa `bulunamadi`.
2. Puan = en düşük(katalogdaki her etken sorguda var mı, sorgudaki her kelime üründe var mı). "izoniazid" yazana `Isoniazid+Rifampicin` yarım puan alır, kesin verilmez.
3. Doz veya (şurup, iğne gibi) kutu yazılmadıysa ve birden çok seçenek varsa `emin_degil`.
4. Yazılan doz yoksa en yakını seçilmez; `bulunamadi` ve mevcut dozlar gerekçede yazılır.
5. Fiyatı şüpheli olduğu için ayrı tutulan kutu kaydı, yalnızca o kutu yazılınca aday olur.

**Ürün adı sayılmayan kelimeler (13.12.2026):** Katalogdaki hiçbir ada benzemeyen kelime ("edelim", "gelmeli") ürün adı sayılmaz ve puanı düşürmez; gerekçede "Ürün adı sayılmayan kelimeler" diye gösterilir. Başka bir ilaca benzeyen kelime sayılmaya devam eder.

**Üç yöntem** yalnızca kelime-kelime benzerliğini değiştirir, kararlar aynıdır: (a) harf düzeyinde düzenleme benzerliği, (b) 2–4 harflik parçalarla TF-IDF, (c) sözlük + (b). (c)'de sözlüğe tam uymayan kelime sözlüğün Türkçe yazımlarıyla da karşılaştırılır; "izoniasit" böylece "izoniazid"e yaklaşır.

**Eşikler nasıl seçildi?** Ekip test talepleri kullanılmadan: 47 sözlük çifti, katalogda olmayan 22 kelime (parasetamol, eldiven...) ve 8 yazım hatası ölçüldü (`python -m tedariq.dil.esik_olc`). Kabul eşiği ilgisiz kelimelerin en yüksek puanının üstüne kondu: kelime 0,70; TF-IDF 0,45; sözlük 0,55. "Bulundu" için daha yüksek bir güçlü eşik var.

**Küçük örnek:**
| Yazılan | Sonuç (sözlük yöntemi) |
|---|---|
| izoniazid 300 mg | bulundu: Isoniazid 300mg tab |
| izoniazid 300 mg, 28 tabletlik kutu | emin_degil: tablet kaydı + Blister-28 kaydı |
| izoniazid 100 mg | emin_degil: normal ve suda dağılan tablet |
| izoniazid 250 mg | bulunamadi: "mevcut dozlar: 100mg, 300mg" |
| nitril eldiven | bulunamadi |

Geliştirme örneklerinde (a) "klorokin" ve "kinin"i bulamıyor, (c) buluyor. Bu bir ölçüm değildir; ölçüm sonuçları `dil_05_olcum.md` içindedir.

**Hoca ne sorabilir?**
- *Sözlüğü kim yazdı?* Satırları Claude önerdi; `kontrol_edildi` sütunu boştur, ekip güvenilir kaynaktan kontrol eder. Halk arasındaki ad ("dörtlü verem ilacı") ayrıca işaretlidir.
- *Neden hazır çok dilli model yok?* Sonraki adımdır; önce basit yöntemlerin taban sonucu ölçülür.
- *Eşikleri test verisine göre mi ayarladınız?* Hayır; test talepleri eşik seçiminde kullanılmadı, aksi halde ölçüm geçersiz olurdu.
