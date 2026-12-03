# Sanal Sav

Farklı dillerin anlamca sıralı sözcük listelerinden (Swadesh-100) ortak, varsayımsal
bir **Ön Dil serisi** kurar: ön ana dil, ara ön diller ve bunları girdi dillere bağlayan
düzenli ses yasaları.

Amaç gerçek bir etimoloji savı değildir. Verilen listelerin, her adımı doğal bir ses
değişimi olan kurallarla ve istisnasız olarak ortak bir ataya bağlanabildiğini göstermek
ve bunun **maliyetini** (gereken ön dil harfi, kural, katman sayısı) ölçmektir. Akraba
diller az harfle, akrabasız diller çok harfle bağlanır.

## Kurulum

Python 3.10 ya da üstü yeterlidir; dış bağımlılık yoktur.

```sh
git clone https://github.com/oktayelb/sanalsav.git
cd sanalsav
python3 ana.py
```

İsteğe bağlı Rust çekirdeği bağlam aramasını, çapa seçimini ve katman öğrenimini
hızlandırır; sonuçlar saf Python ile aynıdır. Linux'ta Rust ve Python başlık
dosyalarıyla:

```sh
cargo build --release --manifest-path cekirdek/Cargo.toml
cp cekirdek/target/release/libcekirdek.so ondil/cekirdek.so
```

Çekirdek bulunmazsa ya da `SANALSAV_SAF_PYTHON=1` verilirse saf Python kullanılır.

## Kullanım

```sh
python3 ana.py                                  # Türkçe ~ İngilizce (varsayılan)
python3 ana.py türkçe azerbaycanca              # herhangi iki dil
python3 ana.py türkçe azerbaycanca türkmence    # ikiden çok dil
python3 ana.py almanca lehçe --en-uzun-yol 4    # daha kısa ses zincirleri
```

Dil adları `diller/<ad>.txt` dosyalarına çözülür (27 dil hazırdır, bkz.
[diller/README.md](diller/README.md)).

| Seçenek | Varsayılan | Anlamı |
|---|---|---|
| `--rapor YOL` | `rapor_<diller>.txt` | metin raporunun yolu |
| `--html YOL` | rapor adı + `.html` | etkileşimli görünümün yolu |
| `--adlar A,B` | dosya adları | dillerin görünen adları |
| `--en-uzun-yol N` | 5 | bir ön dil harfinden yansımasına en çok doğal adım |
| `--boşluk-cezası X` | 1.0 | hizalamada boşluk cezası |
| `--eşik N` | 1 | yeni harfin kurtarması gereken en az konum (1 = istisnasız) |
| `--tarama` | | harf ~ düzenlilik ödünleşim tablosunu yazdır |
| `--en-az-katman N` | 0 | dal başına en az katman |
| `--ön-dil-incelt` | | türetilmiş harfleri tabanına katmayı dene (yavaş) |
| `--geç-ayrışma mdl\|harf` | | ön dil harflerini geç ayrışmayla birleştir (deneysel, yavaş) |

## Çıktı

**Metin raporu** (`rapor_tür_ing.txt`):

- Özet: ön dil harf sayısı, ara katman etiketleri, dalların ön dile uzaklığı,
  katman başına ortalama kural, tek konumda işleyen kural, açıklama uzunluğu (MDL),
  ses düşmesi, istisna ve düzenlilik
- Katman katman harf dağarcığı ve kural sayısı
- Bütün ses yasaları, katman ve uygulanma sırasıyla
- Her sözcüğün türetimi: `*ÖnDil > *ara biçimler > çocuk dil`

**HTML görünümü** (`rapor_tür_ing.html`): Tarayıcıda açılır. Üstte ön ana dil, altında
her dilin ara katmanları, en altta girdi diller durur. Bir katmana basınca o katmandaki
harfler (doğan / yiten), yasalar (kaç konumda işlediği) ve bütün sözcüklerin biçimleri,
değişen harfler imlenmiş olarak görünür. Bir sözcüğe basınca her adımda hangi yasanın
işlediğiyle bütün yolu açılır. Adrese `#d=1&j=3` eklenirse 2. dilin 3. katmanı,
`#k=20` eklenirse 21. sözcüğün yolu doğrudan açılır.

## Nasıl çalışır

1. **Sesbiçim** (`sesbiçim/`): Harfler tek tek değil, özellik vektörü olarak tanımlıdır
   (ünlü: yükseklik, arkalık, yuvarlaklık, uzunluk; ünsüz: yer, biçim, ötümlülük). Tek
   özelliği bir basamak değişen harfler komşudur; `k -> f` gibi sıçramalar en kısa doğal
   yola bölünür (`k > g > ğ > v > f`). Yazıda olmayan söylenebilir sesler sanal harf
   olarak kendiliğinden üretilir.
2. **Hizalama** (`ondil/hizalama.py`): Aynı anlamdaki sözcükler sesbiçimsel ağırlıklı
   Needleman-Wunsch ile hizalanır. Boşluk cezası, akrabasız sözcüklerin yan yana
   yapıştırılmasını önler. Göçüşüm (`ab ~ ba`) ve uzun ünlü doğumu (`aː > ay`) ayrıca
   yakalanır.
3. **Ön dil harfleri** (`ondil/insa.py`): Ön dil sözcüğü, hizalamanın sütun başına bir
   sesidir. Her harf karşılığı (ör. Türkçe `b` ~ İngilizce `w`) tek bir ön dil harfine
   bağlanır. Aynı harf bir dilde farklı seslere gidiyorsa ayrım önce **doğal ortamlarla**
   (ön ünlü önünde, ünlüler arasında, ötümlü ünsüz ardında, ünlü uyumu…) ve **yasa
   sırasıyla** yapılır; olmazsa yeni harf türetilir (`b₂`).
