# TedarIQ – Bitirme I Veri Altyapısı Kurulum Görevi (VS Code yapay zekâ asistanı için) – sözleşme v0.2

Sen bu depoda kıdemli bir veri mühendisi olarak çalışıyorsun. Aşağıdaki görevi **aşama aşama** yap. Her aşamanın sonunda (a) kodu, (b) o aşamanın **rapor çıktılarını** `reports/` altında ayrı olarak üret, (c) kısa bir özet yaz ve git commit at. "ONAY NOKTASI" yazan yerlerde dur, bulgularını göster ve benim onayımı bekle.

## 0. Bağlam (okumadan başlama)

TedarIQ, serbest metin satın alma taleplerinden gerekçeli tedarikçi önerisi üreten **açıklanabilir bir karar destek sistemidir** (İstanbul Sabahattin Zaim Üni., Bilgisayar Müh. bitirme projesi). Akış: Bilgi Çıkarma (FG1–FG2) → Ürün Eşleştirme (FG3) → İhtiyaç Analizi (FG4) → Tedarikçi Karşılaştırma (FG5) → Açıklama + İnsan Onayı (FOG1, FG6). Şu anki dönem **Bitirme I**: amaç veri altyapısı, ortak şema, etiketli test seti ve rapor çıktılarıdır.

### Kırmızı çizgiler (ihlal etme)
1. **Prototip/arayüz kodu yazma.** Bilgi çıkarma, eşleştirme, ihtiyaç analizi, sıralama veya açıklama modüllerini uygulama; LLM çağrısı yapma. Bu dönem yalnız veri, şema, test seti, birim test senaryoları (fixture) ve rapor çıktıları.
2. İhtiyaç hesabı ve tedarikçi sıralaması ileride **%100 kural tabanlı** olacak; fixture'lar elle hesaplanabilir formüllerle yazılacak.
3. **Sentetik veri kuralı:** Açık veride olmayan her kayıt (stok, talep metinleri) gerçek siparişlerden türetilir, `is_synthetic=1` işaretlenir, yöntemi ve tohumu (seed) kaydedilir. Gerçek tabloları (`purchase_history`) asla sentetik değerle doldurma.
4. **Sayısal başarı eşiği uydurma** (ör. "%90 F1 hedefi"). Eşikler deneysel ölçümden sonra belirlenecek. Config'teki veri filtreleri (ör. minimum sipariş sayısı) "parametre" olarak raporlanır, başarı ölçütü olarak değil.
5. **FOG4 / anonimlik:** Baton Rouge verisindeki cinsiyet ve etnik köken sütunlarını okuma anında düşür (ara dosyaya bile yazma). Tek kişilik işletme (`SOLE`) kayıtlarını tamamen dışla. Sayımlarını raporla, içeriklerini raporlama.
6. USAID'de `Vendor == "SCMS from RDC"` satırları bir **dağıtım merkezidir**: tedarikçisi `supplier_type='distribution_center'`, `include_in_ranking=0` olur; üretici sıralamasından ayrı tutulur ama satırlar silinmez.
7. İki kurumun verisi **birleştirilmez**: her kayıt kendi `domain`'inde kalır (`usaid_health`, `br_office`).
8. Rapor metinlerinde veri setleri için **"seçildi" ifadesini kullanma** ("kullanılmıştır", "incelenmiştir", "kapsama alınmıştır" de). Yöntem/model seçimi hakkında kesin yargı yazma; "değerlendirilecektir" gibi genel ifade kullan.
9. Ham veriyi ve veritabanını git'e ekleme (`.gitignore`). Hiçbir veriyi internete gönderme.

### Kapsam kararı (kilitli)
**Tek ortak şema, iki alan, ayrı roller:**
- `usaid_health` (USAID SCMS, `usaid.csv`): FG4 + FG5'in ana alanı; gerçek planlanan/gerçekleşen teslim tarihleri olan tek kaynak. Uçtan uca senaryolar öncelikle burada.
- `br_office` (Baton Rouge satın alma siparişleri, data.brla.gov): yalnızca **ofis malzemesi ve yazıcı sarfı** kalemleri; FG1–FG3 (doğal talep metni, katalog eşleştirme) ve fiyat karşılaştırması. Teslim tarihi yok → FG5'te teslim ölçütleri "eksik ölçüt" olarak işaretlenir, sentetik teslim oranı **üretilmez**.
- Yedek plan: Baton Rouge temizliği 15 Aralık'a kadar bitmezse `br_office` bu sürümden çıkarılır; şema değişmez.

### Sözleşme v0.2 ile eklenen özellikler (yalnız şema/sözleşme düzeyinde; modül kodu yok)
- **Çok kalemli talep:** bir talep birden fazla kalem içerebilir (`ExtractionResult.items`, `request_items` tablosu); her kalemin kendi `missing_fields` ve `risk_flags` alanı vardır.
- **Onay seviyesi (`approval_tier`):** kural tabanlı; tutar config'teki limiti aşarsa ya da tedarikçinin teslim kaydı config'teki minimumdan azsa "yönetici onayı gerekli". Limitler `null` bırakılır ve kural `policy_not_configured` ile güvenli tarafta kalır; **sayı uydurma**.
- **RFQ taslağı:** kullanıcının kabul ettiği tedarikçi için kopyalanabilir teklif isteme e-postası; **sabit şablonla** ve veritabanı kayıtlarından üretilir, LLM kullanılmaz, sistem göndermez (`sent=False`).
- **Sentetik veri sınırı:** Bitirme I'de yalnız stok ve talep metinleri sentetiktir. Bu yeni özellikler için **hiçbir yeni sentetik veri üretme** (fatura, tedarikçi yanıtı, karbon değeri vb. yok).
- **Kapsam dışı (yalnız raporda "gelecek çalışma"):** tedarikçi yanıtı ayrıştırma, sipariş–teslimat–fatura üçlü eşleştirme, sevkiyat moduna dayalı karbon skoru. Bunlar için kod veya veri üretme.

## 1. Proje iskeleti

Python 3.11+. Şu yapıyı kur:

```
tedariq/
  README.md
  requirements.txt          # requests, pandas, numpy, openpyxl, pyarrow, pydantic>=2.6, pyyaml, scikit-learn, pytest, matplotlib, jupyter
  .gitignore                # data/raw/, data/interim/, data/processed/, *.db, .venv/, __pycache__/
  config/
    settings.yaml           # yollar, seed: 20261211, snapshot_date: "2026-12-01", min_real_orders_for_inventory: 3,
                            # coverage_factors: {zero: 0.0, partial: 0.5, sufficient: 1.5}, office_keywords: [...]
                            # approval: {amount_limit: null, currency: USD, min_delivery_records: null, wilson_z: 1.96}
                            #   (null = kurum politikası henüz belirlenmedi; sayı uydurma)
                            # rfq: {template_version: "rfq_tr_v1"}
  config/column_map.yaml    # kaynak sütun adı -> şema alanı eşlemesi (Aşama 2'de doldurulur)
  config/sources.yaml       # indirme adresleri (Aşama 0)
  templates/rfq_tr_v1.txt   # RFQ e-posta şablonu (string.Template; $supplier_name, $product_name, $quantity, $unit, $due_date, $request_id, $refs)
  data/raw/                 # usaid.csv, br_current.csv, br_legacy.csv, MANIFEST.json  (Aşama 0 indirir)
  data/interim/  data/processed/
  sql/schema.sql            # aşağıdaki DDL, birebir
  src/tedariq/__init__.py
  src/tedariq/schemas.py    # aşağıdaki Pydantic sözleşmesi, birebir
  src/tedariq/text_norm.py  # metin normalizasyonu (saf fonksiyonlar)
  src/tedariq/io_utils.py   # okuma, sha256, etl_runs kaydı, LaTeX tablo yazıcı
  scripts/
    00_download.py  00_profile.py  01_clean_usaid.py  02_clean_baton_rouge.py  03_load_db.py
    04_make_synthetic_inventory.py  05_supplier_coverage.py
    06_make_test_requests.py  07_make_unit_fixtures.py  run_all.py
  tests/
    test_schema_db.py  test_contract.py  test_cleaning_rules.py  fixtures/
  reports/                  # rapor çıktıları (bkz. Bölüm 3) – koddan ayrı
```

`sql/schema.sql` ve `src/tedariq/schemas.py` dosyalarını aşağıdaki içerikle **değiştirmeden** oluştur. Değiştirmen gerekiyorsa önce bana gerekçesiyle sor.

<details><summary>sql/schema.sql</summary>

