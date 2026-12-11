# Aşama 0 Notları

- Çalıştırılan komut: `.\\.venv\\Scripts\\python.exe scripts/00_download.py`
- Üretilen ara analiz: `data/interim/br_cutoff_analysis.json`
- Köken günlüğü: `data/raw/MANIFEST.json`
- Sütun listeleri (hassas sütun adları hariç): `data/interim/usaid_columns.json`, `data/interim/br_current_columns.json`, `data/interim/br_legacy_columns.json`
- Onaylanan ONAY NOKTASI 0 kararları:
  - `br_source`: `br_current` (`2ung-w7t4`), `br_legacy` kullanılmayacak.
  - `br_snapshot_cutoff`: `2026-10-16` (`INPUT DATE <= '2026-10-16'`).
  - `SOLE` dışlaması: `br_current` içinde `CLASS == 'SOLE'` ile yapılacak (`8.251` ham satır, `504` benzersiz tedarikçi).
- **Ara rapor ile fark:** Ara rapordaki Baton Rouge anlık görüntüsü `343.519` satır (`92.733` H / `250.786` D, `4.035` tedarikçi) iken, `2026-10-16` kesim tarihinde `br_current` toplamı `343.543` satır (`92.720` H / `250.823` D, `4.033` tedarikçi) olup ara rapor ile fark **+24 satır**dır (`-13` H / `+37` D, `-2` tedarikçi).
