from collections import deque

from .ünlü import DOĞUMLAR, ÜNLÜLER, TÜM_ÜNLÜLER, ünlü_komşu_mu
from .ünsüz import (
    BİÇİM_KOMŞULUĞU, YERLER, ÜNSÜZLER, TÜM_ÜNSÜZLER, ünsüz_komşu_mu,
)

BOŞ = "0"

_ALT_RAKAMLAR = "₀₁₂₃₄₅₆₇₈₉"


def alt_yazı(n):
    return "".join(_ALT_RAKAMLAR[int(c)] for c in str(n))


_TABAN = {}


def taban(token):
    b = _TABAN.get(token)
    if b is None:
        s = "".join(c for c in token if c not in _ALT_RAKAMLAR)
        b = s or token
        _TABAN[token] = b
    return b


_ÜNLÜ_MÜ = {}


def ünlü_mü(token):
    v = _ÜNLÜ_MÜ.get(token)
    if v is None:
        v = taban(token) in TÜM_ÜNLÜLER
        _ÜNLÜ_MÜ[token] = v
    return v


DİZİ_AYIRICI = "+"


def dizi_yap(harfler):
    return DİZİ_AYIRICI.join(harfler)


def dizi_mi(token):
    return DİZİ_AYIRICI in token


def dizi_harfleri(token):
    return token.split(DİZİ_AYIRICI)


DOĞUM_KAYNAĞI = {dizi_yap(g): v for g, v in DOĞUMLAR.items()}


ÖZEL_KOMŞULAR = {
    frozenset(("y", "i")),
    frozenset(("w", "u")),
    frozenset(("ğ", "ı")),
    frozenset(("ğ", "y")),
    frozenset(("ğ", "v")),
    frozenset(("b", "w")),
    frozenset(("a", "e")),
    frozenset(("a", "o")),
    frozenset(("p", "ʔ")),
    frozenset(("t", "ʔ")),
    frozenset(("k", "ʔ")),
    frozenset(("s", "h")),
}


def _zayıf_mı(h):
    if h in TÜM_ÜNLÜLER:
        return True
    if h == "ğ":
        return True
    yer, biçim, _ = TÜM_ÜNSÜZLER[h]
    return (
        biçim in ("genizsil", "yansıl", "çarpmalı", "kayıcı")
        or yer == "gırtlaksıl"
    )


ZAYIFLAR = {
    h for h in set(TÜM_ÜNLÜLER) | set(TÜM_ÜNSÜZLER) if _zayıf_mı(h)
}

YAZILI_HARFLER = sorted(set(ÜNLÜLER) | set(ÜNSÜZLER))
SANAL_HARFLER = sorted(
    (set(TÜM_ÜNLÜLER) | set(TÜM_ÜNSÜZLER)) - set(YAZILI_HARFLER)
)
HARFLER = sorted(set(YAZILI_HARFLER) | set(SANAL_HARFLER))
_DÜĞÜMLER = HARFLER + [BOŞ]


def _komşu_mu(a, b):
    if frozenset((a, b)) in ÖZEL_KOMŞULAR:
        return True
    if a == BOŞ or b == BOŞ:
        x = b if a == BOŞ else a
        return x in ZAYIFLAR
    if a in TÜM_ÜNSÜZLER and b in TÜM_ÜNSÜZLER:
        return ünsüz_komşu_mu(a, b)
    if a in TÜM_ÜNLÜLER and b in TÜM_ÜNLÜLER:
        return ünlü_komşu_mu(a, b)
    return False


_SANAL_KÜME = set(SANAL_HARFLER)

_KOMŞULUK = {
    d: sorted(
        (e for e in _DÜĞÜMLER if e != d and _komşu_mu(d, e)),
        key=lambda e, d=d: (
            e in _SANAL_KÜME,
            frozenset((d, e)) not in ÖZEL_KOMŞULAR,
            e,
        ),
    )
    for d in _DÜĞÜMLER
}


_ZAYIFLAMA_SIRASI = {"patlamalı": 0, "yarıkapantılı": 1, "sızıcı": 2, "kayıcı": 3}


def _ünsüz_adımı_yönü(a, b):
    yer_a, biçim_a, _ = TÜM_ÜNSÜZLER[a]
    yer_b, biçim_b, _ = TÜM_ÜNSÜZLER[b]
    if yer_b == "gırtlaksıl" and yer_a != "gırtlaksıl":
        return 1
    if yer_a == "gırtlaksıl" and yer_b != "gırtlaksıl":
        return -1
    if yer_b == "öndamaksıl" and yer_a in ("dişsil", "artdamaksıl"):
        return 1
    if yer_a == "öndamaksıl" and yer_b in ("dişsil", "artdamaksıl"):
        return -1
    if biçim_a in _ZAYIFLAMA_SIRASI and biçim_b in _ZAYIFLAMA_SIRASI:
        fark = _ZAYIFLAMA_SIRASI[biçim_b] - _ZAYIFLAMA_SIRASI[biçim_a]
        if fark > 0:
            return 1
        if fark < 0:
            return -1
    return 0


def adım_yönü(a, b):
    if b == BOŞ:
        return 1
    if a == BOŞ:
        return -1
    if a in TÜM_ÜNSÜZLER and b in TÜM_ÜNSÜZLER:
        return _ünsüz_adımı_yönü(a, b)
    if a in TÜM_ÜNLÜLER and b in TÜM_ÜNLÜLER:
        uzun_a = TÜM_ÜNLÜLER[a][3]
        uzun_b = TÜM_ÜNLÜLER[b][3]
        if uzun_a > uzun_b:
            return 1
        if uzun_a < uzun_b:
            return -1
    return 0


