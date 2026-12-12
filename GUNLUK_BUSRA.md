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

## Aşama 2: Karar – bitti
- `ihtiyac.py`, `karsilastir.py`, `aciklama.py`, `uyarilar.py`. Kökteki `hesap.py` kaldırıldı.
- Dörtlü verem ilacının iki kontrol sonucu (40/30/30 ve 70/10/20) tuttu.
- Test: toplam 56 geçti.
- **KARAR GEREKİYOR:** "Puanlar birbirine yakın" uyarısı ilk iki firma arasında 5 puandan az fark varken çıkıyor. Tasarımda sınır yazmıyordu, 5 geçicidir.

## Aşama 3: Web sunucusu – bitti
- Görevdeki dört adres çalışıyor. "Tümünü göster" bağlantısı için salt okunur `GET /api/siparisler` eklendi.
- Test: toplam 90 geçti.
- **KARAR GEREKİYOR:** Teslim tarihi boş bırakılabiliyor. Boşsa yalnızca "yetişmeyebilir" kontrolü yapılmıyor. Zorunlu olsun mu?
- **KARAR GEREKİYOR:** Tek firmada "öneriyoruz" denmiyor, yalnızca kayıtları gösteriliyor.
