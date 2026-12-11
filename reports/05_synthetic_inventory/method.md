# Sentetik stok yöntemi (`coverage_bucket_v1`)

Açık veri setlerinde stok bilgisi bulunmadığından stok kayıtları **sentetiktir**. Stok seviyeleri gerçek değildir; gerçek sipariş büyüklüğüne göre ölçeklenmiştir.

## Formül
1. Her ürün için gerçek sipariş satırlarından `typical_order_qty = medyan(quantity)`.
2. Gerçek sipariş sayısı `3`'ten az olan ürünlere stok kaydı üretilmez.
3. Kova: `int(sha256(f"{seed}:{product_id}"), 16) mod 3` → 0 = zero, 1 = partial, 2 = sufficient (seed = 20261211).
4. `on_hand_qty = floor(typical_order_qty × katsayı + 0,5)`; katsayılar zero = 0.0, partial = 0.5, sufficient = 1.5. Python `round()` kullanılmaz (`round(0.5) = 0`).
5. `reserved_qty = 0`, `snapshot_date = 2026-12-01`, `location_id = MAIN`.

## Gerekçe
Üç kova, ihtiyaç analizinin üç durumunu (stok yok, stok yetersiz, stok yeterli) test verisinde dengeli biçimde temsil etmek içindir. Kova ataması özet fonksiyonuyla yapıldığından aynı seed ile her çalıştırmada aynı sonuç elde edilir.

## Sınırlılık
- Stok seviyeleri gerçek bir depoyu yansıtmaz; yalnız test senaryosu üretir.
- Az siparişli ürünlerin stok kaydı yoktur; bu ürünlerde ihtiyaç analizi `no_stock_record` durumuna düşer.
