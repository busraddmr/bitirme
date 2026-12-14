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

## Ekranlar

- **Alım listesi:** stoğu azalan ürünler için hazır öneri; onay ya da ret kaydedilir.
- **Yeni talep:** cümleyle ya da formla talep, ihtiyaç hesabı, firma karşılaştırması, gecikme riski ve dayandığı siparişler.
- **Stok:** Excel ya da CSV'den toplu yükleme, tek ürün ekleme.
- **Geçmiş alımlar:** daha ucuz bir firma kayıtlıyken verilen siparişler.
- **Kararlar:** verilen kararlar ve o günkü karşılaştırma.
- **Veriler:** şirketin sipariş geçmişini Excel ya da CSV ile yükleme, örnek veri ile yüklenen veri arasında geçiş.

## Klasörler

| Klasör | İçindekiler |
|---|---|
| `tedariq/veri` | Veri temizleme ve veritabanı |
| `tedariq/karar` | İhtiyaç hesabı, karşılaştırma, açıklama, uyarılar |
| `tedariq/dil` | Talep cümlesini anlama ve ürünü bulma |
| `tedariq/web` | Sunucu ve ekranlar |
| `tedariq/ml` | Gecikme riski modeli ve deneyleri |
| `testler` | Testler |
| `docs/anlatim` | Her bölümün sade anlatımı |
| `docs/ekip` | Görevler, ortak kurallar ve günlük |
| `docs/ekran` | Ekran görüntüleri |
| `rapor` | Bitirme raporu ve kaynak tablosu |

Cümleyle talep varsayılan olarak kurallı yöntemle çalışır. İstenirse `.env` dosyasıyla Groq ya da Ollama açılır: [dil modeli](docs/anlatim/dil_03_dil_modeli.md). Proje ayrıntıları: [PROJE.md](PROJE.md)
