# TedarIQ – Proje durumu ve alınan kararlar

> Yeni bir oturuma (Claude veya Gemini) başlarken önce bu dosyayı, sonra `docs/vscode_prompt.md`'yi oku.
> Bu dosya her ONAY NOKTASI'ndan sonra güncellenir. Son güncelleme: 2026-12-11 (gece, modülerlik ve ML kararları).

## Kim ne yapıyor
- **11 Aralık 2026:** Gemini kotası 18 Aralık'a kadar doldu; Aşama B'den itibaren kodu Claude yazıyor ve çalıştırıyor.
- **Gemini (Antigravity):** Kodu yazıyor ve çalıştırıyor. Görev tanımının tamamı `docs/vscode_prompt.md`'de.
- **Claude (VS Code, Claude Code):** Her ONAY NOKTASI çıktısını denetliyor, raporu yazıyor.
- **Kullanıcı:** Onay noktalarında karar veriyor; çıktıları iki ajan arasında taşıyor.

## Tek doğru kaynak
- Görev tanımı: `docs/vscode_prompt.md` (v0.2 + 11 Aralık düzeltmeleri).
- `Desktop\bitirme` klasöründeki `vscode_prompt_delta_v0.2.md` ve `vscode_prompt_veri_indirme.md` **eski yamalar**. Kullanma; ikisi de zaten `vscode_prompt.md` içine işlendi.

## Aşama durumu
| Aşama | Durum |
|---|---|
| 0 – Veri indirme | Onaylandı ve commit'lendi (`br_current`, kesim `2026-10-16`). |
| A – Profil | Onaylandı ve commit'lendi (`config/column_map.yaml` yazıldı). |
| B – USAID temizleme | Tamamlandı ve commit'lendi: 10.324 satır korundu, 184 ürün, 73 tedarikçi; teslim dağılımı ara raporla aynı (%27,3 / %61,3 / %11,5), RDC hariç zamanında teslim %86,5. |
| C – Baton Rouge temizleme | Tamamlandı (ONAY NOKTASI 2, Claude kararıyla): 24.593 ofis kalemi, 14.058 ürün, 154 tedarikçi; ≥2 tedarikçili ürün yalnız 106. |
| D – SQLite yükleme | Tamamlandı: 14.242 ürün, 227 tedarikçi, 34.720 sipariş kalemi; integrity ok, FK ihlali 0. C'ye B8 (yinelenen 19 kalem) eklendi. |
| E – Sentetik stok | Tamamlandı: 1.651 stok kaydı (USAID 146, BR 1.505); kovalar zero 551 / partial 524 / sufficient 576; iki çalıştırma bayt bayt aynı. |
| F – Tedarikçi kapsamı | Tamamlandı: USAID 184 üründen 84ünde (%45,7) ≥2 sıralanabilir tedarikçi, hepsinde teslim kaydı; 72 tedarikçinin 36sında <5 teslim kaydı (Wilson gerekçesi). BR 14.058 üründen 106 (%0,8). |
| G – Test talepleri | Tamamlandı: 67 talep / 74 kalem, 18 dev; 13 metin kalıbı; katalog dışı ürünler aramayla kanıtlandı (out_of_catalog_evidence.json). Metinler taslak, Ravza yeniden yazacak. |
| H – Birim test senaryoları | Tamamlandı: ihtiyaç 11, sıralama 8, onay 8, Wilson 6, RFQ 3 vaka; tests/test_fixtures_consistent.py bağımsız yeniden hesaplıyor. |
| I – Testler ve tek komut | Tamamlandı: `scripts/run_all.py` A→H + pytest (72 test: 68 geçti, 4 Bitirme II iskeleti atlandı); yeniden çalıştırma commitli çıktıları değiştirmiyor. Dizin: `reports/00_index.md`. |
| v2 (commit `ff8a4f8`, `67dfbfc`) | Baton Rouge ofis dışı mallar (`br_general`, 125.326 kalem) ve California (`ca_general`, 227.989 kalem, 9.594 ürün ≥2 tedarikçili) eklendi; karar modülleri (`core/`), Türkçe talep anlama ve hibrit eşleştirme (`nlp/`), değerlendirme (`reports/10_eval_nlp`). |
| K – Gecikme modeli | Kod ve çıktılar var ama **commit'lenmemiş** (`scripts/10_delay_model.py`, `src/tedariq/ml/`, `reports/11_delay_model/`). Karar 12'ye bakın. |
| Modülerlik (`moduler` dalı, 11.12.2026) | `data/repository.py`, `core/explain.py`, `pipeline.py`, `python -m tedariq` komutu, mimari testi ve uçtan uca test eklendi. 67 etiketli talebin 77 kaleminin hepsi doğru durum/ürün/net ihtiyaçla çıkıyor (şablon metinler). Rapor çıktıları değişmedi. Ayrıntı: `docs/MIMARI.md`. `main`'e birleştirilmedi. |

