from sesbiçim.harf import (
    BOŞ, DOĞUM_KAYNAĞI, alt_yazı, dizi_mi, taban, ters_adım_sayısı, yol,
)

from . import kurallar as kurallar_modülü
from .kurallar import sıralı_ayır

EN_ÇOK_TUR = 3000
EK_KATMANLAR = (0, 1, 2, 3, 4, 6, 8)
PAYLAŞILAN_ADIM = True
PAYLAŞIM_TURU = 3


def _adımlar(zincir):
    return [(j, zincir[j - 1], zincir[j])
            for j in range(1, len(zincir)) if zincir[j - 1] != zincir[j]]


def _yol_ölçüsü(p):
    return len(p), ters_adım_sayısı([taban(t) for t in p])


def _paylaşılan_yolları_seç(gruplar, sütun_grubu, T):
    ağırlık = {}
    for sg in sütun_grubu:
        for g in sg.values():
            ağırlık[id(g)] = ağırlık.get(id(g), 0) + 1

    seçenekli = []
    for g in gruplar:
        if g.serbest:
            continue
        yollar_ = [p for p in _yollar(g) if len(p) - 1 <= T]
        if len(yollar_) < 2:
            continue
        en_iyi = min(_yol_ölçüsü(p) for p in yollar_)
        uygunlar = [_yerleştir(p, T) for p in yollar_ if _yol_ölçüsü(p) == en_iyi]
        if len(uygunlar) > 1:
            seçenekli.append((g, uygunlar))

    sayım = {}
    for g in gruplar:
        if g.serbest:
            continue
        for adım in _adımlar(g.zincir):
            sayım[adım] = sayım.get(adım, 0) + ağırlık.get(id(g), 0)

    for _ in range(PAYLAŞIM_TURU):
        değişti = False
        for g, uygunlar in seçenekli:
            w = ağırlık.get(id(g), 0)
            for adım in _adımlar(g.zincir):
                sayım[adım] -= w

            def puan(z):
                return sum(sayım.get(adım, 0) for adım in _adımlar(z))

            en_iyi = uygunlar[0]
            for aday in uygunlar[1:]:
                if puan(aday) > puan(en_iyi):
                    en_iyi = aday
            if en_iyi != g.zincir:
                g.zincir = en_iyi
                değişti = True
            for adım in _adımlar(g.zincir):
                sayım[adım] = sayım.get(adım, 0) + w
        if not değişti:
            break


def _biçimler(sıra, zincir, j):
    çıktı = []
    for s in sıra:
        t = zincir[s][j]
        if t != BOŞ:
            çıktı.append((t, s))
    return çıktı


def katman_öğren(sözcükler, zincirler, j, serbest=frozenset()):
    if kurallar_modülü.ÇEKİRDEK is not None:
        return _çekirdekte_katman_öğren(sözcükler, zincirler, j, serbest)
    önceki = [[t for t, _ in _biçimler(sıra, zincirler[k], j - 1)]
              for k, sıra in enumerate(sözcükler)]
    öbek = {}
    sütun_yeri = {}
    for k, sıra in enumerate(sözcükler):
        for i, (t, s) in enumerate(_biçimler(sıra, zincirler[k], j - 1)):
            z = zincirler[k][s]
            if id(z) in serbest:
                continue
            öbek.setdefault(t, {}).setdefault((z[j], id(z)), []).append((k, i))
            sütun_yeri[(k, i)] = s
    kurallar = {}
    çakışmalar = []
    for X in sorted(öbek):
        anahtarlar = öbek[X]
        hedefler = {a[0] for a in anahtarlar}
        if len(hedefler) == 1:
            (Y,) = hedefler
            if Y != X:
                kurallar[(X, Y, "her yerde")] = 0
            continue
        boy = {}
        for (Y, _), yy in anahtarlar.items():
            boy[Y] = boy.get(Y, 0) + len(yy)
        sıralı = sorted(anahtarlar.items(),
                        key=lambda kv: (-boy[kv[0][0]], str(kv[0][0]), -len(kv[1])))
        ayrım, takılan = sıralı_ayır(sıralı, önceki, hedef=lambda a: a[0],
                                     kısmi=True)
        if takılan:
            çakışmalar.append((X, takılan, {
                a: [(k, sütun_yeri[(k, i)]) for k, i in yy]
                for a, yy in anahtarlar.items()
            }))
        for (Y, _), (bağlam, öncelik) in ayrım.items():
            if Y == X and bağlam == "her yerde":
                continue
            anahtar = (X, Y, bağlam)
            kurallar[anahtar] = min(kurallar.get(anahtar, öncelik), öncelik)
    return [(x, y, b, o) for (x, y, b), o in kurallar.items()], çakışmalar


