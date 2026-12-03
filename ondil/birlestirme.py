import multiprocessing
import os
from types import SimpleNamespace

from sesbiçim.harf import alt_yazı, taban, uzaklık

from . import insa
from .rapor import açıklama_uzunluğu

_ORTAK = {}
ADAY_TUR_ÇARPANI = 2
ADAY_TUR_PAYI = 20


def ölç(sonuç, dal_adları):
    evren = {t for w in sonuç["protolar"] for t in w}
    for kt in sonuç["türevler"]:
        for biçimler in kt:
            for b in biçimler:
                evren |= set(b)
    seri = SimpleNamespace(
        dal_adları=dal_adları, proto_kelimeler=sonuç["protolar"],
        katman=sonuç["katman"], tablolar=sonuç["tablolar"],
        istisnalar=sonuç["istisnalar"])
    return açıklama_uzunluğu(seri, len(evren))["toplam"]


def _harf_sayısı(atama):
    return len(set(atama.values()))


def _adaylar(atama, korr_yerleri):
    küme = {}
    for ç, t in atama.items():
        küme.setdefault(t, []).append(ç)
    kullanım = {t: sum(len(korr_yerleri[ç]) for ç in çler) for t, çler in küme.items()}
    adaylar = []
    for Y in sorted(küme, key=lambda t: (kullanım[t], t)):
        refleksler = {r for ç in küme[Y] for r in ç}
        for H in sorted(küme, key=lambda t: (-kullanım[t], t)):
            if H == Y or uzaklık(taban(Y), taban(H)) > 1:
                continue
            if all(uzaklık(taban(H), r) <= insa.EN_UZUN_YOL for r in refleksler):
                adaylar.append((Y, H))
    return adaylar


def _yeni_ad(Y, H, korrlar, korr_yerleri, kullanılan):
    özdeşler = {ç[0] for ç in korrlar if len(set(ç)) == 1}
    if len(özdeşler) > 1:
        return H
    if özdeşler:
        çapa = özdeşler.pop()
        refleksler = {r for ç in korrlar for r in ç}
        if any(uzaklık(çapa, r) > insa.EN_UZUN_YOL for r in refleksler):
            return H
    else:
        çapa = insa._çapa_bul(sorted(korrlar), korr_yerleri)
    if çapa is None or çapa == taban(H):
        return H
    if çapa == taban(Y):
        return Y
    if çapa not in kullanılan:
        return çapa
    n = 2
    while çapa + alt_yazı(n) in kullanılan:
        n += 1
    return çapa + alt_yazı(n)


def _birleşik(atama, Y, H, korr_yerleri):
    korrlar = [ç for ç, t in atama.items() if t in (Y, H)]
    kullanılan = set(atama.values()) - {Y, H}
    ad = _yeni_ad(Y, H, korrlar, korr_yerleri, kullanılan)
    yeni = {ç: (ad if t in (Y, H) else t) for ç, t in atama.items()}
    return yeni, ad


def _dene(çift):
    o = _ORTAK
    Y, H = çift
    aday, _ = _birleşik(o["atama"], Y, H, o["korr_yerleri"])
    sonuç = insa._tamamla(aday, o["düzensiz"], o["korr_yerleri"], o["hizalamalar"],
                          o["metatezler"], o["çiftler"], o["en_az_katman"],
                          katmanlar=o["katmanlar"], geç_ayrışma=True,
                          en_çok_turlar=o["aday_turları"], çözülemezse_bırak=True)
    if sonuç is None or sonuç["istisnalar"]:
        return çift, None
    return çift, ölç(sonuç, o["dal_adları"])


def _aday_turları(atama, düzensiz, korr_yerleri, hizalamalar, metatezler, çiftler,
                  en_az_katman, katmanlar):
    sonuç = insa._tamamla(atama, düzensiz, korr_yerleri, hizalamalar, metatezler,
                          çiftler, en_az_katman, katmanlar=katmanlar, geç_ayrışma=True)
    return [ADAY_TUR_ÇARPANI * tur + ADAY_TUR_PAYI for tur in sonuç["turlar"]]


