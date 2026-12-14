# Rapor görevi

**Ne zaman?** İki tarafın kodu birleşip testler geçtikten sonra. Kod bitmeden sonuç bölümü yazılmaz.

## Claude'a yazılacak mesaj

> PROJE.md ve GOREV_RAPOR.md dosyalarını oku. Ravza'nın dosyaları şu klasörde: ... Önce birleştir ve testleri çalıştır, sonra raporu bölüm bölüm hazırla.

## 1. Sıra

1. Ravza'nın `tedariq/dil/`, `testler/dil/`, `docs/anlatim/` dosyaları ve günlüğü alınır, `ORTAK.md` bölüm 7'ye göre birleştirilir.
2. Tüm testler ve ölçümler yeniden çalıştırılır. Rapora yalnızca bu çıktılardaki sayılar girer.
3. Literatür araştırılır, kaynak tablosu ekibe gösterilir.
4. Bölümler sırayla yazılır. Ekip her bölümü okuyup onaylar.
5. Son kontrol listesi uygulanır, dosya ekibe verilir. Teslimi ekip yapar.

## 2. Biçim ve temel

- **Şablon:** Okulun "Güz Dönemi Final Raporu" şablonu (`Güz_Dönemi_Final_Raporu.pdf`). Kapakta "Bitirme Çalışması I Final Raporu, 2026" yazar.
- **Biçim:** Word (14.12.2026'da LaTeX'ten geçildi). Kaynaklar metinde `[1]` biçiminde gösterilir, künyeleri `rapor/kaynaklar.csv` içindedir.
- **Çıktı:** `rapor/TedarIQ_Rapor.docx`. PDF istenmiyor (14.12.2026).
- **İçerik temeli:** `Desktop\Demir_Çalışkan (2).pdf` (ara rapor). Geçerli metinler yeni bölümlere taşınır; asıl dosya değiştirilmez.
- Yapılmış işler geçmiş zamanla ("geliştirilmiştir"), yapılmamış işler gelecek zamanla yazılır. Yapılmamış iş yapılmış gibi yazılmaz.
- `bitirme-raporu-satin-alma` yeteneğinin yazım kuralları kullanılır. Çelişki olursa `PROJE.md` geçerlidir: emniyet stoğu formülde yoktur, veri Global Fund'dır, stok kullanıcıdan gelir.

## 3. Bölümler (şablondaki sıra ve başlıklar değişmez)

Kapak, içindekiler, tablolar listesi, şekiller listesi, semboller listesi, kısaltmalar, sonra:

| Bölüm | İçerik |
|---|---|
| **ÖZET** | Problem, amaç, sistem, yöntem, ölçülmüş sonuçlar, katkı, anahtar kelimeler. Kaynak, tablo ve şekil konmaz. En son yazılır. |
| **1. GİRİŞ** | Problem tanımı, amaç ve hedefler (H1–H7), kapsam, önem ve katkı, raporun organizasyonu. Standart, kısıt, etik, veri gizliliği ve çevre konularına kısaca değinilir. |
| **2. LİTERATÜR VE SAHA ARAŞTIRMASI** | Bölüm 4'teki akademik çalışmalar; Procure AI, Didero, Coupa; karşılaştırma tablosu; boşluk ve projenin farkı. Saha araştırması: mevcut sistemlerin ve açık veri setlerinin incelenmesi. |
| **3.1 Kullanılan Teknolojiler ve Metotlar** | Araçlar ve seçilme nedenleri, Global Fund verisi, temizleme, ürün tanımı, genel adımlar, eşleştirme yöntemleri, gecikme modeli, ölçütler; her yöntemin neden seçildiği. **Formül yazılmaz, bölüm kısa tutulur** (14.12.2026 kararı). USAID ve Baton Rouge'un neden kullanılmadığı 2. bölümdedir |
| **3.2 Güvenilirlik, Kararlılık, Hata Toleransı ve Veri Bütünlüğü** | Aynı girdide aynı sonuç, Pydantic kontrolü, dil modeli çalışmazsa kurallı yedek, SHA-256, adet sütunu kontrolü, testler |
| **4. GERÇEKLEŞTİRİLEN ÇALIŞMALAR VE ANA TASARIM DENEYİMİ** | Gereksinimler (FG, FOG), mimari ve akış şeması, veritabanı, modüller, ekran görüntüleri, birleştirme, test sonuçları (H1–H7, basit yöntemlerle kıyas, hata örnekleri), gecikme deneyi, değerlendirilen alternatifler, karşılaşılan sorunlar, standartlar, gerçekçi kısıtlar, öğrenilenler, görev dağılımı |
| **5. GELECEK ÇALIŞMALAR** | Kalan işler, hangi hedefe katkı verdiği, sırası ve bağımlılığı, Ocak–Nisan 2027 **Gantt şeması**. Proje sonrası fikirler (karbon, fatura, pazarlık) ayrı tutulur. |
| **KAYNAKÇA** | `rapor/kaynaklar.csv` içindeki kaynaklar |

