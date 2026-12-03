import os
from functools import lru_cache

from sesbiçim.harf import BOŞ, taban, ünlü_mü
from sesbiçim.ünlü import TÜM_ÜNLÜLER
from sesbiçim.ünsüz import TÜM_ÜNSÜZLER

BİRLEŞTİRİCİ = " ve "

MIN_BAĞLAM_DESTEĞİ = 2


def _başta(w, i):
    return i == 0


def _sonda(w, i):
    return i == len(w) - 1


def _ünlü_önünde(w, i):
    return i + 1 < len(w) and ünlü_mü(w[i + 1])


def _ünsüz_önünde(w, i):
    return i + 1 < len(w) and not ünlü_mü(w[i + 1])


def _ünlü_ardında(w, i):
    return i > 0 and ünlü_mü(w[i - 1])


def _ünsüz_ardında(w, i):
    return i > 0 and not ünlü_mü(w[i - 1])


def _içte(w, i):
    return 0 < i < len(w) - 1


def _her_yerde(w, i):
    return True


_SOL_KABA = [
    ("söz başında", _başta),
    ("ünlü ardında", _ünlü_ardında),
    ("ünsüz ardında", _ünsüz_ardında),
]
_SAĞ_KABA = [
    ("söz sonunda", _sonda),
    ("ünlü önünde", _ünlü_önünde),
    ("ünsüz önünde", _ünsüz_önünde),
]
_TEKİL_KABA = [("söz içinde", _içte)]

_KABALAR = dict(_SOL_KABA + _SAĞ_KABA + _TEKİL_KABA + [("her yerde", _her_yerde)])


def _ünlü_öz(t):
    return TÜM_ÜNLÜLER.get(taban(t))


def _ünsüz_öz(t):
    return TÜM_ÜNSÜZLER.get(taban(t))


_SINIF_ÖLÇÜTÜ = {
    "ön ünlü": lambda t: (v := _ünlü_öz(t)) is not None and v[1] == 0,
    "arka ünlü": lambda t: (v := _ünlü_öz(t)) is not None and v[1] == 1,
    "yuvarlak ünlü": lambda t: (v := _ünlü_öz(t)) is not None and v[2] == 1,
    "düz ünlü": lambda t: (v := _ünlü_öz(t)) is not None and v[2] == 0,
    "dar ünlü": lambda t: (v := _ünlü_öz(t)) is not None and v[0] == 0,
    "geniş ünlü": lambda t: (v := _ünlü_öz(t)) is not None and v[0] > 0,
    "ötümlü ünsüz": lambda t: (c := _ünsüz_öz(t)) is not None and c[2],
    "ötümsüz ünsüz": lambda t: (c := _ünsüz_öz(t)) is not None and not c[2],
    "genizsil": lambda t: (c := _ünsüz_öz(t)) is not None and c[1] == "genizsil",
    "akıcı": lambda t: (c := _ünsüz_öz(t)) is not None
                        and c[1] in ("yansıl", "çarpmalı"),
    "patlamalı": lambda t: (c := _ünsüz_öz(t)) is not None
                           and c[1] in ("patlamalı", "yarıkapantılı"),
    "sızıcı": lambda t: (c := _ünsüz_öz(t)) is not None and c[1] == "sızıcı",
    "kayıcı": lambda t: (c := _ünsüz_öz(t)) is not None and c[1] == "kayıcı",
    "dudaksıl": lambda t: (c := _ünsüz_öz(t)) is not None
                          and c[0] in ("dudaksıl", "dişdudaksıl"),
    "dişsil": lambda t: (c := _ünsüz_öz(t)) is not None and c[0] == "dişsil",
    "damaksıl": lambda t: (c := _ünsüz_öz(t)) is not None
                          and c[0] in ("öndamaksıl", "artdamaksıl", "küçükdilsil"),
}


_SINIF_TANIMI = {
    sınıf: lru_cache(maxsize=None)(ölçüt) for sınıf, ölçüt in _SINIF_ÖLÇÜTÜ.items()
}


