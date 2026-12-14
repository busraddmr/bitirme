# Rapor taslağı: ekibin bakması gerekenler

Rapor 14.12.2026'da koda bakılarak yeniden yazıldı ve Word'e geçirildi. Aynı gün son koda göre güncellendi: 3. bölüm kısaltıldı, formüller ve algoritma kutuları çıkarıldı; veri yükleme, ana sayfa ve giriş ekranı eklendi. LaTeX hali `Desktop\tedariq-arsiv\2026-12-14_temizlik\rapor_latex` içindedir.

## Teslimden önce düzeltilecekler (15.12.2026)
1. **2.9'un son cümlesi:** "Bilgi çıkarma ve eşleştirmenin başarısı henüz ölçülmemiştir." 4.7.3'teki ölçümle çelişiyor.
2. **Tablo 2.2, TedarIQ satırı:** "Sınır" hücresi boş. Öneri: "Dil ölçümü 30 taleple sınırlı; yalnızca sağlık ürünleri".
3. **Ticari sistemler (2.9 ve Tablo 2.3):** Önerilerin dayandığı kayıtları göstermedikleri yazıyor. Coupa, önerilerini kanıtıyla gösterdiğini söylüyor; cümle yumuşatılmalı.
4. **Tarih:** Test ve gecikme deneyi için 10.12.2026 yazıyor, ama veri 12.12.2026'da indirildi. Son test kaydı 14.12.2026.
5. **Test talepleri:** Raporda 30 talebi yapay zekâ aracının yazdığı belirtilmiyor, geniş sunumun 19. slaydında ise yazıyor; ikisi aynı olmalı. Okulun yapay zekâ kuralına göre karar verilmeli.

## Dosyalar
- **`TedarIQ_Rapor_teslim_v3.docx`: güncel hali.** 2. bölüm Ravza'nın metnidir, kaynakça bağlantılıdır. Düzeltmeler bu dosyada yapılır.
- Eski sürümler: `Desktop\tedariq-arsiv\rapor_eski_2026-12-14`.
- `test_ciktisi.txt`: son test çıktısı (382 test geçti).
- `kaynaklar.csv`: 34 kaynağın künyesi, nereden doğrulandığı ve **ne kadarının okunduğu**.

## Karar bekleyenler
1. **Danışman onayı:** Global Fund'a geçiş, sağlık alanı, sentetik stok yerine kullanıcı stoğu, PDF/Excel talebin şimdilik yapılmaması (PROJE.md bölüm 8) metne işlendi, ama "danışmana sorulacak" durumunda.
2. **Büşra'nın eklemeleri:** Açılış sayfası, Excel'den stok, alım listesi ve geçmiş alım analizi metinde var. Günlüğe göre Ravza'nın onayı ve danışmana bilgi bekleniyor. Ana sayfa ve giriş ekranı 4.4.7'ye eklendi; girişin henüz çalışmadığı yazıldı.
3. **Açıklama modülü:** Ara raporda Ravza'nındı; kodu Büşra yazdı. Görev dağılımında böyle yazıldı, ikiniz onaylamalısınız.
4. **Yapay zekâ aracı kullanımı:** Okulun kuralı bilinmiyor. 4. bölümün başında genel bir cümle var, kurala göre düzenlenmeli.
5. **Sonuç bölümü:** Şablonda yok. Yorumlar 4.14 "Sonuçların Değerlendirilmesi" alt başlığında. Danışmana sorulmalı.
6. **Gantt:** Bitirme II tarihleri akademik takvime göre kesinleşmeli. İş paketleri raporda İP1–İP8 diye numaralandı.
7. **Dil modeli:** Bağlandığı (Groq / Ollama, varsayılan kapalı) ve 30 taleplik ölçümü rapora yazıldı. Ravza onaylamalı.
8. **Formül:** Ekibin isteğiyle raporda formül yok. Şablondaki "Semboller Listesi" tablolarda geçen işaretlerle dolduruldu; danışman isterse çıkarılabilir.
9. **Dosya yükleme:** Gerçek bir şirket dosyasıyla denenmedi; raporda böyle yazıyor.
10. **İlaç sözlüğü:** 52 satırın tamamı yapay zekâ önerisidir ve kontrol edilmedi; raporda böyle yazıyor.

