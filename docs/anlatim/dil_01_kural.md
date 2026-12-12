# Dil parçası, Aşama 1: Kuralla bilgi çıkarma

**Ne yapar?** `cikar(metin, bugun)` talep cümlesinden ürün metnini, miktarı, birimi, kutudaki adeti ve son tarihi çıkarır; bulamadığını boş bırakıp `eksik_alanlar` listesine yazar. Dil modeli kullanmaz.

Dosyalar: `sayilar.py` (yazıyla ve rakamla sayılar), `tarih.py` (tarih ifadeleri), `normallestir.py` (Türkçe küçük harf), `cikar_kural.py` (hepsini birleştirir).

**Neden böyle?** İki amaç var: internet veya dil modeli yokken yedek olmak, raporda dil modeliyle karşılaştırılacak bir taban oluşturmak. Kurallar açık olduğu için her kararın nedeni gösterilebilir.

Bir sayının ne olduğuna yanındaki kelimelere bakılarak karar verilir:
- arkasında `mg`, `ml`, `+`, `/` varsa **doz** (ürün metninde kalır, eşleştirmede gerekir),
- arkasında `tabletlik`, `'lik` varsa ya da önünde `kutuda` yazıyorsa **kutudaki adet**,
- önünde `elimizde`, `stokta` veya arkasında `var` varsa **stok** (kullanılmaz, uyarı yazılır),
- arkasında birim (`kutu`, `tablet`, `tane`...) varsa **talep miktarı**.

Tarih ifadesi önce bulunur ve metinden silinir; böylece "2 hafta içinde" içindeki 2 miktar sanılmaz. "Bugün" dışarıdan verilir; aynı cümle her gün aynı sonucu verir.

**Küçük örnek:** "1.000 kutu izoniazid 300 mg lazım, elimizde 200 kutu var" → ürün `izoniazid 300 mg`, miktar 1000, birim `kutu`, son tarih boş (eksik), uyarı: "Cümledeki stok bilgisi kullanılmadı".

**Geçici kararlar:** "gelecek hafta" o haftanın cuması alınır ve kullanıcı uyarılır. "Haftaya cuma" bir sonraki takvim haftasının (pazartesi–pazar) cumasıdır. "Tane" birimi "adet" olarak verilir.

**Hoca ne sorabilir?**
- *İki ürün yazılırsa?* Biri seçilmez; ürün ve miktar boş kalır, "her ürün için ayrı talep girin" denir. Yanlış ürünü sessizce seçmek, hiç seçmemekten daha zararlıdır.
- *Geçmiş tarih yazılırsa?* Düzeltilmez, uyarı verilir; kullanıcının ne demek istediğini sistem bilemez.
- *Kurallar her cümleyi anlar mı?* Hayır. Listede olmayan kalıplar (ör. "ocak sonuna kadar") tanınmaz; bu yüzden kullanıcı "Doğru anladım mı?" ekranında onaylar ve dil modeli sürümü ayrıca denenir.