**Şablonla ilgili notlar**
- Şablonda ayrı "Sonuç" bölümü yok, ama 4. bölüm yorumların "sonraki bölümde" olacağını söylüyor. Danışmana sorulur; cevap gelmezse yorum 4. bölümün sonunda alt başlık olur.
- **Saha araştırması uydurulmaz.** Yapılmamış kullanıcı görüşmesi veya anket yazılmaz. Ekip bir satın almacıyla görüşürse kişi ve kurum adı olmadan eklenir.
- **Standartlar:** Yalnızca gerçekten uygulananlar, hangi kararı etkilediğiyle yazılır. Aday: tarih biçimi için ISO 8601. Yazılım kalitesi için ISO/IEC 25010 yalnızca gerçek bir eşleştirme yapılırsa yazılır; "standarda uygundur" diye iddia edilmez.
- Takvimden önce yapılan kodlama, gerçekleştiği gibi anlatılır.

## 4. Literatür: en az 20 akademik çalışma

Ara raporda 15 kaynak var, ama yalnızca 7 tanesi akademik çalışmadır: [1], [4], [5], [6], [7], [8], [13]. Diğerleri haber, firma sayfası ve veri setidir; bunlar 20'ye **sayılmaz**. En az **13 yeni** akademik çalışma eklenir.

| Konu | Elde | Hedef |
|---|---|---|
| Talep metninden bilgi çıkarma, dil modelleri | 2 | 4 |
| Ürün eşleştirme, diller arası eşleştirme | 2 | 4 |
| Tedarikçi seçimi, çok ölçütlü karar | 2 | 5 |
| Teslim gecikmesi tahmini (ML) | 0 | 3 |
| Açıklanabilir yapay zekâ, insan onaylı karar | 1 | 3 |
| Sağlık ve ilaç satın alması | 0 | 2 |
| **Toplam** | **7** | **21** |

**Kaynak kuralları**
- Her çalışma DOI veya yayıncı sayfasından açılıp doğrulanır: başlık, yazar, dergi/konferans, yıl, sayfa. Açılamayan kaynak kullanılmaz. Hafızadan kaynak yazılmaz.
- Öncelik hakemli dergi ve konferanslardadır. Ön baskı (arXiv) açıkça belirtilir. Son 5 yıl ağırlıklıdır, temel çalışmalar eski olabilir.
- Yalnızca özeti okunan çalışma işaretlenir; özette olmayan sonuç yazılmaz.
- Her çalışma için: ne yaptı, hangi veri ve yöntem, sonucu, sınırı, **projemizle ilgisi**.
- Şablon gereği çalışmalar yalnızca özetlenmez; yöntem, teknoloji, veri kaynağı, ölçüt ve sonuç açısından karşılaştırılır. Güçlü ve sınırlı yönleri yazılır. Ulusal (Türkiye'den) çalışma da bulunur. Sonda karşılaştırma tablosu ve projenin farkı yer alır.
- Ara rapordaki 15 kaynak da yeniden kontrol edilir.
- Kaynak tablosu: `rapor/kaynaklar.csv` (no, yazar, yıl, başlık, yayın, DOI, konu, okunan bölüm, kullanılan bilgi, kontrol tarihi).

## 5. Konuşmalardan rapora girecek kararlar

- Firma önerisi neden makine öğrenmesi değil, ML neden yalnızca gecikme riskinde
- Önceliği neden kullanıcının belirlediği (fiyat, süre, zamanında teslim)
- Ürünün neden ilaç + doz sayıldığı ve neden tablet başına fiyat kullanıldığı
- Neden sentetik stok kullanılmadığı
- Karbonun neden hesaplanamadığı: veride çıkış ülkesi, ağırlık ve taşıma türü yok
- Düzenli alım yapan firmanın neden tedarikçi karşılaştırmasına ihtiyaç duyabileceği
- Başka bir firmanın verisinde neyin değişeceği

## 6. Son kontrol

- [ ] Her sayı test veya ölçüm çıktısında bulunuyor; kötü sonuçlar da yazıldı
- [ ] Şablondaki her bölüm ve başlık var, Gantt şeması eklendi
- [ ] En az 20 akademik çalışma var; metindeki her atıf kaynakçada, kaynakçadaki her kaynak metinde geçiyor
- [ ] `PROJE.md` bölüm 8'deki tüm değişiklikler metne işlendi
- [ ] Açıklama modülünü kimin yaptığı görev dağılımıyla uyuşuyor
- [ ] Test taleplerini ekip yazdı; 10 talep varsa "küçük deneme" diye belirtildi
- [ ] "Her şirkette denendi" gibi kanıtsız ifade yok
- [ ] Yapay zekâ aracı kullanımı, okulun kuralına göre belirtildi (kural danışmandan öğrenilir)
- [ ] İki ekip üyesi raporu baştan sona okudu
