# Aşama C3 – California (v2)

- Komut: `.\.venv\Scripts\python.exe scripts/02c_clean_california.py`
- Özet: ```{"rows_in": 344504, "ca2_by_type": {"NON-IT Goods": 213578, "NON-IT Services": 68369, "IT Goods": 50896, "IT Services": 11514, "IT Telecommunications": 147}, "ca3": {"service_segment": 23723, "no_unspsc": 948, "service_text": 7796}, "ca5": {"bad_quantity": 0, "zero_or_bad_price": 3978, "no_supplier": 22}, "ca6_iqr_flagged": 7282, "ca7_identical_lines": 2367, "ca8": {"products": 134426, "suppliers": 8181, "products_with_2plus_suppliers": 9594, "products_with_3plus_suppliers": 3844, "lines_on_multi_supplier_products": 72216}, "rows_out": 227989, "ca1_dropped_columns": 12, "generated_at_utc": "2026-12-11T18:12:14Z", "input_sha256": "45aa37a683e308c17c28c2edaadf08692be18ed17131afe8edf2e701abc6c9b5"}```
- Sınırlılık: birim sütunu yok (base_unit='unit'); gerçek kişi tedarikçiler ayırt edilemiyor, kişi adı raporlanmaz.