## Teslimden önce
- Word'de Ctrl+A, F9 yapılır (içindekiler sorarsa "yalnızca sayfa numaraları"). Sonra PDF Word'den kaydedilir; v3'ün PDF'i henüz yok.
- Metindeki "Şekil 4.3" gibi göndermeler düz yazıdır; şekil eklenirse elle düzeltilir.
- 34 kaynağın bağlantısı 14.12.2026'da kontrol edildi. 24'ü açıldı, 9'unun sitesi otomatik erişimi engelledi ama DOI kaydı doğru. Coupa [32] tarayıcıdan bakılmalı.

## Doğruluk notları
- **Rapordaki her sayı bir çıktıdan alındı.** Dil sayıları `docs/anlatim/dil_05_olcum.md` ve 13.12.2026 test çıktısından; veri, karar, ML ve geçmiş alım sayıları Büşra'nın `docs/anlatim/01, 02, 05_ml_sonuc, 06_*` dosyalarından ve PROJE.md'den.
- **Yeniden çalıştırılanlar (14.12.2026, ham verinin olduğu bilgisayar):** testler (382 geçti), eşik ölçümü, RHZE puanları, geçmiş alım analizi. **Gecikme deneyi ve site modeli deneyi de yeniden çalıştırıldı;** iki sonuç dosyası eskisiyle birebir aynı çıktı.
- **H1 ve H3 30 taleple ölçüldü (14.12.2026).** Talepleri kuralları görmeyen bir yapay zekâ aracı yazdı, iki ekip üyesi kontrol etti. Ekibin isteğiyle raporda talepleri kimin yazdığı belirtilmedi; "ekip yazdı" da denmedi. Ayrıntı: `docs/anlatim/dil_05_olcum.md`.
- **H5 ön analizi** (%59–72 vb.) eski, kutu bazlı ürünlerle yapılmıştı; raporda böyle belirtildi.
- **Kaynaklar:** Künyeler Crossref/DataCite'tan doğrulandı. 7 klasik kaynağın (Dickson, Weber, Salton, Chai, Strötgen, Ni, Privett) özetine açık kaynaktan ulaşılamadı. Bunlar metinde yalnızca konu düzeyinde, sonuç sayısı verilmeden anıldı. Okul kütüphanesinden tam metne bakılırsa anlatım zenginleştirilebilir.
- Baton Rouge için "teslim tarihi yok" bilgisi ara rapordaki risk tablosuna dayanıyor; doğrulanmalı.
- USAID ve Baton Rouge'un neden kullanılmadığı, PROJE.md'deki bilgiye göre yazıldı: farklı kurumlara ait oldukları için tek şirket verisi gibi birleştirilemiyorlar; Global Fund tüm alanları tek dosyada veriyor. Başka bir nedeniniz varsa ekleyin.

## Son kontrol listesi
- [x] Her sayı test veya ölçüm çıktısında bulunuyor; kötü sonuçlar da yazıldı
- [x] Şablondaki her bölüm ve başlık var, Gantt şeması eklendi
- [x] En az 20 akademik çalışma var (25); atıf ve kaynakça birebir eşleşiyor
- [x] PROJE.md bölüm 8'deki değişiklikler metne işlendi (onay durumu yukarıda)
- [x] Açıklama modülünü kimin yaptığı görev dağılımıyla uyuşuyor (onay bekliyor)
- [ ] Test taleplerini kimin yazdığı raporda belirtilmedi (yukarıda 5. madde)
- [x] "Her şirkette denendi" gibi kanıtsız ifade yok
- [ ] Yapay zekâ aracı kullanımı okulun kuralına göre belirtildi
- [ ] İki ekip üyesi raporu baştan sona okudu