def _ters_adım_mı(a, b):
    return 1 if adım_yönü(a, b) < 0 else 0


def _yolları_kur(düğümler, komşuluk):
    yollar = {}
    for kaynak in düğümler:
        önce = {kaynak: None}
        uzak = {kaynak: 0}
        ters = {kaynak: 0}
        kuyruk = deque([kaynak])
        while kuyruk:
            d = kuyruk.popleft()
            if d == BOŞ and d != kaynak:
                continue
            for e in komşuluk[d]:
                yeni_ters = ters[d] + _ters_adım_mı(d, e)
                if e not in önce:
                    önce[e] = d
                    uzak[e] = uzak[d] + 1
                    ters[e] = yeni_ters
                    kuyruk.append(e)
                elif uzak[e] == uzak[d] + 1 and yeni_ters < ters[e]:
                    önce[e] = d
                    ters[e] = yeni_ters
        for hedef in önce:
            yol_ = []
            x = hedef
            while x is not None:
                yol_.append(x)
                x = önce[x]
            yollar[(kaynak, hedef)] = list(reversed(yol_))
    return yollar


_YOLLAR = _yolları_kur(_DÜĞÜMLER, _KOMŞULUK)


def özellik_uzaklığı(a, b):
    a, b = taban(a), taban(b)
    if a == b:
        return 0
    if frozenset((a, b)) in ÖZEL_KOMŞULAR:
        return 1
    if a in TÜM_ÜNSÜZLER and b in TÜM_ÜNSÜZLER:
        ya, ba, sa = TÜM_ÜNSÜZLER[a]
        yb, bb, sb = TÜM_ÜNSÜZLER[b]
        yf = abs(YERLER.index(ya) - YERLER.index(yb))
        bf = 0 if ba == bb else (
            1 if frozenset((ba, bb)) in BİÇİM_KOMŞULUĞU else 2
        )
        return max(1, yf + bf + (sa != sb))
    if a in TÜM_ÜNLÜLER and b in TÜM_ÜNLÜLER:
        (ha, aa, ya, ua), (hb, ab, yb, ub) = TÜM_ÜNLÜLER[a], TÜM_ÜNLÜLER[b]
        return max(1, abs(ha - hb) + (aa != ab) + (ya != yb) + (ua != ub))
    return 5


def silme_maliyeti(h):
    return 1 if taban(h) in ZAYIFLAR else 3


_UZAKLIK = {}


def uzaklık(a, b):
    d = _UZAKLIK.get((a, b))
    if d is None:
        d = _uzaklık_hesapla(a, b)
        _UZAKLIK[(a, b)] = d
    return d


def _uzaklık_hesapla(a, b):
    if dizi_mi(b):
        kaynak = DOĞUM_KAYNAĞI.get(b)
        if kaynak is None:
            return 99
        ara = uzaklık(a, kaynak)
        return ara + 1 if ara < 99 else 99
    a, b = taban(a), taban(b)
    if a == b:
        return 0
    p = _YOLLAR.get((a, b))
    return len(p) - 1 if p else 99


def yol(a, b):
    a, b = taban(a), taban(b)
    return list(_YOLLAR[(a, b)])


def ters_adım_sayısı(yol_):
    return sum(_ters_adım_mı(x, y) for x, y in zip(yol_, yol_[1:]))


_TERS = {}


def ters_adım(a, b):
    sayı = _TERS.get((a, b))
    if sayı is None:
        if dizi_mi(b):
            kaynak = DOĞUM_KAYNAĞI.get(b)
            sayı = ters_adım(a, kaynak) if kaynak is not None else 0
        else:
            yol_ = _YOLLAR.get((taban(a), taban(b)))
            sayı = ters_adım_sayısı(yol_) if yol_ else 0
        _TERS[(a, b)] = sayı
    return sayı


_YOL_LİSTESİ = {}


def yollar(a, b, en_çok=12):
    a, b = taban(a), taban(b)
    anahtar = (a, b, en_çok)
    sonuç = _YOL_LİSTESİ.get(anahtar)
    if sonuç is None:
        sonuç = _yolları_bul(a, b, en_çok)
        _YOL_LİSTESİ[anahtar] = sonuç
    return sonuç


def _yolları_bul(a, b, en_çok):
    if a == b:
        return [[a]]
    uz = {a: 0}
    sıra = [a]
    i = 0
    while i < len(sıra):
        d = sıra[i]
        i += 1
        if d == BOŞ and d != a:
            continue
        for e in _KOMŞULUK[d]:
            if e not in uz:
                uz[e] = uz[d] + 1
                sıra.append(e)
    if b not in uz:
        return []
    sonuçlar = []

    def geri(v, kuyruk):
        if len(sonuçlar) >= en_çok:
            return
        if v == a:
            sonuçlar.append([a] + kuyruk)
            return
        for u in sorted(_KOMŞULUK[v]):
            if uz.get(u) == uz[v] - 1 and (u == a or u != BOŞ):
                geri(u, [v] + kuyruk)

    geri(b, [])
    sonuçlar.sort(key=ters_adım_sayısı)
    return sonuçlar

