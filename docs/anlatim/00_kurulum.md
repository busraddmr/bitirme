# 0. Kurulum

**Ne yapar?** Projenin klasörlerini, Python paketlerini ve iki kişinin ortak kullandığı veri tanımlarını (`tedariq/ortak/modeller.py`) hazırlar.

**Neden böyle?** Büşra ve Ravza ayrı çalışır. Aradaki bilgi (ürün, talep, eşleşme) baştan tanımlı olursa parçalar sonradan birleşir. Pydantic, tanıma uymayan bilgiyi hata olarak bildirir.

**Küçük örnek:** `Talep(ham_metin="ilaç lazım")` yazılınca miktar `None` kalır. Sistem bir sayı uydurmaz.

**Hoca ne sorabilir?**
- *Parçalar neden ayrı?* Hesap, dil işleme ve ekran ayrı sınanabilsin; biri değişince diğeri bozulmasın diye.
- *Neden sanal ortam?* Projenin paketleri bilgisayardaki diğer programlarla karışmasın diye.