## Alınan kararlar
1. **USAID verisi:** data.usaid.gov Şubat 2025'te kapandı. Dosya, resmî adresin Internet Archive kopyasından alındı (snapshot 2025-01-29). `data/raw/usaid.csv`: 10.324 × 33, sha256 `c9ca9530…a537`. Sütun başlıkları küçük harf. Lisans metadata'da iki türlü geçiyor (CC BY-ND 4.0 / CC-BY); provenance'a ikisi de yazılır. AmeriGEOSS datastore bağlantısı 404 veriyor; Kaggle kopyası kullanılmaz.
2. **FOG4, genişletilmiş liste:** Cinsiyet ve etnik kökenin yanında, aynı bilgiyi dolaylı taşıyan azınlık/kadın/gazi/engelli bayrakları da atılır: br_current'ta 12 sütun. br_legacy'de azınlık kodu, iletişim kişisi ve çalışan adları atılır: 8 sütun. Bu sütunların adları rapora ve ara dosyalara yazılmaz, yalnızca sayıları yazılır.
3. **SOLE:** br_current'ta `VENDOR TYPE` değil, `CLASS` sütununda: 8.251 satır, 504 tedarikçi.
4. **Baton Rouge kaynağı (ONAY NOKTASI 0'da onaylandı):** `br_source: "br_current"`, `br_snapshot_cutoff: "2026-10-16"` (`INPUT DATE` ≤ 16.10.2026). Sonuç 343.543 satır (H 92.720 / D 250.823), 4.033 tedarikçi; ara rapor ile fark +24 satır. `br_legacy` kullanılmıyor; `SOLE` dışlaması `CLASS == 'SOLE'` ile yapılacak.
5. **1. ara rapor sayıları bağlayıcı değil, referanstır:** Amaç ara rapora benzemek değil, doğru ve savunulabilir veridir; fark çıkarsa açıklanır.
6. **Baton Rouge ofis filtresi ve FOG4 ek kuralları (ONAY NOKTASI 1 kararları):**
   - Ofis filtresi (B3) `D` satırlarında `COMMODITY CODE` ilk 3 hanesi `615` veya `620` kuralına dayanır; `600` ve `645` aday olarak ONAY NOKTASI 2'de örneklere bakılarak değerlendirilecektir. `office_keywords` yalnızca `COMMODITY CODE` boş olan `D` satırlarında yedek olarak kullanılır.
   - `SOLE` kesim öncesi `8.251` satır / `504` tedarikçi, `2026-10-16` kesimi sonrası `8.175` satır / `498` tedarikçidir.
   - FOG4 ek kuralı: `CLASS == 'SOLE'` yanında `CLASS` boşken `INDEPENDENT CONTRACTOR == 'Y'` olan satırlar da (`2.792` satır) dışlanır; yalnızca sayı raporlanır.
   - Birim eşlemesine `DZ/DOZEN -> dozen`, `RM -> ream`, `CT -> carton`, `ST -> set` eklendi; birimi boş `D` satırları (`7.396` satır) atılmaz, temizlemede `unit` `NULL` bırakılır ve sayısı raporlanır.
7. **Yuvarlama:** Sentetik stokta `round()` yerine `floor(x + 0.5)` kullanılır, çünkü `round(0.5) = 0` olur.
8. **`insufficient_data`:** Yalnızca FG5 anlamında kullanılır (sıralanabilir tedarikçi yok). Stok kaydı olmayan test vakası `no_stock_record` olarak işaretlenir.
9. **ONAY NOKTASI 2 (11.12.2026, kullanıcı kararı Claude'a bıraktı):** Ofis filtresi = emtia kodu `615`/`620`/`645` + `203`/`204`/`207` kodlarında yalnız toner/kartuş + kod boşsa kelime kalıpları (negatif liste ile). `600` (fotokopi kiralama/servis) dışarıda. `staple` kelimesi "Staples" markası yüzünden `stapler` kalıplarıyla değiştirildi. Kurallar `config/column_map.yaml` → `office_filter`.
10. **Baton Rouge rolü:** Kalemlerin %78'i tek tedarikçiden (Staples); katalogda ≥2 tedarikçili ürün 106. Bu yüzden `br_office` FG1–FG3 (metin ve katalog eşleştirme) için kullanılır; tedarikçi sıralamasının ana alanı `usaid_health`'tir. Bulgu Aşama F'de sayılarla rapora yazılır.

11. **Mimari (11.12.2026, Claude kararı; kullanıcı "proje için en iyisi neyse" dedi):** Katmanlı yapı `docs/MIMARI.md`'deki gibidir ve `tests/test_architecture.py` ile zorlanır. Modüller yalnız `pipeline.py`'de birbirine bağlanır. Tedarikçi sıralamasında zamanında teslim ölçüsü Wilson alt sınırıdır (`config/settings.yaml → ranking`); ağırlıklar örnek değerdir.
12. **ML kullanımı (11.12.2026):** Danışmanın "ML kullanılmaz" koşulu yok; bu ekibin kendi tercihiydi. Yeni ilke: *ML aday önerir, karar kurallarla verilir.* (a) Eşleştirmede çok dilli embedding (BGE-M3; yedek: multilingual-E5 / MiniLM) + BM25 + RRF, sözcük tabanlı yöntemle **ölçülerek** karşılaştırılacak (Faz 3; gerçekçi test metinleri gelince). (b) Gecikme modeli sıralamaya girmez; raporda kıyas deneyi olarak yer alır (test kümesinde ~19 geç teslim, güven aralıkları geniş). (c) PostgreSQL/pgvector kullanılmaz: katalog küçük, vektörler dosyada tutulur; `Repository` katmanı sayesinde gerekirse sonra geçilir. Rapor kuralı "ML yalnız gelecek çalışmalarda anılır" bu kararla güncellendi.
13. **Takvim (11.12.2026):** 19 Aralık'a kadar öncelik ara rapordur; yapısal işler `moduler` dalında, rapor sayılarını değiştirmeden yürür. ETL'in `src/tedariq/etl/`'e taşınması 19 Aralık sonrası (Gemini dönünce, Claude denetler; ölçüt: rapor çıktıları bayt bayt aynı).

## Açık konular
- GitHub: depo yok; kullanıcı private repo açıp adresini verecek, Claude push edecek.
- Test talebi metinleri taslak (`text_status=draft`); Ravza yeniden yazacak, ardından çift etiketleme (kappa).
- BR'de aynı şirketin iki adı ("staples" / "staples contract & commercial llc") ayrı tedarikçi; BR sıralamada kullanılmadığı için birleştirilmedi.
- Literatür: GPT Deep Research prompt'u kullanıcıya verildi; sonuç gelince DOI'ler Crossref'ten doğrulanıp `kaynakca.bib`'e eklenecek.

## Rapor
- Dosyalar `Desktop\bitirme` klasöründe: `rapor_iskelet.tex` (bölüm ↔ aşama haritası ve durum), `rapor_parcalari.tex` (hazır metin parçaları), `kaynakca.bib` (17 makale, DOI'leri Crossref'ten doğrulandı, ayrıca `usaid` ve `batonrouge` girdileri).
- Teslim tarihleri: BR temizliği **15 Aralık 2026**; 2. ara rapor **19 Aralık 2026**.
- Rapor yazım kuralları: Claude'daki `bitirme-raporu-satin-alma` yeteneği.
  - "Seçildi" ifadesi kullanılmaz.
  - Sayısal başarı eşiği uydurulmaz.
  - AHP ve LLM ile teklif okuma yalnızca "gelecek çalışmalar" bölümünde anılır. ML için karar 12'ye bakın.
- Sıradaki rapor işi: şablon başlıkları kullanıcıdan alınacak; ilk yazılacak bölüm Literatür.

## Ortam
- Python 3.12: `py -3.12`, proje ortamı `.venv`. Git 2.56.
- `graphify` kurulu: kod biriktikçe Claude'da `/graphify .` ile kod grafiği çıkarılabilir.
- Ham veri ve DB git'e girmez (`.gitignore`).
