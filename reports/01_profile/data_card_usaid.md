# Veri Kartı – USAID Supply Chain Shipment Pricing Data (`usaid_health`)

- **Kaynak / Kimlik:** `data.usaid.gov`, Socrata `a3rc-nmf6` (portal Şubat 2025'te kapandığı için 29 Ocak 2025 tarihli Internet Archive kopyası kullanılmıştır).
- **Lisans ve Erişim Alanı:** AmeriGEOSS metadata'sında `CC BY-ND 4.0`, `rights` alanında `CC-BY` + kaynak ortağa atıf yer almaktadır. Erişim bağlantısı: `https://web.archive.org/web/20250129185137id_/https://data.usaid.gov/api/views/a3rc-nmf6/rows.csv?accessType=DOWNLOAD`
- **Boyut:** 10.324 satır × 33 sütun (`73` benzersiz tedarikçi).
- **Kapsam:** Küresel sağlık tedarik zinciri (HIV/AIDS ilaçları ve tanı test kitleri) sevkiyat fiyatlandırma ve teslimat kayıtları.
- **Bilinen Kısıtlar:**
  - Sütun başlıkları arşiv kopyasında küçük harflidir (büyük/küçük harf duyarsız eşleme gerekir).
  - Tarih sütunlarında `"Date Not Captured"` ve `"N/A - From RDC"` gibi metinsel değerler yer almaktadır.
  - `Vendor == "SCMS from RDC"` (5.404 satır) bir dağıtım merkezidir (`distribution_center`); üretici sıralamasına dahil edilmez (`include_in_ranking=0`), ancak satırlar silinmez.
  - Ağırlık/navlun/sigorta sütunlarında `"See ASN-..."` ve `"Freight Included in Commodity Cost"` gibi metinler bulunduğundan kapsam dışı bırakılır.
- **Kişisel Veri Durumu:** Kişisel veri içermez (varış ülkesi ve kurumsal tedarikçi adları yer alır).
- **Desteklediği Gereksinimler:** FG4 (stok eksikliği/ihtiyaç analizi) ve FG5 (fiyat, teslim süresi ve zamanında teslimat oranı ile tedarikçi karşılaştırma) ana alanıdır; ayrıca FG1–FG3 ve FOG1 doğrulamasını destekler.
