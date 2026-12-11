# Veri Kartı – City of Baton Rouge Purchase Orders (`br_office`)

- **Kaynak / Kimlik:** `data.brla.gov`, Socrata `2ung-w7t4` (`br_current`; kesim tarihi: `2026-10-16`, `INPUT DATE <= 2026-10-16`).
- **Lisans ve Erişim Alanı:** `Belirtilmemiş (Socrata metadata)` | Katalog: `https://catalog.data.gov/dataset/purchase-orders-and-contracts` | İndirme adresi: `https://data.brla.gov/api/v3/views/2ung-w7t4/export.csv?accessType=DOWNLOAD`
- **Boyut (Kesim Sonrası):** 343.543 satır (92.720 H başlık / 250.823 D kalem) × 41 sütun (ham 53 sütun; 4.033 benzersiz tedarikçi). Ara rapordaki `343.519` satır ile fark **+24** satırdır.
- **Kapsam:** Baton Rouge yerel yönetim satın alma siparişleri ve sözleşmeleri; TedarIQ kapsamında yalnızca **ofis malzemesi ve yazıcı sarfı** alt kümesi (`D` satırlarında önizleme: ~32.335 satır anahtar kelime eşleşmesi) işlenecektir.
- **Bilinen Kısıtlar:**
  - Gerçek planlanan/gerçekleşen teslim tarihleri bulunmamaktadır; FG5 aşamasında teslim ölçütleri `missing_criteria` olarak işaretlenir ve sentetik teslim oranı üretilmez.
  - Başlık (`H`) ve kalem (`D`) satırları aynı tabloda yer alır; temizleme aşamasında `DOCUMENT NUMBER` üzerinden birleştirme gerekir.
  - `CLASS == 'SOLE'` (tek kişilik işletme) kayıtları (8.175 satır, 498 benzersiz tedarikçi) FOG4 gereği temizleme aşamasında tamamen dışlanır.
- **Kişisel Veri / FOG4 Durumu:** Cinsiyet, etnik köken ve bunları dolaylı taşıyan **12** sütun ilk okuma aşamasında dışlanmış ve ara Parquet dosyasına (`data/interim/br_raw.parquet`) hiç alınmamıştır. `SOLE` kayıtlarının yalnızca sayımları raporlanır, kimlikleri raporlanmaz.
- **Desteklediği Gereksinimler:** FG1–FG3 (doğal talep metni çıkarımı, ürün kataloğu eşleştirme) ve FG5 kapsamında yalnızca fiyat karşılaştırması.
