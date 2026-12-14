# Ortak kurallar ve veri sözleşmesi

Büşra ve Ravza kendi bilgisayarlarında ayrı çalışır. Bu dosya iki tarafta da **aynı** olmalıdır. Parçaların birleşmesi buna bağlıdır; tek taraflı değiştirilmez.

## 1. Klasörler ve sahipleri

```
tedariq/
  __init__.py            ortak, boş
  ortak/modeller.py      ORTAK: bölüm 2'deki kod, aynen
  veri/                  Büşra: temizleme, veritabanı
  karar/                 Büşra: ihtiyaç, karşılaştırma, açıklama, uyarı
  web/                   Büşra: sunucu ve ekranlar
  ml/                    Büşra: gecikme riski deneyi
  dil/                   Ravza: talebi anlama, ürün eşleştirme
testler/
  karar/ veri/ web/ ml/  Büşra
  dil/                   Ravza
docs/anlatim/            ikisi: her modülün sade anlatımı
veri/                    veri dosyaları (kod değil)
```

Herkes yalnızca kendi klasörüne yazar. Karşı tarafın klasöründe hata görülürse düzeltilmez, günlüğe yazılır.

**Bağımlılık yönü:** `web → karar, dil, veri, ml → ortak`. `dil` ile `karar` birbirini çağırmaz. `karar` içinde dosya, veritabanı veya internet işlemi yoktur; yalnızca hesap vardır.

## 2. Ortak kod: `tedariq/ortak/modeller.py`

İki taraf da bu dosyayı **aynen** oluşturur:

```python
"""Parçalar arasında gidip gelen verilerin tanımı. Değiştirmeden önce iki kişi anlaşır."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class Urun(BaseModel):
    """Katalogdaki bir ürün.

    Tablet ve kapsülde ilaç + doz: kutu boş, kutu_adetleri dolu.
    Diğerlerinde ilaç + doz + kutu: birim "kutu", kutu_adetleri boş.
    "adet" yalnızca şirketin yüklediği dosyada olur; kutudaki adet biliniyorsa kutu_adetleri dolar.
    """
    kod: str
    grup: str
    ad: str
    doz: str
    birim: Literal["tablet", "kapsül", "kutu", "adet"]
    kutu: str = ""
    kutu_adetleri: list[int] = Field(default_factory=list)


class Talep(BaseModel):
    """Cümleden çıkarılan bilgiler. Cümlede yazmayan bilgi None kalır."""
    ham_metin: str
    urun_metni: str | None = None
    miktar: int | None = Field(default=None, gt=0)
    birim: str | None = None
    kutu_ici_adet: int | None = Field(default=None, gt=0)
    son_tarih: date | None = None
    eksik_alanlar: list[str] = Field(default_factory=list)
    uyarilar: list[str] = Field(default_factory=list)


class UrunAdayi(BaseModel):
    urun: Urun
    benzerlik: float = Field(ge=0, le=1)


class Eslesme(BaseModel):
    """emin_degil: kullanıcı adaylardan seçer. bulunamadi: tahmin yapılmaz."""
    durum: Literal["bulundu", "emin_degil", "bulunamadi"]
    secilen: Urun | None = None
    adaylar: list[UrunAdayi] = Field(default_factory=list, max_length=3)
    gerekce: str


class TalepYorumu(BaseModel):
    """dil parçasının web'e verdiği tek sonuç."""
    talep: Talep
    eslesme: Eslesme
```

`eksik_alanlar` içinde yalnızca şu değerler bulunur: `"urun"`, `"miktar"`, `"birim"`, `"son_tarih"`.

**Miktar ve birim:** Ravza miktarı cümledeki haliyle verir, çevirmez. "Kutuda 672 tablet" yazıyorsa `kutu_ici_adet = 672` olur. Kutuyu tablete Büşra'nın `karar/ihtiyac.py` dosyası çevirir. Ürünün birimi tablet, talep kutuyla yazılmış ve kutudaki adet bilinmiyorsa web `Kutuda kaç tablet var?` diye sorar; seçenekler `kutu_adetleri` listesinden gelir.

`birim` şu değerlerden biridir: `kutu`, `adet`, `tablet`, `kapsül`, `flakon`, `şişe`, `paket`, `koli`. Ürünün birimiyle aynıysa olduğu gibi kullanılır, `kutu` yukarıdaki gibi çevrilir. Diğerleri tahminle çevrilmez; web `Kaç kutu ya da kaç tablet gerekiyor?` diye sorar.

`veri/katalog.csv` içinde `kutu_adetleri` noktalı virgülle ayrılır: `10;672;1000`.

## 3. İki tarafın buluştuğu tek fonksiyon

Dosya: `tedariq/dil/servis.py` (Ravza yazar, Büşra'nın web'i çağırır)