```sql
-- =====================================================================
-- TedarIQ – Ortak SQLite Veri Şeması  (Bitirme I, sürüm 0.2 – 11.12.2026)
-- v0.2: çok kalemli talep (request_items); onay seviyesi ve RFQ taslağı yalnız
--       Pydantic sözleşmesindedir (Bitirme II çıktılarıdır, tabloya yazılmaz).
-- Sorumlu: Büşra Demir (İP4)  |  Ortak sözleşme: Ravza Çalışkan & Büşra Demir
--
-- Tasarım ilkeleri
--   * Tek şema, iki alan (domain): 'usaid_health' ve 'br_office'.
--     İki kurumun verisi BİRLEŞTİRİLMEZ; her kayıt kendi domain'inde kalır.
--   * FOG1 (açıklanabilirlik): her satırın kaynak kimliği (source_record_id)
--     saklanır; öneriler bu kimliklere atıf yapar.
--   * Sentetik veri kuralı: açık veride olmayan her kayıt is_synthetic = 1.
--     inventory ve requests varsayılan olarak sentetiktir.
--   * FOG4: Baton Rouge cinsiyet/etnik köken sütunları ve SOLE (tek kişilik
--     işletme) kayıtları bu şemaya HİÇ yüklenmez (alan bile yoktur).
--   * USAID 'SCMS from RDC' satırları supplier_type='distribution_center'
--     ve include_in_ranking=0 ile üretici sıralamasından ayrılır.
--   * Tarihler ISO-8601 metin ('YYYY-MM-DD'); para birimi USD.
-- Gereken SQLite sürümü: >= 3.31 (generated column). Python 3.11+ ile gelir.
-- =====================================================================

PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------------
-- 0) ETL çalıştırma kaydı (yardımcı tablo: tekrarlanabilirlik + rapor)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS etl_runs (
    run_id            TEXT PRIMARY KEY,                 -- ör. '2026-12-12T10:00:00Z_clean_usaid'
    step              TEXT NOT NULL CHECK (step IN
                        ('download','profile','clean_usaid','clean_br','load','synthetic_inventory','test_requests')),
    script_name       TEXT NOT NULL,
    git_commit        TEXT,
    random_seed       INTEGER,
    input_file        TEXT,
    input_sha256      TEXT,
    rows_in           INTEGER CHECK (rows_in  IS NULL OR rows_in  >= 0),
    rows_out          INTEGER CHECK (rows_out IS NULL OR rows_out >= 0),
    params_json       TEXT CHECK (params_json IS NULL OR json_valid(params_json)),
    started_at        TEXT NOT NULL,
    finished_at       TEXT
);

-- ---------------------------------------------------------------------
-- 1) products  – ürün kataloğu (FG3 eşleştirme hedefi)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS products (
    product_id         TEXT PRIMARY KEY,                -- 'USA-P00001' / 'BRO-P00001'
    domain             TEXT NOT NULL CHECK (domain IN ('usaid_health','br_office')),
    source             TEXT NOT NULL CHECK (source IN ('usaid','baton_rouge','synthetic')),
    source_product_key TEXT,                            -- kaynaktaki ham anahtar (ör. USAID Item Description)
    name_raw           TEXT NOT NULL,                   -- kaynaktaki yazım, olduğu gibi
    name_norm          TEXT NOT NULL,                   -- küçük harf, kısaltma açılmış, boşluk sadeleşmiş
    name_tr            TEXT,                            -- isteğe bağlı Türkçe karşılık (dil farkı riski, Tablo 16.1)
    category           TEXT,                            -- USAID: Product Group | BR: ofis alt kategorisi
    subcategory        TEXT,                            -- USAID: Sub Classification | BR: commodity/ürün tipi
    brand              TEXT,
    base_unit          TEXT NOT NULL,                   -- kanonik birim: 'pack','box','each','ream','cartridge','kit','bottle'...
    pack_size          REAL CHECK (pack_size IS NULL OR pack_size > 0),   -- USAID: Unit of Measure (Per Pack)
    attributes_json    TEXT CHECK (attributes_json IS NULL OR json_valid(attributes_json)), -- doz, beden, renk, boyut
    is_synthetic       INTEGER NOT NULL DEFAULT 0 CHECK (is_synthetic IN (0,1)),
    created_run_id     TEXT REFERENCES etl_runs(run_id),
    UNIQUE (domain, name_norm, base_unit, pack_size)
);
CREATE INDEX IF NOT EXISTS ix_products_domain_cat ON products(domain, category, subcategory);
CREATE INDEX IF NOT EXISTS ix_products_name_norm  ON products(name_norm);

-- ---------------------------------------------------------------------
-- 2) suppliers  – tedarikçiler (FG5)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS suppliers (
    supplier_id        TEXT PRIMARY KEY,                -- 'USA-S0001' / 'BRO-S0001'
    domain             TEXT NOT NULL CHECK (domain IN ('usaid_health','br_office')),
    source             TEXT NOT NULL CHECK (source IN ('usaid','baton_rouge','synthetic')),
    source_supplier_key TEXT,                           -- kaynaktaki ham ad/kod
    name_raw           TEXT NOT NULL,
    name_norm          TEXT NOT NULL,
    supplier_type      TEXT NOT NULL DEFAULT 'vendor'
                         CHECK (supplier_type IN ('manufacturer','distribution_center','vendor')),
    include_in_ranking INTEGER NOT NULL DEFAULT 1 CHECK (include_in_ranking IN (0,1)),
    exclusion_reason   TEXT,                            -- ör. 'distribution_center' (SCMS from RDC)
    is_synthetic       INTEGER NOT NULL DEFAULT 0 CHECK (is_synthetic IN (0,1)),
    created_run_id     TEXT REFERENCES etl_runs(run_id),
    UNIQUE (domain, name_norm),
    CHECK (include_in_ranking = 1 OR exclusion_reason IS NOT NULL),
    CHECK (supplier_type <> 'distribution_center' OR include_in_ranking = 0)
);

-- ---------------------------------------------------------------------
-- 3) purchase_history  – geçmiş sipariş kalemleri (FG5 + FOG1 dayanakları)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS purchase_history (
    po_line_id              TEXT PRIMARY KEY,           -- 'USA-L-<ID>' / 'BRO-L-<PO>-<satır>'
    domain                  TEXT NOT NULL CHECK (domain IN ('usaid_health','br_office')),
    source                  TEXT NOT NULL CHECK (source IN ('usaid','baton_rouge','synthetic')),
    source_record_id        TEXT NOT NULL,              -- kaynaktaki satır kimliği (USAID: ID)
    po_number               TEXT,                       -- USAID: PO / SO # | BR: PO numarası
    product_id              TEXT NOT NULL REFERENCES products(product_id)  ON UPDATE CASCADE,
    supplier_id             TEXT NOT NULL REFERENCES suppliers(supplier_id) ON UPDATE CASCADE,
    order_date              TEXT CHECK (order_date IS NULL OR date(order_date) = order_date),
    scheduled_delivery_date TEXT CHECK (scheduled_delivery_date IS NULL OR date(scheduled_delivery_date) = scheduled_delivery_date),
    actual_delivery_date    TEXT CHECK (actual_delivery_date    IS NULL OR date(actual_delivery_date)    = actual_delivery_date),
    quantity                REAL NOT NULL CHECK (quantity > 0),
    unit                    TEXT NOT NULL,              -- products.base_unit ile aynı olmalı (ETL kontrol eder)
    unit_price              REAL CHECK (unit_price IS NULL OR unit_price >= 0),
    line_value              REAL CHECK (line_value IS NULL OR line_value >= 0),
    currency                TEXT NOT NULL DEFAULT 'USD',
    fulfill_via             TEXT CHECK (fulfill_via IS NULL OR fulfill_via IN ('direct_drop','from_rdc')),
    shipment_mode           TEXT,
    country                 TEXT,                       -- USAID varış ülkesi (kişisel veri değil)
    -- Türetilen alanlar (kural tabanlı, tekrarlanabilir – FOG2)
    lead_time_days          INTEGER GENERATED ALWAYS AS (
                               CASE WHEN order_date IS NOT NULL AND actual_delivery_date IS NOT NULL
                                    THEN CAST(julianday(actual_delivery_date) - julianday(order_date) AS INTEGER) END
                            ) VIRTUAL,
    delivery_delta_days     INTEGER GENERATED ALWAYS AS (
                               CASE WHEN scheduled_delivery_date IS NOT NULL AND actual_delivery_date IS NOT NULL
                                    THEN CAST(julianday(actual_delivery_date) - julianday(scheduled_delivery_date) AS INTEGER) END
                            ) VIRTUAL,                  -- <0 erken, 0 tam gün, >0 geç
    delivery_status         TEXT GENERATED ALWAYS AS (
                               CASE WHEN scheduled_delivery_date IS NULL OR actual_delivery_date IS NULL THEN NULL
                                    WHEN julianday(actual_delivery_date) <  julianday(scheduled_delivery_date) THEN 'early'
                                    WHEN julianday(actual_delivery_date) =  julianday(scheduled_delivery_date) THEN 'on_time'
                                    ELSE 'late' END
                            ) VIRTUAL,
    is_synthetic            INTEGER NOT NULL DEFAULT 0 CHECK (is_synthetic IN (0,1)),
    created_run_id          TEXT REFERENCES etl_runs(run_id),
    UNIQUE (source, source_record_id),
    CHECK (scheduled_delivery_date IS NULL OR order_date IS NULL OR scheduled_delivery_date >= order_date)
);
CREATE INDEX IF NOT EXISTS ix_ph_product_supplier ON purchase_history(product_id, supplier_id);
CREATE INDEX IF NOT EXISTS ix_ph_supplier         ON purchase_history(supplier_id);
CREATE INDEX IF NOT EXISTS ix_ph_order_date       ON purchase_history(order_date);

-- ---------------------------------------------------------------------
-- 4) inventory  – stok anlık görüntüsü (FG4). Açık veride stok yok →
--    tamamı gerçek siparişlerden türetilmiş SENTETİK veridir.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS inventory (
    inventory_id       TEXT PRIMARY KEY,                -- 'INV-USA-P00001-MAIN-20261201'
    product_id         TEXT NOT NULL REFERENCES products(product_id) ON UPDATE CASCADE,
    location_id        TEXT NOT NULL DEFAULT 'MAIN',
    snapshot_date      TEXT NOT NULL CHECK (date(snapshot_date) = snapshot_date),
    unit               TEXT NOT NULL,                   -- products.base_unit ile aynı
    on_hand_qty        REAL NOT NULL CHECK (on_hand_qty  >= 0),
    reserved_qty       REAL NOT NULL DEFAULT 0 CHECK (reserved_qty >= 0),
    available_qty      REAL GENERATED ALWAYS AS (on_hand_qty - reserved_qty) VIRTUAL,  -- FG4 bunu kullanır
    reorder_point      REAL CHECK (reorder_point IS NULL OR reorder_point >= 0),
    is_synthetic       INTEGER NOT NULL DEFAULT 1 CHECK (is_synthetic IN (0,1)),
    generation_method  TEXT,                            -- ör. 'coverage_bucket_v1'
    generation_seed    INTEGER,
    stock_scenario     TEXT CHECK (stock_scenario IS NULL OR stock_scenario IN ('zero','partial','sufficient')),
    derived_from_json  TEXT CHECK (derived_from_json IS NULL OR json_valid(derived_from_json)),
                       -- {"po_line_ids":[...],"monthly_demand":..,"coverage_factor":..}
    created_run_id     TEXT REFERENCES etl_runs(run_id),
    UNIQUE (product_id, location_id, snapshot_date),
    CHECK (reserved_qty <= on_hand_qty),
    CHECK (is_synthetic = 0 OR generation_method IS NOT NULL)   -- sentetikse yöntem zorunlu
);
CREATE INDEX IF NOT EXISTS ix_inventory_product ON inventory(product_id);

-- ---------------------------------------------------------------------
-- 5) requests  – serbest metin talepler (FG1–FG3 testi). v0.2: bir talep
--    birden fazla kalem içerebilir; altın etiketler request_items'tadır.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS requests (
    request_id             TEXT PRIMARY KEY,            -- 'REQ-0001'
    domain                 TEXT NOT NULL CHECK (domain IN ('usaid_health','br_office')),
    raw_text               TEXT NOT NULL,
    input_format           TEXT NOT NULL DEFAULT 'email'
                             CHECK (input_format IN ('email','note','pdf_text','excel_text')),
    language               TEXT NOT NULL DEFAULT 'tr' CHECK (language IN ('tr','en')),
    received_at            TEXT NOT NULL,               -- göreli tarihler ('haftaya cuma') buna göre çözülür
    scenario_type          TEXT NOT NULL CHECK (scenario_type IN
                             ('normal','missing_field','out_of_catalog','ambiguous_variant',
                              'stock_sufficient','past_due_date','multi_item')),
    split                  TEXT NOT NULL DEFAULT 'test' CHECK (split IN ('dev','test')),
    text_status            TEXT NOT NULL DEFAULT 'draft'
                             CHECK (text_status IN ('draft','human_written','reviewed')),
    annotator              TEXT,                        -- 'RC' / 'BD'
    second_annotator       TEXT,                        -- uyum (kappa) ölçümü için
    is_synthetic           INTEGER NOT NULL DEFAULT 1 CHECK (is_synthetic IN (0,1)),
    notes                  TEXT
);
CREATE INDEX IF NOT EXISTS ix_requests_scenario ON requests(domain, scenario_type, split);

-- 5b) request_items – talepteki her kalem için altın (gold) etiketler (elle girilir)
CREATE TABLE IF NOT EXISTS request_items (
    request_id             TEXT NOT NULL REFERENCES requests(request_id) ON DELETE CASCADE,
    item_no                INTEGER NOT NULL CHECK (item_no >= 1),
    gold_product_text      TEXT,                        -- talepteki ürün ifadesi (span)
    gold_product_id        TEXT REFERENCES products(product_id),  -- katalog dışıysa NULL
    gold_quantity          REAL CHECK (gold_quantity IS NULL OR gold_quantity > 0),
    gold_unit              TEXT,
    gold_due_date          TEXT CHECK (gold_due_date IS NULL OR date(gold_due_date) = gold_due_date),
    gold_missing_fields    TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(gold_missing_fields)),
                           -- ör. '["quantity"]'  (product|quantity|unit|due_date|variant)
    gold_risk_flags        TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(gold_risk_flags)),
                           -- yalnız metinden görülebilen bayraklar, ör. '["due_date_in_past"]'
    gold_expected_outcome  TEXT NOT NULL CHECK (gold_expected_outcome IN
                             ('recommendation','missing_info','not_in_catalog',
                              'needs_clarification','no_purchase_needed')),
    gold_net_need          REAL CHECK (gold_net_need IS NULL OR gold_net_need >= 0),  -- elle hesaplanmış
    PRIMARY KEY (request_id, item_no),
    CHECK (gold_expected_outcome <> 'not_in_catalog' OR gold_product_id IS NULL),
    CHECK (gold_expected_outcome <> 'missing_info'   OR gold_missing_fields <> '[]')
);

-- ---------------------------------------------------------------------
-- Görünümler (view) – kural tabanlı türetimler, FG5 girdisi
-- ---------------------------------------------------------------------

-- Tedarikçi × ürün performans özeti. "Zamanında" = gecikmemiş (erken + tam gün).
-- Teslim kaydı olmayan (Baton Rouge) satırlarda teslim ölçütleri NULL döner;
-- FG5 bu durumda ölçütü "eksik" olarak işaretler (ara rapor Tablo 16.1).
CREATE VIEW IF NOT EXISTS v_supplier_product_perf AS
SELECT
    ph.domain,
    ph.product_id,
    ph.supplier_id,
    s.supplier_type,
    s.include_in_ranking,
    COUNT(*)                                                        AS n_orders,
    AVG(ph.unit_price)                                              AS mean_unit_price,
    MIN(ph.unit_price)                                              AS min_unit_price,
    MAX(ph.unit_price)                                              AS max_unit_price,
    SUM(CASE WHEN ph.lead_time_days IS NOT NULL THEN 1 ELSE 0 END)  AS n_lead_time_records,
    AVG(ph.lead_time_days)                                          AS mean_lead_time_days,
    SUM(CASE WHEN ph.delivery_status IS NOT NULL THEN 1 ELSE 0 END) AS n_delivery_records,
    SUM(CASE WHEN ph.delivery_status IN ('early','on_time') THEN 1 ELSE 0 END) AS n_not_late,
    CAST(SUM(CASE WHEN ph.delivery_status IN ('early','on_time') THEN 1 ELSE 0 END) AS REAL)
        / NULLIF(SUM(CASE WHEN ph.delivery_status IS NOT NULL THEN 1 ELSE 0 END), 0) AS on_time_rate,
    MAX(ph.order_date)                                              AS last_order_date,
    json_group_array(ph.po_line_id)                                 AS evidence_po_line_ids  -- FOG1
FROM purchase_history ph
JOIN suppliers s ON s.supplier_id = ph.supplier_id
GROUP BY ph.domain, ph.product_id, ph.supplier_id;

-- Ürün başına güncel kullanılabilir stok (son snapshot)
CREATE VIEW IF NOT EXISTS v_current_inventory AS
SELECT i.*
FROM inventory i
WHERE i.snapshot_date = (SELECT MAX(i2.snapshot_date) FROM inventory i2
                         WHERE i2.product_id = i.product_id AND i2.location_id = i.location_id);

-- Rapor için: veri kaynağı × tablo × gerçek/sentetik sayımı
CREATE VIEW IF NOT EXISTS v_data_provenance AS
SELECT 'products' AS tbl, domain, is_synthetic, COUNT(*) AS n FROM products GROUP BY domain, is_synthetic
UNION ALL
SELECT 'suppliers', domain, is_synthetic, COUNT(*) FROM suppliers GROUP BY domain, is_synthetic
UNION ALL
SELECT 'purchase_history', domain, is_synthetic, COUNT(*) FROM purchase_history GROUP BY domain, is_synthetic
UNION ALL
SELECT 'inventory', p.domain, i.is_synthetic, COUNT(*) FROM inventory i JOIN products p USING (product_id)
  GROUP BY p.domain, i.is_synthetic
UNION ALL
SELECT 'requests', domain, is_synthetic, COUNT(*) FROM requests GROUP BY domain, is_synthetic
UNION ALL
SELECT 'request_items', r.domain, r.is_synthetic, COUNT(*) FROM request_items ri JOIN requests r USING (request_id)
  GROUP BY r.domain, r.is_synthetic;
```
</details>