def _sınıf_komşu(sınıf, yön):
    f = _SINIF_TANIMI[sınıf]
    if yön == "önünde":
        return lambda w, i: i + 1 < len(w) and f(w[i + 1])
    return lambda w, i: i > 0 and f(w[i - 1])


def _uyum(sınıf):
    f = _SINIF_TANIMI[sınıf]

    def işlev(w, i):
        for t in w:
            if ünlü_mü(t):
                return f(t)
        return False
    return işlev


_SINIF_SOL = [(f"{s} ardında", _sınıf_komşu(s, "ardında")) for s in _SINIF_TANIMI]
_SINIF_SAĞ = [(f"{s} önünde", _sınıf_komşu(s, "önünde")) for s in _SINIF_TANIMI]
_UYUM = [(f"{s}lü sözcükte", _uyum(s)) for s in ("ön ünlü", "arka ünlü",
                                                 "yuvarlak ünlü", "düz ünlü")]
_SINIFLAR = dict(_SINIF_SOL + _SINIF_SAĞ + _UYUM)


def _harf_işlevi(harf, yön):
    if yön == "önünde":
        return lambda w, i: i + 1 < len(w) and taban(w[i + 1]) == harf
    return lambda w, i: i > 0 and taban(w[i - 1]) == harf


def _atom_işlevi(ad):
    if ad in _KABALAR:
        return _KABALAR[ad]
    if ad in _SINIFLAR:
        return _SINIFLAR[ad]
    harf, yön = ad.rsplit(" ", 1)
    return _harf_işlevi(harf, yön)


@lru_cache(maxsize=None)
def bağlam_işlevi(ad):
    if BİRLEŞTİRİCİ in ad:
        işlevler = [_atom_işlevi(p) for p in ad.split(BİRLEŞTİRİCİ)]
        return lambda w, i: all(f(w, i) for f in işlevler)
    return _atom_işlevi(ad)


def bağlam_özgüllük(ad):
    if ad == "her yerde":
        return (1, 0, ad)
    atomlar = ad.split(BİRLEŞTİRİCİ)
    genellik = sum(2 if a in _KABALAR else 1 if a in _SINIFLAR else 0
                   for a in atomlar)
    return (-len(atomlar), genellik, ad)


_SÖZCÜK_NO = {}
_SÖZCÜKLER = []


def _sözcük_no(w):
    if ÇEKİRDEK is not None:
        return ÇEKİRDEK.sözcük_no(list(w), _konum_bilgileri)
    t = tuple(w)
    no = _SÖZCÜK_NO.get(t)
    if no is None:
        no = len(_SÖZCÜKLER)
        _SÖZCÜK_NO[t] = no
        _SÖZCÜKLER.append(t)
    return no


_MASKE_ATOMLARI = (_SOL_KABA + _SAĞ_KABA + _TEKİL_KABA
                   + _SINIF_SOL + _SINIF_SAĞ + _UYUM)
_BİT = {ad: 1 << sıra for sıra, (ad, _) in enumerate(_MASKE_ATOMLARI)}
_TÜM_BİTLER = (1 << len(_MASKE_ATOMLARI)) - 1
_SOL_ADLARI = [ad for ad, _ in _SOL_KABA + _SINIF_SOL + _UYUM]
_SAĞ_ADLARI = [ad for ad, _ in _SAĞ_KABA + _SINIF_SAĞ]

_KONUM_BİLGİSİ = {}


def _çekirdeği_yükle():
    if os.environ.get("SANALSAV_SAF_PYTHON"):
        return None
    try:
        from . import cekirdek
    except ImportError:
        return None
    sıra = {ad: s for s, (ad, _) in enumerate(_MASKE_ATOMLARI)}
    return cekirdek.Çekirdek(
        [ad for ad, _ in _MASKE_ATOMLARI],
        [sıra[ad] for ad in _SOL_ADLARI],
        [sıra[ad] for ad in _SAĞ_ADLARI],
        BİRLEŞTİRİCİ,
        BOŞ,
    )


ÇEKİRDEK = _çekirdeği_yükle()


