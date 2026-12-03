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
| `--geç-ayrışma mdl\|harf\|yok` | `mdl` | ön dil harflerini geç ayrışmayla birleştirme ölçütü |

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
   Ses değişiminin doğal bir yönü vardır: zayıflama (patlamalı > sızıcı > kayıcı > ∅),
   damaksıllaşma (`k > ç`), gırtlaksıllaşma (`s > h`) ve ünlü kısalması. Eşit uzunluktaki
   yollardan ters adımı en az olan seçilir; ön dil harfi seçilirken her ters adım yarım
   adım sayılır.
2. **Hizalama** (`ondil/hizalama.py`): Aynı anlamdaki sözcükler sesbiçimsel ağırlıklı
   Needleman-Wunsch ile hizalanır. Boşluk cezası, akrabasız sözcüklerin yan yana
   yapıştırılmasını önler. Hizalama yinelenir: listede en az iki kez görülen bir harf
   karşılığı sonraki turda ucuzlar, böylece aynı karşılık her sözcükte aynı biçimde
   hizalanır. Göçüşüm (`ab ~ ba`) ve uzun ünlü doğumu (`aː > ay`) ayrıca yakalanır.
3. **Ön dil harfleri** (`ondil/insa.py`): Ön dil sözcüğü, hizalamanın sütun başına bir
   sesidir. Her harf karşılığı (ör. Türkçe `b` ~ İngilizce `w`) tek bir ön dil harfine
   bağlanır. Aynı harf bir dilde farklı seslere gidiyorsa ayrım önce **doğal ortamlarla**
   (ön ünlü önünde, ünlüler arasında, ötümlü ünsüz ardında, ünlü uyumu…) ve **yasa
   sırasıyla** yapılır; olmazsa yeni harf türetilir (`b₂`).
4. **Katmanlar** (`ondil/zamanlama.py`): Her katmanın yasaları o katmanın gerçek
   biçimlerinden öğrenilir. İki ses zinciri çakışırsa önce gecikme (besleme karşıtı
   sıra), sonra başka bir doğal yol, en son ara harf etiketi (`g₃`) denenir. Eşit
   uzunluktaki doğal yollardan başka zincirlerle en çok adım paylaşan seçilir. Aynı
   katmanda aynı hedef ve ortamı paylaşan yasalar tek yasa yazılır (`*b₂, b₃ -> b`).
   Dillerin ön dile uzaklığı eşit olmak zorunda değildir.
5. **Doğrulama**: Yasalar ön biçime körce (köken bilgisi olmadan) uygulanır; her sözcüğün
   her dilde hedef sözcüğü birebir üretmesi denetlenir.

## Açıklama uzunluğu (MDL)

Harf, kural ve istisna birbirine dönüştürülebilir: harf azaltılınca bilgi kurallara
ya da sözcüklere kayar. Bu yüzden seri tek bir sayıyla da ölçülür, seriyi yazmak için
gereken bit:

- **sözlük**: ön dil sözcüklerinin toplam uzunluğu × log₂(ön dil harf sayısı)
- **kural**: her kural için her kaynak ve hedef harf log₂(A), katmanı log₂(L), ortamının
  her öğesi log₂(olası öğe sayısı) (A: serideki harf evreni + ∅, L: dalın katman sayısı)
- **istisna**: kurallarla türetilemeyen her sözcük açıkça yazılır, uzunluk × log₂(A)

Daha küçük MDL daha tutumlu bir açıklamadır. `--tarama` harf, düzenlilik ve MDL
ödünleşimini geç ayrışmasız gösterir (Türkçe ~ Azerbaycanca):

```
  eşik   harf   kural  tek tanık  istisna  düzenlilik   MDL (bit)
     1     39     170        106        0  %    100.0        6312
     2     37     165         93        4  %     98.0        6231
     3     31     162         97       13  %     93.5        6258
     4     30     160         97       15  %     92.5        6252
     5     30     160         97       15  %     92.5        6252
     8     21     132         76       95  %     52.5        6943
```

