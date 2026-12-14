# Şekil listesi

`TedarIQ_Rapor.docx` içindeki şekiller ve eklenmesi gerekenler. Sayfa numaraları 14.12.2026 tarihli dosyaya göredir; şekil eklenince kayar.

## Eklenecek

| Yer | Şekil | Nasıl alınır? | Önerilen yazı |
|---|---|---|---|
| 4.4.7, ilk paragraftan sonra (s. 24) | Ana sayfa | `http://127.0.0.1:8000/site/`, 1440 px | Ana sayfa: örnek talep cümlesi ve demoya geçiş |
| 4.4.7, ilk paragraftan sonra (s. 24) | Ana sayfadaki karar fişi | Aynı sayfa, "Her önerinin bir fişi var" bölümü | Ana sayfadaki örnek karar fişi (örnek veriyle) |
| 4.4.7, son paragraftan sonra (s. 24) | Giriş ekranı | `http://127.0.0.1:8000/site/giris.html`, 1440 px | Giriş ekranı (henüz çalışmamaktadır) |
| 4.4.5 sonu (s. 23), isteğe bağlı | Geçmiş alımlar | `#analiz` ekranı; `docs/ekran/analiz_1440.png` eski menüyle | Geçmiş alım analizi: farkı büyük olan ürünler |
| 4.5 (s. 24), isteğe bağlı | Kararlar | `#kararlar` ekranı; `docs/ekran/kararlar_1440.png` eski menüyle | Geçmiş kararlar ve karar günündeki karşılaştırma |

## Raporda bulunanlar

Ekran tasarımı değişirse 4.3–4.7 yeniden alınmalıdır.

| Şekil | Sayfa | İçerik | Durum |
|---|---|---|---|
| 4.1 | 17 | Akış şeması | Güncel; formül içermez |
| 4.2 | 18 | Veritabanı tabloları | Güncel |
| 4.3 | 25 | Yeni talep, üst bölüm | Güncel |
| 4.4 | 26 | Yeni talep, alt bölüm | Güncel |
| 4.5 | 27 | Alım listesi | Güncel, geçici stokla alındı |
| 4.6 | 28 | Stok listesi | Güncel, geçici stokla alındı |
| 4.7 | 29 | Veri yükleme, önizleme | Güncel, deneme dosyasıyla alındı |

## Eklerken

- Şekil yazısı Word'de **Başvurular > Resim Yazısı Ekle** ile ("Şekil" etiketi) eklenir. Sonra Ctrl+A, F9 ile numaralar ve Şekiller Listesi yenilenir.
- **Dikkat:** Metindeki "Şekil 4.3" gibi göndermeler düz yazıdır, kendiliğinden değişmez. 4.4.7'ye üç şekil eklenirse 4.5'teki göndermeler üçer artar: 4.3 → 4.6, 4.7 → 4.10. 4.4.5'e de eklenirse bir daha artar.
- Her yeni şekle metinde gönderme yapılır.
- Deneme dosyasıyla alınan görüntü "şirket verisi" diye sunulmaz: "Global Fund kayıtlarından hazırlanmış deneme dosyası" denir.
- Giriş ekranı çalışıyormuş gibi anlatılmaz.
- Görüntü alınırken gerçek stok dosyası (`veri/kullanici.db`) değiştirilmez.
