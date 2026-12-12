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
