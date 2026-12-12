# Gecikme riski deneyi: ölçüm sonuçları

`python -m tedariq.ml.deney` komutuyla üretilir, elle değiştirilmez. Yorumu `05_ml.md` içindedir.

## Dönemler

| Dönem | Eğitim | Sınama | Eğitimde geciken | Sınamada geciken | Lojistik ayarı | Artırma ayarı |
|---|---|---|---|---|---|---|
| 2021–2022 | 24202 | 6612 | 0,580 | 0,582 | 0,010 | (31, 0.05) |
| 2022–2023 | 28081 | 6114 | 0,591 | 0,572 | 0,010 | (7, 0.05) |
| 2023–2024 | 31147 | 6289 | 0,593 | 0,604 | 0,010 | (31, 0.05) |

## Yöntemler

| Dönem | Yöntem | Doğruluk | Precision | Recall | F1 | AUC |
|---|---|---|---|---|---|---|
| 2021–2022 | Her siparişe gecikir | 0,582 | 0,582 | 1,000 | 0,736 | 0,500 |
| 2021–2022 | Firmanın geçmiş oranı | 0,574 | 0,580 | 0,970 | 0,726 | 0,496 |
| 2021–2022 | Lojistik regresyon | 0,611 | 0,607 | 0,945 | 0,739 | 0,615 |
| 2021–2022 | Gradyan artırma | 0,610 | 0,643 | 0,744 | 0,690 | 0,617 |
| 2022–2023 | Her siparişe gecikir | 0,572 | 0,572 | 1,000 | 0,727 | 0,500 |
| 2022–2023 | Firmanın geçmiş oranı | 0,570 | 0,571 | 0,992 | 0,725 | 0,503 |
| 2022–2023 | Lojistik regresyon | 0,608 | 0,601 | 0,932 | 0,731 | 0,658 |
| 2022–2023 | Gradyan artırma | 0,648 | 0,653 | 0,820 | 0,727 | 0,697 |
| 2023–2024 | Her siparişe gecikir | 0,604 | 0,604 | 1,000 | 0,753 | 0,500 |
| 2023–2024 | Firmanın geçmiş oranı | 0,597 | 0,602 | 0,983 | 0,747 | 0,517 |
| 2023–2024 | Lojistik regresyon | 0,637 | 0,636 | 0,933 | 0,756 | 0,670 |
| 2023–2024 | Gradyan artırma | 0,657 | 0,683 | 0,804 | 0,739 | 0,693 |

## Risk düzeyleri (lojistik regresyon)

| Dönem | Risk | Sipariş | Gerçekten geciken |
|---|---|---|---|
| 2021–2022 | düşük | 1031 | 0,398 |
| 2021–2022 | orta | 2782 | 0,565 |
| 2021–2022 | yüksek | 2799 | 0,667 |
| 2022–2023 | düşük | 1171 | 0,370 |
| 2022–2023 | orta | 2064 | 0,521 |
| 2022–2023 | yüksek | 2879 | 0,690 |
| 2023–2024 | düşük | 1269 | 0,377 |
| 2023–2024 | orta | 2123 | 0,568 |
| 2023–2024 | yüksek | 2897 | 0,729 |

## Örnek açıklamalar (son dönem)

| Kayıt no | Risk | Artıran | Azaltan | Gerçekte |
|---|---|---|---|---|
| 138126 | düşük (%9) | sipariş ayı, tutar | planlanan süre, ülke | gecikmedi |
| 122516 | orta (%64) | firma, ülke | planlanan süre, tutar | gecikmedi |
| 115775 | yüksek (%88) | ülke, aracı kurum | sipariş ayı, miktar | gecikti |
