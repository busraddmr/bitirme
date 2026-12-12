# Ravza günlüğü (gece çalışması, 13.12.2026)

## Aşama 0: Kurulum — BİTTİ
- `.venv` kuruldu, `requirements.txt` içindeki 8 paket yüklendi.
- Yerel git başlatıldı, `.gitignore` ve `pytest.ini` ORTAK.md'deki gibi yazıldı.
- `tedariq/ortak/modeller.py` ORTAK.md 2. bölümden aynen kopyalandı.
- `tedariq/dil/katalog.py`: 310 ürün okunuyor.
- Test: `pytest` → 4 geçti, 0 başarısız.
- Not: Bilgisayarda Python 3.12 yok, **3.13.2** kullanıldı. Kod 3.12 ile uyumlu (3.12'ye özgü olmayan özellik kullanılmadı); Büşra'nın tarafında 3.12 ile denenmeli.
- Not: `.gitignore` içindeki `/veri/` nedeniyle `veri/katalog.csv` git kaydına girmez (bilinçli, lisans nedeniyle).
- Açık: `testler/dil/talepler_ekip.csv` yok (ilk 10 test talebi henüz yazılmamış). Claude bu dosyayı yazmaz.

## Aşama 1: Kuralla bilgi çıkarma — BİTTİ
- Dosyalar: `tedariq/dil/cikar_kural.py`, `sayilar.py`, `tarih.py`, `normallestir.py` (şimdilik yalnızca Türkçe küçük harf).
- Görevdeki her örnek için test var (miktar, birim, kutu içi adet, tarih, karıştırılmaması gerekenler, birden fazla ürün, belirsiz miktar). `bugun` dışarıdan veriliyor.
- Test: `pytest` → 66 geçti, 0 başarısız (62 Aşama 1 + 4 Aşama 0).
- Uygulanan geçici kararlar (kodda `GEÇİCİ KARAR` yazılı):
  - "gelecek hafta" → o haftanın cuması + uyarı (görevde yazılı).
  - "haftaya cuma" → bir sonraki takvim haftasının (pazartesi–pazar) cuması. 13.12.2026 pazar olduğu için "cumaya kadar" ile "haftaya cuma" aynı güne (18.12.2026) düşüyor.
- Basit ve geri alınabilir seçimler (görevde ayrıca yazmıyordu):
  - "tane" → birim `adet` olarak veriliyor (ORTAK.md birim listesinde "tane" yok).
  - Birimsiz rakam ("1000 izoniazid") miktar olarak alınıyor, birim eksik yazılıyor; kullanıcıya sorulur.
  - Kesirli miktar ("1,5 kutu") alınmıyor, uyarı veriliyor (`miktar` tam sayı olmalı).
  - "cuma" bugün cumaysa gelecek cuma sayılıyor. Yılsız tarih bugünse bugün alınıyor.
  - Cümlede stok yazıyorsa kullanılmıyor ve "stok listesinden alınır" uyarısı ekleniyor.
- Fikir (uygulanmadı, görevde yok): "ocak sonuna kadar" gibi "<ay> sonu" kalıbı tanınmıyor ve ürün metnine karışıyor.

## Aşama 2: Ürün eşleştirme — BİTTİ
- Dosyalar: `normallestir.py`, `urun_ozellik.py`, `benzerlik.py`, `sozluk.csv`, `eslestir.py`, `esik_olc.py` (eşik ölçümünü tekrar üretir).
- Görevdeki 7 örnek testin hepsi üçüncü yöntemle (sözlük + TF-IDF) geçiyor. Ek olarak kural 2–5, biçim, kısaltma (3TC), halk arasındaki ad testleri var.
- Test: `pytest` → 92 geçti, 0 başarısız.
- Eşikler ve nedeni `eslestir.py` başında yazılı (GEÇİCİ KARAR). Ekip talepleri kullanılmadı.
- Basit ve geri alınabilir seçimler:
  - Normalleştirmede Türkçe harfler ASCII'ye katlanıyor (ı→i, ş→s). Neden: katalog İngilizce; Türkçe küçük harf kuralı "Isoniazid"i "ısoniazid" yapıyordu.
  - Yazılan doz yoksa `bulunamadi` (görev "emin_degil veya bulunamadi" diyordu); yazılan biçim (ör. şurup) yoksa da `bulunamadi`.
  - "tablet" yazılınca suda dağılan ve çiğneme tableti de aday kalıyor (tahmin edilmiyor).
  - Birimsiz doz ("izoniazid 300") mg sayılıyor.
  - Hasta kitleri (TB Kit, TB India) tek "kit" etkeni gibi ele alınıyor; içerikleri ayrıştırılmıyor. TB India PC26/PC31'de ilaç adı doz sütununda (Pyridoxine), oradan alınıyor.
  - (c) yönteminde sözlüğe tam uymayan kelime, sözlüğün Türkçe yazımlarıyla da TF-IDF ile karşılaştırılıyor.
- **Sözlükte kontrol edilecek satırlar:** `tedariq/dil/sozluk.csv` içindeki 52 satırın hepsi Claude önerisi, `kontrol_edildi` boş. Özellikle bakılacaklar:
  - `dörtlü verem ilacı` → RHZE dörtlü kombinasyon (HALK ARASINDAKİ AD olarak işaretli).
  - `fosfat` → phosphate, `enjeksiyonluk su` → water injection (etken madde değil, yardımcı kelime).
  - `pirimetamin` ve `primetamin` ikisi de var (iki yazım da görülüyor).
- Gözlem (ölçüm değil, geliştirme örnekleri): (a) kelime yöntemi "klorokin", "kinin", "izoniasit"i bulamıyor; (b) TF-IDF "izoniasit"i bulamıyor; (c) hepsini aday olarak gösteriyor.

## Aşama 3: Dil modeli bağlantısı — BİTTİ
- Dosyalar: `tedariq/dil/cikar_llm.py`, `tedariq/dil/talimat.txt`.
- Gerçek bağlantı kurulmadı, anahtar istenmedi. Testler sahte istemcilerle: doğru cevap, kod bloğu içinde JSON, bozuk cevap (JSON değil, yarım JSON, yanlış tip, kesirli/negatif miktar, listede olmayan birim, geçersiz tarih, dizi), bağlantı hatası, istemci yok. **Bunlar gerçek bir başarı ölçümü değildir.**
- Test: `pytest` → 110 geçti, 0 başarısız.
- Kural sürümünde iki yardımcı ortak kullanım için herkese açık yapıldı: `cikar_kural.eksik_alanlari`, `tarih.gecmis_tarih_uyarisi` (davranış değişmedi).
- Basit seçim: model cevabındaki fazladan alanlar yok sayılıyor; eksik alanlar ve geçmiş tarih uyarısı modelden alınmıyor, kodla hesaplanıyor.
- **KARAR GEREKİYOR:** Hangi dil modeli (API mi yerel mi)? `varsayilan_istemci()` şimdilik `None` döndürüyor; bu yüzden servis şu an hep kural sürümünü kullanır ve "Dil modeli tanımlı değil" uyarısını ekler.

## Aşama 4: Servis — BİTTİ
- Dosya: `tedariq/dil/servis.py` → `talebi_yorumla(metin, urunler, bugun) -> TalepYorumu` (ORTAK.md 3. bölümdeki imza).
- Testler: açık, eksik, belirsiz, listede olmayan, boş/anlamsız, birden fazla ürün, stok, kutu içi adet, deneme komutu.
- Test: `pytest` → 123 geçti, 0 başarısız.
- Deneme komutu çalışıyor: `python -m tedariq.dil.servis "1.000 kutu izoniazid 300 mg lazım" --bugun 2026-12-13` (`--bugun` verilmezse bugünün tarihi).
- Basit ve geri alınabilir seçimler:
  - Servis `cikar_llm.cikar` kullanıyor; model tanımlı olmadığı için her talepte "Dil modeli tanımlı değil; kurallı yöntem kullanıldı." uyarısı çıkıyor. Web'de gürültü yaparsa kaldırılabilir.
  - Ürün eşleşmezse `eksik_alanlar` içine `urun` eklenmiyor (bu alan cümlede yazmayanı gösterir); web `eslesme.durum`a bakmalı.
  - Eşleştirici katalog değişmedikçe bir kez kuruluyor (bellekte tutuluyor).