def _çekirdekte_katman_öğren(sözcükler, zincirler, j, serbest):
    kurallar, çakışmalar = kurallar_modülü.ÇEKİRDEK.katman_öğren(
        sözcükler, zincirler, j, serbest,
        kurallar_modülü.MIN_BAĞLAM_DESTEĞİ, kurallar_modülü._konum_bilgileri)
    return kurallar, [(X, takılan, dict(yerler)) for X, takılan, yerler in çakışmalar]


def _yollar(g):
    from .insa import _yol_seçenekleri
    return _yol_seçenekleri(g) or [[g.token]]


def _serbest_ilerlet(sözcükler, zh, j, kurallar, serbest):
    from .insa import KatmanKural, _kural_seç
    ks = [KatmanKural(x, y, b, öncelik=o) for x, y, b, o in kurallar]
    for k, sıra in enumerate(sözcükler):
        biçim = _biçimler(sıra, zh[k], j - 1)
        w = [t for t, _ in biçim]
        for i, (t, s) in enumerate(biçim):
            z = zh[k][s]
            if id(z) not in serbest:
                continue
            kural = _kural_seç(ks, w, i)
            y = t if kural is None else kural.hedef
            if dizi_mi(y) and j < len(z) - 1:
                y = t
            for jj in range(j, len(z)):
                z[jj] = y


def _ortak_önekli(g, n, T):
    R = g.refleks
    b = taban(n)
    if dizi_mi(R):
        kaynak = DOĞUM_KAYNAĞI[R]
        kalan = (yol(b, kaynak) if b != kaynak else [b])[1:] + [R]
    elif R == BOŞ or b != R:
        kalan = yol(b, R)[1:]
    else:
        kalan = []
    p = [g.token, n] + kalan
    if len(p) - 1 > T:
        return None
    return _yerleştir(p, T)


def _dene(gruplar, sözcükler, sütun_grubu, T, sayaç, geç_ayrışma=False,
          en_çok_tur=EN_ÇOK_TUR):
    for g in gruplar:
        g.yol_sırası = 0
        if g.serbest:
            g.zincir = [g.token] * (T + 1)
        else:
            g.zincir = _yerleştir(min(_yollar(g), key=len), T)
    if PAYLAŞILAN_ADIM:
        _paylaşılan_yolları_seç(gruplar, sütun_grubu, T)
    serbest = {id(g.zincir) for g in gruplar if g.serbest}

    def öğren(dur, baştan=1, önceki_tablo=None):
        zh = zincir_haritası()
        tablo, ilk, toplam = {}, None, 0
        for j in range(1, baştan):
            tablo[j] = önceki_tablo[j]
        for j in range(baştan, T + 1):
            kurallar, çakışmalar = katman_öğren(sözcükler, zh, j, serbest)
            tablo[j] = kurallar
            if serbest:
                _serbest_ilerlet(sözcükler, zh, j, kurallar, serbest)
            if çakışmalar:
                toplam += len(çakışmalar)
                if ilk is None:
                    ilk = (j, çakışmalar)
                if dur:
                    break
        return tablo, ilk, toplam

    def zincir_haritası():
        return [{s: g.zincir for s, g in sg.items()} for sg in sütun_grubu]

    def boşluk(z):
        if dizi_mi(z[-1]):
            return 0
        n = 0
        while n < len(z) - 1 and z[-1 - n - 1] == z[-1]:
            n += 1
        return n

    def ertele(z, q):
        return z[:q] + [z[q - 1]] + z[q:-1]

    def etiketle(g, başla):
        z = list(g.zincir)
        while başla > 1 and z[başla - 1] == z[başla]:
            başla -= 1
        son = len(z) - 1
        while son > 0 and z[son] == z[-1]:
            son -= 1
        yeni = {}
        değişti = False
        for i in range(max(1, başla), son + 1):
            d = z[i]
            if d == BOŞ or dizi_mi(d) or d == g.token:
                continue
            if d not in yeni:
                b = taban(d)
                sayaç[b] = sayaç.get(b, 1) + 1
                yeni[d] = b + alt_yazı(sayaç[b])
            z[i] = yeni[d]
            değişti = True
        g.zincir = z
        return değişti

    def onar(g, j, komşu_hedefler=()):
        z = g.zincir
        X = z[j - 1]
        hareket = z[j] != X
        pay = boşluk(z)
        if pay >= 1:
            if hareket and X != g.token:
                g.zincir = ertele(z, j)
                return True
            if not hareket:
                e = max((i for i in range(1, j) if z[i - 1] != z[i]), default=None)
                if e is not None and z[e - 1] != g.token:
                    kaydır = min(pay, j + 1 - e)
                    for _ in range(kaydır):
                        z = ertele(z, e)
                    g.zincir = z
                    return True
        yollar_ = [p for p in _yollar(g) if len(p) - 1 <= T]
        while g.yol_sırası + 1 < len(yollar_):
            g.yol_sırası += 1
            aday = _yerleştir(yollar_[g.yol_sırası], T)
            if aday != z:
                g.zincir = aday
                return True
        if X != z[-1] and X != g.token:
            etiketli = any(d != taban(d) and d != g.token for d in z[1:-1]
                           if d != BOŞ and not dizi_mi(d))
            return etiketle(g, 1 if etiketli else j - 1)
        if geç_ayrışma and X == g.token:
            denenen = g.__dict__.setdefault("ortak_denenen", set())
            for n in sorted(komşu_hedefler, key=str):
                if n in denenen or n in (BOŞ, X, z[j]) or dizi_mi(n):
                    continue
                denenen.add(n)
                aday = _ortak_önekli(g, n, T)
                if aday is not None and aday != z:
                    g.zincir = aday
                    return True
            if hareket and pay >= 1:
                g.zincir = ertele(z, j)
                return True
        return False

    def çakışma_onar(j, çakışma):
        X, takılan, yerler = çakışma
        adaylar = sorted(takılan, key=lambda a: (len(yerler[a]), str(a[0])))
        adaylar += sorted((a for a in yerler if a not in takılan),
                          key=lambda a: (len(yerler[a]), str(a[0])))
        for Y in adaylar:
            grs = {}
            for k, s in yerler[Y]:
                g = sütun_grubu[k][s]
                grs[id(g)] = g
            komşular = {a[0] for a in yerler if a[0] != Y[0]}
            for g in sorted(grs.values(), key=lambda g: (g.token, str(g.refleks))):
                if onar(g, j, komşular):
                    return True
        return False

    def ilk_değişen_konum(eski_zincirler):
        konum = T + 1
        for g in gruplar:
            eski = eski_zincirler.get(id(g))
            if eski is None or eski == g.zincir:
                continue
            for i in range(len(eski)):
                if eski[i] != g.zincir[i]:
                    konum = min(konum, i)
                    break
        return konum

    tablo, baştan = None, 1
    for tur in range(en_çok_tur):
        tablo, ilk, _ = öğren(dur=True, baştan=baştan, önceki_tablo=tablo)
        if ilk is None:
            return tablo, _etiket_say(gruplar), 0, tur + 1
        j, çakışmalar = ilk
        eski_zincirler = {id(g): list(g.zincir) for g in gruplar if not g.serbest}
        onarıldı = False
        onarılan = set()
        for çakışma in çakışmalar:
            gids = {id(sütun_grubu[k][s_]) for ys in çakışma[2].values()
                    for k, s_ in ys}
            if gids & onarılan:
                continue
            if çakışma_onar(j, çakışma):
                onarıldı = True
                onarılan |= gids
        if not onarıldı:
            break
        baştan = max(1, min(j, ilk_değişen_konum(eski_zincirler)))
    tablo, _, çözülemeyen = öğren(dur=False)
    return tablo, _etiket_say(gruplar), çözülemeyen, en_çok_tur


