# Aşama C2 – Baton Rouge ofis dışı mal alımları (v2)

- Komut: `.\.venv\Scripts\python.exe scripts/02_clean_baton_rouge.py --scope general`
- B3 dışlananlar: {"no_supplier_name": 9, "office_lines": 24593, "no_or_service_code": 80907, "service_like_text": 8634}
- B5 birim: NULL 235, unknown 3478; en sık eşlenemeyen: {"PAIR": 513, "TEST": 395, "TON": 347, "GALLON": 341, "MONTH": 196, "FEET": 177, "CUBIC YARD": 145, "YEAR": 136, "ROLLS": 118, "LOT": 99, "INSPECTION": 98, "JOB": 94, "BUNDLE": 87, "SACK": 86, "BAG": 59}
- B6: IQR işaretli 1706; B8 yinelenen 101
- B7: {"catalog_lines": 125326, "products": 95836, "suppliers": 1567, "products_with_2plus_suppliers": 1618, "products_single_supplier": 94218, "suppliers_per_product_median": 1.0, "suppliers_per_product_max": 62, "products_per_supplier_median": 5.0, "products_per_supplier_max": 7555}
- Grup tablosu: `nigp_groups.csv`