## Geç ayrışmalı birleştirme

Ön dil kurulduktan sonra özellikçe bir adım uzak ön dil harf çiftleri tek harfte
birleştirilmeye çalışılır. Birleşik harfin
yansımaları 1. katmanda ayrılamıyorsa iki yol denenir: **ortak ön ek** (yansımalar önce
birlikte değişir, sonra ayrışır) ve **geç ilk adım** (değişim sonraki bir katmanda,
o katmanın ortamıyla olur). Birleşik harfin adı bütün karşılıklarından yeniden
seçilir; bir özdeş karşılık (`ü~ü`) varsa harf onun adını alır. Birleşme yalnız istisna
0 kalırsa kabul edilir. Üç ölçüt vardır:

- **`mdl`** (varsayılan): açıklama uzunluğu artmayan birleşmeler kabul edilir.
- **`harf`**: istisnasız her birleşme kabul edilir; harf en aza iner, bilgi kurallara
  ve ara etiketlere kayar. Bir dil çiftinin en az kaç harfle bağlanabildiğini görmek
  için kullanılır.
- **`yok`**: birleştirme yapılmaz; en hızlısıdır.

`mdl` akrabasız çiftlerde harfi akraba çiftlerden daha çok düşürür (Türkçe ~ Fince
66 → 58, Türkçe ~ Azerbaycanca 39 → 38); akrabalık karşılaştırmalarında `yok` da
denenmelidir. Adaylar bütün çekirdeklerde paralel
denenir. Bir aday, ancak temel serinin her dalda gerektirdiği onarım turunun iki
katından fazlasını isterse ya da bir dalda çözülemeyen çakışma kalırsa erken elenir;
kabul edilen her birleşme sınırsız yeniden doğrulanır. Akrabasız çiftlerde 10-35 sn
sürer.

| Diller | Ölçüt | Ön dil harfi | Kural | Ara etiket | Katman | MDL (bit) |
|---|---|---|---|---|---|---|
| Türkçe ~ Azerbaycanca | `yok` | 39 | 170 | 10 | 4 + 7 | 6312 |
| | `mdl` | 38 | 171 | 10 | 4 + 7 | 6280 |
| | `harf` | 33 | 176 | 11 | 4 + 7 | 6487 |
| Türkçe ~ İngilizce | `yok` | 72 | 382 | 42 | 5 + 6 | 14015 |
| | `mdl` | 66 | 388 | 41 | 5 + 6 | 13572 |
| | `harf` | 59 | 397 | 46 | 5 + 6 | 14064 |
| Türkçe ~ Fince | `yok` | 66 | 370 | 33 | 5 + 6 | 13834 |
| | `mdl` | 58 | 377 | 38 | 5 + 6 | 13526 |
| | `harf` | 55 | 386 | 42 | 5 + 6 | 13668 |

## Örnek sonuçlar

Swadesh-100, varsayılan ayarlar, istisna 0 (düzenlilik %100):

| Diller | Ön dil harfi | Ara etiket | Katman | Kural / katman | MDL (bit) |
|---|---|---|---|---|---|
| Türkçe ~ İngilizce | 66 | 41 | 5 + 6 | 35,3 | 13572 |
| Türkçe ~ Azerbaycanca | 38 | 10 | 4 + 7 | 15,5 | 6280 |

Örnek türetimler (Türkçe ~ İngilizce):

```
ben ~ i      *b₂in₃   > ben                                        *b₂in₃   > ʙi > i
sen ~ you    *lʌu₃n₃  > zen > sen                                  *lʌu₃n₃  > ɹou > you
köpek ~ dog  *iöhe₄k  > y₄e₅ʔek > y₄e₅pek > ğ₃e₅pek > x₂öpek > köpek
                                                                   *iöhe₄k  > yog > δ̬og > ɟog > dog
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
