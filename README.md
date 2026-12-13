# TedarIQ

Satın alma yapan kişiye karar desteği veren web uygulaması. Ne kadar alınması gerektiğini hesaplar, geçmiş siparişlere göre tedarikçileri karşılaştırır ve önerisinin nedenini gösterir. Sipariş oluşturmaz ve göndermez; kararı insan verir.

İstanbul Sabahattin Zaim Üniversitesi, Bilgisayar Mühendisliği bitirme projesi.

![Öneri ekranı](docs/ekran/talep_oneri_1440.png)

## Kurulum (Windows, Python 3.12)

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

Sipariş verisi depoda yoktur. [Global Fund Price & Quality Reporting](https://www.theglobalfund.org/en/sourcing-management/price-quality-reporting/) sayfasından indirilen CSV dosyası `veri/ham/global_fund_pqr_2026-12-12.csv` adıyla kaydedilir. Sonuçlar 12.12.2026 tarihli dosyayla alınmıştır; daha yeni dosyada sayılar değişebilir.

## Çalıştırma

`baslat.bat` dosyasına çift tıklayın. İlk açılışta veritabanı hazırlanır, sonra site http://127.0.0.1:8000 adresinde açılır.

Testler: `.venv\Scripts\python -m pytest` (veri yoksa gerçek veriyle yapılan testler atlanır)

## Klasörler

| Klasör | İçindekiler |
|---|---|
| `tedariq/veri` | Veri temizleme ve veritabanı |
| `tedariq/karar` | İhtiyaç hesabı, karşılaştırma, açıklama, uyarılar |
| `tedariq/web` | Sunucu ve ekranlar |
| `tedariq/ml` | Gecikme riski deneyi (siteye henüz bağlı değil) |
| `testler` | Testler |
| `docs/anlatim` | Her bölümün sade anlatımı |
| `docs/ekip` | Görevler, ortak kurallar ve günlük |

Cümleyle talep girme henüz eklenmemiştir. Proje ayrıntıları: [PROJE.md](PROJE.md)
