# TedarIQ – Bitirme I Veri Altyapısı

TedarIQ, serbest metin satın alma taleplerinden gerekçeli tedarikçi önerisi üreten açıklanabilir bir karar destek sistemidir (İstanbul Sabahattin Zaim Üniversitesi, Bilgisayar Mühendisliği Bitirme Projesi).

Bu depo **Bitirme I** kapsamındaki veri altyapısını, ortak SQLite/Pydantic veri sözleşmesini (`v0.2`), etiketli test setini, birim test senaryolarını (fixture) ve rapor çıktılarını içerir.

## Klasör Yapısı
- `config/`: ayarlar, kaynak adresleri ve sütun eşlemeleri
- `templates/`: sabit RFQ e-posta şablonları
- `sql/`: SQLite şema tanımı (`schema.sql`)
- `src/tedariq/`: Pydantic sözleşmesi (`schemas.py`), G/Ç ve metin normalizasyon yardımcıları
- `scripts/`: aşama bazlı ETL, analiz ve veri üretim betikleri (`00_download.py` → `run_all.py`)
- `tests/`: şema, sözleşme, temizleme kuralı ve fixture doğrulama testleri
- `reports/`: akademik rapor parçaları (`.tex`, `.md`, `.csv`, `.png`)

## Kurulum
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
