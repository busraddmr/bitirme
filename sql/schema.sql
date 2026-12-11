-- =====================================================================
-- TedarIQ – Ortak SQLite Veri Şeması  (Bitirme I, sürüm 0.2 – 11.12.2026)
-- v0.2: çok kalemli talep (request_items); onay seviyesi ve RFQ taslağı yalnız
--       Pydantic sözleşmesindedir (Bitirme II çıktılarıdır, tabloya yazılmaz).
-- Sorumlu: Büşra Demir (İP4)  |  Ortak sözleşme: Ravza Çalışkan & Büşra Demir
--
-- Tasarım ilkeleri
--   * Tek şema, dört alan (domain): 'usaid_health', 'br_office', v2 ile 'br_general' (BR ofis dışı mal) ve 'ca_general' (California).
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
    domain             TEXT NOT NULL CHECK (domain IN ('usaid_health','br_office','br_general','ca_general')),
    source             TEXT NOT NULL CHECK (source IN ('usaid','baton_rouge','california','synthetic')),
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
    domain             TEXT NOT NULL CHECK (domain IN ('usaid_health','br_office','br_general','ca_general')),
    source             TEXT NOT NULL CHECK (source IN ('usaid','baton_rouge','california','synthetic')),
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
    domain                  TEXT NOT NULL CHECK (domain IN ('usaid_health','br_office','br_general','ca_general')),
    source                  TEXT NOT NULL CHECK (source IN ('usaid','baton_rouge','california','synthetic')),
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
    domain                 TEXT NOT NULL CHECK (domain IN ('usaid_health','br_office','br_general','ca_general')),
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
