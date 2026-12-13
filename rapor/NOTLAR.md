# Rapor taslağı: ekibin bakması gerekenler

Taslak 13.12.2026'da tek seferde yazıldı (Ravza'nın isteği). `main.tex` içinde `% EKİP:` ile başlayan yorumlar aşağıdaki maddelere karşılık gelir.

## Dosyalar
- `main.tex`: rapor. Okulun şablon `.tex` dosyaları gelince içerik oraya taşınacak; görünüm şimdilik şablon PDF'ine bakılarak kuruldu, logo yok.
- `referanslar.bib`: 34 kaynak (25 akademik, 9 haber/firma/veri seti).
- `kaynaklar.csv`: her kaynağın künyesi, nereden doğrulandığı ve **ne kadarının okunduğu**.
- `sekiller/`: iki ekran görüntüsü (`docs/ekran/` içinden kopyalandı).
- Derleme: `pdflatex main` → `bibtex main` → `pdflatex main` ×2. Bu bilgisayarda LaTeX kurulu olmadığı için **taslak derlenmedi**; Overleaf'te ilk derlemede küçük hatalar çıkabilir.

## Karar bekleyenler
1. **Danışman onayı:** Global Fund'a geçiş, sağlık alanı, sentetik stok yerine kullanıcı stoğu, PDF/Excel talebin şimdilik yapılmaması (PROJE.md bölüm 8) metne işlendi, ama "danışmana sorulacak" durumunda.
2. **Büşra'nın eklemeleri:** Açılış sayfası, Excel'den stok, alım listesi ve geçmiş alım analizi metinde var. Günlüğe göre Ravza'nın onayı ve danışmana bilgi bekleniyor. Açılış sayfası ve demo girişi rapora konmadı.
3. **Açıklama modülü:** Ara raporda Ravza'nındı; kodu Büşra yazdı. Görev dağılımında böyle yazıldı, ikiniz onaylamalısınız.
4. **Yapay zekâ aracı kullanımı:** Okulun kuralı bilinmiyor. 4. bölümün başında genel bir cümle var, kurala göre düzenlenmeli.
5. **Sonuç bölümü:** Şablonda yok. Yorumlar 4.14 "Sonuçların Değerlendirilmesi" alt başlığında. Danışmana sorulmalı.
6. **Gantt:** Bitirme II tarihleri akademik takvime göre kesinleşmeli. İş paketleri ara rapordaki İP1–İP10'un devamı olarak İP11–İP18 diye numaralandı.

## Doğruluk notları
- **Rapordaki her sayı bir çıktıdan alındı.** Dil sayıları `docs/anlatim/dil_05_olcum.md` ve 13.12.2026 test çıktısından; veri, karar, ML ve geçmiş alım sayıları Büşra'nın `docs/anlatim/01, 02, 05_ml_sonuc, 06_*` dosyalarından ve PROJE.md'den.
- **Büşra'nın ölçümleri bu bilgisayarda yeniden çalıştırılmadı** (ham veri yok). GOREV_RAPOR "tüm ölçümler yeniden çalıştırılır" diyor: Büşra `python -m tedariq.ml.deney`, `python -m tedariq.ml.site_deneyi` ve `pytest` komutlarını çalıştırıp sayıları kontrol etmeli. Atlanan 7 test de onun bilgisayarında çalışır.
- **H1 ve H3 ölçülmedi.** Ekip test talepleri yok. Claude'un yazdığı iki 10'luk set raporda "yapay zekâ aracı yardımıyla hazırlanan deneme, başarı ölçümü değildir" diye anlatıldı; "ekip hazırladı" denmedi.
- **H5 ön analizi** (%59–72 vb.) eski, kutu bazlı ürünlerle yapılmıştı; raporda böyle belirtildi.
- **Kaynaklar:** Künyeler Crossref/DataCite'tan doğrulandı. 7 klasik kaynağın (Dickson, Weber, Salton, Chai, Strötgen, Ni, Privett) özetine açık kaynaktan ulaşılamadı. Bunlar metinde yalnızca konu düzeyinde, sonuç sayısı verilmeden anıldı. Okul kütüphanesinden tam metne bakılırsa anlatım zenginleştirilebilir.
- Coupa sayfası otomatik kontrolde açılmadı (bot koruması); tarayıcıdan bakılmalı.
- Baton Rouge için "teslim tarihi yok" bilgisi ara rapordaki risk tablosuna dayanıyor; doğrulanmalı.
- USAID ve Baton Rouge'un neden kullanılmadığı, PROJE.md'deki bilgiye göre yazıldı: farklı kurumlara ait oldukları için tek şirket verisi gibi birleştirilemiyorlar; Global Fund tüm alanları tek dosyada veriyor. Başka bir nedeniniz varsa ekleyin.

## Son kontrol listesi (GOREV_RAPOR bölüm 6)
- [x] Her sayı test veya ölçüm çıktısında bulunuyor; kötü sonuçlar da yazıldı (Büşra'nın yeniden çalıştırması bekleniyor)
- [x] Şablondaki her bölüm ve başlık var, Gantt şeması eklendi
- [x] En az 20 akademik çalışma var (25); atıf ve kaynakça birebir eşleşiyor
- [x] PROJE.md bölüm 8'deki değişiklikler metne işlendi (onay durumu yukarıda)
- [x] Açıklama modülünü kimin yaptığı görev dağılımıyla uyuşuyor (onay bekliyor)
- [x] Test talepleri ekip tarafından yazılmadı; raporda bu açıkça yazıldı
- [x] "Her şirkette denendi" gibi kanıtsız ifade yok
- [ ] Yapay zekâ aracı kullanımı okulun kuralına göre belirtildi
- [ ] İki ekip üyesi raporu baştan sona okudu