4. **Katmanlar** (`ondil/zamanlama.py`): Her katmanın yasaları o katmanın gerçek
   biçimlerinden öğrenilir. İki ses zinciri çakışırsa önce gecikme (besleme karşıtı
   sıra), sonra başka bir doğal yol, en son ara harf etiketi (`g₃`) denenir. Dillerin
   ön dile uzaklığı eşit olmak zorunda değildir.
5. **Doğrulama**: Yasalar ön biçime körce (köken bilgisi olmadan) uygulanır; her sözcüğün
   her dilde hedef sözcüğü birebir üretmesi denetlenir.

## Açıklama uzunluğu (MDL)

Harf, kural ve istisna birbirine dönüştürülebilir: harf azaltılınca bilgi kurallara
ya da sözcüklere kayar. Bu yüzden seri tek bir sayıyla da ölçülür, seriyi yazmak için
gereken bit:

- **sözlük**: ön dil sözcüklerinin toplam uzunluğu × log₂(ön dil harf sayısı)
- **kural**: her kural için kaynak ve hedef harf 2·log₂(A), katmanı log₂(L), ortamının
  her öğesi log₂(olası öğe sayısı) (A: serideki harf evreni + ∅, L: dalın katman sayısı)
- **istisna**: kurallarla türetilemeyen her sözcük açıkça yazılır, uzunluk × log₂(A)

Daha küçük MDL daha tutumlu bir açıklamadır. `--tarama` harf, düzenlilik ve MDL
ödünleşimini birlikte gösterir (Türkçe ~ Azerbaycanca):

```
  eşik   harf   kural  tek tanık  istisna  düzenlilik   MDL (bit)
     1     39     185        113        0  %    100.0        6408
     2     38     177        100        5  %     97.5        6371
     3     30     163         92       20  %     90.0        6297
     4     29     161         92       22  %     89.0        6266
     5     28     164         92       25  %     87.5        6382
     8     19     144         79      101  %     49.5        7235
```

## Geç ayrışmalı birleştirme (deneysel)

`--geç-ayrışma` yakın ön dil harf çiftlerini birleştirmeyi dener. Birleşik harfin
yansımaları 1. katmanda ayrılamıyorsa iki yol denenir: **ortak ön ek** (yansımalar önce
birlikte değişir, sonra ayrışır) ve **geç ilk adım** (değişim sonraki bir katmanda,
o katmanın ortamıyla olur). Birleşme yalnız istisna 0 kalırsa kabul edilir; `mdl`
ölçütünde ayrıca açıklama uzunluğu artmamalıdır. Adaylar bütün çekirdeklerde paralel
denenir; Türkçe ~ İngilizce'de bir çalıştırma 40-50 dakika sürer.

| Diller | Ölçüt | Ön dil harfi | Kural | Ara etiket | Katman | MDL (bit) |
|---|---|---|---|---|---|---|
| Türkçe ~ Azerbaycanca | yok | 39 | 185 | 9 | 5 + 5 | 6408 |
| | `mdl` | 35 | 182 | 10 | 5 + 5 | 6277 |
| | `harf` | 32 | 198 | 11 | 5 + 6 | 7085 |
| Türkçe ~ İngilizce | yok | 70 | 442 | 39 | 4 + 6 | 15190 |
| | `mdl` | 70 | 442 | 39 | 4 + 6 | 15190 |
| | `harf` | 56 | 467 | 58 | 4 + 7 | 16444 |

## Örnek sonuçlar

Swadesh-100, varsayılan ayarlar, istisna 0 (düzenlilik %100):

| Diller | Ön dil harfi | Ara etiket | Katman | Kural / katman | MDL (bit) |
|---|---|---|---|---|---|
| Türkçe ~ İngilizce | 70 | 39 | 4 + 6 | 44,2 | 15190 |
| Türkçe ~ Azerbaycanca | 39 | 9 | 5 + 5 | 18,5 | 6408 |

Örnek türetimler (Türkçe ~ İngilizce):

```
ben ~ i      *ue₃l     > wen > ben                 *ue₃l     > i
sen ~ you    *ta₅u₃l   > sen                       *ta₅u₃l   > ɟ̥ou > şou > jou > you
köpek ~ dog  *d₂öpi₂k₂ > ɟöpek > ɟ̥öpek > köpek     *d₂öpi₂k₂ > domg > dog
```

## Proje yapısı

```
ana.py              komut satırı
ondil/hizalama.py   sözcük hizalaması
ondil/kurallar.py   ses yasası ortamları ve sıralı ayrım
ondil/insa.py       ön dil harfleri, kümeleme, seri kurulumu
ondil/zamanlama.py  katman katman yasa öğrenimi ve zamanlama
ondil/rapor.py      metin raporu
ondil/html.py       etkileşimli HTML görünümü
sesbiçim/           ünlü/ünsüz özellik uzayı ve doğal ses yolları
cekirdek/           isteğe bağlı Rust çekirdeği (bağlam arama, çapa, katman öğrenimi)
diller/             Swadesh-100 listeleri
tests/              testler
```

## Test

```sh
python3 -m unittest discover -s tests
```

## Değişiklikler

Bkz. [CHANGELOG.md](CHANGELOG.md).

## Lisans

[MIT](LICENSE)