def _konum_bilgisi_hesapla(w, i):
    maske = 0
    for ad, f in _MASKE_ATOMLARI:
        if f(w, i):
            maske |= _BİT[ad]
    sol = taban(w[i - 1]) if i > 0 else None
    sağ = taban(w[i + 1]) if i + 1 < len(w) else None
    return (maske, sol, sağ)


_TABAN_KONUM_BİLGİLERİ = {}


def _konum_bilgileri(w):
    tabanlar = tuple(taban(t) for t in w)
    bilgiler = _TABAN_KONUM_BİLGİLERİ.get(tabanlar)
    if bilgiler is None:
        bilgiler = [_konum_bilgisi_hesapla(tabanlar, i) for i in range(len(tabanlar))]
        _TABAN_KONUM_BİLGİLERİ[tabanlar] = bilgiler
    return bilgiler


def _konum_bilgisi(no, i):
    bilgi = _KONUM_BİLGİSİ.get((no, i))
    if bilgi is None:
        bilgi = _konum_bilgisi_hesapla(_SÖZCÜKLER[no], i)
        _KONUM_BİLGİSİ[(no, i)] = bilgi
    return bilgi


def _sınıf_sınaması(ad):
    bit = _BİT[ad]
    return lambda bilgi: bilgi[0] & bit != 0


def _sol_harf_sınaması(harf):
    return lambda bilgi: bilgi[1] == harf


def _sağ_harf_sınaması(harf):
    return lambda bilgi: bilgi[2] == harf


def _ayrı(sına, kendi, diğer):
    return all(sına(b) for b in kendi) and not any(sına(b) for b in diğer)


def _bağlam_ara(kendi_yerleri, diğer_yerleri):
    if not kendi_yerleri or not diğer_yerleri:
        return None
    kendi = [_konum_bilgisi(no, i) for no, i in kendi_yerleri]
    diğer = [_konum_bilgisi(no, i) for no, i in diğer_yerleri]

    kendinde_hep = _TÜM_BİTLER
    for maske, _, _ in kendi:
        kendinde_hep &= maske
    diğerinde_bir = 0
    for maske, _, _ in diğer:
        diğerinde_bir |= maske

    ayıran = kendinde_hep & ~diğerinde_bir
    if ayıran:
        ilk_sıra = (ayıran & -ayıran).bit_length() - 1
        return _MASKE_ATOMLARI[ilk_sıra][0]

    sol_sınıf = [(ad, _sınıf_sınaması(ad)) for ad in _SOL_ADLARI
                 if kendinde_hep & _BİT[ad]]
    sağ_sınıf = [(ad, _sınıf_sınaması(ad)) for ad in _SAĞ_ADLARI
                 if kendinde_hep & _BİT[ad]]
    diğer_maskeleri = {maske for maske, _, _ in diğer}
    for sad, _ in sol_sınıf:
        for rad, _ in sağ_sınıf:
            ikisi = _BİT[sad] | _BİT[rad]
            if not any(maske & ikisi == ikisi for maske in diğer_maskeleri):
                return sad + BİRLEŞTİRİCİ + rad

    if len(kendi) < MIN_BAĞLAM_DESTEĞİ:
        return None

    sol_harfler = sorted({sol for _, sol, _ in kendi if sol is not None})
    sağ_harfler = sorted({sağ for _, _, sağ in kendi if sağ is not None})
    sol_özgül = [(f"{p} ardında", _sol_harf_sınaması(p)) for p in sol_harfler]
    sağ_özgül = [(f"{p} önünde", _sağ_harf_sınaması(p)) for p in sağ_harfler]
    for ad, sına in sol_özgül + sağ_özgül:
        if _ayrı(sına, kendi, diğer):
            return ad

    sol_aday = sol_sınıf + [(ad, sına) for ad, sına in sol_özgül
                            if all(sına(b) for b in kendi)]
    sağ_aday = sağ_sınıf + [(ad, sına) for ad, sına in sağ_özgül
                            if all(sına(b) for b in kendi)]
    for sad, ssına in sol_aday:
        for rad, rsına in sağ_aday:
            if not any(ssına(b) and rsına(b) for b in diğer):
                return sad + BİRLEŞTİRİCİ + rad
    return None


