# Aşama C – Baton Rouge ofis alt kümesi notları

- Komut: `.\.venv\Scripts\python.exe scripts/02_clean_baton_rouge.py`
- Girdi: `data/interim/br_raw.parquet` (343.543 satır; H 92.720 / D 250.823)
- B2 eşleşmeyen kalem: 0
- B1 FOG4 (kalem satırı): SOLE 5599 (497 tedarikçi); sınıfı boş bağımsız yüklenici 1939 (57 tedarikçi). Profil sayıları (8.175 / 2.792) H+D satırlarını kapsar; buradakiler yalnız D satırlarıdır.
- B3 eşleşme kaynakları: {"code:615": 10397, "kw:ink": 2477, "kw:paper": 1886, "code:620": 1002, "kw:toner": 978, "kw:folder": 934, "kw:tape": 877, "kw:binder": 749, "code:645": 658, "printer:203": 639, "kw:file": 573, "kw:stapler": 531, "printer:207": 467, "kw:envelope": 455, "kw:label": 424, "kw:marker": 407, "kw:pen": 385, "kw:notebook": 270, "kw:pencil": 173, "kw:copy": 106, "kw:clip": 82, "kw:cartridge": 63, "printer:204": 60}
- B5 birim: NULL 11, unknown 167; en sık eşlenemeyen birimler: {"RL": 70, "BD": 23, "ROLLS": 23, "LUMP SUM": 10, "MONTH": 7, "THOUSAND": 6, "BAG": 4, "JOB": 4, "PR": 4, "QUARTERLY": 2, "BUNDLE": 2, "YEAR": 2, "BOOK": 1, "BOTTLE": 1, "GROSS": 1}
- B6: geçersiz miktar 0, negatif fiyat 0, IQR işaretli 597
- B7: {"catalog_lines": 24396, "products": 14058, "suppliers": 154, "products_with_2plus_suppliers": 106, "products_single_supplier": 13952, "suppliers_per_product_median": 1.0, "suppliers_per_product_max": 11, "products_per_supplier_median": 2.0, "products_per_supplier_max": 9586}
- Çıktı: `data/interim/br_office_clean.parquet` (24574 satır), `data/interim/br_catalog.parquet` (14058 ürün)
- ONAY NOKTASI 2 örnekleri: `reports/03_clean_br/office_match_samples.csv`