<details><summary>src/tedariq/schemas.py</summary>

```python
"""
TedarIQ – Modüller arası veri sözleşmesi (Pydantic v2)
Sürüm 0.2 – 11.12.2026 – Bitirme I

v0.2 değişiklikleri (v0.1'e göre):
  * Talep artık bir KALEM LİSTESİDİR (ExtractionResult.items). Adım 2–5 kalem başına
    çalışır (item_no). Her kalemin kendi missing_fields ve risk_flags alanı vardır.
  * ApprovalAssessment: tutar ve tedarikçi geçmişine dayalı, kural tabanlı onay seviyesi
    (standard / manager_required). Limitler koda gömülmez, config'den gelir; config boşsa
    güvenli tarafta kalınır (manager_required + 'policy_not_configured').
  * RFQDraft: onaylanan tedarikçi için kopyalanabilir teklif isteme (RFQ) e-posta taslağı.
    LLM ile DEĞİL, sabit şablonla ve veritabanı kayıtlarından üretilir; sistem göndermez.
  * SupplierMetrics: zamanında teslim oranının Wilson alt sınırı (az kayıtlı tedarikçiler için).

Akış (kalem başına):
    RequestInput
      -> [1] ExtractionResult(items)  (FG1, FG2)   produced_by: llm | rule_baseline
      -> [2] MatchResult              (FG3)        produced_by: llm | lexical_baseline | embedding
      -> [3] NeedAnalysisResult       (FG4)        produced_by: "rule"
      -> [4] SupplierRankingResult    (FG5)        produced_by: "rule"
      -> [5] ItemRecommendation + ApprovalAssessment (FOG1)  -> Recommendation (talep düzeyi)
      -> HumanDecision (FG6)  -> isteğe bağlı RFQDraft (produced_by: "template")

Kırmızı çizgiler tip düzeyinde kodlanmıştır:
  * İhtiyaç, sıralama ve onay seviyesi yalnızca kural tabanlıdır (Literal["rule"]).
  * Hiçbir nesne sipariş oluşturmaz/göndermez: auto_order, order_created, sent daima False.
  * Öneri ancak tüm adımlar başarılıysa ve her açıklama cümlesi en az bir veritabanı
    kaydına (RecordRef) dayanıyorsa kurulabilir.
  * Eşik/limit değerleri koda gömülmez; config'den gelir ve deneysel/kurumsal olarak belirlenir.
"""
from __future__ import annotations

import math
from datetime import date, datetime
from enum import Enum
from typing import Literal, Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    computed_field,
    field_validator,
    model_validator,
)

SCHEMA_VERSION = "0.2"


# ---------------------------------------------------------------------------
# Ortak tipler
# ---------------------------------------------------------------------------
class _Strict(BaseModel):
    """Tüm sözleşme modelleri: bilinmeyen alan kabul etmez, atamada doğrular."""
    model_config = ConfigDict(extra="forbid", validate_assignment=True)


class Domain(str, Enum):
    usaid_health = "usaid_health"
    br_office = "br_office"


class InputFormat(str, Enum):
    email = "email"
    note = "note"
    pdf_text = "pdf_text"
    excel_text = "excel_text"


class RequiredField(str, Enum):
    product = "product"
    quantity = "quantity"
    unit = "unit"
    due_date = "due_date"
    variant = "variant"          # ör. beden/doz belirtilmemiş, katalogda birden çok varyant var


class RiskFlag(str, Enum):
    """Akışı durdurmayan ya da durduran istisna bayrakları (Didero'daki istisna yönetiminden esinli)."""
    # Metinden görülebilenler (bilgi çıkarma)
    due_date_in_past = "due_date_in_past"
    vague_quantity = "vague_quantity"                  # "birkaç", "biraz"
    # Karar adımlarında kuralla eklenenler
    due_date_before_lead_time = "due_date_before_lead_time"   # istenen tarih < bugün + ort. teslim süresi
    low_supplier_history = "low_supplier_history"      # teslim kaydı config'teki minimumdan az
    single_supplier = "single_supplier"                # sıralanabilir tek tedarikçi
    missing_delivery_criteria = "missing_delivery_criteria"   # ör. Baton Rouge'da teslim verisi yok
    price_outlier = "price_outlier"
    synthetic_stock_used = "synthetic_stock_used"


EXTRACTION_FLAGS = {RiskFlag.due_date_in_past, RiskFlag.vague_quantity}
BLOCKING_FLAGS = {RiskFlag.due_date_in_past}          # öneriyi durdurur -> needs_clarification


class PipelineStatus(str, Enum):
    recommendation = "recommendation"            # tüm kontroller geçti
    missing_info = "missing_info"                # FG2: zorunlu alan eksik
    not_in_catalog = "not_in_catalog"            # FG3: güvenilir eşleşme yok
    needs_clarification = "needs_clarification"  # FG3: varyant belirsiz / tarih geçmiş
    no_purchase_needed = "no_purchase_needed"    # FG4: stok yeterli
    insufficient_data = "insufficient_data"      # FG5: sıralanabilir tedarikçi yok


class RecordRef(_Strict):
    """FOG1: bir gerekçenin dayandığı veritabanı kaydı."""
    table: Literal["products", "suppliers", "purchase_history", "inventory",
                   "requests", "request_items"]
    record_id: str = Field(min_length=1)
    field: Optional[str] = None          # ör. "unit_price", "available_qty"
    value: Optional[float | str] = None  # açıklamada kullanılan değer (izlenebilirlik kontrolü için)

    def key(self) -> tuple[str, str]:
        return (self.table, self.record_id)


def wilson_lower_bound(successes: int, n: int, z: float) -> Optional[float]:
    """Zamanında teslim oranı için Wilson skor aralığının alt sınırı (kural tabanlı, deterministik).
    z config'ten gelir (ör. %95 güven için 1,96 – istatistiksel sabit, başarı eşiği değildir)."""
    if n <= 0:
        return None
    p = successes / n
    denom = 1 + z * z / n
    centre = p + z * z / (2 * n)
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, (centre - margin) / denom)


# ---------------------------------------------------------------------------
# 0) Girdi
# ---------------------------------------------------------------------------
class RequestInput(_Strict):
    request_id: str = Field(pattern=r"^REQ-\d{4}$")
    domain: Domain
    raw_text: str = Field(min_length=1)
    input_format: InputFormat = InputFormat.email
    language: Literal["tr", "en"] = "tr"
    received_at: datetime           # göreli tarih ifadeleri buna göre çözülür


# ---------------------------------------------------------------------------
# 1) Bilgi çıkarma  (FG1, FG2)  – LLM'in kullanılabildiği adım
# ---------------------------------------------------------------------------
class ExtractedItem(_Strict):
    item_no: int = Field(ge=1)
    product_text: Optional[str] = None
    quantity: Optional[float] = Field(default=None, gt=0)   # "birkaç kutu" -> None (tahmin yok)
    unit: Optional[str] = None
    due_date: Optional[date] = None
    evidence_spans: dict[str, str] = Field(default_factory=dict)  # alan -> talepteki metin parçası
    missing_fields: list[RequiredField] = Field(default_factory=list)
    risk_flags: list[RiskFlag] = Field(default_factory=list)

    @model_validator(mode="after")
    def _consistency(self) -> "ExtractedItem":
        values = {
            RequiredField.product: self.product_text,
            RequiredField.quantity: self.quantity,
            RequiredField.unit: self.unit,
            RequiredField.due_date: self.due_date,
        }
        for f, v in values.items():
            if v is None and f not in self.missing_fields:
                raise ValueError(f"kalem {self.item_no}: '{f.value}' boş ama missing_fields içinde değil (FG2)")
            if v is not None and f in self.missing_fields:
                raise ValueError(f"kalem {self.item_no}: '{f.value}' dolu ama missing_fields içinde")
        bad = set(self.risk_flags) - EXTRACTION_FLAGS
        if bad:
            raise ValueError(f"bilgi çıkarma yalnız metin kaynaklı bayrak koyabilir: {sorted(b.value for b in bad)}")
        return self

    @computed_field  # type: ignore[prop-decorator]
    @property
    def is_complete(self) -> bool:
        return not self.missing_fields and not (set(self.risk_flags) & BLOCKING_FLAGS)


class ExtractionResult(_Strict):
    request_id: str
    produced_by: Literal["llm", "rule_baseline"]
    extractor_version: str
    items: list[ExtractedItem] = Field(min_length=1)

    @field_validator("items")
    @classmethod
    def _item_numbers(cls, v: list[ExtractedItem]) -> list[ExtractedItem]:
        if [i.item_no for i in v] != list(range(1, len(v) + 1)):
            raise ValueError("item_no değerleri 1..n ardışık olmalı")
        return v

    @computed_field  # type: ignore[prop-decorator]
    @property
    def is_multi_item(self) -> bool:
        return len(self.items) > 1


# ---------------------------------------------------------------------------
# 2) Ürün eşleştirme  (FG3)  – kalem başına
# ---------------------------------------------------------------------------
class MatchCandidate(_Strict):
    product_id: str
    product_name: str
    score: float = Field(ge=0.0, le=1.0)


class MatchResult(_Strict):
    request_id: str
    item_no: int = Field(ge=1)
    produced_by: Literal["llm", "lexical_baseline", "embedding"]
    method_version: str
    query_text: str
    candidates: list[MatchCandidate] = Field(default_factory=list)  # skora göre azalan
    threshold: float = Field(ge=0.0, le=1.0)   # config'den gelir; dev setinde belirlenir
    status: Literal["matched", "not_in_catalog", "ambiguous_variant"]
    selected_product_id: Optional[str] = None
    clarification_needed: Optional[RequiredField] = None   # ör. variant

    @field_validator("candidates")
    @classmethod
    def _sorted_desc(cls, v: list[MatchCandidate]) -> list[MatchCandidate]:
        if any(a.score < b.score for a, b in zip(v, v[1:])):
            raise ValueError("candidates skora göre azalan sırada olmalı")
        return v

    @model_validator(mode="after")
    def _status_rules(self) -> "MatchResult":
        top = self.candidates[0] if self.candidates else None
        if self.status == "matched":
            if self.selected_product_id is None or top is None:
                raise ValueError("matched durumunda selected_product_id ve aday zorunlu")
            if self.selected_product_id != top.product_id:
                raise ValueError("seçilen ürün en yüksek skorlu aday olmalı")
            if top.score < self.threshold:
                raise ValueError("eşik altı skor 'matched' olamaz (FG3)")
        elif self.selected_product_id is not None:
            raise ValueError(f"{self.status} durumunda ürün seçilemez (tahmin yok)")
        if self.status == "ambiguous_variant" and self.clarification_needed is None:
            raise ValueError("ambiguous_variant için clarification_needed belirtilmeli")
        return self


# ---------------------------------------------------------------------------
# 3) İhtiyaç analizi  (FG4)  – %100 kural tabanlı, kalem başına
# ---------------------------------------------------------------------------
class NeedAnalysisResult(_Strict):
    request_id: str
    item_no: int = Field(ge=1)
    produced_by: Literal["rule"] = "rule"
    rule_version: str
    product_id: str
    unit: str
    requested_qty: float = Field(gt=0)
    available_qty: float = Field(ge=0)
    inventory_ref: RecordRef
    inventory_is_synthetic: bool
    net_need: float = Field(ge=0)

    @model_validator(mode="after")
    def _formula(self) -> "NeedAnalysisResult":
        expected = max(0.0, self.requested_qty - self.available_qty)
        if abs(self.net_need - expected) > 1e-9:
            raise ValueError(f"net_need = max(0, talep − kullanılabilir stok) = {expected} olmalı")
        if self.inventory_ref.table != "inventory":
            raise ValueError("inventory_ref 'inventory' tablosuna işaret etmeli")
        return self

    @computed_field  # type: ignore[prop-decorator]
    @property
    def purchase_required(self) -> bool:
        return self.net_need > 0


# ---------------------------------------------------------------------------
# 4) Tedarikçi karşılaştırma  (FG5)  – %100 kural tabanlı, kalem başına
# ---------------------------------------------------------------------------
Criterion = Literal["price", "lead_time", "on_time_rate"]


class SupplierWeights(_Strict):
    """Kullanıcı tarafından ayarlanabilir ağırlıklar; toplamı 1 olmalı."""
    price: float = Field(ge=0)
    lead_time: float = Field(ge=0)
    on_time_rate: float = Field(ge=0)

    @model_validator(mode="after")
    def _sum_to_one(self) -> "SupplierWeights":
        s = self.price + self.lead_time + self.on_time_rate
        if abs(s - 1.0) > 1e-6:
            raise ValueError(f"ağırlıkların toplamı 1 olmalı (şu an {s})")
        return self


class SupplierMetrics(_Strict):
    supplier_id: str
    n_orders: int = Field(ge=1)
    mean_unit_price: Optional[float] = Field(default=None, ge=0)
    mean_lead_time_days: Optional[float] = None
    n_delivery_records: int = Field(ge=0)
    n_not_late: int = Field(default=0, ge=0)
    on_time_rate: Optional[float] = Field(default=None, ge=0, le=1)
    on_time_rate_wilson_lb: Optional[float] = Field(default=None, ge=0, le=1)
    evidence: list[RecordRef] = Field(min_length=1)   # purchase_history satırları

    @model_validator(mode="after")
    def _rates(self) -> "SupplierMetrics":
        if self.n_not_late > self.n_delivery_records:
            raise ValueError("n_not_late > n_delivery_records olamaz")
        if self.n_delivery_records == 0 and (self.on_time_rate is not None or self.on_time_rate_wilson_lb is not None):
            raise ValueError("teslim kaydı yoksa oran hesaplanamaz")
        if self.n_delivery_records > 0 and self.on_time_rate is not None:
            if abs(self.on_time_rate - self.n_not_late / self.n_delivery_records) > 1e-9:
                raise ValueError("on_time_rate = n_not_late / n_delivery_records olmalı")
        if (self.on_time_rate_wilson_lb is not None and self.on_time_rate is not None
                and self.on_time_rate_wilson_lb > self.on_time_rate + 1e-9):
            raise ValueError("Wilson alt sınırı ham orandan büyük olamaz")
        return self


class SupplierScore(_Strict):
    rank: int = Field(ge=1)
    supplier_id: str
    total_score: float
    component_scores: dict[Criterion, float]       # normalize edilmiş [0,1], yüksek = iyi
    missing_criteria: list[Criterion] = Field(default_factory=list)
    metrics: SupplierMetrics


class ExcludedSupplier(_Strict):
    supplier_id: str
    reason: Literal["distribution_center", "insufficient_history", "unit_mismatch", "no_price"]


class SupplierRankingResult(_Strict):
    request_id: str
    item_no: int = Field(ge=1)
    produced_by: Literal["rule"] = "rule"
    rule_version: str
    product_id: str
    weights: SupplierWeights
    normalization: Literal["min_max", "rank"] = "min_max"
    on_time_measure: Literal["raw_rate", "wilson_lb"] = "raw_rate"
    tie_break: str = "lower_mean_unit_price, then supplier_id"
    ranked: list[SupplierScore]
    excluded: list[ExcludedSupplier] = Field(default_factory=list)
    baseline_cheapest_supplier_id: Optional[str] = None   # H5: yalnız fiyat karşılaştırması

    @model_validator(mode="after")
    def _ranks_contiguous(self) -> "SupplierRankingResult":
        if [s.rank for s in self.ranked] != list(range(1, len(self.ranked) + 1)):
            raise ValueError("rank değerleri 1..n ardışık olmalı")
        if any(a.total_score < b.total_score for a, b in zip(self.ranked, self.ranked[1:])):
            raise ValueError("ranked listesi total_score'a göre azalan olmalı")
        if {s.supplier_id for s in self.ranked} & {e.supplier_id for e in self.excluded}:
            raise ValueError("bir tedarikçi hem sıralı hem dışlanmış olamaz")
        return self


# ---------------------------------------------------------------------------
# 5a) Onay seviyesi – kural tabanlı (Lio/Didero'daki bütçe/risk onayından esinli)
# ---------------------------------------------------------------------------
class ApprovalPolicy(_Strict):
    """config/settings.yaml -> approval. Değerler kurum politikasıdır, başarı eşiği değildir.
    None bırakılırsa ilgili kural 'policy_not_configured' tetikler (güvenli taraf)."""
    amount_limit: Optional[float] = Field(default=None, gt=0)       # para birimi: currency
    currency: str = "USD"
    min_delivery_records: Optional[int] = Field(default=None, ge=1)
    wilson_z: float = Field(default=1.96, gt=0)                     # istatistiksel sabit


ApprovalTrigger = Literal["amount_over_limit", "low_supplier_history", "single_supplier",
                          "synthetic_stock_used", "policy_not_configured"]


class ApprovalAssessment(_Strict):
    produced_by: Literal["rule"] = "rule"
    rule_version: str
    estimated_amount: Optional[float] = Field(default=None, ge=0)   # net_need × 1. tedarikçi ort. fiyatı
    currency: str = "USD"
    triggers: list[ApprovalTrigger] = Field(default_factory=list)
    tier: Literal["standard", "manager_required"]

    @model_validator(mode="after")
    def _tier_matches(self) -> "ApprovalAssessment":
        need_manager = bool(set(self.triggers) - {"synthetic_stock_used"})
        if need_manager and self.tier != "manager_required":
            raise ValueError("tetikleyici varken onay seviyesi 'manager_required' olmalı")
        if not need_manager and self.tier != "standard":
            raise ValueError("yönetici onayı tetikleyicisi yokken seviye 'standard' olmalı")
        return self


# ---------------------------------------------------------------------------
# 5b) Açıklama + kalem önerisi + talep önerisi  (FOG1, FG6)
# ---------------------------------------------------------------------------
class ExplanationItem(_Strict):
    text: str = Field(min_length=1)
    refs: list[RecordRef] = Field(min_length=1)   # dayanaksız cümle olamaz (FOG1)
    uses_synthetic_data: bool = False


class ItemRecommendation(_Strict):
    item_no: int = Field(ge=1)
    status: PipelineStatus
    message: str
    extraction: ExtractedItem
    match: Optional[MatchResult] = None
    need: Optional[NeedAnalysisResult] = None
    ranking: Optional[SupplierRankingResult] = None
    approval: Optional[ApprovalAssessment] = None
    risk_flags: list[RiskFlag] = Field(default_factory=list)   # çıkarım + karar bayrakları birleşik
    explanation: list[ExplanationItem] = Field(default_factory=list)

    @model_validator(mode="after")
    def _status_consistency(self) -> "ItemRecommendation":
        s, ex = self.status, self.extraction
        if ex.item_no != self.item_no or any(
                x is not None and x.item_no != self.item_no for x in (self.match, self.need, self.ranking)):
            raise ValueError("tüm alt sonuçlar aynı item_no'ya ait olmalı")
        if not set(ex.risk_flags) <= set(self.risk_flags):
            raise ValueError("çıkarım bayrakları kalem bayraklarına taşınmalı")
        if s == PipelineStatus.missing_info and not ex.missing_fields:
            raise ValueError("missing_info ama kalemde eksik alan yok")
        if s == PipelineStatus.not_in_catalog and (self.match is None or self.match.status != "not_in_catalog"):
            raise ValueError("not_in_catalog için eşleştirme sonucu gerekli")
        if s == PipelineStatus.no_purchase_needed and (self.need is None or self.need.purchase_required):
            raise ValueError("no_purchase_needed için net_need = 0 olmalı")
        if s == PipelineStatus.recommendation:
            if not (ex.is_complete and self.match and self.match.status == "matched"
                    and self.need and self.need.purchase_required and self.ranking
                    and self.ranking.ranked and self.approval and self.explanation):
                raise ValueError("öneri için tüm adımlar, onay seviyesi ve açıklama dolu olmalı")
        elif self.ranking is not None or self.approval is not None:
            raise ValueError("öneri dışı durumlarda sıralama/onay seviyesi üretilmez")
        return self


class Recommendation(_Strict):
    schema_version: Literal["0.2"] = SCHEMA_VERSION
    request_id: str
    items: list[ItemRecommendation] = Field(min_length=1)
    requires_human_approval: Literal[True] = True
    auto_order: Literal[False] = False            # FG6: sistem asla sipariş vermez
    created_at: datetime

    @field_validator("items")
    @classmethod
    def _item_numbers(cls, v: list[ItemRecommendation]) -> list[ItemRecommendation]:
        if [i.item_no for i in v] != list(range(1, len(v) + 1)):
            raise ValueError("item_no değerleri 1..n ardışık olmalı")
        return v

    @computed_field  # type: ignore[prop-decorator]
    @property
    def overall_status(self) -> Literal["all_recommended", "partial", "none_recommended"]:
        n = sum(i.status == PipelineStatus.recommendation for i in self.items)
        return "all_recommended" if n == len(self.items) else ("none_recommended" if n == 0 else "partial")

    @computed_field  # type: ignore[prop-decorator]
    @property
    def approval_tier(self) -> Optional[Literal["standard", "manager_required"]]:
        tiers = [i.approval.tier for i in self.items if i.approval]
        if not tiers:
            return None
        return "manager_required" if "manager_required" in tiers else "standard"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def all_refs(self) -> list[RecordRef]:
        seen, out = set(), []
        for it in self.items:
            for e in it.explanation:
                for r in e.refs:
                    if r.key() not in seen:
                        seen.add(r.key())
                        out.append(r)
        return out


# ---------------------------------------------------------------------------
# 6) İnsan kararı + RFQ taslağı  (FG6)
# ---------------------------------------------------------------------------
class RFQDraft(_Strict):
    """Onaylanan tedarikçiye gönderilmek üzere KOPYALANABİLİR teklif isteme taslağı.
    Sabit şablonla, veritabanı kayıtlarından üretilir; dil modeli kullanılmaz; sistem göndermez."""
    request_id: str
    item_no: int = Field(ge=1)
    produced_by: Literal["template"] = "template"
    template_version: str
    supplier_id: str
    product_id: str
    quantity: float = Field(gt=0)                 # = need.net_need (veya kullanıcının düzelttiği miktar)
    unit: str
    due_date: Optional[date] = None
    subject: str = Field(min_length=1)
    body: str = Field(min_length=1)
    refs: list[RecordRef] = Field(min_length=1)   # en az ürün ve tedarikçi kaydı
    status: Literal["draft"] = "draft"
    sent: Literal[False] = False                  # FG6

    @model_validator(mode="after")
    def _refs_cover(self) -> "RFQDraft":
        keys = {r.key() for r in self.refs}
        if ("products", self.product_id) not in keys or ("suppliers", self.supplier_id) not in keys:
            raise ValueError("RFQ taslağı ürün ve tedarikçi kaydına atıf yapmalı (FOG1)")
        return self


class ItemDecision(_Strict):
    item_no: int = Field(ge=1)
    decision: Literal["accepted", "rejected", "modified"]
    chosen_supplier_id: Optional[str] = None
    final_quantity: Optional[float] = Field(default=None, gt=0)
    rfq_draft: Optional[RFQDraft] = None

    @model_validator(mode="after")
    def _rfq_rules(self) -> "ItemDecision":
        if self.decision == "rejected" and (self.rfq_draft or self.chosen_supplier_id):
            raise ValueError("reddedilen kalem için tedarikçi/RFQ olmaz")
        if self.rfq_draft is not None:
            if self.chosen_supplier_id is None or self.rfq_draft.supplier_id != self.chosen_supplier_id:
                raise ValueError("RFQ taslağı yalnız kullanıcının seçtiği tedarikçi için üretilir")
            if self.rfq_draft.item_no != self.item_no:
                raise ValueError("RFQ taslağı aynı kaleme ait olmalı")
        return self


class HumanDecision(_Strict):
    """Satın alma sorumlusunun kararı. Kabul yalnızca önerinin kabul edildiğini gösterir."""
    request_id: str
    reviewer: str
    reviewer_role: Literal["buyer", "manager"]
    items: list[ItemDecision] = Field(min_length=1)
    comment: Optional[str] = None
    decided_at: datetime
    order_created: Literal[False] = False         # FG6


def check_decision_against(rec: Recommendation, dec: HumanDecision) -> None:
    """Öneri ile karar arasındaki çapraz kurallar (entegrasyonda çağrılır)."""
    if rec.request_id != dec.request_id:
        raise ValueError("request_id uyuşmuyor")
    by_no = {i.item_no: i for i in rec.items}
    for d in dec.items:
        it = by_no.get(d.item_no)
        if it is None:
            raise ValueError(f"kalem {d.item_no} öneride yok")
        if d.decision != "rejected" and it.status != PipelineStatus.recommendation:
            raise ValueError(f"kalem {d.item_no}: öneri üretilmemiş kalem kabul edilemez")
        if it.approval and it.approval.tier == "manager_required" and d.decision != "rejected" \
                and dec.reviewer_role != "manager":
            raise ValueError(f"kalem {d.item_no}: yönetici onayı gerekli")
        if d.chosen_supplier_id and it.ranking and \
                d.chosen_supplier_id not in {s.supplier_id for s in it.ranking.ranked}:
            raise ValueError(f"kalem {d.item_no}: seçilen tedarikçi sıralamada yok")


# ---------------------------------------------------------------------------
# Test seti satırı (requests + request_items tabloları ile birebir; JSONL)
# ---------------------------------------------------------------------------
class LabeledItem(_Strict):
    item_no: int = Field(ge=1)
    gold_product_text: Optional[str] = None
    gold_product_id: Optional[str] = None
    gold_quantity: Optional[float] = Field(default=None, gt=0)
    gold_unit: Optional[str] = None
    gold_due_date: Optional[date] = None
    gold_missing_fields: list[RequiredField] = Field(default_factory=list)
    gold_risk_flags: list[RiskFlag] = Field(default_factory=list)
    gold_expected_outcome: Literal["recommendation", "missing_info", "not_in_catalog",
                                   "needs_clarification", "no_purchase_needed"]
    gold_net_need: Optional[float] = Field(default=None, ge=0)

    @model_validator(mode="after")
    def _gold_rules(self) -> "LabeledItem":
        o = self.gold_expected_outcome
        if not set(self.gold_risk_flags) <= EXTRACTION_FLAGS:
            raise ValueError("altın etikette yalnız metinden görülebilen bayraklar olur")
        if o == "not_in_catalog" and self.gold_product_id is not None:
            raise ValueError("katalog dışı kalemde gold_product_id boş olmalı")
        if o == "missing_info" and not self.gold_missing_fields:
            raise ValueError("missing_info için gold_missing_fields dolu olmalı")
        if o in ("recommendation", "no_purchase_needed") and self.gold_net_need is None:
            raise ValueError("bu senaryoda elle hesaplanmış gold_net_need zorunlu")
        if o == "no_purchase_needed" and self.gold_net_need != 0:
            raise ValueError("no_purchase_needed ise gold_net_need = 0")
        if o == "recommendation" and not (self.gold_net_need and self.gold_net_need > 0):
            raise ValueError("recommendation ise gold_net_need > 0")
        return self


class LabeledRequest(_Strict):
    request_id: str = Field(pattern=r"^REQ-\d{4}$")
    domain: Domain
    raw_text: str
    input_format: InputFormat = InputFormat.email
    language: Literal["tr", "en"] = "tr"
    received_at: datetime
    scenario_type: Literal["normal", "missing_field", "out_of_catalog", "ambiguous_variant",
                           "stock_sufficient", "past_due_date", "multi_item"]
    items: list[LabeledItem] = Field(min_length=1)
    split: Literal["dev", "test"] = "test"
    text_status: Literal["draft", "human_written", "reviewed"] = "draft"
    annotator: Optional[str] = None
    second_annotator: Optional[str] = None
    is_synthetic: bool = True
    notes: Optional[str] = None

    @model_validator(mode="after")
    def _items(self) -> "LabeledRequest":
        if [i.item_no for i in self.items] != list(range(1, len(self.items) + 1)):
            raise ValueError("item_no değerleri 1..n ardışık olmalı")
        if (self.scenario_type == "multi_item") != (len(self.items) > 1):
            raise ValueError("multi_item senaryosu ≥2 kalem, diğerleri tek kalem olmalı")
        return self


__all__ = [
    "SCHEMA_VERSION", "Domain", "InputFormat", "RequiredField", "RiskFlag", "PipelineStatus",
    "RecordRef", "wilson_lower_bound", "RequestInput", "ExtractedItem", "ExtractionResult",
    "MatchCandidate", "MatchResult", "NeedAnalysisResult", "SupplierWeights", "SupplierMetrics",
    "SupplierScore", "ExcludedSupplier", "SupplierRankingResult", "ApprovalPolicy",
    "ApprovalAssessment", "ExplanationItem", "ItemRecommendation", "Recommendation", "RFQDraft",
    "ItemDecision", "HumanDecision", "check_decision_against", "LabeledItem", "LabeledRequest",
]
```
</details>

