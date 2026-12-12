# Büşra günlüğü

## Aşama 0: Kurulum (13.12.2026) – bitti
- Python 3.12.10, `.venv`, `requirements.txt` paketleri kuruldu. Yerel git başlatıldı.
- `modeller.py`, `ORTAK.md` içindeki koddan aynen alındı.
- Test: 2 geçti.
- Not: Bilgisayarda git kimliği yoktu; yalnızca bu projede nötr kimlik kullanıldı (`TedarIQ ekibi`, `ekip@localhost`).

## Aşama 1: Veri – bitti
- 41.688 sipariş, 310 ürün, 76 üretici. Grup, tek üretici (175), karşılaştırılabilir (104) ve tablet/kapsül (174 ürün, 35.842 sipariş) sayıları tuttu.
- `veri/katalog.csv` yeniden üretildi, önceki dosyayla birebir aynı.
- Test: 27 geçti (asıl veriyle yapılan denetimler içinde).
- Görev dosyasında olmayan küçük `hazirla.py` eklendi; üç dosyayı sırayla çalıştırır.
- Veritabanına sipariş no, ülke, aracı ve navlun eklendi (ML deneyi için gerekli).
- Kökteki `veri_hazirla.py` kaldırıldı; git geçmişinde duruyor.
