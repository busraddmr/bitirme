# Ravza'nın görevi: talebi anlama ve ürün eşleştirme

Önce `PROJE.md`, sonra `ORTAK.md`, sonra bu dosya okunur.

**Senin parçan ne yapar?** Kullanıcı "1.000 kutu izoniazid 300 mg lazım" yazar. Senin kodun ürünü, miktarı, birimi ve tarihi bulur, ürünü 310 ürünlük listeyle eşleştirir. Emin değilse sorar, yoksa "bulamadım" der.

## Claude'a yapıştırılacak başlangıç mesajı

> PROJE.md, ORTAK.md ve GOREV_RAVZA.md dosyalarını oku. Bu dosyalardaki tasarımı onaylıyorum. Aşama 0'dan başla, sırayla ilerle, her aşamada testleri çalıştır. Gece boyunca bana soru sorma; ORTAK.md 6. bölümdeki gece kurallarına uy. GitHub'a gönderme. Her aşamadan sonra GUNLUK_RAVZA.md dosyasını güncelle. Bitince ya da ilerleyemeyince sabah okuyacağım kısa bir özet yaz.

## Uyumadan önce

- [ ] Klasörde şunlar var: `CLAUDE.md`, `PROJE.md`, `ORTAK.md`, `GOREV_RAVZA.md`, `veri/katalog.csv`
- [ ] Python 3.12 kurulu
- [ ] Bilgisayar şarja takılı, **uyku modu kapalı**, diskte en az 5 GB boş yer var
- [ ] **İlk 10 test talebini kendin yazdın** (aşağıda)
- [ ] Başlangıç mesajı gönderildi, Aşama 0'ın bittiği görüldü

### İlk 10 test talebi (bunu sen yaz)

`testler/dil/talepler_ekip.csv` dosyasına yazılır. Sütunlar:

| id | metin | urun_kodu | miktar | birim | son_tarih | beklenen_durum | not |
|---|---|---|---|---|---|---|---|

- `urun_kodu`: `veri/katalog.csv` içinden bakılır. Doğru cevap birden fazlaysa `;` ile ayrılır, listede yoksa boş kalır.
- Tablet ve kapsülde ürün = ilaç + doz. Kutu boyu yazmasan da doğru cevap tektir.
- `beklenen_durum`: `bulundu`, `emin_degil` veya `bulunamadi`.
- `son_tarih`: `2027-06-01` biçiminde. Cümlede olmayan bilgi boş bırakılır.
- Tüm taleplerde "bugün" **13.12.2026** kabul edilir.
- 10 talep şöyle dağılsın: 4 açık talep, 2 eksik bilgili, 2 dozu yazılmamış, 1 listede olmayan ürün, 1 yazım hatalı.
- Kişi adı, telefon veya gerçek bir kuruma ait bilgi yazılmaz.

**Bu talepleri yapay zekâya yazdırma.** Raporda "ekip hazırladı" denecek. Yetiştiremezsen boş bırak, sabah yazarsın; gece çalışması durmaz.

## Aşama 0: Kurulum

- Proje içinde `.venv` kur, `requirements.txt` paketlerini yükle.
- Git yoksa yerel olarak başlat. `.gitignore`: `.venv/`, `/veri/`, `*.zip`, `.env`, `__pycache__/`.
- `ORTAK.md` 1. bölümdeki klasörlerden `ortak/`, `dil/` ve `testler/dil/` ile 2. bölümdeki `modeller.py` dosyasını oluştur.
- `tedariq/dil/katalog.py`: `veri/katalog.csv` dosyasını `list[Urun]` olarak okur (kodlama `utf-8-sig`).

**Bitti sayılır:** 310 ürün okunuyor, `pytest` çalışıyor.

## Aşama 1: Kuralla bilgi çıkarma (`tedariq/dil/cikar_kural.py`)

Dil modeli olmadan çalışan sürüm. İki işe yarar: internet yokken yedek olur, raporda dil modeliyle karşılaştırılır.

