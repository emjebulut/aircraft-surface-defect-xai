"""Birebir ve yakın kopya kontrolü (veri sızıntısı riski için).
aHash ile aday çiftler bulunur, sonra ortalama mutlak piksel farkıyla doğrulanır.
Çalıştırma: py -3.10 kod/kopya_kontrol.py
"""
import hashlib
import itertools
import os

import numpy as np
from PIL import Image

from veri import KOK, bolmeyi_yukle

df = bolmeyi_yukle()


def ahash(im, n=8):
    a = np.asarray(im.convert("L").resize((n, n), Image.BILINEAR), dtype=np.float32)
    return tuple((a > a.mean()).flatten())


md5, gruplar, piksel, bolum = {}, {}, {}, {}
for _, r in df.iterrows():
    ad = os.path.basename(r.yol)
    md5.setdefault(hashlib.md5(open(r.yol, "rb").read()).hexdigest(), []).append(ad)
    im = Image.open(r.yol)
    gruplar.setdefault(ahash(im), []).append(ad)
    piksel[ad] = np.asarray(im.convert("L"), dtype=np.float32)
    bolum[ad] = r.bolum

satirlar = ["# Kopya kontrolü", ""]
birebir = [v for v in md5.values() if len(v) > 1]
satirlar.append(f"Birebir aynı dosya grupları: {birebir}")
for g in birebir:
    satirlar.append("  bölümler: " + ", ".join(f"{a}->{bolum[a]}" for a in g))

ciftler = []
for v in gruplar.values():
    for a, b in itertools.combinations(v, 2):
        ciftler.append((float(np.mean(np.abs(piksel[a] - piksel[b]))), a, b))
ciftler.sort()
satirlar.append(f"aHash aday çift sayısı: {len(ciftler)}")
for esik in (1, 5, 15):
    satirlar.append(f"  ortalama piksel farkı < {esik}: {sum(1 for c in ciftler if c[0] < esik)}")
satirlar.append("En benzer 10 çift (fark, a, b, bölümler):")
for m, a, b in ciftler[:10]:
    satirlar.append(f"  {m:.2f}  {a}  {b}  ({bolum[a]}/{bolum[b]})")

metin = "\n".join(satirlar)
(KOK / "sonuclar" / "eda" / "kopya_kontrol.txt").write_text(metin, encoding="utf-8")
print(metin)
