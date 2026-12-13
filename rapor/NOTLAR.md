# Rapor taslağı: ekibin bakması gerekenler

Rapor 14.12.2026'da koda bakılarak yeniden yazıldı ve Word'e geçirildi. LaTeX hali `Desktop\tedariq-arsiv\2026-12-14_temizlik\rapor_latex` içindedir.

## Dosyalar
- `TedarIQ_Rapor.docx`: raporun düzenlenecek hali. Değişiklikten sonra Ctrl+A, F9 ile içindekiler ve numaralar yenilenir.
- `TedarIQ_Rapor.pdf`: okumak için aynı metin.
- `kaynaklar.csv`: 34 kaynağın künyesi, nereden doğrulandığı ve **ne kadarının okunduğu**.

## Karar bekleyenler
1. **Danışman onayı:** Global Fund'a geçiş, sağlık alanı, sentetik stok yerine kullanıcı stoğu, PDF/Excel talebin şimdilik yapılmaması (PROJE.md bölüm 8) metne işlendi, ama "danışmana sorulacak" durumunda.
2. **Büşra'nın eklemeleri:** Açılış sayfası, Excel'den stok, alım listesi ve geçmiş alım analizi metinde var. Günlüğe göre Ravza'nın onayı ve danışmana bilgi bekleniyor. Açılış sayfası ve demo girişi rapora konmadı.
3. **Açıklama modülü:** Ara raporda Ravza'nındı; kodu Büşra yazdı. Görev dağılımında böyle yazıldı, ikiniz onaylamalısınız.
4. **Yapay zekâ aracı kullanımı:** Okulun kuralı bilinmiyor. 4. bölümün başında genel bir cümle var, kurala göre düzenlenmeli.
5. **Sonuç bölümü:** Şablonda yok. Yorumlar 4.14 "Sonuçların Değerlendirilmesi" alt başlığında. Danışmana sorulmalı.
6. **Gantt:** Bitirme II tarihleri akademik takvime göre kesinleşmeli. İş paketleri raporda İP1–İP8 diye numaralandı.
7. **Dil modeli:** Bağlandığı rapora yazıldı (Groq / Ollama, varsayılan kapalı, ölçülmedi). Ravza onaylamalı.
8. **İlaç sözlüğü:** 52 satırın tamamı yapay zekâ önerisidir ve kontrol edilmedi; raporda böyle yazıyor.

## Doğruluk notları
- **Rapordaki her sayı bir çıktıdan alındı.** Dil sayıları `docs/anlatim/dil_05_olcum.md` ve 13.12.2026 test çıktısından; veri, karar, ML ve geçmiş alım sayıları Büşra'nın `docs/anlatim/01, 02, 05_ml_sonuc, 06_*` dosyalarından ve PROJE.md'den.
- **Yeniden çalıştırılanlar (14.12.2026, ham verinin olduğu bilgisayar):** testler (316 geçti), eşik ölçümü, RHZE puanları, geçmiş alım analizi. **Gecikme deneyi yeniden çalıştırılmadı**; sayılar `docs/anlatim/05_ml_sonuc.md` ve `06_risk_sonuc.md` dosyalarından alındı.
- **H1 ve H3 ölçülmedi.** Ekip test talepleri yok. Claude'un yazdığı iki 10'luk set raporda "yapay zekâ aracı yardımıyla hazırlanan deneme, başarı ölçümü değildir" diye anlatıldı; "ekip hazırladı" denmedi.
- **H5 ön analizi** (%59–72 vb.) eski, kutu bazlı ürünlerle yapılmıştı; raporda böyle belirtildi.
- **Kaynaklar:** Künyeler Crossref/DataCite'tan doğrulandı. 7 klasik kaynağın (Dickson, Weber, Salton, Chai, Strötgen, Ni, Privett) özetine açık kaynaktan ulaşılamadı. Bunlar metinde yalnızca konu düzeyinde, sonuç sayısı verilmeden anıldı. Okul kütüphanesinden tam metne bakılırsa anlatım zenginleştirilebilir.
- Coupa sayfası otomatik kontrolde açılmadı (bot koruması); tarayıcıdan bakılmalı.
- Baton Rouge için "teslim tarihi yok" bilgisi ara rapordaki risk tablosuna dayanıyor; doğrulanmalı.
- USAID ve Baton Rouge'un neden kullanılmadığı, PROJE.md'deki bilgiye göre yazıldı: farklı kurumlara ait oldukları için tek şirket verisi gibi birleştirilemiyorlar; Global Fund tüm alanları tek dosyada veriyor. Başka bir nedeniniz varsa ekleyin.

## Son kontrol listesi (GOREV_RAPOR bölüm 6)
- [x] Her sayı test veya ölçüm çıktısında bulunuyor; kötü sonuçlar da yazıldı (gecikme deneyinin yeniden çalıştırılması bekleniyor)
- [x] Şablondaki her bölüm ve başlık var, Gantt şeması eklendi
- [x] En az 20 akademik çalışma var (25); atıf ve kaynakça birebir eşleşiyor
- [x] PROJE.md bölüm 8'deki değişiklikler metne işlendi (onay durumu yukarıda)
- [x] Açıklama modülünü kimin yaptığı görev dağılımıyla uyuşuyor (onay bekliyor)
- [x] Test talepleri ekip tarafından yazılmadı; raporda bu açıkça yazıldı
- [x] "Her şirkette denendi" gibi kanıtsız ifade yok
- [ ] Yapay zekâ aracı kullanımı okulun kuralına göre belirtildi
- [ ] İki ekip üyesi raporu baştan sona okudu
