# Aşama B – USAID Temizleme Notları

- Çalıştırılan komut: `.\.venv\Scripts\python.exe scripts/01_clean_usaid.py`
- Çıktı Parquet: `data/interim/usaid_clean.parquet` (10.324 satır)
- Ürün sayısı: 184 | Tedarikçi sayısı: 73 (`SCMS from RDC`: 5404 satır, `include_in_ranking=0`)
- U1 NULL dönüşümleri: `order_date=5732`, `scheduled_delivery_date=0`, `actual_delivery_date=0`
- U3 `order_date` NULL yapılan (tarih sırası tutarsız) satır sayısı: 5
- U5 `quantity <= 0` dışlanan: 0; `pack_price == 0` için `unit_price=NULL`: 18
- U9 tam yinelenen satır: 0 (`id` sütunu hariç özdeş 4 satır korunmuştur)
- Teslim dağılımı (tüm satırlar, n=10324): erken %27.26, tam gün %61.26, geç %11.49 (ara rapordan en büyük fark 0.0 yüzde puan).
- Teslim dağılımı (RDC hariç, n=4920): erken %8.23, tam gün %86.50, geç %5.26.
