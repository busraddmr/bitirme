# Dil parçası, Aşama 3: Dil modeli bağlantısı

**Ne yapar?** `cikar_llm.cikar(metin, bugun)` cümleyi hazır bir dil modeline gönderir, dönen cevabı denetler ve `Talep` yapar. Kural sürümüyle (`cikar_kural.cikar`) aynı biçimde çağrılır; böylece ikisi aynı testlerle karşılaştırılabilir.

**Neden böyle?**
- **Modele yalnızca cümle ve bugünün tarihi gider.** Stok, fiyat ve katalog verilmez; model sıralamaya veya hesaba karışmaz.
- **Talimat ayrı dosyadadır** (`talimat.txt`). En önemli kural: "Yazmayan bilgiyi boş bırak, tahmin etme."
- **Cevaba güvenilmez, denetlenir.** Pydantic; miktarın pozitif tam sayı, birimin izinli listeden, tarihin gerçek bir tarih olduğunu kontrol eder. Eksik alanlar, geçmiş tarih uyarısı ve "birden fazla ürün" kuralı modele bırakılmaz; bizim kodumuz hesaplar.
- **Model çalışmazsa sistem durmaz.** Bağlantı hatasında veya bozuk cevapta kural sürümü kullanılır ve kullanıcıya uyarı yazılır.
- **Bağlantı tek yerdedir** (`baglanti.py`). Groq (ücretsiz plan, internet üzerinden) veya Ollama (bu bilgisayarda) seçilebilir; seçim `.env` dosyasındadır, kod değişmez. Varsayılan kapalıdır.

**Küçük örnek:** Model `{"urun_metni": "izoniazid 300 mg", "miktar": 1000, "birim": "kutu", "son_tarih": "2027-06-01", ...}` döndürürse talep doğrudan kurulur. `"miktar": "bin"` veya `"birim": "ton"` döndürürse cevap reddedilir, kural sürümü çalışır ve "Dil modelinin cevabı geçersizdi" uyarısı eklenir.

**Nasıl açılır?**
1. `.env.ornek` dosyası `.env` adıyla kopyalanır.
2. `DIL_MODELI=groq` yazılır, anahtar `DIL_MODELI_ANAHTARI=` satırına konur. Yerel model için `DIL_MODELI=ollama` yeterlidir.
3. Deneme: `.venv\Scripts\python -m tedariq.dil.servis "1.000 kutu izoniazid 300 mg lazım"`. "Kurallı yöntem kullanıldı" uyarısı yoksa cevap modelden gelmiştir.

Groq seçilince yazılan cümle Groq'a gider; gerçek şirket verisiyle kullanılmadan önce şirketin izni gerekir.

**Tarih:** Son tarihi önce sabit kural hesaplar; kural tarih bulamazsa modelin tarihi kullanılır. Model gün adlarında ("haftaya cuma") yanlış gün verdi.

**Önemli sınır:** Gerçek modelle ölçüm 30 taleple yapıldı (F1 %95, `dil_05_olcum.md`); küçük bir settir. Otomatik testler modelin yerini tutan sahte cevaplarla yapıldı; bunlar bağlantı ve denetim kodunu sınar, **dil modelinin başarısını ölçmez.**

**Hoca ne sorabilir?**
- *Model uydurursa?* Talimat tahmin etmeyi yasaklar; yine de cevap yapı olarak denetlenir ve kullanıcı "Doğru anladım mı?" ekranında onaylar. Model içerik olarak yanlış ama biçim olarak doğru bir cevap verirse bunu ancak kullanıcı onayı yakalar; bu, ölçümde ayrıca görülecektir.
- *API anahtarı nerede?* Kodda ve depoda değil; ayrı ayar dosyasında (.env) durur, `.gitignore` içindedir.
