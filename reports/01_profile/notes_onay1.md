# Aşama A – ONAY NOKTASI 1 kararları ve ek incelemeler (elle yazıldı; betik üzerine yazmaz)

- Çalıştırılan komut: `.\\.venv\\Scripts\\python.exe scripts/00_profile.py`
- Üretilen Parquet: `data/interim/br_raw.parquet` (23.933.666 bayt)
- **Referans ilkesi:** 1. ara rapordaki sayılar (ör. 343.519 satır, ~9.800 ofis kalemi) bağlayıcı değildir, yalnızca referanstır; amaç rapora benzemek değil, doğru ve savunulabilir veridir.
- **USAID başlık farkı:** Beklenen 33 sütun adı büyük/küçük harf duyarsız olarak tamamen eşleşmektedir; dosya başlıkları küçük harflidir (`case_differences_count = 33`).
- **Baton Rouge kesim özeti (`br_current`, `INPUT DATE <= 2026-10-16`):** 343.543 satır (92.720 H / 250.823 D), 4.033 tedarikçi, ara rapor ile fark +24 satır.
- **SOLE kesim öncesi / sonrası farkı:** Tam `br_current` dosyasında (kesim öncesi, 347.586 satır) `CLASS == 'SOLE'` kayıtları **8.251 satır / 504 benzersiz tedarikçi** iken, `2026-10-16` kesimi sonrası `br_raw.parquet` içinde **8.175 satır / 498 benzersiz tedarikçi**tir (`-76` satır / `-6` tedarikçi `2026-10-16` sonrası girilmiştir).
- **FOG4 ek kuralı (`CLASS` boş ve `INDEPENDENT CONTRACTOR == 'Y'`):** Kesim sonrası `br_raw.parquet` içinde **2.792 satır** bu koşula uymaktadır; Aşama C'de kimlik raporlanmadan dışlanacaktır (yalnızca sayısı raporlanır). İlk okumada ayrıca 12 hassas/dolaylı sütun dışlanmıştır.
- **Birim incelemesi (`D` satırları, 250.823 satır):** `ITEM UNIT OF MEASURE` boş olan `D` satırı sayısı **7.396**dır. `CT` biriminin örneklerinde (`10 Reams/Carton`, `48 Sets/Carton`) doğrudan `carton` karşılığı kullanıldığı ve `CASE` (`5.431` satır) ile ayrı kodlandığı doğrulanmıştır; bu nedenle `CT -> carton` olarak eşlenmiştir.
- **Ofis alt kümesi önizlemesi:** Birincil filtre olarak `D` satırlarında `COMMODITY CODE` ilk 3 hanesi `615` veya `620` kullanılacak (`600` ve `645` aday olarak incelenecek); `office_keywords` yalnızca `COMMODITY CODE` boş olan `D` satırlarında yedek filtre olarak kullanılacaktır (karar ONAY NOKTASI 2'de verilecektir).