```python
def talebi_yorumla(metin: str, urunler: list[Urun], bugun: date) -> TalepYorumu: ...
```

- Ravza tamamlayana kadar web, `tedariq.dil.servis` bulunamazsa çökmez; yalnızca form gösterilir.
- Stok bu fonksiyona verilmez. Stok Büşra'nın stok listesinden gelir. Cümlede "elimizde 200 var" yazsa bile 200, talep miktarı sanılmaz.

## 4. Kod kuralları: modüler ve açıklanabilir

- Bir dosya tek iş yapar. Dosyanın başında ne yaptığı 1–3 cümleyle yazılır.
- Fonksiyonlar kısadır, adı yaptığı işi söyler. Adlar Türkçedir, Türkçe harf kullanılmaz (`net_ihtiyac`).
- Hesap yapan kod ile dosya, veritabanı ve ekran kodu ayrıdır.
- Sabit sayılar (eşik, ağırlık) dosyanın başında adıyla ve nedeniyle durur; kod içine gömülmez.
- Yorum satırı "ne"yi değil "neden"i anlatır. Gereksiz soyutlama ve kullanılmayan seçenek eklenmez.
- Geçici kararların yanına `GEÇİCİ KARAR` yazılır.
- `requirements.txt` bu şekildedir: `pydantic`, `fastapi`, `uvicorn`, `httpx`, `pytest`, `scikit-learn`, `pandas`, `rapidfuzz`, `openpyxl` (Excel'den stok). Başka paket gerekiyorsa nedeni günlüğe yazılır.
- `pytest.ini` iki tarafta aynıdır: `[pytest]`, `pythonpath = .`, `testpaths = testler`, `addopts = --import-mode=importlib`. Böylece iki tarafta aynı adlı test dosyaları çakışmaz.

## 5. Her aşamada izlenecek sıra

1. Aşamanın testini yaz, çalıştır, başarısız olduğunu gör.
2. Kodu yaz, test geçene kadar düzelt.
3. Tüm testleri çalıştır.
4. `docs/anlatim/` altına o aşamanın sade anlatımını yaz: **Ne yapar? Neden böyle? Küçük bir örnek. Hoca ne sorabilir, cevabı ne?** En fazla bir sayfa.
5. Yerel git kaydı (commit) oluştur. Bir aşama, bir kayıt.
6. Kendi günlüğüne yaz: ne bitti, test sonucu, açık kalan.

Aşama testi geçmeden sonraki aşamaya geçilmez. Üç farklı denemede çözülmeyen sorun günlüğe yazılır ve ona bağlı olmayan sonraki aşamaya geçilir.

## 6. Gece kuralları (ekip uyurken)

Görev dosyasındaki tasarım, kullanıcı başlangıç mesajını gönderince onaylanmış sayılır. Dosyada yazan işler için yeniden onay istenmez.

**Yapılabilir:** proje klasöründe dosya yazmak, proje içi `.venv` ortamına 4. bölümdeki paketleri kurmak, test çalıştırmak, yerel git kaydı oluşturmak.

**Yapılmaz:**
- GitHub'a veya başka bir yere gönderim
- Proje klasörü dışında dosya silmek veya değiştirmek
- `veri/ham/` içindeki dosyayı değiştirmek
- Ücretli hizmete bağlanmak, API anahtarı aramak veya istemek
- Yeni veri seti indirmek, sentetik veriyi gerçekmiş gibi kullanmak
- Rapor metnini değiştirmek, dosyada olmayan özellik eklemek
- Bir sonucu ölçmeden yazmak veya kötü sonucu gizlemek

Dosyada yazmayan bir karar gerekirse en basit ve geri alınabilir seçenek uygulanır, `KARAR GEREKİYOR` başlığıyla günlüğe yazılır. Yalnızca ekibin verebileceği bir karar varsa o iş atlanır.

## 7. Sabah birleştirme

1. Ravza `tedariq/dil/`, `testler/dil/`, `docs/anlatim/` içindeki kendi dosyalarını ve günlüğünü Büşra'ya gönderir.
2. Büşra bunları kendi projesinde aynı yere koyar. `tedariq/ortak/modeller.py` iki tarafta aynı mı, karşılaştırılır.
3. Tüm testler yeniden çalıştırılır.
4. Web'de cümleyle talep denenir.
5. Testler geçince ve ekip onaylayınca `busraddmr/bitirme` deposuna gönderilir. Eski dosyalar aynı anda kaldırılır, yerine yeni proje gelir. Depo herkese açıktır: veri, yedek, anahtar gönderilmez. Bunu gece çalışması yapmaz. Eski deponun yedeği: Büşra'nın bilgisayarında `Desktop\tedariq-arsiv`.
