# Aşama A – Profil Notları

- Çalıştırılan komut: `.\.venv\Scripts\python.exe scripts/00_profile.py`
- Üretilen Parquet: `data/interim/br_raw.parquet` (23.933.666 bayt)
- USAID başlık farkı: Beklenen 33 sütun adı büyük/küçük harf duyarsız olarak tamamen eşleşmektedir; dosya başlıkları küçük harflidir (`case_differences_count = 33`).
- Baton Rouge (`br_current`, `INPUT DATE <= 2026-10-16`): 343.543 satır (92.720 H / 250.823 D), 4.033 tedarikçi, ara rapor ile fark +24 satır.
- FOG4: İlk okumada 12 hassas/dolaylı sütun dışlanmıştır. `CLASS == 'SOLE'` sayısı: 8.175 satır, 498 tedarikçi.
- Ofis anahtar kelimeleri önizleme (`D` satırlarında `ITEM DESCRIPTION` üzerinde): 32.335 satır.
