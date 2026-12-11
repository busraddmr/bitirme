# TedarIQ – Yazılım mimarisi

> Okuyucu: projeye yeni katılan geliştirici/ajan ve raporun "Sistem Mimarisi" bölümünü yazan kişi.
> Son güncelleme: 2026-12-11 (`moduler` dalı).

## 1. Katmanlar

```
app/cli.py  (sunum)          python -m tedariq "talep metni"
   │
pipeline.py (orkestrasyon)   modülleri bağlayan TEK yer; Recommendation sözleşmesi üretir
   │
   ├── nlp/      talep anlama (extract.py) ve katalog eşleştirme (match.py)
   ├── core/     SAF KURALLAR: need, ranking, approval, rfq, explain
   └── data/     repository.py – çalışma zamanında veritabanına dokunan tek yer (salt okunur)
         │
schemas.py  (sözleşmeler)    her adımın girdi/çıktısı; Wilson alt sınırı fonksiyonu
```

ETL ve değerlendirme betikleri (`scripts/`) bu çalışma zamanı katmanlarının dışında kalır: veriyi
indirir, temizler, `data/processed/tedariq.db`'ye yazar ve rapor çıktılarını üretir.
`ml/` (gecikme riski modeli) bir **deneydir**; karar akışına bağlı değildir.

## 2. Bağımlılık kuralları (tests/test_architecture.py zorlar)

| Katman | Bilebileceği | Bilemeyeceği |
|---|---|---|
| `schemas` | yalnız standart kütüphane + pydantic | proje içi hiçbir modül |
| `core` | `schemas`, kendi kardeşleri | veritabanı, pandas, numpy, sklearn, `nlp`, `data` |
| `nlp` | `schemas`, `text_norm` | `core`, `data`, `pipeline`, `sqlite3` |
| `data` | `sqlite3` | `core`, `nlp`, `pipeline`, `app` |
| `pipeline` | `core`, `nlp`, `data`, `schemas` | `sqlite3`, `app` |
| `app` | `pipeline`, `schemas` | – |

Sonuç: bir katmanı değiştirmek yalnız o katmanı etkiler.
- Yeni eşleştirme yöntemi (ör. BGE-M3) → `Matcher` arayüzünü sağlayan yeni sınıf; pipeline değişmez.
- Veritabanı değişimi (ör. PostgreSQL) → yalnız `data/repository.py`.
- Web arayüzü → `app/` altında yeni dosya; aynı `TedarIQ.run()` çağrılır.

## 3. Bir talebin yolculuğu

| Adım | Modül | Çıktı (sözleşme) | Durduran durum |
|---|---|---|---|
| 1 Bilgi çıkarma | `nlp/extract.py` (kural) | `ExtractionResult` | ürün yok → `missing_info` |
| 2 Eşleştirme | `Matcher` → `nlp/match.py` (BM25 + benzerlik + kurallı varyant kontrolü) | `MatchResult` | `not_in_catalog`, varyant belirsiz → `needs_clarification` |
| – Eksik alan / geçmiş tarih | pipeline | – | `missing_info`, `needs_clarification` |
| 3 İhtiyaç | `core/need.py` | `NeedAnalysisResult` | stok kaydı yok / birim uyuşmazlığı → `needs_clarification`; stok yeterli → `no_purchase_needed` |
| 4 Sıralama | `core/ranking.py` + `schemas.wilson_lower_bound` | `SupplierRankingResult` | sıralanabilir tedarikçi yok → `insufficient_data` |
| 5 Onay + açıklama | `core/approval.py`, `core/explain.py` | `ApprovalAssessment`, `ExplanationItem` | – |
| Sonuç | pipeline | `Recommendation` (`auto_order = False`) | – |

Sıralamada zamanında teslim ölçüsü `config/settings.yaml → ranking.on_time_measure` ile seçilir
(varsayılan `wilson_lb`). Verisi olmayan ölçüt (ör. Baton Rouge'da teslim) sıralamaya katılmaz; kalan
ağırlıklar yeniden ölçeklenir ve bu, açıklamada ayrı bir cümleyle söylenir.

## 4. Yapay zekâ nerede, kural nerede

- **Kural:** bilgi çıkarma, ihtiyaç, sıralama, onay, açıklama, RFQ. Aynı girdi → aynı çıktı.
- **ML (planlanan, Faz 3):** yalnız eşleştirmede aday önerme (çok dilli embedding + BM25, RRF ile
  birleştirme). Adayı kabul eden yine kurallardır (eşik, A4/A3 gibi nitelik çelişkisi, varyant sorusu).
- **ML (deney):** `ml/delay.py` gecikme riski modeli; sıralamaya girmez, raporda kıyas deneyidir.

## 5. Doğrulama

- `tests/test_architecture.py` – katman kuralları.
- `tests/test_pipeline_e2e.py` – etiketli test taleplerinin hepsi akıştan geçer; durum, ürün ve net
  ihtiyaç altın etiketle karşılaştırılır; her öneri cümlesinin dayanağı olduğu denetlenir.
- Diğer testler modül başına (sözleşme, temizleme kuralları, elle hesaplanmış vakalar).

## 6. Açık işler

1. ETL kurallarını `scripts/` içinden `src/tedariq/etl/` paketine taşımak (testler şu an betikleri
   dosya yoluyla içe aktarıyor). Ölçüt: tüm rapor çıktıları bayt bayt aynı kalmalı.
2. `nlp/match.py` → `nlp/matching/` (lexical, semantic, fusion, verify) ve üç yöntemli deney.
3. Tedarikçi kimlik birleştirme (ör. "staples" ve "staples contract & commercial llc").
4. Katalogda aynı adlı yinelenen ürünler (ör. üç ayrı "copy paper" kaydı).
5. Gerçek kullanıcı metinleriyle (Ravza) değerlendirme; şu anki %100 uyum şablon metinlere aittir.