`io_utils.py` içinde ortak yardımcılar yaz:
- `start_run(conn, step, script, params) -> run_id` / `finish_run(...)`: `etl_runs` tablosuna seed, girdi dosyası sha256, satır sayıları ve `git rev-parse HEAD` yazar.
- `write_latex_table(df, path, caption, label)`: `booktabs` biçiminde (`\toprule…\bottomrule`), Türkçe başlıklı, sayıları Türkçe biçimde (binlik ayırıcı nokta, ondalık virgül) yazan, `table` ortamı dahil tam `.tex` parçası.
- `log_rule(log, rule_id, description, rows_before, rows_after)`: temizleme kuralı günlüğü.

## 2. Aşamalar

Her aşama: script + test + `reports/<aşama>/` çıktıları + commit (`git commit -m "İP4: <aşama özeti>"`).

### Aşama 0 – Veri indirme (scripts/00_download.py)
Verileri ben klasöre koymayacağım; sen resmî kaynaklardan indir. Kaynaklar (`config/sources.yaml` içine yaz):

| anahtar | veri seti | portal / kimlik | indirme adresi |
|---|---|---|---|
| `usaid` | USAID Supply Chain Shipment Pricing Data | data.usaid.gov, Socrata `a3rc-nmf6` (son veri güncellemesi Kasım 2020) | **Elle konuldu** – data.usaid.gov Şubat 2025'te kapandı. Dosya, resmî adresin Internet Archive kopyasından alındı ve `data/raw/usaid.csv` olarak yerinde: `manual_source_url: https://web.archive.org/web/20250129185137id_/https://data.usaid.gov/api/views/a3rc-nmf6/rows.csv?accessType=DOWNLOAD`, `archived_at: 2025-01-29`, `expected_sha256: c9ca9530539e7dbf37b377f3fcd383e1faa81c8e41c707e280b20a485508a537`, 10.324 satır × 33 sütun. Lisans: AmeriGEOSS metadata'sında CC BY-ND 4.0, "rights" alanında CC-BY + kaynak ortağa atıf; `provenance.md`'ye ikisini de yaz, birini seçme. **Not:** bu kopyada sütun başlıkları küçük harf (`project code`, `pq #` …); `column_map.yaml` eşlemesini büyük/küçük harfe duyarsız yap. |
| `br_current` | City of Baton Rouge – Purchase Orders and Contracts (Ekim 2017 ve sonrası, canlı veri) | data.brla.gov, Socrata `2ung-w7t4` | `https://data.brla.gov/api/v3/views/2ung-w7t4/export.csv?accessType=DOWNLOAD` |
| `br_legacy` | City of Baton Rouge – Legacy Purchase Orders (15 Eylül 2017'ye kadar, donmuş) | data.brla.gov, Socrata `54bn-2sqf` | `https://data.brla.gov/api/v3/views/54bn-2sqf/export.csv?accessType=DOWNLOAD` |

Katalog sayfaları (adres değişirse buradan güncel bağlantıyı bul): https://catalog.data.gov/dataset/purchase-orders-and-contracts , https://catalog.data.gov/dataset/legacy-purchase-orders , https://data.amerigeoss.org/dataset/supply-chain-shipment-pricing-data

Kurallar:
1. `requests` ile, zaman aşımı + 3 yeniden deneme, akış (stream) halinde indir. Hedefler: `data/raw/usaid.csv`, `data/raw/br_current.csv`, `data/raw/br_legacy.csv`. Dosya zaten varsa ve sha256 aynıysa yeniden indirme. Baton Rouge dosyaları büyük olabilir (yüzlerce MB); ilerlemeyi göster.
2. `/api/v3/.../export.csv` hata verirse sırayla şunları dene: `https://data.brla.gov/api/views/<id>/rows.csv?accessType=DOWNLOAD`, sonra SODA sayfalama `https://data.brla.gov/resource/<id>.csv?$limit=50000&$offset=N&$order=:id`. Giriş, captcha ya da 403 alırsan **dur**, hangi adresin neden başarısız olduğunu yaz ve dosyayı benim `data/raw/` içine koymamı iste. Kaggle veya üçüncü taraf aynalardan **indirme**.
   - **USAID istisnası:** `usaid` için indirme deneme. `data/raw/usaid.csv` yoksa dur ve koymamı iste. Varsa yalnızca sha256'sını, satır/sütun sayısını hesapla; `params_json.url` alanına `config/sources.yaml` içindeki `usaid.manual_source_url` değerini (ben vereceğim) yaz, `http_status` alanını `null` bırak.
3. Her dosya için `etl_runs` tablosuna (veritabanı henüz yoksa önce `data/raw/MANIFEST.json`'a, Aşama D'de tabloya aktar) `step='download'`, `input_file`, `input_sha256`, `rows_out` yaz. `params_json` alanına `{"url": ..., "socrata_id": ..., "downloaded_at_utc": ..., "http_status": ..., "bytes": ..., "portal_last_modified": ...}` yaz. `portal_last_modified` değerini `https://data.brla.gov/api/views/<id>.json` metadata'sındaki `rowsUpdatedAt` alanından al (USAID için `"2020-11"` sabit yaz). Aynı metadata'dan sütun listesini `data/interim/<anahtar>_columns.json` olarak kaydet (git'e girmez). Bu dosyaya cinsiyet/etnik köken sütunlarının adlarını **yazma**; onları yalnızca `dropped_sensitive_count` sayısı olarak belirt. `reports/` altına sütun adı listesi koyma.
4. **FOG4:** Cinsiyet ve etnik köken sütunlarını indirme sonrası ilk okumada düşür. Kesin liste (resmî `columns.json` şemasından doğrulandı; `pandas.read_csv(usecols=...)` ile bu sütunları hiç okuma):
   - `br_current` (2ung-w7t4): `GENDER`, `ETHNICITY`, `MINORITY`, `DISADVANTAGED`, `DISABLED VETERAN`, `SB DISABLED VET`, `SB MINORITY`, `SB MINORITY WOMAN`, `SB NON-MINORITY`, `SB DISADVANTAGED`, `SB VETERAN`, `SB WOMAN` (son 10'u cinsiyet/etnik köken/engellilik bilgisini dolaylı taşıyan bayraklar).
   - `br_legacy` (54bn-2sqf): `VENDOR MINORITY CODE`, `VENDOR MINORITY DESCRIPTION`, ayrıca kişisel veri olduğu için `VENDOR CONTACT NAME`, `VENDOR CONTACT TITLE`, `VENDOR CONTACT PHONE`, `VENDOR CONTACT EXTENSION`, `INPUT BY`, `PURCHASING AGENT`.
   - Kayıt tipi sütunu her iki sette `RECORD TYPE` (H/D). `SOLE` değeri `br_current`'ta büyük olasılıkla `VENDOR TYPE` sütunundadır, doğrula. `br_legacy`'de vendor type sütunu yok: SOLE dışlamasını `VENDOR NAME 1` eşleşmesiyle `br_current`'tan aktarmayı öner ve ONAY NOKTASI 0'da sor. İndirilen ham CSV `data/raw` altında kalabilir (git'e girmez), ama bu sütunları hiçbir ara dosyaya, rapora ya da veritabanına taşıma.
5. **Ara raporla karşılaştırma:**
   - USAID'de beklenen 10.324 satır × 33 sütun. Veri 2020'den beri güncellenmediği için birebir tutmalı; tutmazsa farkı göster.
   - Ara raporda kullanılan Baton Rouge dosyası 343.519 satır (H 92.733 / D 250.786), 4.035 tedarikçi. Hangi Socrata veri setinden alındığı kesin değil.
     - Her iki BR veri seti için satır sayısı, H/D dağılımı, tedarikçi sayısı ve sipariş tarihi aralığını hesapla.
     - Hangisinin (ya da birleşiminin) ara rapor rakamlarına yakın olduğunu bul.
     - Canlı veri seti (`2ung-w7t4`) o tarihten beri büyümüş olabilir. Sipariş veya kayıt tarihine göre kümülatif satır sayısının 343.519'a ulaştığı tarihi ara. Tam eşleşen bir kesim tarihi bulursan bunu `br_snapshot_cutoff` olarak öner, bulamazsan en yakın tarihi ve farkı göster.
   - Ofis kategorisi sayısını (~9.800 kalem) Aşama C'de bu kesimle yeniden karşılaştıracağız.
6. **Rapor çıktıları (`reports/00_download/`):**
   - `provenance.md`: her dosya için kaynak, Socrata kimliği, adres, indirme tarihi (UTC), sha256, bayt, portalın son güncelleme tarihi ve lisans/kullanım koşulu alanı.
   - `tab_data_provenance.tex`: kaynak | kimlik | indirme tarihi | satır | sütun.
   - `tab_interim_vs_download.tex`: ölçüt | ara rapor | yeni indirme | fark.
   - `paragraph.tex`: verilerin ne zaman ve nereden alındığını, canlı veri setinin bir kesim tarihine sabitlendiğini anlatan paragraf. "Seçildi" ifadesini kullanma.
7. **ONAY NOKTASI 0:** Karşılaştırma tablosunu ve önerdiğin BR veri seti + kesim tarihini göster. Onayımdan sonra `config/settings.yaml` → `br_source` (`br_current`/`br_legacy`/`both`) ve `br_snapshot_cutoff` alanlarını doldur. Sonraki aşamalar `Baton Rouge.xlsx` yerine bu CSV'leri ve bu kesimi kullansın (`br_raw.parquet` dönüşümü aynı kalır, yalnız girdi CSV olur).


### Aşama A – Profil (scripts/00_profile.py)
- `usaid.csv`: beklenen 10.324 satır, 33 sütun. Beklenen sütunlar: `ID, Project Code, PQ #, PO / SO #, ASN/DN #, Country, Managed By, Fulfill Via, Vendor INCO Term, Shipment Mode, PQ First Sent to Client Date, PO Sent to Vendor Date, Scheduled Delivery Date, Delivered to Client Date, Delivery Recorded Date, Product Group, Sub Classification, Vendor, Item Description, Molecule/Test Type, Brand, Dosage, Dosage Form, Unit of Measure (Per Pack), Line Item Quantity, Line Item Value, Pack Price, Unit Price, Manufacturing Site, First Line Designation, Weight (Kilograms), Freight Cost (USD), Line Item Insurance (USD)`. Gerçek sütunlar farklıysa farkı listele.
- Baton Rouge (Aşama 0'da onaylanan kaynak ve kesim tarihiyle; CSV): **bir kez** oku, cinsiyet/etnik köken sütunlarını hemen düşür, kesim tarihini uygula, `data/interim/br_raw.parquet` olarak kaydet; sonraki adımlar parquet'ten okusun. Ara rapordaki dosya için beklenen: 343.519 satır (H başlık 92.733, D kalem 250.786), 4.035 tedarikçi. Kayıt tipi (H/D) sütununu, PO numarası, tarih, tedarikçi, ürün açıklaması, miktar, birim fiyat sütunlarını ve `SOLE` değerinin geçtiği sütunu tespit et.
- Her iki veri için: sütun adı, dtype, boş oranı, benzersiz değer sayısı, 3 örnek değer (kişisel/hassas sütunlar hariç).
- **Rapor çıktıları:** `reports/01_profile/usaid_columns.csv`, `br_columns.csv`, `tab_usaid_profile.tex`, `tab_br_profile.tex` (yalnız projede kullanılan sütunlar), `data_card_usaid.md`, `data_card_br.md` (kaynak, lisans/erişim yeri için boş alan, satır/sütun, kapsam, bilinen kısıtlar, kişisel veri durumu, hangi FG'yi desteklediği), `paragraph.tex` (2 paragraf Türkçe veri tanımı).
- **ONAY NOKTASI 1:** `config/column_map.yaml` için önerdiğin eşlemeyi (özellikle Baton Rouge) ve tespit ettiğin hassas sütunları göster, onayımı bekle.

### Aşama B – USAID temizleme (scripts/01_clean_usaid.py)
Kurallar (her biri `log_rule` ile, öncesi/sonrası satır sayısıyla):
- U1 Tarihler (`2-Jun-06` biçimi) ISO `YYYY-MM-DD`'ye; `"Date Not Captured"`, `"N/A - From RDC"` vb. → NULL; kaç değerin NULL'a döndüğünü sütun bazında say.
- U2 `order_date = PO Sent to Vendor Date`, `scheduled_delivery_date = Scheduled Delivery Date`, `actual_delivery_date = Delivered to Client Date`.
- U3 `scheduled < order_date` veya `actual < order_date` olan satırlarda `order_date` NULL yapılır (satır korunur, teslim oranı hesabı etkilenmez), sayısı raporlanır.
- U4 Birim tutarlılığı: `quantity = Line Item Quantity` (paket), `unit = 'pack'`, `unit_price = Pack Price` (paket fiyatı; `Unit Price` paket içi birim fiyatıdır, karıştırma), `pack_size = Unit of Measure (Per Pack)`.
- U5 `quantity <= 0` satırlar dışlanır; `Pack Price == 0` satırlar korunur ama `unit_price` NULL yapılır ve sayılır.
- U6 `Weight`/`Freight`/`Insurance` sütunlarındaki metinsel değerler ("See ASN-…", "Freight Included in Commodity Cost") yüklenmez (kapsam dışı).
- U7 Ürün anahtarı: `Item Description` (normalize) + `Dosage Form` + `pack_size`; `category = Product Group`, `subcategory = Sub Classification`, `brand = Brand`, doz/form `attributes_json`'a.
- U8 Tedarikçi: `Vendor` normalize; `SCMS from RDC` → `distribution_center`, `include_in_ranking=0`, `exclusion_reason='distribution_center'`. `Fulfill Via` → `direct_drop`/`from_rdc`.
- U9 Tam yinelenen satırlar dışlanır.
- Doğrulama: teslim durum dağılımını (erken / tam gün / geç) yeniden hesapla ve ara rapordaki değerlerle (%27,3 / %61,3 / %11,5) karşılaştır; farkı açıkla (örneğin hangi satır alt kümesi üzerinden hesaplandığı).
- **Rapor çıktıları (`reports/02_clean_usaid/`):** `cleaning_log.csv`, `tab_cleaning_usaid.tex` (kural | açıklama | önce | sonra | etkilenen), `tab_delivery_status.tex` (tüm satırlar / RDC hariç ayrı sütunlar), `fig_lead_time_hist.png`, `paragraph.tex`.

### Aşama C – Baton Rouge ofis alt kümesi (scripts/02_clean_baton_rouge.py)
- B1 `SOLE` kayıtları dışlanır (sayı raporlanır, kimlik raporlanmaz).
- B2 D (kalem) satırları, aynı PO numaralı H (başlık) satırıyla birleştirilir: tarih ve tedarikçi başlıktan, ürün/miktar/fiyat kalemden. Eşleşmeyen kalemler sayılıp dışlanır.
- B3 Ofis malzemesi / yazıcı sarfı filtresi: varsa ürün/emtia kodu sütunu, yoksa `config/settings.yaml` → `office_keywords` (ör. paper, copy, toner, ink, cartridge, pen, pencil, marker, folder, envelope, staple, binder, label, tape, notebook, file, clip). Hedef ~9.800 kalem civarı. **ONAY NOKTASI 2:** anahtar kelime başına eşleşen satır sayısını ve her kelimeden 10 örnek açıklamayı göster; yanlış pozitif kelimeleri birlikte çıkaralım.
- B4 Açıklama normalizasyonu (`text_norm.py`): büyük/küçük harf, noktalama, kısaltma sözlüğü (`WHT→white`, `BLK→black`, `CART→cartridge`, `PKG→package`, `8.5X11→letter size` …; sözlük config'te), sayı-birim ayrıştırma. Ham metin `name_raw`'da korunur.
- B5 Birim: kalem birim sütunu varsa kanonik birime (`each`, `box`, `pack`, `ream`, `case`, `cartridge`) eşlenir; eşlenemeyenler `unknown` olarak sayılır ve katalog dışı bırakılır.
- B6 `quantity <= 0` veya `unit_price < 0` dışlanır; aynı ürün için fiyat aykırı değerleri (IQR dışı) **silinmez**, yalnız işaretlenir ve sayılır.
- B7 Ürün kataloğu: aynı `name_norm + base_unit` tek ürün. Tedarikçi başına ürün sayısı ve ürün başına tedarikçi sayısını hesapla.
- **Rapor çıktıları (`reports/03_clean_br/`):** `cleaning_log.csv`, `tab_cleaning_br.tex`, `tab_office_keywords.tex` (kelime | satır), `abbrev_dictionary.csv`, `tab_br_catalog_summary.tex`, `paragraph.tex` (FOG4 gereği çıkarılan sütun/kayıt türlerini **genel ifadeyle** anlatan cümle dahil).

### Aşama D – SQLite yükleme (scripts/03_load_db.py)
- `data/processed/tedariq.db` sıfırdan oluşturulur, `PRAGMA foreign_keys=ON`, `sql/schema.sql` çalıştırılır.
- Kimlikler: `USA-P00001`, `USA-S0001`, `USA-L-<ID>`, `BRO-P00001`, `BRO-S0001`, `BRO-L-<PO>-<satır>`; deterministik (sıralı) atanır.
- Yükleme sonrası: `PRAGMA integrity_check`, `PRAGMA foreign_key_check`, tablo başına satır sayısı, `v_data_provenance` çıktısı.
- **Rapor çıktıları (`reports/04_database/`):** `tab_row_counts.tex` (tablo × domain × gerçek/sentetik), `er_diagram.mmd` (Mermaid ER: 5 ana tablo + `request_items` + `etl_runs`, PK/FK'ler), `er_diagram.tex` (TikZ veya `\verb` olmadan derlenebilir basit kutu-ok çizimi; derlenemezse yalnız .mmd bırak ve söyle), `tab_schema_tables.tex` (tablo | amaç | ilgili gereksinim | kaynak), `paragraph.tex`.

### Aşama E – Sentetik stok (scripts/04_make_synthetic_inventory.py)
Yöntem `coverage_bucket_v1` (deterministik, gerçek siparişlerden türetilmiş):
1. Her ürün için gerçek (`is_synthetic=0`) sipariş satırlarından `typical_order_qty = medyan(quantity)` hesapla. Gerçek sipariş sayısı `min_real_orders_for_inventory`'den az olan ürünlere stok kaydı üretme (sayısını raporla).
2. Senaryo kovası: `bucket = int(sha256(f"{seed}:{product_id}").hexdigest(), 16) % 3` → 0=`zero`, 1=`partial`, 2=`sufficient`.
3. `on_hand_qty = round_half_up(typical_order_qty × coverage_factors[bucket])` (Python'un `round()` fonksiyonunu kullanma: `round(0.5) = 0` olduğu için `partial` stok sıfıra düşebilir; `math.floor(x + 0.5)` kullan ve testini yaz), `reserved_qty = 0`, `snapshot_date = settings.snapshot_date`, `location_id='MAIN'`, `unit = products.base_unit`.
4. `is_synthetic=1`, `generation_method='coverage_bucket_v1'`, `generation_seed=seed`, `stock_scenario=<kova>`, `derived_from_json = {"po_line_ids": [...en fazla 20...], "n_orders": n, "typical_order_qty": x, "coverage_factor": f}`.
5. Test: aynı seed ile iki kez çalıştırınca bayt bayt aynı tablo (FOG2).
- **Rapor çıktıları (`reports/05_synthetic_inventory/`):** `method.md` (formül, gerekçe, sınırlılık: "stok seviyeleri gerçek değildir, gerçek sipariş büyüklüğüne göre ölçeklenmiştir"), `tab_stock_scenarios.tex` (domain × kova sayısı), `fig_on_hand_vs_typical.png`, `paragraph.tex` (yöntem paragrafı, formül `equation` ortamında).

### Aşama F – Tedarikçi kapsamı (scripts/05_supplier_coverage.py)
Sıralama **kodlama**; yalnız FG5'in veriyle desteklenip desteklenmediğini ölç:
- Ürün başına sıralanabilir (`include_in_ranking=1`) tedarikçi sayısı dağılımı (1, 2, 3, 4+), domain bazında.
- ≥2 tedarikçili ürün sayısı; bunlarda teslim kaydı olan tedarikçi oranı.
- Tedarikçi başına teslim kaydı sayısı dağılımı (küçük örneklem sorunu için).
- **Rapor çıktıları (`reports/06_supplier_coverage/`):** `tab_suppliers_per_product.tex`, `tab_delivery_record_coverage.tex`, `paragraph.tex` (ara rapor Tablo 16.1'deki "tek tedarikçi" riskinin gerçekleşip gerçekleşmediğini sayılarla anlatan).

### Aşama G – Etiketli test talebi şablonu (scripts/06_make_test_requests.py)
En az **67** talep, `LabeledRequest` modeliyle doğrulanır (her talep `items` listesi taşır), `data/processed/test_requests.jsonl` + `requests` ve `request_items` tablolarına yüklenir. Tek kalemli talepler `items` içinde tek kalem taşır. Dağılım (sabit seed ile tabakalı):

| scenario_type | br_office | usaid_health | beklenen sonuç |
|---|---|---|---|
| normal | 16 | 10 | recommendation (stok kovası zero/partial ürünlerden) |
| missing_field | 8 (miktar 3, birim 2, tarih 2, ürün 1) | 4 | missing_info |
| out_of_catalog | 5 | 3 | not_in_catalog |
| ambiguous_variant | 4 | 2 | needs_clarification (katalogda birden çok varyantı olan ürünler, ör. renk/doz) |
| stock_sufficient | 3 | 3 | no_purchase_needed (kova `sufficient`) |
| past_due_date | 2 | 1 | needs_clarification |
| multi_item | 4 | 2 | kalem başına ayrı sonuç: her talepte 2–3 kalem; en az birinde kalemlerden biri eksik alanlı veya katalog dışı olsun (kısmi öneri durumu) |

- Altın etiketler (kalem başına, `LabeledItem`) veritabanından doldurulur: `gold_product_id`, `gold_unit`, `gold_quantity` (ürünün gerçek `typical_order_qty` değerine yakın yuvarlak sayı), `gold_due_date` (`received_at` + 3–20 gün), `gold_net_need = max(0, gold_quantity − available_qty)` **elle doğrulanabilir** şekilde.
- Katalog dışı ürünler: aynı domain'de bulunmayan makul ürünler (ör. ofiste "ergonomik ofis sandalyesi", USAID'de "cerrahi maske"); `name_norm` üzerinde anahtar kelime araması ile katalogda olmadığını **kanıtla** ve sonucu nota yaz.
- `raw_text`: Türkçe, kısa e-posta/not tarzında taslak; çeşitlilik için 10+ farklı kalıp (resmî/gündelik, göreli tarih "haftaya cuma", sayıyı yazıyla "elli", kısaltma "adet/pk/kt"). Tüm satırlar `text_status='draft'`, `is_synthetic=1`, `annotator=NULL`. Bu taslaklar Ravza tarafından yeniden yazılacak; sen yalnız iskelet üret.
- `gold_risk_flags`: yalnız metinden görülebilen bayraklar (`due_date_in_past`, `vague_quantity`); onay seviyesi altın etiketlenmez (limitler henüz tanımsız).
- `split`: senaryo tipine göre tabakalı %25 `dev`, %75 `test`.
- `reports/07_test_set/annotation_guide.md`: her alanın etiketleme kuralı (miktar yazıyla yazılmışsa sayı, "birkaç" → eksik, göreli tarih `received_at`'e göre çözülür, birim kanonik biçim, katalog dışı ölçütü, çift etiketleme ve uyum ölçümü için alt küme seçimi – Cohen's kappa ileride hesaplanacak).
- **Rapor çıktıları (`reports/07_test_set/`):** `tab_testset_distribution.tex` (senaryo × domain × split), `tab_testset_examples.tex` (her senaryodan 1 örnek, altın etiketleriyle), `paragraph.tex`.

### Aşama H – Elle hesaplanmış birim test senaryoları (scripts/07_make_unit_fixtures.py)
Modül kodu **yazma**; yalnız senaryolar ve beklenen sonuçlar:
- `tests/fixtures/need_cases.yaml` ≥10 vaka: stok 0; stok < talep; stok = talep; stok > talep; `reserved_qty > 0`; ondalıklı miktar; birim uyuşmazlığı → hata beklenir; stok kaydı yok → `expected_status: no_stock_record` (bu, sözleşmedeki FG5 `insufficient_data` durumuyla **aynı şey değildir**; o, sıralanabilir tedarikçi olmadığını anlatır, karıştırma). Her vakada `expected_net_need` ve hesap satırı (`"100 − 40 = 60"`).
- `tests/fixtures/ranking_cases.yaml` ≥8 vaka (2–4 tedarikçi): kural = her ölçüt için min-max normalizasyon (fiyat ve teslim süresinde küçük iyi: `(max−x)/(max−min)`, zamanında teslimde büyük iyi: `(x−min)/(max−min)`; `max==min` ise herkese 1), toplam = Σ ağırlık × skor, eşitlikte düşük fiyat sonra `supplier_id`. Vakalar: eşit ağırlık; yalnız fiyat (= en ucuz baseline); fiyatı düşük ama geç teslim eden tedarikçinin geriye düştüğü vaka (H5'in özü); eşitlik bozma; bir ölçütün tüm adaylarda eksik olduğu (BR) vaka → ölçüt düşer, kalan ağırlıklar oransal yeniden ölçeklenir ve `missing_criteria` dolar; `distribution_center` dışlama; ağırlık toplamı ≠ 1 → hata. Her vakada ara normalize skorlar ve toplamlar elle yazılı.
- `tests/fixtures/approval_cases.yaml` ≥6 vaka: tutar = `net_need × 1. sıradaki tedarikçinin ortalama birim fiyatı`; limit altı/üstü; teslim kaydı az tedarikçi; `amount_limit: null` → `policy_not_configured`; yalnız `synthetic_stock_used` → `standard`. Limitler vaka içinde **örnek parametre** olarak verilir ve "örnek değer, kurum politikası değildir" notu düşülür. Bunlar birim test girdisidir, veritabanına yazılmaz.
- `tests/fixtures/wilson_cases.yaml` ≥4 vaka: (2/2), (95/100), (0/5), (n=0 → None); elle hesaplanmış alt sınırlar 3 ondalıkla (z=1,96 için 2/2 → 0,342; 95/100 → 0,888). Az kayıtlı tedarikçinin ham oranla öne geçip Wilson alt sınırıyla geriye düştüğü bir sıralama vakası ekle.
- `tests/fixtures/rfq_cases.yaml` ≥3 vaka: girdi kayıtları + şablon → beklenen tam e-posta metni; reddedilen kalemde RFQ olmaması; seçilmeyen tedarikçiye RFQ'nun reddedilmesi.
- `tests/test_fixtures_consistent.py`: fixture'lardaki aritmetiğin kendi içinde tutarlı olduğunu ve `SupplierWeights`/`NeedAnalysisResult` ile doğrulandığını sınar. Modüllere karşı çalışacak testleri `pytest.mark.skip(reason="İP7 – Bitirme II'de modül yazılınca açılacak")` ile iskelet olarak bırak.
- **Rapor çıktıları (`reports/08_unit_scenarios/`):** `tab_need_cases.tex`, `tab_ranking_cases.tex` (örnek 4 vaka, ara skorlarla), `tab_approval_cases.tex`, `tab_wilson_cases.tex`, `rfq_example.tex` (bir RFQ taslağı örneği, `verbatim`), `paragraph.tex` (FG4/FG5/FG6/FOG2 doğrulama planı).

### Aşama I – Testler ve tek komut
- `tests/test_schema_db.py`: DDL boş DB'ye yüklenir; `distribution_center` + `include_in_ranking=1` reddedilir; sentetik stokta `generation_method` zorunlu; `net_need` view/generated alanları doğru.
- `tests/test_contract.py`: ara rapor örneği (100 kutu talep, 40 stok → 60) uçtan uca Pydantic nesneleriyle kurulur; iki kalemli talepte bir kalem öneri, diğeri `missing_info` → `overall_status == "partial"`; `manager_required` kalemi `buyer` rolüyle kabul edilince `check_decision_against` hata verir; `auto_order=True` ve `RFQDraft(sent=True)` reddedilir.
- `tests/test_cleaning_rules.py`: U1, U3, U4, U8, B1, B4 için küçük sentetik DataFrame'lerle birim testleri.
- `scripts/run_all.py`: 0→H sırasıyla çalıştırır (onay noktaları onaylanmış config ile), sonunda `pytest -q`.
- **Rapor çıktısı:** `reports/09_quality/tab_test_summary.tex` (test dosyası | test sayısı | geçen) – değerler gerçek çalıştırmadan.

## 3. Rapor çıktıları için genel kurallar
- Her aşama klasörü: `paragraph.tex` (LaTeX'e doğrudan `\input` edilebilir Türkçe paragraf), `tab_*.tex` (booktabs, `\caption` + `\label{tab:...}`), varsa `fig_*.png` (300 dpi, Türkçe eksen etiketleri) ve `notes.md` (rakamların hangi script/komuttan geldiği).
- Paragraflardaki **her sayı** gerçek çalıştırmadan gelir; elle sayı yazma. Paragraf şablonlarını Python f-string ile doldur.
- `reports/00_index.md`: her çıktının final raporda hangi bölüme gideceğini listele (örn. "Veri Kaynakları ve Veri Yönetimi", "Sistem Tasarımı – Veri Şeması", "Test Verisi", "Riskler").
- Dil: akademik, edilgen, Türkçe; "seçildi" yok; sentetik verinin sentetik olduğu her tabloda dipnotla belirtilir; başarı eşiği yok.

## 4. Bitirince
Bana şu özeti ver: (1) aşama başına üretilen dosyalar, (2) temizleme öncesi/sonrası satır sayıları, (3) onay noktalarında verdiğim kararlar, (4) beklenenle tutmayan bulgular (ör. sütun farkı, teslim oranı farkı, tek tedarikçili ürün oranı), (5) açık sorular.