def _etiket_say(gruplar):
    ön = {g.token for g in gruplar}
    return len({d for g in gruplar if not g.serbest for d in g.zincir
                if d != BOŞ and not dizi_mi(d) and d != taban(d) and d not in ön})


def _yerleştir(yol_, T):
    ℓ = len(yol_) - 1
    if dizi_mi(yol_[-1]):
        return yol_[:-1] + [yol_[-2]] * (T - ℓ) + yol_[-1:]
    return yol_ + [yol_[-1]] * (T - ℓ)


def zamanla(gruplar, sözcükler, sütun_grubu, T_başlangıç, sayaç,
            en_az_katman=0, katmanlar=None, geç_ayrışma=False,
            en_çok_tur=EN_ÇOK_TUR):
    en_iyi = None
    taban_T = max(T_başlangıç, en_az_katman)
    denenecek = katmanlar or [taban_T + ek for ek in EK_KATMANLAR]
    for T in denenecek:
        T = max(T, taban_T)
        deneme_sayaç = dict(sayaç)
        for g in gruplar:
            g.__dict__.pop("ortak_denenen", None)
        tablo, etiket, çözülemeyen, tur = _dene(
            gruplar, sözcükler, sütun_grubu, T, deneme_sayaç, geç_ayrışma,
            en_çok_tur)
        puan = (çözülemeyen, etiket, T)
        if en_iyi is None or puan < en_iyi[0]:
            en_iyi = (puan, T, tablo, etiket, çözülemeyen, tur, deneme_sayaç,
                      {id(g): g.zincir for g in gruplar})
        if çözülemeyen == 0 and etiket == 0:
            break
    _, T, tablo, etiket, çözülemeyen, tur, yeni_sayaç, zincirler = en_iyi
    sayaç.update(yeni_sayaç)
    for g in gruplar:
        g.zincir = zincirler[id(g)]
    return T, tablo, etiket, çözülemeyen, tur