_AYIR_ÖNBELLEK = {}


def ayır(kendi_yerleri, diğer_yerleri, sözcük_noları):
    kendi = tuple((sözcük_noları[k], i) for k, i in kendi_yerleri)
    diğer = tuple((sözcük_noları[k], i) for k, i in diğer_yerleri)
    anahtar = (kendi, diğer, MIN_BAĞLAM_DESTEĞİ)
    if anahtar not in _AYIR_ÖNBELLEK:
        _AYIR_ÖNBELLEK[anahtar] = _bağlam_ara(kendi, diğer)
    return _AYIR_ÖNBELLEK[anahtar]


def sıralı_ayır(gruplar, protolar, varsayılan_adayı=6, hedef=None, kısmi=False):
    hedef = hedef or (lambda a: a)
    if not gruplar:
        return {}, None
    if len({hedef(a) for a, _ in gruplar}) < 2:
        return {a: ("her yerde", 0) for a, _ in gruplar}, None
    kullanılan = {k for _, yer in gruplar for k, _ in yer}
    sözcük_noları = {k: _sözcük_no(protolar[k]) for k in kullanılan}
    if ÇEKİRDEK is not None:
        return _çekirdekte_sıralı_ayır(gruplar, sözcük_noları, varsayılan_adayı,
                                       hedef, kısmi)
    en_kötü = None
    en_iyi_kısmi = None
    for v in range(min(max(varsayılan_adayı, 1), len(gruplar))):
        varsayılan = gruplar[v]
        vh = hedef(varsayılan[0])
        kalan = [g for i, g in enumerate(gruplar) if i != v]
        sonuç = {}
        while kalan:
            bulundu = False
            for idx, (anahtar, yer) in enumerate(kalan):
                h = hedef(anahtar)
                diğer = [y for i, (a2, yy) in enumerate(kalan)
                         if i != idx and hedef(a2) != h for y in yy]
                if vh != h:
                    diğer += varsayılan[1]
                if not diğer:
                    bağlam = "her yerde"
                else:
                    bağlam = ayır(yer, diğer, sözcük_noları)
                if bağlam is not None:
                    sonuç[anahtar] = (bağlam, len(sonuç))
                    kalan.pop(idx)
                    bulundu = True
                    break
            if not bulundu:
                break
        if not kalan:
            sonuç[varsayılan[0]] = ("her yerde", len(sonuç))
            return sonuç, None
        if en_kötü is None or len(kalan) < len(en_kötü):
            en_kötü = [a for a, _ in kalan]
        takılan_konum = sum(len(yy) for _, yy in kalan)
        if en_iyi_kısmi is None or takılan_konum < en_iyi_kısmi[0]:
            sonuç[varsayılan[0]] = ("her yerde", len(sonuç))
            en_iyi_kısmi = (takılan_konum, sonuç, [a for a, _ in kalan])
    if kısmi:
        return en_iyi_kısmi[1], en_iyi_kısmi[2]
    return None, en_kötü


def _çekirdekte_sıralı_ayır(gruplar, sözcük_noları, varsayılan_adayı, hedef, kısmi):
    hedef_noları = {}
    girdi = []
    for anahtar, yer in gruplar:
        hedef_no = hedef_noları.setdefault(hedef(anahtar), len(hedef_noları))
        girdi.append((hedef_no, [(sözcük_noları[k], i) for k, i in yer]))
    durum, ayrım, takılan = ÇEKİRDEK.sıralı_ayır(girdi, varsayılan_adayı, kısmi,
                                                MIN_BAĞLAM_DESTEĞİ)
    takılan_anahtarlar = [gruplar[g][0] for g in takılan]
    if durum == 2:
        return None, takılan_anahtarlar
    sonuç = {gruplar[g][0]: (bağlam, öncelik) for g, bağlam, öncelik in ayrım}
    if durum == 1:
        return sonuç, takılan_anahtarlar
    return sonuç, None