- **Miktar:** `1000`, `1.000`, `bin`, `1,5 bin`, `iki yüz elli`.
- **Birim:** kutu, adet, tablet, kapsül, flakon, şişe, paket, koli. Yazıldığı gibi verilir, çevrilmez; çevirmeyi Büşra'nın parçası yapar.
- **Kutudaki adet:** `672 tabletlik kutu`, `kutuda 672 tablet`, `672'lik kutu` → `kutu_ici_adet = 672`.
- **Tarih:** `1 Haziran 2027`, `01.06.2027`, `1 Haziran'a kadar`, `cuma gününe kadar`, `haftaya cuma`, `gelecek hafta` (o haftanın cuması alınır ve uyarı yazılır; GEÇİCİ KARAR), `2 hafta içinde`, `ay sonuna kadar`. Yıl yazmıyorsa gelecekteki ilk uygun tarih alınır. Geçmiş tarih yazılmışsa uyarı eklenir, düzeltilmez.
- **Karıştırılmaması gerekenler:** doz (`300 mg`), kutu içi adet (`672 tablet`), stok (`elimizde 200 kutu var`) talep miktarı sayılmaz.
- **Birden fazla ürün:** Tek cümlede iki ürün istenirse birini seçmez; `urun` ve `miktar` eksik yazılır, eşleşme `emin_degil` ve aday listesi boş olur, uyarı eklenir: `Birden fazla ürün yazdınız. Her ürün için ayrı talep girin.`
- **Belirsiz miktar:** `birkaç kutu` → miktar boş, `eksik_alanlar` içinde `miktar`.

**Bitti sayılır:** yukarıdaki her örnek için en az bir test geçiyor. `bugun` dışarıdan verilir, testler yarın da aynı sonucu verir.

## Aşama 2: Ürün eşleştirme (`tedariq/dil/eslestir.py`)

Zorluk: talep Türkçe, katalog İngilizce (`izoniazid` ↔ `Isoniazid`), ayrıca 310 üründe yalnızca 101 farklı ad var. Aynı ilacın birçok dozu bulunur; şurup, iğne ve setlerde kutusu da farklıdır.

Üç küçük dosyaya ayrılır:

| Dosya | İşi |
|---|---|
| `normallestir.py` | Küçük harf (Türkçe `I/İ` doğru), noktalama, doz yazımı (`300mg` = `300 mg`) |
| `sozluk.csv` | Türkçe ad → katalogdaki ad. Sütunlar: `turkce`, `ingilizce`, `kaynak`, `kontrol_edildi` |
| `eslestir.py` | Benzerlik hesabı ve karar |

**Karar kuralı**
1. Etken madde aranır. Benzerlik düşükse `bulunamadi`.
2. Tekli ve birleşik ilaç karıştırılmaz: "izoniazid" diyene `Isoniazid+Rifampicin` kesin sonuç olarak verilmez.
3. Doz yazılmamışsa, ya da `birim = kutu` olan ürünlerde kutu yazılmamışsa ve birden fazla seçenek varsa `emin_degil`, en çok 3 aday.
4. Yazılan doz katalogda yoksa en yakın doz seçilmez; `emin_degil` veya `bulunamadi`.
5. Aynı ilaç ve dozda hem tablet birimli hem kutu birimli kayıt varsa tablet birimli olan seçilir. Kutu birimli olan, fiyatı şüpheli olduğu için ayrı tutulmuş kayıttır; yalnızca o kutu açıkça yazılınca `emin_degil` ile aday gösterilir.
6. Tek ve güçlü aday varsa `bulundu`.

**Yöntemler:** (a) kelime benzerliği, (b) harf parçalarıyla TF-IDF, (c) sözlük + (b). Üçü de aynı arayüzle çalışır ki karşılaştırılabilsin. Çok dilli hazır model bu gece indirilmez, sonraki adımdır.

**Sözlük kuralı:** Emin olunmayan karşılık eklenmez. Claude'un eklediği satırlarda `kontrol_edildi` boş kalır; Ravza sonra güvenilir bir kaynaktan kontrol eder. `dörtlü verem ilacı` gibi halk arasındaki adlar ayrıca işaretlenir.

