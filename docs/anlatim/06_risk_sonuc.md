# Sitedeki gecikme riski: ölçüm sonuçları

`python -m tedariq.ml.site_deneyi` komutuyla üretilir, elle değiştirilmez. Yorumu `06_yeni_ekranlar.md` içindedir.

## Dönemler (aracı kurum ve navlun olmadan)

| Dönem | Sınama | AUC | düşük: sipariş | düşük: geciken | orta: sipariş | orta: geciken | yüksek: sipariş | yüksek: geciken |
|---|---|---|---|---|---|---|---|---|
| 2021–2022 | 6612 | 0,590 | 1726 | 0,483 | 2901 | 0,577 | 1985 | 0,676 |
| 2022–2023 | 6114 | 0,639 | 1784 | 0,424 | 2308 | 0,574 | 2022 | 0,699 |
| 2023–2024 | 6289 | 0,658 | 1978 | 0,442 | 2200 | 0,612 | 2111 | 0,747 |

## Kaç sipariş yeter?

| Eğitimdeki sipariş | Ortalama AUC | En düşük AUC | 0,50 ve altı |
|---|---|---|---|
| 100 | 0,537 | 0,422 | 7/30 |
| 250 | 0,541 | 0,486 | 4/30 |
| 500 | 0,564 | 0,497 | 1/30 |
| 1000 | 0,571 | 0,517 | 0/30 |
| 2000 | 0,580 | 0,538 | 0/30 |
| 4000 | 0,590 | 0,542 | 0/30 |
| 8000 | 0,605 | 0,568 | 0/30 |
