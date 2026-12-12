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