**Örnek testler**
- `izoniazid 300 mg` → `140a2e170a`, `bulundu`
- `izoniazid 300 mg 672 tabletlik kutu` → `140a2e170a`, `bulundu`
- `izoniazid 300 mg 28 tabletlik kutu` → `emin_degil`; adaylarda `140a2e170a` ve `68dca6e470`
- `izoniazid 100 mg` → `emin_degil`; normal ve suda dağılan tablet var
- `etambutol` → `emin_degil`
- `nitril eldiven` → `bulunamadi`
- `izoniasit 300 mg` (yazım hatası) → `140a2e170a` seçilir veya adaylar arasındadır

**Bitti sayılır:** örnek testler üçüncü yöntemle geçiyor; eşik değeri ve nedeni dosyada yazıyor.

## Aşama 3: Dil modeli bağlantısı (`tedariq/dil/cikar_llm.py`)

- Ortak arayüz: `cikar(metin, bugun) -> Talep`. Kural sürümü ve dil modeli sürümü aynı arayüzü kullanır.
- Modele giden talimat ayrı dosyada durur: `tedariq/dil/talimat.txt`. "Yazmayan bilgiyi boş bırak, tahmin etme" kuralı bulunur. Yalnızca cümle ve bugünün tarihi gönderilir.
- Dönen cevap Pydantic ile kontrol edilir. Cevap bozuksa veya bağlantı yoksa kural sürümüne geçilir ve `uyarilar` içine yazılır.
- Hangi modelin kullanılacağı açık karardır. Gerçek bağlantı kurulmaz, anahtar istenmez. Modelin yerini tutan sahte cevaplarla test edilir ve bunun gerçek bir başarı ölçümü olmadığı yazılır.

**Bitti sayılır:** doğru cevap, bozuk cevap ve bağlantı hatası testleri geçiyor.

## Aşama 4: Servis (`tedariq/dil/servis.py`)

`ORTAK.md` 3. bölümdeki `talebi_yorumla` fonksiyonu: bilgi çıkarır, ürünü eşleştirir, eksikleri yazar, `TalepYorumu` döndürür.

- Ürün bulunamadıysa veya emin değilse ürün seçilmez.
- Boş veya anlamsız metin hata vermez; eksikleri bildirir.
- Deneme komutu: `python -m tedariq.dil.servis "1.000 kutu izoniazid 300 mg lazım"`.

**Bitti sayılır:** açık, eksik, belirsiz, listede olmayan ve boş talep testleri geçiyor.

## Aşama 5: Ölçüm (`tedariq/dil/olc.py`)

- `testler/dil/talepler_ekip.csv` okunur. Boşsa program "test talebi yok" der; **Claude bu dosyaya talep eklemez ve doğru cevapları değiştirmez.**
- Bilgi çıkarma: ürün metni dışındaki alanlar için precision, recall, F1.
- Eşleştirme: doğru ürün oranı, doğru ürünün ilk 3 adayda bulunması, `bulunamadi` başarısı, yanlış ürüne "bulundu" deme sayısı.
- Üç eşleştirme yöntemi aynı tabloda karşılaştırılır. Yanlış yapılan her talep listelenir.
- Sonuca bakıp aynı 10 talebe göre kural veya eşik değiştirilmez; yoksa ölçüm geçersiz olur. Fikirler günlüğe yazılır.
- 10 talep küçük bir deneme sayısıdır, raporda kesin başarı gibi sunulmaz.

Claude'un geliştirme sırasında yazdığı örnekler `testler/dil/` içindeki test kodlarında kalır ve başarı sonucuna katılmaz.

**Bitti sayılır:** tek komut sonuç tablosunu üretiyor; yorumu `docs/anlatim/dil_05_olcum.md` içinde.

## Sabah özetinde bulunacaklar

Biten aşamalar, testlerin gerçek sonucu, denenecek 3 örnek komut, çalışmayanlar, sözlükte kontrol edilecek satırlar, `KARAR GEREKİYOR` maddeleri.
