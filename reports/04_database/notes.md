# Aşama D – Veritabanı yükleme notları

- Komut: `.\.venv\Scripts\python.exe scripts/03_load_db.py`
- Veritabanı: `data/processed/tedariq.db` (git'e girmez)
- integrity_check: ok; foreign_key_check ihlali: 0
- Tablo satırları: {"products": 244504, "suppliers": 9604, "purchase_history": 388035, "inventory": 0, "requests": 0, "request_items": 0, "etl_runs": 1}
- Kataloğa alınmayan BR kalemi (birim NULL/unknown): 178
- `er_diagram.tex` TikZ ile yazıldı; ana belgede `\usepackage{tikz}` ve `\usetikzlibrary{positioning}` gerekir.
