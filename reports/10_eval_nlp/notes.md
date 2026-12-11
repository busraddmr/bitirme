# Aşama J – Talep anlama ve eşleştirme değerlendirmesi (v2)

- Komut: `.\.venv\Scripts\python.exe scripts/08_eval_nlp.py`
- Ayarlanan parametreler: `config/matching_tuned.yaml` → {"char": 0.0, "token_set": 0.5, "coverage": 0.5}, eşik 0.58
- Eşik ayarı: {"tuning_queries": 413, "tuning_mrr": 0.989104, "dev_threshold_range": [0.23, 0.94], "dev_threshold_acc": 1.0, "dev_pos_min": 1.0, "dev_neg_max": 0.224444}
- Çıkarma hataları: [{"request_id": "REQ-0064", "item_no": 3, "field": "ürün"}]
- Yanlış eşleştirme kararları: []
- Sınırlılık: test metinleri şablonla üretilmiş taslaklardır (text_status=draft).
