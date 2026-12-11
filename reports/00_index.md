# Rapor çıktıları dizini

Her klasördeki `paragraph.tex` ve `tab_*.tex` dosyaları LaTeX'e `\input{}` ile doğrudan alınabilir. Sayıların hangi komuttan geldiği her klasörün `notes.md` dosyasındadır. Tüm çıktılar `scripts/run_all.py` ile yeniden üretilir.

| Klasör / dosya | Raporda gideceği bölüm |
|---|---|
| `00_download/` (`tab_data_provenance.tex`, `provenance.md`, `paragraph.tex`) | Veri Kaynakları ve Veri Yönetimi – kaynaklar, lisans, köken |
| `01_profile/` (`tab_usaid_profile.tex`, `tab_br_profile.tex`, `data_card_*.md`) | Veri Kaynakları – veri setlerinin tanıtımı |
| `01_profile/notes_onay1.md` | (rapora girmez) ONAY NOKTASI 1 kararlarının kaydı |
| `02_clean_usaid/` (`tab_cleaning_usaid.tex`, `tab_delivery_status.tex`, `fig_lead_time_hist.png`) | Veri Hazırlama – USAID temizleme; teslim performansı |
| `03_clean_br/` (`tab_cleaning_br.tex`, `tab_office_keywords.tex`, `tab_br_catalog_summary.tex`, `abbrev_dictionary.csv`) | Veri Hazırlama – Baton Rouge ofis alt kümesi; kişisel verilerin korunması (FOG4 cümlesi `paragraph.tex` içinde) |
| `03_clean_br/office_match_samples.csv`, `office_match_sources.csv` | (rapora girmez) ONAY NOKTASI 2 örnekleri; istenirse ek |
| `04_database/` (`tab_schema_tables.tex`, `er_diagram.tex`, `er_diagram.mmd`, `tab_row_counts.tex`) | Sistem Tasarımı – Veri Şeması |
| `05_synthetic_inventory/` (`method.md`, `tab_stock_scenarios.tex`, `fig_on_hand_vs_typical.png`) | Sistem Tasarımı – Sentetik stok yöntemi ve sınırlılığı |
| `06_supplier_coverage/` (`tab_suppliers_per_product.tex`, `tab_delivery_record_coverage.tex`) | Riskler – ara rapor Tablo 16.1 "tek tedarikçi" riskinin ölçümü; Tedarikçi karşılaştırma tasarımı |
| `07_test_set/` (`tab_testset_distribution.tex`, `tab_testset_examples.tex`, `annotation_guide.md`) | Test Verisi – etiketli talep seti ve etiketleme kılavuzu |
| `08_unit_scenarios/` (`tab_need_cases.tex`, `tab_ranking_cases.tex`, `tab_approval_cases.tex`, `tab_wilson_cases.tex`, `rfq_example.tex`) | Doğrulama Planı – birim test senaryoları (FG4–FG6, FOG2) |
| `09_quality/tab_test_summary.tex` | Doğrulama Planı – otomatik test özeti |

## LaTeX notları
- `er_diagram.tex` TikZ kullanır: `\usepackage{tikz}` ve `\usetikzlibrary{positioning}` gerekir.
- Tablolar `booktabs` kullanır; uzun açıklama sütunlu tablolar için `p{}` genişliği gerekirse elle ayarlanabilir.
- Sentetik veri içeren tablolarda (stok, test talepleri) sentetiklik dipnotla belirtilmiştir.