def _katmanlar(sonuç, metatezler):
    katman = list(sonuç["katman"])
    if metatezler:
        katman[1] -= 1
    return [[T] for T in katman]


def birleştir(atama, düzensiz, korr_yerleri, hizalamalar, metatezler, çiftler,
              en_az_katman, taban_sonuç, dal_adları, ölçüt="mdl", süreç=None,
              günlük=None):
    günlük = günlük or (lambda *_: None)
    süreç = süreç or os.cpu_count() or 1
    geçerli_atama = dict(atama)
    geçerli_sonuç = taban_sonuç
    geçerli_mdl = ölç(taban_sonuç, dal_adları)
    günlük(f"başlangıç: {_harf_sayısı(geçerli_atama)} harf, MDL {geçerli_mdl:.0f}")
    bağlam = multiprocessing.get_context("fork")
    başarısız = set()

    def doğrula(aday_atama):
        sonuç = insa._tamamla(aday_atama, düzensiz, korr_yerleri, hizalamalar,
                              metatezler, çiftler, en_az_katman,
                              katmanlar=_katmanlar(geçerli_sonuç, metatezler),
                              geç_ayrışma=True)
        if sonuç["istisnalar"]:
            return None, None
        return sonuç, ölç(sonuç, dal_adları)

    while True:
        adaylar = [ç for ç in _adaylar(geçerli_atama, korr_yerleri)
                   if ç not in başarısız]
        if not adaylar:
            break
        katmanlar = _katmanlar(geçerli_sonuç, metatezler)
        _ORTAK.clear()
        _ORTAK.update(atama=geçerli_atama, düzensiz=düzensiz, korr_yerleri=korr_yerleri,
                      hizalamalar=hizalamalar, metatezler=metatezler, çiftler=çiftler,
                      en_az_katman=en_az_katman, dal_adları=dal_adları,
                      katmanlar=katmanlar,
                      aday_turları=_aday_turları(
                          geçerli_atama, düzensiz, korr_yerleri, hizalamalar,
                          metatezler, çiftler, en_az_katman, katmanlar))
        with bağlam.Pool(süreç) as havuz:
            sonuçlar = havuz.map(_dene, adaylar, chunksize=1)
        başarısız |= {ç for ç, m in sonuçlar if m is None}
        uygun = sorted((m, ç) for ç, m in sonuçlar
                       if m is not None and (ölçüt == "harf" or m <= geçerli_mdl))
        günlük(f"  {len(adaylar)} aday denendi, {len(uygun)} uygun")
        if not uygun:
            break
        kabul_edilen = []
        for _, (Y, H) in uygun:
            if Y not in set(geçerli_atama.values()) or H not in set(geçerli_atama.values()):
                continue
            aday, ad = _birleşik(geçerli_atama, Y, H, korr_yerleri)
            sonuç, m = doğrula(aday)
            if sonuç is None or (ölçüt == "mdl" and m > geçerli_mdl):
                continue
            geçerli_atama, geçerli_sonuç, geçerli_mdl = aday, sonuç, m
            kabul_edilen.append((Y, H, ad))
        if not kabul_edilen:
            break
        etkilenen = {t for üçlü in kabul_edilen for t in üçlü}
        başarısız = {ç for ç in başarısız if not (set(ç) & etkilenen)}
        metinler = [f"{Y}+{H}→{ad}" for Y, H, ad in kabul_edilen]
        günlük(f"  kabul: {', '.join(metinler)} -> "
               f"{_harf_sayısı(geçerli_atama)} harf, MDL {geçerli_mdl:.0f}")
    if geçerli_sonuç is taban_sonuç:
        return geçerli_atama, taban_sonuç
    son = insa._tamamla(geçerli_atama, düzensiz, korr_yerleri, hizalamalar, metatezler,
                        çiftler, en_az_katman, geç_ayrışma=True)
    if son["istisnalar"] or ölç(son, dal_adları) > geçerli_mdl:
        son = geçerli_sonuç
    return geçerli_atama, son
