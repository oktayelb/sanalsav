import math

from sesbiçim.harf import BOŞ, silme_maliyeti, özellik_uzaklığı

BOŞLUK_CEZASI = 1.0
SIKLIK_AĞIRLIĞI = 0.5
KARŞILIK_SIKLIĞI = {}


def uzaklık(a, b):
    temel = özellik_uzaklığı(a, b)
    sıklık = KARŞILIK_SIKLIĞI.get((a, b), 0)
    if sıklık < 2:
        return temel
    return max(0.0, temel - SIKLIK_AĞIRLIĞI * math.log2(sıklık))


def karşılık_sıklıkları(hizalamalar):
    sıklık = {}
    for sütunlar in hizalamalar:
        for a, b in sütunlar:
            if a != BOŞ and b != BOŞ:
                sıklık[(a, b)] = sıklık.get((a, b), 0) + 1
    return sıklık


def _silme(h):
    return silme_maliyeti(h) + BOŞLUK_CEZASI


def hizala(a, b):
    n, m = len(a), len(b)
    D = [[0.0] * (m + 1) for _ in range(n + 1)]
    Y = [[None] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        D[i][0] = D[i - 1][0] + _silme(a[i - 1])
        Y[i][0] = "Y"
    for j in range(1, m + 1):
        D[0][j] = D[0][j - 1] + _silme(b[j - 1])
        Y[0][j] = "S"
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            seçenekler = [
                (D[i - 1][j - 1] + uzaklık(a[i - 1], b[j - 1]), "Ç"),
                (D[i - 1][j] + _silme(a[i - 1]), "Y"),
                (D[i][j - 1] + _silme(b[j - 1]), "S"),
            ]
            D[i][j], Y[i][j] = min(seçenekler, key=lambda s: s[0])
    sütunlar = []
    i, j = n, m
    while i > 0 or j > 0:
        yön = Y[i][j]
        if yön == "Ç":
            sütunlar.append((a[i - 1], b[j - 1]))
            i, j = i - 1, j - 1
        elif yön == "Y":
            sütunlar.append((a[i - 1], BOŞ))
            i -= 1
        else:
            sütunlar.append((BOŞ, b[j - 1]))
            j -= 1
    return list(reversed(sütunlar))

