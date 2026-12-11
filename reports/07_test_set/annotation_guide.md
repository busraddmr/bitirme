# Etiketleme kılavuzu (test talepleri)

Bu kılavuz `data/processed/test_requests.jsonl` ve `requests` / `request_items` tablolarındaki altın etiketlerin nasıl belirlendiğini anlatır. Taslak metinler yeniden yazılırken etiketler bu kurallara göre güncellenmelidir.

## Alanlar
- **gold_product_text:** Talepte ürünü anlatan ifade (metindeki hâliyle). Ürün belirtilmemişse boş.
- **gold_product_id:** Katalogdaki doğru ürün. Katalog dışıysa veya varyant belirsizse boş.
- **gold_quantity:** Sayı olarak miktar. Yazıyla yazılmışsa ("elli") sayıya çevrilir (50). "Birkaç", "biraz" gibi belirsiz ifadeler **eksik** sayılır: miktar boş, `gold_missing_fields` içine `quantity`, `gold_risk_flags` içine `vague_quantity` yazılır.
- **gold_unit:** Kanonik birim: adet → `each`, kutu → `box`, paket → `pack`, top → `ream`, koli → `case`, karton → `carton`, düzine → `dozen`, takım → `set`, kartuş → `cartridge`. Kısaltmalar da aynı birime eşlenir (ad. → each, pk → pack, kt → box, dz → dozen).
- **gold_due_date:** `YYYY-MM-DD`. Göreli tarihler talebin geliş zamanına (`received_at`) göre çözülür: "haftaya cuma" = geliş tarihinden sonraki takvim haftasının (pazartesi başlangıçlı) cuması; "N gün içinde" = geliş tarihi + N gün.
- **gold_missing_fields:** `product`, `quantity`, `unit`, `due_date`, `variant` değerlerinden eksik olanlar.
- **gold_risk_flags:** Yalnız metinden görülebilen bayraklar: `due_date_in_past` (istenen tarih geliş tarihinden önce), `vague_quantity`. Onay seviyesi altın etiketlenmez (kurum limitleri tanımlı değildir).
- **gold_expected_outcome:** `recommendation`, `missing_info`, `not_in_catalog`, `needs_clarification`, `no_purchase_needed`.
- **gold_net_need:** `max(0, gold_quantity − available_qty)`. `available_qty`, ürünün sentetik stok kaydından alınır. Yalnız `recommendation` ve `no_purchase_needed` kalemlerinde zorunludur.

## Katalog dışı ölçütü
Bir ürün, aynı alandaki katalogda (`products.name_norm`) ürünü anlatan İngilizce anahtar kelimelerin hiçbiri geçmiyorsa katalog dışı sayılır. Kullanılan kelimeler ve arama sonuçları `out_of_catalog_evidence.json` dosyasındadır; katalogda eşleşme bulunan adaylar (`rejected: true`) kullanılmamıştır.

## Belirsiz varyant ölçütü
Ofis alanında renk dışında aynı olan, USAID alanında aynı etken madde ve dozaj formunun farklı doz veya paket boyutundaki ürünleri, talepte ayırt edici bilgi yoksa `needs_clarification` + `variant` olarak etiketlenir.

## Çift etiketleme ve uyum
Metinler yeniden yazıldıktan sonra `dev` bölümündeki taleplerin tamamı ve `test` bölümünden her senaryodan en az bir talep ikinci bir kişi tarafından bağımsız olarak etiketlenir (`second_annotator`). İki etiketçi arasındaki uyum, ürün, miktar, birim, tarih ve beklenen sonuç alanlarında ayrı ayrı Cohen's kappa ile ölçülecektir. Uyuşmazlıklar tartışılarak tek etikete indirilir.
